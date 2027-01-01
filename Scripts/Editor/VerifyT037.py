# Verify cross-system special interactions in the live local match.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
a, b = fighters
phase = unreal.FightMatchPhase
state = unreal.FightCombatState
guard = unreal.FightGuard
lunge, arc = a.get_editor_property('special_moves').get_editor_property('slots')
bolt, sigil = b.get_editor_property('special_moves').get_editor_property('slots')

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

def send(key, edge):
    command(f'Fight.TestViewportInput {key} {edge}')

async def until(check, label):
    for _ in range(1500):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(),
                          [f.get_combat_state() for f in fighters], [f.get_health() for f in fighters]))

async def frames(count):
    target = mode.get_combat_frame() + count
    await until(lambda: mode.get_combat_frame() >= target, 'advance clock')

async def place(x_a, x_b):
    for fighter, x in zip(fighters, (x_a, x_b)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    await frames(3)

def ready(fighter, slot):
    return fighter.get_combat_state() == state.IDLE and fighter.get_special_cooldown_frames(slot, mode.get_combat_frame()) == 0

async def cast(fighter, key):
    instance = fighter.get_last_special_instance_id() + 1
    send(key, 'press')
    await until(lambda: fighter.get_last_special_instance_id() == instance, key + ' startup')
    send(key, 'release')

await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'opening countdown')
assert a.get_editor_property('shared_stats') == b.get_editor_property('shared_stats')
normals = a.get_editor_property('shared_normals')
assert normals == b.get_editor_property('shared_normals')
hk = next(move for move in normals.get_editor_property('moves') if str(move.input_label) == 'HK')
radius = a.get_editor_property('shared_stats').get_editor_property('capsule_radius')
gap = hk.range_cm + radius + 5
trades = []
for direction in (1, -1):
    await until(lambda: ready(a, 0) and b.get_combat_state() == state.IDLE, 'trade setup')
    await place(-direction * gap / 2, direction * gap / 2)
    before = [f.get_health() for f in fighters]
    a_id, b_id = a.get_last_special_instance_id(), b.get_last_normal_instance_id()
    send('O', 'press')
    send('Gamepad_RightShoulder', 'press')
    await until(lambda: a.get_last_special_instance_id() > a_id and b.get_last_normal_instance_id() > b_id,
                'lunge and heavy kick start')
    send('O', 'release')
    send('Gamepad_RightShoulder', 'release')
    await until(lambda: a.get_health() < before[0] and b.get_health() < before[1], 'same-frame trade')
    to_a, to_b = [f.get_last_received_impact() for f in fighters]
    assert to_a.contact.frame == to_b.contact.frame
    assert str(to_b.contact.special_move) == 'LungeStrike' and to_b.damage == lunge.damage
    assert to_a.contact.move == unreal.FightNormal.HEAVY_KICK and to_a.damage == hk.damage
    assert to_b.contact.direction == direction and to_a.contact.direction == -direction
    trades.append({'direction': direction, 'frame': to_a.contact.frame, 'damage': [to_a.damage, to_b.damage]})

await until(lambda: ready(a, 1) and b.get_combat_state() == state.IDLE, 'arc guard setup')
await place(610, 720)
send('Gamepad_DPad_Right', 'press')
await until(lambda: b.get_guard() == guard.STANDING, 'B holds standing guard')
before = b.get_health()
await cast(a, 'P')
await until(lambda: b.get_combat_state() == state.BLOCKSTUN, 'mid pulse blocked')
arc_hit = b.get_last_received_impact()
assert arc_hit.contact.blocked and str(arc_hit.contact.special_move) == 'ArcPulse'
assert arc_hit.damage == 0 and b.get_health() == before
send('Gamepad_DPad_Right', 'release')

await until(lambda: ready(b, 1) and a.get_combat_state() == state.IDLE, 'low guard setup')
await place(720, 544)
send('D', 'press')
send('S', 'press')
await until(lambda: a.get_guard() == guard.CROUCHING, 'A holds crouching guard')
before = a.get_health()
await cast(b, 'Gamepad_RightTrigger')
await until(lambda: a.get_combat_state() == state.BLOCKSTUN, 'low sigil blocked')
sigil_block = a.get_last_received_impact()
assert sigil_block.contact.blocked and str(sigil_block.contact.special_move) == 'DelayedSigil'
assert sigil_block.damage == 0 and a.get_health() == before
send('S', 'release')
await until(lambda: ready(b, 1) and a.get_guard() == guard.STANDING, 'A holds standing guard')
await cast(b, 'Gamepad_RightTrigger')
await until(lambda: a.get_health() == before - sigil.damage, 'low sigil beats standing guard')
sigil_hit = a.get_last_received_impact()
assert str(sigil_hit.contact.special_move) == 'DelayedSigil' and not sigil_hit.contact.blocked
send('D', 'release')

await until(lambda: ready(b, 1) and ready(a, 0), 'interruption setup')
await place(-43, 43)
await cast(b, 'Gamepad_RightTrigger')
assert b.is_special_warning_active()
normal = a.get_last_normal_instance_id() + 1
before = a.get_health()
send('J', 'press')
await until(lambda: a.get_last_normal_instance_id() == normal, 'interrupting light punch')
send('J', 'release')
await until(lambda: a.get_last_contact().instance_id == normal, 'light punch connects')
assert not b.is_special_warning_active() and b.get_combat_state() == state.HITSTUN
previous_special = a.get_last_special_instance_id()
send('O', 'press')
await frames(2)
send('O', 'release')
await frames(sigil.startup_frames)
assert a.get_health() == before and a.get_last_special_instance_id() == previous_special

await until(lambda: ready(b, 0), 'bolt reset setup')
await place(-450, 200)
await cast(b, 'Gamepad_LeftShoulder')
await until(lambda: mode.get_active_projectile_count() == 1, 'bolt in flight')
assert b.get_special_cooldown_frames(0, mode.get_combat_frame()) > 0 and bolt.lifetime_frames > 0
command('Fight.TestRoundFrames 3')
await until(mode.is_round_ended, 'round ends during bolt')
assert mode.get_active_projectile_count() == 0 and mode.reset_round()
assert mode.get_match_phase() == phase.COUNTDOWN
for fighter in fighters:
    assert fighter.get_last_special_instance_id() == 0 and fighter.get_health() == 1000
    assert all(fighter.get_special_cooldown_frames(slot, mode.get_combat_frame()) == 0 for slot in (0, 1))
    assert not fighter.is_special_warning_active()
{'world': world.get_path_name(), 'mirrored_trades': trades, 'arc_standing_guard_damage': arc_hit.damage,
 'sigil_crouching_guard_damage': sigil_block.damage, 'sigil_standing_guard_damage': sigil_hit.damage,
 'warning_interrupted': True, 'no_normal_to_special_cancel': True, 'bolt_and_cooldowns_cleared': True,
 'full_health_restored': True, 'shared_data_identity': True}
