"""The FARO coast, modelled and animated in code with Blender (pip install bpy).

A town without power. The lighthouse beam crosses it, and every window it touches lights up: each one is someone found.
Then a line of light joins two houses, and it dawns. The site plays these frames as the visitor scrolls.

  python art/coast.py --frame 60 --out /tmp/test.png       one still
  python art/coast.py --all --out art/frames               the whole sequence
  python art/coast.py --save art/coast.blend               the scene, to open in Blender
"""
import argparse
import math
import random

import bpy
from mathutils import Vector

FRAMES = 96
rnd = random.Random(7)


def srgb(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1]


def material(name, color, rough=0.9, emission=None, strength=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = srgb(color)
    b.inputs["Roughness"].default_value = rough
    if emission:
        b.inputs["Emission Color"].default_value = srgb(emission)
        b.inputs["Emission Strength"].default_value = strength
    return m


def mesh(name, verts, faces, mat, smooth=False):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    o = bpy.data.objects.new(name, me)
    bpy.context.collection.objects.link(o)
    for m in (mat if isinstance(mat, list) else [mat]):
        me.materials.append(m)
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    return o


def ring(r, z, n, cx=0, cy=0, turn=0):
    return [(cx + r * math.cos(2 * math.pi * i / n + turn), cy + r * math.sin(2 * math.pi * i / n + turn), z) for i in range(n)]


def lathe(name, profile, n, mat, cx=0, cy=0, smooth=False):
    v, f = [], []
    for r, z in profile:
        v += ring(max(r, 0.001), z, n, cx, cy)
    for k in range(len(profile) - 1):
        for i in range(n):
            a, b = k * n + i, k * n + (i + 1) % n
            f.append((a, b, b + n, a + n))
    f.append(tuple(range((len(profile) - 1) * n, len(profile) * n)))
    return mesh(name, v, f, mat, smooth)


def ground(x, y):
    """Height of the land. The town climbs a hill on the right; the lighthouse has its own rock."""
    shore = 1.6 + 0.9 * math.sin(y * 0.42 + 0.6) + 0.35 * math.sin(y * 1.3)
    d = x - shore
    h = -0.6 if d < -0.5 else 0.25 + max(0, d) * 0.30 + 0.32 * math.sin(x * 0.7 + y * 0.45) * min(1, max(0, d) / 4)
    if d > 0:
        h += 0.004 * d * d * (0.7 + 0.3 * math.sin(y * 0.3))
    rx, ry = x + 5.2, y + 1.4
    rock = 1.25 - 0.42 * (rx * rx * 0.55 + ry * ry * 0.8) + 0.22 * math.sin(3.1 * x) * math.cos(2.7 * y)
    return max(h, rock)


def key(target, path, frame, value, index=-1):
    if index >= 0:
        getattr(target, path)[index] = value
    else:
        setattr(target, path, value)
    target.keyframe_insert(path, frame=frame, index=index)


def build():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, FRAMES

    land = material("land", "2c4a52")
    grass = material("grass", "3d6358")
    rock = material("rock", "52636c")
    walls = [material(f"wall{i}", c) for i, c in enumerate(["d9dfe0", "c5d3d8", "e2d3bd", "b7c6cf", "d3b9a6"])]
    roofs = [material(f"roof{i}", c) for i, c in enumerate(["8a4a3c", "6e3d3a", "4d5f6e", "9a5b45"])]
    white, navy = material("white", "eef2f2", 0.6), material("navy", "10314f", 0.6)
    dark = material("dark", "14222c")

    # sea: small facets that catch the moon and the beam
    n, size = 150, 74
    v = [((i / n - 0.5) * size, (j / n - 0.42) * size,
          0.05 * math.sin(i * 0.9 + j * 0.35) + 0.045 * math.sin(j * 1.1 - i * 0.25) + rnd.uniform(-0.02, 0.02)) for j in range(n + 1) for i in range(n + 1)]
    f = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i) for j in range(n) for i in range(n)]
    sea = material("sea", "0e3a55", 0.22)
    mesh("Sea", v, f, sea)

    # land: low-poly, steep faces are rock
    nx, ny, x0, x1, y0, y1 = 96, 104, -8.5, 25, -11, 27
    v = []
    for j in range(ny + 1):
        for i in range(nx + 1):
            x = x0 + (x1 - x0) * i / nx + rnd.uniform(-0.08, 0.08)
            y = y0 + (y1 - y0) * j / ny + rnd.uniform(-0.08, 0.08)
            v.append((x, y, ground(x, y) + rnd.uniform(-0.05, 0.05)))
    f = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            f += [(a, a + 1, a + nx + 2), (a, a + nx + 2, a + nx + 1)]
    o = mesh("Land", v, f, [grass, rock, land])
    for p in o.data.polygons:
        p.material_index = 1 if p.normal.z < 0.8 or p.center.z < 0.35 else 0 if rnd.random() < 0.6 else 2

    # lighthouse
    lx, ly = -5.2, -1.4
    base = ground(lx, ly) - 0.15
    H = 4.6
    rad = lambda t: 0.62 - 0.24 * t  # noqa: E731
    for k in range(5):
        a, b = k / 5, (k + 1) / 5
        lathe(f"Tower{k}", [(rad(a), base + H * a), (rad(b), base + H * b)], 28, white if k % 2 == 0 else navy, lx, ly, True)
    top = base + H
    lathe("Gallery", [(0.38, top), (0.62, top + 0.02), (0.62, top + 0.13), (0.3, top + 0.13)], 28, navy, lx, ly)
    lamp = material("lamp", "ffc629", 0.4, "ffd766", 0)
    lathe("Lamp", [(0.24, top + 0.13), (0.26, top + 0.35), (0.24, top + 0.62)], 20, lamp, lx, ly, True)
    for i in range(8):
        a = 2 * math.pi * i / 8
        lathe(f"Post{i}", [(0.022, top + 0.1), (0.022, top + 0.68)], 6, dark, lx + 0.33 * math.cos(a), ly + 0.33 * math.sin(a))
    lathe("Cap", [(0.42, top + 0.66), (0.4, top + 0.72), (0.06, top + 1.08), (0.03, top + 1.3)], 24, navy, lx, ly, True)

    # houses
    houses, tries = [], 0
    while len(houses) < 74 and tries < 9000:
        tries += 1
        x, y = rnd.uniform(3.2, 18), rnd.uniform(-6.5, 21)
        z = ground(x, y)
        if z < 0.55 or any((x - a) ** 2 + (y - b) ** 2 < 1.75 for a, b, *_ in houses):
            continue
        houses.append((x, y, z, rnd.uniform(0.82, 1.15), rnd.uniform(0.66, 0.9), rnd.uniform(0.6, 1.05), rnd.choice([0, 0, math.pi / 2]) + rnd.uniform(-0.16, 0.16)))
    lamp_top = Vector((lx, ly, top + 0.38))
    angles = [math.atan2(h[1] - ly, h[0] - lx) for h in houses]
    lo, hi = min(angles) - 0.12, max(angles) + 0.12

    START, END = 20, 62  # frames in which the beam crosses the town
    lit = {}
    for k, (x, y, z, w, d, h, turn) in enumerate(houses):
        c, sn = math.cos(turn), math.sin(turn)
        def at(px, py, pz):
            return (x + px * c - py * sn, y + px * sn + py * c, z + pz)
        a, b, g = w / 2, d / 2, h + rnd.uniform(0.3, 0.45)
        vs = [at(px, py, pz) for px, py, pz in [(-a, -b, -0.7), (a, -b, -0.7), (a, b, -0.7), (-a, b, -0.7), (-a, -b, h), (a, -b, h), (a, b, h), (-a, b, h), (-a, 0, g), (a, 0, g)]]
        mesh(f"House{k}", vs, [(0, 1, 5, 4), (1, 2, 6, 9, 5), (2, 3, 7, 6), (3, 0, 4, 8, 7)], walls[k % 5])
        e, t = 0.09, 0.05
        rv = [at(px, py, pz + t) for px, py, pz in [(-a - e, -b - e, h - e * 0.7), (a + e, -b - e, h - e * 0.7), (a + e, 0, g), (-a - e, 0, g), (a + e, b + e, h - e * 0.7), (-a - e, b + e, h - e * 0.7)]]
        roof = mesh(f"Roof{k}", rv, [(0, 1, 2, 3), (3, 2, 4, 5)], roofs[(k * 7) % 4])
        roof.modifiers.new("thick", "SOLIDIFY").thickness = 0.06
        # windows on the four sides, one material per house so each home lights up on its own
        wm = material(f"window{k}", "1d3444", 0.25, "ffc24d", 0)
        vs, fs = [], []
        def pane(cx, cz, side):
            ww, hh, out = 0.075, 0.105, 0.012
            q = {0: lambda u, q: (u, -b - out, q), 1: lambda u, q: (a + out, u, q), 2: lambda u, q: (u, b + out, q), 3: lambda u, q: (-a - out, u, q)}[side]
            i = len(vs)
            vs.extend(at(*q(cx + du, cz + dv)) for du, dv in ((-ww, -hh), (ww, -hh), (ww, hh), (-ww, hh)))
            fs.append((i, i + 1, i + 2, i + 3))
        for side, half in ((0, a), (1, b), (2, a), (3, b)):
            for u in (-half * 0.48, half * 0.48):
                pane(u, h * 0.55, side)
        mesh(f"Windows{k}", vs, fs, wm)
        when = START + (END - START) * (hi - angles[k]) / (hi - lo)
        lit[k] = when
        em = wm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
        power = rnd.uniform(5, 9) if rnd.random() < 0.86 else 0
        for fr, val in ((max(1, when - 1), 0), (when + 1.5, power * 2.2), (when + 7, power)):
            em.default_value = val
            em.keyframe_insert("default_value", frame=fr)

    # trees
    leaf = [material("leaf0", "2f5b4d"), material("leaf1", "396a55")]
    for i in range(150):
        x, y = rnd.uniform(3.4, 22), rnd.uniform(-9, 25)
        z = ground(x, y)
        if z < 0.6 or any((x - q[0]) ** 2 + (y - q[1]) ** 2 < 0.75 for q in houses):
            continue
        r = rnd.uniform(0.16, 0.32)
        lathe(f"Tree{i}", [(r, z + 0.12), (r * 0.62, z + 0.1 + r * 1.3), (0.02, z + 0.1 + r * 3.1)], 7, leaf[i % 2], x, y)

    # boats
    for i, (x, y, turn) in enumerate([(-0.6, -4.6, 0.5), (-1.7, 3.2, 2.2), (-3.2, 7.4, 1.1)]):
        c, sn = math.cos(turn), math.sin(turn)
        pts = [(-0.5, 0, 0.16), (-0.3, -0.17, 0.14), (0.35, -0.15, 0.14), (0.35, 0.15, 0.14), (-0.3, 0.17, 0.14), (-0.3, 0, -0.06), (0.3, 0, -0.06)]
        mesh(f"Boat{i}", [(x + a * c - b * sn, y + a * sn + b * c, z + 0.05) for a, b, z in pts], [(0, 1, 5), (1, 2, 6, 5), (2, 3, 6), (3, 4, 5, 6), (4, 0, 5), (0, 1, 2, 3, 4)], [walls[2], roofs[0], walls[1]][i])

    # beam: a soft cone for the eye and a spot light for the town, turning together
    pivot = bpy.data.objects.new("Beam pivot", None)
    pivot.location = lamp_top
    bpy.context.collection.objects.link(pivot)
    length, n = 34, 40
    v = [(0.12, 0.10 * math.cos(2 * math.pi * i / n), 0.10 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    v += [(length, 2.1 * math.cos(2 * math.pi * i / n), 2.1 * math.sin(2 * math.pi * i / n)) for i in range(n)]
    glow = bpy.data.materials.new("beam")
    glow.use_nodes = True
    nt = glow.node_tree
    nt.nodes.clear()
    out, mix = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeMixShader")
    clear, emit = nt.nodes.new("ShaderNodeBsdfTransparent"), nt.nodes.new("ShaderNodeEmission")
    emit.inputs["Color"].default_value = srgb("ffdf8a")
    emit.inputs["Strength"].default_value = 1.6
    coord, sep = nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    fall = nt.nodes.new("ShaderNodeMapRange")
    for k, val in (("From Min", 0), ("From Max", length * 0.62), ("To Min", 0.42), ("To Max", 0)):
        fall.inputs[k].default_value = val
    face, soft = nt.nodes.new("ShaderNodeLayerWeight"), nt.nodes.new("ShaderNodeMath")
    face.inputs["Blend"].default_value = 0.35
    inv = nt.nodes.new("ShaderNodeMath")
    inv.operation = "SUBTRACT"
    inv.inputs[0].default_value = 1
    soft.operation = "MULTIPLY"
    level = nt.nodes.new("ShaderNodeMath")
    level.operation = "MULTIPLY"
    L = nt.links.new
    L(coord.outputs["Object"], sep.inputs[0]); L(sep.outputs["X"], fall.inputs["Value"]); L(face.outputs["Facing"], inv.inputs[1])
    edge = nt.nodes.new("ShaderNodeMath")
    edge.operation, edge.inputs[1].default_value = "POWER", 3.2
    L(inv.outputs[0], edge.inputs[0]); L(edge.outputs[0], soft.inputs[0]); L(fall.outputs[0], soft.inputs[1]); L(soft.outputs[0], level.inputs[0]); L(level.outputs[0], mix.inputs[0])
    L(clear.outputs[0], mix.inputs[1]); L(emit.outputs[0], mix.inputs[2]); L(mix.outputs[0], out.inputs["Surface"])
    cone = mesh("Beam", v, [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)], glow, True)
    cone.parent = pivot
    cone.visible_shadow = cone.visible_diffuse = cone.visible_glossy = False
    spot = bpy.data.lights.new("Beam light", "SPOT")
    spot.color, spot.spot_size, spot.spot_blend, spot.shadow_soft_size = (1, 0.80, 0.48), 0.30, 0.8, 0.12
    so = bpy.data.objects.new("Beam light", spot)
    so.parent = pivot
    so.rotation_euler = (0, -math.pi / 2, 0)
    bpy.context.collection.objects.link(so)
    pivot.rotation_mode = "XYZ"
    tilt = 0.035
    path = [(1, hi + 1.5), (START, hi), (END, lo), (FRAMES, lo - 1.9)]
    for fr, ang in path:
        pivot.rotation_euler = (0, tilt, ang)
        pivot.keyframe_insert("rotation_euler", frame=fr)
    lamp_e = lamp.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    for fr, p in ((1, 0), (5, 0), (11, 1), (84, 1), (FRAMES, 0.25)):
        level.inputs[1].default_value = p
        level.inputs[1].keyframe_insert("default_value", frame=fr)
        key(spot, "energy", fr, 21000 * p)
        lamp_e.default_value = 26 * p + 0.4
        lamp_e.keyframe_insert("default_value", frame=fr)

    # the line that joins two homes
    pair = sorted(range(len(houses)), key=lambda k: (houses[k][0] - 5.0) ** 2 + (houses[k][1] + 3.2) ** 2)[0], sorted(
        range(len(houses)), key=lambda k: (houses[k][0] - 5.6) ** 2 + (houses[k][1] - 12.5) ** 2)[0]
    p, q = (Vector((houses[k][0], houses[k][1], houses[k][2] + houses[k][5] + 0.45)) for k in pair)
    cu = bpy.data.curves.new("Reunion", "CURVE")
    cu.dimensions, cu.bevel_depth, cu.bevel_resolution, cu.resolution_u = "3D", 0.05, 4, 40
    sp = cu.splines.new("BEZIER")
    sp.bezier_points.add(1)
    up = Vector((0, 0, 4.4))
    for bp, co, other in ((sp.bezier_points[0], p, q), (sp.bezier_points[1], q, p)):
        bp.co = co
        toward = (other - co) * 0.22 + up
        bp.handle_left = bp.handle_right = co + toward
        bp.handle_left_type = bp.handle_right_type = "FREE"
        bp.handle_right = co + toward
        bp.handle_left = co + toward
    line = material("line", "ffc629", 0.5, "ffce4a", 9)
    cu.materials.append(line)
    bpy.context.collection.objects.link(bpy.data.objects.new("Reunion", cu))
    key(cu, "bevel_factor_end", 60, 0.0)
    key(cu, "bevel_factor_end", 78, 1.0)
    for name, co, fr in (("From", p, 58), ("To", q, 78)):
        dot = lathe(f"Dot{name}", [(0.02, -0.17), (0.12, -0.12), (0.17, 0), (0.12, 0.12), (0.02, 0.17)], 18, line, 0, 0, True)
        dot.location = co
        for g, sc in ((fr - 1, 0.0), (fr + 3, 1.35), (fr + 7, 1.0)):
            dot.scale = (sc, sc, sc)
            dot.keyframe_insert("scale", frame=g)

    # sky, moon, dawn
    w = bpy.data.worlds.new("Sky")
    s.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    out, bg = nt.nodes.new("ShaderNodeOutputWorld"), nt.nodes.new("ShaderNodeBackground")
    ramp, geo, sp2 = nt.nodes.new("ShaderNodeValToRGB"), nt.nodes.new("ShaderNodeTexCoord"), nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(geo.outputs["Generated"], sp2.inputs[0]); nt.links.new(sp2.outputs["Z"], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], bg.inputs[0]); nt.links.new(bg.outputs[0], out.inputs[0])
    e0, e1 = ramp.color_ramp.elements
    e0.position, e1.position = 0.0, 0.42
    for fr, a, b, st in ((1, "1b4562", "0a2136", 0.75), (66, "1b4562", "0a2136", 0.75), (84, "7f8fa0", "2c5676", 0.95), (FRAMES, "ffd9a8", "8fc0d6", 1.0)):
        e0.color, e1.color = srgb(a), srgb(b)
        e0.keyframe_insert("color", frame=fr); e1.keyframe_insert("color", frame=fr)
        bg.inputs[1].default_value = st
        bg.inputs[1].keyframe_insert("default_value", frame=fr)
    sun = bpy.data.lights.new("Moon and sun", "SUN")
    sun.angle = 0.03
    sob = bpy.data.objects.new("Moon and sun", sun)
    bpy.context.collection.objects.link(sob)
    for fr, col, en, rot in ((1, (0.55, 0.75, 1), 0.7, (0.75, 0.1, -0.7)), (68, (0.55, 0.75, 1), 0.7, (0.75, 0.1, -0.7)),
                             (84, (1, 0.72, 0.5), 1.2, (1.15, 0.0, -0.9)), (FRAMES, (1, 0.8, 0.58), 3.4, (1.05, 0.0, -0.95))):
        key(sun, "energy", fr, en)
        sun.color = col
        sun.keyframe_insert("color", frame=fr)
        sob.rotation_euler = rot
        sob.keyframe_insert("rotation_euler", frame=fr)

    # camera: a slow push from the sea toward the town
    cam = bpy.data.cameras.new("Camera")
    cam.lens = 42
    co = bpy.data.objects.new("Camera", cam)
    bpy.context.collection.objects.link(co)
    aim = bpy.data.objects.new("Aim", None)
    bpy.context.collection.objects.link(aim)
    t = co.constraints.new("TRACK_TO")
    t.target, t.track_axis, t.up_axis = aim, "TRACK_NEGATIVE_Z", "UP_Y"
    for fr, at, look in ((1, (-17.5, -25, 10.4), (2.6, 3.4, 4.3)), (60, (-15.2, -23.2, 9.8), (3.3, 3.4, 4.1)), (FRAMES, (-14.0, -22.4, 9.6), (3.6, 3.4, 4.2))):
        co.location, aim.location = at, look
        co.keyframe_insert("location", frame=fr); aim.keyframe_insert("location", frame=fr)
    s.camera = co


