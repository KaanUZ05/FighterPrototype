# Run through Unreal MCP execute_python in greybox PIE.
import csv
from pathlib import Path

world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
fighters = [unreal.GameplayStatics.get_player_pawn(world, i) for i in (0, 1)]
assert fighters[0].get_editor_property('shared_stats') == fighters[1].get_editor_property('shared_stats')
assert [fighter.get_editor_property('health') for fighter in fighters] == [1000, 1000]
first, second = [fighter.get_editor_property('shared_normals') for fighter in fighters]
assert first and first == second
assert first.get_path_name() == '/Game/Fight/Core/DA_SharedNormalMoves.DA_SharedNormalMoves'
fields = {'StartupFrames': 'startup_frames', 'ActiveFrames': 'active_frames',
          'RecoveryFrames': 'recovery_frames', 'Damage': 'damage', 'HitstunFrames': 'hitstun_frames',
          'BlockstunFrames': 'blockstun_frames', 'RangeCm': 'range_cm',
          'HitboxWidthCm': 'hitbox_width_cm', 'HitboxHeightCm': 'hitbox_height_cm'}
moves = {str(move.input_label): move for move in first.moves}
with (Path(unreal.Paths.project_dir()) / 'data/shared_normals.csv').open(encoding='utf-8', newline='') as seed:
    rows = list(csv.DictReader(seed))
assert len(first.moves) == len(moves) == len(rows)
for row in rows:
    move = moves[row['Input']]
    assert move.attack_level == getattr(unreal.FightAttackLevel, row['AttackLevel'].upper())
    assert move.stance == getattr(unreal.FightNormalStance, row['Stance'].upper())
    assert move.notes == row['Notes']
    assert all(move.get_editor_property(prop) == float(row[column]) for column, prop in fields.items())

original, edited = list(first.moves), list(first.moves)
edited[0].set_editor_property('damage', original[0].damage + 1)
# Change on the game thread, read through both references, and restore without a package edit.
notify = unreal.PropertyAccessChangeNotifyMode.NEVER
try:
    first.set_editor_property('moves', edited, notify)
    assert all(fighter.get_editor_property('shared_normals').moves[0].damage == edited[0].damage for fighter in fighters)
finally:
    first.set_editor_property('moves', original, notify)
assert first.moves[0].damage == second.moves[0].damage == original[0].damage
{'world': world.get_path_name(), 'shared_asset': first.get_path_name(), 'csv_rows': rows,
 'same_object': True, 'shared_locomotion_and_health_retained': True,
 'in_memory_edit_seen_by_both_and_restored': True}
