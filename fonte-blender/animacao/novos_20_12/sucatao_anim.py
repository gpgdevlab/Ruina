"""Cabeça gigante de sucata com a mandíbula solta: separa o modelo aprovado em pedaços (um osso cada) e faz a ação
"bocarra" (19 quadros a 15 fps): o lixo se junta 0-4, abre a boca 5-7 (aviso), avança 8, FECHA 9, segura 10-11, desaba 12-18."""
import sys, os, math; N = r"C:\home\claude\v4\novos"; sys.path.insert(0, N)
import bpy, numpy as np
from mathutils import Vector, Quaternion, Matrix
from varko_armas import ossos
bpy.ops.wm.open_mainfile(filepath=os.path.join(N, "sucatao.blend"))
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]; rng = np.random.default_rng(5)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
QUEIXO = {"mandibula", "lingua"}; ENT = {"pescoco", "base"}; ped = []      # (osso, centro, tipo)
def comps(me):
    pai = list(range(len(me.vertices)))
    def r(i):
        while pai[i] != i: pai[i] = pai[pai[i]]; i = pai[i]
        return i
    for e in me.edges: pai[r(e.vertices[0])] = r(e.vertices[1])
    d = {}
    for i in range(len(pai)): d.setdefault(r(i), []).append(i)
    return list(d.values())
for o in [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.parent == arm]:
    co = np.array([v.co for v in o.data.vertices]); o.vertex_groups.clear(); cs = comps(o.data); nome = o.name
    if nome in ENT: gr = [(ids, "ent") for ids in cs]
    elif nome in QUEIXO: gr = [(range(len(co)), "queixo")]
    elif nome == "presas":
        n = len(co); a = [i for c in cs for i in c if min(c) < 120]; b = [i for c in cs for i in c if min(c) >= 120]; gr = [(a, "cab"), (b, "queixo")]
    elif nome == "juba": gr = [([i for c in cs[k::6] for i in c], "cab") for k in range(6)]
    else: gr = [(range(len(co)), "cab")]
    for j, (ids, tp) in enumerate(gr):
        b = "s_%s_%d" % (nome, j); ids = [int(i) for i in ids]; g = o.vertex_groups.new(name=b); g.add(ids, 1.0, "REPLACE"); ped.append((b, co[ids].mean(0), tp))
ossos(arm, [(b, tuple(c), (c[0], c[1], c[2] + .1), None) for b, c, _ in ped])
H = Vector((0, -.05, 1.35)); J = H + Vector((0, .10, -.26))
def lerp(t, g):
    if g <= t[0][0]: return t[0][1]
    for (a, x), (b, y) in zip(t, t[1:]):
        if a <= g <= b: k = (g - a) / (b - a); return tuple(p + (q - p) * k for p, q in zip(x, y))
    return t[-1][1]
#        g: (frente, cima, inclinação (+ = focinho desce), fecha a boca em graus, escala)
CAB = [(0, (-.35, -1.15, 25, 30, .55)), (1, (-.30, -.95, 22, 34, .65)), (2, (-.22, -.50, 12, 38, .85)), (3, (-.12, -.12, 0, 38, 1.0)), (4, (-.08, .04, -6, 30, 1.0)), (5, (-.16, .10, -14, 4, 1.0)),
       (6, (-.24, .14, -19, -10, 1.0)), (7, (-.27, .13, -20, -14, 1.0)), (8, (.16, -.02, -4, -10, 1.0)), (9, (.60, -.34, 12, 43, 1.0)), (10, (.64, -.38, 15, 41, 1.0)), (11, (.62, -.36, 13, 43, 1.0)), (12, (.56, -.38, 14, 34, 1.0)), (18, (.50, -.45, 22, 20, 1.0))]
act = bpy.data.actions.new("bocarra"); arm.animation_data_create(); arm.animation_data.action = act
PB = arm.pose.bones; NQ = 19
rd = {b: rng.uniform(0, 1, 6) for b, *_ in ped}
pel = PB["pelvis"]; pel.keyframe_insert("location", frame=1); pel.keyframe_insert("location", frame=2 * NQ - 1)
for q in range(NQ):
    f = 2 * q + 1; df, du, inc, fe, esc = lerp(CAB, q)
    M = Matrix.Translation(H + Vector((0, -df, du))) @ Matrix.Rotation(math.radians(inc), 4, "X") @ Matrix.Scale(esc, 4) @ Matrix.Translation(-H)
    MQ = M @ Matrix.Translation(J) @ Matrix.Rotation(math.radians(-fe), 4, "X") @ Matrix.Translation(-J)
    for b, c, tp in ped:
        r = rd[b]; c = Vector(c); g = -(r[0] * .5)
        if tp == "ent":
            # pescoço: monta de baixo para cima e acompanha a cabeça conforme a altura
            k = min(1.0, max(0.0, (q - 2.6 * c.z / 1.2 + 1.0 + g) / 1.2)); w = max(0.0, min(1.0, (c.z - .10) / 1.0)) ** 1.4
            alvo = c + Vector((0, -df * w, du * w * .8)); chao = Vector((c.x + (r[1] - .5) * .3, c.y + (r[2] - .5) * 1.3, .07))
            p = chao.lerp(alvo, k) + Vector((0, 0, math.sin(math.pi * k) * .22)); s = .55 + .45 * k if q or k else .5
            p.z = max(.10 + .10 * r[5], p.z); R = Quaternion(Vector((r[1] - .5, r[2] - .5, r[3] - .5)), (1 - k) * 4.0)
        else:
            A = M if tp == "cab" else MQ; k = min(1.0, max(0.0, (q + .6 - r[0] * 1.2) / 2.6)); p = A @ c; R = A.to_quaternion(); s = esc
            if k < 1: p = p + Vector(((r[1] - .5) * .5, (r[2] - .5) * .9, (r[3] - .7) * .5)) * (1 - k); p.z = max(.12, p.z); R = Quaternion((r[1] - .5, r[2] - .5, r[4] - .5), (1 - k) * 2.5) @ R
        if q > 11:      # desaba: cada pedaço cai no seu tempo, quica e some
            t = max(0.0, (q - 11.3 - r[4] * 1.6)) / 15.0; v = Vector(((r[1] - .5) * .8, -(r[2] - .35) * 2.2, .6 + r[3] * 1.2))
            z = p.z + v.z * t - 7.5 * t * t; p = Vector((p.x + v.x * t, p.y + v.y * t, max(.07, z))); R = Quaternion(Vector((r[5] - .5, r[1] - .5, r[2] - .5)), t * 9) @ R
            s *= max(0.0, 1 - max(0.0, q - 13.5 - r[3] * 1.5) / 3.2) * (1 - .25 * min(1, t * 5))
        R0 = arm.data.bones[b].matrix_local
        X = Matrix.Translation(p) @ R.normalized().to_matrix().to_4x4() @ Matrix.Scale(max(s, 1e-4), 4) @ Matrix.Translation(-c)
        pb = PB[b]; pb.rotation_mode = "QUATERNION"; pb.location, pb.rotation_quaternion, pb.scale = (R0.inverted() @ X @ R0).decompose()
        for d in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(d, frame=f, group=b)
for k in list(act.keys()): del act[k]
act["chao"] = "livre"; act["evento"] = {"abre": 5, "morde": 9, "desaba": 12}; act.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(N, "sucatao_final.blend"), compress=True); print("SUCATAO OK", len(ped))
