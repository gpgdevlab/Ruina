"""Confere se roupa, cabelo e olhos se comportam como deveriam, em todos os quadros. uso: python natural.py <modelo simulado.blend> [ações]
FURA   área do pano cortada pelo corpo (1 pixel do sprite = 2,5 cm²; abaixo de 12 cm² não aparece)
VOLUME parado, o alto do pano (perto de onde ele é preso) tem que encostar no corpo: vão maior que 4 cm parece armação de saia
SOBE   parado, pano pesado não pode subir: cada linha fica abaixo da anterior
TREME  parado, quanto um ponto anda de um quadro para o outro (pulo grande pisca no sprite)
OLHO   quanto o olho salta para fora do rosto e quantos pixels ele ocupa no sprite (63 px por metro)"""
import bpy, sys, json, re
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
bpy.ops.wm.open_mainfile(filepath=sys.argv[1]); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); sc = bpy.context.scene; so = sys.argv[2].split(",") if len(sys.argv) > 2 and sys.argv[2] else None
MS = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm]; MACIO = [o for o in MS if o.get("solto") and not any(k in o.name for k in ("cabelo", "topete", "franja", "tranca", "mecha", "crina"))]
PANOS = [p for p in json.loads(arm.get("panos", "[]")) if p.get("tipo") != "fio"]; FIO = {p["nome"] for p in json.loads(arm.get("panos", "[]")) if p.get("tipo") == "fio"}; MACIO = [o for o in MACIO if o.name not in FIO]
ROSTO = ("olho", "iris", "cilio", "sobrancelha", "boca", "palpebra", "sombra", "pupila"); DURO = [o for o in MS if not o.get("solto") and not o.name.startswith(ROSTO)]
arm.animation_data_create()
def pts(o, ev): m = o.evaluated_get(ev).data; a = np.zeros(len(m.vertices) * 3, np.float32); m.vertices.foreach_get("co", a); return a.reshape(-1, 3)
def linha(o):
    """linha do pano a que cada vértice pertence (0 = costurada no corpo)"""
    r = np.zeros(len(o.data.vertices)); gi = {}
    for g in o.vertex_groups:
        m = re.search(r"_(\d+)_\d+$", g.name); gi[g.index] = int(m[1]) if m and g.name.startswith("pano") else 0
    for v in o.data.vertices: s = sum(g.weight for g in v.groups) or 1; r[v.index] = sum(gi[g.group] * g.weight for g in v.groups) / s
    return r
F = {o.name: [tuple(p.vertices) for p in o.data.polygons] for o in MS}; LI = {o.name: linha(o) for o in MACIO}; SOLTA = {n: [f for f in F[n] if r[list(f)].min() > 1.6] for n, r in LI.items()}
def quadro(k): sc.frame_set(k); return bpy.context.evaluated_depsgraph_get()
def usa(a): ac = bpy.data.actions[a]; arm.animation_data.action = ac; arm.animation_data.action_slot = ac.slots[0]; return int(ac.frame_range[1] + 1) // 2
RUIM = 0
for a in sorted(x.name for x in bpy.data.actions if not x.name.startswith("_") and (so is None or x.name in so)):
    pior = {}; cruz = {}
    for k in range(usa(a)):
        ev = quadro(1 + 2 * k); P, FF, DO = [], [], []; n = 0
        if abs(arm.pose.bones["spine_01"].matrix.to_scale().length / 1.7320508 - 1) > .08: continue      # corpo achatado de propósito (virando sombra): não há o que medir
        for o in DURO: q = pts(o, ev); P.append(q); FF += [tuple(i + n for i in f) for f in F[o.name]]; DO += [o.name] * len(F[o.name]); n += len(q)
        T = BVHTree.FromPolygons(np.vstack(P).tolist(), FF); AR = {}
        for o in MACIO:
            if not SOLTA[o.name]: continue
            q = pts(o, ev); L = SOLTA[o.name]; a_ = lambda i: np.linalg.norm(np.cross(q[L[i][1]] - q[L[i][0]], q[L[i][2]] - q[L[i][0]])); B = BVHTree.FromPolygons(q.tolist(), L); ov = B.overlap(T); ar = sum(a_(i) for i in {x for x, _ in ov}) * 1e4 / 2      # as duas faces da folha contam: metade
            if ar > pior.get(o.name, (0,))[0]: c = {}; [c.__setitem__(DO[z], c.get(DO[z], 0) + 1) for _, z in ov]; pior[o.name] = (ar, k, max(c, key=c.get))
            for n2, B2 in AR.items():      # pano atravessando pano
                x = sum(a_(i) for i in {x for x, _ in B.overlap(B2)}) * 1e4 / 2; c = tuple(sorted((o.name, n2)))
                if x > cruz.get(c, (0,))[0]: cruz[c] = (x, k)
            AR[o.name] = B
    r = ["%s %.0f cm² no quadro %d (%s)" % (n, *v) for n, v in pior.items() if v[0] > 12]; RUIM += len(r); print("FURA %-12s %s" % (a, "; ".join(r) or "ok"), flush=True); c = ["%s x %s %.0f cm² no quadro %d" % (*x, *v) for x, v in sorted(cruz.items(), key=lambda z: -z[1][0]) if v[0] > 30]
    if c: print("CRUZA %-11s %s" % (a, "; ".join(c[:5])), flush=True)
