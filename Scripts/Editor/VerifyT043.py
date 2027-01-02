# Measure and visually inspect the shared animation workflow in transient PIE.
from pathlib import Path

from math import sqrt

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert 'UEDPIE_' in world.get_path_name()
pc = gs.get_player_controller(world, 0)
folder = Path(probe_output_dir)
project = Path(unreal.Paths.project_dir()).resolve()
root = '/Game/Fight/Characters/Shared/Rig'
skeletal_assets = [unreal.load_asset(f'{root}/{name}') for name in ('SK_EsikKiran_R01', 'SK_MuhurBekcisi_R01')]
shared_skeleton = unreal.load_asset(f'{root}/SKEL_SharedFighter')
assert all(mesh.get_editor_property('skeleton') == shared_skeleton for mesh in skeletal_assets)

fighters = [gs.get_player_pawn(world, index) for index in (0, 1)]
assert fighters[0].get_editor_property('shared_stats') == fighters[1].get_editor_property('shared_stats')
assert fighters[0].get_editor_property('shared_normals') == fighters[1].get_editor_property('shared_normals')
gs.get_game_mode(world).get_fight_hud().remove_from_parent()
components = []
for fighter, mesh in zip(fighters, skeletal_assets, strict=True):
    for capsule_art in fighter.get_components_by_class(unreal.StaticMeshComponent):
        capsule_art.set_visibility(False)
    component = fighter.get_component_by_class(unreal.SkeletalMeshComponent)
    assert component
    component.set_skeletal_mesh_asset(mesh)
    component.set_absolute(True, True, True)
    component.set_world_scale3d(unreal.Vector(1, 1, 1))
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    component.set_visibility(True)
    component.set_editor_property('visibility_based_anim_tick_option',
                                  unreal.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES)
    assert component.get_num_bones() == 22, component.get_num_bones()
    components.append(component)

camera = next(actor for actor in gs.get_all_actors_of_class(world, unreal.CameraActor)
              if actor.get_actor_label() == 'StageInspectionCamera')
camera_component = camera.get_component_by_class(unreal.CameraComponent)
camera_component.set_mobility(unreal.ComponentMobility.MOVABLE)
camera_component.set_editor_property('constrain_aspect_ratio', True)
camera_component.set_editor_property('aspect_ratio', 16.0 / 9.0)
camera_component.set_editor_property('ortho_width', 407)
light = next(iter(gs.get_all_actors_of_class(world, unreal.DirectionalLight)))
light.get_component_by_class(unreal.DirectionalLightComponent).set_mobility(unreal.ComponentMobility.MOVABLE)
pc.set_view_target_with_blend(camera, 0.0)
assert pc.get_view_target() == camera


def setup_view(profile=False):
    locations = ((-83, 0, 0), (83, 0, 0)) if profile else ((0, 74, 0), (0, -74, 0))
    for component, location in zip(components, locations, strict=True):
        component.set_world_location_and_rotation(unreal.Vector(*location), unreal.Rotator(), False, True)
    camera_position, yaw = ((0, 500, 93), -90) if profile else ((500, 0, 93), 180)
    assert camera.set_actor_location_and_rotation(unreal.Vector(*camera_position), unreal.Rotator(yaw=yaw), False, True)
    light.set_actor_rotation(unreal.Rotator(pitch=-35, yaw=yaw - 28), False)


def components_positions(component, names):
    return {name: component.get_socket_transform(name, unreal.RelativeTransformSpace.RTS_COMPONENT).translation
            for name in names}


def norm(vector):
    return sqrt(vector.x * vector.x + vector.y * vector.y + vector.z * vector.z)


async def seek(seconds):
    for component in components:
        component.set_position(seconds, False)
    await asyncio.sleep(.04)


async def capture(label):
    file = folder / f'T043-Unreal-{label}.png'
    prior = file.stat().st_mtime_ns if file.is_file() else None
    await asyncio.sleep(.25)
    unreal.SystemLibrary.execute_console_command(world, f'shot filename="{file.as_posix()}" -nosuffix', pc)
    for _ in range(100):
        if file.is_file() and file.stat().st_mtime_ns != prior:
            return file.relative_to(project).as_posix() if file.is_relative_to(project) else file.as_posix()
        await asyncio.sleep(.03)
    raise AssertionError(f'No new screenshot at {file}')


