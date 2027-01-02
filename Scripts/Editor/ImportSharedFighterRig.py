# Execute through Unreal MCP with PIE stopped. The approved static assets
# supply materials and stay separate from the new skeletal assets.
import json
from pathlib import Path

assert not await call_tool('EditorToolset.EditorAppToolset.IsPIERunning')
project = Path(unreal.Paths.project_dir()).resolve()
source = project / 'art/rigs/SharedFighters'
destination = '/Game/Fight/Characters/Shared/Rig'
assets = unreal.get_editor_subsystem(unreal.EditorAssetSubsystem)
tools = unreal.AssetToolsHelpers.get_asset_tools()
engine_version = unreal.SystemLibrary.get_engine_version()


def existing(folder, name):
    path = f'{folder}/{name}'
    return assets.load_asset(path) if assets.does_asset_exist(path) else None


def import_fbx(name, folder, skeleton=None, *, animation=False, replace_skin=False):
    item = existing(folder, name)
    if item is not None:
        if not replace_skin:
            return item
        assert isinstance(item, unreal.SkeletalMesh) and not animation
        assert item.get_editor_property('skeleton') == skeleton
    options = unreal.FbxImportUI()
    kind = unreal.FBXImportType.FBXIT_ANIMATION if animation else unreal.FBXImportType.FBXIT_SKELETAL_MESH
    options.set_editor_properties({
        'automated_import_should_detect_type': False, 'mesh_type_to_import': kind,
        'original_import_type': kind, 'import_as_skeletal': True,
        'import_mesh': not animation, 'import_animations': animation,
        'import_materials': False, 'import_textures': False, 'create_physics_asset': False,
        'skeleton': skeleton,
    })
    if animation:
        options.anim_sequence_import_data.set_editor_properties({
            'use_default_sample_rate': False, 'custom_sample_rate': 60, 'import_bone_tracks': True,
        })
        import_data = options.anim_sequence_import_data
    else:
        import_data = options.skeletal_mesh_import_data
        import_data.set_editor_property('normal_import_method', unreal.FBXNormalImportMethod.FBXNIM_IMPORT_NORMALS)
    import_data.set_editor_properties({'convert_scene': True, 'convert_scene_unit': True, 'force_front_x_axis': False})
    filename = source / f'{name}.fbx'
    assert filename.is_file(), filename
    task = unreal.AssetImportTask()
    task.set_editor_properties({
        'filename': str(filename), 'destination_path': folder, 'destination_name': name,
        'automated': True, 'save': False, 'replace_existing': replace_skin,
        'factory': unreal.FbxFactory(), 'options': options,
    })
    tools.import_asset_tasks([task])
    kind = unreal.AnimSequence if animation else unreal.SkeletalMesh
    matches = [obj for obj in task.get_objects() if isinstance(obj, kind)]
    assert len(matches) == 1, (name, [obj.get_path_name() for obj in task.get_objects()])
    item = matches[0]
    assert item.get_name() == name, item.get_path_name()
    return item


def reuse_materials(mesh, static_mesh):
    static_slots = static_mesh.get_editor_property('static_materials')
    materials = {slot.material_interface.get_name(): slot.material_interface for slot in static_slots}
    skin_slots = mesh.get_editor_property('materials')
    assert len(skin_slots) == len(materials) == 14
    for slot in skin_slots:
        name = str(slot.get_editor_property('material_slot_name'))
        assert name in materials, (name, list(materials))
        slot.set_editor_property('material_interface', materials.pop(name))
    assert not materials
    mesh.set_editor_property('materials', skin_slots)
    return [slot.material_interface.get_path_name() for slot in skin_slots]