def setup(w, h, samples):
    s = bpy.context.scene
    s.render.engine = "CYCLES"
    s.cycles.device, s.cycles.samples = "CPU", samples
    s.cycles.use_denoising, s.cycles.denoiser = True, "OPENIMAGEDENOISE"
    s.cycles.use_adaptive_sampling, s.cycles.adaptive_threshold = True, 0.06
    s.cycles.max_bounces, s.cycles.diffuse_bounces, s.cycles.glossy_bounces, s.cycles.transparent_max_bounces = 3, 1, 2, 6
    s.cycles.sample_clamp_indirect = 2.0
    s.render.use_persistent_data = True
    s.render.resolution_x, s.render.resolution_y, s.render.resolution_percentage = w, h, 100
    s.view_settings.view_transform, s.view_settings.look = "AgX", "AgX - Medium High Contrast"
    s.view_settings.exposure = 0.35
    s.render.image_settings.file_format = "PNG"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--frame", type=int, action="append")
    ap.add_argument("--all", action="store_true")
    ap.add_argument("--step", type=int, default=1)
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--out", default="art/frames")
    ap.add_argument("--save")
    ap.add_argument("--size", default="1280x720")
    ap.add_argument("--samples", type=int, default=20)
    a = ap.parse_args()
    build()
    setup(*map(int, a.size.split("x")), a.samples)
    if a.save:
        bpy.ops.wm.save_as_mainfile(filepath=a.save)
    s = bpy.context.scene
    for fr in (range(a.start, FRAMES + 1, a.step) if a.all else a.frame or []):
        s.frame_set(fr)
        s.render.filepath = f"{a.out}/{fr:03d}.png" if a.all or len(a.frame) > 1 else a.out
        bpy.ops.render.render(write_still=True)
