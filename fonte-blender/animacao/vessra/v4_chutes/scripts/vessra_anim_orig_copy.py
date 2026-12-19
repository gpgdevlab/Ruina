"""VESSRA — todas as animações (23 ações) para os sprites pixel (derivado de thallow_anim.py).

uso: /home/ruina/bvenv/bin/python vessra_anim.py [-- --only a,b]
Abre out/vessra/v_geo.blend, acrescenta a ADAGA CURVA DE OSSO (osso "adaga" filho de hand_r, sempre visível), cria as
actions com poses-chave + IK (vessra_posekit.py) e grava out/vessra/v_anim.blend. As poses-chave são as da base do
Thallow, escaladas para a altura dela (SC) e com idle/especial/intro/victory e golpes próprios.
Especial = REDEMOINHO DE AREIA: finca a adaga no chão à frente; evento {"lancar": N} no quadro em que a adaga entra.
"""
import sys, os, math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, "/home/ruina/work/scripts")
NO_MAIN = True
import vessra_posekit as K
from vessra_posekit import add, mix, make_action

OUT = os.environ.get("VESSRA_OUT", "/home/ruina/work/out/vessra/")   # (17/12) pasta alternativa para testes
YS = "/home/ruina/work/out/ysolde/anim.blend"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = []
if "--only" in ARGS: ONLY = ARGS[ARGS.index("--only") + 1].split(",")

bpy.ops.wm.open_mainfile(filepath=OUT + "v_geo.blend")
arm = bpy.data.objects["Vessra"]
HS = 1.69 / 1.735
def SC(P):
    P = dict(P)
    for k in ("pel", "fr", "fl", "hr", "hl"): P[k] = tuple(c * HS for c in P[k])
    return P

sc = bpy.context.scene


# ============================================================== adaga do victory (osso extra + malha)
def build_dagger():
    B = arm.data.bones
    hh = B["hand_r"].head_local; mid = B["middle_01_r"].head_local
    idx = B["index_01_r"].head_local; pk = B["pinky_01_r"].head_local
    fing = (mid - hh).normalized(); acr = (idx - pk).normalized()
    nrm = fing.cross(acr).normalized()
    palm = hh + (mid - hh) * 0.75 + nrm * 0.0
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones.new("adaga")
    eb.head = palm; eb.tail = palm + nrm * 0.05; eb.roll = 0
    eb.parent = arm.data.edit_bones["hand_r"]
    bpy.ops.object.mode_set(mode="OBJECT")
    # malha: lâmina em folha levemente curva, guarda em crescente, cabo com tiras, pomo em anel
    ax = acr   # a adaga atravessa o punho (sai do lado do polegar)
    side = fing
    V, F = [], []
    def ring(c, a, b, ra, rb, n=8):
        base = len(V)
        for k in range(n):
            q = 2 * math.pi * k / n
            V.append(tuple(c + a * math.cos(q) * ra + b * math.sin(q) * rb))
        return base
    def loft(rings, n=8, cap=True):
        for i in range(len(rings) - 1):
            a0, b0 = rings[i], rings[i + 1]
            for k in range(n):
                k2 = (k + 1) % n
                F.append((a0 + k, a0 + k2, b0 + k2, b0 + k))
        if cap:
            F.append(tuple(rings[0] + k for k in range(n))[::-1]); F.append(tuple(rings[-1] + k for k in range(n)))
    th = nrm
    # lâmina (para o lado do polegar)
    rings = []
    for i in range(12):
        t = i / 11
        wdt = 0.017 * (1.0 + 0.45 * math.sin(math.pi * min(1, t * 1.2))) * (1 - t ** 2.0) + 0.0008
        c = palm + ax * (0.025 + 0.17 * t) + side * (0.055 * t * t)
        rings.append(ring(c, side, th, wdt, 0.0040 * (1 - 0.7 * t) + 0.0005, 8))
    loft(rings)
    # guarda
    rings = []
    for i in range(7):
        t = i / 6 - 0.5
        c = palm + ax * (0.022 - 0.012 * abs(t) * abs(t) * 4) + side * (t * 0.07)
        rings.append(ring(c, ax, th, 0.004, 0.005, 6))
    loft(rings, 6)
    # cabo
    rings = []
    for i in range(6):
        t = i / 5
        c = palm + ax * (0.02 - 0.10 * t)
        rings.append(ring(c, side, th, 0.0085, 0.0075, 8))
    loft(rings)
    # pomo em anel
    c0 = palm - ax * 0.095
    rings = []
    for i in range(13):
        q = 2 * math.pi * i / 12
        c = c0 - ax * 0.014 + (ax * math.cos(q) + side * math.sin(q)) * 0.014
        rings.append(ring(c, ax * math.cos(q) + side * math.sin(q), th, 0.0035, 0.0035, 6))
    loft(rings, 6, cap=False)
    me = bpy.data.meshes.new("Vessra_Adaga"); me.from_pydata(V, [], F); me.update()
    ob = bpy.data.objects.new("Vessra_Adaga", me); sc.collection.objects.link(ob)
    for p in me.polygons: p.use_smooth = True
    mo = bpy.data.materials.get("vessra_osso") or bpy.data.materials["vessra_couro"].copy()
    mo.name = "vessra_osso"
    me.materials.append(mo)
    me.materials.append(bpy.data.materials["vessra_couro"])
    nb = 12 * 8 + 7 * 6
    for p in me.polygons:
        vi = list(p.vertices)
        p.material_index = 1 if min(vi) >= nb and min(vi) < nb + 6 * 8 else 0
    col = np.zeros((len(V), 4), np.float32); col[:] = (0.62, 0.55, 0.42, 1)
    col[nb:nb + 48] = (0.20, 0.095, 0.035, 1)
    at = me.color_attributes.new("alb", "FLOAT_COLOR", "POINT"); at.data.foreach_set("color", col.ravel())
    vg = ob.vertex_groups.new(name="adaga"); vg.add(list(range(len(V))), 1.0, "REPLACE")
    ob.parent = arm; md = ob.modifiers.new("Armature", "ARMATURE"); md.object = arm


if "adaga" not in arm.data.bones:
    build_dagger()

rig = K.Rig(arm)

