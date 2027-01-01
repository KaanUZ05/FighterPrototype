# Run through Unreal MCP execute_python with PIE stopped.
import csv
from pathlib import Path

assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
with (Path(unreal.Paths.project_dir()) / 'data/special_moves.csv').open(encoding='utf-8', newline='') as seed:
    rows = list(csv.DictReader(seed))
assert sorted((row['fighter'], int(row['slot'])) for row in rows) == [('A', 1), ('A', 2), ('B', 1), ('B', 2)]
assert len({row['move_id'] for row in rows}) == len(rows)
assets = {}
asset_editor = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
asset_class = unreal.load_class(None, '/Script/FighterPrototype.FightSpecialMoves')
for fighter in ('A', 'B'):
    folder = f'/Game/Fight/Characters/{fighter}'
    name = f'DA_Fighter{fighter}Specials'
    path = f'{folder}/{name}'
    definitions = []
    for row in sorted((row for row in rows if row['fighter'] == fighter), key=lambda row: int(row['slot'])):
        definition = unreal.FightSpecialMove()
        for field, value in row.items():
            if field in ('fighter', 'slot'):
                continue
            if field == 'move_id':
                value = unreal.Name(value)
            elif field == 'behavior':
                value = getattr(unreal.FightSpecialBehavior, value)
            elif field == 'attack_level':
                value = getattr(unreal.FightAttackLevel, value)
            else:
                value = int(value) if field.endswith('_frames') or field == 'damage' else float(value)
            definition.set_editor_property(field, value)
        definitions.append(definition)
    if asset_editor.does_asset_exist(path):
        asset = asset_editor.load_asset(path)
        existing = asset.get_editor_property('slots')
        assert len(existing) == len(definitions)
        for before, after in zip(existing, definitions):
            for field in row.keys() - {'fighter', 'slot'}:
                assert before.get_editor_property(field) == after.get_editor_property(field), (path, field)
    else:
        factory = unreal.DataAssetFactory()
        factory.set_editor_property('data_asset_class', asset_class)
        asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, asset_class, factory)
        assert asset
        asset.set_editor_property('slots', definitions)
        assert asset_editor.save_loaded_asset(asset, False)
    assets[fighter] = asset.get_path_name()
assets
