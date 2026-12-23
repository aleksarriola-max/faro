"""The family and everyone they meet. One skeleton, ten characters, one mesh each."""

from kit import *


BONES = dict(  # name: (parent, joint)
    hips=(None, (0, .40, 0)), spine=("hips", (0, .47, 0)), chest=("spine", (0, .56, 0)), head=("chest", (0, .70, 0)),
    armL=("chest", (.115, .645, 0)), foreL=("armL", (.165, .52, 0)), handL=("foreL", (.195, .405, .005)),
    armR=("chest", (-.115, .645, 0)), foreR=("armR", (-.165, .52, 0)), handR=("foreR", (-.195, .405, .005)),
    legL=("hips", (.055, .38, 0)), shinL=("legL", (.058, .205, 0)), footL=("shinL", (.058, .05, -.01)),
    legR=("hips", (-.055, .38, 0)), shinR=("legR", (-.058, .205, 0)), footR=("shinR", (-.058, .05, -.01)),
    eyes=("head", (0, .835, .1)), browL=("head", (.048, .885, .11)), browR=("head", (-.048, .885, .11)), smile=("head", (0, .772, .115)), frown=("head", (0, .772, .115)),
)
class Body(Kit):
    def __init__(s): super().__init__(); s.bone, s.w = "hips", []
    def raw(s, mat, v, n, c, f, m=None):
        super().raw("skin", v, n, c, f, m); P = s.piles["skin"].v[-1]
        for p in P: s.w.append(s.bone(p) if callable(s.bone) else {s.bone: 1})
    def on(s, b): s.bone = b; return s
def blend(axis, stops):
    """Smooth weights along a height: stops are (y, bone) from top to bottom."""
    def f(p):
        y = p[axis]
        if y >= stops[0][0]: return {stops[0][1]: 1}
        for (y1, a), (y2, b) in zip(stops, stops[1:]):
            if y >= y2: t = (y1 - y) / (y1 - y2); t = t * t * (3 - 2 * t); return {a: 1 - t, b: t} if a != b else {a: 1}
        return {stops[-1][1]: 1}
    return f
def loft(k, rings, c, seg=18):
    """rings: (x, y, z, rx, rz). Capped both ends."""
    R = np.array(rings, float); n = len(R); V = []; N = []; F = []
    t = np.gradient(R[:, :3], axis=0); 
    for i, (x, y, z, a, b) in enumerate(R):
        da = np.gradient(R[:, 3])[i]; dy = max(1e-4, np.linalg.norm(t[i]))
        for j in range(seg): 
            q = 2 * math.pi * j / seg; V.append((x + a * math.cos(q), y, z + b * math.sin(q))); nn = np.array([math.cos(q) / max(a, 1e-3), 0, math.sin(q) / max(b, 1e-3)]); nn /= np.linalg.norm(nn); nn[1] = da / dy * (1 if t[i][1] < 0 else -1); N.append(nn)
    for i in range(n - 1):
        for j in range(seg): A, B = i * seg + j, i * seg + (j + 1) % seg; F.append([A, B, B + seg, A + seg])
    C = c
    if isinstance(c, list): C = np.repeat(np.array([lin(q) if isinstance(q, str) else q for q in c]), seg, 0)
    k.raw("skin", V, N, C, F)