# ============================================================== poses-base
G = {   # guarda baixa de ladino: bem agachado, peito aberto para a câmera, mão de perto (dir.) à frente com a lâmina
    "pel": (0.0, 0.0, 0.76), "pr": (28, 14, 0), "ch": (8, 12, 0), "hd": (-6, -22, 0),
    "fr": (0.30, -0.19, 0.075), "ftr": (-12, 0, 0), "kr": (1.0, -0.35, 0.1), "tor": 0.0,
    "fl": (-0.30, 0.15, 0.10), "ftl": (-30, 28, 0), "kl": (1.0, 0.35, -0.1), "tol": 28.0,
    "hr": (0.42, -0.20, 1.12), "er": (-0.1, -0.6, -0.8),
    "hl": (0.32, 0.05, 1.27), "el": (-0.3, 0.5, -0.8),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
}
CR = dict(G)   # agachado de ninja: joelho de trás no chão, joelho da frente alto
CR.update({"pel": (-0.02, 0.0, 0.43), "pr": (26, 26, 0), "ch": (10, 16, 0), "hd": (-6, -38, 0),
           "fr": (0.28, -0.21, 0.075), "ftr": (-10, 0, 0), "kr": (1.0, -0.4, 0.4), "tor": 0.0,
           "fl": (-0.30, 0.16, 0.10), "ftl": (-25, 45, 0), "kl": (1.0, 0.2, -0.6), "tol": 50.0,
           "hr": (0.42, -0.21, 0.82), "er": (-0.1, -0.6, -0.8),
           "hl": (0.30, 0.06, 0.95), "el": (-0.3, 0.5, -0.8)})
AIR = dict(G)  # no ar, encolhido
AIR.update({"pel": (0.0, 0.0, 0.96), "pr": (24, 18, 0), "ch": (8, 20, 0), "hd": (-4, -30, 0),
            "fr": (0.18, -0.20, 0.52), "ftr": (-10, 30, 0), "kr": (1, -0.2, 0.6), "tor": 0.0,
            "fl": (-0.02, 0.18, 0.50), "ftl": (-15, 40, 0), "kl": (1, 0.2, 0.6), "tol": 0.0,
            "hr": (0.40, -0.22, 1.20), "er": (-0.2, -0.6, -0.7),
            "hl": (0.34, 0.06, 1.32), "el": (-0.3, 0.5, -0.8)})


