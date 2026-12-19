"""Odrane, o Mergulhador do Abismo: corpo MakeHuman + rig + traje de couro grosso (malha do corpo inflada, dobras,
costuras, crosta de sal) + placas de ferro rebitadas derivadas da malha (peitoral, ombreiras, braçadeiras, cinto,
coxotes, joelheiras, grevas, botas). Grava out/odrane/o_body.blend
uso: /home/ruina/bvenv/bin/python odrane_body.py"""
import sys, os, math, time, json
import bpy, bmesh
import numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
import odrane_lib as OL
from odrane_lib import fbm, smoothstep, hash1
from mathutils import Vector
t0 = time.time()
OUT = OL.OUT; os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
    (T + "universal-male-young-maxmuscle-averageweight.target.gz", 0.45),
    (T + "universal-male-young-maxmuscle-maxweight.target.gz", 0.55),
    (T + "height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.35),
    ("torso/measure-shoulder-dist-incr.target.gz", 0.7), ("torso/torso-scale-depth-incr.target.gz", 0.4),
    ("torso/torso-muscle-dorsi-incr.target.gz", 0.6), ("torso/measure-waist-circ-incr.target.gz", 0.3),
    ("arms/l-upperarm-muscle-incr.target.gz", 0.7), ("arms/r-upperarm-muscle-incr.target.gz", 0.7),
    ("arms/l-lowerarm-muscle-incr.target.gz", 0.8), ("arms/r-lowerarm-muscle-incr.target.gz", 0.8),
    ("legs/l-upperleg-muscle-incr.target.gz", 0.6), ("legs/r-upperleg-muscle-incr.target.gz", 0.6),
    ("legs/l-lowerleg-muscle-incr.target.gz", 0.6), ("legs/r-lowerleg-muscle-incr.target.gz", 0.6),
    ("neck/measure-neck-circ-incr.target.gz", 1.0),
    ("hands/l-hand-scale-incr.target.gz", 0.5), ("hands/r-hand-scale-incr.target.gz", 0.5),
    ("feet/l-foot-scale-incr.target.gz", 0.3), ("feet/r-foot-scale-incr.target.gz", 0.3),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.73 / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC

body = L.build_mesh("Traje", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
L.apply_weights(body, arm)
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(body.data); bm.free()
BONES = [b.name for b in arm.data.bones]
BI = {b: i for i, b in enumerate(BONES)}
W = OL.weights(body, BONES)
# dedos dos pés e cabeça: a cabeça some dentro do capacete (apaga), os dedos dos pés viram bota
P = OL.coords(body); E = OL.edges(body)
toe = W[:, BI["ball_l"]] + W[:, BI["ball_r"]]
P = OL.laplace(P, E, np.clip(toe * 1.5, 0, 1), 40)
OL.set_coords(body, P)
bm = bmesh.new(); bm.from_mesh(body.data); bm.verts.ensure_lookup_table()
hw = W[:, BI["head"]]
bmesh.ops.delete(bm, geom=[f for f in bm.faces if min(hw[v.index] for v in f.verts) > 0.45], context="FACES")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(body.data); bm.free()
for p in body.data.polygons: p.use_smooth = True
OL.subdiv(body, 2)
print("traje verts", len(body.data.vertices), "%.0fs" % (time.time() - t0), flush=True)

# ------------------------------------------------------------------ campos do traje
P0 = OL.coords(body); E = OL.edges(body); W = OL.weights(body, BONES)
nv = len(P0)
def ws(*names): return sum(W[:, BI[n]] for n in names)
FING = [b for b in BONES if b.startswith(("index", "middle", "ring", "pinky", "thumb"))]
hand = np.clip(ws("hand_l", "hand_r", *FING), 0, 1)
foot = np.clip(ws("foot_l", "foot_r", "ball_l", "ball_r"), 0, 1)
armw = np.clip(ws("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r") + hand, 0, 1)
# o couro grosso apaga a anatomia (mas não as mãos)
Ps = OL.laplace(P0, E, (1 - hand) * (1 - 0.5 * foot), 14, 0.5, -0.53)
OL.set_coords(body, Ps); N = OL.normals(body)
N = OL.laplace(N, E, np.ones(nv), 6); N /= np.linalg.norm(N, axis=1, keepdims=True)
B = lambda n: arm.data.bones[n]
H = lambda n: np.array(B(n).head_local)
off = (0.020 + 0.008 * (1 - armw) * smoothstep(0.55, 0.95, Ps[:, 2])) * (1 - hand) + 0.007 * hand + 0.004 * (fbm(Ps, 3.0, 3, 7) - 0.5)
# dobras (sanfona) nas juntas
fold = np.zeros(nv); crest = np.zeros(nv)
JOINTS = []
for s in "lr":
    JOINTS += [(H("lowerarm_" + s), H("lowerarm_" + s) - H("upperarm_" + s), 0.075, 0.030, 0.0065),
               (H("calf_" + s), H("calf_" + s) - H("thigh_" + s), 0.085, 0.034, 0.007),
               (H("upperarm_" + s) + (H("lowerarm_" + s) - H("upperarm_" + s)) * 0.12,
                H("lowerarm_" + s) - H("upperarm_" + s), 0.06, 0.032, 0.004),
               (H("hand_" + s), H("hand_" + s) - H("lowerarm_" + s), 0.035, 0.018, 0.004),
               (H("foot_" + s), H("foot_" + s) - H("calf_" + s), 0.06, 0.028, 0.005)]
JOINTS.append((H("spine_01") + np.array([0, 0, 0.03]), np.array([0, 0, 1.0]), 0.09, 0.04, 0.005))
for c, ax, wd, lam, amp in JOINTS:
    ax = ax / np.linalg.norm(ax); r = Ps - c; t = r @ ax
    rad = np.linalg.norm(r - np.outer(t, ax), axis=1)
    env = np.exp(-(t / wd) ** 2) * (1 - smoothstep(0.10, 0.17, rad))
    ph = (fbm(Ps, 9.0, 2, 13) - 0.5) * 3.0
    sw = np.sin(2 * math.pi * t / lam + ph)
    fold += amp * env * sw; crest += env * sw
wrink = (fbm(Ps * np.array([1, 1, 3.0]), 14.0, 3, 21) - 0.5)
off = off + fold + 0.0025 * wrink * (1 - hand)
# costuras: centro da frente do tronco + linhas laterais dos membros
seam = np.zeros(nv)
torso_m = (1 - armw) * (1 - smoothstep(0.3, 0.6, ws("thigh_l", "thigh_r", "calf_l", "calf_r")))
seam = np.maximum(seam, np.exp(-(Ps[:, 0] / 0.0035) ** 2) * torso_m * (Ps[:, 1] < 0))
for bn in ("upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r", "thigh_l", "thigh_r", "calf_l", "calf_r"):
    t, phi, rad = OL.limb_tp(Ps, arm, bn)
    m = W[:, BI[bn]] > 0.45
    sm = np.exp(-((np.abs(np.cos(phi)) * rad) / 0.0035) ** 2) * m * (t > 0.05) * (t < 0.95)
    seam = np.maximum(seam, sm)
# cintura de costura dupla
seam = np.maximum(seam, np.exp(-((Ps[:, 2] - H("spine_02")[2]) / 0.004) ** 2) * torso_m)
stitch = seam * (np.sin(Ps[:, 2] * 2 * math.pi / 0.012 + Ps[:, 0] * 300) > 0.2)
off = off - 0.0018 * seam
Pt = Ps + N * off[:, None]
OL.set_coords(body, Pt)
# cor (linear): couro marrom escuro, gasto nas cristas das dobras, crosta de sal, manchas de alga
v1 = fbm(Pt, 4.0, 4, 3); v2 = fbm(Pt, 30.0, 3, 4)
leather = np.array([0.060, 0.032, 0.017])
col = leather[None, :] * (0.75 + 0.5 * v1[:, None]) * (0.85 + 0.3 * v2[:, None])
col *= (1 + 0.35 * np.clip(crest, 0, 1))[:, None] * (1 - 0.45 * np.clip(-crest, 0, 1))[:, None]
col *= (1 - 0.5 * seam)[:, None]; col *= (1 - 0.35 * stitch)[:, None]
glove = np.array([0.040, 0.022, 0.013]) * (0.8 + 0.4 * v2[:, None])
col = col + (glove - col) * hand[:, None]
salt = smoothstep(0.73, 0.78, fbm(Pt, 9.0, 4, 41)) * (0.6 + 0.4 * smoothstep(0.8, 1.3, Pt[:, 2]))
col = col + (np.array([0.32, 0.30, 0.26]) * (0.8 + 0.3 * v2[:, None]) - col) * salt[:, None]
algae = smoothstep(0.62, 0.70, fbm(Pt, 6.0, 3, 55)) * (1 - smoothstep(0.35, 0.75, Pt[:, 2]))
col = col + (np.array([0.030, 0.040, 0.012]) - col) * (algae * 0.85)[:, None]
OL.color_attr(body, "cor", np.clip(col, 0, 1)); OL.color_attr(body, "emi", np.zeros((nv, 3)))
# guarda dados de repouso para as placas
oid = body.data.attributes.new("oid", "INT", "POINT"); oid.data.foreach_set("value", np.arange(nv))
print("traje ok %.0fs" % (time.time() - t0), flush=True)

# ------------------------------------------------------------------ placas de ferro
side_x = {"l": 1.0, "r": -1.0}
def lt(bn): return OL.limb_tp(Ps, arm, bn)
zc = H("spine_03")[2]; hipz = H("thigh_l")[2]
PLATES = []
def plate(name, mask, off, thick, rsp=0.045, inset=0.013, smooth=30, lames=None, lip=0.0035, seed=1,
          veins=0.6, post=None, rivets=True):
    PLATES.append(dict(name=name, mask=mask, off=off, thick=thick, rsp=rsp, inset=inset, smooth=smooth,
                       lames=lames, lip=lip, seed=seed, veins=veins, post=post, rivets=rivets))

neckw = ws("neck_01"); headw = ws("head")
cors = (Ps[:, 2] > zc - 0.13) & (armw < 0.3) & (neckw < 0.5) & (headw < 0.2)
plate("Peitoral", cors.astype(float), 0.042, 0.012, rsp=0.05, smooth=40, seed=3, veins=1.0,
      lames=(lambda P: P[:, 2], [zc - 0.04]))
for s in "lr":
    sx = side_x[s]; sh = H("upperarm_" + s)
    d = np.linalg.norm(Ps - sh, axis=1)
    pm = (d < 0.19) & (Ps[:, 2] > sh[2] - 0.17) & (Ps[:, 0] * sx > sh[0] * sx - 0.035) & (hand < 0.1)
    t_ua, _, _ = lt("upperarm_" + s)
    plate("Ombreira_" + s, pm.astype(float), 0.062, 0.012, rsp=0.04, smooth=45, seed=5 + (s == "l"),
          lames=(lambda P, sh=sh: -np.linalg.norm(P - sh, axis=1), [-0.08, -0.13]), veins=0.9)
    t, phi, rad = lt("lowerarm_" + s)
    plate("Bracadeira_" + s, ((W[:, BI["lowerarm_" + s]] > 0.45) & (t > 0.14) & (t < 0.93)).astype(float),
          0.030, 0.010, rsp=0.038, smooth=25, seed=7 + (s == "l"), veins=0.7,
          lames=(lambda P, s=s: OL.limb_tp(P, arm, "lowerarm_" + s)[0], [0.5]))
    t, phi, rad = lt("thigh_" + s)
    plate("Coxote_" + s, ((W[:, BI["thigh_" + s]] > 0.45) & (t > 0.16) & (t < 0.64) & (np.cos(phi) > -0.15)).astype(float),
          0.038, 0.010, smooth=30, seed=9 + (s == "l"), veins=0.5,
          lames=(lambda P, s=s: OL.limb_tp(P, arm, "thigh_" + s)[0], [0.33, 0.48]))
    kn = H("calf_" + s); r = Ps - kn
    _, af, _, ff, _ = OL.bone_frame(arm, "calf_" + s)
    plate("Joelheira_" + s, ((np.linalg.norm(r, axis=1) < 0.08) & (r @ ff > 0.0)).astype(float), 0.042, 0.010,
          rsp=0.03, inset=0.011, smooth=20, seed=11 + (s == "l"), veins=0.0)
    t, phi, rad = lt("calf_" + s)
    plate("Greva_" + s, ((W[:, BI["calf_" + s]] > 0.45) & (t > 0.10) & (t < 0.83)).astype(float), 0.030, 0.010,
          smooth=30, seed=13 + (s == "l"), veins=0.8,
          lames=(lambda P, s=s: OL.limb_tp(P, arm, "calf_" + s)[0], [0.45]))
    fm = (ws("foot_" + s, "ball_" + s) > 0.3) | ((W[:, BI["calf_" + s]] > 0.3) & (t > 0.76))
    def flat_sole(P, N, s=s):
        sole = P[:, 2] < 0.035
        P[:, 2] = np.where(sole, np.minimum(P[:, 2], 0.0) * 0.15 - 0.012, P[:, 2])
        return P
    plate("Bota_" + s, fm.astype(float), 0.040, 0.012, rsp=0.04, smooth=35, seed=15 + (s == "l"), veins=0.0,
          post=flat_sole, lames=(lambda P: P[:, 2], [0.075]))
belt = (Ps[:, 2] > hipz - 0.035) & (Ps[:, 2] < hipz + 0.075) & (armw < 0.2) & (hand < 0.05)
plate("Cinto", belt.astype(float), 0.046, 0.012, rsp=0.05, smooth=20, seed=21, veins=0.0, lip=0.004)


def build_plate(pl):
    seed = pl["seed"]
    m = OL.smooth_field(pl["mask"].astype(float), E, 6) > 0.5
    ob = body.copy(); ob.data = body.data.copy(); ob.name = pl["name"]; ob.data.name = pl["name"]
    bpy.context.scene.collection.objects.link(ob)
    bm = bmesh.new(); bm.from_mesh(ob.data); bm.verts.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if not all(m[v.index] for v in f.verts)], context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # só a maior ilha
    bm.verts.ensure_lookup_table()
    lab = {}; best = None
    for v0 in bm.verts:
        if v0.index in lab: continue
        st = [v0]; comp = []; lab[v0.index] = v0.index
        while st:
            v = st.pop(); comp.append(v)
            for e in v.link_edges:
                o = e.other_vert(v)
                if o.index not in lab: lab[o.index] = v0.index; st.append(o)
        if best is None or len(comp) > len(best): best = comp
    keep = {v.index for v in best}
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.index not in keep], context="VERTS")
    bm.to_mesh(ob.data); bm.free()
    n = len(ob.data.vertices)
    ids = np.zeros(n, np.int64); ob.data.attributes["oid"].data.foreach_get("value", ids)
    P = Ps[ids] + N[ids] * 0.020   # parte da superfície do traje (sem dobras)
    Ep = OL.edges(ob)
    bmask, loops = OL.boundary_verts(ob)
    P = OL.laplace(P, Ep, np.ones(n), pl["smooth"], 0.5, -0.53)
    OL.set_coords(ob, P); Np = OL.normals(ob)
    Np = OL.laplace(Np, Ep, np.ones(n), 4); Np /= np.linalg.norm(Np, axis=1, keepdims=True)
    d, s = OL.boundary_dist(P, Ep, bmask, loops, 0.15)
    disp = np.full(n, pl["off"] - 0.020)
    disp += pl["lip"] * np.exp(-(d / 0.0075) ** 2)
    groove = np.exp(-((d - 0.019) / 0.0028) ** 2)
    disp -= 0.0016 * groove
    rv = np.zeros(n)
    if pl["rivets"]:
        q = s / pl["rsp"]; dq = (q - np.round(q)) * pl["rsp"]
        rr = np.sqrt((d - pl["inset"]) ** 2 + dq ** 2)
        rv = np.exp(-(rr / 0.0058) ** 2) * (d < 0.03)
        disp += 0.0045 * rv
    lamg = np.zeros(n); step = np.zeros(n)
    if pl["lames"]:
        g = pl["lames"][0](P)
        for k, e in enumerate(pl["lames"][1]):
            sg = smoothstep(e - 0.004, e + 0.004, g)
            step += sg * 0.006
            lamg = np.maximum(lamg, np.exp(-((g - e) / 0.004) ** 2))
            # rebites ao longo da junta da lâmina
            if pl["rivets"]:
                ring = np.exp(-((g - e - 0.012) / 0.005) ** 2)
                ang = np.arctan2(P[:, 1] - P[:, 1].mean(), P[:, 0] - P[:, 0].mean())
                rvl = ring * (np.cos(ang * 2 * math.pi * 0.11 / pl["rsp"] * 3) > 0.9)
                rv = np.maximum(rv, rvl * (d > 0.02)); disp += 0.003 * rvl * (d > 0.02)
        disp += step - 0.002 * lamg
    dent = fbm(P, 16.0, 3, seed) - 0.5
    disp += 0.0022 * dent
    Pn = P + Np * disp[:, None]
    if pl["post"]: Pn = pl["post"](Pn, Np)
    OL.set_coords(ob, Pn)
    # cor: ferro escuro azulado, ferrugem nas bordas/rebites, sal, veios bioluminescentes
    v1 = fbm(Pn, 5.0, 4, seed + 30); v2 = fbm(Pn, 40.0, 3, seed + 31)
    iron = np.array([0.040, 0.050, 0.056])
    col = iron[None, :] * (0.7 + 0.6 * v1[:, None]) * (0.85 + 0.3 * v2[:, None])
    rust_m = np.clip(smoothstep(0.58, 0.68, fbm(Pn, 10.0, 3, seed + 32)) +
                     0.8 * (d < 0.010) * (v2 > 0.55) + 0.7 * rv * (v1 > 0.45), 0, 1)
    col = col + (np.array([0.085, 0.040, 0.020]) * (0.8 + 0.4 * v2[:, None]) - col) * (rust_m * 0.8)[:, None]
    col = col * (1 - 0.55 * groove)[:, None] * (1 - 0.55 * lamg)[:, None]
    col = col * (1 + 0.6 * (rv > 0.5))[:, None]
    ring_dark = np.exp(-((d - pl["inset"]) / 0.010) ** 2) * (1 - rv) * 0.0
    salt = smoothstep(0.80, 0.84, fbm(Pn, 12.0, 4, seed + 33))
    col = col + (np.array([0.36, 0.34, 0.30]) - col) * salt[:, None]
    emi = np.zeros((n, 3))
    if pl["veins"] > 0:
        vn = np.abs(fbm(Pn * np.array([1.0, 1.0, 0.6]), 6.0, 3, seed + 40) - 0.5)
        reg = smoothstep(0.55, 0.66, fbm(Pn, 2.5, 2, seed + 41)) * (d > 0.022) * (1 - salt)
        vein = smoothstep(0.014, 0.005, vn) * reg * pl["veins"]
        core = smoothstep(0.007, 0.002, vn) * reg * pl["veins"]
        emi = np.array([0.08, 1.0, 0.72])[None, :] * (0.9 * vein + 1.9 * core)[:, None]
        col = col + (np.array([0.02, 0.10, 0.08]) - col) * np.clip(vein, 0, 1)[:, None]
    OL.color_attr(ob, "cor", np.clip(col, 0, 1)); OL.color_attr(ob, "emi", emi)
    # espessura (borda dobrada para dentro)
    sm = ob.modifiers.new("Solid", "SOLIDIFY"); sm.thickness = pl["thick"]; sm.offset = -1.0
    sm.use_rim = True; sm.use_even_offset = False
    OL.apply_first(ob, sm)
    print("placa", pl["name"], n, "verts", "%.0fs" % (time.time() - t0), flush=True)
    return ob


plates = [build_plate(pl) for pl in PLATES]
body.data.attributes.remove(body.data.attributes["oid"])
for ob in plates:
    if "oid" in ob.data.attributes: ob.data.attributes.remove(ob.data.attributes["oid"])
arm.name = "Odrane"
bpy.ops.wm.save_as_mainfile(filepath=OUT + "o_body.blend")
json.dump({"bones": {b.name: [list(b.head_local), list(b.tail_local)] for b in arm.data.bones}},
          open(OUT + "bones.json", "w"))
print("OK o_body %.0fs" % (time.time() - t0))
