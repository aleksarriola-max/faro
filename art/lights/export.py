"""Builds everything, bakes ambient occlusion into the vertices and writes one GLB."""
import json, struct, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from kit import *
import village, people

class Glb:
    def __init__(s): s.j = dict(asset=dict(version="2.0", generator="LLEGUE"), scene=0, scenes=[dict(nodes=[])], nodes=[], meshes=[], materials=[], accessors=[], bufferViews=[], buffers=[], skins=[]); s.b = bytearray(); s.mats = {}
    def acc(s, a, typ, ct, target=None, norm=False, mm=False):
        while len(s.b) % 4: s.b += b"\0"
        s.j["bufferViews"].append(dict(buffer=0, byteOffset=len(s.b), byteLength=a.nbytes, **({"target": target} if target else {}))); s.b += a.tobytes(); d = dict(bufferView=len(s.j["bufferViews"]) - 1, componentType=ct, count=len(a) if typ != "SCALAR" else a.size, type=typ)
        if norm: d["normalized"] = True
        if mm: d["min"], d["max"] = a.min(0).tolist(), a.max(0).tolist()
        s.j["accessors"].append(d); return len(s.j["accessors"]) - 1
    def mat(s, n):
        if n not in s.mats: s.mats[n] = len(s.j["materials"]); s.j["materials"].append(dict(name=n, pbrMetallicRoughness=dict(roughnessFactor=.8, metallicFactor=0)))
        return s.mats[n]
    def node(s, name, top=True, **k):
        s.j["nodes"].append(dict(name=name, **k)); i = len(s.j["nodes"]) - 1
        if top: s.j["scenes"][0]["nodes"].append(i)
        return i
    def mesh(s, name, mat, V, N, C, tris, J=None, W=None):
        at = dict(POSITION=s.acc(V.astype("<f4"), "VEC3", 5126, 34962, mm=True), NORMAL=s.acc(N.astype("<f4"), "VEC3", 5126, 34962), COLOR_0=s.acc((np.clip(C, 0, 1) * 65535).astype("<u2"), "VEC4", 5123, 34962, True))
        if J is not None: at["JOINTS_0"] = s.acc(J.astype("u1"), "VEC4", 5121, 34962); at["WEIGHTS_0"] = s.acc(W.astype("<f4"), "VEC4", 5126, 34962)
        s.j["meshes"].append(dict(name=name, primitives=[dict(attributes=at, indices=s.acc(tris.astype("<u4").ravel(), "SCALAR", 5125, 34963), material=s.mat(mat))])); return len(s.j["meshes"]) - 1
    def save(s, path):
        while len(s.b) % 4: s.b += b"\0"
        s.j["buffers"] = [dict(byteLength=len(s.b))]
        if not s.j["skins"]: del s.j["skins"]
        js = json.dumps(s.j, separators=(",", ":")).encode(); js += b" " * (-len(js) % 4)
        with open(path, "wb") as f: f.write(struct.pack("<III", 0x46546C67, 2, 28 + len(js) + len(s.b)) + struct.pack("<II", len(js), 0x4E4F534A) + js + struct.pack("<II", len(s.b), 0x004E4942) + s.b)
def arrays(p):
    T = [t for f in p.f for t in ([f] if len(f) == 3 else [(f[0], f[i], f[i + 1]) for i in range(1, len(f) - 1)])]
    return np.concatenate(p.v), np.concatenate(p.n), np.concatenate(p.c), np.array(T)

def occlusion(V, N, TV, TF, rays=64, dist=1.3, lift=.006):
    """How much sky each vertex sees: cosine-weighted rays against the whole town, fading with distance."""
    from embreex import rtcore_scene as rs; from embreex.mesh_construction import TriangleMesh
    global SCENES; key = id(TV)
    if key not in SCENES: sc = rs.EmbreeScene(); TriangleMesh(sc, TV[TF].astype(np.float32)); SCENES[key] = sc; KEEP.append(TV)  # an id is only unique while its owner lives
    sc = SCENES[key]; r = np.random.default_rng(3); t = np.cross(N, np.where(np.abs(N[:, 1:2]) < .9, [[0, 1, 0]], [[1, 0, 0]])); t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-9; b = np.cross(N, t); O = (V + N * lift).astype(np.float32); out = np.zeros(len(V))
    for i in range(rays):
        a, q = r.random(len(V)) * 2 * np.pi, (i + r.random(len(V))) / rays; s = np.sqrt(q); D = t * (s * np.cos(a))[:, None] + b * (s * np.sin(a))[:, None] + N * np.sqrt(1 - q)[:, None]
        h = sc.run(O, D.astype(np.float32), query="DISTANCE"); out += np.minimum(1, h / dist) ** .6
    return out / rays
SCENES, KEEP = {}, []
def seen(V, F, TV, TF, rays=400):
    """Which triangles any camera outside could ever see. The rest are sealed inside something, so they are dropped."""
    occlusion(V[:1], np.array([[0, 1., 0]]), TV, TF, 1); sc = SCENES[id(TV)]; r = np.random.default_rng(5); P = V[F]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12; keep = np.zeros(len(F), bool)
    for _ in range(rays):
        todo = np.flatnonzero(~keep); w = r.dirichlet((.7, .7, .7), len(todo)); d = r.normal(size=(len(todo), 3)); d /= np.linalg.norm(d, axis=1, keepdims=True); d *= np.sign((d * n[todo]).sum(1, keepdims=True)); O = (P[todo] * w[:, :, None]).sum(1) + n[todo] * .002
        ok = d[:, 1] > -.05; h = np.zeros(len(todo)); h[ok] = sc.run(O[ok].astype(np.float32), d[ok].astype(np.float32), query="DISTANCE"); keep[todo[h > 30]] = True
    return keep