def moves():
    M = {}
    # ------------------------------------------------------ idle: respira baixo, balança de um lado ao outro (loop)
    b1 = add(G, pel=(0.02, 0.035, -0.03), pr=(4, 4, 3), ch=(-3, 5, 0), hd=(0, -4, 0),
             hr=(0.03, 0.01, -0.04), hl=(-0.02, 0.01, -0.03), wr=(0, 0, 14))
    b2 = add(G, pel=(0.0, -0.02, -0.008), pr=(-2, 0, -2), ch=(2, 1, 0), hr=(0.02, -0.01, 0.01), wr=(0, 0, -8))
    M["idle"] = [(1, G), (9, b1, "io"), (17, add(G, pel=(0, 0, -0.012)), "io"), (25, b2, "io"), (31, G, "io")]
    # ------------------------------------------------------ andar (gerado por fase; ver extra_walk)
    M["walk_fwd"] = [(1, G), (31, G)]
    M["walk_back"] = [(1, G), (31, G)]
    # ------------------------------------------------------ jab: corte rápido com o braço de longe na altura da cabeça
    ja = add(G, ch=(-6, 0, 0), hl=(-0.06, 0.02, 0.02))
    jh = add(G, pel=(0.06, 0, -0.01), pr=(8, 2, 0), ch=(26, 2, 0), hd=(-14, 2, 0))
    jh.update({"hl": (0.98, -0.04, 1.18), "el": (0.0, 0.5, -0.9), "twl": -80.0,
               "hr": (0.24, -0.24, 1.06), "fr": (0.36, -0.19, 0.075)})
    M["jab"] = [(1, G), (3, add(ja, hl=(0.0, 0.0, 0.18)), "out"), (5, mix(add(ja, hl=(0.0, 0.0, 0.18)), jh, 0.5), "lin"), (7, jh, "out3"), (10, add(jh, hl=(0.01, 0, -0.03)), "lin"), (14, mix(jh, G, 0.55), "io"), (19, G, "io")]
    # ------------------------------------------------------ cross: estocada longa (passo à frente, braço de longe todo esticado)
    ca = add(G, pel=(-0.05, 0, -0.03), pr=(-8, 4, 0), ch=(-14, 6, 0))
    ca.update({"hl": (-0.04, 0.20, 1.06), "el": (-0.6, 0.6, -0.3), "hr": (0.40, -0.22, 1.18)})
    ch_ = dict(G)
    ch_.update({"pel": (0.24, 0.0, 0.60), "pr": (40, 30, 0), "ch": (34, 24, 0), "hd": (-20, -38, 0),
                "fr": (0.54, -0.19, 0.075), "kr": (1, -0.3, 0.2), "ftr": (-8, 0, 0),
                "fl": (-0.30, 0.15, 0.10), "ftl": (-35, 30, 0), "tol": 35.0,
                "hl": (1.42, -0.04, 0.98), "el": (0.0, 0.4, -1.0), "twl": -60.0,
                "hr": (0.12, -0.30, 0.98), "er": (-0.5, -0.6, -0.4)})
    M["cross"] = [(1, G), (5, ca, "io"), (7, mix(ca, ch_, 0.5), "lin"), (9, ch_, "out3"), (12, add(ch_, hl=(0.02, 0, 0)), "lin"), (17, mix(ch_, G, 0.5), "io"), (22, mix(ch_, G, 0.85), "io"), (26, G, "io")]
    # ------------------------------------------------------ kick_front: chute rápido de bico com a perna de longe
    kc = dict(G)
    kc.update({"pel": (-0.02, 0.0, 0.84), "pr": (22, -2, 0), "ch": (10, 6, 0), "hd": (-6, -6, 0),
               "fl": (0.16, 0.10, 0.52), "ftl": (-10, 40, 0), "kl": (1, 0.1, 0.4), "tol": 0.0,
               "fr": (0.30, -0.19, 0.075), "kr": (1, -0.3, 0.0),
               "hl": (0.20, 0.16, 1.22), "hr": (0.30, -0.28, 1.12)})
    kx = dict(kc)
    kx.update({"pel": (-0.04, 0.0, 0.86), "pr": (20, -12, 0), "ch": (12, -2, 0), "hd": (-4, 6, 0),
               "fl": (1.00, 0.04, 0.92), "ftl": (0, 0, 0), "kl": (0, 0.2, 1),
               "hl": (0.08, 0.26, 1.12), "el": (-0.6, 0.5, -0.4), "hr": (0.30, -0.30, 1.22)})
    M["kick_front"] = [(1, G), (4, mix(G, kc, 0.6), "io"), (7, kc, "out"), (9, mix(kc, kx, 0.5), "lin"), (11, kx, "out3"), (15, add(kx, fl=(0.01, 0, 0)), "lin"), (19, kc, "io"), (23, mix(kc, G, 0.6), "io"), (27, G, "io")]
    # ------------------------------------------------------ kick_round: gancho alto com a perna de longe, tronco tomba para trás
    rc = dict(G)
    rc.update({"pel": (-0.03, 0.0, 0.84), "pr": (44, -6, -6), "ch": (14, 2, 0), "hd": (-14, -10, 0),
               "fl": (0.04, 0.32, 0.66), "ftl": (-10, 50, 0), "kl": (0.3, 0.7, 0.6), "tol": 0.0,
               "fr": (0.30, -0.19, 0.075), "ftr": (30, 0, 0), "kr": (1, -0.5, 0.0),
               "hl": (0.10, 0.30, 1.20), "hr": (0.36, -0.26, 1.24)})
    rx = dict(rc)
    rx.update({"pel": (-0.08, 0.0, 0.88), "pr": (48, -26, -12), "ch": (10, -6, 0), "hd": (-16, 18, 0),
               "fl": (0.86, -0.02, 1.42), "ftl": (10, 20, 0), "kl": (0.0, 0.6, 0.8),
               "hl": (-0.18, 0.34, 1.00), "el": (-0.6, 0.6, -0.2), "hr": (0.30, -0.30, 1.30)})
    rf = dict(rx)
    rf.update({"fl": (0.55, -0.24, 1.18), "pr": (52, -20, -10), "hl": (-0.10, 0.32, 1.06)})
    M["kick_round"] = [(1, G), (5, mix(G, rc, 0.6), "io"), (9, rc, "out"), (11, mix(rc, rx, 0.5), "lin"), (13, rx, "out3"), (16, add(rx, fl=(-0.03, -0.06, -0.02)), "lin"), (20, rf, "io"), (26, rc, "io"), (32, mix(rc, G, 0.7), "io"), (38, G, "io")]
    # ------------------------------------------------------ reações
    hh = add(G, pel=(-0.05, 0, 0.0), pr=(-6, -8, 0), ch=(-10, -16, 0), hd=(-6, -24, 0),
             hl=(-0.10, 0.06, 0.08), hr=(-0.14, -0.06, 0.10))
    M["hit_high"] = [(1, G), (3, hh, "out3"), (7, mix(hh, G, 0.35), "io"), (13, G, "io")]
    hl_ = add(G, pel=(-0.08, 0, -0.03), pr=(-4, 14, 0), ch=(-6, 24, 0), hd=(0, 10, 0),
              hl=(-0.12, 0.0, -0.20), hr=(-0.14, 0.02, -0.18))
    M["hit_low"] = [(1, G), (3, hl_, "out3"), (7, mix(hl_, G, 0.35), "io"), (13, G, "io")]
    bk = dict(G)    # bloqueio em X: antebraços cruzados com as lâminas na frente do rosto
    bk.update({"pel": (-0.04, 0, 0.74), "pr": (24, 16, 0), "ch": (6, 14, 0), "hd": (-6, -14, 0),
               "hl": (0.34, -0.06, 1.30), "el": (0.2, 0.6, -1.0), "twl": 40.0,
               "hr": (0.36, -0.02, 1.26), "er": (0.2, -0.6, -1.0), "twr": -30.0})
    M["block"] = [(1, mix(G, bk, 0.6), "out"), (3, add(bk, pel=(-0.012, 0, 0)), "out"), (6, bk, "io")]
    # ------------------------------------------------------ agachado
    brc = add(CR, pel=(0, 0, -0.015), ch=(0, 3, 0), hr=(0, 0, -0.012), hl=(0, 0, -0.012), wr=(0, 0, 6))
    M["crouch"] = [(1, CR), (16, brc, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(G, CR, 0.4)), (3, mix(G, CR, 0.85), "out"), (5, add(CR, pel=(0, 0, -0.02)), "out")]
    cb = dict(CR)
    cb.update({"pel": (-0.05, 0, 0.41), "ch": (6, 20, 0), "hd": (-4, -36, 0),
               "hl": (0.32, -0.05, 0.98), "el": (0.2, 0.6, -1.0), "twl": 40.0,
               "hr": (0.34, -0.01, 0.94), "er": (0.2, -0.6, -1.0), "twr": -30.0})
    M["crouch_block"] = [(1, mix(CR, cb, 0.55), "out"), (3, add(cb, pel=(-0.01, 0, 0)), "out"), (5, cb, "io")]
    cpa = add(CR, ch=(-8, 0, 0), hl=(-0.08, 0.02, 0.0))
    cph = dict(CR)
    cph.update({"pel": (0.08, 0.0, 0.42), "pr": (30, 26, 0), "ch": (28, 14, 0), "hd": (-18, -34, 0),
                "hl": (1.20, 0.00, 0.80), "el": (0.0, 0.5, -1.0), "twl": -70.0,
                "hr": (0.20, -0.24, 0.84)})
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, mix(cpa, cph, 0.5), "lin"), (7, cph, "out3"), (9, add(cph, hl=(0.02, 0, 0)), "lin"), (12, mix(cph, CR, 0.45), "io"), (15, CR, "io")]
    # rasteira: a perna de perto varre rente ao chão, bem à frente; mão de longe apoiada no chão
    sw0 = dict(CR)
    sw0.update({"pel": (-0.04, 0.0, 0.38), "pr": (10, 34, 6), "ch": (16, 30, 2), "hd": (-8, -50, 0),
                "fl": (-0.30, 0.20, 0.10), "ftl": (-15, 40, 0), "tol": 40.0, "kl": (0.9, 0.4, -0.3),
                "fr": (0.05, -0.38, 0.12), "ftr": (-30, 10, 0), "kr": (0.6, -0.8, 0.3),
                "hl": (0.42, 0.24, 0.06), "el": (-0.6, 0.7, 0.2), "fistl": 0.0, "clawl": 1.0,
                "hr": (0.40, -0.26, 0.80)})
    sw1 = dict(sw0)
    sw1.update({"pel": (0.0, 0.0, 0.36), "fr": (0.48, -0.62, 0.10), "ftr": (-50, 20, -20), "kr": (0.3, -1.0, 0.5)})
    sw2 = dict(sw0)
    sw2.update({"pel": (0.06, 0.0, 0.31), "pr": (14, 36, 8), "ch": (12, 34, 4), "hd": (-6, -54, 0),
                "fr": (1.30, -0.26, 0.095), "ftr": (-20, 40, -25), "kr": (0.0, -0.3, 1.0),
                "fl": (-0.30, 0.20, 0.10), "kl": (0.9, 0.5, -0.2),
                "hl": (0.46, 0.24, 0.06), "hr": (0.50, -0.30, 0.70)})
    sw3 = add(sw2, fr=(-0.02, 0.16, 0.0), ftr=(12, 0, 0))
    M["crouch_kick"] = [(1, CR), (3, sw0, "out"), (5, sw1, "in"), (7, mix(sw1, sw2, 0.5), "lin"), (9, sw2, "out"), (11, sw3, "lin"), (13, add(sw3, fr=(-0.04, 0.06, 0)), "lin"), (16, mix(sw3, sw0, 0.6), "io"), (19, mix(sw0, CR, 0.6), "io"), (21, CR, "io")]
    # ------------------------------------------------------ pulo (raiz parada; o jogo faz a parábola)
    up = dict(G)
    up.update({"pel": (0.0, 0.0, 0.98), "pr": (20, 0, 0), "ch": (6, 4, 0), "hd": (-4, -6, 0),
               "fr": (0.06, -0.18, 0.10), "ftr": (-8, 50, 0), "kr": (1, -0.1, 0), "tor": 0.0,
               "fl": (-0.12, 0.16, 0.14), "ftl": (-12, 55, 0), "kl": (1, 0.1, 0), "tol": 0.0,
               "hr": (0.20, -0.36, 1.62), "er": (-0.3, -0.6, -0.4), "hl": (0.06, 0.30, 1.66), "el": (-0.3, 0.6, -0.4)})
    tuck = dict(AIR)
    tuck.update({"pel": (0.0, 0.0, 0.98), "pr": (22, 30, 0), "ch": (6, 30, 0), "hd": (-4, -44, 0),
                 "fr": (0.16, -0.18, 0.60), "kr": (1, -0.1, 0.7), "fl": (0.04, 0.16, 0.58), "kl": (1, 0.1, 0.7),
                 "hr": (0.40, -0.10, 0.98), "er": (-0.3, -0.6, -0.6), "hl": (0.40, 0.04, 1.04), "el": (-0.3, 0.6, -0.6),
                 "twl": 40.0, "twr": -30.0})
    land = dict(AIR)
    land.update({"pr": (22, 14, 0), "ch": (8, 14, 0), "hd": (-6, -22, 0),
                 "fr": (0.22, -0.20, 0.20), "ftr": (-10, 20, 0), "kr": (1, -0.2, 0.1),
                 "fl": (-0.16, 0.18, 0.22), "ftl": (-20, 30, 0), "kl": (1, 0.2, 0),
                 "hr": (0.40, -0.30, 1.26), "hl": (0.30, 0.20, 1.34)})
    M["jump"] = [(1, up), (5, mix(up, tuck, 0.55), "out"), (9, tuck, "out"), (17, add(tuck, fr=(0, 0, 0.02), fl=(0, 0, 0.02)), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    # chute no ar: perna de perto estendida para frente-baixo, corpo deitando para trás
    jc = dict(tuck); jc.update({"fr": (0.36, -0.20, 0.66), "kr": (1, -0.1, 0.8), "pr": (26, 12, 0), "ch": (8, 10, 0)})
    jk = dict(tuck)
    jk.update({"pel": (0.0, 0.0, 0.98), "pr": (30, -10, 4), "ch": (10, 0, 2), "hd": (-8, 4, 0),
               "fr": (1.02, -0.22, 0.40), "ftr": (-10, 45, -10), "kr": (0, 0, 1),
               "fl": (-0.10, 0.20, 0.52), "ftl": (-10, 35, 0), "kl": (1, 0.1, 0.4),
               "hl": (0.36, 0.30, 1.42), "el": (-0.2, 0.7, -0.8), "hr": (-0.14, -0.38, 1.20), "er": (-0.6, -0.5, -0.3),
               "twl": 0.0, "twr": 0.0})
    M["jump_kick"] = [(1, tuck), (3, jc, "out"), (5, mix(jc, jk, 0.7), "out3"), (7, jk, "out"),
                      (11, add(jk, fr=(0.01, 0, -0.01)), "lin"), (15, add(jk, fr=(0.0, 0, -0.01)), "lin")]
    jp = dict(tuck)
    jp.update({"pr": (30, 24, 2), "ch": (30, 22, -4), "hd": (-16, -24, 0),
               "hl": (1.16, 0.02, 0.66), "el": (0, 0.6, -0.6), "twl": -70.0,
               "hr": (0.16, -0.24, 1.20), "er": (-0.4, -0.5, -0.8), "twr": 0.0})
    jpa = add(tuck, ch=(-10, 2, 0), hl=(-0.14, 0.04, 0.24))
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (5, mix(jpa, jp, 0.5), "lin"), (7, jp, "out3"), (9, add(jp, hl=(0.01, 0, -0.01)), "lin"), (13, add(jp, hl=(0.0, 0, -0.01)), "lin")]
    # ------------------------------------------------------ ESPECIAL: Redemoinho de Areia (finca a adaga no chão à frente)
    sa = dict(G)     # ergue a adaga (mão de perto) acima da cabeça, afunda o quadril
    sa.update({"pel": (-0.04, 0.0, 0.70), "pr": (18, 10, 0), "ch": (-6, 14, 0), "hd": (-10, -16, 0),
               "hr": (0.22, -0.28, 1.70), "er": (-0.3, -0.7, 0.3), "twr": -40.0,
               "hl": (0.36, 0.12, 1.22), "el": (-0.3, 0.6, -0.6)})
    sb = dict(CR)    # mergulha: crava a adaga no chão à frente, joelho de trás no chão, mão de longe espalmada atrás
    sb.update({"pel": (0.06, 0.0, 0.42), "pr": (26, 42, 0), "ch": (14, 30, 0), "hd": (-8, -40, 0),
               "fr": (0.30, -0.12, 0.075), "kr": (1.0, 0.2, 0.4),
               "hr": (0.66, -0.36, 0.18), "er": (0.5, -0.8, 0.2), "twr": -60.0,
               "hl": (-0.10, 0.30, 0.80), "el": (-0.6, 0.6, 0.0), "fistl": 0.0, "clawl": 1.0})
    sc_ = add(sb, pel=(0.0, 0, 0.02), ch=(-4, 0, 0), hd=(6, 0, 0), hr=(0.0, 0, 0.01))
    M["special"] = [(1, G), (5, sa, "io"), (9, add(sa, hr=(-0.02, 0, 0.04)), "io"), (11, mix(sa, sb, 0.6), "in"),
                    (13, sb, "out3"), (15, add(sb, pel=(0, 0, -0.012)), "lin"), (21, sc_, "io"), (27, sc_, "io"),
                    (32, mix(sc_, G, 0.5), "io"), (37, mix(sc_, G, 0.85), "io"), (40, G, "io")]
    # ------------------------------------------------------ intro: de pé, sacode a areia do capuz com as duas mãos e assume a guarda
    i0 = dict(G); i0.update({"pel": (0.0, 0.0, 0.90), "pr": (14, 4, 0), "ch": (12, 4, 0), "hd": (14, -10, 0),
                             "fr": (0.16, -0.16, 0.075), "fl": (-0.14, 0.14, 0.08), "ftl": (-10, 10, 0), "tol": 10.0,
                             "hr": (0.10, -0.12, 1.64), "er": (-0.2, -0.8, 0.4), "hl": (0.08, 0.10, 1.66), "el": (-0.2, 0.8, 0.4),
                             "fistl": 0.0, "fistr": 1.0, "clawl": 0.3})
    sh1 = add(i0, hd=(4, -14, 6), hr=(0.0, -0.03, 0.03), hl=(0.0, 0.03, -0.02), ch=(0, 4, 2))
    sh2 = add(i0, hd=(4, 10, -6), hr=(0.0, 0.02, -0.02), hl=(0.0, -0.02, 0.03), ch=(0, -4, -2))
    i1 = dict(i0); i1.update({"hd": (-6, -6, 0), "ch": (2, 2, 0), "hr": (0.30, -0.30, 1.10), "er": (-0.3, -0.7, -0.6),
                              "hl": (0.02, 0.28, 0.98), "el": (-0.5, 0.6, -0.3)})
    M["intro"] = [(1, i0), (4, sh1, "io"), (7, sh2, "io"), (10, sh1, "io"), (13, sh2, "io"), (16, i0, "io"),
                  (22, i1, "io"), (28, mix(i1, G, 0.6), "io"), (35, G, "io")]
    # ------------------------------------------------------ victory: endireita, gira a adaga na mão de perto, recolhe na sombra
    v0 = dict(G); v0.update({"pel": (-0.02, 0.0, 0.88), "pr": (24, 4, 0), "ch": (4, 2, 0), "hd": (-4, 0, 0),
                             "fr": (0.20, -0.17, 0.075), "fl": (-0.18, 0.14, 0.08), "ftl": (-20, 10, 0), "tol": 10.0,
                             "hr": (0.30, -0.24, 1.34), "er": (-0.3, -0.7, -0.6),
                             "hl": (-0.02, 0.24, 1.00), "el": (-0.5, 0.5, -0.4)})
    v1 = add(v0, hr=(0.04, 0.0, 0.08), hd=(0, -6, 0))
    v2 = dict(v0); v2.update({"pel": (-0.04, 0.0, 0.62), "pr": (22, 24, 0), "ch": (4, 20, 0), "hd": (-2, -26, 0),
                              "fr": (0.24, -0.19, 0.075), "fl": (-0.24, 0.16, 0.10), "ftl": (-25, 35, 0), "tol": 35.0,
                              "hr": (0.18, 0.06, 1.06), "er": (-0.3, -0.6, -0.8), "hl": (0.22, -0.10, 1.08),
                              "el": (-0.3, 0.6, -0.8), "twl": 40.0, "twr": -30.0})
    M["victory"] = [(1, G), (7, v0, "io"), (13, v1, "io"), (25, add(v1, hr=(0.0, 0.0, 0.02)), "io"), (31, v0, "io"),
                    (39, v2, "io"), (49, add(v2, pel=(0, 0, -0.02)), "io")]
    return M


# ============================================================== RODADA 2: golpes próprios da Vessra (sobrescrevem os herdados)
def own_moves():
    M = {}
    # ---------------------------------------------------- kick_round: ENCOLHE e explode num gancho alto com a perna de longe;
    # o pé de apoio gira (calcanhar vira para o alvo), tronco tomba para trás, braço de longe chicoteia para trás.
    coil = dict(G)
    coil.update({"pel": (-0.06, 0.0, 0.64), "pr": (40, 26, 0), "ch": (18, 22, 0), "hd": (-8, -30, 0),
                 "fr": (0.30, -0.19, 0.075), "ftr": (-12, 0, 0), "kr": (1.0, -0.4, 0.3),
                 "fl": (-0.34, 0.16, 0.10), "ftl": (-30, 40, 0), "kl": (1.0, 0.35, -0.2), "tol": 40.0,
                 "hr": (0.30, -0.26, 1.06), "er": (-0.2, -0.6, -0.8), "hl": (0.18, 0.14, 1.10), "el": (-0.3, 0.6, -0.8)})
    ch_k = dict(coil)   # câmara: joelho de longe sobe ao lado, quadril abre, apoio começa a girar
    ch_k.update({"pel": (-0.02, 0.0, 0.86), "pr": (46, -4, -6), "ch": (16, 0, 0), "hd": (-12, -8, 0),
                 "fl": (0.10, 0.34, 0.78), "ftl": (-10, 55, 0), "kl": (0.4, 0.7, 0.6), "tol": 0.0,
                 "ftr": (35, 0, 0), "kr": (1, -0.5, 0.0),
                 "hl": (0.00, 0.34, 1.16), "el": (-0.5, 0.6, -0.3), "hr": (0.34, -0.28, 1.28)})
    ext = dict(ch_k)    # extensão: canela chicoteia na altura da cabeça, peso à frente, apoio girado 90
    ext.update({"pel": (0.06, 0.0, 0.90), "pr": (50, -28, -14), "ch": (8, -10, 0), "hd": (-14, 20, 0),
                "fl": (0.98, -0.04, 1.44), "ftl": (10, 15, 0), "kl": (0.0, 0.6, 0.8),
                "ftr": (80, 0, 0), "kr": (1, -0.6, 0.1),
                "hl": (-0.30, 0.36, 0.96), "el": (-0.6, 0.6, 0.0), "hr": (0.30, -0.32, 1.34)})
    thru = dict(ext)    # passa pelo alvo e cruza
    thru.update({"fl": (0.66, -0.30, 1.16), "pr": (54, -18, -10), "ch": (12, -6, 0), "ftr": (95, 0, 0),
                 "hl": (-0.20, 0.34, 1.02)})
    rech = dict(ch_k); rech.update({"fl": (0.14, 0.10, 0.70), "ftr": (60, 0, 0), "pel": (0.0, 0.0, 0.84)})
    M["kick_round"] = [(1, G), (4, coil, "out"), (7, mix(add(coil, pel=(0, 0, -0.02)), ch_k, 0.5), "io"), (9, ch_k, "out"), (11, mix(ch_k, ext, 0.5), "lin"), (13, ext, "out3"), (16, add(ext, fl=(0.02, -0.05, -0.02)), "lin"), (19, thru, "io"), (23, rech, "io"), (28, mix(rech, G, 0.6), "io"), (33, G, "io")]
    # ---------------------------------------------------- crouch_punch: corte baixo com a ADAGA (mão de perto), leva o
    # punho atrás do quadril (gira ombro), estoca rasante com o peso indo à frente e corta atravessando.
    cpa = dict(CR)
    cpa.update({"pel": (-0.06, 0.0, 0.44), "pr": (36, 24, 0), "ch": (24, 12, 0), "hd": (-10, -36, 0),
                "hr": (-0.08, -0.34, 0.74), "er": (-0.6, -0.6, 0.2), "twr": -30.0,
                "hl": (0.40, 0.10, 0.92), "el": (-0.3, 0.5, -0.8)})
    cph = dict(CR)
    cph.update({"pel": (0.12, 0.0, 0.40), "pr": (14, 30, 0), "ch": (4, 18, 0), "hd": (-16, -40, 0),
                "fr": (0.36, -0.21, 0.075), "kr": (1.0, -0.4, 0.5),
                "hr": (1.16, -0.16, 0.66), "er": (0.0, -0.6, -0.9), "twr": -90.0,
                "hl": (-0.10, 0.28, 0.86), "el": (-0.6, 0.5, 0.0)})
    cpt = add(cph, hr=(-0.24, 0.26, -0.04), ch=(4, 0, 0), pr=(4, 0, 0))
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, mix(cpa, cph, 0.5), "lin"), (7, cph, "out3"), (10, add(cph, hr=(0.02, 0.04, 0)), "lin"), (12, cpt, "io"), (15, mix(cpt, CR, 0.55), "io"), (18, CR, "io")]
    # ---------------------------------------------------- crouch_kick: RASTEIRA GIRATÓRIA: mão de longe no chão, a perna de
    # trás (longe) varre num arco rente ao chão até bem à frente; o pé de apoio gira.
    s0 = dict(CR)
    s0.update({"pel": (-0.02, 0.0, 0.34), "pr": (24, 38, 4), "ch": (16, 30, 2), "hd": (-8, -50, 0),
               "fr": (0.26, -0.21, 0.075), "ftr": (-10, 0, 0), "kr": (1.0, -0.5, 0.5),
               "fl": (-0.46, 0.22, 0.10), "ftl": (-20, 40, 0), "tol": 30.0, "kl": (0.6, 0.6, -0.2),
               "hl": (0.36, 0.20, 0.06), "el": (-0.6, 0.7, 0.2), "fistl": 0.0, "clawl": 1.0,
               "hr": (0.20, -0.36, 0.70), "er": (-0.4, -0.7, -0.4)})
    s1 = dict(s0); s1.update({"fl": (-0.10, 0.44, 0.12), "ftl": (-40, 30, 0), "kl": (0.2, 1.0, 0.3), "ftr": (30, 0, 0),
                              "pr": (34, 36, 2), "pel": (0.02, 0.0, 0.32)})
    s2 = dict(s0); s2.update({"pel": (0.10, 0.0, 0.30), "pr": (44, 34, 6), "ch": (20, 30, 4), "hd": (-6, -54, 0),
                              "fl": (1.28, 0.02, 0.10), "ftl": (-10, 60, 20), "kl": (0.0, 0.4, 1.0), "tol": 0.0,
                              "ftr": (70, 0, 0), "kr": (1.0, -0.6, 0.6),
                              "hl": (0.44, 0.22, 0.06), "hr": (-0.02, -0.40, 0.76)})
    s3 = add(s2, fl=(-0.06, -0.18, 0.0), pr=(4, 0, 0))
    M["crouch_kick"] = [(1, CR), (3, s0, "out"), (6, s1, "in"), (7, mix(s1, s2, 0.5), "lin"), (9, s2, "out3"), (11, add(s2, fl=(-0.01, -0.06, 0)), "lin"), (13, s3, "lin"), (16, mix(s3, s0, 0.6), "io"), (19, mix(s0, CR, 0.6), "io"), (22, CR, "io")]
    # ---------------------------------------------------- pulo: base encolhida (mesma do 'jump')
    tuck = dict(AIR)
    tuck.update({"pel": (0.0, 0.0, 0.98), "pr": (22, 30, 0), "ch": (6, 30, 0), "hd": (-4, -44, 0),
                 "fr": (0.16, -0.18, 0.60), "kr": (1, -0.1, 0.7), "fl": (0.04, 0.16, 0.58), "kl": (1, 0.1, 0.7),
                 "hr": (0.40, -0.10, 0.98), "er": (-0.3, -0.6, -0.6), "hl": (0.40, 0.04, 1.04), "el": (-0.3, 0.6, -0.6),
                 "twl": 40.0, "twr": -30.0})
    # jump_kick: joelho de longe ao peito e pisão em diagonal para baixo-frente; adaga atrás para equilíbrio
    jc = dict(tuck); jc.update({"fl": (0.30, 0.14, 0.86), "kl": (1, 0.2, 0.6), "pr": (30, 30, 0), "ch": (10, 26, 0),
                                "hr": (0.10, -0.32, 1.30), "hl": (0.34, 0.20, 1.10)})
    jk = dict(tuck)
    jk.update({"pel": (0.04, 0.0, 0.98), "pr": (40, -4, -6), "ch": (14, -4, 0), "hd": (-10, 6, 0),
               "fl": (1.04, -0.02, 0.38), "ftl": (0, 10, 0), "kl": (0, 0.4, 1), "tol": 0.0,
               "fr": (0.00, -0.20, 0.64), "ftr": (-10, 50, 0), "kr": (1, -0.2, 0.6),
               "hr": (-0.22, -0.40, 1.34), "er": (-0.6, -0.5, -0.2), "hl": (0.30, 0.32, 1.30), "el": (-0.2, 0.7, -0.8),
               "twl": 0.0, "twr": -20.0})
    M["jump_kick"] = [(1, tuck), (3, jc, "out"), (5, mix(jc, jk, 0.75), "out3"), (7, jk, "out"),
                      (11, add(jk, fl=(0.01, 0, -0.02)), "lin"), (15, add(jk, fl=(-0.03, 0, 0.0)), "lin")]
    # jump_punch: corte de ADAGA de cima para baixo (mão de perto): arma atrás da cabeça, despenca na diagonal
    jpa = dict(tuck); jpa.update({"pr": (34, 4, 0), "ch": (22, -8, 0), "hd": (-8, -16, 0),
                                  "hr": (0.0, -0.30, 1.50), "er": (-0.5, -0.6, 0.6), "twr": -40.0,
                                  "hl": (0.46, 0.14, 1.10)})
    jp = dict(tuck); jp.update({"pel": (0.04, 0.0, 0.98), "pr": (14, 34, 2), "ch": (4, 30, -2), "hd": (-14, -30, 0),
                                "hr": (1.08, -0.18, 0.74), "er": (0.0, -0.6, -0.8), "twr": -80.0,
                                "hl": (-0.04, 0.30, 1.20), "el": (-0.5, 0.6, -0.3)})
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (5, mix(jpa, jp, 0.5), "lin"), (7, jp, "out3"), (9, add(jp, hr=(0.01, 0, -0.03)), "lin"), (13, add(jp, hr=(-0.06, 0.04, -0.06)), "lin")]
    # ---------------------------------------------------- victory: puxa o lenço, ergue e gira a adaga (giro no osso
    # 'adaga', f9-31), solta o lenço com a mão aberta (a areia escorre) e termina meio ajoelhada, adaga invertida.
    v0 = dict(G); v0.update({"pel": (-0.02, 0.0, 0.90), "pr": (22, 4, 0), "ch": (6, 0, 0), "hd": (-4, 6, 0),
                             "fr": (0.20, -0.17, 0.075), "fl": (-0.18, 0.14, 0.08), "ftl": (-20, 10, 0), "tol": 10.0,
                             "hr": (0.28, -0.40, 1.50), "er": (-0.3, -0.8, -0.2),
                             "hl": (0.12, 0.02, 1.40), "el": (-0.3, 0.6, -0.7), "fistl": 1.0})
    v1 = add(v0, hr=(0.02, -0.02, 0.12), hd=(0, 8, 4))
    v2 = dict(v1); v2.update({"hl": (0.30, 0.50, 1.22), "el": (-0.3, 0.8, -0.2), "fistl": 0.0, "clawl": 0.3,
                              "hd": (-4, 14, 8), "ch": (8, 6, 4)})
    v3 = dict(G); v3.update({"pel": (-0.02, 0.0, 0.56), "pr": (30, 30, 0), "ch": (8, 18, 0), "hd": (-6, -18, 0),
                             "fr": (0.26, -0.20, 0.075), "kr": (1.0, -0.4, 0.4),
                             "fl": (-0.28, 0.16, 0.10), "ftl": (-25, 45, 0), "kl": (1.0, 0.2, -0.6), "tol": 50.0,
                             "hr": (0.36, -0.34, 0.66), "er": (-0.2, -0.7, -0.6), "twr": 60.0,
                             "hl": (0.26, 0.36, 0.90), "el": (-0.3, 0.6, -0.6), "fistl": 0.0, "clawl": 0.2})
    M["victory"] = [(1, G), (7, v0, "io"), (13, v1, "io"), (25, add(v1, hr=(0.0, 0.0, 0.02)), "io"), (31, v2, "io"),
                    (37, add(v2, hl=(0.02, 0.04, -0.06)), "io"), (45, v3, "io"), (55, add(v3, pel=(0, 0, -0.015)), "io")]
    return M


