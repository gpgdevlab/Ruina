"""Animações do Ollo dragão-azul (15 fps). idle, anda, festeja, susto, volta + salta, agarra, solta (Interrogatório do Cássio)."""
import sys, os, math; N = r"C:\home\claude\v4\novos"; sys.path.insert(0, N)
import bpy
from mathutils import Vector as V, Matrix
bpy.ops.wm.open_mainfile(filepath=os.path.join(N, "ollo2.blend")); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
PB = arm.pose.bones; T = Matrix.Translation; Z0 = .065
for b in PB: b.rotation_mode = "QUATERNION"
def gira(c, ax, g): return T(c) @ Matrix.Rotation(math.radians(g), 4, ax) @ T(-c)
def piv(n): return arm.data.bones[n].head_local.copy()
def por(n, X, f):
    R0 = arm.data.bones[n].matrix_local; pb = PB[n]; pb.location, pb.rotation_quaternion, pb.scale = (R0.inverted() @ X @ R0).decompose()
    for d in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(d, frame=f, group=n)
def quadro(f, dy=0, dz=0, inc=0, vira=0, cab=(0, 0), cau=(0, 0), leq=None, achata=1.0, rola=0):
    """inc > 0 levanta o nariz; leq: [(abre_para_cima, para_frente)] por par (graus)"""
    C = V((0, 0, Z0)); X = T(V((0, -dy, dz))) @ gira(C, "Z", vira) @ gira(C, "X", -inc) @ gira(C, "Y", rola) @ T(C) @ Matrix.Diagonal((1, 1, achata, 1)) @ T(-C); por("o_corpo", X, f)
    por("o_cab", X @ gira(piv("o_cab"), "X", -cab[0]) @ gira(piv("o_cab"), "Z", cab[1]), f)
    por("o_cauda", X @ gira(piv("o_cauda"), "X", cau[0]) @ gira(piv("o_cauda"), "Z", cau[1]), f)
    for s, sx in (("l", 1), ("r", -1)):
        for i in range(3):
            up, fr = (leq or [(0, 0)] * 3)[i]; p = piv("o_f%s%d" % (s, i))
            por("o_f%s%d" % (s, i), X @ gira(p, "Z", -sx * fr) @ gira(p, "Y", -sx * up), f)
def mistura(a, b, q): return [(x[0] + (y[0] - x[0]) * q, x[1] + (y[1] - x[1]) * q) for x, y in zip(a, b)]
ACOES = {"idle": 16, "anda": 10, "festeja": 16, "susto": 6, "volta": 7, "salta": 7, "agarra": 8, "solta": 6, "ferroa": 6}
LQ0 = [(0, 0)] * 3; ENCOLHE = [(-22, -35)] * 3; VOO = [(18, -48), (14, -40), (10, -30)]; ABRACO = [(10, 62), (4, 48), (-4, 30)]
def ginga(x): return math.sin(x) * (1 - .35 * math.cos(2 * x))      # sobe devagar e desce solto
def asa(w, amp=34, base=14, fr=-8, atraso=.75):   # os leques batem como asas, em onda do par da frente para o de trás
    return [(base + amp * ginga(w - i * atraso), fr + 10 * math.cos(w - i * atraso)) for i in range(3)]
