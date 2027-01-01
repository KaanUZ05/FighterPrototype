# Apply the shared combat rules through Unreal MCP with PIE stopped.
import json
from pathlib import Path

folder = '/Game/Fight/Core'
name = 'DA_SharedFighterStats'
assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
rules = json.loads((Path(unreal.Paths.project_dir()) / 'data/combat_rules.json').read_text(encoding='utf-8'))
base = rules['shared_base_stats']
stats_class = unreal.load_class(None, '/Script/FighterPrototype.SharedFighterStats')
assert stats_class
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
asset_path = f'{folder}/{name}'
if assets.does_asset_exist(asset_path):
    asset = assets.load_asset(asset_path)
else:
    factory = unreal.DataAssetFactory()
    factory.set_editor_property('data_asset_class', stats_class)
    asset = unreal.AssetToolsHelpers.get_asset_tools().create_asset(name, folder, stats_class, factory)
assert asset
assert asset.get_class() == stats_class
values = {
    'capsule_radius': float(base['pushbox_capsule_radius_cm']),
    'standing_half_height': float(base['pushbox_capsule_halfheight_cm']),
    'crouching_half_height': float(base['crouching_capsule_halfheight_cm']),
    'forward_walk_speed': float(base['forward_walk_cm_s']),
    'backward_walk_speed': float(base['backward_walk_cm_s']),
    'ground_acceleration': float(base['max_horizontal_acceleration_cm_s2']),
    'jump_apex': float(base['jump_apex_height_cm']),
    'gravity_scale': float(base['gravity_scale']),
    'max_health': rules['max_health'],
    'input_buffer_frames': base['input_buffer_frames'],
}
changed = {}
for property_name, value in values.items():
    prior = asset.get_editor_property(property_name)
    if prior == value:
        continue
    asset.set_editor_property(property_name, value)
    changed[property_name] = {'before': prior, 'after': value}
if changed:
    assert assets.save_loaded_asset(asset, False)
{'asset': asset.get_path_name(), 'values': values, 'changed': changed}
