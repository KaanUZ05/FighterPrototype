# Run through Unreal MCP in a clean greybox PIE session.
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
fighters = [unreal.GameplayStatics.get_player_pawn(world, i) for i in (0, 1)]
stats = [fighter.get_editor_property('shared_stats') for fighter in fighters]
normals = [fighter.get_editor_property('shared_normals') for fighter in fighters]
specials = [fighter.get_editor_property('special_moves') for fighter in fighters]
assert stats[0] and stats[0] == stats[1] and normals[0] and normals[0] == normals[1]
assert all(specials) and specials[0] != specials[1]
slots = [asset.get_editor_property('slots') for asset in specials]
assert all(len(moves) == 2 for moves in slots)
assert [[str(move.move_id) for move in moves] for moves in slots] == [
    ['LungeStrike', 'ArcPulse'], ['EnergyBolt', 'DelayedSigil']]
assert [fighter.get_health() for fighter in fighters] == [1000, 1000]
{'world': world.get_path_name(), 'shared_stats': stats[0].get_path_name(),
 'shared_normals': normals[0].get_path_name(), 'special_assets': [asset.get_path_name() for asset in specials],
 'slots': [[str(move.move_id) for move in moves] for moves in slots]}
