"""Your window: the first screen of FARO, modelled in code with Blender (pip install bpy).

Inside, a room that looks at the coast of coast.py. The shutters are the answer: closed until you open them.
Outside, the street where the person who is looking for you stands. He sees only what the shutters let through.

  python art/window.py inside --test a00 --out /tmp/t.png
  python art/window.py inside --out art/frames/wide          every frame, landscape
  python art/window.py inside --tall --out art/frames/tall   every frame, phones
  python art/window.py outside --out art/frames/street
"""
import argparse
import math
import random
import sys
from pathlib import Path

import bpy
from mathutils import Matrix, Vector

sys.path.insert(0, str(Path(__file__).parent))
import coast  # noqa: E402
from coast import key, lathe, material, mesh, srgb  # noqa: E402,F401

EYE = Vector((-14.2, -19.4, 8.7))
LOOK = Vector((1.2, 2.2, 0))
W, H, FAR = 1.87, 1.2, 2.2      # the opening, and how far the eye is from it
MID = -0.36                     # height of its centre against the eye
ARRIVE, SWING = 14, 12


def box(name, x0, x1, y0, y1, z0, z1, mat, parent=None, bevel=0.0):
    v = [(x, y, z) for z in (z0, z1) for y in (y0, y1) for x in (x0, x1)]
    o = mesh(name, v, [(0, 2, 3, 1), (4, 5, 7, 6), (0, 1, 5, 4), (2, 6, 7, 3), (0, 4, 6, 2), (1, 3, 7, 5)], mat)
    if bevel:
        m = o.modifiers.new("soft", "BEVEL")
        m.width, m.segments = bevel, 2
    o.parent = parent
    return o


def empty(name, at, parent=None):
    o = bpy.data.objects.new(name, None)
    bpy.context.collection.objects.link(o)
    o.location, o.parent = at, parent
    return o


def lamp(name, kind, at, energy, color, parent=None, size=0.05):
    li = bpy.data.lights.new(name, kind)
    li.energy, li.color = energy, color
    if kind == "POINT":
        li.shadow_soft_size = size
    o = bpy.data.objects.new(name, li)
    o.location, o.parent = at, parent
    bpy.context.collection.objects.link(o)
    return o


def shutters(parent, w, h, z, y, mat, thick=0.035, slats=13):
    """Two louvred leaves. Each hangs from its outer edge, so turning its hinge opens it outward."""
    out = []
    for side in (-1, 1):
        hinge = empty(f"Hinge{side}", (side * w / 2, y, z), parent)
        lw, inx = w / 2 - 0.004, -side
        def part(n, a, b, z0, z1, d=thick):
            xs = sorted((inx * a, inx * b))
            box(f"Leaf{side}{n}", xs[0], xs[1], 0, d, z0, z1, mat, hinge, 0.006)
        s = 0.085
        part("a", 0, s, -h / 2, h / 2); part("b", lw - s, lw, -h / 2, h / 2)
        part("c", s, lw - s, h / 2 - s, h / 2); part("d", s, lw - s, -h / 2, -h / 2 + s * 1.3); part("e", s, lw - s, -0.035, 0.035)
        for half in (0, 1):
            z0, z1 = ((-h / 2 + s * 1.3, -0.035), (0.035, h / 2 - s))[half]
            n = slats // 2
            for i in range(n):
                c, hh = z0 + (z1 - z0) * (i + 0.5) / n, (z1 - z0) / n * 0.60
                xs = sorted((inx * s, inx * (lw - s)))
                v = [(x, 0.004 + (thick - 0.008) * q, c + hh * (0.5 - q) * 1.5 + t) for x in xs for q in (0, 1) for t in (-0.004, 0.004)]
                o = mesh(f"Slat{side}{half}{i}", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (1, 5, 7, 3), (0, 2, 6, 4)], mat)
                o.parent = hinge
        out.append((side, hinge))
    return out


def turn(leaves, opened):
    """0 closed, 1 wide open."""
    for side, hinge in leaves:
        hinge.rotation_euler = (0, 0, side * -math.radians(1.5 + 118 * opened))


