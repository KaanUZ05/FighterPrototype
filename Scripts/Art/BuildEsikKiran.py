"""Build the T041 reference mesh in Blender background mode.

Pass the Blender Studio Human Base Meshes v1.3.0 .blend file after --.
The project .blend keeps the garment parts editable. The GLB is the flat
material-and-geometry interchange file for the Unreal asset preview.
"""

import hashlib
import json
import math
import random
import sys
from pathlib import Path

import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree


ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "art/meshes/FighterA"
QA = ROOT / "Saved/T041"
REFERENCE = ROOT / "art/concepts/FighterA/FighterA_EsikKiran_Turnaround_R03.png"
REVISION = "R02"
TAU = math.tau
LEG_DEPTH_CORRECTION = [
    (0, 0), (.055, .010), (.11, .044), (.19, .047), (.28, .041),
    (.37, .030), (.46, .018), (.55, .006), (.65, 0),
]


def material(name, color, roughness, texture=None, metal=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1.0)
    mat.use_nodes = True
    shader = next(node for node in mat.node_tree.nodes if node.type == "BSDF_PRINCIPLED")
    shader.inputs["Base Color"].default_value = (*color, 1.0)
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = metal
    if texture is not None:
        node = mat.node_tree.nodes.new("ShaderNodeTexImage")
        node.image = texture
        mat.node_tree.links.new(node.outputs["Color"], shader.inputs["Base Color"])
    return mat


def packed_image(name, colors):
    height, width, _ = colors.shape
    image = bpy.data.images.new(name, width, height, alpha=False)
    rgba = np.concatenate((np.clip(colors, 0, 1), np.ones((height, width, 1))), axis=2)
    image.pixels.foreach_set(np.asarray(rgba, dtype=np.float32).ravel())
    image.update()
    image.pack()
    return image


def swatch(name, color, kind):
    size = 512
    u, v = np.meshgrid(np.arange(size) / size, np.arange(size) / size)
    noise = np.random.default_rng(4101).normal(0.0, 0.032, (size, size))
    clouds = (0.12 * np.sin(TAU * (3 * u + 2 * v)) * np.cos(TAU * (2 * u - 4 * v))
              + 0.07 * np.sin(TAU * (6 * u - 7 * v)))
    if kind == "weave":
        thread = np.sin(TAU * 69 * u) * np.cos(TAU * 56 * v)
        fibers = 0.14 * thread + 0.06 * np.cos(TAU * (108 * u + 45 * v))
    elif kind == "clay":
        plate = np.sin(TAU * (2 * u + 0.15 * np.sin(TAU * 2 * v))) * np.sin(TAU * 3 * v)
        fibers = -0.32 * np.exp(-75 * abs(plate)) + 0.045 * np.cos(TAU * (49 * v + 19 * u))
    else:
        fibers = 0.075 * np.cos(TAU * (97 * u + 22 * v))
    value = (1.0 + clouds + noise + fibers)[..., None]
    return packed_image(name, value * np.array(color)[None, None, :])


def face_swatch():
    """Map skin color and facial details from the approved portrait to a cylindrical UV."""
    ref = bpy.data.images.load(str(REFERENCE), check_existing=True)
    w, h = ref.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    ref.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h, w, 4)
    size = 512
    theta, level = np.meshgrid(np.linspace(-math.pi, math.pi, size), np.linspace(1.49, 1.79, size))
    depths = np.array([1.49, 1.54, 1.579, 1.611, 1.641, 1.662, 1.690, 1.735, 1.79])
    art_rows = np.array([270, 252, 225, 185, 153, 130, 110, 75, 44])
    art_width = np.interp(level, [1.49, 1.58, 1.65, 1.72, 1.79], [53, 52, 78, 78, 59])
    x = np.clip((1564 + np.sin(theta) * art_width).astype(int), 1480, 1648)
    row = h - 1 - np.clip(np.interp(level, depths, art_rows).astype(int), 25, 269)
    sample = pixels[row, x, :3]
    weight = np.clip((1.10 - abs(theta)) / 0.60, 0, 1)
    weight *= np.clip((level - 1.545) / 0.050, 0, 1)
    weight *= np.clip((1.771 - level) / 0.055, 0, 1)
    # The sheet provides the local tonal family, not baked specular highlights.
    # Use a restrained transfer so illustrated feature edges cannot double the mesh's eyelids.
    value = np.dot(sample, (.2126, .7152, .0722))
    tone = np.clip((value - .40) * .12, -.045, .045) * weight
    result = np.array((.54, .375, .284)) + tone[..., None]
    bpy.data.images.remove(ref)
    return packed_image("T_EK_Portrait", result)


