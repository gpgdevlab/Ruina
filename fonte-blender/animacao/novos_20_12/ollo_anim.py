"""Animações do Ollo, o Arquivo (15 fps): idle, anda, abre, festeja, susto, volta. Cada parte tem um osso; as pernas são resolvidas por IK."""
import sys, os, math, json; N = r"C:\home\claude\v4\novos"; sys.path.insert(0, N)
import bpy, numpy as np
from mathutils import Vector, Matrix, Quaternion
bpy.ops.wm.open_mainfile(filepath=os.path.join(N, "ollo.blend")); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
J = json.load(open(os.path.join(N, "ollo_pontos.json"))); H = Vector(J["h"]); GV = [Vector(v) for v in J["gav"]]; C = Vector((0, .08, .95)); B = Vector(J["b"])
PE = [(-.30, -.16), (-.12, .15), (.20, -.15), (.36, .14)]; Q0 = [Vector((x * .5, y * .35 + .03, .62)) for y, x in PE]; KN = [Vector((x * 1.3, y * .9, .46)) for y, x in PE]; FT = [Vector((x * 1.3, y * 1.12, .02)) for y, x in PE]
T = Matrix.Translation; PB = arm.pose.bones
for b in PB: b.rotation_mode = "QUATERNION"
def gira(c, ax, g): return T(c) @ Matrix.Rotation(math.radians(g), 4, ax) @ T(-c)
def liga(a0, b0, a1, b1): return T(a1) @ (b0 - a0).rotation_difference(b1 - a1).to_matrix().to_4x4() @ T(-a0)
def por(n, X, f):
    R0 = arm.data.bones[n].matrix_local; pb = PB[n]; pb.location, pb.rotation_quaternion, pb.scale = (R0.inverted() @ X @ R0).decompose()
    for d in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(d, frame=f, group=n)
def quadro(f, dy=0, dz=0, inc=0, olho=(0, 0, 0), encolhe=0, pisca=0, olha=(0, 0), gav=(0,) * 6, tent=0, fase=0, pes=None, ficha=0):
    """dy/dz: corpo para a frente (-y) e para cima; inc: inclina para a frente; olho: (frente, cima, giro); encolhe: 0 fora, 1 dentro da concha"""
    X = T(Vector((0, -dy, dz))) @ gira(Vector((0, .06, .64)), "X", inc); por("o_corpo", X, f)
    E = X @ T(Vector((0, -olho[0] + .19 * encolhe, olho[1] - .17 * encolhe))) @ gira(H - Vector((0, 0, .15)), "X", olho[2]) @ T(H) @ Matrix.Scale(1 - .35 * encolhe, 4) @ T(-H)
    por("o_olho", E, f); por("o_pup", E @ T(Vector((0, -olha[0] * .03, olha[1] * .03))), f)
    por("o_palp", E @ T(H) @ T(Vector((0, 0, -.052 * pisca))) @ Matrix.Diagonal((1, 1, 1 + .55 * pisca, 1)) @ T(-H), f)
    for i in range(6):
        d = GV[i] - C; d.x = 0; d.normalize(); tr = Vector((-.07 * gav[i], 0, 0)) + d * (.17 * gav[i]); por("o_g%d" % i, X @ T(tr), f)
    for i in range(4):
        s = math.sin(fase + i * 1.4); por("o_tent%d" % i, X @ gira(B + Vector((0, -.05, 0)), "X", s * (6 + 14 * tent) - 26 * tent) @ T(Vector((0, .16 * encolhe, .05 * encolhe))), f)
    por("o_ficha", X @ T(Vector((0, .26 * encolhe, .03 * encolhe + .02 * math.sin(fase) + ficha))) , f)
    for i in range(4):
        a = X @ Q0[i]; c = FT[i] + (pes[i] if pes else Vector((0, 0, 0))); l1, l2 = (KN[i] - Q0[i]).length, (FT[i] - KN[i]).length; v = c - a; d = min(v.length, l1 + l2 - .002); u = v.normalized()
        x = (l1 * l1 - l2 * l2 + d * d) / (2 * d); y = math.sqrt(max(0, l1 * l1 - x * x)); po = Vector((KN[i].x * 1.2, KN[i].y * 1.4, .35)); po = (po - u * po.dot(u)).normalized(); kn = a + u * x + po * y
        por("o_a%d" % i, liga(Q0[i], KN[i], a, kn), f); por("o_b%d" % i, liga(KN[i], FT[i], kn, a + u * d), f)