def halo(name, at, size, color, parent=None):
    """A soft glow around a light, always facing +Y or whatever turns it. Returns its strength socket."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    N, L = nt.nodes.new, nt.links.new
    out, add = N("ShaderNodeOutputMaterial"), N("ShaderNodeAddShader")
    clear, emit = N("ShaderNodeBsdfTransparent"), N("ShaderNodeEmission")
    co, grad, power, mul = N("ShaderNodeTexCoord"), N("ShaderNodeTexGradient"), N("ShaderNodeMath"), N("ShaderNodeMath")
    grad.gradient_type, power.operation, mul.operation = "SPHERICAL", "POWER", "MULTIPLY"
    power.inputs[1].default_value = 3.0
    emit.inputs["Color"].default_value = srgb(color)
    L(co.outputs["Object"], grad.inputs[0]); L(grad.outputs["Fac"], power.inputs[0]); L(power.outputs[0], mul.inputs[0])
    L(mul.outputs[0], emit.inputs["Strength"]); L(clear.outputs[0], add.inputs[0]); L(emit.outputs[0], add.inputs[1]); L(add.outputs[0], out.inputs["Surface"])
    o = mesh(name, [(-1, 0, -1), (1, 0, -1), (1, 0, 1), (-1, 0, 1)], [(0, 1, 2, 3)], m)
    o.location, o.parent, o.scale = at, parent, (size, size, size)
    o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    return o, mul.inputs[1]


def stars(n, spread, at, parent, far=60):
    m = material("star", "ffffff", 1, "dfeeff", 2.2)
    r = random.Random(3)
    v, f = [], []
    for _ in range(n):
        x, z, q = r.uniform(-spread, spread), r.uniform(-0.06, 0.5) * far, r.choice([0.035, 0.05, 0.05, 0.08])
        i = len(v)
        v += [(x - q, far, z), (x, far, z - q), (x + q, far, z), (x, far, z + q)]
        f.append((i, i + 1, i + 2, i + 3))
    o = mesh("Stars", v, f, m)
    o.location, o.parent = at, parent


def lantern(parent, at, glow, iron, s=1.0):
    x, y, z = at
    def L(n, prof, m, k=20):
        o = lathe(n, [(r * s, q * s) for r, q in prof], k, m, 0, 0, True)
        o.location, o.parent = (x, y, z), parent
    L("LanternBase", [(0.075, 0), (0.078, 0.03), (0.05, 0.045)], iron)
    L("LanternFlame", [(0.004, 0.06), (0.018, 0.085), (0.013, 0.115), (0.002, 0.15)], glow, 12)
    L("LanternTop", [(0.06, 0.205), (0.064, 0.215), (0.03, 0.25), (0.012, 0.262)], iron)
    for i in range(4):
        a = math.pi / 4 + i * math.pi / 2
        o = lathe(f"LanternBar{i}", [(0.004 * s, 0.03 * s), (0.004 * s, 0.215 * s)], 6, iron)
        o.location, o.parent = (x + 0.055 * s * math.cos(a), y + 0.055 * s * math.sin(a), z), parent


def inside(tall):
    coast.build()
    s = bpy.context.scene
    for n in ("Reunion", "DotFrom", "DotTo"):
        bpy.data.objects[n].hide_render = True
    pivot = bpy.data.objects["Beam pivot"]
    pivot.animation_data_clear()

    yaw = math.atan2(LOOK.y - EYE.y, LOOK.x - EYE.x) - math.pi / 2
    room = empty("Room", EYE)
    room.rotation_euler = (0, 0, yaw)
    plaster, wood = material("plaster", "8fa3a8", 0.95), material("frame", "e6ddc9", 0.6)
    paint, iron = material("shutter", "2f6f73", 0.65), material("iron", "1b2328", 0.4)
    clay, leaf = material("clay", "b5653f", 0.85), material("plant", "4d7a55", 0.8)
    flame = material("flame", "ffd27a", 0.4, "ffb84a", 0)

    z0, z1, d = MID - H / 2, MID + H / 2, 0.24
    y0, y1 = FAR, FAR + d
    for n, a in {"L": (-6, -W / 2, z0 - 4, z1 + 4), "R": (W / 2, 6, z0 - 4, z1 + 4), "T": (-W / 2, W / 2, z1, z1 + 4), "B": (-W / 2, W / 2, z0 - 4, z0)}.items():
        box(f"Wall{n}", a[0], a[1], y0, y1, a[2], a[3], plaster, room)
    t = 0.06
    for n, a in {"l": (-W / 2 - t, -W / 2 + 0.02, z0, z1 + t), "r": (W / 2 - 0.02, W / 2 + t, z0, z1 + t), "t": (-W / 2, W / 2, z1 - 0.02, z1 + t)}.items():
        box(f"Trim{n}", a[0], a[1], y0 - 0.03, y0 + 0.05, a[2], a[3], wood, room, 0.008)
    box("Sill", -W / 2 - 0.14, W / 2 + 0.14, y0 - 0.2, y1, z0 - 0.055, z0, wood, room, 0.012)
    box("Back", -6, 6, -2.4, -2.3, -5, 4, plaster, room)
    box("Left", -4.1, -4, -2.4, FAR, -5, 4, plaster, room); box("Right", 4, 4.1, -2.4, FAR, -5, 4, plaster, room)
    box("Ceiling", -6, 6, -2.4, FAR, 2.6, 2.7, plaster, room); box("Floor", -6, 6, -2.4, FAR, -2.7, -2.6, plaster, room)
    stars(130, 60, (0, 0, 0), room)
    leaves = shutters(room, W - 0.01, H - 0.01, MID, y1 - 0.045, paint)

    lx, ly = -W / 2 + 0.24, y0 - 0.02
    lantern(room, (lx, ly, z0), flame, iron, 1.25)
    warm = lamp("Lantern light", "POINT", (lx, ly - 0.02, z0 + 0.15), 0, (1, 0.66, 0.32), room, 0.03)
    fill = lamp("Lantern bounce", "POINT", (lx + 0.35, 0.9, 0.5), 0, (1, 0.70, 0.40), room, 0.5)
    glass = lamp("Phone glow", "POINT", (1.15, 1.25, -0.35), 1.6, (0.62, 0.82, 1), room, 0.18)
    night = lamp("Night in the room", "POINT", (-0.4, -1.6, 1.5), 34, (0.36, 0.62, 0.95), room, 1.2)
    flood = lamp("Beam in the room", "POINT", (-0.2, 1.2, 0.1), 0, (1, 0.80, 0.46), room, 0.7)
    lamp_at = Matrix.Rotation(-yaw, 4, "Z") @ Vector(pivot.location - EYE)
    flare, flare_e = halo("Flare", lamp_at * 0.97, 9, "ffd98a", room)
    near, near_e = halo("Lamp halo", lamp_at * 0.96, 1.5, "ffe2a0", room)
    near_e.default_value = 0.9
    px = W / 2 - 0.2
    def pot(prof, m, at, n=20):
        o = lathe("Pot", prof, n, m, 0, 0, True)
        o.location, o.parent = at, room
        return o
    pot([(0.055, 0), (0.078, 0.11), (0.086, 0.11), (0.086, 0.135), (0.06, 0.135)], clay, (px, y0 - 0.02, z0))
    for i in range(11):
        a, r = i * 2.4, 0.03 + 0.012 * (i % 4)
        tip = (px + math.cos(a) * r * 3.1, y0 - 0.02 + math.sin(a) * r * 2.4, z0 + 0.23 + 0.028 * (i % 5))
        base = (px + math.cos(a) * 0.02, y0 - 0.02 + math.sin(a) * 0.02, z0 + 0.12)
        m = [(p + q) / 2 for p, q in zip(base, tip)]
        wx, wy = -math.sin(a) * 0.024, math.cos(a) * 0.024
        o = mesh("Leaf", [base, (m[0] + wx, m[1] + wy, m[2] + 0.02), tip, (m[0] - wx, m[1] - wy, m[2] + 0.02)], [(0, 1, 2), (0, 2, 3)], leaf)
        o.parent = room

    cam = bpy.data.cameras.new("Room camera")
    co = bpy.data.objects.new("Room camera", cam)
    bpy.context.collection.objects.link(co)
    co.parent, co.rotation_euler = room, (math.pi / 2, 0, 0)
    cam.clip_start = 0.01
    cam.sensor_fit = "HORIZONTAL"
    if tall:
        across = W * 1.16                       # the window fills the width
        cam.lens = 36 * FAR / across
        cam.shift_x, cam.shift_y = 0.0, (MID - 0.15) / across
    else:
        across = W / 0.50
        cam.lens = 36 * FAR / across
        cam.shift_x, cam.shift_y = (0.5 - 0.325) , (MID + 0.27) / across
    s.camera = co

    to_eye = math.atan2(EYE.y - pivot.location.y, EYE.x - pivot.location.x)
    lamp_e = bpy.data.materials["lamp"].node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]
    flame_e = flame.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

    def state(name):
        """aNN: the beam comes to your window. sNN: the shutters open, with your lantern lit."""
        kind, i = name[0], int(name[1:])
        if kind == "a":
            s.frame_set(14)
            u = i / (ARRIVE - 1)
            e = u * u * (3 - 2 * u)
            pivot.rotation_euler = (0, 0.035 - 0.205 * e, to_eye + 2.02 * (1 - e))
            turn(leaves, 1)
            warm.data.energy = fill.data.energy = 0
            flame_e.default_value = 0
            hit = max(0, (u - 0.62) / 0.38) ** 1.6
            flare_e.default_value, flood.data.energy = 5.5 * hit, 95 * hit
        else:
            s.frame_set(58)
            pivot.rotation_euler = (0, 0.035, to_eye + 1.62)
            turn(leaves, i / (SWING - 1))
            warm.data.energy, fill.data.energy = 11, 34
            flame_e.default_value = 30
            flare_e.default_value = flood.data.energy = 0
        glass.data.energy = 1.6
        lamp_e.default_value = 26
    return state, [f"a{i:02d}" for i in range(ARRIVE)] + [f"s{i:02d}" for i in range(SWING)]


def person(at, coat, dark, skin, face=0.0):
    """Seen from behind. Nobody can tell from here who he is."""
    root = empty("Joe", at)
    root.rotation_euler = (0, 0, face)
    def L(n, prof, m, k=11, off=(0, 0, 0), sc=(1, 1, 1), rot=(0, 0, 0)):
        o = lathe(n, prof, k, m)
        o.location, o.scale, o.rotation_euler, o.parent = off, sc, rot, root
        return o
    for x in (-0.11, 0.11):
        L("Leg", [(0.085, 0.0), (0.09, 0.08), (0.075, 0.12), (0.09, 0.62)], dark, 9, (x, 0, 0))
        L("Boot", [(0.09, 0), (0.095, 0.07), (0.06, 0.11)], dark, 9, (x, 0.05, 0), (1, 1.5, 1))
    L("Coat", [(0.31, 0.5), (0.29, 0.62), (0.235, 1.0), (0.255, 1.28), (0.235, 1.42), (0.12, 1.53), (0.09, 1.56)], coat, 13, (0, 0, 0), (1, 0.72, 1))
    L("Collar", [(0.125, 1.47), (0.15, 1.60), (0.11, 1.61)], coat, 11)
    L("Head", [(0.05, 1.55), (0.105, 1.62), (0.125, 1.72), (0.11, 1.82), (0.05, 1.89), (0.01, 1.9)], skin, 12)
    L("Hat", [(0.132, 1.70), (0.142, 1.76), (0.125, 1.87), (0.06, 1.94), (0.01, 1.955)], dark, 12)
    L("ArmL", [(0.055, 0), (0.07, 0.3), (0.08, 0.6)], coat, 9, (-0.31, 0.02, 0.80), rot=(0, math.radians(10), 0))
    L("ArmR", [(0.075, 0), (0.065, 0.32)], coat, 9, (0.24, 0, 1.38), rot=(math.radians(190), math.radians(-22), 0))
    L("ForeR", [(0.062, 0), (0.05, 0.34)], coat, 9, (0.355, 0.04, 1.08), rot=(math.radians(-72), 0, math.radians(-16)))
    L("Hand", [(0.02, -0.04), (0.05, 0), (0.02, 0.05)], skin, 9, (0.445, 0.37, 1.18))
    return root


def outside():
    """The street. Same night, same man, same lantern. Only the shutters change."""
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    r = random.Random(5)
    wall = [material(f"wall{i}", c) for i, c in enumerate(["cfd6d6", "d9c6ab", "a9bac2"])]
    tile = [material(f"tile{i}", c) for i, c in enumerate(["8a4a3c", "6e3d3a", "4d5f6e"])]
    wood, paint, iron = material("frame", "e6ddc9", 0.6), material("shutter", "2f6f73", 0.65), material("iron", "1b2328", 0.4)
    stone = [material(f"stone{i}", c, 0.75) for i, c in enumerate(["4b5a63", "56656d", "414f58", "5f6b70"])]
    pane, door = material("pane", "142838", 0.15), material("door", "5a3a30", 0.7)
    lit = material("lit", "ffc24d", 0.4, "ffbb52", 0)
    other = [material(f"othershutter{i}", c, 0.7) for i, c in enumerate(["6b4a45", "46586a"])]

    # cobbles
    for j in range(46):
        for i in range(44):
            x, y = (i - 22) * 0.24 + (j % 2) * 0.12, -5.2 + j * 0.2
            box("Cobble", x - 0.11, x + 0.11, y - 0.09, y + 0.09, -0.2, r.uniform(-0.015, 0.03), r.choice(stone), None, 0.03)
    box("Ground", -30, 30, -8, 30, -0.4, -0.05, stone[2])

    def house(x0, x1, y, top, m, roof, ridge):
        box("House", x0, x1, y, y + 5, -0.2, top, m)
        e = 0.28
        v = [(x0 - e, y - e, top - 0.1), (x1 + e, y - e, top - 0.1), (x1 + e, y + 2.5, top + ridge), (x0 - e, y + 2.5, top + ridge)]
        o = mesh("Roof", v, [(0, 1, 2, 3)], roof)
        o.modifiers.new("thick", "SOLIDIFY").thickness = 0.14
        n = int((x1 - x0) / 0.3)
        for i in range(n + 1):
            x = x0 - e + (x1 - x0 + 2 * e) * i / n
            q = mesh("Rib", [(x - 0.05, y - e - 0.02, top - 0.08), (x + 0.05, y - e - 0.02, top - 0.08), (x + 0.05, y + 2.5, top + ridge + 0.04), (x - 0.05, y + 2.5, top + ridge + 0.04)], [(0, 1, 2, 3)], roof)
            q.modifiers.new("thick", "SOLIDIFY").thickness = 0.07

    def window(x, y, z, w, h, glass, shut, opened):
        for a in ((x - w / 2 - 0.09, x - w / 2, z - h / 2 - 0.09, z + h / 2 + 0.09), (x + w / 2, x + w / 2 + 0.09, z - h / 2 - 0.09, z + h / 2 + 0.09),
                  (x - w / 2, x + w / 2, z + h / 2, z + h / 2 + 0.09)):
            box("Trim", a[0], a[1], y - 0.07, y + 0.02, a[2], a[3], wood)
        box("Sill", x - w / 2 - 0.16, x + w / 2 + 0.16, y - 0.2, y + 0.02, z - h / 2 - 0.09, z - h / 2, wood, None, 0.01)
        box("Glass", x - w / 2, x + w / 2, y - 0.012, y - 0.004, z - h / 2, z + h / 2, glass)
        turned = empty("Outer", (x, y - 0.055, z))
        turned.rotation_euler = (0, 0, math.pi)
        leaves = shutters(turned, w, h, 0, 0, shut)
        turn(leaves, opened)
        return leaves

    house(-2.3, 2.3, 2.4, 4.5, wall[1], tile[0], 1.5)
    house(-7.6, -2.42, 2.9, 3.9, wall[0], tile[2], 1.6)
    house(2.42, 6.2, 3.3, 3.5, wall[2], tile[1], 1.4)
    yours = window(0.35, 2.4, 3.05, 1.5, 1.35, lit, paint, 0)
    box("Mullion", 0.35 - 0.025, 0.35 + 0.025, 2.36, 2.395, 3.05 - 0.67, 3.05 + 0.67, wood)
    window(-4.4, 2.9, 2.75, 1.1, 1.2, pane, other[0], 0); window(-6.4, 2.9, 2.75, 1.1, 1.2, pane, other[0], 0)
    window(4.2, 3.3, 2.5, 1.1, 1.1, pane, other[1], 0)
    # the one who was found: a shape against her own light
    you = material("you", "3a2430", 0.9)
    for n, prof in {"YouBody": [(0.31, -0.70), (0.29, -0.42), (0.21, -0.31), (0.07, -0.25), (0.06, -0.10)], "YouHead": [(0.09, -0.17), (0.155, -0.10), (0.165, 0.03), (0.145, 0.13), (0.09, 0.20), (0.005, 0.225)]}.items():
        o = lathe(n, prof, 14, you, 0, 0, True)
        o.location, o.scale = (0.72, 2.39, 3.05), (1, 0.12, 1)
    for x, w in ((-1.35, 0.95),):
        box("DoorFrame", x - w / 2 - 0.09, x + w / 2 + 0.09, 2.33, 2.42, 0, 2.15, wood)
        box("Door", x - w / 2, x + w / 2, 2.30, 2.40, 0.05, 2.06, door, None, 0.01)
        for i in range(1, 5):
            box("Plank", x - w / 2 + w * i / 5 - 0.008, x - w / 2 + w * i / 5 + 0.008, 2.292, 2.31, 0.08, 2.03, iron)
        box("Step", x - 0.7, x + 0.7, 1.95, 2.4, -0.05, 0.13, stone[3], None, 0.02)

    # the lighthouse, far behind the roofs
    navy, white = material("navy", "10314f", 0.6), material("white", "eef2f2", 0.6)
    fx, fy, fz = 9.6, 22, 1.7
    for k in range(6):
        lathe("Tower", [(1.15 - 0.09 * k, fz + 1.6 * k), (1.06 - 0.09 * k, fz + 1.6 * (k + 1))], 26, white if k % 2 else navy, fx, fy, True)
    lathe("Lamp", [(0.42, fz + 9.7), (0.45, fz + 10.1), (0.42, fz + 10.6)], 18, material("lamp", "ffe9b0", 0.4, "ffd766", 14), fx, fy, True)
    lathe("Cap", [(0.75, fz + 10.6), (0.1, fz + 11.5), (0.04, fz + 12)], 20, navy, fx, fy, True)
    lathe("Gallery", [(0.9, fz + 9.5), (0.95, fz + 9.7), (0.4, fz + 9.7)], 20, navy, fx, fy)
    _, h = halo("Far halo", (fx, fy - 1.6, fz + 10.2), 2.6, "ffdf95")
    h.default_value = 1.6

    joe = person((0.95, -1.25, 0), material("coat", "2b3a4a", 0.9), material("dark", "18222c", 0.9), material("skin", "a9775c", 0.8), 0.12)
    flame = material("flame", "ffd27a", 0.4, "ffb84a", 26)
    lantern(joe, (0.46, 0.40, 0.79), flame, iron, 1.35)
    lathe("LanternRing", [(0.012, 1.13), (0.012, 1.2)], 8, iron).parent = joe
    lamp("Joe's lantern", "POINT", (0.46, 0.40, 0.98), 42, (1, 0.64, 0.30), joe, 0.04)

    glow = lamp("Your light", "POINT", (0.35, 1.7, 3.0), 0, (1, 0.68, 0.34), None, 0.35)
    moon = lamp("Moon", "SUN", (0, 0, 10), 0.55, (0.55, 0.75, 1))
    moon.rotation_euler = (0.85, 0.35, 0.3)
    moon.data.angle = 0.05
    w = bpy.data.worlds.new("Sky")
    s.world, w.use_nodes = w, True
    w.node_tree.nodes["Background"].inputs[0].default_value = srgb("123a56")
    w.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    stars(150, 45, (0, 0, 0), None)

    cam = bpy.data.cameras.new("Street camera")
    cam.lens = 30
    co = bpy.data.objects.new("Street camera", cam)
    bpy.context.collection.objects.link(co)
    co.location, co.rotation_euler = (0.55, -7.5, 1.7), (math.radians(96), 0, 0)
    s.camera = co
    e = lit.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"]

    def state(name):
        opened = {"closed": 0, "crack": 0.10, "open": 1.35}[name]
        turn(yours, opened)
        e.default_value = {"closed": 0, "crack": 2.4, "open": 2.4}[name]
        glow.data.energy = {"closed": 0, "crack": 3, "open": 70}[name]
    return state, ["closed", "crack", "open"]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("scene", choices=["inside", "outside"])
    ap.add_argument("--tall", action="store_true")
    ap.add_argument("--test", action="append")
    ap.add_argument("--scale", type=float, default=1)
    ap.add_argument("--samples", type=int, default=40)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    state, names = inside(a.tall) if a.scene == "inside" else outside()
    w, h = (780, 1300) if a.tall else (1600, 900)
    coast.setup(int(w * a.scale), int(h * a.scale), a.samples)
    bpy.context.scene.cycles.max_bounces, bpy.context.scene.cycles.diffuse_bounces = 4, 3
    for n in a.test or [n for n in names if not Path(a.out, n + ".png").exists()]:  # a stopped render continues where it was
        state(n)
        bpy.context.scene.render.filepath = f"{a.out}/{n}.png"
        bpy.ops.render.render(write_still=True)