def smooth(obj):
    for poly in obj.data.polygons:
        poly.use_smooth = True


def activate(obj):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj


def recalc(mesh):
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bmesh.ops.recalc_face_normals(bm, faces=list(bm.faces))
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()


def uv_problems(mesh, uv):
    mesh.calc_loop_triangles()
    bad = set()
    for triangle in mesh.loop_triangles:
        a, b, c = [uv.data[index].uv for index in triangle.loops]
        ab, ac = b - a, c - a
        if abs(ab.x*ac.y - ab.y*ac.x) < 1.0e-9:
            bad.add(triangle.polygon_index)
    return bad


def clean_uvs(mesh):
    """Give solidified rims and meshed binding curves a usable tangent basis."""
    uv = mesh.uv_layers.active or mesh.uv_layers.new(name="UVMap")
    bad = uv_problems(mesh, uv)
    for index in bad:
        polygon = mesh.polygons[index]
        positions = [mesh.vertices[v].co for v in polygon.vertices]
        longest = max((b - a for a, b in zip(positions, positions[1:] + positions[:1])),
                      key=lambda edge: edge.length_squared)
        tangent = longest.normalized()
        bitangent = polygon.normal.cross(tangent).normalized()
        planar = [(pt.dot(tangent), pt.dot(bitangent)) for pt in positions]
        lo_x, hi_x = min(pt[0] for pt in planar), max(pt[0] for pt in planar)
        lo_y, hi_y = min(pt[1] for pt in planar), max(pt[1] for pt in planar)
        for loop, point in zip(polygon.loop_indices, planar, strict=True):
            uv.data[loop].uv = (.1 + .8*(point[0]-lo_x)/max(hi_x-lo_x, 1.0e-8),
                                .1 + .8*(point[1]-lo_y)/max(hi_y-lo_y, 1.0e-8))
    return len(bad), len(uv_problems(mesh, uv))


class Model:
    def __init__(self):
        self.parts = []
        self.collection = bpy.data.collections.new("EK | Model parts")
        bpy.context.scene.collection.children.link(self.collection)

    def keep(self, obj):
        for collection in list(obj.users_collection):
            collection.objects.unlink(obj)
        self.collection.objects.link(obj)
        self.parts.append(obj)
        return obj

    def grid(self, name, rows, mat, *, loop=False, capped=False, thickness=0, repeat=(1, 1)):
        height, width = len(rows), len(rows[0])
        faces = []
        texcoords = []
        last = width if loop else width - 1
        for row in range(height - 1):
            low, high = row / (height - 1), (row + 1) / (height - 1)
            for col in range(last):
                nxt = (col + 1) % width
                faces.append((row * width + col, row * width + nxt, (row + 1) * width + nxt, (row + 1) * width + col))
                u, v = col / last, (col + 1) / last
                texcoords.append(((u, low), (v, low), (v, high), (u, high)))
        if capped:
            assert loop
            for row in (0, height - 1):
                faces.append(tuple(row * width + col for col in range(width)))
                texcoords.append(tuple((0.5 + 0.5 * math.cos(TAU * q / width),
                                        0.5 + 0.5 * math.sin(TAU * q / width)) for q in range(width)))
        mesh = bpy.data.meshes.new(name)
        mesh.from_pydata([p for row in rows for p in row], [], faces)
        mesh.update()
        uv = mesh.uv_layers.new(name="UVMap")
        for poly, corners in zip(mesh.polygons, texcoords, strict=True):
            for index, coord in zip(poly.loop_indices, corners, strict=True):
                uv.data[index].uv = (coord[0] * repeat[0], coord[1] * repeat[1])
        recalc(mesh)
        obj = bpy.data.objects.new(name, mesh)
        self.keep(obj)
        mesh.materials.append(mat)
        smooth(obj)
        if thickness:
            solid = obj.modifiers.new("Real material thickness", "SOLIDIFY")
            solid.thickness = thickness
            solid.offset = -1
            activate(obj)
            bpy.ops.object.modifier_apply(modifier=solid.name)
        return obj

    def piping(self, name, points, radius, mat):
        curve = bpy.data.curves.new(name, "CURVE")
        curve.dimensions = "3D"
        curve.bevel_depth = radius
        curve.bevel_resolution = 1
        curve.use_fill_caps = True
        spline = curve.splines.new("POLY")
        spline.points.add(len(points) - 1)
        for item, pt in zip(spline.points, points, strict=True):
            item.co = (*pt, 1)
        obj = self.keep(bpy.data.objects.new(name, curve))
        obj.data.materials.append(mat)
        activate(obj)
        bpy.ops.object.convert(target="MESH")
        return bpy.context.object