if (so is None or "idle" in so) and "idle" in bpy.data.actions:
    n = usa("idle"); ant = {}; vao, sobe, treme = {}, {}, {}
    for k in range(n):
        ev = quadro(1 + 2 * k); P, FF = [], []; m = 0
        for o in DURO: q = pts(o, ev); P.append(q); FF += [tuple(i + m for i in f) for f in F[o.name]]; m += len(q)
        T = BVHTree.FromPolygons(np.vstack(P).tolist(), FF)
        for o in MACIO:
            q = pts(o, ev); r = LI[o.name]; mx = r.max(); alto = np.where((r > .5) & (r < mx * .3))[0][::7]
            if len(alto): vao[o.name] = max(vao.get(o.name, 0), float(np.percentile([T.find_nearest(Vector(q[i]))[3] for i in alto], 80)))
            if o.name in ant: treme[o.name] = max(treme.get(o.name, 0), float(np.linalg.norm(q - ant[o.name], axis=1).max()))
            ant[o.name] = q
        for p in PANOS:
            Z = np.array([[arm.pose.bones["pano_%s_%d_%d" % (p["nome"], j, i)].matrix.translation.z for i in range(p["nc"])] for j in range(p["nl"])]); sobe[p["nome"]] = max(sobe.get(p["nome"], 0), float(np.diff(Z, axis=0).max()))
    for t, d, lim in (("VOLUME", vao, .04), ("SOBE", sobe, .012), ("TREME", treme, .07)):
        for x, v in d.items(): RUIM += v > lim; print("%-6s %-14s %.1f cm%s" % (t, x, v * 100, "  <-- olhar" if v > lim else ""))
    ev = quadro(1); cara = [o for o in DURO if o.name in ("cabeca", "Corpo", "rosto", "cabeca_pele")]
    if cara:
        P, FF = [], []; m = 0
        for o in cara: q = pts(o, ev); P.append(q); FF += [tuple(i + m for i in f) for f in F[o.name]]; m += len(q)
        T = BVHTree.FromPolygons(np.vstack(P).tolist(), FF); hd = arm.pose.bones["head"].matrix.to_3x3() @ arm.data.bones["head"].matrix_local.to_3x3().inverted(); frente = hd @ Vector((0, -1, 0)); lado = hd @ Vector((1, 0, 0)); cima = hd @ Vector((0, 0, 1))
        for o in MS:
            if o.name.startswith(("olho", "iris")):
                q = pts(o, ev); s = max((Vector(p) - c).dot(nn) for p in q[::3] for c, nn, _, _ in [T.find_nearest(Vector(p))]); w = np.ptp(q @ np.array(lado)) * 63; hh = np.ptp(q @ np.array(cima)) * 63; RUIM += s > .010; print("OLHO   %-14s salta %.1f mm, %.1f x %.1f px%s" % (o.name, s * 1000, w, hh, "  <-- saltado" if s > .010 else ""))
print("NATURAL: %d ponto(s) para olhar" % RUIM)
