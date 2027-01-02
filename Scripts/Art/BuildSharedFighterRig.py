"""Build T043's shared rig from the two approved editable Blender meshes.

Run with Blender in background mode. Optional --output points to a scratch
directory for reimport testing. Authoring dimensions are in meters. Export
uses an actual centimeter scene so Unreal's root scale remains unitary.
"""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Quaternion, Vector


ROOT = Path(__file__).resolve().parents[2]
SOURCES = {
    "A": ROOT / "art/meshes/FighterA/EsikKiran_Mesh_R02.blend",
    "B": ROOT / "art/meshes/FighterB/MuhurBekcisi_Mesh_R01.blend",
}
CLIPS = {"Idle": 60, "Walk": 48, "Jump": 36}
FPS = 60
CM_PER_METER = 100.0


def make_rig():
    data = bpy.data.armatures.new("SharedFighter")
    rig = bpy.data.objects.new("Armature", data)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active = rig
    rig.show_in_front = True
    bpy.ops.object.mode_set(mode="EDIT")

    def bone(name, parent, head, tail):
        item = data.edit_bones.new(name)
        item.head, item.tail = head, tail
        item.parent = data.edit_bones.get(parent) if parent else None
        item.use_connect = item.parent is not None and (item.parent.tail - item.head).length < .00001

    bone("root", None, (0, 0, 0), (0, 0, .12))
    bone("pelvis", "root", (-.024, 0, .87), (-.025, 0, 1.02))
    bone("spine", "pelvis", (-.025, 0, 1.02), (-.018, 0, 1.24))
    bone("chest", "spine", (-.018, 0, 1.24), (-.030, 0, 1.465))
    bone("neck", "chest", (-.030, 0, 1.465), (-.019, 0, 1.57))
    bone("head", "neck", (-.019, 0, 1.57), (-.017, 0, 1.755))
    for side, sign in (("l", 1), ("r", -1)):
        shoulder = (-.018, .174 * sign, 1.425)
        elbow = (-.003, .294 * sign, 1.150)
        wrist = (.026, .392 * sign, .941)
        bone(f"clavicle_{side}", "chest", (-.020, .044 * sign, 1.417), shoulder)
        bone(f"upperarm_{side}", f"clavicle_{side}", shoulder, elbow)
        bone(f"forearm_{side}", f"upperarm_{side}", elbow, wrist)
        bone(f"hand_{side}", f"forearm_{side}", wrist, (.066, .443 * sign, .829))
        hip = (-.024, .106 * sign, .87)
        knee = (.008, .137 * sign, .508)
        ankle = (-.012, .167 * sign, .111)
        ball = (.102, .176 * sign, .045)
        bone(f"thigh_{side}", "pelvis", hip, knee)
        bone(f"shin_{side}", f"thigh_{side}", knee, ankle)
        bone(f"foot_{side}", f"shin_{side}", ankle, ball)
        bone(f"toe_{side}", f"foot_{side}", ball, (.166, .179 * sign, .038))
    bpy.ops.object.mode_set(mode="OBJECT")
    return rig


def smoothstep(low, high, value):
    t = min(1.0, max(0.0, (value - low) / (high - low)))
    return t * t * (3 - 2 * t)


def skin_weights(part, vertex):
    x, y, z = vertex
    side = "l" if y > 0 else "r"
    lateral = abs(y)
    if "braid" in part or "scalp" in part or "crown" in part:
        return {"head": 1.0}
    if "lamella" in part:
        # Keep each armor piece rigid on its attachment.
        plate = part.split()[-1].split("-")[0]
        return {"clavicle_l" if plate == "1" else "upperarm_l": 1.0}
    is_arm = any(label in part for label in ("sleeve", "forearm", "linen", "bracer"))
    is_body = "sculpted" in part and "base" in part
    if z < 1.015 and lateral < .325 and not is_arm:
        hip = smoothstep(.77, .99, z)
        knee = smoothstep(.432, .584, z)
        ankle = smoothstep(.065, .162, z)
        toe = smoothstep(.080, .139, x) * (1 - smoothstep(.046, .096, z))
        return {
            "pelvis": hip,
            f"thigh_{side}": (1 - hip) * knee,
            f"shin_{side}": (1 - hip) * (1 - knee) * ankle,
            f"foot_{side}": (1 - hip) * (1 - knee) * (1 - ankle) * (1 - toe),
            f"toe_{side}": (1 - hip) * (1 - knee) * (1 - ankle) * toe,
        }

    shoulder = 0.0
    if is_arm or is_body:
        # Low on the body, only the detached arm should follow the shoulder.
        # The arm boundary merges into the clavicle near the armpit.
        separation = .135 * (1 - smoothstep(1.05, 1.42, z)) if is_body else 0.0
        shoulder = smoothstep(.147 + separation, .23 + separation, lateral) * (1 - smoothstep(1.464, 1.54, z))
    upper = smoothstep(.179, .242, lateral)
    elbow = smoothstep(1.087, 1.221, z)
    wrist = smoothstep(.895, .980, z)
    pelvis = 1 - smoothstep(1.03, 1.165, z)
    spine = 1 - smoothstep(1.18, 1.336, z)
    neck = smoothstep(1.431, 1.54, z)
    head = smoothstep(1.52, 1.596, z)
    torso = 1 - shoulder
    return {
        "pelvis": torso * pelvis,
        "spine": torso * (1 - pelvis) * spine,
        "chest": torso * (1 - pelvis) * (1 - spine) * (1 - neck),
        "neck": torso * neck * (1 - head),
        "head": torso * neck * head,
        f"clavicle_{side}": shoulder * (1 - upper),
        f"upperarm_{side}": shoulder * upper * elbow,
        f"forearm_{side}": shoulder * upper * (1 - elbow) * wrist,
        f"hand_{side}": shoulder * upper * (1 - elbow) * (1 - wrist),
    }