def sample(nodes, t):
    for left, right in zip(nodes, nodes[1:]):
        if t <= right[0]:
            f = max(0.0, (t - left[0]) / (right[0] - left[0]))
            return [(1.0 - f) * a + f * b for a, b in zip(left[1:], right[1:])]
    return list(nodes[-1][1:])


def ellipsoid(model, name, pos, size, mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=pos)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    model.keep(obj)
    obj.data.materials.append(mat)
    smooth(obj)
    return obj


def load_body(model, library, skin, face, charcoal):
    with bpy.data.libraries.load(str(library), link=False) as (source, destination):
        assert "GEO-body_male_realistic" in source.objects
        destination.objects = ["GEO-body_male_realistic"]
    ob = destination.objects[0]
    ob.name = "01 | Sculpted male base, Blender Studio CC0"
    ob.modifiers.clear()
    ob.animation_data_clear()
    ob.parent = None
    ob.location = (0, 0, 0)
    ob.rotation_euler = (0, 0, 0)
    ob.scale = (1, 1, 1)
    model.keep(ob)
    # Preserve the base quad layout and its native UVs for later skinning.
    vertices = ob.data.vertices
    x_offset = (min(v.co.x for v in vertices) + max(v.co.x for v in vertices)) * 0.5
    floor = min(v.co.z for v in vertices)
    for vertex in vertices:
        x, y, z = vertex.co
        z = (z - floor) * 1.062
        x = (x - x_offset) * 1.062
        y *= 1.062
        # Sharpen the jaw while retaining the natural eye and mouth loops.
        jaw = math.exp(-((z - 1.586) / 0.042) ** 2)
        x *= 1 + 0.05 * jaw
        if z > 1.52 and y < -0.075:
            y -= 0.005 * jaw
        if z < .115:
            boot_fit = min(1.0, (.115 - z) / .05)
            sign = 1 if x >= 0 else -1
            x = x * (1 - .38 * boot_fit) + sign * .193 * .38 * boot_fit
            y = y * (1 - .28 * boot_fit) - .046 * .28 * boot_fit
            z = max(.030, z)
        # Keep the underbody inside the corrected trouser and boot silhouette.
        y -= sample(LEG_DEPTH_CORRECTION, z)[0]
        vertex.co = (x, y, z)
    ob.data.materials.clear()
    for mat in (skin, face, charcoal):
        ob.data.materials.append(mat)
    uv = ob.data.uv_layers.active
    for poly in ob.data.polygons:
        center = sum((vertices[index].co for index in poly.vertices), Vector()) / len(poly.vertices)
        if center.z > 1.523:
            poly.material_index = 1
            for index in poly.loop_indices:
                pt = vertices[ob.data.loops[index].vertex_index].co
                uv.data[index].uv = (math.atan2(pt.x, -(pt.y + 0.052)) / TAU + 0.5,
                                     min(1, max(0, (pt.z - 1.49) / 0.30)))
        elif (center.z > 1.476 and abs(center.x) < 0.108) or (abs(center.x) > 0.285 and center.z < 1.20):
            poly.material_index = 0
        else:
            poly.material_index = 2
    uv.name = "UVMap"
    smooth(ob)
    return ob


