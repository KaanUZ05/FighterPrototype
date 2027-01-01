# Run through Unreal MCP in a clean greybox PIE session.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
controllers = [gs.get_player_controller(world, i) for i in (0, 1)]
pc = controllers[0]
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
a, b = fighters
camera = pc.get_view_target()
hud = mode.get_fight_hud()
phase = unreal.FightMatchPhase
state = unreal.FightCombatState
button = hud.get_menu_action_button()

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

def send(key, edge):
    command(f'Fight.TestViewportInput {key} {edge}')

def tap(key):
    send(key, 'press')
    send(key, 'release')

async def until(check, label):
    for _ in range(1800):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((label, mode.get_match_phase(), mode.get_combat_frame(), hud.get_displayed_menu_title()))

async def frames(count):
    target = mode.get_combat_frame() + count
    await until(lambda: mode.get_combat_frame() >= target, 'frames')

def score():
    return [mode.get_round_wins(i) for i in (0, 1)]

async def shot(name):
    relative = f'reports/evidence/{name}.png'
    path = (Path(unreal.Paths.project_dir()) / relative).resolve()
    previous = path.stat().st_mtime_ns if path.exists() else None
    await asyncio.sleep(0.25)
    command(f'shot showui filename="{path.as_posix()}" -nosuffix')
    for _ in range(60):
        if path.exists() and path.stat().st_mtime_ns != previous:
            return relative
        await asyncio.sleep(0.035)
    raise AssertionError(f'No new screenshot {relative}')

async def pause_cycle(use_button):
    await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'live round')
    tap('Escape')
    assert mode.is_match_paused() and hud.get_displayed_menu_title() == 'Paused'
    snapshot = (mode.get_combat_frame(), mode.get_round_frames_remaining(), [f.get_actor_location().x for f in fighters])
    attack = a.get_last_normal_instance_id()
    send('J', 'press')
    command('Fight.TestViewportInput Gamepad_LeftX axis 1')
    capture = await shot('T029-Pause-PIE') if not use_button else None
    await asyncio.sleep(0.2)
    assert snapshot == (mode.get_combat_frame(), mode.get_round_frames_remaining(), [f.get_actor_location().x for f in fighters])
    if use_button:
        button.get_editor_property('on_clicked').broadcast()
    else:
        tap('Escape')
    assert not mode.is_match_paused() and hud.get_displayed_menu_title() == ''
    await frames(12)
    assert a.get_last_normal_instance_id() == attack and abs(b.get_actor_location().x - snapshot[2][1]) < 0.1
    send('J', 'release')
    command('Fight.TestViewportInput Gamepad_LeftX axis 0')
    await frames(3)
    send('J', 'press')
    await until(lambda: a.get_last_normal_instance_id() == attack+1, 'fresh press after resume')
    send('J', 'release')
    await until(lambda: a.get_combat_state() == state.IDLE, 'recovery')
    return capture

async def win_round(slot):
    await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'ready')
    for i, fighter in enumerate(fighters):
        fighter.set_actor_location(unreal.Vector(-44 if i == 0 else 44, 0, fighter.get_actor_location().z), False, True)
    await frames(2)
    attack = fighters[slot].get_last_normal_instance_id()
    key = ('K', 'Gamepad_FaceButton_Top')[slot]
    send(key, 'press')
    await until(lambda: fighters[slot].get_last_normal_instance_id() == attack+1, 'hit starts')
    send(key, 'release')
    await until(lambda: fighters[1-slot].get_health() == 935, 'HP lead')
    command('Fight.TestRoundFrames 3')
    await until(mode.is_round_ended, 'timeout')

async def reset_match(use_button):
    ids = [f.get_last_normal_instance_id() for f in fighters]
    assert max(ids) > 0
    send('J', 'press')
    if use_button:
        button.get_editor_property('on_clicked').broadcast()
    else:
        tap('Enter')
    assert mode.get_match_phase() == phase.COUNTDOWN
    assert mode.get_round_number() == 1 and score() == [0, 0]
    assert mode.get_round_ko_count() == 0 and mode.get_hitstop_remaining() == 0
    assert [f.get_health() for f in fighters] == [1000, 1000]
    assert [f.get_last_normal_instance_id() for f in fighters] == [0, 0]
    assert all(f.get_contact_count() == 0 and f.get_last_received_impact().contact.instance_id == 0 for f in fighters)
    assert hud == mode.get_fight_hud() and hud.get_displayed_seconds() == 99 and hud.get_displayed_cue() == ''
    assert all(c.get_view_target() == camera for c in controllers)
    assert [gs.get_player_pawn(world, i) for i in (0, 1)] == fighters
    assert all(abs(f.get_actor_location().x - (-220 if i == 0 else 220)) < 0.1 for i, f in enumerate(fighters))
    await until(lambda: mode.get_match_phase() == phase.FIGHTING, 'fresh match opens')
    await frames(8)
    assert a.get_last_normal_instance_id() == 0
    send('J', 'release')
    await frames(3)

pause_capture = await pause_cycle(False)
for _ in range(2):
    await win_round(0)
assert score() == [2, 0] and hud.get_displayed_menu_title() == 'Fighter A wins the match'
match_capture = await shot('T029-MatchResult-PIE')
await reset_match(True)
await pause_cycle(True)
for _ in range(2):
    await win_round(1)
assert score() == [0, 2] and hud.get_displayed_menu_title() == 'Fighter B wins the match'
await reset_match(False)
{'world': world.get_path_name(), 'pause_resume_cycles': 2, 'winner_scores': [[2, 0], [0, 2]],
 'rematches': ['UMG button', 'Enter'], 'same_pawns_camera_and_hud': True,
 'pause_screenshot': pause_capture, 'result_screenshot': match_capture}