# ============================================================== andar: pés passam por fase (no lugar; o jogo move o corpo)
def walk_extra(back):
    # Vessra: avança ESPREITANDO (passo largo e rasteiro, quadril mais baixo, tronco à frente, adaga desenha um oito)
    # e recua CAUTELOSA (passos curtos, tronco para trás, adaga apontada para o rival, mão de longe abre espaço).
    A, LIFT, DUTY = (0.09, 0.05, 0.62) if back else (0.15, 0.075, 0.58)
    def ease(q): return q * q * (3 - 2 * q)
    def foot(p):
        if p < DUTY:
            return 1 - 2 * (p / DUTY), 0.0, 0.0
        q = (p - DUTY) / (1 - DUTY)
        return -1 + 2 * ease(q), LIFT * math.sin(math.pi * q), q
    if back:
        B = add(G, pel=(-0.03, 0, 0.03), pr=(6, -4, 0), ch=(4, -8, 0), hd=(0, 6, 0),
                hr=(0.10, -0.02, 0.06), hl=(-0.06, 0.06, -0.04))
    else:
        B = add(G, pel=(0.03, 0, -0.05), pr=(-4, 10, 0), ch=(-2, 10, 0), hd=(0, -12, 0),
                hr=(0.04, 0, -0.06), hl=(0.04, 0, -0.04))
    def ex(f, P):
        ph = ((f - 1) / 30.0)
        if back: ph = -ph
        P = dict(B)
        for key, o, ft, base_ft in (("fr", 0.0, "ftr", G["ftr"]), ("fl", 0.5, "ftl", G["ftl"])):
            s_, lift, q = foot((ph + o) % 1.0)
            f0, l0, u0 = G[key]
            P[key] = (f0 + A * s_, l0, u0 + lift)
            if lift > 0:
                P[ft] = (base_ft[0], base_ft[1] + 22 * math.sin(math.pi * q), base_ft[2])
        bob = math.cos(4 * math.pi * ph)
        sw = math.sin(2 * math.pi * ph)
        f, l, u = B["pel"]; P["pel"] = (f, l + 0.012 * sw, u - (0.024 if not back else 0.012) * (1 + bob) / 2)
        P["pr"] = (B["pr"][0] + 7 * sw, B["pr"][1], B["pr"][2] + 3 * sw)
        P["ch"] = (B["ch"][0] - 9 * sw, B["ch"][1] + 3 * (1 + bob) / 2, B["ch"][2] - 2 * sw)
        P["hd"] = (B["hd"][0] + 5 * sw, B["hd"][1], B["hd"][2])
        c2 = math.sin(4 * math.pi * ph)
        hf, hl_, hu = B["hr"]
        if back: P["hr"] = (hf + 0.02 * sw, hl_, hu + 0.015 * c2)
        else: P["hr"] = (hf + 0.06 * sw, hl_ + 0.02 * c2, hu + 0.04 * c2)
        hf, hl_, hu = B["hl"]; P["hl"] = (hf - 0.05 * sw, hl_, hu - 0.012 * bob)
        P["wr"] = (0, 0, 10 * c2)
        return P
    return ex