def clothes(model, mats):
    ox, coal, sash, linen, leather, edge, ivory, stitch = (mats[name] for name in
        ("oxide", "charcoal", "sash", "linen", "leather", "edge", "ceramic", "thread"))
    torso = [(1.00, .170, -.028, .142, .134), (1.10, .178, -.025, .145, .131),
             (1.20, .197, -.022, .151, .140), (1.33, .230, -.015, .164, .147),
             (1.42, .235, -.006, .151, .133), (1.49, .172, -.001, .104, .093)]

    def tunic(theta, z, layer=0.0):
        width, y, front, back = sample(torso, z)
        c, s = math.cos(theta), math.sin(theta)
        fold = 0.003 * math.sin(9 * theta + 13 * z) + 0.002 * math.cos(13 * theta - 29 * z)
        back_drape = .031 * max(0, -c) * math.exp(-((z - 1.388)/.130) ** 2)
        back += back_drape
        width += .31 * back_drape
        return Vector(((width + layer + fold) * s, y - (layer + (front if c >= 0 else back) + fold) * c, z))

    rows = []
    for i in range(28):
        row = []
        for j in range(72):
            t = TAU * j / 72
            top = 1.492 - 0.150 * math.exp(-(min(t, TAU - t) / .60) ** 2)
            z = 1.065 + (top - 1.065) * i / 27
            row.append(tunic(t, z))
        rows.append(row)
    model.grid("02 | Oxide surcoat", rows, ox, loop=True, thickness=.006, repeat=(2, 2))
    model.piping("Surcoat bound armhole", rows[-1] + [rows[-1][0]], .0038, edge)
    undershirt = [(1.30,.210,-.016,.149,.127), (1.37,.205,-.007,.137,.126),
                  (1.43,.184,-.006,.117,.105), (1.48,.109,-.024,.093,.087),
                  (1.518,.076,-.024,.077,.069)]
    neck = []
    for i in range(17):
        row = []
        for j in range(72):
            t = TAU * j / 72
            c, s = math.cos(t), math.sin(t)
            z = 1.30 + (.218 - .015 * max(0, c)) * i / 16
            w, center, f, b = sample(undershirt, z)
            row.append(Vector((w * s, center - (f if c > 0 else b) * c, z)))
        neck.append(row)
    model.grid("Inner lined shirt and neckline", neck, coal, loop=True, thickness=.003, repeat=(2, 2))
    lapel = []
    for i in range(33):
        f = i / 32
        z = 1.116 + .363 * f
        angle = -.55 + 1.46 * f
        lapel.append([tunic(angle + skew, z, .009) for skew in (-.12, -.06, 0, .06, .12)])
    model.grid("03 | Crossed bias lapel", lapel, ox, thickness=.006, repeat=(1, 3))
    for col in (0, 4):
        model.piping(f"Lapel edge {col}", [r[col] for r in lapel], .0038, edge)
    collar = []
    for step in range(8):
        f = step / 7
        ring = []
        for t in np.linspace(.65, TAU - .65, 48):
            front = max(0, math.cos(t))
            r = .104 - .026 * f
            z = 1.457 - .077 * front + (.057 + .004 * front) * f
            ring.append(Vector((r * math.sin(t), -.022 - (.98 * r + .024 * front) * math.cos(t), z)))
        collar.append(ring)
    model.grid("04 | Open charcoal stand collar", collar, coal, thickness=.006, repeat=(2, 1))
    model.piping("Collar binding", collar[-1], .0024, edge)

    def tail(theta, h, leg_surfaces):
        # h increases along the panel from waist to hem.
        c, s = math.cos(theta), math.sin(theta)
        radius = .199 + .084 * h
        depth = (.154 + .075 * h) if c > 0 else (.139 + .020 * h)
        fold = (.010 * math.cos(10 * theta + 1.6 * h) + .005 * math.sin(21 * theta - 3 * h)) * h
        hem = .567 + .116 * abs(s) + .041 * math.sin(theta + 1.5)
        z = 1.018 + (hem - 1.018) * h
        point = Vector(((radius + fold) * s, -.011 - (depth + fold) * c, z))
        origin = Vector((0, -.011, z))
        axis = (point - origin).normalized()
        for bvh in leg_surfaces:
            hit, _, _, _ = bvh.ray_cast(origin + .5 * axis, -axis, .5)
            if hit is not None and (hit - origin).length + .017 > (point - origin).length:
                point = hit + .017 * axis
        return point

    for i in range(5):
        belt = []
        for step in range(6):
            ring = []
            for q in range(72):
                t = TAU * q / 72
                z = .989 + i * .0235 + step * .005 + .008 * math.sin(t + .65 * i)
                rise = .024 + .006 * math.sin(math.pi * step / 5)
                ring.append(tunic(t, z, rise))
            belt.append(ring)
        model.grid(f"06 | Woven sash {i+1}", belt, sash, loop=True, thickness=.004, repeat=(4, 1))
    front_y = -.208
    knot = ellipsoid(model, "07 | Sash knot", (.027, front_y, 1.020), (.043, .026, .037), sash)
    knot.rotation_euler.y = .35
    for index, side in enumerate((-1, 1)):
        rows = []
        length = .305 if side < 0 else .240
        for i in range(25):
            t = i / 24
            rows.append([Vector((.027 + side * (.019 + .035 * t) + (j / 8 - .5) * .058,
                                 front_y - .018 * math.sin(3 * t) + .021 * t + .009 * math.sin(TAU * j / 8),
                                 1.014 - t * length + .004 * math.sin(math.pi * j / 8)))
                         for j in range(9)])
        model.grid(f"Sash end {index+1}", rows, sash, thickness=.004, repeat=(1, 3))

    leg = [
        (.20, .178, .014, .053, .060), (.28, .172, .019, .063, .069),
        (.37, .168, .016, .076, .074), (.46, .154, .004, .072, .077),
        (.50, .146, -.006, .074, .083), (.55, .137, -.012, .077, .091),
        (.65, .127, -.011, .099, .107), (.75, .120, -.026, .110, .122),
        (.84, .100, -.016, .114, .134), (.90, .096, -.007, .102, .136),
    ]
    arm = [
        (.85,.426,-.114,.038,.054), (.90,.408,-.073,.046,.052),
        (.95,.393,-.049,.041,.053), (1.00,.370,-.037,.054,.057),
        (1.06,.352,-.018,.060,.059), (1.13,.327,-.007,.064,.068),
        (1.19,.304,.001,.063,.064), (1.25,.280,.009,.070,.072),
        (1.34,.249,.011,.071,.083), (1.43,.199,.010,.064,.078),
        (1.48,.170,.012,.041,.055), (1.50,.155,.012,.018,.033),
    ]

    def limb(nodes, side, z, t, fold=0, offset=0):
        cx, cy, rx, ry = sample(nodes, z)
        swing = .005 * math.sin(8 * t + 42 * z) + .004 * math.cos(5 * t - 27 * z)
        return Vector((side * cx + (rx + offset + fold * swing) * math.sin(t),
                       cy - (ry + offset + fold * swing) * math.cos(t), z))

    def stations(nodes, side, z0, z1, nz, nt, fold, offset=0):
        return [[limb(nodes, side, z0 + (z1 - z0)*i/nz, TAU*j/nt, fold, offset) for j in range(nt)]
                for i in range(nz + 1)]

    leg_surfaces = []
    for side, label in ((1, "L"), (-1, "R")):
        pants = model.grid(f"08 | Trousers {label}", stations(leg, side, .205, .902, 44, 48, 1.5),
                           coal, loop=True, thickness=.006, repeat=(3, 4))
        leg_surfaces.append(BVHTree.FromPolygons([v.co for v in pants.data.vertices],
                                                [f.vertices[:] for f in pants.data.polygons]))
        model.piping(f"Trousers outseam {label}",
                     [limb(leg, side, z, side * math.pi/2, 1.5, .003) for z in np.linspace(.27, .85, 36)],
                     .0019, stitch)
        model.grid(f"09 | Upper sleeve {label}", stations(arm, side, 1.116, 1.500, 40, 40, .8),
                   coal, loop=True, thickness=.006, repeat=(3, 3))
        for z, thickness in ((1.115, .0035), (1.128, .0025), (1.146, .0022)):
            pts = [limb(arm, side, z + .003 * math.cos(TAU*j/48), TAU*j/48, .8, .003) for j in range(49)]
            model.piping(f"Sleeve rolled hem {label} {z:.3f}", pts, thickness, coal)
        model.grid(f"10 | Forearm linen {label}", stations(arm, side, .893, 1.086, 24, 40, .3, -.011),
                   linen, loop=True, thickness=.004, repeat=(2, 3))
        turns = 8
        helix = []
        for i in range(160):
            phase = turns * i / 159
            z = .898 + .175 * i / 159
            theta = TAU * phase * side
            helix.append([limb(arm, side, z + (j - 2) * .0042, theta, .3, -.006 + .003 * math.sin(math.pi*j/4))
                          for j in range(5)])
        model.grid(f"Linen winding {label}", helix, linen, thickness=.003, repeat=(1, 22))

        # The front rolls into the toe while the rear stays over the heel.
        # The upper shaft follows the centre of the trouser opening.
        boot = [(0,.195,-.051,.067,.128), (.020,.195,-.051,.067,.128),
                (.036,.192,-.049,.066,.124), (.063,.188,-.035,.062,.106),
                (.089,.183,-.019,.059,.088), (.118,.181,-.004,.055,.070),
                (.154,.179,.007,.054,.063), (.192,.177,.013,.056,.065),
                (.230,.175,.016,.059,.069), (.265,.173,.018,.063,.073)]
        model.grid(f"11 | Leather boot {label}", stations(boot, side, .018, .265, 30, 48, .25, .004),
                   leather, loop=True, capped=True, repeat=(2, 3))
        model.grid(f"Boot welt and sole {label}", stations(boot, side, 0, .027, 5, 48, 0, .010),
                   edge, loop=True, capped=True, repeat=(2, 1))
        for n in range(5):
            z = .117 + n * .030
            band = [[limb(boot, side, z + step * .004 + .007 * math.cos(TAU*j/48 + .4*n),
                          TAU*j/48, .25, .008 + .001 * math.sin(math.pi*step/4)) for j in range(48)]
                    for step in range(5)]
            model.grid(f"Boot binding {label} {n+1}", band, sash, loop=True, thickness=.003, repeat=(3, 1))
        seam = [limb(boot, side, .032 + .115*i/30, side*.77, .25, .006) for i in range(31)]
        model.piping(f"Toe seam {label}", seam, .0017, stitch)

    for name, first, last in (
        ("Right front", -1.40, -.23), ("Left front", -.10, 1.40),
        ("Left rear", 1.62, 3.00), ("Right rear", 3.10, 4.66),
    ):
        fabric = [[tail(first + (last - first)*j/32, 1-i/44, leg_surfaces) for j in range(33)]
                  for i in range(45)]
        for _ in range(4):
            fabric = [[point if i in (0, 44) or j in (0, 32) else
                       point*.5 + (fabric[i-1][j] + fabric[i+1][j] + fabric[i][j-1] + fabric[i][j+1])*.125
                       for j, point in enumerate(row)] for i, row in enumerate(fabric)]
        model.grid(f"05 | {name} coat panel", fabric, ox, thickness=.005, repeat=(2, 3))
        border = [row[0] for row in reversed(fabric)] + fabric[0][1:] + [row[-1] for row in fabric[1:]]
        model.piping(f"{name} stitched hem", border, .0033, edge)

    # A stepped dome follows the anatomical left deltoid. Each lamella laps the next.
    for n in range(3):
        shell = []
        for i in range(11):
            f = i / 10
            x = .130 + .042*n + .066*f
            shell.append([Vector((x - .012 * t*t,
                                  -.008 + (.102 - .006*n) * t,
                                  1.531 - .64*(x-.130) - (.055+.010*n)*t*t + .008*math.sin(math.pi*f)
                                  + .024*max(t, 0)))
                          for t in np.linspace(-1, 1, 33)])
        model.grid(f"12 | Left ceramic lamella {n+1}", shell, ivory, thickness=.008, repeat=(2, 1))
        model.piping(f"Lamella edge {n+1}", shell[-1], .002, edge)
        for col in (4, 28):
            root = shell[3][col]
            destination = shell[-2][col + (1 if col == 4 else -1)]
            mid = root.lerp(destination, .5) + Vector((0, 0, .008))
            model.piping(f"Lamella lacing {n+1}-{col}", [root, mid, destination], .0030, leather)
            ellipsoid(model, f"Lamella post {n+1}-{col}", root, (.0045, .0045, .0045), edge)