def lerp(t, g):
    if g <= t[0][0]: return t[0][1]
    for (a, x), (b, y) in zip(t, t[1:]):
        if a <= g <= b: q = (g - a) / (b - a); q = q * q * (3 - 2 * q); return tuple(p + (r - p) * q for p, r in zip(x, y))
    return t[-1][1]
V = Vector; ACOES = {"idle": 17, "anda": 9, "abre": 12, "festeja": 17, "susto": 6, "volta": 7}
for nome, n in ACOES.items():
    act = bpy.data.actions.new(nome); arm.animation_data_create(); arm.animation_data.action = act; act.use_fake_user = True
    for f in (1, 2 * n - 1): PB["pelvis"].keyframe_insert("location", frame=f)
    for q in range(n):
        f = 2 * q + 1; w = 2 * math.pi * q / (n - 1)
        if nome == "idle":
            quadro(f, dz=.012 * math.sin(w), olho=(.012 * math.sin(w + 1), .018 * math.sin(w + .6), 4 * math.sin(w)), pisca={9: .7, 10: 1, 11: .6}.get(q, 0), olha=(-.6 if 3 <= q <= 6 else .4, .3 if q > 11 else 0), gav=(0, .06 + .05 * math.sin(w), 0, 0, .05 - .05 * math.sin(w), 0), fase=w)
        elif nome == "anda":
            ps = []
            for i in range(4):
                p = (q / (n - 1) + (0, .5, .5, 0)[i]) % 1; ps.append(V((0, -(.10 - .20 * (p / .6)), 0)) if p < .6 else V((0, .10 - .20 * (p - .6) / .4, .09 * math.sin(math.pi * (p - .6) / .4))))
            quadro(f, dy=.02, dz=-.02 + .022 * abs(math.sin(w)), inc=4 + 3 * math.sin(2 * w), olho=(.03, .012 * math.sin(2 * w + 1), -4 * math.sin(2 * w)), olha=(.8, 0), gav=(0, .05, 0, .03 + .03 * math.sin(2 * w), .05, 0), tent=.25, fase=w, pes=ps)
        elif nome == "abre":      # agacha, escancara as gavetas (o rival entra) e fecha tudo de uma vez
            dz, inc, g, sh, pi = lerp([(0, (0, 0, .05, 0, 0)), (2, (-.13, -8, .0, 0, .6)), (3, (-.10, -6, .4, 0, 0)), (4, (.06, 8, 1.35, 0, 0)), (6, (.05, 7, 1.35, 1, 0)), (7, (.0, 3, 1.2, 1, 0)), (8, (-.07, -3, 0, 0, 1)), (9, (-.03, 0, .1, 0, .5)), (11, (0, 0, .05, 0, 0))], q)
            j = sh * (1 if q % 2 else -1); quadro(f, dy=.02 * j, dz=dz, inc=inc, olho=(.03 * (g > .8), .04 * (g > .8), -6 * (g > .8)), pisca=pi, olha=(1, .5 if q > 3 else 0), gav=(g * .7, g, g * .55, g * .8, g, g * .6), tent=min(1, g), fase=q * 1.3)
        elif nome == "festeja":
            s = abs(math.sin(w)); quadro(f, dz=.09 * s - .05 * (1 - s), inc=5 * math.sin(w), olho=(0, .03 * s, 9 * math.sin(w)), pisca=.8 if s < .3 else 0, olha=(0, .6), gav=[max(0, math.sin(w * 2 + i * 1.05)) * 1.0 for i in range(6)], tent=.8 * s, fase=2 * w,
                              pes=[V((0, 0, .07 * max(0, s - .45) / .55))] * 4, ficha=.10 * s)
        else:                     # susto: entra na concha e o banquinho abre as pernas; volta é o contrário
            e = min(1, q / 3) if nome == "susto" else 1 - min(1, max(0, q - 1) / 4); e = e * e * (3 - 2 * e); ab = [V((FT[i].x * .5 * e, FT[i].y * .45 * e, 0)) for i in range(4)]
            tr = (.012 if q % 2 else -.012) if nome == "susto" and q > 2 else 0
            quadro(f, dy=tr, dz=-.26 * e, inc=-6 * e, encolhe=e, pisca=e, gav=(0,) * 6, tent=0, fase=q, pes=ab)
    for kk in list(act.keys()): del act[kk]
    act["chao"] = "livre"
    if nome in ("idle", "anda", "festeja"): act["loop"] = True
open(os.path.join(N, "logs", "acoes_ollo.txt"), "w").write(" ".join(ACOES)); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(N, "ollo_final.blend"), compress=True); print("OLLO ANIMA OK")
