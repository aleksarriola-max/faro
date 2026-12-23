"""Modeling kit. Everything is written in web axes (x right, y up, z toward the viewer).
Every edge is chamfered and shaded round, the way game studios finish mid-poly props."""
import math, random
import numpy as np

rnd = random.Random(7)
def lin(c):
    c = c.lstrip("#"); v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v])
def shade(c, k):  # k<0 darker, k>0 lighter
    c = lin(c) if isinstance(c, str) else np.array(c)
    return c * (1 + k) if k < 0 else c + (1 - c) * k * .5
def jit(c, a=.06):
    c = lin(c) if isinstance(c, str) else np.array(c)
    return np.clip(c * (1 + rnd.uniform(-a, a)), 0, 1)

class Pile:
    def __init__(s): s.v, s.n, s.c, s.f, s.k = [], [], [], [], 0
    def add(s, v, n, c, f):
        v = np.asarray(v, float); c = lin(c) if isinstance(c, str) else np.asarray(c, float)
        s.v.append(v); s.n.append(np.asarray(n, float)); s.c.append(np.broadcast_to(c, v.shape) if c.ndim == 1 else c)
        n = np.asarray(n, float)
        for q in f:  # every face looks the way its normals say
            a, b, d = v[q[0]], v[q[1]], v[q[2]]; g = np.cross(b - a, d - a)
            if g @ (n[q[0]] + n[q[1]] + n[q[2]]) < 0: q = q[::-1]
            s.f.append(tuple(i + s.k for i in q))
        s.k += len(v)