def bind(parts, rig, slot):
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        groups = {}
        part_name = part.name.lower()
        part.vertex_groups.clear()
        for vertex in part.data.vertices:
            weights = skin_weights(part_name, vertex.co)
            weights = [(name, weight) for name, weight in weights.items() if weight >= .001]
            total = sum(weight for _, weight in weights)
            assert total > .99, (part.name, vertex.index, total)
            for name, weight in weights:
                if name not in groups:
                    groups[name] = part.vertex_groups.new(name=name)
                groups[name].add([vertex.index], weight / total, "REPLACE")
        part.parent = rig
        modifier = part.modifiers.new("Shared fighter skin", "ARMATURE")
        modifier.object = rig
        modifier.use_vertex_groups = True
        part.select_set(True)

    # Keep editable costume parts in the rigged .blend and join a disposable
    # selection for interchange, so UE imports one skeletal mesh per fighter.
    scene = bpy.context.scene
    selection = []
    bpy.ops.object.select_all(action="DESELECT")
    for part in parts:
        copy = part.copy()
        copy.data = part.data.copy()
        scene.collection.objects.link(copy)
        copy.select_set(True)
        selection.append(copy)
    bpy.context.view_layer.objects.active = selection[0]
    bpy.ops.object.join()
    merged = bpy.context.object
    merged.name = f"Fighter{slot}"
    if len(merged.data.uv_layers) != 1:
        raise ValueError(f"{merged.name} has mismatched UV layers")
    assert all(v.groups for v in merged.data.vertices)
    assert max(abs(sum(group.weight for group in v.groups) - 1.0) for v in merged.data.vertices) < .00001
    return merged


def use_centimeters(scene, rig):
    scale = Matrix.Scale(CM_PER_METER, 4)
    rig.data.transform(scale)
    for item in scene.objects:
        if item.type == "MESH":
            item.data.transform(scale)
        elif item.type == "CAMERA":
            item.location *= CM_PER_METER
            item.data.ortho_scale *= CM_PER_METER
            item.data.clip_end *= CM_PER_METER
        elif item.type == "LIGHT":
            item.location *= CM_PER_METER
            item.data.size *= CM_PER_METER
            item.data.energy *= CM_PER_METER ** 2
    scene.unit_settings.system = "METRIC"
    scene.unit_settings.scale_length = .01
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                viewport = area.spaces.active
                viewport.clip_end *= CM_PER_METER
                viewport.region_3d.view_location *= CM_PER_METER
                viewport.region_3d.view_distance *= CM_PER_METER
    bpy.context.view_layer.update()


def export_fbx(path, rig, mesh=None):
    bpy.ops.object.select_all(action="DESELECT")
    rig.select_set(True)
    if mesh is not None:
        mesh.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.export_scene.fbx(
        filepath=str(path), use_selection=True, object_types={"ARMATURE", "MESH"},
        axis_forward="-Y", axis_up="Z", apply_unit_scale=True,
        apply_scale_options="FBX_SCALE_UNITS", add_leaf_bones=False,
        mesh_smooth_type="FACE", use_tspace=True, use_triangles=True,
        bake_anim=mesh is None, bake_anim_use_nla_strips=False,
        bake_anim_use_all_actions=False, bake_anim_force_startend_keying=True,
        bake_anim_step=1, bake_anim_simplify_factor=0,
    )


def bend(bone, axis, degrees):
    local_axis = bone.bone.matrix_local.to_quaternion().inverted() @ Vector(axis)
    bone.rotation_quaternion = Quaternion(local_axis, math.radians(degrees))


def place_bone(bone, head, tail):
    rest_delta = bone.bone.tail_local - bone.bone.head_local
    rotation = rest_delta.rotation_difference(tail - head).to_matrix().to_4x4()
    orientation = bone.bone.matrix_local.to_3x3().to_4x4()
    bone.matrix = Matrix.Translation(head) @ rotation @ orientation
    bpy.context.view_layer.update()


