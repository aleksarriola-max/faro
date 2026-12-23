"""The square of FARO's town, the houses that climb the hill behind it, the lighthouse and the sea, the night after the storm."""
from kit import *

WALLS = ["#ece3d2", "#e3c9a4", "#dcd8cf", "#d9a98a", "#cfd9d6", "#e9d3b4"]
TILE, STONE, SHUT, WOOD = "#bb6b4c", "#a39a8c", "#2c6a5c", "#7a4a30"
HERO = dict(x=1.15, z=-2.1)          # the house where someone is waiting: its door and its window move
WINDOW = dict(x=2.02, y=.62, w=.62, h=.78)
LIGHTHOUSE = (-10.4, .9, -9.5)
CHIMNEYS, SPOTS = [], []             # where smoke rises, and where people let a light go

def ground_y(x, z):
    """The hill: flat in the square, then up."""
    d = max(0, -z - 3.1); return .42 * d ** 1.12 * (1 + .16 * math.sin(x * .55 + 1)) * min(1, max(0, (x + 8.2) / 4)) * max(0, 1 - max(0, (x - 11) / 15) ** 1.6) - max(0, x - 22) * .3 + .05 * math.sin(x * 1.7) * min(1, d)
def tiles(k, w, L, a, c=TILE, r=.052):
    """Clay tiles in courses, each a half pipe, no two the same red."""
    with k.push(rx=a):
        k.box(0, -.05, -L / 2, w, .045, L, shade(c, -.45), 0); n, m = int(w / (r * 2.05)), max(2, int(L / .26)); s = w / n
        for i in range(n + 1):
            x = -w / 2 + i * s
            for j in range(m):
                z0, z1 = -L * j / m + .02, -L * (j + 1) / m - .03; q = jit(c, .2); R = r * rnd.uniform(.94, 1.05); y = .012 + rnd.uniform(-.004, .006)
                k.sheet(lambda u, v: (x + math.cos(u * math.pi) * R * (1 - .12 * v), y + math.sin(u * math.pi) * R * (1 - .1 * v) + .012 * (1 - v), z0 + (z1 - z0) * v), 6, 1, q, up=True)
def leaf(k, x, y, w, h, c, z=0, slats=11):
    """One louvred shutter, its hinge at x and growing to the right (or left when w is negative)."""
    s = 1 if w > 0 else -1; w = abs(w); b = .045; m = x + s * w / 2
    for q in (b / 2, w - b / 2): k.box(x + s * q, y, z, b, h, .034, c, .006)
    for q in (0, h / 2 - b / 2, h - b): k.box(m, y + q, z, w - b, b, .032, c, .006)
    for half in (0, 1):
        y0, y1 = (b, h / 2 - b / 2) if not half else (h / 2 + b / 2, h - b); n = slats // 2
        for i in range(n): k.box(m, y0 + (y1 - y0) * (i + .12) / n, z, w - b * 2 + .01, (y1 - y0) / n * .92, .008, shade(c, .06), .002, rx=.62)
def opening(k, x, y, z, w, h, glow, open_, c=SHUT, pot=None, style=0):
    """A stone frame, a lit room behind glass, and shutters: open, ajar or closed."""
    t = .06
    k.poly([(x - w / 2, y, z + .016), (x + w / 2, y, z + .016), (x + w / 2, y + h, z + .016), (x - w / 2, y + h, z + .016)], jit("#ffcf86", .16), glow)
    if open_ > .3:
        for sg in (-1, 1): k.sheet(lambda u, v, sg=sg: (x + sg * (w / 2 - u * w * .24), y + h * v, z + .026 + .006 * math.sin(u * 15)), 7, 3, ("#f3ead6", "#e0b48c", "#c9d6d2")[style % 3], two=True)
        k.box(x, y, z + .034, .022, h, .016, TRIM, .003); k.box(x, y + h * .55, z + .034, w, .022, .02, TRIM, .003)
    for sg in (-1, 1): k.box(x + sg * (w / 2 + t / 2), y - .02, z + .015, t, h + .04, .07, STONE, .012)
    k.box(x, y + h, z + .015, w + t * 2.6, t * 1.3, .08, jit(STONE, .05), .012); k.box(x, y - .07, z + .05, w + t * 2.8, .06, .15, jit(STONE, .05), .014)
    if open_ is not None:
        for sg in (-1, 1):
            with k.push(x + sg * w / 2, y, z + .055, ry=sg * open_ * 2.55): leaf(k, 0, 0, -sg * w / 2 * .985, h, jit(c, .05))
    if pot: k.push(0, 0, -.06); flowerbox(k, x, y + .06, z + .02, w * .9); k.pop()