def face_geometry(model, body, mats):
    surface = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons])
    for side, key in ((-1, "R"), (1, "L")):
        center = (side * .037, -.1255, 1.673)
        ellipsoid(model, f"Eye sclera {key}", center, (.0150, .0148, .0125), mats["orb"])
        ellipsoid(model, f"Iris {key}", (center[0], -.1398, center[2] - .0013), (.0064, .0018, .0061), mats["iris"])
        ellipsoid(model, f"Pupil {key}", (center[0], -.1414, center[2] - .0013), (.0026, .0008, .0026), mats["eyebrow"])
        brow = []
        for row in (0, 1):
            line = []
            for index in range(20):
                t = index / 19
                x = side * (.015 + .051*t)
                width = .0062 * math.sin(.36 + 2.71*t)
                z = 1.690 + .009*math.sin(.13 + 2.21*t) + (row - .5) * (width + .001)
                pt, _, _, _ = surface.ray_cast(Vector((x, -.40, z)), Vector((0, 1, 0)))
                assert pt is not None
                line.append(pt - Vector((0, .0009, 0)))
            brow.append(line)
        model.grid(f"Angular eyebrow {key}", brow, mats["eyebrow"], thickness=.0004)

    center = Vector((0, -.042, 1.692))
    radius = Vector((.101, .118, .114))

    def scalp(phi, height, lift=0):
        fringe = 1.22 + .80 * (1 - math.cos(phi)) * .5 + .03 * math.sin(7 * phi)
        polar = .032 + fringe * height
        return center + Vector(((radius.x + lift)*math.sin(polar)*math.sin(phi),
                                -(radius.y + lift)*math.sin(polar)*math.cos(phi),
                                (radius.z + lift)*math.cos(polar)))

    rows = [[scalp(TAU*j/64, 1-i/22) for j in range(64)] for i in range(23)]
    model.grid("13 | Fitted scalp", rows, mats["hair"], loop=True, thickness=.003, repeat=(4, 2))
    rng = random.Random(4103)
    for index in range(56):
        angle = rng.uniform(-math.pi, math.pi)
        level = rng.uniform(.13, .91)
        length = rng.uniform(.15, .34)
        sweep = rng.uniform(.36, .86)
        curl = []
        for i in range(10):
            t = i / 9
            theta = angle + sweep*t
            height = max(.03, level + length*t)
            point = scalp(theta, min(1.06, height), .005 + .010 * math.sin(math.pi*t) + .003 * math.sin(TAU*t))
            width = .0014 + rng.uniform(.008, .013) * math.sin(math.pi * t) ** .55
            if i == 0 or i == 9:
                width = .0015
            normal = (point - center).normalized()
            lateral = normal.cross(Vector((.4, .3, 1))).normalized()
            other = normal.cross(lateral).normalized()
            curl.append([point + width * (.72 * lateral * math.cos(TAU*j/8) +
                                          other * math.sin(TAU*j/8)) for j in range(8)])
        model.grid(f"Scalp lock {index+1:02}", curl, mats["hair"], loop=True, capped=True)


