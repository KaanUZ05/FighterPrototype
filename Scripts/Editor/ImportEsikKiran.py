# Run through Unreal MCP with the editor out of PIE.
import json
from pathlib import Path

assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning'), 'Stop PIE before importing'
project = Path(unreal.Paths.project_dir()).resolve()
slot = globals().get('fighter_slot', 'A')
fighter, check_folder = {'A': ('EsikKiran', 'T041'), 'B': ('MuhurBekcisi', 'T042')}[slot]
revision = globals().get('mesh_revision', 'R02' if slot == 'A' else 'R01')
source = project / f'art/meshes/Fighter{slot}/{fighter}_Mesh_{revision}.glb'
output = f'/Game/Fight/Characters/{slot}/Meshes'
import_folder = f'{output}/{source.stem}'
name = f'SM_{fighter}_{revision}'
assert source.is_file(), source
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
existing = assets.list_assets(import_folder) if assets.does_directory_exist(import_folder) else []
retry = bool(globals().get('resume_staged_import', False))
if existing:
    assert retry, 'Choose a clean import folder'
    assert not list((project / f'Content/Fight/Characters/{slot}/Meshes/{source.stem}').rglob('*.uasset')), 'Already on disk'

task = unreal.AssetImportTask()
task.set_editor_property('filename', str(source))
task.set_editor_property('destination_path', output)
task.set_editor_property('destination_name', name)
task.set_editor_property('automated', True)
task.set_editor_property('replace_existing', retry)
task.set_editor_property('save', False)
unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
assert task.get_objects(), 'Interchange did not return any imported assets'
results = [assets.load_asset(path) for path in assets.list_assets(import_folder)]
assert all(results)
meshes = [asset for asset in results if isinstance(asset, unreal.StaticMesh)]
assert len(meshes) == 1, [item.get_path_name() for item in results]
mesh = meshes[0]
if mesh.get_name() != name:
    assert assets.rename_asset(mesh.get_path_name(), f'{import_folder}/StaticMeshes/{name}')

box = mesh.get_bounds()
dimensions = [2 * q for q in (box.box_extent.x, box.box_extent.y, box.box_extent.z)]
floor = box.origin.z - box.box_extent.z
assert 30 < dimensions[0] < 55 and 75 < dimensions[1] < 110 and 178 < dimensions[2] < 183, dimensions
assert abs(floor) < 0.2, floor
mesh_editor = unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
build = mesh_editor.get_lod_build_settings(mesh, 0)
build.set_editor_property('recompute_tangents', False)
build.set_editor_property('use_high_precision_tangent_basis', True)
build.set_editor_property('use_full_precision_u_vs', True)
mesh_editor.set_lod_build_settings(mesh, 0, build)
uv_channels = mesh_editor.get_num_uv_channels(mesh, 0)
triangles = mesh.get_num_triangles(0)
nanite_triangles = mesh.get_num_nanite_triangles()
assert uv_channels >= 1 and max(nanite_triangles, triangles) > 50000, (uv_channels, triangles, nanite_triangles)
if mesh_editor.get_simple_collision_count(mesh) > 0:
    assert mesh_editor.remove_collisions(mesh)
collision_count = mesh_editor.get_simple_collision_count(mesh)
slots = [slot.material_interface for slot in mesh.get_editor_property('static_materials')]
assert len(slots) >= 10 and all(slots), len(slots)
assert collision_count == 0
assert assets.save_loaded_assets(results, False)

result = {
    'source': source.relative_to(project).as_posix(),
    'asset': mesh.get_path_name(),
    'dimensions_cm': dimensions,
    'sole_z_cm': floor,
    'triangles_render_fallback_lod0': triangles,
    'triangles_nanite': nanite_triangles,
    'uv_channels_lod0': uv_channels,
    'imported_tangents_preserved': not mesh_editor.get_lod_build_settings(mesh, 0).recompute_tangents,
    'simple_collision_shapes': collision_count,
    'material_slots': [material.get_path_name() for material in slots],
    'packages': [{'path': item.get_path_name(), 'class': item.get_class().get_name()} for item in results],
}
path = project / f'Saved/{check_folder}/Unreal-import.json'
if revision != 'R01':
    path = path.parent / revision / path.name
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
result
