# Run through Unreal MCP in a clean greybox PIE session.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
state = unreal.FightCombatState

def send(key, event):
    unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

async def wait_for(check, label):
    for _ in range(800):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, [f.get_combat_input_debug() for f in fighters]))

async def trial(defender_slot, side, crouched, high):
    defender, attacker = fighters[defender_slot], fighters[1 - defender_slot]
    for fighter, x in ((defender, side * 720), (attacker, side * 635)):
        fighter.set_actor_location(unreal.Vector(x, 0, fighter.get_actor_location().z), False, True)
    back = (('A', 'D'), ('Gamepad_DPad_Left', 'Gamepad_DPad_Right'))[defender_slot][int(side > 0)]
    crouch = ('S', 'Gamepad_DPad_Down')[defender_slot]
    key = (('J', 'K'), ('Gamepad_FaceButton_Left', 'Gamepad_FaceButton_Top'))[1 - defender_slot][int(not high)]
    send(back, 'press')
    if crouched:
        send(crouch, 'press')
    wanted = unreal.FightGuard.CROUCHING if crouched else unreal.FightGuard.STANDING
    await wait_for(lambda: defender.get_guard() == wanted, 'directional guard')
    hp = defender.get_health()
    count = attacker.get_contact_count()
    instance = attacker.get_last_normal_instance_id()
    send(key, 'press')
    await wait_for(lambda: attacker.get_last_normal_instance_id() > instance, 'attack startup')
    send(key, 'release')
    if not (high and crouched):
        await wait_for(lambda: defender.get_combat_state() == state.BLOCKSTUN, 'blockstun')
        impact = defender.get_last_received_impact()
        assert impact.contact.blocked and impact.damage == 0 and impact.hitstun_frames == 0
        assert impact.blockstun_frames == (7 if high else 11)
    else:
        await wait_for(lambda: attacker.get_combat_state() == state.IDLE, 'complete crouching whiff')
    send(back, 'release')
    if crouched:
        send(crouch, 'release')
    await wait_for(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'neutral')
    assert defender.get_health() == hp
    delta = attacker.get_contact_count() - count
    assert delta == int(not (high and crouched))
    return {'slot': defender_slot, 'side': side, 'crouching': crouched, 'high': high, 'contacts': delta, 'health': hp}

results = []
for slot in (0, 1):
    for side in (-1, 1):
        results.append(await trial(slot, side, False, True))
        results.append(await trial(slot, side, True, False))
        results.append(await trial(slot, side, True, True))
{'world': world.get_path_name(), 'results': results}