def rig_asset(name, mesh):
    item = existing(destination, name)
    if item is None:
        item = tools.create_asset(name, destination, unreal.IKRigDefinition, unreal.IKRigDefinitionFactory())
    controller = unreal.IKRigController.get_controller(item)
    if controller.get_skeletal_mesh() != mesh:
        assert controller.set_skeletal_mesh(mesh)
    if str(controller.get_retarget_root()) != 'pelvis':
        assert controller.set_retarget_root('pelvis')
    if str(controller.get_root_motion_bone()) != 'root':
        assert controller.set_root_motion_bone('root')
    chain_names = {str(chain.chain_name) for chain in controller.get_retarget_chains()}
    for chain, start, end in CHAINS:
        if chain not in chain_names:
            assert str(controller.add_retarget_chain(chain, start, end, 'None')) == chain
        elif str(controller.get_retarget_chain_start_bone(chain)) != start:
            assert controller.set_retarget_chain_start_bone(chain, start)
        assert str(controller.get_retarget_chain_end_bone(chain)) == end
    assert controller.is_skeletal_mesh_compatible(mesh)
    return item


CHAINS = (
    # Pelvis Motion owns the animated pelvis translation. Putting it in the
    # FK spine chain as well resets that offset to rest height.
    ('Spine', 'spine', 'chest'), ('Head', 'neck', 'head'),
    ('LeftArm', 'clavicle_l', 'hand_l'), ('RightArm', 'clavicle_r', 'hand_r'),
    ('LeftLeg', 'thigh_l', 'toe_l'), ('RightLeg', 'thigh_r', 'toe_r'),
)
static_a = unreal.load_asset('/Game/Fight/Characters/A/Meshes/EsikKiran_Mesh_R02/StaticMeshes/SM_EsikKiran_R02')
static_b = unreal.load_asset('/Game/Fight/Characters/B/Meshes/MuhurBekcisi_Mesh_R01/StaticMeshes/SM_MuhurBekcisi_R01')
assert isinstance(static_a, unreal.StaticMesh) and isinstance(static_b, unreal.StaticMesh)

replace_skin = bool(globals().get('reimport_t043_skins', False))
saved_skeleton = existing(destination, 'SKEL_SharedFighter')
mesh_a = import_fbx('SK_EsikKiran_R01', destination, saved_skeleton, replace_skin=replace_skin)
skeleton = mesh_a.get_editor_property('skeleton')
assert isinstance(skeleton, unreal.Skeleton)
if skeleton.get_name() != 'SKEL_SharedFighter':
    assert assets.rename_asset(skeleton.get_path_name(), f'{destination}/SKEL_SharedFighter')
mesh_b = import_fbx('SK_MuhurBekcisi_R01', destination, skeleton, replace_skin=replace_skin)
assert mesh_b.get_editor_property('skeleton') == skeleton
assert not any(mesh.get_editor_property('physics_asset') for mesh in (mesh_a, mesh_b))
materials = [reuse_materials(a, b) for a, b in ((mesh_a, static_a), (mesh_b, static_b))]

animations = [import_fbx(f'QA_{name}', f'{destination}/QA', skeleton, animation=True)
              for name in ('Idle', 'Walk', 'Jump')]
for animation, length in zip(animations, (1.0, .8, .6), strict=True):
    assert animation.get_editor_property('skeleton') == skeleton
    assert abs(animation.get_play_length() - length) < .005, (animation.get_name(), animation.get_play_length())
    animation.set_editor_property('enable_root_motion', False)
    animation.set_preview_skeletal_mesh(mesh_a)

rig_a = rig_asset('IK_EsikKiran', mesh_a)
rig_b = rig_asset('IK_MuhurBekcisi', mesh_b)
retargeter = existing(destination, 'RTG_SharedFighter_AtoB')
if retargeter is None:
    retargeter = tools.create_asset('RTG_SharedFighter_AtoB', destination, unreal.IKRetargeter, unreal.IKRetargetFactory())
retarget = unreal.IKRetargeterController.get_controller(retargeter)
retarget.set_ik_rig(unreal.RetargetSourceOrTarget.SOURCE, rig_a)
retarget.set_ik_rig(unreal.RetargetSourceOrTarget.TARGET, rig_b)
if retarget.get_num_retarget_ops() == 0:
    retarget.add_default_ops()