for nome, n in ACOES.items():
    act = bpy.data.actions.new(nome); arm.animation_data_create(); arm.animation_data.action = act; act.use_fake_user = True
    for f in (1, 2 * n - 1): PB["pelvis"].keyframe_insert("location", frame=f)
    for q in range(n):
        f = 2 * q + 1; w = 2 * math.pi * q / n; e = q / max(1, n - 1); e2 = e * e * (3 - 2 * e)
        if nome == "idle":       # flutua: sobe quando bate as asas para baixo
            # ginga: o corpo faz um S (cabeça e rabo para lados opostos), balança de lado e bate as asas sem pressa
            quadro(f, dz=.024 * math.sin(w + math.pi / 2), inc=8 + 6 * math.sin(w + .8), vira=10 * math.sin(w), rola=14 * math.sin(w + .5),
                   cab=(8 + 6 * math.sin(w + 1.4), -16 * math.sin(w + .9)), cau=(14 * math.sin(2 * w + 2), 24 * math.sin(w + 2.2)), leq=asa(2 * w, 30, 16, -6))
        elif nome == "anda":     # voa para a frente: nariz baixo, bate mais rápido
            quadro(f, dz=.018 * math.sin(2 * w), inc=-6 + 5 * math.sin(2 * w + 1), vira=8 * math.sin(w), rola=18 * math.sin(w + .4),
                   cab=(10, -12 * math.sin(w + .8)), cau=(14 * math.sin(2 * w + 1), 28 * math.sin(w + 2.0)), leq=asa(2 * w, 40, 10, -22))
        elif nome == "festeja":  # comemora
            # comemora no balanço: sobe e desce em onda, leques bem abertos, rebola e abana o rabo (sem dar volta inteira)
            quadro(f, dz=.045 + .040 * math.sin(2 * w), inc=14 + 10 * math.sin(2 * w + 1.2), vira=12 * math.sin(w), rola=26 * math.sin(w + .6),
                   cab=(16 + 8 * math.sin(2 * w + 1.8), -18 * math.sin(w + 1.0)), cau=(-8 + 12 * math.sin(2 * w + 2.4), 32 * math.sin(w + 2.4)), leq=asa(4 * w, 30, 34, -10), achata=1 + .06 * math.sin(2 * w))
        elif nome in ("susto", "volta"):   # encolhe e cai um pouco: leques colados, rabo dobrado
            k = e2 if nome == "susto" else 1 - e2; tr = (.004 if q % 2 else -.004) * (nome == "susto" and q > 2)
            quadro(f, dy=tr, dz=-.04 * k, cab=(-28 * k, 0), cau=(30 * k, 0), leq=mistura(asa(w), ENCOLHE, k), achata=1 - .18 * k)
        elif nome == "salta":    # dispara para o rival: corpo esticado, leques para trás
            quadro(f, inc=4, cab=(8, 0), cau=(-6 + 8 * math.sin(2 * w), 0), leq=[(a + 12 * math.sin(2 * w + i), b) for i, (a, b) in enumerate(VOO)], achata=1.05)
        elif nome == "ferroa":   # dá o bote: encolhe, estica o corpo para a frente e chicoteia o rabo; leques jogados para a frente
            k = [0, -.6, 1, 1, .6, .2][q]
            quadro(f, dy=.05 * max(0, k), dz=-.02 * max(0, k), inc=-18 * max(0, k) + 10 * min(0, k), cab=(-14 * max(0, k), 0), cau=(40 * max(0, k) - 20 * min(0, k), 18 * math.sin(q * 2.1)),
                   leq=[(20 - 30 * max(0, k), -30 + 80 * max(0, k)) for _ in range(3)], achata=1 - .12 * min(0, k))
        elif nome == "agarra":   # grudado no rosto do rival: de pé, barriga para a frente, leques abraçando
            quadro(f, dy=-.02, dz=.17, inc=78, cab=(18 + 6 * math.sin(w), 8 * math.sin(w)), cau=(-20 + 10 * math.sin(w * 2), 0), leq=[(a + 8 * math.sin(w * 2 + i), b + 6 * math.sin(w * 2 + i)) for i, (a, b) in enumerate(ABRACO)])
        elif nome == "solta":    # descola, vira e volta a voar
            quadro(f, dy=-.02 * (1 - e2), dz=.17 * (1 - e2), inc=78 - 70 * e2, cab=(18 - 8 * e2, 0), cau=(-20 + 14 * e2, 0), leq=mistura(ABRACO, asa(w), e2))
    for kk in list(act.keys()): del act[kk]
    act["chao"] = "livre"
    if nome in ("idle", "anda", "festeja", "salta", "agarra"): act["loop"] = True
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(N, "ollo2_final.blend"), compress=True); print("ANIM OK", list(ACOES))
