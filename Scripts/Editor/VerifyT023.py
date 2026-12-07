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
    for _ in range(1000):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), [f.get_combat_input_debug() for f in fighters]))

async def trial(slot, blocked):
    defender, attacker = fighters[slot], fighters[1-slot]
    side = -1 if slot == 0 else 1
    for f, x in ((defender, side * 720), (attacker, side * 635)):
        f.set_actor_location(unreal.Vector(x, 0, f.get_actor_location().z), False, True)
    back = ('A', 'Gamepad_DPad_Right')[slot]
    reply = ('J', 'Gamepad_FaceButton_Left')[slot]
    attack = ('K', 'Gamepad_FaceButton_Top')[1-slot]
    if blocked:
        send(back, 'press')
        await wait_for(lambda: defender.get_guard() == unreal.FightGuard.STANDING, 'guard')
    launched = attacker.get_last_normal_instance_id()
    send(attack, 'press')
    await wait_for(lambda: attacker.get_last_normal_instance_id() > launched, 'startup')
    send(attack, 'release')
    reaction = state.BLOCKSTUN if blocked else state.HITSTUN
    await wait_for(lambda: defender.get_combat_state() == reaction, 'stun')
    impact = defender.get_last_received_impact()
    duration = impact.blockstun_frames if blocked else impact.hitstun_frames
    deadline = defender.get_stun_end_frame()
    assert deadline == impact.contact.frame + duration and duration == (11 if blocked else 17)
    if blocked:
        assert defender.get_guard() == unreal.FightGuard.STANDING
        send(back, 'release')
    identifier = defender.get_last_normal_instance_id()
    send(reply, 'press')
    await wait_for(lambda: 'LP+@' in defender.get_combat_input_debug(), 'early buffered attack')
    send(reply, 'release')
    await wait_for(lambda: mode.get_combat_frame() >= deadline - 3, 'late buffer window')
    assert defender.get_combat_state() == reaction and defender.get_last_normal_instance_id() == identifier
    assert 'LP+@' not in defender.get_combat_input_debug()
    send(reply, 'press')
    await wait_for(lambda: defender.get_last_normal_instance_id() == identifier + 1, 'first legal attack')
    send(reply, 'release')
    assert defender.get_last_normal_start_frame() == deadline
    await wait_for(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'both idle')
    return {'slot': slot, 'blocked': blocked, 'duration': duration, 'reply_frame_offset': deadline-impact.contact.frame}

rows = [await trial(slot, blocked) for slot in (0, 1) for blocked in (False, True)]
{'world': world.get_path_name(), 'cases': rows}
