"""Build Mühür Bekçisi from the R03 reference in Blender background mode."""

import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from BuildEsikKiran import Model, ROOT, TAU, ellipsoid, material, packed_image, publish, recalc, sample, smooth, swatch

REFERENCE = ROOT / "art/concepts/FighterB/FighterB_MuhurBekcisi_Turnaround_R03.png"
OUTPUT = ROOT / "art/meshes/FighterB/MuhurBekcisi_Mesh_R01"
QA = ROOT / "Saved/T042"


def coat_swatch():
    u, v = np.meshgrid(np.arange(512) / 512, np.arange(512) / 512)
    lozenge = np.cos(TAU * 18 * u) + np.cos(TAU * 23 * v)
    weave = .075 * np.sin(TAU * 108 * u) * np.cos(TAU * 94 * v)
    embroidery = .12 * np.exp(-16 * (abs(lozenge) - .53) ** 2)
    wearing = .08 * np.sin(TAU * (4*u + 3*v)) * np.cos(TAU * (6*v - 2*u))
    noise = np.random.default_rng(4201).normal(0, .022, (512, 512))
    color = np.array((.164, .231, .205))
    return packed_image("T_MB_PetrolDamask", (1 + weave + embroidery + wearing + noise)[..., None] * color)


def portrait_swatch():
    """Use the approved portrait's tonal range while retaining the modeled features."""
    image = bpy.data.images.load(str(REFERENCE), check_existing=True)
    w, h = image.size
    pixels = np.empty(w * h * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    pixels = pixels.reshape(h, w, 4)
    theta, level = np.meshgrid(np.linspace(-math.pi, math.pi, 512), np.linspace(1.49, 1.79, 512))
    x = np.clip((1565 + 71 * np.sin(theta)).astype(int), 1490, 1647)
    rows = h - 1 - np.interp(level, [1.49, 1.57, 1.66, 1.78, 1.79], [269, 226, 133, 52, 32]).astype(int)
    value = np.dot(pixels[rows, x, :3], (.2126, .7152, .0722))
    face = np.maximum(0, 1 - abs(theta)/1.12) * np.clip((level - 1.532) / .04, 0, 1)
    result = np.array((.535, .386, .300)) + (face * np.clip((value - .38) * .17, -.044, .045))[..., None]
    bpy.data.images.remove(image)
    return packed_image("T_MB_Portrait", result)


def make_materials():
    mats = {}
    for key, label, color, rough, pattern, metal in (
        ("cloth", "PetrolDamask", (.178,.253,.222), .81, "damask", 0.0),
        ("under", "Graphite", (.188,.177,.161), .83, "weave", 0.0),
        ("leather", "BurnishedLeather", (.219,.168,.132), .62, "leather", 0.0),
        ("trim", "OliveBinding", (.298,.253,.174), .73, "weave", 0.0),
        ("rope", "HempTies", (.540,.450,.332), .86, "weave", 0.0),
        ("bronze", "VerdigrisSeal", (.337,.397,.342), .57, "clay", .36),
        ("hair", "BlackBrownHair", (.083,.064,.049), .76, "leather", 0.0),
    ):
        texture = coat_swatch() if pattern == "damask" else swatch(f"T_MB_{label}", color, pattern)
        mats[key] = material(f"M_MB_{label}", color, rough, texture, metal)
    for key, color, rough in (
        ("edge", (.059,.046,.032), .78), ("stitch", (.264,.190,.112), .88),
        ("skin", (.247,.123,.073), .69), ("orb", (.34,.31,.27), .43),
        ("iris", (.079,.054,.032), .45), ("brow", (.040,.023,.014), .86),
    ):
        mats[key] = material("M_MB_" + key.title(), color, rough)
    mats["face"] = material("M_MB_Portrait", (.535,.386,.300), .69, portrait_swatch())
    return mats


def load_body(model, library, mats):
    with bpy.data.libraries.load(str(library), link=False) as (source, target):
        assert "GEO-body_female_realistic" in source.objects
        target.objects = ["GEO-body_female_realistic"]
    body = target.objects[0]
    body.name = "01 | Sculpted female base, Blender Studio CC0"
    body.modifiers.clear()
    body.animation_data_clear()
    body.parent = None
    body.location = body.rotation_euler = (0, 0, 0)
    body.scale = (1, 1, 1)
    model.keep(body)
    vertices = body.data.vertices
    floor = min(v.co.z for v in vertices)
    height = max(v.co.z for v in vertices) - floor
    scale = 1.775 / height
    for vertex in vertices:
        x, y, z = vertex.co
        x, y, z = x * scale, y * scale, (z - floor) * scale
        if z < .116:
            into_boot = min(1.0, (.116 - z) / .055)
            sign = 1 if x >= 0 else -1
            x = x*(1-.35*into_boot) + sign*.134*.35*into_boot
            y = y*(1-.26*into_boot) - .042*.26*into_boot
            z = max(.027, z)
        if 1.53 < z < 1.64:
            x *= 1 + .027 * math.exp(-((z - 1.573)/.031) ** 2)
        vertex.co = (x, y, z)
    body.data.materials.clear()
    for key in ("skin", "face", "under"):
        body.data.materials.append(mats[key])
    uv = body.data.uv_layers.active
    uv.name = "UVMap"
    for poly in body.data.polygons:
        center = sum((vertices[v].co for v in poly.vertices), Vector()) / len(poly.vertices)
        if center.z > 1.522:
            poly.material_index = 1
            for loop in poly.loop_indices:
                pt = vertices[body.data.loops[loop].vertex_index].co
                uv.data[loop].uv = (math.atan2(pt.x, -(pt.y + .055)) / TAU + .5,
                                    min(1, max(0, (pt.z - 1.49) / .30)))
        elif (center.z > 1.477 and abs(center.x) < .105) or (abs(center.x) > .361 and center.z < .969):
            poly.material_index = 0
        else:
            poly.material_index = 2
    body.data.update()
    smooth(body)
    return body


ARM = [
    (.90,.387,-.058,.039,.056), (.95,.361,-.023,.043,.053),
    (1.00,.336,-.004,.047,.051), (1.08,.300,.010,.049,.054),
    (1.15,.266,.020,.047,.058), (1.24,.239,.018,.053,.062),
    (1.34,.208,.013,.060,.066), (1.42,.182,.008,.057,.061),
    (1.47,.155,.002,.043,.051), (1.51,.132,-.006,.020,.030),
]
LEG = [
    (.20,.132,.047,.049,.057), (.28,.133,.043,.065,.064),
    (.38,.130,.035,.070,.073), (.49,.119,.007,.068,.073),
    (.59,.115,-.009,.077,.083), (.70,.112,-.014,.089,.103),
    (.80,.104,-.011,.109,.115), (.88,.093,.005,.110,.129),
    (.96,.086,.000,.107,.133),
]
BOOT = [
    (0,.150,-.037,.059,.131), (.022,.150,-.037,.060,.131), (.045,.147,-.025,.057,.118),
    (.070,.143,-.004,.054,.098), (.105,.138,.027,.049,.070),
    (.145,.136,.049,.045,.058), (.208,.134,.044,.052,.064),
    (.260,.131,.041,.058,.071), (.294,.130,.038,.063,.074),
]
TORSO = [
    (.95,.195,-.004,.143,.145), (1.00,.176,-.012,.153,.125),
    (1.09,.151,-.026,.146,.110), (1.17,.166,-.025,.150,.115),
    (1.29,.200,-.024,.158,.121), (1.40,.211,-.011,.130,.124),
    (1.48,.164,-.019,.108,.100), (1.515,.120,-.024,.089,.086),
]


def limb(table, side, z, angle, folds=0.0, inset=0.0):
    x, y, a, b = sample(table, z)
    wrinkle = folds * (.004 * math.sin(7*angle + 44*z) + .0036 * math.cos(4*angle - 38*z))
    return Vector((side*x + (a + inset + wrinkle)*math.sin(angle),
                   y - (b + inset + wrinkle)*math.cos(angle), z))


def section_grid(table, side, z0, z1, rows, columns, folds=0.0, inset=0.0, start=0.0, arc=TAU):
    samples = columns + 1 if arc < TAU else columns
    return [[limb(table, side, z0 + (z1-z0)*i/rows, start + arc*j/columns, folds, inset)
             for j in range(samples)] for i in range(rows + 1)]


def wearables(model, mats):
    def coat(angle, z, thickness=0.0):
        x, y, f, b = sample(TORSO, z)
        c, s = math.cos(angle), math.sin(angle)
        drape = .004 * math.sin(7*angle + 14*z) + .003 * math.cos(13*angle - 24*z)
        f += .033 * math.exp(-((z-1.265)/.107) ** 2)
        scapula = .033*max(0, -c)*math.exp(-((z-1.391)/.113) ** 2)
        b += scapula
        x += .43 * scapula
        return Vector(((x + thickness + drape)*s,
                       y - ((f if c >= 0 else b) + thickness + drape)*c,
                       z))

    # The upper coat closes on an offset overlap instead of a centered jacket seam.
    rows = []
    for i in range(34):
        row = []
        for j in range(72):
            angle = TAU*j/72
            neck = max(0, math.cos(angle))
            z = .990 + (1.508 - .159 * neck**4 - .990)*i/33
            row.append(coat(angle, z))
        rows.append(row)
    model.grid("02 | Petrol wrap coat", rows, mats["cloth"], loop=True, thickness=.007, repeat=(2, 2))
    model.piping("Coat lined neckline", rows[-1] + [rows[-1][0]], .0031, mats["trim"])

    # A charcoal insert meets the open collar at a continuous neckline.
    collar_table = [
        (1.34,.138,-.025,.130,.099), (1.436,.122,-.021,.106,.105),
        (1.482,.080,-.025,.088,.083), (1.535,.076,-.029,.077,.067),
    ]
    collar = []
    for i in range(13):
        f = i/12
        row = []
        for t in np.linspace(.52, TAU-.52, 57):
            z = 1.386 + (1.542 - .046 * max(0, math.cos(t)) - 1.386)*f
            w, y, front, back = sample(collar_table, z)
            row.append(Vector((w*math.sin(t), y - (front if math.cos(t) > 0 else back)*math.cos(t), z)))
        collar.append(row)
    model.grid("03 | High open collar", collar, mats["cloth"], thickness=.006, repeat=(3, 1))
    model.piping("Standing collar edge", collar[-1], .0028, mats["trim"])
    under = []
    for z in np.linspace(1.343,1.515,23):
        w, y, f, b = sample(collar_table,z)
        under.append([Vector(((w+.014)*math.sin(TAU*j/56),
                              y-((f if math.cos(TAU*j/56)>0 else b)+.016)*math.cos(TAU*j/56), z))
                      for j in range(56)])
    model.grid("Inset at throat", under, mats["under"], loop=True, thickness=.003)

    overlap = []
    for i in range(37):
        f = i/36
        z = 1.504 - .515*f
        t = .94 - 1.43*f
        overlap.append([coat(t + width, z, .011) for width in (-.19,-.10,0,.10,.19)])
    model.grid("04 | Diagonal overlap", overlap, mats["cloth"], thickness=.005, repeat=(1, 3))
    for j in (0, 4):
        model.piping(f"Overlap olive edge {j}", [row[j] for row in overlap], .0027, mats["trim"])
    waist = []
    for i in range(7):
        f = i/6
        waist.append([coat(TAU*j/64, 1.011 + .057*f + .009*math.sin(TAU*j/64+.5), .012)
                      for j in range(64)])
    model.grid("05 | Reinforced waist", waist, mats["cloth"], loop=True, thickness=.005, repeat=(4, 1))
    model.piping("Waist cut seam", waist[0] + [waist[0][0]], .0029, mats["edge"])

    trousers = []
    for side, label in ((1, "L"), (-1, "R")):
        pants = model.grid(f"06 | Trousers {label}", section_grid(LEG, side, .213, .960, 47, 44, 1.15),
                           mats["under"], loop=True, thickness=.005, repeat=(3, 3))
        trousers.append(BVHTree.FromPolygons([vert.co for vert in pants.data.vertices],
                                             [poly.vertices[:] for poly in pants.data.polygons]))
        outseam = [limb(LEG, side, z, side*math.pi/2, 1.15, .003)
                   for z in np.linspace(.30, .64, 26)]
        model.piping(f"Trouser outside seam {label}", outseam, .0012, mats["stitch"])
        model.grid(f"07 | Continuous sleeve {label}", section_grid(ARM, side, .924, 1.494, 48, 40, .75, .003),
                   mats["under"], loop=True, thickness=.005, repeat=(3, 4))
        guard = section_grid(ARM, side, .915, 1.121, 27, 35, 0, .011, -.6, 4.9)
        model.grid(f"08 | Tapered bracer {label}", guard, mats["leather"], thickness=.006, repeat=(2, 3))
        for j in (0, 11, 24, 35):
            model.piping(f"Bracer stitched rib {label} {j}", [row[j] for row in guard], .0018, mats["stitch"])
        for i, z in enumerate((.919, .960, 1.041, 1.108)):
            strap = section_grid(ARM, side, z, z+.014, 4, 40, 0, .014)
            model.grid(f"Bracer strap {label} {i}", strap, mats["leather"], loop=True, thickness=.003, repeat=(3, 1))
            model.piping(f"Bracer strap edge {label} {i}", strap[-1] + [strap[-1][0]], .00175, mats["trim"])

        model.grid(f"09 | Wrapped boot {label}", section_grid(BOOT, side, .016, .293, 32, 44, .24),
                   mats["leather"], loop=True, capped=True, repeat=(2, 3))
        model.grid(f"Boot sole and welt {label}", section_grid(BOOT, side, 0, .024, 5, 44, 0, .009),
                   mats["edge"], loop=True, capped=True, repeat=(2, 1))
        for i, z in enumerate((.119,.151,.189,.225,.262)):
            bands = section_grid(BOOT, side, z, z+.018, 5, 44, .2, .006)
            for row in bands:
                for index, point in enumerate(row):
                    point.z += .007 * math.cos(TAU*index/44 + i*.7)
            model.grid(f"Boot wrap {label} {i}", bands, mats["leather"], loop=True, thickness=.003, repeat=(3, 1))
        model.piping(f"Boot toe seam {label}", [limb(BOOT, side, z, side*.59, .23, .003)
                                                for z in np.linspace(.041,.153,18)], .0017, mats["stitch"])

    def lower_panel(t, h, hem, swing, offset):
        c, s = math.cos(t), math.sin(t)
        depth = (.149 if c > 0 else .143) + .020*h
        span = .189 + (.095 + swing)*h
        wrinkle = h * (.004*math.sin(10*t + 11*h) + .004*math.cos(19*t-12*h))
        z = 1.031 + (hem - 1.031)*h
        base = Vector((0, -.012, z))
        pos = Vector(((span + wrinkle + offset)*s, base.y - (depth + wrinkle + offset)*c, z))
        axis = (pos - base).normalized()
        for bvh in trousers:
            hit, _, _, _ = bvh.ray_cast(base + axis*.47, -axis, .47)
            if hit is not None and (hit - base).length + .018 > (pos - base).length:
                pos = hit + axis*.018
        return pos

    for label, a, b, low, slope, flare in (
        ("Asymmetric left", .23, 2.18, .424, .105, .008),
        ("Right wrap", -2.21, -.39, .435, -.095, .014),
        ("Split rear left", 2.14, 3.13, .477, -.058, -.008),
        ("Split rear right", 3.16, 4.14, .441, .059, -.005),
    ):
        fn = [[lower_panel(a+(b-a)*j/33, 1-i/43, low+slope*(1-j/33), flare, .002)
               for j in range(34)] for i in range(44)]
        for _ in range(3):
            fn = [[p if i in (0,43) or j in (0,33) else
                   p*.55 + (fn[i-1][j] + fn[i+1][j] + fn[i][j-1] + fn[i][j+1])*.1125
                   for j,p in enumerate(row)] for i,row in enumerate(fn)]
        model.grid(f"10 | {label} coat panel", fn, mats["cloth"], thickness=.005, repeat=(2, 3))
        stitched = [row[0] for row in reversed(fn)] + fn[0][1:] + [row[-1] for row in fn[1:]]
        model.piping(f"{label} binding", stitched, .0030, mats["trim"])

    center_tab = []
    for i in range(26):
        f = i/25
        center_tab.append([Vector(((j/8-.5)*.067 - .062 + .014*f,
                                   -.174 - .036*math.sin(math.pi*f*.71) + .006*(j/8-.5)**2,
                                   1.055 - .461*f))
                           for j in range(9)])
    model.grid("11 | Hanging front tab", center_tab, mats["cloth"], thickness=.006, repeat=(1, 4))
    model.piping("Front tab bound sides", [r[0] for r in center_tab] + center_tab[-1][1:] +
                 [r[-1] for r in reversed(center_tab[:-1])], .0028, mats["trim"])

    # Four visible three-notch bronze tabs carry the motif from the selected pafta.
    for i, (x, z, projection, tilt) in enumerate((
        (-.079,1.405,-.133,.21), (-.061,1.301,-.175,.10), (-.038,1.059,-.191,.02), (-.055,.852,-.216,-.10)
    )):
        if z > .99:
            angle = math.asin(x / sample(TORSO, z)[0])
            projection = min(projection, coat(angle, z, .013).y - .005)
        notch_plate(model, f"12 | Three-notch seal clasp {i+1}", (x, projection, z), tilt, mats)
    for i, (center_x, y, z) in enumerate(((-.073,-.167,1.195), (-.065,-.182,1.005))):
        angle = math.asin(center_x / sample(TORSO, z)[0])
        y = min(y, coat(angle, z, .015).y - .004)
        attach = Vector((center_x, y, z))
        tie_knot(model, f"Front hemp closure {i+1}", attach, mats)
    for side, label in ((-1,"R"), (1,"L")):
        tie_knot(model, f"Waist side tie {label}", Vector((side*.165,.065,1.037)), mats, side=side)


def notch_plate(model, name, center, tilt, mats):
    outline = ((-.033,-.021), (.032,-.021), (.032,-.014), (.017,-.014), (.017,-.008),
               (.032,-.008), (.032,-.002), (.017,-.002), (.017,.004), (.032,.004),
               (.032,.010), (.017,.010), (.017,.015), (.032,.015), (.032,.021), (-.033,.021))
    x, y, z = center
    points = [(x+u*math.cos(tilt)-v*math.sin(tilt), y+depth, z+u*math.sin(tilt)+v*math.cos(tilt))
              for depth in (0, .006) for u,v in outline]
    n = len(outline)
    faces = [tuple(range(n)), tuple(range(n,2*n))]
    faces.extend((i, (i+1)%n, n+(i+1)%n, n+i) for i in range(n))
    data = bpy.data.meshes.new(name)
    data.from_pydata(points, [], faces)
    data.update()
    recalc(data)
    model.keep(bpy.data.objects.new(name, data))
    data.materials.append(mats["bronze"])
    model.piping(name + " brass outline", [Vector(v) for v in points[:n]+points[:1]], .0017, mats["trim"])


def tie_knot(model, name, p, mats, side=0):
    ellipsoid(model, name + " knot", p, (.014,.009,.009), mats["rope"])
    for sign in (-1, 1):
        dx = (side if side else sign)*.017
        model.piping(name + f" tail {sign}", [p, p+Vector((dx*.8, -.009, -.028)),
                     p+Vector((dx, .003, -.066-.017*(sign>0)))], .0032, mats["rope"])
        model.piping(name + f" loop {sign}", [p, p+Vector((sign*.022,-.003,.009)),
                     p+Vector((sign*.025,-.006,.002)), p], .0024, mats["rope"])


def face_and_braid(model, body, mats):
    bvh = BVHTree.FromPolygons([v.co for v in body.data.vertices], [p.vertices[:] for p in body.data.polygons])
    for side, label in ((-1, "R"), (1, "L")):
        p = Vector((side*.035,-.1272,1.659))
        ellipsoid(model, f"Sclera {label}", p, (.015,.0142,.0128), mats["orb"])
        ellipsoid(model, f"Iris {label}", p+Vector((0,-.0139,-.0010)), (.0065,.0017,.0061), mats["iris"])
        ellipsoid(model, f"Pupil {label}", p+Vector((0,-.0153,-.0010)), (.0029,.0008,.0029), mats["brow"])
        eyebrow = []
        for row in (0, 1):
            strip = []
            for i in range(22):
                u = i/21
                x = side*(.017+.047*u)
                z = 1.678 + .012*math.sin(.10+2.64*u) + (row-.5)*(.001+.0047*math.sin(math.pi*u))
                hit, _, _, _ = bvh.ray_cast(Vector((x,-.40,z)), Vector((0,1,0)))
                assert hit is not None
                strip.append(hit + Vector((0,-.0009,0)))
            eyebrow.append(strip)
        model.grid(f"Brow {label}", eyebrow, mats["brow"], thickness=.0006)

    crown = Vector((0,-.045,1.680))
    radii = Vector((.097,.119,.121))

    def scalp(angle, height, lift=0):
        limit = 1.08 + .98*(1-math.cos(angle))*.5 + .032*math.cos(5*angle)
        polar = .030 + height*limit
        lift += .0012*math.sin(19*angle + 8*height)*math.sin(polar)
        return crown + Vector(((radii.x+lift)*math.sin(polar)*math.sin(angle),
                               -(radii.y+lift)*math.sin(polar)*math.cos(angle),
                               (radii.z+lift)*math.cos(polar)))

    scalp_shell = [[scalp(TAU*j/64, 1-i/26) for j in range(64)] for i in range(27)]
    model.grid("13 | Pulled-back scalp", scalp_shell, mats["hair"], loop=True, thickness=.004, repeat=(4, 3))
    for i, angle in enumerate(np.linspace(-2.25, 2.25, 19)):
        swept = []
        for j in range(24):
            t = j/23
            w = .028*math.sin(math.pi*t) + .007
            theta = angle + math.copysign(1.27*t, angle if angle else 1)
            polar = (.72 + .21*abs(angle)/2.25) * (1-t) + .938*t
            swept.append([scalp(theta+(c/6-.5)*w*4, polar-.057*math.sin(math.pi*c/6),
                                .003 + .006*math.sin(math.pi*t)*math.sin(math.pi*c/6))
                          for c in range(7)])
        model.grid(f"Swept crown ridge {i+1:02}", swept, mats["hair"], thickness=.002, repeat=(1, 2))
    for i, side in enumerate(np.linspace(-.070,.070,17)):
        flow = []
        for j in range(27):
            f = j/26
            y = -.139 + .209*f
            rx = side*(1-.42*f) + .008*math.sin(math.pi*f) * (1-abs(side)/.09)
            normalized_y = (y-crown.y)/radii.y
            max_x = radii.x * math.sqrt(max(.015, .982-normalized_y**2))
            rx = max(-.90*max_x, min(.90*max_x, rx))
            cross = min(.18*max_x, .009*math.sin(math.pi*f)**.65 + .002)
            row = []
            for k in range(7):
                x = rx + (k/6-.5)*cross
                h = math.sqrt(max(.016, 1 - (x/radii.x)**2 - normalized_y**2))
                lift = .0017 + .0043*math.sin(math.pi*f)*math.sin(math.pi*k/6)
                row.append(Vector((x,y,crown.z+radii.z*h+lift)))
            flow.append(row)
        model.grid(f"Combed crown strip {i+1:02}", flow, mats["hair"], thickness=.0018, repeat=(1, 3))

    # Three woven locks follow the back, with a fabric tie above the loose tip.
    back_surfaces = [BVHTree.FromPolygons([v.co for v in obj.data.vertices],
                                        [p.vertices[:] for p in obj.data.polygons])
                     for obj in model.parts if obj.name in ("02 | Petrol wrap coat", "03 | High open collar")]
    path = []
    for i in range(117):
        t = i/116
        z = 1.691 - .477*t
        y = .040 + .073*math.sin(math.pi*t*.74)
        for surface in back_surfaces:
            hit, _, _, _ = surface.ray_cast(Vector((0, .44, z)), Vector((0, -1, 0)))
            if hit is not None:
                y = max(y, hit.y + .030*(1-.62*t))
        path.append(y)
    for _ in range(5):
        path = [y if index in (0, 116) else max(y, .58*y+.21*(path[index-1]+path[index+1]))
                for index,y in enumerate(path)]
    for strand in range(3):
        shell = []
        for i in range(117):
            t = i/116
            width = .016*(1-.68*t)
            angle = TAU*(8.3*t + strand/3)
            center = Vector((width*math.cos(angle), path[i] + .72*width*math.sin(angle), 1.691 - .477*t))
            radius = .014*(1-.61*t) * (1 + .14*math.sin(2*angle))
            shell.append([center + Vector((radius*math.cos(TAU*j/12), radius*math.sin(TAU*j/12), 0))
                          for j in range(12)])
        model.grid(f"14 | Braid strand {strand+1}", list(reversed(shell)), mats["hair"], loop=True, capped=True,
                   repeat=(1, 7))
    braid_end = Vector((0,path[-1],1.215))
    model.piping("Braid binding", [braid_end+Vector((.011*math.cos(TAU*i/20),.010*math.sin(TAU*i/20),.003*i/20))
                                  for i in range(21)], .0027, mats["leather"])
    for i in range(6):
        start = braid_end + Vector(((i-2.5)*.0028,0,.003))
        model.piping(f"Braid loose tip {i+1}", [start, start+Vector((.002,.006,-.022)),
                     start+Vector((0,.007,-.039 + (i%2)*.006))], .0016, mats["hair"])


def main():
    args = sys.argv[sys.argv.index("--") + 1:]
    library = Path(args[0]).resolve()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    model = Model()
    model.collection.name = "MB | Model parts"
    mats = make_materials()
    body = load_body(model, library, mats)
    wearables(model, mats)
    face_and_braid(model, body, mats)
    publish(model, body, library, REFERENCE, OUTPUT, QA, "SM_MuhurBekcisi_R01", render="--render" in args)


if __name__ == "__main__":
    main()
