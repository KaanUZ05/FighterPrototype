# Run through Unreal MCP execute_python in the project editor.
import csv
from pathlib import Path

folder = '/Game/Fight/Core'
name = 'DA_SharedNormalMoves'
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
assert not await call_tool('EditorToolset.AssetToolset.Exists', path=f'{folder}/{name}')
ids = {'LightPunch': ('LP', unreal.FightNormal.LIGHT_PUNCH),
       'HeavyPunch': ('HP', unreal.FightNormal.HEAVY_PUNCH),
       'LightKick': ('LK', unreal.FightNormal.LIGHT_KICK),
       'HeavyKick': ('HK', unreal.FightNormal.HEAVY_KICK)}
fields = {'StartupFrames': 'startup_frames', 'ActiveFrames': 'active_frames',
          'RecoveryFrames': 'recovery_frames', 'Damage': 'damage',
          'HitstunFrames': 'hitstun_frames', 'BlockstunFrames': 'blockstun_frames',
          'RangeCm': 'range_cm', 'HitboxWidthCm': 'hitbox_width_cm', 'HitboxHeightCm': 'hitbox_height_cm'}
with (Path(unreal.Paths.project_dir()) / 'data/shared_normals.csv').open(encoding='utf-8', newline='') as seed:
    rows = list(csv.DictReader(seed))
assert len(rows) == len(ids) and {row['MoveId'] for row in rows} == ids.keys()
moves = []
for row in rows:
    label, move_id = ids[row['MoveId']]
    assert label == row['Input']
    move = unreal.FightNormalMove()
    move.set_editor_property('move', move_id)
    move.set_editor_property('input_label', unreal.Name(label))
    move.set_editor_property('attack_level', getattr(unreal.FightAttackLevel, row['AttackLevel'].upper()))
    move.set_editor_property('notes', row['Notes'])
    for column, prop in fields.items():
        number = float(row[column]) if column.endswith('Cm') else int(row[column])
        assert number >= 0 and (column != 'ActiveFrames' or number > 0)
        move.set_editor_property(prop, number)
    moves.append(move)

asset_class = unreal.load_class(None, '/Script/FighterPrototype.SharedNormalMoves')
factory = unreal.DataAssetFactory()
factory.set_editor_property('data_asset_class', asset_class)
asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, asset_class, factory)
assert asset
asset.set_editor_property('moves', moves)
assert unreal.get_editor_subsystem(unreal.EditorAssetSubsystem).save_loaded_asset(asset, False)
{'asset': asset.get_path_name(), 'moves': len(moves)}