def stucco(k, q, y0, y1, c, z=0):
    """Hand-laid plaster: gently uneven, darker at the foot where the rain splashes."""
    n, m = max(3, int(q * 2 / .2)), max(3, int((y1 - y0) / .2)); ph = rnd.random() * 9
    col = lambda u, v: shade(c, -.2 * max(0, 1 - v * (y1 - y0) / .5) ** 2 + .03 * math.sin(u * q * 7 + ph) * math.cos(v * 9 + ph) + rnd.uniform(-.018, .018))
    k.sheet(lambda u, v: (-q + 2 * q * u, y0 + (y1 - y0) * v, z + (.012 * math.sin(u * q * 5 + ph) * math.cos(v * 6 + ph)) * min(1, u * 8, (1 - u) * 8)), n, m, col)
def corner(k, x, y0, y1, z):
    n = int((y1 - y0) / .17)
    for i in range(n): w = .19 if i % 2 else .12; k.box(x - math.copysign(w / 2 - .02, x), y0 + (y1 - y0) * i / n, z + .008, w, (y1 - y0) / n - .008, .05, jit(STONE, .09), .012)
def house(k, w, d, h, c, a=.5, floors=2, seed=0, door=True, hero=False, glow="glow"):
    """Origin on the ground in front of the door, the house behind it."""
    r = random.Random(seed); k.push(0, 0, -d / 2)
    def wall(q, ry):
        stucco(k, q, 0, h, c); blocks(k, -q, q, 0, .2, .02, STONE, .3, .1, .05)
        for sg in (-1, 1): corner(k, sg * q, .2, h, 0)
        F = h / floors
        if ry == 0:
            xs = [-q + .42 + (2 * q - .84) * i / max(1, round(q * 2 / .95) - 1) for i in range(max(2, round(q * 2 / .95)))]
            for f in range(floors):
                for i, x in enumerate(xs):
                    if hero and f == 0: continue
                    if f == 0 and door and i == len(xs) // 2: continue
                    lit = r.random(); opening(k, x, F * f + (.5 if f == 0 else .3), 0, .42, .62, glow, 0 if lit < .4 else r.choice([.75, 1, 1]), jit(SHUT, .12) if r.random() < .8 else jit("#3d5f78", .1), r.random() < .3 and f > 0, i + f)
            if door and not hero:
                x = xs[len(xs) // 2]; planks(k, x, 0, .02, .52, 1.02, r.choice([WOOD, "#3d5f78", "#6e3d3a"])); lantern_arm(k, x + .45, 1.12, .02)
        else:
            for f in range(floors):
                for x in (-q * .45, q * .45): opening(k, x, F * f + .4, 0, .36, .55, glow, r.choice([0, 0, .8, 1]), jit(SHUT, .1), None, f)
    around(k, w, d, wall)
    ov = .16; L = (d / 2 + ov) / math.cos(a); rise = (d / 2 + ov) * math.tan(a); y = h - ov * math.tan(a)
    for ry in (0, math.pi):
        with k.push(0, y + .03, 0, ry=ry):
            with k.push(z=d / 2 + ov): tiles(k, w + .26, L, a)
    k.tube([(-w / 2 - .14, y + rise + .05, 0), (w / 2 + .14, y + rise + .05, 0)], .062, shade(TILE, -.1), 8)
    for sg in (-1, 1): k.poly([(sg * w / 2, h, d / 2), (sg * w / 2, h, -d / 2), (sg * w / 2, y + rise, 0)][::sg], shade(c, -.04))
    for i in range(int(w / .3)): k.box(-w / 2 + .15 + i * .3, h - .06, d / 2 + .07, .05, .07, .18, shade(WOOD, -.2), .008)
    x = (w / 2 - .5) * r.choice([-1, 1]); k.box(x, y + rise * .62, -.25, .3, rise * .38 + .42, .3, shade(c, -.1), .02); k.box(x, y + rise + .42, -.25, .38, .05, .38, STONE, .012)
    for q in (-1, 1): k.box(x + q * .11, y + rise + .46, -.25, .05, .1, .3, TILE, .01)
    k.box(x, y + rise + .55, -.25, .36, .035, .36, TILE, .01); p = np.array([x, y + rise + .6, -.25, 1]) @ k.m.T; CHIMNEYS.append([round(float(v), 2) for v in p[:3]])
    k.tube([(-w / 2 - .02, h - .05, d / 2 + .1), (-w / 2 - .02, h - .2, d / 2 + .04), (-w / 2 - .02, .1, d / 2 + .04)], .022, "#6d7780", 7, "satin"); k.pop()
def planks(k, x, y, z, w, h, c):
    for sg in (-1, 1): k.box(x + sg * (w / 2 + .05), y, z + .01, .1, h + .02, .1, jit(STONE, .06), .014)
    k.box(x, y + h, z + .01, w + .26, .12, .11, jit(STONE, .06), .014); n = 5
    for i in range(n): k.box(x - w / 2 + w * (i + .5) / n, y, z, w / n - .008, h, .05, jit(c, .1), .006)
    for q in (.2, .72): k.box(x, y + h * q, z + .03, w * .9, .05, .012, "#20262e", .004, "satin")
    k.ball(x + w * .36, y + h * .47, z + .05, .022, "#c79a3a", seg=9, rings=6, mat="satin"); k.box(x, y - .06, z + .12, w + .24, .07, .26, jit(STONE, .05), .014)
def lantern_arm(k, x, y, z):
    k.tube([(x, y, z), (x, y + .05, z + .1), (x, y + .02, z + .2)], .009, "#20262e", 6, "satin"); y -= .02; z += .2
    k.lathe(x, y - .15, z, [(.05, 0), (.055, .012), (.055, .012), (.04, .02)], "#20262e", 6, "satin"); k.lathe(x, y - .13, z, [(.036, 0), (.044, .1)], "#ffe0a0", 6, "lamp"); k.lathe(x, y - .03, z, [(.062, 0), (.03, .05), (.008, .06)], "#20262e", 6, "satin")
def cobbles(k, x0, x1, z0, z1):
    """Rounded stones in fans, wet from the storm."""
    s = .165; z = z0; j = 0
    while z < z1:
        x = x0 + (s / 2 if j % 2 else 0)
        while x < x1:
            zz = z + .05 * math.sin(x * 1.9) ; w = s * rnd.uniform(.84, .97)
            k.lathe(x + rnd.uniform(-.008, .008), -.012, zz, [(w * .54, 0), (w * .53, .012), (w * .42, .026 + rnd.uniform(0, .01)), (0, .032)], jit("#7d7c7a" if rnd.random() < .8 else "#8d8274", .13), 7, "cobble", ry=rnd.random() * 3); x += s
        z += s * .86; j += 1
def fountain(k, x, z):
    k.lathe(x, 0, z, [(.0, 0), (.92, 0), (.92, 0), (.94, .06), (.88, .08), (.88, .08), (.86, .34), (.86, .34), (.95, .37), (.95, .43), (.95, .43), (.8, .43), (.8, .43), (.78, .3)], STONE, 24); k.cyl(x, .28, z, .79, .02, "#29506a", seg=24, mat="water")
    k.lathe(x, .2, z, [(.16, 0), (.12, .2), (.1, .6), (.14, .68), (.14, .68), (.36, .76), (.38, .82), (.34, .82), (.1, .78), (.07, 1.0), (.11, 1.08), (.0, 1.16)], shade(STONE, .06), 14)
def boat(k, x, y, z, ry, c, rz=0):
    k.push(x, y, z, ry=ry, rz=rz)
    f = lambda u, v: ((u - .5) * 1.7, .34 * (v - .5) ** 2 * 1.3 + .1 * (u * 2 - 1) ** 2, (v - .5) * .66 * (1 - abs(u * 2 - 1) ** 2.6) ** .7)
    k.sheet(f, 22, 9, lambda u, v: shade(c, -.1 if .3 < v < .7 else .05), "matte", two=True)
    for q in (.3, .68): k.box((q - .5) * 1.7, .16, 0, .13, .025, .54, WOOD, .006)
    k.tube([(-.4, .22, .26), (.55, .2, .42)], .013, shade(WOOD, .2), 6); k.pop()
def debris(k):
    """What the storm left: a fallen branch, tiles, crates, sandbags at the doors."""
    k.tube([(-3.9, .1, 2.2), (-3.3, .14, 2.35), (-2.8, .1, 2.2), (-2.3, .18, 2.4)], .06, "#5f4636", 8, r2=.025)
    for a, b in (((-3.3, .14, 2.35), (-3.0, .4, 2.75)), ((-2.9, .12, 2.25), (-2.6, .34, 1.9)), ((-3.5, .12, 2.3), (-3.5, .3, 1.9))): k.tube([a, tuple((p + q) / 2 + .02 for p, q in zip(a, b)), b], .026, "#6a4e3b", 6, r2=.008)
    for i in range(26): k.box(rnd.uniform(-4.6, 4.6), .02, rnd.uniform(-1.6, -1.2) if i % 3 else rnd.uniform(-1, 3.4) * 1.0, .1, .02, .07, jit(TILE, .2), .006, ry=rnd.random() * 3, rx=rnd.uniform(-.2, .2)) if i < 16 else None
    for x, z, n in ((-1.75, -1.62, 5), (3.3, -1.55, 5)):
        for i in range(n): k.ball(x + (i % 3) * .3 - .3 + (.15 if i > 2 else 0), .07 + (.12 if i > 2 else 0), z + .05, .17, jit("#a08a66", .09), .075, .11, 12, 7, lump=.1)
    for x, z, ry in ((-4.4, -.7, .2), (-4.1, -.35, -.3), (-4.35, -.6, .5)): k.push(x, .0 if ry != .5 else .3, z, ry=ry); crate(k); k.pop()
def crate(k):
    for sg in (-1, 1):
        for i in range(3): k.box(0, .02 + i * .095, sg * .16, .4, .08, .02, jit(WOOD, .14), .005); k.box(sg * .19, .02 + i * .095, 0, .02, .08, .32, jit(WOOD, .14), .005)
    for i in range(4): k.ball(-.12 + (i % 2) * .22, .25, -.07 + (i // 2) * .14, .075, jit("#d9772e", .12), seg=10, rings=7)
def lighthouse(k):
    x, y, z = LIGHTHOUSE; k.push(x, y, z)
    for i in range(34): a = i * 2.4; r = .5 + .55 * i ** .5 * .55; k.ball(math.cos(a) * r, -.75 - .1 * r + rnd.uniform(-.1, .2), math.sin(a) * r, rnd.uniform(.35, .75), jit("#59626a", .15), rnd.uniform(.3, .6), seg=8, rings=6, lump=.35)
    H = 6.2; R = lambda t: .98 - .42 * t
    for i in range(6): t0, t1 = i / 6, (i + 1) / 6; k.lathe(0, 0, 0, [(R(t0), H * t0), (R((t0 + t1) / 2), H * (t0 + t1) / 2), (R(t1), H * t1)], "#1f4a6e" if i % 2 else "#efeee8", 30)
    for i in range(4): a = .5 + i * 1.3; t = .16 + i * .2; r = R(t) + .005; k.push(math.sin(a) * r, H * t, math.cos(a) * r, ry=a); k.box(0, 0, 0, .2, .32, .04, STONE, .01); k.box(0, .04, .012, .13, .23, .04, "#ffcf86", .006, "glow"); k.pop()
    k.lathe(0, H, 0, [(.56, 0), (.82, .06), (.82, .06), (.86, .1), (.86, .16), (.86, .16), (.5, .16)], "#e6e2d6", 30)
    for i in range(22): a = i * math.pi / 11; k.cyl(math.cos(a) * .8, H + .16, math.sin(a) * .8, .012, .3, "#20262e", seg=5, mat="satin")
    for h in (.3, .46): k.tube([(math.cos(t) * .8, H + h, math.sin(t) * .8) for t in np.linspace(0, 2 * math.pi, 31)], .014, "#20262e", 6, "satin", cap=False)
    k.lathe(0, H + .16, 0, [(.46, 0), (.46, .14), (.46, .14), (.4, .14)], "#1f4a6e", 20); k.cyl(0, H + .3, 0, .39, .62, "#ffffff", seg=20, mat="glass")
    for i in range(10): a = i * math.pi / 5; k.box(math.cos(a) * .4, H + .3, math.sin(a) * .4, .022, .62, .022, "#20262e", .004, "satin")
    k.lathe(0, H + .92, 0, [(.52, 0), (.5, .06), (.3, .3), (.06, .46), (.05, .6), (.0, .62)], "#1f4a6e", 20, "satin"); k.ball(0, H + 1.6, 0, .055, "#d9a02c", seg=10, rings=7, mat="satin")
    k.ball(0, H + .6, 0, .2, "#fff0c4", .24, seg=16, rings=10, mat="beacon"); k.pop()
def cypress(k, x, y, z, s):
    k.cyl(x, y - .1, z, .04 * s, .3 * s, "#5f4636", seg=7)
    for i in range(5): k.ball(x + rnd.uniform(-.02, .02), y + (.35 + i * .27) * s, z, (.21 - i * .028) * s, jit("#2f5a45", .14), .27 * s, seg=10, rings=7, lump=.22)
def pine(k, x, y, z, s, seed):
    r = random.Random(seed); k.tube([(x, y - .1, z), (x + .08 * s, y + .6 * s, z), (x + r.uniform(-.1, .2) * s, y + 1.25 * s, z)], .07 * s, "#6a4e3b", 8, r2=.04 * s)
    for i in range(6): a = i * 1.05; k.ball(x + .08 * s + math.cos(a) * .36 * s * (i > 0), y + (1.4 + r.uniform(-.06, .12)) * s, z + math.sin(a) * .3 * s * (i > 0), .36 * s, jit("#3f6b48", .13), .2 * s, seg=11, rings=7, lump=.2)

def village(k):
    # the sea wall, the square and the hill
    cobbles(k, -5.4, 5.4, -1.95, 4.3); k.box(0, -.4, 1.2, 11.0, .36, 6.5, "#4a4a4c", .02)
    n = 130; col = lambda u, v: shade("#4d6b4a" if (math.sin(u * 60) * math.cos(v * 47) + math.sin(u * 23 + v * 31)) > -.3 else "#6d6a55", rnd.uniform(-.1, .1))
    k.sheet(lambda u, v: (-14 + 44 * u, ground_y(-14 + 44 * u, 6 - 24 * v) - (.06 if 6 - 24 * v > -2.6 else -.02), 6 - 24 * v), n, 72, col, "earth", up=True)
    # houses around the square
    h = HERO; k.push(h["x"], 0, h["z"]); house(k, 3.0, 2.4, 2.75, "#ece3d2", seed=4, hero=True); k.pop()
    k.push(h["x"], 0, h["z"])
    t = .06; W = WINDOW; X = W["x"] - h["x"]; k.poly([(X - W["w"] / 2, W["y"], .016), (X + W["w"] / 2, W["y"], .016), (X + W["w"] / 2, W["y"] + W["h"], .016), (X - W["w"] / 2, W["y"] + W["h"], .016)], "#ffcf86", "glowhero")
    for sg in (-1, 1): k.box(X + sg * (W["w"] / 2 + t / 2), W["y"] - .02, .05, t, W["h"] + .04, .1, STONE, .012); k.sheet(lambda u, v, sg=sg: (X + sg * (W["w"] / 2 - u * W["w"] * .2), W["y"] + W["h"] * v, .03 + .006 * math.sin(u * 15)), 7, 3, "#f3ead6", two=True)
    k.box(X, W["y"] + W["h"], .05, W["w"] + t * 2.6, .08, .11, STONE, .012); k.box(X, W["y"] - .07, .08, W["w"] + t * 2.8, .06, .18, STONE, .014); flowerbox(k, X, W["y"] - .06, .08, W["w"] * .95)
    dx = -.55; k.poly([(dx - .27, .04, .02), (dx + .27, .04, .02), (dx + .27, 1.06, .02), (dx - .27, 1.06, .02)], "#ffcf86", "glowhero")
    for sg in (-1, 1): k.box(dx + sg * .32, 0, .04, .1, 1.08, .12, jit(STONE, .06), .014)
    k.box(dx, 1.06, .04, .8, .13, .13, STONE, .014); k.box(dx, -.03, .16, .8, .07, .34, STONE, .014); lantern_arm(k, dx + .52, 1.2, .04)
    for q in (-.98, 1.02): k.lathe(q, 0, .2, [(.1, 0), (.15, .2), (.16, .22), (.16, .22), (.13, .22)], "#b5653f", 12); bush(k, q, .2, .2, .15, "#4d7a4b")
    k.pop()
    for x, z, ry, w, d, H, c, s in ((-2.35, -2.35, .05, 2.9, 2.3, 3.0, WALLS[3], 11), (4.55, -1.5, -.75, 2.8, 2.3, 2.6, WALLS[1], 12), (-5.25, -1.2, .85, 2.7, 2.2, 2.45, WALLS[4], 13), (6.0, 1.45, -1.45, 3.0, 2.2, 2.9, WALLS[2], 14), (-6.2, 1.9, 1.5, 2.8, 2.2, 2.2, WALLS[5], 15)):
        k.push(x, 0, z, ry=ry); house(k, w, d, H, c, seed=s); p = np.array([.7, 0, .9, 1]) @ k.m.T; SPOTS.append([round(float(v), 2) for v in p[:3]]); k.pop()
    # the houses that climb
    r = random.Random(8); placed = []
    for i in range(900):
        x, z = r.uniform(-7.4, 12), r.uniform(-15.5, -5.6)
        if len(placed) > 33 or any((x - a) ** 2 + ((z - b) * 1.15) ** 2 < 5.4 for a, b in placed) or x < -4.6 - (z + 5.6) * .12 and z > -9: continue
        placed.append((x, z)); y = ground_y(x, z); k.push(x, y - .35, z, ry=r.uniform(-.35, .35)); house(k, r.uniform(1.7, 2.4), r.uniform(1.5, 1.9), r.uniform(1.7, 2.4) + .35, r.choice(WALLS), r.uniform(.42, .55), 2, 40 + i, door=False); k.pop(); SPOTS.append([round(x + .5, 2), round(y + .3, 2), round(z + 1.0, 2)])
    for i in range(620):
        x, z = r.uniform(-8, 23), r.uniform(-17, -3.6 if i % 2 else -1)
        if all((x - a) ** 2 + (z + .9 - b) ** 2 > 2.4 for a, b in placed) and not (abs(x) < 8.2 and z > -5.2):
            (cypress(k, x, ground_y(x, z), z, r.uniform(.7, 1.25)) if r.random() < .55 else pine(k, x, ground_y(x, z), z, r.uniform(.8, 1.2), i))
            placed.append((x, z + .6))
    lighthouse(k); fountain(k, -3.3, .55); debris(k); boat(k, -5.0, .1, 3.4, .5, "#3f79b8", .28); boat(k, -11.5, -.05, -3.5, 1.1, "#d9d2c0"); boat(k, -13.4, -.05, 1.2, .3, "#b4573a")
    for x, z in ((3.9, 2.9), (-1.9, -1.45)): k.cyl(x, 0, z, .05, 2.0, "#20262e", r2=.03, seg=8, mat="satin"); k.lathe(x, 1.98, z, [(.05, 0), (.1, .03), (.1, .03), (.08, .05)], "#20262e", 6, "satin"); k.lathe(x, 2.03, z, [(.07, 0), (.1, .2)], "#ffe0a0", 6, "lamp"); k.lathe(x, 2.23, z, [(.14, 0), (.05, .1), (.012, .14)], "#20262e", 6, "satin")
    # strings of little flags the wind did not take
    for a, b in (((-3.4, 2.5, -2.3), (2.6, 2.4, -2.05)), ((3.2, 2.35, -1.7), (5.3, 2.4, .6))):
        P = [tuple(a[q] + (b[q] - a[q]) * t - (.42 * math.sin(t * math.pi) if q == 1 else 0) for q in range(3)) for t in np.linspace(0, 1, 23)]; k.tube(P, .006, "#20262e", 4, "satin", cap=False)
        for i in range(1, 22):
            if rnd.random() < .82: x, y, z = P[i]; k.poly([(x - .06, y, z), (x, y - .15, z + .02), (x + .06, y, z)], jit(["#d9a02c", "#2c6a5c", "#c65b4a", "#e9e3d3"][i % 4], .08), two=True)
