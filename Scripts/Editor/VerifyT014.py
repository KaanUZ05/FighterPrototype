# Run through Unreal MCP execute_python in greybox PIE.
gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
mode = gs.get_game_mode(world)
mode.set_combat_debug_enabled(True)
first = mode.get_combat_frame()
await asyncio.sleep(0.25)
before_pause = mode.get_combat_frame()
assert before_pause > first
assert gs.set_game_paused(world, True)
try:
    await asyncio.sleep(0.3)
    frozen = mode.get_combat_frame()
    assert frozen == before_pause, (frozen, before_pause)
finally:
    assert gs.set_game_paused(world, False)
await asyncio.sleep(0.25)
after = mode.get_combat_frame()
assert after > frozen
assert gs.get_player_pawn(world, 0).get_editor_property('shared_normals') == gs.get_player_pawn(world, 1).get_editor_property('shared_normals')
{'world': world.get_path_name(), 'start_frame': first, 'pause_frame': before_pause, 'frozen_frame': frozen,
 'resumed_frame': after, 'shared_normals_retained': True}
