# Measure both input routes in a live greybox PIE session.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = gs.get_player_controller(world, 0)
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
movements = [f.get_component_by_class(unreal.CharacterMovementComponent) for f in fighters]
stats = fighters[0].get_editor_property('shared_stats')
assert stats == fighters[1].get_editor_property('shared_stats')
apex_target = stats.get_editor_property('jump_apex')
gravity_scale = stats.get_editor_property('gravity_scale')
assert all(m.gravity_scale == gravity_scale for m in movements)

def jump_keys(edge):
    for key in ('W', 'Gamepad_FaceButton_Bottom'):
        unreal.SystemLibrary.execute_console_command(world, f'Fight.TestViewportInput {key} {edge}', pc)

async def wait_grounded():
    for _ in range(200):
        if all(m.is_moving_on_ground() for m in movements):
            return
        await asyncio.sleep(0)
    raise AssertionError('Both fighters should be grounded')

async def sample_jump():
    await wait_grounded()
    start_z = [f.get_actor_location().z for f in fighters]
    takeoff = [None, None]
    landed = [None, None]
    apex = [0.0, 0.0]
    jump_keys('press')
    for _ in range(300):
        clock = gs.get_time_seconds(world)
        for i, (fighter, movement) in enumerate(zip(fighters, movements)):
            location = fighter.get_actor_location()
            assert abs(location.y) < 0.01
            if movement.is_falling():
                if takeoff[i] is None:
                    takeoff[i] = clock
                apex[i] = max(apex[i], location.z - start_z[i])
            elif takeoff[i] is not None and landed[i] is None:
                assert abs(location.z - start_z[i]) < 1
                landed[i] = clock
        if all(t is not None for t in landed):
            break
        await asyncio.sleep(0)
    jump_keys('release')
    assert all(t is not None for t in landed)
    air = [b - a for a, b in zip(takeoff, landed)]
    assert abs(air[0] - air[1]) < 0.034
    assert all(abs(z - apex_target) < 5 for z in apex), apex
    await asyncio.sleep(0.1)
    return {'air_seconds': air, 'apex_cm': apex}

samples = [await sample_jump() for _ in range(3)]
{'world': world.get_path_name(), 'gravity_scale': gravity_scale, 'target_apex_cm': apex_target,
 'jump_launch_speed_cm_s': [m.jump_z_velocity for m in movements], 'samples': samples}