def compact(V, N, C, F):
    u, i = np.unique(F, return_inverse=True); return V[u], N[u], C[u], i.reshape(-1, 3)

def moving():
    """What moves by itself: two shutters and a door, each with its hinge at the origin."""
    W, H = village.WINDOW, village.HERO; out = {}
    for sg, n in ((-1, "shutterL"), (1, "shutterR")): k = Kit(); village.leaf(k, 0, 0, -sg * W["w"] / 2 * .99, W["h"], village.SHUT, .02); out[n] = (k, (W["x"] + sg * W["w"] / 2, W["y"], H["z"] + .1))
    k = Kit(); w, h, n = .53, 1.0, 5
    for i in range(n): k.box(w * (i + .5) / n, 0, 0, w / n - .006, h, .04, jit(village.WOOD, .1), .006)
    for q in (.2, .74): k.box(w / 2, h * q, .024, w * .92, .05, .012, "#20262e", .004, "satin")
    k.ball(w * .86, h * .47, .045, .024, "#c79a3a", seg=9, rings=6, mat="satin"); out["door"] = (k, (H["x"] - .55 - .265, .05, H["z"] + .06)); return out

if __name__ == "__main__":
    out = sys.argv[-1]; k = Kit(); village.village(k); g = Glb(); A = {m: arrays(p) for m, p in k.piles.items()}
    solid = [m for m in A if m not in ("glass", "water")]; TV = np.concatenate([A[m][0] for m in solid]); o = np.cumsum([0] + [len(A[m][0]) for m in solid]); TF = np.concatenate([A[m][3] + q for m, q in zip(solid, o)])
    for m, (V, N, C, F) in A.items():
        if m in ("matte", "satin", "paint", "rubber", "cobble", "earth"): V, N, C, F = compact(V, N, C, F[seen(V, F, TV, TF)])
        ao = np.ones(len(V)) if m.startswith(("glow", "lamp", "beacon", "glass", "water")) else np.clip(occlusion(V, N, TV, TF), .26, 1); print(m, len(V), len(F), "ao", np.percentile(ao, [10, 50, 90]).round(2), flush=True)
        g.node("town_" + m, mesh=g.mesh("town_" + m, m, V, N, np.c_[C, ao], F))
    def one(kk):  # a small object is a single mesh
        L = [arrays(p) for p in kk.piles.values()]; q = np.cumsum([0] + [len(l[0]) for l in L]); V, N, C = (np.concatenate([l[i] for l in L]) for i in range(3)); F = np.concatenate([l[3] + o for l, o in zip(L, q)]); return V, N, np.c_[C, np.clip(occlusion(V, N, V, F, 48, .3, .003), .2, 1)], F
    for n, (kk, at) in moving().items(): g.node("move_" + n, translation=list(map(float, at)), children=[g.node("leaf_" + n, False, mesh=g.mesh("move_" + n, "prop", *one(kk)))])
    names = list(people.BONES)
    for who in people.CAST:
        b = people.person(**people.CAST[who]); V, N, C, F = arrays(b.piles["skin"]); J = np.zeros((len(V), 4), int); W = np.zeros((len(V), 4))
        for i, w in enumerate(b.w):
            for q, (bn, x) in enumerate(sorted(w.items(), key=lambda t: -t[1])[:4]): J[i, q] = names.index(bn); W[i, q] = x
        W /= W.sum(1, keepdims=True); shadeao = np.clip(occlusion(V, N, V, F, 48, .22, .003), .25, 1); base = len(g.j["nodes"])
        for bn in names:
            par, j = people.BONES[bn]; pj = people.BONES[par][1] if par else (0, 0, 0); g.node(f"{who}_{bn}", False, translation=[a - q for a, q in zip(j, pj)])
        for i, bn in enumerate(names):
            ch = [base + q for q, c2 in enumerate(names) if people.BONES[c2][0] == bn]
            if ch: g.j["nodes"][base + i]["children"] = ch
        ib = np.array([np.array([[1, 0, 0, 0], [0, 1, 0, 0], [0, 0, 1, 0], [-j[0], -j[1], -j[2], 1]], float) for _, j in people.BONES.values()]).reshape(-1, 16).astype("<f4")
        g.j["skins"].append(dict(joints=[base + i for i in range(len(names))], inverseBindMatrices=g.acc(ib, "MAT4", 5126))); m = g.mesh(who, "skin", V, N, np.c_[C, shadeao], F, J, W); sk = g.node(f"{who}_mesh", False, mesh=m, skin=len(g.j["skins"]) - 1); g.node("who_" + who, children=[base, sk])
    g.save(out); json.dump(dict(chimneys=village.CHIMNEYS, spots=village.SPOTS, hero=village.HERO, window=village.WINDOW, lighthouse=village.LIGHTHOUSE), open(out.replace(".glb", ".json"), "w"), separators=(",", ":")); print("saved", os.path.getsize(out) // 1024, "KB")