class Kit:
    def __init__(s): s.piles, s.m, s.stack = {}, np.eye(4), []
    def push(s, x=0, y=0, z=0, ry=0, rx=0, rz=0, sc=1):
        s.stack.append(s.m); s.m = s.m @ T(x, y, z, rx, ry, rz, sc); return s
    def pop(s): s.m = s.stack.pop(); return s
    def __enter__(s): return s
    def __exit__(s, *a): s.pop()
    def raw(s, mat, v, n, c, f, m=None):
        M = s.m if m is None else s.m @ m
        v = np.asarray(v, float); n = np.asarray(n, float)
        vv = v @ M[:3, :3].T + M[:3, 3]; nn = n @ np.linalg.inv(M[:3, :3])
        nn /= np.maximum(np.linalg.norm(nn, axis=1, keepdims=True), 1e-9)
        s.piles.setdefault(mat, Pile()).add(vv, nn, c, f)

    # -- primitives ------------------------------------------------------
    def box(s, x, y, z, w, h, d, c, b=.012, mat="matte", ry=0, rx=0, rz=0):
        """Chamfered box. y is its underside, so things stand on things."""
        b = min(b, w * .45, h * .45, d * .45); H = np.array([w, h, d]) / 2; V, N, F = [], [], []; ix = {}
        for ax in range(3):
            for sg in (-1, 1):
                a, q = [k for k in range(3) if k != ax]
                ids = []
                for sa, sq in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = np.zeros(3); p[ax] = sg * H[ax]; p[a] = sa * (H[a] - b); p[q] = sq * (H[q] - b)
                    n = np.zeros(3); n[ax] = sg; ids.append(len(V)); V.append(p); N.append(n)
                    sgs = [0, 0, 0]; sgs[ax] = sg; sgs[a] = sa; sgs[q] = sq; ix[(ax, tuple(sgs))] = ids[-1]
                F.append(ids)
        for ax in range(3):  # edges parallel to ax
            a, q = [k for k in range(3) if k != ax]
            for sa in (-1, 1):
                for sq in (-1, 1):
                    def g(face, e): t = [0, 0, 0]; t[ax] = e; t[a] = sa; t[q] = sq; return ix[(face, tuple(t))]
                    F.append([g(a, -1), g(a, 1), g(q, 1), g(q, -1)])
        for t in [(i, j, k) for i in (-1, 1) for j in (-1, 1) for k in (-1, 1)]: F.append([ix[(0, t)], ix[(1, t)], ix[(2, t)]])
        V = np.array(V); N = np.array(N); C = V.mean(0)
        for i, f in enumerate(F):
            p = V[f]; nn = np.cross(p[1] - p[0], p[2] - p[0])
            if nn @ N[f].sum(0) < 0: F[i] = f[::-1]
        s.raw(mat, V, N, c, F, T(x, y + h / 2, z, rx, ry, rz)); return s
    def lathe(s, x, y, z, prof, c, seg=14, mat="matte", rx=0, ry=0, rz=0, flute=0):
        """prof: [(radius, height)]. A repeated point makes a hard edge."""
        P = np.array(prof, float); V, N, F = [], [], []; k = 0
        runs, cur = [], [P[0]]
        for i in range(1, len(P)):
            if np.allclose(P[i], P[i - 1]): runs.append(cur); cur = [P[i]]
            else: cur.append(P[i])
        runs.append(cur)
        for R in runs:
            if len(R) < 2: continue
            R = np.array(R); t = np.gradient(R, axis=0); nr = np.stack([t[:, 1], -t[:, 0]], 1); nr /= np.maximum(np.linalg.norm(nr, axis=1, keepdims=True), 1e-9)
            for (r, h), (a, q) in zip(R, nr):
                for j in range(seg):
                    th = 2 * math.pi * j / seg; rr = r * (1 - (flute if j % 2 else 0)); V.append((rr * math.cos(th), h, rr * math.sin(th))); N.append((a * math.cos(th), q, a * math.sin(th)))
            for i in range(len(R) - 1):
                for j in range(seg):
                    A, B = k + i * seg + j, k + i * seg + (j + 1) % seg; F.append([A, A + seg, B + seg, B])
            k += len(R) * seg
        s.raw(mat, V, N, c, F, T(x, y, z, rx, ry, rz)); return s
    def cyl(s, x, y, z, r, h, c, r2=None, seg=14, mat="matte", b=.01, rx=0, ry=0, rz=0):
        r2 = r if r2 is None else r2; b = min(b, r * .4, max(r2, .001) * .4, h * .4)
        return s.lathe(x, y, z, [(0, 0), (r - b, 0), (r - b, 0), (r, b), (r2, h - b), (r2 - b, h), (r2 - b, h), (0, h)], c, seg, mat, rx, ry, rz)
    def ball(s, x, y, z, rx, c, ry=None, rz=None, seg=14, rings=9, mat="matte", lump=0, top=1.0):
        ry = rx if ry is None else ry; rz = rx if rz is None else rz; V, N, F = [], [], []; ph = rnd.random() * 9
        for i in range(rings + 1):
            a = math.pi * i / rings * top
            for j in range(seg):
                t = 2 * math.pi * j / seg; d = np.array([math.sin(a) * math.cos(t), math.cos(a), math.sin(a) * math.sin(t)])
                k = 1 + lump * (math.sin(d[0] * 5 + ph) + math.sin(d[1] * 6 + ph * 2) + math.sin(d[2] * 5.5 + ph * 3)) / 3
                V.append(d * k * (rx, ry, rz)); N.append(d / (rx, ry, rz))
        for i in range(rings):
            for j in range(seg):
                A, B = i * seg + j, i * seg + (j + 1) % seg; F.append([A, B, B + seg, A + seg])
        s.raw(mat, V, N, c, F, T(x, y, z)); return s
    def tube(s, pts, r, c, seg=7, mat="matte", r2=None, cap=True):
        P = np.array(pts, float); n = len(P); r2 = r if r2 is None else r2; t = np.gradient(P, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1, keepdims=True), 1e-9)
        up = np.array([0, 1, 0.]) if abs(t[0][1]) < .9 else np.array([1., 0, 0]); V, N, F = [], [], []
        for i in range(n):
            u = np.cross(t[i], up); u /= max(np.linalg.norm(u), 1e-9); w = np.cross(u, t[i]); up = w; R = r + (r2 - r) * i / max(1, n - 1)
            for j in range(seg):
                a = 2 * math.pi * j / seg; d = u * math.cos(a) + w * math.sin(a); V.append(P[i] + d * R); N.append(d)
        for i in range(n - 1):
            for j in range(seg):
                A, B = i * seg + j, i * seg + (j + 1) % seg; F.append([A, B, B + seg, A + seg])
        if cap: F += [list(range(seg))[::-1], [(n - 1) * seg + j for j in range(seg)]]
        s.raw(mat, V, N, c, F); return s
    def poly(s, pts, c, mat="matte", two=False):
        """A flat polygon, counter-clockwise from the side you see."""
        P = np.array(pts, float); nn = np.cross(P[1] - P[0], P[2] - P[0]); nn /= np.linalg.norm(nn)
        s.raw(mat, P, np.tile(nn, (len(P), 1)), c, [list(range(len(P)))])
        if two: s.raw(mat, P, np.tile(-nn, (len(P), 1)), c, [list(range(len(P)))[::-1]])
        return s
    def prism(s, outline, z0, z1, c, mat="matte"):
        """Extrudes an outline (x, y), counter-clockwise, from z0 to z1."""
        s.poly([(x, y, z1) for x, y in outline], c, mat); s.poly([(x, y, z0) for x, y in outline[::-1]], c, mat)
        for (x1, y1), (x2, y2) in zip(outline, outline[1:] + outline[:1]): s.poly([(x1, y1, z0), (x2, y2, z0), (x2, y2, z1), (x1, y1, z1)], c, mat)
        return s
    def sheet(s, fn, nu, nv, c, mat="matte", two=False, up=False):
        """A curved surface. fn(u, v) gives a point, u and v from 0 to 1."""
        G = np.array([[fn(i / nu, j / nv) for j in range(nv + 1)] for i in range(nu + 1)], float)
        N = np.cross(np.gradient(G, axis=0), np.gradient(G, axis=1)); N /= np.maximum(np.linalg.norm(N, axis=2, keepdims=True), 1e-9)
        F = [[i * (nv + 1) + j, (i + 1) * (nv + 1) + j, (i + 1) * (nv + 1) + j + 1, i * (nv + 1) + j + 1] for i in range(nu) for j in range(nv)]
        C = c
        if callable(c): C = np.array([[lin(k) if isinstance(k := c(i / nu, j / nv), str) else k for j in range(nv + 1)] for i in range(nu + 1)]).reshape(-1, 3)
        if up: N = N * np.sign(N[..., 1:2])
        V, Nn = G.reshape(-1, 3), N.reshape(-1, 3); s.raw(mat, V, Nn, C, F)
        if two: s.raw(mat, V, -Nn, C, [f[::-1] for f in F])
        return s

