# Inspect the imported Static Mesh from three fixed cameras in an isolated PIE copy.
from pathlib import Path

gs = unreal.GameplayStatics
world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_game_world()
pc = gs.get_player_controller(world, 0)
mode = gs.get_game_mode(world)
root = Path(unreal.Paths.project_dir()).resolve()
revision = 'R02'
mesh = unreal.load_asset(f'/Game/Fight/Characters/A/Meshes/EsikKiran_Mesh_{revision}/StaticMeshes/SM_EsikKiran_{revision}')
assert mesh
assert 'UEDPIE_' in world.get_path_name(), world.get_path_name()
mode.get_fight_hud().remove_from_parent()
fighters = [gs.get_player_pawn(world, slot) for slot in (0, 1)]
for fighter in fighters:
    fighter.set_actor_hidden_in_game(True)

# Reuse a wall only in the transient PIE copy. The editor map is untouched.
display = next(actor for actor in gs.get_all_actors_of_class(world, unreal.StaticMeshActor)
               if actor.actor_has_tag('FightStageRightBound'))
component = display.get_component_by_class(unreal.StaticMeshComponent)
component.set_mobility(unreal.ComponentMobility.MOVABLE)
component.set_collision_enabled(unreal.CollisionEnabled.NO_COLLISION)
assert component.set_static_mesh(mesh)
assert display.set_actor_location_and_rotation(unreal.Vector(0, 0, 0), unreal.Rotator(), False, True)
display.set_actor_scale3d(unreal.Vector(1, 1, 1))
camera = next(actor for actor in gs.get_all_actors_of_class(world, unreal.CameraActor)
              if actor.get_actor_label() == 'StageInspectionCamera')
camera_comp = camera.get_component_by_class(unreal.CameraComponent)
camera_comp.set_editor_property('ortho_width', 398.0)
camera_comp.set_editor_property('constrain_aspect_ratio', True)
camera_comp.set_editor_property('aspect_ratio', 16.0 / 9.0)
camera_comp.set_mobility(unreal.ComponentMobility.MOVABLE)
pc.set_view_target_with_blend(camera, 0.0)
assert pc.get_view_target() == camera

light = next(iter(gs.get_all_actors_of_class(world, unreal.DirectionalLight)))
light.get_component_by_class(unreal.DirectionalLightComponent).set_mobility(unreal.ComponentMobility.MOVABLE)

async def capture(angle, x, y, yaw):
    assert camera.set_actor_location_and_rotation(unreal.Vector(x, y, 91),
                                                 unreal.Rotator(yaw=yaw), False, True)
    light.set_actor_rotation(unreal.Rotator(pitch=-35, yaw=yaw-28), False)
    directory = Path(probe_output_dir)
    path = directory / f'T041-{revision}-Unreal-{angle}.png'
    previous = path.stat().st_mtime_ns if path.exists() else None
    await asyncio.sleep(0.35)
    unreal.SystemLibrary.execute_console_command(world, f'shot filename="{path.as_posix()}" -nosuffix', pc)
    for _ in range(90):
        if path.exists() and path.stat().st_mtime_ns != previous:
            return path.relative_to(root).as_posix() if path.is_relative_to(root) else path.as_posix()
        await asyncio.sleep(0.035)
    raise AssertionError(f'No new Unreal screenshot at {path}')

images = [await capture('Front', 480, 0, 180),
          await capture('Side', 0, 480, -90),
          await capture('Rear', -480, 0, 0)]
assert display.get_actor_scale3d() == unreal.Vector(1, 1, 1)
{'world': world.get_path_name(), 'mesh': mesh.get_path_name(), 'three_views': images,
 'stage_changes_transient': True, 'canonical_fighters_are_hidden_for_preview': True}
