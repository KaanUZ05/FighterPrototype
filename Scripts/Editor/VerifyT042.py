# Compare both imported production meshes in the same transient greybox world.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
assert 'UEDPIE_' in world.get_path_name()
pc = gs.get_player_controller(world, 0)
mode = gs.get_game_mode(world)
project = Path(unreal.Paths.project_dir()).resolve()
folder = Path(probe_output_dir)
meshes = [
    unreal.load_asset(f'/Game/Fight/Characters/{slot}/Meshes/{name}_Mesh_{revision}/StaticMeshes/SM_{name}_{revision}')
    for slot, name, revision in (('A', 'EsikKiran', 'R02'), ('B', 'MuhurBekcisi', 'R01'))
]
assert all(meshes)
heights = [2 * mesh.get_bounds().box_extent.z for mesh in meshes]
feet = [mesh.get_bounds().origin.z - mesh.get_bounds().box_extent.z for mesh in meshes]
assert all(abs(z) < .2 for z in feet) and abs(heights[0] - heights[1]) < 3

fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
stats = [f.get_editor_property('shared_stats') for f in fighters]
normals = [f.get_editor_property('shared_normals') for f in fighters]
assert stats[0] == stats[1] and normals[0] == normals[1]
capsules = [fighter.get_component_by_class(unreal.CapsuleComponent) for fighter in fighters]
capsule_shape = [[c.get_unscaled_capsule_radius(), c.get_unscaled_capsule_half_height()] for c in capsules]
assert capsule_shape[0] == capsule_shape[1]
assert capsule_shape[0] == [stats[0].get_editor_property('capsule_radius'),
                           stats[0].get_editor_property('standing_half_height')]
mode.get_fight_hud().remove_from_parent()
for fighter in fighters:
    fighter.set_actor_hidden_in_game(True)

# Only the two transient PIE wall copies serve as non-colliding display mounts.
actors = gs.get_all_actors_of_class(world, unreal.StaticMeshActor)
stands = [next(actor for actor in actors if actor.actor_has_tag(tag)) for tag in
          ('FightStageLeftBound', 'FightStageRightBound')]
for mount, mesh in zip(stands, meshes):
    component = mount.get_component_by_class(unreal.StaticMeshComponent)
    component.set_mobility(unreal.ComponentMobility.MOVABLE)
    component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
    assert component.set_static_mesh(mesh)
    mount.set_actor_scale3d(unreal.Vector(1, 1, 1))
    assert component.get_collision_enabled() == unreal.CollisionEnabled.NO_COLLISION

camera = next(actor for actor in gs.get_all_actors_of_class(world, unreal.CameraActor)
              if actor.get_actor_label() == 'StageInspectionCamera')
camera_comp = camera.get_component_by_class(unreal.CameraComponent)
camera_comp.set_mobility(unreal.ComponentMobility.MOVABLE)
camera_comp.set_editor_property('constrain_aspect_ratio', True)
camera_comp.set_editor_property('aspect_ratio', 16.0 / 9.0)
pc.set_view_target_with_blend(camera, 0.0)
assert pc.get_view_target() == camera

def place(locations, yaws):
    for stand, coords, yaw in zip(stands, locations, yaws):
        assert stand.set_actor_location_and_rotation(unreal.Vector(*coords), unreal.Rotator(yaw=yaw), False, True)
        assert stand.get_actor_scale3d() == unreal.Vector(1, 1, 1)

async def capture(label, x, y, yaw, width, *, z=93, pitch=0):
    camera_comp.set_editor_property('ortho_width', width)
    assert camera.set_actor_location_and_rotation(unreal.Vector(x, y, z),
                                                 unreal.Rotator(pitch=pitch, yaw=yaw), False, True)
    path = folder / f'T042-Unreal-{label}.png'
    previous = path.stat().st_mtime_ns if path.exists() else None
    await asyncio.sleep(.40)
    unreal.SystemLibrary.execute_console_command(world, f'shot filename="{path.as_posix()}" -nosuffix', pc)
    for _ in range(90):
        if path.exists() and path.stat().st_mtime_ns != previous:
            return path.relative_to(project).as_posix() if path.is_relative_to(project) else path.as_posix()
        await asyncio.sleep(.035)
    raise AssertionError(f'No newly captured PNG at {path}')

place(((-117, 0, 0), (117, 0, 0)), (0, 180))
stage = await capture('Arena', 0, 530, -90, 445)

# Match light direction for both fighters in the front and three-quarter review.
light = next(iter(gs.get_all_actors_of_class(world, unreal.DirectionalLight)))
light.get_component_by_class(unreal.DirectionalLightComponent).set_mobility(unreal.ComponentMobility.MOVABLE)
light.set_actor_rotation(unreal.Rotator(pitch=-35, yaw=152), False)
place(((0, 78, 0), (0, -78, 0)), (0, 0))
front = await capture('FrontPair', 505, 0, 180, 428)
front_three_quarter = await capture('ThreeQuarter', 494, 186, -159.37, 455, z=153, pitch=-6.5)
{'world': world.get_path_name(), 'mesh_paths': [m.get_path_name() for m in meshes],
 'height_cm': heights, 'sole_z_cm': feet, 'capsule_radius_and_half_height_cm': capsule_shape,
 'shared_stats': stats[0].get_path_name(), 'shared_normals': normals[0].get_path_name(),
 'unit_scale_and_no_display_collision': True, 'arena_stage_lighting': stage,
 'front_pair': front, 'three_quarter_pair': front_three_quarter}