def preview_setup():
    scene = bpy.context.scene
    scene.unit_settings.system = "METRIC"
    scene.world = bpy.data.worlds.new("Neutral review environment")
    scene.world.use_nodes = True
    background = next(node for node in scene.world.node_tree.nodes if node.type == "BACKGROUND")
    background.inputs[0].default_value = (.17, .20, .25, 1)
    background.inputs[1].default_value = .39
    collection = bpy.data.collections.new("EK | Preview studio (not exported)")
    scene.collection.children.link(collection)
    for name, location, watts, size, color in (
        ("Key", (2.8, 2.2, 3.8), 420, 3.0, (1, .90, .81)),
        ("Fill", (2.4, -3.0, 2.0), 210, 2.6, (.80, .89, 1)),
        ("Edge", (-2.7, -.2, 3.0), 440, 2.1, (.91, .89, 1)),
    ):
        lamp = bpy.data.lights.new(name, type="AREA")
        lamp.energy, lamp.size, lamp.color = watts, size, color
        ob = bpy.data.objects.new(name, lamp)
        collection.objects.link(ob)
        ob.location = location
        ob.rotation_euler = (Vector((0, 0, .95)) - ob.location).to_track_quat('-Z', 'Y').to_euler()
    camera = bpy.data.cameras.new("Review")
    camera.type = "ORTHO"
    camera.ortho_scale = 2.08
    ob = bpy.data.objects.new("Review", camera)
    collection.objects.link(ob)
    scene.camera = ob
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 16
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 780
    scene.render.resolution_y = 900
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    return ob


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    library = Path(args[0]).resolve()
    OUTPUT.mkdir(parents=True, exist_ok=True)
    QA.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model = Model()
    mats = {}
    for key, label, rgb, rough, pattern in (
        ("oxide","Oxide Cloth", (.37,.148,.105),.76,"weave"),
        ("charcoal","Charcoal Weave", (.204,.184,.165),.80,"weave"),
        ("sash","Umber Sash", (.34,.264,.171),.77,"weave"),
        ("linen","Ivory Linen", (.63,.535,.423),.84,"weave"),
        ("leather","Worn Leather", (.237,.18,.13),.66,"leather"),
        ("ceramic","Ivory Clay", (.70,.594,.432),.61,"clay"),
        ("hair","Dark Hair", (.097,.067,.046),.76,"leather"),
    ):
        mats[key] = material(f"M_EK_{label.replace(' ', '')}", rgb, rough, swatch(f"T_EK_{key}", rgb, pattern))
    for key, color, rough in (
        ("edge",(.077,.048,.033),.78), ("thread",(.31,.211,.128),.9),
        ("skin",(.253,.116,.066),.69), ("orb",(.36,.33,.28),.38), ("iris",(.088,.058,.026),.43),
        ("eyebrow",(.045,.024,.015),.82),
    ):
        mats[key] = material("M_EK_" + key.title(), color, rough)
    mats["face"] = material("M_EK_Portrait", (.6,.43,.34), .69, face_swatch())
    body = load_body(model, library, mats["skin"], mats["face"], mats["charcoal"])
    clothes(model, mats)
    face_geometry(model, body, mats)
    publish(model, body, library, REFERENCE, OUTPUT / f"EsikKiran_Mesh_{REVISION}", QA / REVISION,
            f"SM_EsikKiran_{REVISION}", render="--render" in args)


