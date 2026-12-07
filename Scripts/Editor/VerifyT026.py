# Run through Unreal MCP in a clean greybox PIE session.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
controllers = [gs.get_player_controller(world, i) for i in (0, 1)]
pc = controllers[0]
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
starts = [f.get_actor_location() for f in fighters]
state = unreal.FightCombatState
camera = pc.get_view_target()
hp = 1000
heavy = ('I', 'Gamepad_RightShoulder')
asset = fighters[0].get_editor_property('shared_normals')
damage = next(m.damage for m in asset.get_editor_property('moves') if str(m.input_label) == 'HK')
events = []

def on_ko(winner, frame):
    events.append({'winner': str(winner), 'frame': frame})

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

def send(key, event):
    command(f'Fight.TestViewportInput {key} {event}')

async def wait_for(check, label):
    for _ in range(1000):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_combat_frame(), [f.get_health() for f in fighters],
                          [f.get_combat_input_debug() for f in fighters]))

async def wait_frames(n):
    target = mode.get_combat_frame() + n
    await wait_for(lambda: mode.get_combat_frame() >= target, 'elapsed frames')

async def idle():
    await wait_for(lambda: all(f.get_combat_state() == state.IDLE for f in fighters), 'both idle')

async def capture_ko():
    mode.set_combat_debug_enabled(True)
    await asyncio.sleep(0.25)
    relative = 'reports/evidence/T026-KO-PIE.png'
    capture = (Path(unreal.Paths.project_dir()) / relative).resolve()
    previous = capture.stat().st_mtime_ns if capture.exists() else None
    command(f'shot showui filename="{capture.as_posix()}" -nosuffix')
    for _ in range(60):
        if capture.exists() and capture.stat().st_mtime_ns != previous:
            return relative
        await asyncio.sleep(0.035)
    return None

async def round_ko(slot, number):
    attacker, defender = fighters[slot], fighters[1-slot]
    key = heavy[slot]
    hits = 0
    while not mode.is_round_ended():
        for i, f in enumerate(fighters):
            f.set_actor_location(unreal.Vector(-44 if i == 0 else 44, 0, starts[i].z), False, True)
        await wait_frames(2)
        instance = attacker.get_last_normal_instance_id()
        before = defender.get_health()
        send(key, 'press')
        await wait_for(lambda: attacker.get_last_normal_instance_id() == instance + 1, 'HK startup')
        if before > damage:
            send(key, 'release')
        await wait_for(lambda: defender.get_health() < before, 'HK contact')
        assert defender.get_health() == max(0, before - damage)
        assert defender.get_last_received_impact().damage == min(damage, before)
        hits += 1
        if defender.get_health() > 0:
            await idle()
    assert mode.get_round_ko_count() == len(events) == number
    assert str(mode.get_round_winner()) == events[-1]['winner'] == ('FighterA', 'FighterB')[slot]
    assert defender.get_combat_state() == state.KO and attacker.get_combat_state() == state.IDLE
    assert attacker.get_health() == hp and defender.get_health() == 0
    return {'winner': events[-1]['winner'], 'round': number, 'hits': hits,
            'final_damage': defender.get_last_received_impact().damage, 'ko_frame': events[-1]['frame']}

async def reset(slot):
    ended_ids = [f.get_last_normal_instance_id() for f in fighters]
    send('D', 'press')
    send('J' if slot != 0 else 'Gamepad_FaceButton_Left', 'press')
    await wait_frames(12)
    assert ended_ids == [f.get_last_normal_instance_id() for f in fighters]
    assert mode.get_round_ko_count() == len(events)
    command('Fight.ResetRound')
    assert not mode.is_round_ended() and mode.get_hitstop_remaining() == 0
    await wait_frames(12)
    assert [f.get_health() for f in fighters] == [hp, hp]
    assert [f.get_last_normal_instance_id() for f in fighters] == [0, 0]
    assert [f.get_contact_count() for f in fighters] == [0, 0]
    assert all(f.get_last_received_impact().contact.instance_id == 0 for f in fighters)
    assert all(f.get_stun_end_frame() == 0 and f.get_combat_state() == state.IDLE for f in fighters)
    assert all('Neutral held=0x0' in f.get_combat_input_debug() for f in fighters)
    assert [gs.get_player_pawn(world, i) for i in (0, 1)] == fighters
    assert all(c.get_view_target() == camera for c in controllers)
    positions = [f.get_actor_location() for f in fighters]
    assert all(abs(p.x-s.x) < 0.1 and abs(p.y) < 0.001 and abs(p.z-s.z) < 1 for p, s in zip(positions, starts))
    assert fighters[0].get_actor_forward_vector().x > 0.99 and fighters[1].get_actor_forward_vector().x < -0.99
    send('D', 'release')
    send('J' if slot != 0 else 'Gamepad_FaceButton_Left', 'release')
    send(heavy[slot], 'release')
    if hasattr(mode, 'get_match_phase'):
        await wait_for(lambda: mode.get_match_phase() == unreal.FightMatchPhase.FIGHTING, 'next round opens')
    await wait_frames(3)
    send(heavy[slot], 'press')
    await wait_for(lambda: fighters[slot].get_last_normal_instance_id() == 1, 'fresh action after reset')
    send(heavy[slot], 'release')
    await idle()
    return [p.x for p in positions]

delegate = mode.get_editor_property('on_round_ko')
delegate.add_callable(on_ko)
try:
    assert not mode.reset_round()
    first = await round_ko(0, 1)
    shot = await capture_ko()
    first['reset_spawn_x'] = await reset(0)
    second = await round_ko(1, 2)
    second['reset_spawn_x'] = await reset(1)
finally:
    delegate.remove_callable(on_ko)
assert len(events) == 2 and mode.get_round_ko_count() == 2
{'world': world.get_path_name(), 'rounds': [first, second], 'delegate_events': events, 'screenshot': shot}
