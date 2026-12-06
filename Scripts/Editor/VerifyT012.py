# Run through Unreal MCP execute_python at the beginning of a greybox PIE cycle.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
controllers = [gs.get_player_controller(world, slot) for slot in (0, 1)]
a, b = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
assert a and b and a != b
assert gs.get_player_controller(world, 2) is None
mode = gs.get_game_mode(world)
for controller in controllers:
    mode.restart_player(controller)
assert [gs.get_player_pawn(world, slot) for slot in (0, 1)] == [a, b]
assert len(gs.get_all_actors_of_class(world, a.get_class())) == 2
cameras = [controller.get_view_target() for controller in controllers]
assert cameras[0] == cameras[1] and cameras[0].get_class().get_name() == 'FightCameraActor'
assert cameras[0].get_actor_forward_vector().y < -0.99

initial = [fighter.get_actor_location() for fighter in (a, b)]
assert abs(initial[0].x + 220) < 0.1 and abs(initial[1].x - 220) < 0.1
assert all(abs(location.y) < 0.01 for location in initial)
assert a.get_actor_forward_vector().x > 0.99 and b.get_actor_forward_vector().x < -0.99
a.set_actor_location(initial[1], False, True)
b.set_actor_location(initial[0], False, True)
await asyncio.sleep(0.15)
assert a.get_actor_forward_vector().x < -0.99 and b.get_actor_forward_vector().x > 0.99
a.set_actor_location(initial[0], False, True)
b.set_actor_location(initial[1], False, True)
await asyncio.sleep(0.15)
assert a.get_actor_forward_vector().x > 0.99 and b.get_actor_forward_vector().x < -0.99
{'world': world.get_path_name(), 'local_players': 2, 'fighters_after_restart': 2,
 'shared_camera': True, 'automatic_facing': True, 'spawn_x_cm': [initial[0].x, initial[1].x]}