# ============================================================== knockdown / getup (poses deitadas da Ysolde)
def copy_ysolde(names):
    with bpy.data.libraries.load(YS, link=False) as (src, dst):
        dst.actions = [n for n in names if n in src.actions]
    out = {}
    for a in dst.actions:
        nm = a.name.split(".")[0]
        if nm in bpy.data.actions and bpy.data.actions[nm] is not a:
            bpy.data.actions.remove(bpy.data.actions[nm])
        a.name = nm; out[nm] = a
    return out


def blend_ends(act, start_pose=None, n0=0, end_pose=None, n1=0):
    """mistura os primeiros n0 quadros a partir de start_pose e os últimos n1 até end_pose (poses do kit)."""
    from bpy_extras.anim_utils import action_get_channelbag_for_slot
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    fc = {}
    for c in cb.fcurves: fc.setdefault(c.data_path, {})[c.array_index] = c
    n = int(act.frame_range[1])
    def targ(P):
        basis, loc, _ = rig.solve(P); return basis, loc
    S = targ(start_pose) if start_pose else None
    E = targ(end_pose) if end_pose else None
    for f in range(1, n + 1):
        w0 = max(0.0, 1 - (f - 1) / max(1, n0)) if S else 0.0
        w1 = max(0.0, 1 - (n - f) / max(1, n1)) if E else 0.0
        w0 = w0 * w0 * (3 - 2 * w0); w1 = w1 * w1 * (3 - 2 * w1)
        if w0 <= 0 and w1 <= 0: continue
        for path, comps in fc.items():
            if path.endswith("rotation_quaternion"):
                b = path.split('"')[1]
                q = Quaternion([comps[i].evaluate(f) for i in range(4)])
                for tgt, w in ((S, w0), (E, w1)):
                    if tgt and w > 0 and b in tgt[0]:
                        qt = tgt[0][b]
                        if q.dot(qt) < 0: qt = -qt
                        q = q.slerp(qt, w)
                for i in range(4):
                    kp = comps[i].keyframe_points[f - 1]; kp.co[1] = q[i]; kp.handle_left[1] = q[i]; kp.handle_right[1] = q[i]
            elif path == 'pose.bones["pelvis"].location':
                v = Vector([comps[i].evaluate(f) for i in range(3)])
                for tgt, w in ((S, w0), (E, w1)):
                    if tgt and w > 0: v = v.lerp(tgt[1], w)
                for i in range(3):
                    kp = comps[i].keyframe_points[f - 1]; kp.co[1] = v[i]; kp.handle_left[1] = v[i]; kp.handle_right[1] = v[i]
    for d in fc.values():
        for c in d.values(): c.update()