names = ('root', 'pelvis', 'chest', 'upperarm_l', 'upperarm_r', 'forearm_l', 'forearm_r',
         'hand_l', 'hand_r', 'thigh_l', 'thigh_r', 'shin_l', 'shin_r', 'foot_l', 'foot_r', 'toe_l', 'toe_r')
limbs = [(f'{start}_{side}', f'{end}_{side}') for side in ('l', 'r')
         for start, end in (('upperarm', 'forearm'), ('forearm', 'hand'), ('thigh', 'shin'), ('shin', 'foot'))]
setup_view()
await asyncio.sleep(.10)
rest = [components_positions(component, names) for component in components]
assert all(item['toe_l'].x > 8 and abs(item['root'].z) < .01 for item in rest)
ref_lengths = [[norm(joints[start] - joints[end]) for start, end in limbs] for joints in rest]
assert all(15 < value < 45 for lengths in ref_lengths for value in lengths), ref_lengths

result = {}
views = {}
for name in ('Idle', 'Walk', 'Jump'):
    clip = unreal.load_asset(f'{root}/QA/QA_{name}')
    retargeted = unreal.load_asset(f'{root}/QA/Retargeted/QA_{name}_B')
    assert clip and retargeted
    metrics = {}
    for use_retargeted in (False, True):
        pair = (clip, retargeted if use_retargeted else clip)
        for component, sequence in zip(components, pair, strict=True):
            component.play_animation(sequence, True)
        await asyncio.sleep(.14)
        assert all(component.is_playing() and component.get_position() > .025 for component in components)
        for component in components:
            component.stop()
        observations = []
        for index in range(13):
            t = min(clip.get_play_length() * index / 12, clip.get_play_length() - .0001)
            await seek(t)
            sample = [components_positions(component, names) for component in components]
            observations.append(sample)
        root_drift = max(norm(joints['root']) for pair in observations for joints in pair)
        depth_drift = max(abs(joints['root'].y) for pair in observations for joints in pair)
        toe_z = [joints[f'toe_{side}'].z for pair in observations for joints in pair for side in ('l', 'r')]
        length_error = max(abs(norm(joints[start] - joints[end]) - reference)
                           for pair in observations for joints, lengths in zip(pair, ref_lengths, strict=True)
                           for (start, end), reference in zip(limbs, lengths, strict=True))
        pose_diff = max(norm(a[bone] - b[bone]) for a, b in observations for bone in names)
        hand_range = max(norm(pair[0][f'hand_{side}'] - observations[0][0][f'hand_{side}'])
                         for pair in observations for side in ('l', 'r'))
        ankle_travel = max(pair[0]['foot_l'].x for pair in observations) - min(pair[0]['foot_l'].x for pair in observations)
        metrics['retargeted_b' if use_retargeted else 'shared_clip'] = {
            'maximum_root_drift_cm': root_drift, 'maximum_depth_drift_cm': depth_drift,
            'lowest_toe_joint_cm': min(toe_z), 'highest_toe_joint_cm': max(toe_z),
            'maximum_segment_length_error_cm': length_error, 'maximum_position_difference_a_b_cm': pose_diff,
            'hand_motion_cm': hand_range, 'left_ankle_travel_cm': ankle_travel,
        }
        assert root_drift < .15 and depth_drift < .05, (name, metrics)
        assert 4.15 < min(toe_z) < 4.75, (name, metrics)
        assert length_error < .2 and pose_diff < .45, (name, metrics)
        if name == 'Idle':
            assert max(toe_z) < 4.8 and hand_range > .5, metrics
        elif name == 'Walk':
            assert max(toe_z) > 9 and ankle_travel > 20 and hand_range > 5, metrics
        else:
            assert max(toe_z) > 10 and hand_range > 12, metrics

    setup_view(profile=name != 'Idle')
    await seek(clip.get_play_length() * {'Idle': .25, 'Walk': .18, 'Jump': .5}[name])
    views[name] = await capture(name)
    if name == 'Jump':
        setup_view()
        await seek(clip.get_play_length() * .5)
        views['JumpFront'] = await capture('JumpFront')
    result[name] = metrics

{'world': world.get_path_name(), 'shared_skeleton': shared_skeleton.get_path_name(),
 'bones_per_fighter': [component.get_num_bones() for component in components],
 'samples_per_clip_per_mode': 13, 'animation_playback': result, 'evidence': views,
 'collision_free_preview_meshes': all(component.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION
                                     for component in components)}