def smooth(rings, m=4):
    R = np.array(rings, float); out = []
    for i in range(len(R) - 1):
        p0, p1, p2, p3 = R[max(0, i - 1)], R[i], R[i + 1], R[min(len(R) - 1, i + 2)]
        for j in range(m): t = j / m; out.append(.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return out + [R[-1]]

def face(az, el, grow=1.0):
    """The point on the face in a direction, just above the skin."""
    d = np.array([math.sin(az) * math.cos(el), math.sin(el), math.cos(az) * math.cos(el)]); o = np.array([0, .8, .01]); far = 0
    for c, r in (((0, .825, 0), (.117, .123, .112)), ((0, .775, .02), (.09, .062, .088))):
        r = np.array(r); p, q = (o - c) / r, d / r; A, B, C = q @ q, p @ q, p @ p - 1; far = max(far, (-B + math.sqrt(max(0, B * B - A * C))) / A)
    return o + d * far * grow
def person(skin="#c98a62", hair="#2a1c17", coat="#d23b2f", trousers="#34435a", boots="#5a3b28", scarf=None, hat=None, style="short", length=.3, puffer=True, kid=0, beard=False, glasses=False, suit=None, apron=None, vest=None, pack=None, tie=None, skirt=None, lashes=False, mustache=False):
    k = Body(); H = 1.09 + .16 * kid
    # legs and boots
    for s, L in ((1, "L"), (-1, "R")):
        k.on(blend(1, [(.36, "leg" + L), (.235, "leg" + L), (.175, "shin" + L), (.07, "shin" + L)]))
        loft(k, smooth([(s * .05, .42, 0, .062, .066), (s * .054, .33, .002, .055, .06), (s * .057, .23, .006, .046, .05), (s * .058, .2, .008, .046, .049), (s * .058, .13, .0, .043, .046), (s * .058, .08, -.002, .046, .05)]), trousers, 14)
        k.on("foot" + L); loft(k, smooth([(s * .058, .125, -.004, .05, .053), (s * .058, .115, -.004, .053, .056), (s * .058, .06, .0, .047, .055), (s * .058, .03, .018, .05, .08), (s * .058, .014, .02, .049, .08)]), boots, 14); k.ball(s * .058, .042, .058, .047, boots, .034, .05, 12, 7); k.lathe(s * .058, .0, .02, [(0, 0), (.9, 0), (1, .1), (1, .9), (.9, 1), (0, 1)], shade(boots, -.45), 16) if False else [k.ball(s * .058, .011, q, .05, shade(boots, -.45), .012, .05, 14, 6) for q in (-.012, .055)]
        for i in range(3): k.box(s * .058, .06 + i * .02, .053 - i * .008, .045, .007, .012, "#f4efe2", .003)
    # torso
    k.on(blend(1, [(.62, "chest"), (.54, "chest"), (.48, "spine"), (.42, "hips")])); c = suit or coat
    base = [(0, .695, -.004, .046, .046), (0, .68, -.004, .075, .066), (0, .655, -.002, .115, .084), (0, .6, 0, .125, .097), (0, .52, .002, .118, .097), (0, .45, .002, .12, .1), (0, .38, .002, .13, .108), (0, length + .015, .002, .138, .114), (0, length, .002, .13, .106), (0, length + .01, 0, .05, .05)]
    R = smooth(base, 6)
    if puffer:
        for r in R:
            if length + .02 < r[1] < .655: p = abs(math.sin((r[1] - length) / .062 * math.pi)) ** .6 * .011 - .003; r[3] += p; r[4] += p
    loft(k, R, [shade(c, -.16 * (1 - min(1, abs(math.sin((r[1] - length) / .062 * math.pi)) * 1.6)) if puffer and r[1] < .655 else 0) for r in R], 26)
    front = lambda y: next((a[4] + (b[4] - a[4]) * (a[1] - y) / max(1e-6, a[1] - b[1]) for a, b in zip(R[6:], R[7:]) if a[1] >= y >= b[1]), .1)
    ys = np.array([r[1] for r in R[6:]])[::-1]; at = lambda y, q: float(np.interp(y, ys, np.array([r[q] for r in R[6:]])[::-1]))
    on = lambda a, y, g=.004: (math.sin(a) * (at(y, 3) + g), y, at(y, 2) + math.cos(a) * (at(y, 4) + g))  # a point on the coat, a little above it
    def patch(a0, a1, y0, y1, c, g=.006, m=10, n=8): k.sheet(lambda u, v: on((a0(v) if callable(a0) else a0) * (1 - u) + (a1(v) if callable(a1) else a1) * u, y0 + (y1 - y0) * v, g * (.2 + .8 * min(1, 5 * min(u, 1 - u), 6 * min(v, 1 - v)))), m, n, c, "skin")
    if suit:
        V = lambda v: .04 + .36 * v
        patch(lambda v: -V(v), V, .47, .675, "#f7f3ea", .003)
        for s in (-1, 1):
            f = lambda q, s=s: (lambda v: s * (V(v) + q * (.05 + .26 * math.sin(min(1, v * 1.25) * math.pi * .62)))); e = (f(-.1), f(1)); patch(*(e if s > 0 else e[::-1]), .46, .672, shade(c, .16), .009)
        for y in (.44, .39): p = on(0, y, .003); k.ball(*p, .008, DARK, seg=9, rings=6)
        patch(.4, .72, .56, .574, "#f7f3ea", .008, 5, 2)
        if tie: patch(lambda v: -.13 + .06 * v, lambda v: .13 - .06 * v, .475, .645, tie, .008, 6, 8); k.ball(*on(0, .652, .006), .017, shade(tie, -.1), .014, .009, 10, 7)
    else:
        k.tube([on(0, y, .0015) for y in np.linspace(.665, length + .025, 16)], .0055, "#e9dfca" if not vest else DARK, 6); k.box(0, .625, on(0, .64)[2], .011, .022, .009, "#c5ccd4", .003)
        for s in (-1, 1): patch(*sorted((s * .5, s * 1.0)), .37, .45, shade(c, -.1), .007, 6, 5); patch(*sorted((s * .48, s * 1.02)), .438, .454, shade(c, -.22), .01, 6, 3)
    if vest:
        for s in (-1, 1): patch(*sorted((s * .1, s * 1.5)), .36, .655, vest, .009, 12, 8); patch(*sorted((s * .52, s * .74)), .37, .65, "#f4f0d8", .0125, 4, 8)
        for y in (.43,): patch(-1.5, -.1, y, y + .03, "#f4f0d8", .013, 12, 3); patch(.1, 1.5, y, y + .03, "#f4f0d8", .013, 12, 3)
        patch(math.pi - 1.6, math.pi + 1.6, .36, .655, vest, .009, 16, 8); patch(math.pi - 1.6, math.pi + 1.6, .43, .46, "#f4f0d8", .013, 16, 3)
    if apron:
        patch(-1.15, 1.15, length + .02, .47, apron, .01, 16, 6); patch(-.62, .62, .46, .62, apron, .01, 10, 6); patch(-.45, .45, .37, .44, shade(apron, -.13), .015, 8, 4)
        for s in (-1, 1): k.tube([on(s * .58, .61, .01), on(s * .55, .66, .008), (s * .055, .69, .02), (0, .695, -.06)], .007, shade(apron, -.1), 6)
        k.tube([on(a, .463, .012) for a in np.linspace(-math.pi, math.pi, 30)], .006, shade(apron, -.1), 6)
    if skirt: k.on("hips"); loft(k, smooth([(0, length + .04, 0, .12, .1), (0, .24, 0, .15, .13), (0, .2, 0, .155, .135), (0, .21, 0, .06, .06)]), skirt, 22)
    # collar, scarf
    k.on("chest")
    if scarf:
        for i in range(3): k.tube([((.074 - i * .003) * math.cos(t), .672 + i * .017 + .007 * math.sin(t * 2 + i), (.068 - i * .003) * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 21)], .02, jit(scarf, .08), 9, cap=False)
        k.box(.045, .5, .098, .046, .165, .018, scarf, .008, rz=.08, rx=.06)
        for i in range(4): k.box(.034 + i * .011, .478, .1, .006, .028, .008, shade(scarf, .3), .002)
    elif not suit: k.tube([(.068 * math.cos(t), .69, .062 * math.sin(t)) for t in np.linspace(math.pi * .5 + .3, math.pi * 2.5 - .3, 19)], .021, shade(c, -.1), 9)
    if pack:
        k.box(0, .43, -.145, .17, .2, .085, pack, .03); k.box(0, .44, -.195, .12, .09, .03, shade(pack, .15), .014); [k.tube([on(s * a, y, .006) for a, y in ((2.6, .655), (2.0, .668), (1.1, .662), (.75, .63), (.7, .56), (.85, .49), (1.5, .455), (2.3, .45))], .011, shade(pack, -.2), 7) for s in (-1, 1)]
    # arms
    for s, L in ((1, "L"), (-1, "R")):
        k.on(blend(1, [(.6, "arm" + L), (.555, "arm" + L), (.485, "fore" + L), (.41, "fore" + L)]))
        A = smooth([(s * .098, .672, 0, .02, .02), (s * .108, .665, 0, .046, .048), (s * .122, .625, 0, .05, .05), (s * .145, .565, 0, .044, .045), (s * .166, .515, 0, .041, .043), (s * .182, .455, .003, .037, .039), (s * .193, .415, .005, .037, .039), (s * .194, .41, .005, .025, .027)], 5)
        if puffer:
            for r in A:
                if r[1] < .65: p = abs(math.sin(r[1] / .05 * math.pi)) ** .6 * .007 - .002; r[3] += p; r[4] += p
        loft(k, A, c, 14); k.on('arm' + L); k.ball(s * .106, .634, 0, .05, c, .05, .054, 14, 9)
        k.on("hand" + L); k.lathe(s * .194, .398, .005, [(.036, 0), (.037, .02)], shade(c, -.25), 12); k.ball(s * .199, .372, .008, .027, skin, .034, .032, 13, 9); k.push(s * .186, .378, .036, rx=-.5); k.ball(0, 0, 0, .0115, skin, .022, .012, 9, 7); k.pop()
        for i in range(4): k.ball(s * (.2 - abs(i - 1.5) * .002), .35 - .003 * (1.5 - abs(i - 1.5)), -.014 + i * .0145, .0105, skin, .021, .0085, 9, 7)
    # head
    k.on("head"); k.cyl(0, .67, -.002, .037, .07, shade(skin, -.12), seg=12)
    k.push(0, .7, 0, sc=H); k.push(0, -.7, 0)
    k.ball(0, .825, 0, .117, skin, .123, .112, 26, 18); k.ball(0, .775, .02, .09, skin, .062, .088, 20, 12)
    for s in (-1, 1): k.ball(s * .117, .815, -.005, .02, shade(skin, -.06), .03, .017, 9, 7); k.ball(s * .07, .79, .087, .021, lin(skin) * .72 + lin("#e0604f") * .28, .015, .012, 9, 6)
    k.ball(0, .805, .115, .017, shade(skin, -.03), .016, .018, 10, 8)
    k.on("eyes")
    for s in (-1, 1):
        k.ball(s * .044, .835, .1, .018, "#231815", .0245, .0125, 14, 10); k.ball(s * .044 + .006, .8455, .1108, .0056, "#ffffff", seg=7, rings=5)
        if lashes: k.tube([(s * .03, .859, .107), (s * .05, .862, .106), (s * .068, .851, .098)], .003, "#231815", 6)
    for s, L in ((1, "L"), (-1, "R")): k.on("brow" + L); k.tube([(s * .026, .876, .111), (s * .046, .8835, .107), (s * .066, .876, .098)], .0052, hair, 7)
    k.on("smile"); k.tube([(.03 * math.sin(t), .7735 - .015 * math.cos(t), .1105 - .008 * abs(math.sin(t))) for t in np.linspace(-1.25, 1.25, 9)], .004, "#7a3228", 6)
    k.on("frown"); k.tube([(.024 * math.sin(t), .757 + .012 * math.cos(t), .1095 - .006 * abs(math.sin(t))) for t in np.linspace(-1.2, 1.2, 9)], .004, "#7a3228", 6); k.on("head")
    # hair
    cap = lambda r=1.0, top=.52, dz=-.008, c=hair, dy=.008: k.ball(0, .83 + dy, dz, .124 * r, c, .127 * r, .119 * r, 24, 10, top=top)
    if style != "bald": 
        k.push(0, .835, -.012, rx=-.42); k.ball(0, 0, 0, .1245, hair, .127, .119, 24, 11, top=.56, lump=.03); k.pop()
        if not hat:  # a swept fringe that follows the skull
            low = lambda a: .44 + .16 * (a + 1.25) / 2.5 - .5 * max(0, abs(a) - .95) + .035 * math.sin(a * 9)
            if style in ('bun', 'slick', 'braids'): low = lambda a: 1.0 - .55 * max(0, abs(a) - .35) + .02 * math.sin(a * 14)
            k.sheet(lambda u, v: face((v * 2 - 1) * 1.35, low((v * 2 - 1) * 1.35) * (1 - u) + 1.35 * u, 1.015 + .075 * math.sin(min(1, u * 4) * math.pi / 2)), 9, 30, hair, "skin")
        if style == "short" and not hat: k.push(-.015, .938, .0, rz=.12); k.ball(0, 0, 0, .092, hair, .034, .092, 18, 9, lump=.1); k.pop()
    if style in ("long", "braids"): 
        loft(k, smooth([(0, .88, -.06, .115, .07), (0, .8, -.062, .128, .072), (0, .7, -.066, .118, .058), (0, .62, -.07, .09, .036), (0, .59, -.07, .04, .015)] if style == "long" else [(0, .88, -.05, .118, .075), (0, .8, -.05, .122, .075), (0, .74, -.045, .1, .06), (0, .72, -.045, .05, .03)]), hair, 18)
    if style == "braids":
        for s in (-1, 1): [k.ball(s * (.112 + i * .006), .755 - i * .034, .012 + .003 * i, .024 - i * .0018, jit(hair, .1), .025, .022, 9, 7) for i in range(5)]; k.lathe(s * .138, .59, .026, [(.012, 0), (.012, .012)], "#f07aa6", 8)
    if style == "bun": k.ball(0, .94, -.06, .052, hair, seg=14, rings=9, lump=.06)
    if style == "slick": k.push(0, .85, -.01, rx=-.3); k.ball(0, 0, 0, .127, hair, .126, .121, 24, 10, top=.5); k.pop()
    if beard:
        edge = lambda a: -.36 - .2 * math.cos(a * 1.1) + (.62 * max(0, abs(a) - .75))
        k.sheet(lambda u, v: face((v * 2 - 1) * 1.62, (1 - u) * edge((v * 2 - 1) * 1.62) + u * -1.45, 1.0 + .085 * math.sin(min(1, u * 5) * math.pi / 2)), 9, 26, hair, "skin")
        for s in (-1, 1): k.push(s * .02, .7895, .1165, rz=-s * .28); k.ball(0, 0, 0, .023, hair, .0075, .009, 10, 6); k.pop()
    if mustache:
        for s in (-1, 1): k.push(s * .021, .7895, .1175, rz=-s * .22); k.ball(0, 0, 0, .025, hair, .007, .008, 10, 6); k.pop()
    if glasses:
        for s in (-1, 1): k.tube([(s * .045 + .028 * math.cos(t), .835 + .026 * math.sin(t), .119) for t in np.linspace(0, 2 * math.pi, 17)], .0036, "#3a2a22", 5, cap=False); k.tube([(s * .073, .838, .117), (s * .115, .835, .0)], .003, "#3a2a22", 5)
        k.tube([(-.017, .84, .121), (.017, .84, .121)], .003, "#3a2a22", 5)
    if hat:
        kind, hc = hat
        if kind in ("beanie", "bear"):
            k.push(0, .862, -.012, rx=-.16); k.ball(0, 0, 0, .134, hc, .128, .13, 26, 11, top=.5)
            for i in range(26): t = i * 2 * math.pi / 26; k.box(math.cos(t) * .134, -.012, math.sin(t) * .13, .012, .042, .026, shade(hc, .12 if i % 2 else -.02), .006, ry=-t)
            if kind == "beanie": k.ball(0, .135, 0, .036, shade(hc, .55), seg=11, rings=8, lump=.1)
            else: [k.ball(s * .085, .1, 0, .036, hc, .036, .018, 12, 8) or k.ball(s * .085, .1, .012, .02, "#f4d3b0", .02, .012, 9, 6) for s in (-1, 1)]
            k.pop()
        if kind == "baker": k.lathe(0, .9, -.01, [(.118, 0), (.12, .06), (.12, .06), (.15, .1), (.155, .15), (.12, .19), (0, .2)], hc, 20)
        if kind == "cap": k.ball(0, .868, -.008, .13, hc, .1, .126, 24, 9, top=.5); k.box(0, .862, .14, .17, .012, .11, shade(hc, -.15), .006, rx=.12)
    k.pop(); k.pop(); return k

CAST = dict(
    dad=dict(hair="#2a1c17", coat="#24476b", scarf="#e3a62b", trousers="#3a3f47", boots="#4a3224", puffer=False, skin="#c08a62", length=.27, mustache=True),
    girl=dict(style="braids", hair="#2a1c17", coat="#efab1f", trousers="#3f5f7a", boots="#c9302c", kid=1.2, lashes=True, skin="#c98d64", puffer=False, length=.27),
    mom=dict(style="long", hair="#2a1c17", coat="#b5493c", length=.3, trousers="#2f3b46", skirt="#3b4a56", boots="#5a3b28", skin="#bf7f58", lashes=True, puffer=False),
    gran=dict(style="bun", hair="#c9c4bd", coat="#5d4a72", scarf="#b9a98f", skirt="#3d3448", trousers="#2c2430", boots="#2c2430", glasses=True, puffer=False, skin="#d3a27e", length=.3, lashes=True),
    man=dict(style="short", hair="#17120f", coat="#6d5a3d", hat=("cap", "#3f4a44"), trousers="#3a4650", puffer=False, skin="#70462f", length=.25, beard=True),
    teen=dict(style="short", hair="#17120f", coat="#2c6a5c", trousers="#4a5561", boots="#d9d2c0", skin="#a86f4c", length=.33, kid=.4),
    woman=dict(style="slick", hair="#6e3d22", coat="#d8cdb8", scarf="#2c6a5c", trousers="#54524c", puffer=False, skin="#e2ab86", length=.22, lashes=True),
)
def make(name, col=None):
    import bpy; from scene import flip, material
    k = person(**CAST[name]); P = k.piles["skin"]; V, N, C = flip(np.concatenate(P.v)), flip(np.concatenate(P.n)), np.concatenate(P.c)
    arm = bpy.data.armatures.new(name); rig = bpy.data.objects.new(name, arm); bpy.context.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode="EDIT")
    for b, (par, j) in BONES.items():
        e = arm.edit_bones.new(b); e.head = flip([j])[0]; e.tail = e.head.copy(); e.tail.z += .05; e.roll = 0
        if par: e.parent = arm.edit_bones[par]
    bpy.ops.object.mode_set(mode="OBJECT")
    me = bpy.data.meshes.new(name + "_mesh"); me.from_pydata(V.tolist(), [], P.f); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); a = me.color_attributes.new("Color", "FLOAT_COLOR", "POINT"); a.data.foreach_set("color", np.concatenate([C, np.ones((len(C), 1))], 1).astype(np.float32).ravel()); me.normals_split_custom_set_from_vertices(N.tolist()); me.materials.append(material("skin"))
    ob = bpy.data.objects.new(name + "_mesh", me); bpy.context.collection.objects.link(ob); G = {b: ob.vertex_groups.new(name=b) for b in BONES}
    for i, w in enumerate(k.w):
        for b, x in w.items():
            if x > .001: G[b].add([i], x, "REPLACE")
    ob.parent = rig; m = ob.modifiers.new("rig", "ARMATURE"); m.object = rig; return rig, len(V), sum(len(f) - 2 for f in P.f)