# ============================================================== chaves extras: escala do Root (poça) e adaga
def key_bone_scale(act, bone, fn):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pb = arm.pose.bones[bone]
    n = int(round(act.frame_range[1]))
    for f in range(1, n + 1):
        pb.scale = fn(f)
        pb.keyframe_insert("scale", frame=f, group=bone)


def key_bone_rot(act, bone, fn):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    pb = arm.pose.bones[bone]; pb.rotation_mode = "QUATERNION"
    n = int(round(act.frame_range[1]))
    prev = None
    for f in range(1, n + 1):
        q = fn(f)
        if prev is not None and q.dot(prev) < 0: q = -q
        prev = q
        pb.rotation_quaternion = q
        pb.keyframe_insert("rotation_quaternion", frame=f, group=bone)


def cape_dynamics(act, loop=False, vel_extra=(0, 0, 0)):
    """cauda da capa (capa_1 -> capa_2): mola amortecida puxando a direção do osso para baixo (gravidade), com
    arrasto do movimento do quadril e chão como limite. Chaves em todos os quadros. Feito osso por osso."""
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    n = int(round(act.frame_range[1])); frames = list(range(1, n + 1))
    down = Vector((0, 0, -1)); ve = Vector(vel_extra)
    for bn, g, k, c, ln in (("capa_1", 0.42, 0.24, 0.40, 0.44), ("capa_2", 0.55, 0.20, 0.36, 0.66)):   # ln: alcance da malha (com fiapos)
        pb = arm.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
        rel = pb.parent.bone.matrix_local.inverted() @ pb.bone.matrix_local
        # amostras da malha que esse osso carrega (em coordenadas locais de repouso do osso): o chão vale para elas
        som = bpy.data.objects["Vessra_Lenco"]; gi = som.vertex_groups[bn].index
        mli = pb.bone.matrix_local.inverted(); smp = []
        for vv in som.data.vertices:
            for gg in vv.groups:
                if gg.group == gi and gg.weight > 0.6: smp.append(mli @ (som.matrix_world @ vv.co)); break
        smp = np.array([tuple(x) for x in smp[::max(1, len(smp) // 400)]])
        d = None; v = Vector((0, 0, 0)); hp = None; hv = Vector((0, 0, 0)); out = {}
        for pas in range(2 if loop else 1):
            for f in frames:
                sc.frame_set(f)
                M = pb.parent.matrix @ rel
                wr = M.col[1].xyz.normalized(); head = M.col[3].xyz
                hip = arm.pose.bones["pelvis"].head.copy()
                vel = (hip - hp) if hp is not None else Vector((0, 0, 0)); vel += ve
                acc_h = vel - hv; hv = vel; hp = hip
                tgt = (wr * (1 - g) + down * g - vel * 3.2 - acc_h * 4.0).normalized()
                if d is None: d = tgt.copy()
                v = v + (tgt - d) * k - v * c
                d = (d + v).normalized()
                R = M.to_quaternion().normalized()
                qw = wr.rotation_difference(d)
                ql = R.inverted() @ qw @ R
                # chão: se alguma amostra entra no chão, gira o osso no eixo X local (dobradiça natural da capa)
                # pelo menor ângulo que a deixa por cima
                Mn = np.array(M)
                def zlow(q):
                    Mq = Mn @ np.array(q.to_matrix().to_4x4())
                    return float((smp @ Mq[2, :3] + Mq[2, 3]).min())
                if zlow(ql) < 0.02:
                    best = None
                    for st in range(1, 37):
                        for sg in (1, -1):
                            q2 = ql @ Quaternion((1, 0, 0), sg * st * math.radians(5))
                            if zlow(q2) >= 0.02: best = q2; break
                        if best is not None: break
                    if best is not None:
                        ql = best; d = (R @ ql @ Vector((0, 1, 0))).normalized(); v *= 0.3
                out[f] = ql
        prev = None
        for f in frames:
            q = out[f]
            if prev is not None and q.dot(prev) < 0: q = -q
            prev = q; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=bn)


def smooth01(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)


SPECIAL_LANCAR_SRC = 13     # quadro da action (30 fps) em que a adaga entra no chão
HIDE = (0.0005, 0.0005, 0.0005)


def main():
    M = moves()
    M.update(own_moves())
    import golpes_v2
    M.update(golpes_v2.golpes(G, add, mix, com_round=False))
    LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}
    done = []
    for name, keys in M.items():
        if ONLY and name not in ONLY: continue
        extra = None
        if name == "walk_fwd": extra = walk_extra(False)
        if name == "walk_back": extra = walk_extra(True)
        ex_ = (lambda f, P, e=extra: SC(e(f, P))) if extra else (lambda f, P: SC(P))
        act = make_action(rig, name, keys, extra=ex_, trim=1 if name in LOOP else 0)
        done.append(name)
    if not ONLY or "knockdown" in ONLY or "getup" in ONLY:
        ys = copy_ysolde(["knockdown", "getup"])
        hitp = add(G, pel=(-0.05, 0, 0.04), pr=(-6, -10, 0), ch=(-10, -20, 0), hd=(-6, -24, 0))
        blend_ends(ys["knockdown"], start_pose=SC(hitp), n0=4)
        blend_ends(ys["getup"], end_pose=SC(G), n1=7)
        ys["getup"]["origem_de"] = "knockdown"
        for a in ys.values(): a.use_fake_user = True
        done += list(ys)
    for name in done:
        act = bpy.data.actions[name]
        if name == "victory":
            key_bone_scale(act, "adaga", lambda f: (1, 1, 1))
            def spin(f):
                if f < 9 or f > 31: return Quaternion()
                t = (f - 9) / 22.0
                ang = 3 * 2 * math.pi * (t * t * (3 - 2 * t))
                return Quaternion((0, 1, 0), ang)
            key_bone_rot(act, "adaga", spin)
        else:
            key_bone_scale(act, "adaga", lambda f: (1, 1, 1))
        if name == "special":
            act["evento"] = {"lancar": (SPECIAL_LANCAR_SRC - 1) // 2}
        if name.startswith("jump"):
            act["chao"] = "livre"
        cape_dynamics(act, loop=name in ("idle", "walk_fwd", "walk_back", "crouch"),
                      vel_extra={"walk_fwd": (0, -0.012, 0), "walk_back": (0, 0.008, 0)}.get(name, (0, 0, 0)))
        act.use_fake_user = True
        print("ACT", name, tuple(act.frame_range), dict(act.items()) if act.keys() else "")
    arm.animation_data.action = None
    bpy.ops.wm.save_as_mainfile(filepath=OUT + "v_anim.blend")
    print("VESSRA_ANIM OK", sorted(a.name for a in bpy.data.actions))


main()