def T(x=0, y=0, z=0, rx=0, ry=0, rz=0, sc=1):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    R = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @ np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    M = np.eye(4); M[:3, :3] = R * sc; M[:3, 3] = (x, y, z); return M

TRIM, DARK, METAL, WOOD = "#f6f1e4", "#26303c", "#8d97a3", "#9a6a43"

# -- architecture --------------------------------------------------------
def siding(k, x0, x1, y0, y1, z, c, step=.098):
    n = round((y1 - y0) / step); h = (y1 - y0) / n; k.box((x0 + x1) / 2, y0, z - .03, x1 - x0, y1 - y0, .05, shade(c, -.25), 0)
    for i in range(n): k.box((x0 + x1) / 2, y0 + i * h, z + .004, x1 - x0, h * 1.06, .022, jit(c, .05), .006, rx=.13)
def bricks(k, x0, x1, y0, y1, z, c, bw=.17, bh=.066):
    k.sheet(lambda u, v: (x0 + (x1 - x0) * u, y0 + (y1 - y0) * v, z - .005), max(2, int((x1 - x0) / .13)), max(2, int((y1 - y0) / .13)), shade(c, .22))
    n = round((y1 - y0) / bh); h = (y1 - y0) / n
    for i in range(n):
        x = x0 - (bw / 2 if i % 2 else 0)
        while x < x1 - .01:
            a, b = max(x, x0), min(x + bw, x1); x += bw
            if b - a < .02: continue
            q = jit(c, .16); w, H, d = b - a - .012, h - .012, .02; X, Y, Z = (a + b) / 2, y0 + (i + .5) * h, z + rnd.uniform(-.004, .003)
            e = .005; V = [(X - w / 2, Y - H / 2, Z), (X + w / 2, Y - H / 2, Z), (X + w / 2, Y + H / 2, Z), (X - w / 2, Y + H / 2, Z), (X - w / 2 + e, Y - H / 2 + e, Z + .009), (X + w / 2 - e, Y - H / 2 + e, Z + .009), (X + w / 2 - e, Y + H / 2 - e, Z + .009), (X - w / 2 + e, Y + H / 2 - e, Z + .009)]
            N = [(-.7, -.7, .4), (.7, -.7, .4), (.7, .7, .4), (-.7, .7, .4)] + [(0, 0, 1)] * 4
            k.raw("matte", V, N, q, [[4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])
def blocks(k, x0, x1, y0, y1, z, c, bw=.52, bh=.24, d=.05):
    n = round((y1 - y0) / bh); h = (y1 - y0) / n
    for i in range(n):
        x = x0 - (bw / 2 if i % 2 else 0)
        while x < x1 - .01:
            a, b = max(x, x0), min(x + bw, x1); x += bw
            if b - a > .03: k.box((a + b) / 2, y0 + i * h, z - d / 2 + .012, b - a - .006, h - .006, d, jit(c, .045), .012)
def around(k, w, d, fn):
    """Runs fn(half_width) on four walls of a w by d building centered on the origin."""
    for ry, W, D in ((0, w, d), (math.pi / 2, d, w), (-math.pi / 2, d, w)):  # the back is never on screen
        with k.push(ry=ry): 
            with k.push(z=D / 2): fn(W / 2, ry)
def shingles(k, w, L, c, a, step=.13):
    """One roof slope: starts at the origin, climbs away from the viewer at angle a."""
    with k.push(rx=a):
        k.box(0, -.05, -L / 2, w, .05, L, shade(c, -.4), 0); n = int(L / step)
        for i in range(n + 1):
            x = -w / 2 - (.08 if i % 2 else 0)
            while x < w / 2 - .02:
                sw = rnd.uniform(.13, .2); q0, q1 = max(x, -w / 2), min(x + sw, w / 2); x += sw
                if q1 - q0 > .03: k.box((q0 + q1) / 2, 0, -i * step - step * .4 if i < n else -L + .06, q1 - q0 - .008, .022, step * 1.25, jit(c, .13), .005, rx=.09)

def window(k, x, y, z, w=.42, h=.62, glow="glow", style=0, frame=TRIM, sill=True, mull=(1, 1), arch=False):
    """Casing, sill, sashes, curtains and a lit room behind the glass."""
    t = .045
    k.poly([(x - w / 2, y, z + .012), (x + w / 2, y, z + .012), (x + w / 2, y + h, z + .012), (x - w / 2, y + h, z + .012)], jit("#ffd48a", .18), glow)
    if style % 4 == 0 or style % 4 == 1:
        for sg in (-1, 1):
            cw = w * (.3 if style % 4 == 0 else .2); col = ("#f3ead6", "#d98a6a", "#8fb0c9", "#e7c36a")[style // 4 % 4]
            k.sheet(lambda u, v, sg=sg, cw=cw: (x + sg * (w / 2 - u * cw * (1 - .35 * math.sin(v * math.pi) * (style % 4 == 1))) , y + h * v, z + .026 + .007 * math.sin(u * 16)), 8, 4, col, "matte", two=True)
    elif style % 4 == 2:
        for i in range(5): k.box(x, y + h * (.52 + i * .095), z + .022, w * .96, h * .07, .006, "#efe8d8", .002, rx=.35)
    k.poly([(x - w / 2, y, z + .04), (x + w / 2, y, z + .04), (x + w / 2, y + h, z + .04), (x - w / 2, y + h, z + .04)], "#ffffff", "glass")
    for i in range(1, mull[0] + 1): k.box(x - w / 2 + w * i / (mull[0] + 1), y, z + .046, .016, h, .014, frame, .003)
    for i in range(1, mull[1] + 1): k.box(x, y + h * i / (mull[1] + 1) - .011, z + .05, w, .022, .02, frame, .004)
    for sg in (-1, 1): k.box(x + sg * (w / 2 + t / 2 - .006), y - .01, z + .04, t, h + .02, .062, frame, .008)
    k.box(x, y + h - .008, z + .044, w + t * 2 + .03, t * 1.25, .078, frame, .009); k.box(x, y + h + t * 1.1, z + .05, w + t * 2 + .07, .018, .1, shade(frame, -.05), .005)
    if sill:
        k.box(x, y - .045, z + .055, w + t * 2 + .06, .04, .11, frame, .009)
def flowerbox(k, x, y, z, w):
    k.box(x, y - .1, z + .13, w, .1, .12, "#7a4a30", .01)
    for i in range(int(w / .055)):
        q = x - w / 2 + .04 + i * .055; k.ball(q, y + rnd.uniform(0, .04), z + .13 + rnd.uniform(-.03, .03), .035, jit("#5f8f3f", .2), seg=6, rings=4, mat="green"); k.ball(q + .01, y + .045, z + .15, .02, rnd.choice(["#e2483d", "#ffb81c", "#f4a7c0", "#ffffff"]), seg=6, rings=4, mat="green")
def acunit(k, x, y, z):
    k.box(x, y, z + .12, .34, .24, .24, "#d8d5cc", .014)
    for i in range(6): k.box(x, y + .035 + i * .031, z + .243, .28, .012, .01, "#8c8a84", .003)
def doorframe(k, x, y, z, w=.5, h=1.0, c=TRIM, light=True, transom=True, mat="glow"):
    """The hole behind the moving door, its frame and a lamp."""
    k.poly([(x - w / 2, y, z + .01), (x + w / 2, y, z + .01), (x + w / 2, y + h, z + .01), (x - w / 2, y + h, z + .01)], "#ffe0b8", mat)
    k.box(x, y, z + .03, w, .025, .08, "#6d6258", .006)
    for sg in (-1, 1): k.box(x + sg * (w / 2 + .035), y, z + .045, .075, h + .02, .09, c, .012); k.box(x + sg * (w / 2 + .035), y, z + .055, .095, .13, .1, c, .012)
    top = y + h
    if transom:
        k.box(x, top, z + .045, w + .14, .03, .08, c, .006); k.poly([(x - w / 2, top + .03, z + .03), (x + w / 2, top + .03, z + .03), (x + w / 2, top + .2, z + .03), (x - w / 2, top + .2, z + .03)], "#ffd48a", "glow")
        for i in (-1, 1): k.box(x + i * w / 6, top + .03, z + .04, .012, .17, .012, c, .003)
        top += .2
    k.box(x, top, z + .055, w + .2, .07, .1, c, .012); k.box(x, top + .065, z + .07, w + .27, .03, .15, c, .008)
    if light:
        k.box(x + w / 2 + .17, y + h * .78, z + .03, .05, .09, .04, DARK, .008, "satin"); k.lathe(x + w / 2 + .17, y + h * .72, z + .085, [(.0, 0), (.03, .01), (.036, .05), (.028, .09)], "#ffe3a0", 8, "lamp"); k.cyl(x + w / 2 + .17, y + h * .72 + .088, z + .085, .042, .03, DARK, .008, 8, "satin")
def rail(k, x0, z0, x1, z1, y, h=.34, c=TRIM, gap=.075, turned=True):
    L = math.hypot(x1 - x0, z1 - z0); a = -math.atan2(z1 - z0, x1 - x0)
    with k.push((x0 + x1) / 2, y, (z0 + z1) / 2, ry=a):
        k.box(0, h - .035, 0, L, .04, .06, c, .012); k.box(0, .05, 0, L, .028, .04, c, .006); n = max(1, int(L / gap))
        for i in range(n + 1):
            q = -L / 2 + L * i / n
            if turned: k.lathe(q, .07, 0, [(.011, 0), (.017, .04), (.009, .09), (.016, .16), (.01, h - .1)], c, 6)
            else: k.box(q, .07, 0, .016, h - .1, .016, c, .003)
def steps(k, x, z, w, n, c, rise=.075, run=.13, side=None):
    for i in range(n): k.box(x, 0, z - i * run, w, rise * (i + 1), run + .02, jit(c, .04), .012)
def bush(k, x, y, z, r, c="#4f7f3c"):
    for i in range(7):
        a = i * 2.4; k.ball(x + math.cos(a) * r * .5, y + r * (.4 + .35 * rnd.random()), z + math.sin(a) * r * .5, r * rnd.uniform(.45, .62), jit(c, .14), seg=9, rings=6, lump=.12)

