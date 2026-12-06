# Run through Unreal MCP execute_python in greybox PIE.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, i) for i in (0, 1)]
a, b = fighters
state = unreal.FightCombatState
mode.set_combat_debug_enabled(True)
normals = a.get_editor_property('shared_normals')
assert normals == b.get_editor_property('shared_normals')
assert a.get_editor_property('shared_stats') == b.get_editor_property('shared_stats')
moves = {str(move.input_label): move for move in normals.get_editor_property('moves')}

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, pc)

def send(keys, event):
    for key in keys:
        command(f'Fight.TestViewportInput {key} {event}')

def ids():
    return [fighter.get_last_normal_instance_id() for fighter in fighters]

def states():
    return [fighter.get_combat_state() for fighter in fighters]

def gap():
    return abs(a.get_actor_location().x - b.get_actor_location().x)

async def wait_for(check):
    for _ in range(600):
        if check():
            return
        await asyncio.sleep(0)
    raise AssertionError((mode.get_combat_frame(), ids(), states(), gap(),
                          [fighter.get_combat_input_debug() for fighter in fighters]))

walk = ('D', 'Gamepad_DPad_Left')
send(walk, 'press')
await wait_for(lambda: gap() <= 104.0)
send(walk, 'release')
await wait_for(lambda: states() == [state.IDLE, state.IDLE])
close_range = gap()
assert 75.0 <= close_range <= 105.0, close_range

cases = (
    ('LP', ('J', 'Gamepad_FaceButton_Left')),
    ('HP', ('K', 'Gamepad_FaceButton_Top')),
    ('LK', ('U', 'Gamepad_FaceButton_Right')),
    ('HK', ('I', 'Gamepad_RightShoulder')),
)
timelines = {}
for expected_id, (label, keys) in enumerate(cases, 1):
    move = moves[label]
    startup, active, recovery = move.startup_frames, move.active_frames, move.recovery_frames
    length = startup + active + recovery
    send(keys, 'press')
    await wait_for(lambda: ids() == [expected_id, expected_id])
    send(keys, 'release')
    starts = [fighter.get_last_normal_start_frame() for fighter in fighters]
    assert starts[0] == starts[1], (label, starts)
    assert all(fighter.get_last_normal() == move.move for fighter in fighters), label
    phase_frames = {'startup': set(), 'active': set(), 'recovery': set()}
    while mode.get_combat_frame() < starts[0] + length:
        elapsed = mode.get_combat_frame() - starts[0]
        if elapsed < startup:
            phase, expected_state, offset = 'startup', state.NORMAL_STARTUP, 0
        elif elapsed < startup + active:
            phase, expected_state, offset = 'active', state.NORMAL_ACTIVE, startup
        else:
            phase, expected_state, offset = 'recovery', state.NORMAL_RECOVERY, startup + active
        counters = [fighter.get_normal_phase_frame() for fighter in fighters]
        assert states() == [expected_state, expected_state] and counters == [elapsed - offset] * 2, (label, elapsed, states(), counters)
        phase_frames[phase].add(counters[0])
        await asyncio.sleep(0)
    assert all(phase_frames.values()), (label, phase_frames)
    assert ids() == [expected_id, expected_id] and states() == [state.IDLE, state.IDLE]
    timelines[label] = {'bindings': keys, 'instance_ids': ids(), 'start_frames': starts,
                        'declared_phase_lengths': [startup, active, recovery],
                        'mirrored_phase_counters_seen': {name: sorted(values) for name, values in phase_frames.items()}}

# Hold HK as P1 and submit other presses in its early recovery. Their six-frame
# lifetime expires well before this 19-frame recovery ends.
send(('I',), 'press')
await wait_for(lambda: ids() == [5, 4])
await wait_for(lambda: a.get_combat_state() == state.NORMAL_RECOVERY)
send(('J',), 'press')
await wait_for(lambda: 'LP+@' in a.get_combat_input_debug())
send(('J',), 'release')
send(('K',), 'press')
await wait_for(lambda: 'HP+@' in a.get_combat_input_debug())
send(('K',), 'release')
spam_trace = a.get_combat_input_debug()
await wait_for(lambda: a.get_combat_state() == state.IDLE)
last = mode.get_combat_frame()
await wait_for(lambda: mode.get_combat_frame() >= last + 8)
assert ids() == [5, 4], ids()
send(('I',), 'release')

# A fresh P2 press shortly before recovery ends can execute on the first legal frame.
send(('Gamepad_RightShoulder',), 'press')
await wait_for(lambda: ids() == [5, 5])
send(('Gamepad_RightShoulder',), 'release')
hk = moves['HK']
hk_end = b.get_last_normal_start_frame() + hk.startup_frames + hk.active_frames + hk.recovery_frames
await wait_for(lambda: mode.get_combat_frame() >= hk_end - 4)
assert b.get_combat_state() == state.NORMAL_RECOVERY
send(('Gamepad_FaceButton_Left',), 'press')
await wait_for(lambda: 'LP+@' in b.get_combat_input_debug())
assert b.get_last_normal_instance_id() == 5
send(('Gamepad_FaceButton_Left',), 'release')
await wait_for(lambda: b.get_last_normal_instance_id() == 6)
assert b.get_last_normal() == moves['LP'].move and b.get_last_normal_start_frame() == hk_end and a.get_last_normal_instance_id() == 5
buffered_started = b.get_last_normal_start_frame()
await wait_for(lambda: states() == [state.IDLE, state.IDLE])

assert [fighter.get_editor_property('health') for fighter in fighters] == [1000, 1000]
send(cases[3][1], 'press')
await wait_for(lambda: ids() == [6, 7])
assert states() == [state.NORMAL_STARTUP, state.NORMAL_STARTUP]
assert gs.set_game_paused(world, True)
relative_capture = 'reports/evidence/T017-Greybox-PIE.png'
capture = (Path(unreal.Paths.project_dir()) / relative_capture).resolve()
try:
    command(f'shot showui filename="{capture.as_posix()}" -nosuffix')
    for _ in range(60):
        if capture.is_file():
            break
        await asyncio.sleep(0.035)
finally:
    assert gs.set_game_paused(world, False)
    send(cases[3][1], 'release')

{'world': world.get_path_name(), 'close_range_center_gap_cm': close_range, 'mirrored_moves': timelines,
 'recovery_spam_trace': spam_trace, 'ids_after_recovery_spam_and_hold': [5, 4],
 'queued_P2_LP_started_on_first_legal_frame': buffered_started,
 'health_after_attacks': [1000, 1000], 'viewport_capture': relative_capture if capture.is_file() else None}