def publish(model, body, library, reference, output_stem, qa_directory, mesh_name, *, render):
    output_stem.parent.mkdir(parents=True, exist_ok=True)
    qa_directory.mkdir(parents=True, exist_ok=True)
    # Author and review with +X forward, Z up and floor at zero.
    from mathutils import Matrix
    rotation = Matrix.Rotation(math.pi / 2, 4, 'Z')
    bpy.context.view_layer.update()
    for ob in model.parts:
        ob.data.transform(rotation @ ob.matrix_world)
        ob.matrix_world = Matrix.Identity(4)
    bpy.context.view_layer.update()
    uv_checks = {ob.name: clean_uvs(ob.data) for ob in model.parts}
    assert all(remaining == 0 for fixed, remaining in uv_checks.values()), uv_checks
    zero_area = {ob.name: sum(tri.area <= 1.0e-12 for tri in ob.data.loop_triangles) for ob in model.parts}
    assert not any(zero_area.values()), {name: count for name, count in zero_area.items() if count}
    points = [v.co for ob in model.parts for v in ob.data.vertices]
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    assert abs(low[2]) < 0.001 and 1.78 < high[2] < 1.83
    assert 0.75 < high[1] - low[1] < 1.10, (low, high)
    cam = preview_setup()
    cam.location = (4.1, 2.35, 1.68)
    cam.rotation_euler = (Vector((0, 0, .91)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type == 'VIEW_3D':
                area.spaces.active.region_3d.view_rotation = cam.rotation_euler.to_quaternion()
                area.spaces.active.region_3d.view_location = (0, 0, .91)
                area.spaces.active.region_3d.view_distance = 2.65
                area.spaces.active.shading.color_type = 'MATERIAL'
    activate(body)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(output_stem.with_suffix(".blend")))
    if render:
        scene = bpy.context.scene
        for name, location in (("Front", (4, 0, .91)), ("Side", (0, 4, .91)), ("Rear", (-4, 0, .91))):
            cam.location = location
            cam.rotation_euler = (Vector((0, 0, .91)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
            scene.render.filepath = str(qa_directory / f"Blender-{name}.png")
            bpy.ops.render.render(write_still=True)
    bpy.ops.object.select_all(action="DESELECT")
    exports = []
    for ob in model.parts:
        copy = ob.copy()
        copy.data = ob.data.copy()
        model.collection.objects.link(copy)
        copy.select_set(True)
        exports.append(copy)
    bpy.context.view_layer.objects.active = exports[0]
    bpy.ops.object.join()
    combined = bpy.context.object
    combined.name = mesh_name
    bm = bmesh.new()
    bm.from_mesh(combined.data)
    bmesh.ops.triangulate(bm, faces=list(bm.faces), quad_method="FIXED", ngon_method="EAR_CLIP")
    bm.to_mesh(combined.data)
    bm.free()
    combined.data.update()
    export_uv_repaired, export_uv_remaining = clean_uvs(combined.data)
    assert export_uv_remaining == 0
    bpy.ops.export_scene.gltf(filepath=str(output_stem.with_suffix(".glb")), export_format="GLB",
        use_selection=True, export_yup=True, export_normals=True, export_texcoords=True, export_tangents=True,
        export_materials="EXPORT")
    combined.data.calc_loop_triangles()
    qa = {
        "blender": bpy.app.version_string, "source": library.name,
        "base_sha256": hashlib.sha256(library.read_bytes()).hexdigest(),
        "reference": reference.relative_to(ROOT).as_posix(), "editable_parts": len(model.parts),
        "body_quad_faces": sum(len(poly.vertices) == 4 for poly in body.data.polygons),
        "body_total_faces": len(body.data.polygons), "zero_area_triangles": sum(zero_area.values()),
        "vertices": len(combined.data.vertices), "triangles": len(combined.data.loop_triangles),
        "size_m": [round(b - a, 5) for a, b in zip(low, high)], "floor_m": round(low[2], 6),
        "materials": [m.name for m in combined.data.materials], "uv_layers": list(combined.data.uv_layers.keys()),
        "uv_faces_repaired": sum(fixed for fixed, remaining in uv_checks.values()) + export_uv_repaired,
        "degenerate_uv_faces": sum(remaining for fixed, remaining in uv_checks.values()),
        "armatures": len([ob for ob in bpy.context.scene.objects if ob.type == "ARMATURE"]),
    }
    (qa_directory / "Blender-mesh.json").write_text(json.dumps(qa, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(qa))


if __name__ == "__main__":
    main()