retarget.auto_map_chains(unreal.AutoMapChainType.EXACT, True)
chain_map = {chain: str(retarget.get_source_chain(chain)) for chain, _, _ in CHAINS}
assert all(chain == source_chain for chain, source_chain in chain_map.items()), chain_map
validation = retarget.validate_retargeter(mesh_a, mesh_b)
assert validation.is_ready and not validation.errors and not validation.warnings, str(validation)

rig_a_controller = unreal.IKRigController.get_controller(rig_a)
rig_b_controller = unreal.IKRigController.get_controller(rig_b)
reference_checks = {}
for mesh, controller in ((mesh_a, rig_a_controller), (mesh_b, rig_b_controller)):
    root = controller.get_ref_pose_transform_of_bone('root')
    toe = controller.get_ref_pose_transform_of_bone('toe_l')
    bounds = mesh.get_imported_bounds()
    root_scale = (root.scale3d.x, root.scale3d.y, root.scale3d.z)
    height = 2 * bounds.box_extent.z
    assert 178 < height < 183 and abs(bounds.origin.z - bounds.box_extent.z) < .05
    assert 35 < bounds.box_extent.y < 52 and 15 < bounds.box_extent.x < 28
    assert toe.translation.x > 8 and all(abs(scale - 1) < .001 for scale in root_scale)
    reference_checks[mesh.get_name()] = {'height_cm': height, 'root_scale': root_scale,
                                         'toe_forward_x_cm': toe.translation.x}

retarget_folder = f'{destination}/QA/Retargeted'
baked = [existing(retarget_folder, f'{clip.get_name()}_B') for clip in animations]
if not all(baked):
    inputs = unreal.IKRetargetBatchOperationInputs()
    inputs.set_editor_properties({
        'assets_to_retarget': [assets.find_asset_data(clip.get_path_name())
                               for clip, result in zip(animations, baked, strict=True) if result is None],
        'source_mesh': mesh_a, 'target_mesh': mesh_b, 'ik_retarget_asset': retargeter,
        'target_path': retarget_folder, 'suffix': '_B', 'include_referenced_assets': False,
    })
    batch = unreal.IKRetargetBatchOperation.run_batch_retarget_with_results(inputs)
    assert len(batch) == baked.count(None) and all(row.status == unreal.IKRetargetBatchAssetStatus.RETARGETED
                                                  for row in batch), [str(row) for row in batch]
    baked = [existing(retarget_folder, f'{clip.get_name()}_B') for clip in animations]
for origin, copy in zip(animations, baked, strict=True):
    assert isinstance(copy, unreal.AnimSequence) and copy.get_editor_property('skeleton') == skeleton
    assert abs(origin.get_play_length() - copy.get_play_length()) < .005
    copy.set_editor_property('enable_root_motion', False)
    copy.set_preview_skeletal_mesh(mesh_b)

new_assets = [mesh_a, mesh_b, skeleton, *animations, rig_a, rig_b, retargeter, *baked]
assert assets.save_loaded_assets(new_assets, False)
result = {
    'engine_version': engine_version,
    'assets': {item.get_name(): item.get_path_name() for item in new_assets},
    'shared_skeleton': skeleton.get_path_name(),
    'materials_by_fighter': materials,
    'mesh_physics_assets': False,
    'retarget_chain_map': chain_map,
    'reference_checks': reference_checks,
    'retarget_validated_without_warnings': True,
    'retargeted_clips': [clip.get_path_name() for clip in baked],
    'retarget_ops': [str(retarget.get_op_name(index)) for index in range(retarget.get_num_retarget_ops())],
    'clips': {clip.get_name(): {'duration_s': clip.get_play_length(),
                               'frames': unreal.AnimationLibrary.get_num_frames(clip)} for clip in animations},
}
(project / 'Saved/T043/Unreal-import.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
result