def plant_leg(rig, side, travel, lift):
    thigh, shin, foot = [rig.pose.bones[f"{name}_{side}"] for name in ("thigh", "shin", "foot")]
    hip = thigh.head.copy()
    ankle = foot.bone.head_local + CM_PER_METER * Vector((travel, 0, lift))
    direction = (ankle - hip).normalized()
    length = (ankle - hip).length
    upper, lower = thigh.bone.length, shin.bone.length
    assert abs(upper - lower) < length < upper + lower, (side, length, upper, lower)
    distance = (length * length + upper * upper - lower * lower) / (2 * length)
    projected = Vector((1, 0, 0)) - direction * direction.x
    knee = hip + distance * direction + math.sqrt(upper * upper - distance * distance) * projected.normalized()
    place_bone(thigh, hip, knee)
    place_bone(shin, knee, ankle)
    foot.matrix = Matrix.Translation(ankle) @ foot.bone.matrix_local.to_3x3().to_4x4()
    bpy.context.view_layer.update()
    assert (foot.head - ankle).length < .002


def pose_at(rig, clip, phase):
    bones = rig.pose.bones
    for bone in bones:
        bone.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    angle = math.tau * phase

    if clip == "Idle":
        height = -.016 + .004 * math.cos(angle)
        spine_pitch = 1.5 * math.sin(angle)
        step = 0.0
        jump_shape = 0.0
    elif clip == "Walk":
        height = -.024 + .009 * math.cos(2 * angle)
        spine_pitch = 2.5
        step = .105
        jump_shape = 0.0
    else:
        jump_shape = math.sin(math.pi * phase) ** 2
        height = -.018 - .063 * jump_shape
        spine_pitch = 7 * jump_shape
        step = 0.0
    # Pelvis movement is visual; the floor root has no translation on any axis.
    bones["pelvis"].location = bones["pelvis"].bone.matrix_local.to_quaternion().inverted() @ Vector((0, 0, height * CM_PER_METER))
    bend(bones["spine"], (0, 1, 0), spine_pitch)
    bend(bones["chest"], (0, 1, 0), -.35 * spine_pitch)
    bpy.context.view_layer.update()
    for side, sign in (("l", 1), ("r", -1)):
        stride = angle + (math.pi if sign < 0 else 0)
        travel = step * math.cos(stride) + sign * .028 * jump_shape
        lift = (step * .50 * max(0, -math.sin(stride)) ** 1.5
                + .065 * jump_shape)
        plant_leg(rig, side, travel, lift)
        bend(bones[f"upperarm_{side}"], (0, 1, 0), 8 * step / .105 * math.cos(stride) - 19 * jump_shape)
        bend(bones[f"forearm_{side}"], (0, 1, 0), -10 - 22 * jump_shape)
        bend(bones[f"hand_{side}"], (0, 1, 0), 2 * math.sin(angle) + 5 * jump_shape)
    bpy.context.view_layer.update()


def make_clip(scene, rig, clip, intervals):
    action = bpy.data.actions.new(f"QA_{clip}")
    action.use_fake_user = True
    rig.animation_data_create().action = action
    scene.frame_start = 0
    scene.frame_end = intervals
    previous = {}
    for index in range(intervals + 1):
        scene.frame_set(index)
        pose_at(rig, clip, index / intervals)
        for bone in rig.pose.bones:
            rotation = bone.rotation_quaternion
            if bone.name in previous:
                rotation.make_compatible(previous[bone.name])
            previous[bone.name] = rotation.copy()
            bone.keyframe_insert(data_path="rotation_quaternion", frame=index, group=bone.name)
            bone.keyframe_insert(data_path="location", frame=index, group=bone.name)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "art/rigs/SharedFighters")
    args = parser.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else [])
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    result = {"blender": bpy.app.version_string, "fps": FPS, "fighters": {}, "clips": CLIPS}
    for slot, source in SOURCES.items():
        bpy.ops.wm.open_mainfile(filepath=str(source))
        scene = bpy.context.scene
        scene.render.fps = FPS
        scene.render.fps_base = 1.0
        parts = [part for part in scene.objects if part.type == "MESH"]
        rig = make_rig()
        merged = bind(parts, rig, slot)
        use_centimeters(scene, rig)
        filename = f"SK_{'EsikKiran' if slot == 'A' else 'MuhurBekcisi'}_R01"
        export_fbx(output / f"{filename}.fbx", rig, merged)
        result["fighters"][slot] = {
            "source": source.relative_to(ROOT).as_posix(),
            "mesh_file": f"{filename}.fbx",
            "parts": len(parts),
            "vertices": len(merged.data.vertices),
            "normalized_weighted_vertices": len(merged.data.vertices),
            "weights_per_vertex_max": max(len(v.groups) for v in merged.data.vertices),
            "bones": {bone.name: bone.parent.name if bone.parent else None for bone in rig.data.bones},
        }
        bpy.data.objects.remove(merged, do_unlink=True)
        for clip, intervals in CLIPS.items():
            make_clip(scene, rig, clip, intervals)
            if slot == "A":
                export_fbx(output / f"QA_{clip}.fbx", rig)
        rig.animation_data.action = None
        for bone in rig.pose.bones:
            bone.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()
        bpy.context.preferences.filepaths.save_version = 0
        bpy.ops.wm.save_as_mainfile(filepath=str(output / f"{filename}.blend"))
    (ROOT / "Saved/T043").mkdir(parents=True, exist_ok=True)
    (ROOT / "Saved/T043/Blender-rig.json").write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
