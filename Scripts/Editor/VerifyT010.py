# Run through Unreal MCP execute_python in greybox PIE.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
p1, p2 = [gs.get_player_controller(world, slot) for slot in (0, 1)]
a, b = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
assert p1 and p2 and a and b and a != b
assert gs.get_player_controller(world, 2) is None
assert p1.get_view_target() == p2.get_view_target()

def command(text):
    unreal.SystemLibrary.execute_console_command(world, text, p1)

def x(fighter):
    return fighter.get_actor_location().x

async def key(name, time=0.34):
    command(f'Fight.TestViewportInput {name} press')
    await asyncio.sleep(time)
    command(f'Fight.TestViewportInput {name} release')
    await asyncio.sleep(0.22)

start_a, start_b = x(a), x(b)
command('Fight.Dummy 1 0.28')
await asyncio.sleep(0.65)
dummy_dx = x(b) - start_b
assert abs(x(a) - start_a) < 0.1 and dummy_dx > 35, (x(a), x(b), dummy_dx)
at_rest_b = x(b)
await asyncio.sleep(0.24)
assert abs(x(b) - at_rest_b) < 0.1
await key('D')
keyboard_dx = x(a) - start_a
assert keyboard_dx > 40 and abs(x(b) - at_rest_b) < 0.1, (keyboard_dx, x(b))
at_rest_a = x(a)
await key('Gamepad_DPad_Left')
button_dx = x(b) - at_rest_b
assert button_dx < -40 and abs(x(a) - at_rest_a) < 0.1, (button_dx, x(a))
axis_start = x(b)
for sample in range(12):
    command('Fight.TestViewportInput Gamepad_LeftX axis 1')
    await asyncio.sleep(0.027)
command('Fight.TestViewportInput Gamepad_LeftX axis 0')
await asyncio.sleep(0.28)
axis_dx = x(b) - axis_start
assert axis_dx > 25 and abs(x(a) - at_rest_a) < 0.1, (axis_dx, x(a), at_rest_a)

z = b.get_actor_location().z
await key('Gamepad_FaceButton_Bottom', 0.12)
jump_dz = b.get_actor_location().z - z
assert jump_dz > 50 and abs(a.get_actor_location().z - z) < 1, jump_dz
await asyncio.sleep(0.9)
capsule = b.get_component_by_class(unreal.CapsuleComponent)
command('Fight.TestViewportInput Gamepad_DPad_Down press')
await asyncio.sleep(0.2)
crouch = capsule.get_unscaled_capsule_half_height()
command('Fight.TestViewportInput Gamepad_DPad_Down release')
await asyncio.sleep(0.2)
assert crouch < capsule.get_unscaled_capsule_half_height(), crouch
rest = x(b)
command('Fight.Dummy -1 0.28')
await asyncio.sleep(0.5)
assert abs(x(b) - rest) < 0.1
{'world': world.get_path_name(), 'local_players': 2, 'shared_camera': True, 'dummy_dx_cm': dummy_dx,
 'keyboard_p1_dx_cm': keyboard_dx, 'pad_button_p2_dx_cm': button_dx, 'pad_axis_p2_dx_cm': axis_dx,
 'pad_jump_p2_sample_cm': jump_dz, 'pad_crouch_half_height_cm': crouch,
 'dummy_rejected_after_gamepad_event': True, 'physical_input_devices': 'NOT RUN'}
