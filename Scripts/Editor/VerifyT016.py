# Run through Unreal MCP execute_python in greybox PIE.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = gs.get_player_controller(world, 0)
a, b = [gs.get_player_pawn(world, i) for i in (0, 1)]
state = unreal.FightCombatState
gs.get_game_mode(world).set_combat_debug_enabled(True)

def send(keys, event):
    for key in keys:
        unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {event}', pc)

async def same_state(expected):
    for _ in range(120):
        states = [fighter.get_combat_state() for fighter in (a, b)]
        if states == [expected, expected]:
            return [str(value) for value in states]
        await asyncio.sleep(0)
    raise AssertionError((expected, states, [fighter.get_combat_input_debug() for fighter in (a, b)]))

idle = await same_state(state.IDLE)
crouch = ('S', 'Gamepad_DPad_Down')
send(crouch, 'press')
crouching = await same_state(state.CROUCH)
send(crouch, 'release')
await same_state(state.IDLE)
jump = ('W', 'Gamepad_FaceButton_Bottom')
send(jump, 'press')
jumping = await same_state(state.JUMP)
send(jump, 'release')
await asyncio.sleep(1.0)
landed = await same_state(state.IDLE)
walk = ('D', 'Gamepad_DPad_Left')
send(walk, 'press')
walking = await same_state(state.WALK)
send(walk, 'release')
await same_state(state.IDLE)
assert a.get_editor_property('shared_stats') == b.get_editor_property('shared_stats')
assert a.get_editor_property('shared_normals') == b.get_editor_property('shared_normals')

relative_capture = 'reports/evidence/T016-Greybox-PIE.png'
capture = (Path(unreal.Paths.project_dir()) / relative_capture).resolve()
unreal.SystemLibrary.execute_console_command(world, f'shot showui filename="{capture.as_posix()}" -nosuffix', pc)
for _ in range(60):
    if capture.is_file():
        break
    await asyncio.sleep(0.035)
{'world': world.get_path_name(), 'idle': idle, 'mirrored_walk': walking,
 'mirrored_crouch': crouching, 'mirrored_jump': jumping, 'landed': landed,
 'viewport_capture': relative_capture if capture.is_file() else None}
