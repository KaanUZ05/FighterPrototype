# Run through Unreal MCP execute_python in greybox PIE.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
a, b = fighters
state = unreal.FightCombatState
asset = a.get_editor_property('shared_normals')
assert asset == b.get_editor_property('shared_normals')
moves = {str(move.input_label): move for move in asset.get_editor_property('moves')}
bindings = {'LP': ('J', 'Gamepad_FaceButton_Left'), 'HP': ('K', 'Gamepad_FaceButton_Top'),
            'LK': ('U', 'Gamepad_FaceButton_Right'), 'HK': ('I', 'Gamepad_RightShoulder')}

def send(key, event):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

async def wait_for(test, context):
    for _ in range(650):
        if test():
            return
        await asyncio.sleep(0)
    raise AssertionError((context, mode.get_combat_frame(), [(f.get_combat_state(), f.get_health()) for f in fighters]))

async def place(left, right):
    for fighter, x in ((a, left), (b, right)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    frame = mode.get_combat_frame()
    await wait_for(lambda: mode.get_combat_frame() >= frame + 2, 'facing update')

async def neutral():
    await wait_for(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'neutral')

async def hit(label, slot, wall=None, probe_stun=False):
    attacker, defender = fighters[slot], fighters[1 - slot]
    facing = 1 if slot == 0 else -1
    target_x = wall if wall is not None else 45 * facing
    attacker_x = target_x - 90 * facing
    positions = (attacker_x, target_x) if slot == 0 else (target_x, attacker_x)
    await place(*positions)
    before_hp = defender.get_health()
    defender_id = defender.get_last_normal_instance_id()
    before_count = attacker.get_contact_count()
    key = bindings[label][slot]
    send(key, 'press')
    await wait_for(lambda: attacker.get_combat_state() == state.NORMAL_STARTUP, label + ' startup')
    send(key, 'release')
    await wait_for(lambda: attacker.get_contact_count() > before_count, label + ' contact')
    impact = defender.get_last_received_impact()
    move = moves[label]
    damage = min(move.damage, before_hp)
    assert impact.damage == damage and impact.health_after == before_hp - damage
    assert impact.contact.direction == facing and impact.contact.move == move.move
    assert impact.contact.frame - attacker.get_last_normal_start_frame() == move.startup_frames
    assert impact.hitstop_frames == asset.get_editor_property('hitstop_frames')
    expected_dx = facing * asset.get_editor_property('knockback_cm') if wall is None else facing * (722 - abs(wall))
    tolerance = 0.01 if wall is None else 0.3  # Swept capsule collision leaves a small separation from the wall.
    assert abs(impact.knockback_x - expected_dx) < tolerance, (label, wall, impact.knockback_x, expected_dx)
    position = defender.get_actor_location()
    assert abs(position.y) < 0.001 and abs(position.x) <= 722.001
    hitstop_seen = mode.get_hitstop_remaining()
    if damage < before_hp:
        assert defender.get_combat_state() == state.HITSTUN and impact.hitstun_frames == move.hitstun_frames
        stun_end = impact.contact.frame + move.hitstun_frames
        if probe_stun:
            counter_key = bindings['LP'][1 - slot]
            send(counter_key, 'press')
            await wait_for(lambda: 'LP+@' in defender.get_combat_input_debug(), 'press while stunned')
            send(counter_key, 'release')
        await wait_for(lambda: mode.get_combat_frame() >= stun_end - 1, 'last stun frame')
        if mode.get_combat_frame() == stun_end - 1:
            assert defender.get_combat_state() == state.HITSTUN
        await neutral()
        assert defender.get_last_normal_instance_id() == defender_id
    else:
        assert defender.get_health() == 0 and defender.get_combat_state() == state.KO
        await wait_for(lambda: attacker.get_combat_state() == state.IDLE, 'recovery after KO')
    assert attacker.get_contact_count() == before_count + 1 and defender.get_health() == before_hp - damage
    return {'move': label, 'attacker_slot': slot, 'damage': impact.damage, 'hitstun': impact.hitstun_frames,
            'hitstop_remaining_on_contact_sample': hitstop_seen, 'knockback_x': impact.knockback_x,
            'defender_x': position.x, 'defender_y': position.y}

normal_hits = [await hit(label, 0, probe_stun=(label == 'HP')) for label in bindings]
assert any(row['hitstop_remaining_on_contact_sample'] > 0 for row in normal_hits)
walls = [await hit('HP', 0, wall=720), await hit('HP', 1, wall=-720)]
await place(-45, 45)
health_before = [f.get_health() for f in fighters]
trade_counts = [f.get_contact_count() for f in fighters]
for key in bindings['LP']:
    send(key, 'press')
await wait_for(lambda: all(f.get_combat_state() == state.NORMAL_STARTUP for f in fighters), 'trade startup')
for key in bindings['LP']:
    send(key, 'release')
await wait_for(lambda: all(f.get_combat_state() == state.HITSTUN for f in fighters), 'trade')
trade_impacts = [f.get_last_received_impact() for f in fighters]
assert trade_impacts[0].contact.frame == trade_impacts[1].contact.frame
assert [f.get_health() for f in fighters] == [hp - moves['LP'].damage for hp in health_before]
await neutral()
assert [f.get_contact_count() for f in fighters] == [count + 1 for count in trade_counts]

while b.get_health() > moves['HK'].damage:
    await hit('HK', 0)
ko = await hit('HK', 0)
assert b.get_health() == 0
ko_count = a.get_contact_count()
await place(-45, 45)
send('K', 'press')
await wait_for(lambda: a.get_combat_state() == state.NORMAL_STARTUP, 'attack after KO')
send('K', 'release')
await wait_for(lambda: a.get_combat_state() == state.IDLE, 'recover after attack on KO target')
assert a.get_contact_count() == ko_count and b.get_combat_state() == state.KO and b.get_health() == 0
{'world': world.get_path_name(), 'normal_hits': normal_hits, 'wall_hits': walls,
 'trade_frame': trade_impacts[0].contact.frame, 'KO_final_damage': ko['damage'], 'KO_final_health': b.get_health()}
