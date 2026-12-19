"""Morrowen — animações v3 (terceira passada, 18/12). Todas as 23 ações refeitas do zero em poses-chave.
uso: ~/bvenv/bin/python gen_v3.py -- [--only a,b] [--out /root/anim3/morrowen/anim_v3.blend]

Base: rig/IK de /root/fb/morrowen_anim_sf.py (Rig.solve, make_action), sem nenhuma camada sobre chaves antigas.
Espaço do personagem: f = frente (+X na tela), l = lado ESQUERDO = lado longe da câmera, u = cima.
Câmera do jogo: yaw 20°, pitch 6°  ->  tela_x ~ 0.94 f + 0.34 l ; a câmera fica na frente-direita do personagem.
Guarda nova: pé e mão da frente = lado ESQUERDO (longe), peito ABERTO para a câmera (bacia +22°, peito +36° no total),
assim os ombros leem largos na tela (antes: peito -10°, ombros paralelos à câmera, tronco de 2 a 5 px).
Golpes: jab = mão esquerda (frente), direto = mão direita (perto), chutes e rasteira = perna direita (perto, de trás),
para o membro que golpeia passar SEMPRE do lado da câmera ou à frente do corpo.
"""
import sys, os, math
import bpy
from mathutils import Vector

g = {"NO_MAIN": True, "__name__": "morrowen_lib"}
exec(open("/root/fb/morrowen_anim_sf.py").read(), g)
Rig, make_action, mix, add, W, C = g["Rig"], g["make_action"], g["mix"], g["add"], g["W"], g["C"]

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(n, d=None):
    return ARGS[ARGS.index("--" + n) + 1] if "--" + n in ARGS else d

SRC = "/root/blends6/out/morrowen/m_final.blend"
OUTB = arg("out", "/root/anim3/morrowen/anim_v3.blend")
ONLY = [x for x in (arg("only", "") or "").split(",") if x]
GND = 0.088          # altura do tornozelo com o pé no chão


def P_(base, **kw):
    d = dict(base); d.update(kw); return d


def lerp3(a, b, t):
    return tuple(x + (y - x) * t for x, y in zip(a, b))


# ============================================================ guarda
G = {
    "pel": (0.0, 0.0, 0.925), "pr": (22, 5, 0), "ch": (14, 9, -2), "hd": (-30, -8, 2),
    # pé da frente = esquerdo (longe), de trás = direito (perto), base ~0.55 m
    "fl": (0.27, 0.12, GND), "ftl": (12, 0, 0), "kl": (1.0, 0.25, 0.05), "tol": 0.0,
    "fr": (-0.28, -0.15, GND), "ftr": (38, 0, 0), "kr": (1.0, -0.45, 0.05), "tor": 0.0,
    # mão da frente (esq.) à frente do queixo, mão de trás (dir.) no queixo
    "hl": (0.40, 0.12, 1.40), "el": (-0.15, 0.45, -1.0),
    "hr": (0.24, -0.12, 1.36), "er": (-0.35, -0.55, -1.0),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0,
}
# agachado de guarda (mesmo ângulo de peito)
CR = P_(G, pel=(-0.02, 0.0, 0.56), pr=(20, 22, 0), ch=(14, 18, -2), hd=(-30, -32, 2),
        fl=(0.30, 0.13, GND), ftl=(12, 0, 0), kl=(1.0, 0.2, 0.25),
        fr=(-0.32, -0.17, 0.10), ftr=(38, 0, 0), tor=35.0, kr=(1.0, -0.4, 0.15),
        hl=(0.42, 0.12, 1.06), el=(-0.1, 0.45, -1.0),
        hr=(0.27, -0.12, 1.00), er=(-0.3, -0.55, -1.0))

rig = None


def shoulder(P, s):
    _, _, H = rig.solve(P)
    return Vector(C(H["upperarm_" + s]))


def hip(P, s):
    _, _, H = rig.solve(P)
    return Vector(C(H["thigh_" + s]))


def reach(P, s, d, frac=0.985, leg=False):
    """ponto na direção d (espaço do personagem) a frac do comprimento do membro, a partir do ombro/quadril."""
    o = hip(P, s) if leg else shoulder(P, s)
    L = sum(rig.len[("leg_" if leg else "arm_") + s])
    d = Vector(d).normalized()
    return tuple(o + d * L * frac)


# ============================================================ ações
def act_idle():
    """guarda viva: bacia sobe e desce ~2 cm com os joelhos, mãos acompanham (loop de 30 quadros a 30 fps)."""
    keys = []
    for f in range(1, 30, 2):
        s = 0.5 - 0.5 * math.cos(2 * math.pi * (f - 1) / 30)      # 0 -> 1 -> 0
        keys.append((f, add(G, pel=(0, 0, -0.022 * s), hl=(0, 0, -0.016 * s), hr=(0, 0, -0.014 * s),
                            ch=(0, 1.5 * s, 0), hd=(0, -1.5 * s, 0)), "lin"))
    return keys


def walk(T, v, lift=0.09, back=False):
    """passo de lutador com a guarda: cada pé fica plantado 60% do ciclo andando para trás na velocidade do nó
    (não patina) e passa à frente no ar nos outros 40%. v = m por quadro de 30 fps (negativo = andando para trás)."""
    A = v * T * 0.6 / 2
    keys = []
    base = {"l": G["fl"], "r": G["fr"]}
    ph = {"l": 0.3, "r": 0.8}          # no quadro 1: pé da frente no meio do apoio, pé de trás no meio do passo
    for f in range(1, T, 2):
        P = dict(G)
        for s in "lr":
            q = ((f - 1) / T + ph[s]) % 1.0
            b = base[s]
            if q < 0.6:
                x = b[0] + A - 2 * A * (q / 0.6); z = GND; pitch = 0.0
            else:
                t = (q - 0.6) / 0.4; e = t * t * (3 - 2 * t)
                x = b[0] - A + 2 * A * e; z = GND + lift * math.sin(math.pi * t)
                pitch = 12 * math.sin(math.pi * t) * (1 if not back else -0.5)
            P["f" + s] = (x, b[1], z)
            ft = G["ft" + s]
            P["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
        # bacia: mais alta quando um pé passa embaixo (meio do passo), mais baixa no apoio duplo
        qf = ((f - 1) / T + ph["l"]) % 1.0
        bob = math.cos(2 * math.pi * 2 * (qf - 0.8))
        sw = math.sin(2 * math.pi * (qf - 0.3))
        wsum = 0.0; fsum = 0.0
        for s in "lr":
            q = ((f - 1) / T + ph[s]) % 1.0
            w = 1.0 if q < 0.6 else 0.25 + 0.75 * abs(math.cos(math.pi * (q - 0.6) / 0.4))
            wsum += w; fsum += w * P["f" + s][0]
        P["pel"] = (0.6 * fsum / wsum, G["pel"][1], G["pel"][2] + 0.016 * bob)
        P["pr"] = (G["pr"][0] + 4 * sw, G["pr"][1], G["pr"][2])
        P["ch"] = (G["ch"][0] - 4 * sw, G["ch"][1] + 1.5 * bob, G["ch"][2])
        P["hl"] = lerp3(G["hl"], add(G, hl=(0.02 * sw, 0, 0.012 * bob))["hl"], 1)
        P["hr"] = lerp3(G["hr"], add(G, hr=(-0.015 * sw, 0, 0.012 * bob))["hr"], 1)
        keys.append((f, P, "lin"))
    return keys


def act_jab():
    a1 = add(G, pel=(-0.025, 0, -0.01), ch=(4, -1, 0), hl=(-0.05, 0, -0.01))
    hit = add(G, pel=(0.05, 0, -0.012), pr=(4, 2, 0), ch=(8, 5, 0), hd=(-10, -2, 0), fl=(0.05, 0, 0),
              hr=(0.02, 0, 0.02))
    hit["hl"] = reach(hit, "l", (1.0, -0.12, 0.02))
    hit["el"] = (0.0, 0.3, -1.0); hit["twl"] = -40.0
    mid = mix(a1, hit, 0.5); mid["hl"] = lerp3(a1["hl"], hit["hl"], 0.55); mid["el"] = (-0.2, 0.5, -1.0)
    over = dict(hit); over["hl"] = tuple(a + b for a, b in zip(hit["hl"], (0.01, 0, 0)))
    r1 = mix(hit, G, 0.4); r2 = mix(hit, G, 0.75)
    return [(1, G), (3, a1, "out"), (5, mid, "lin"), (7, hit, "out"), (9, over, "lin"),
            (11, r1, "io"), (13, r2, "io"), (15, mix(r2, G, 0.7), "io"), (17, G, "io")]


def act_cross():
    a1 = add(G, pel=(-0.04, 0, -0.02), pr=(4, 0, 0), ch=(6, -2, 0), hr=(-0.06, -0.02, -0.01), hl=(0.02, 0, 0.02))
    a2 = add(a1, pel=(-0.01, 0, -0.008), ch=(2, 0, 0))
    hit = add(G, pel=(0.24, 0, -0.05), pr=(-14, 8, 0), ch=(-14, 12, 0), hd=(26, -8, 0),
              fl=(0.22, 0, 0), fr=(0.12, 0.02, 0.01), ftr=(14, 0, 0), tor=30.0,
              hl=(-0.12, 0.0, 0.08))
    hit["hr"] = reach(hit, "r", (1.0, 0.12, 0.03))
    hit["er"] = (0.0, -0.3, -1.0); hit["twr"] = 40.0
    hit["el"] = (-0.3, 0.5, -1.0)
    m1 = mix(a2, hit, 0.3); m1["hr"] = lerp3(a2["hr"], hit["hr"], 0.25)
    m2 = mix(a2, hit, 0.7); m2["hr"] = lerp3(a2["hr"], hit["hr"], 0.62); m2["er"] = (-0.3, -0.5, -1.0)
    over = dict(hit); over["hr"] = tuple(a + b for a, b in zip(hit["hr"], (0.015, 0, 0)))
    over["pel"] = tuple(a + b for a, b in zip(hit["pel"], (0.01, 0, 0)))
    r1 = mix(hit, G, 0.3); r2 = mix(hit, G, 0.55); r3 = mix(hit, G, 0.78)
    # o pé que deu o passo volta num passinho (levanta 3 cm)
    r2["fl"] = (r2["fl"][0], r2["fl"][1], GND + 0.03)
    return [(1, G), (3, a1, "out"), (5, a2, "io"), (7, m1, "in"), (9, m2, "lin"), (11, hit, "out"),
            (13, over, "lin"), (15, hit, "io"), (17, r1, "io"), (19, r2, "io"), (21, r3, "io"),
            (23, mix(r3, G, 0.7), "io"), (25, G, "io")]


def kick_base(pel_f, pel_u, lean):
    """corpo sobre o pé de apoio (esquerdo, da frente), tronco inclinado para trás."""
    return add(G, pel=(pel_f, 0.06, pel_u - G["pel"][2]), ch=(0, lean, 0), hd=(0, -lean * 0.7, 0),
               hl=(-0.04, 0, 0.02), hr=(-0.04, 0, 0.04))


def act_kick_front():
    """chute frontal com a perna de trás (perto da câmera) até a altura do peito."""
    sh = kick_base(0.15, 0.95, -3)                       # peso passa para o pé da frente
    ch1 = kick_base(0.21, 0.96, -6)
    ch1.update(fr=(0.24, -0.10, 0.34), kr=(1.0, -0.1, 0.4), ftr=(20, 25, 0))
    ch2 = kick_base(0.24, 0.965, -9)
    ch2.update(fr=(0.50, -0.10, 0.58), kr=(0.6, -0.05, 1.0), ftr=(10, 35, 0), pr=(14, 0, 0))
    ex = kick_base(0.23, 0.965, -14)
    ex["pr"] = (10, -6, 0)
    ex["fr"] = reach(ex, "r", (1.0, 0.02, 0.38), leg=True, frac=0.99)
    ex.update(kr=(0.0, 0.0, 1.0), ftr=(5, -30, 0), hl=(0.34, 0.14, 1.42), hr=(0.12, -0.10, 1.38))
    mid = mix(ch2, ex, 0.55); mid["fr"] = lerp3(ch2["fr"], ex["fr"], 0.55)
    over = dict(ex); over["fr"] = tuple(a + b for a, b in zip(ex["fr"], (0.012, 0, 0.006)))
    rc = dict(ch2); rc["pel"] = ch2["pel"]
    low = kick_base(0.22, 0.95, -5); low.update(fr=(0.12, -0.12, 0.30), kr=(1.0, -0.2, 0.35), ftr=(25, 15, 0))
    set1 = kick_base(0.14, 0.94, -2); set1.update(fr=(-0.20, -0.14, GND + 0.04), ftr=(35, 5, 0))
    r1 = mix(ex, rc, 0.5); r1["fr"] = lerp3(ex["fr"], rc["fr"], 0.5)
    r3 = mix(rc, low, 0.5); r3["fr"] = lerp3(rc["fr"], low["fr"], 0.5)
    return [(1, G), (3, sh, "io"), (5, ch1, "out"), (7, ch2, "out"), (9, mid, "in"), (11, ex, "out"),
            (13, over, "lin"), (15, r1, "io"), (17, rc, "io"), (19, r3, "io"), (21, low, "io"),
            (23, set1, "io"), (25, mix(set1, G, 0.5), "io"), (27, mix(set1, G, 0.85), "io"), (29, G, "io")]


def act_kick_round():
    """chute alto com a perna de trás (perto): pé de apoio gira, joelho sobe pela frente, perna estica na altura
    da cabeça com o tronco inclinado para trás; volta pela frente (lado da câmera)."""
    sh = kick_base(0.15, 0.95, -2); sh.update(ftl=(30, 0, 0))
    ch1 = kick_base(0.20, 0.97, -6); ch1.update(ftl=(45, 0, 0), pr=(16, 0, 0),
                                                fr=(0.22, -0.20, 0.40), kr=(0.9, -0.3, 0.45), ftr=(30, 30, 0))
    ch2 = kick_base(0.23, 0.98, -10); ch2.update(ftl=(60, 0, 0), pr=(12, -2, 0), ch=(12, -12, 0),
                                                fr=(0.50, -0.26, 0.74), kr=(0.5, -0.3, 1.0), ftr=(20, 40, 0),
                                                hl=(0.30, 0.14, 1.44), hr=(0.10, -0.06, 1.40))
    ex = kick_base(0.23, 0.98, -20); ex.update(ftl=(70, 0, 0), pr=(6, -10, 10), ch=(14, -22, 12), hd=(-26, 18, -8),
                                              hl=(0.22, 0.20, 1.36), hr=(0.02, -0.04, 1.40))
    ex["fr"] = reach(ex, "r", (1.0, 0.05, 0.62), leg=True, frac=0.99)
    ex.update(kr=(0.0, -0.3, 1.0), ftr=(10, -20, 0))
    mid = mix(ch2, ex, 0.55); mid["fr"] = lerp3(ch2["fr"], ex["fr"], 0.6)
    over = dict(ex); over["fr"] = tuple(a + b for a, b in zip(ex["fr"], (0.012, 0, 0.01)))
    rc = dict(ch2); rc["fr"] = (0.46, -0.30, 0.74)                          # recolhe pela frente (lado da câmera)
    rc2 = kick_base(0.23, 0.96, -6); rc2.update(ftl=(45, 0, 0), fr=(0.20, -0.26, 0.40), kr=(0.9, -0.4, 0.45), ftr=(30, 20, 0))
    low = kick_base(0.21, 0.95, -4); low.update(ftl=(30, 0, 0), fr=(-0.12, -0.20, 0.22), kr=(1.0, -0.4, 0.2), ftr=(35, 10, 0))
    set1 = kick_base(0.14, 0.94, -2); set1.update(ftl=(20, 0, 0), fr=(-0.24, -0.16, GND + 0.03), ftr=(38, 5, 0))
    return [(1, G), (3, sh, "io"), (5, ch1, "out"), (7, ch2, "out"), (9, mid, "in"), (11, ex, "out"),
            (13, over, "lin"), (15, ex, "io"), (17, mix(ex, rc, 0.5), "io"), (19, rc, "io"), (21, rc2, "io"),
            (23, low, "io"), (25, set1, "io"), (27, mix(set1, G, 0.4), "io"), (29, mix(set1, G, 0.7), "io"),
            (31, mix(set1, G, 0.9), "io"), (33, mix(set1, G, 0.98), "io"), (35, G, "io")]


def act_hit_high():
    imp = add(G, pel=(-0.08, 0, -0.015), pr=(0, -8, 0), ch=(0, -20, 0), hd=(0, -32, 0),
              hl=(-0.12, 0.02, 0.08), hr=(-0.12, 0, 0.10), fl=(-0.03, 0, 0))
    mx_ = add(imp, pel=(-0.02, 0, 0), ch=(0, -6, 0), hd=(0, -8, 0), hl=(-0.03, 0.02, 0.03), hr=(-0.03, 0, 0.03))
    return [(1, G), (3, imp, "out"), (5, mx_, "out"), (7, mix(mx_, G, 0.35), "io"), (9, mix(mx_, G, 0.65), "io"),
            (11, mix(mx_, G, 0.9), "io"), (13, G, "io")]


def act_hit_low():
    imp = add(G, pel=(-0.09, 0, -0.04), pr=(0, 14, 0), ch=(0, 22, 0), hd=(0, 10, 0),
              hl=(-0.14, -0.02, -0.38), hr=(-0.08, 0.02, -0.34), el=(0.3, 0, 0), fl=(-0.03, 0, 0))
    mx_ = add(imp, pel=(-0.01, 0, -0.01), ch=(0, 5, 0))
    return [(1, G), (3, mix(G, imp, 0.6), "out"), (5, mx_, "out"), (7, mix(mx_, G, 0.3), "io"), (9, mix(mx_, G, 0.6), "io"),
            (11, mix(mx_, G, 0.85), "io"), (13, G, "io")]


BL = P_(G, pel=(-0.04, 0.0, 0.91), ch=(14, 4, -2), hd=(-30, 6, 2),
        hl=(0.34, 0.10, 1.56), el=(0.25, 0.4, -1.0), hr=(0.28, -0.10, 1.52), er=(0.25, -0.4, -1.0))


def act_block():
    return [(1, mix(G, BL, 0.5)), (3, add(BL, pel=(-0.01, 0, -0.005)), "out"), (5, BL, "io")]


def act_crouch():
    br = add(CR, pel=(0, 0, -0.016), ch=(0, 2, 0), hl=(0, 0, -0.014), hr=(0, 0, -0.012))
    keys = []
    for f in range(1, 30, 2):
        s = 0.5 - 0.5 * math.cos(2 * math.pi * (f - 1) / 30)
        keys.append((f, mix(CR, br, s), "lin"))
    return keys


def act_crouch_down():
    return [(1, mix(G, CR, 0.35)), (3, mix(G, CR, 0.78), "out"), (5, CR, "out")]


def act_crouch_block():
    cb = P_(CR, pel=(-0.06, 0.0, 0.54), ch=(14, 12, -2), hd=(-30, -14, 2),
            hl=(0.32, 0.10, 1.22), el=(0.25, 0.4, -1.0), hr=(0.27, -0.10, 1.18), er=(0.25, -0.4, -1.0))
    return [(1, mix(CR, cb, 0.55), "out"), (3, add(cb, pel=(-0.01, 0, -0.008)), "out"), (5, cb, "io")]


def act_crouch_punch():
    a1 = add(CR, pel=(-0.02, 0, 0), ch=(4, 0, 0), hl=(-0.05, 0, -0.01))
    hit = add(CR, pel=(0.06, 0, -0.01), pr=(4, 0, 0), ch=(8, 2, 0), hd=(-10, 0, 0), fl=(0.05, 0, 0))
    hit["hl"] = reach(hit, "l", (1.0, -0.12, 0.0)); hit["el"] = (0.0, 0.3, -1.0); hit["twl"] = -40.0
    mid = mix(a1, hit, 0.5); mid["hl"] = lerp3(a1["hl"], hit["hl"], 0.55)
    over = dict(hit); over["hl"] = tuple(a + b for a, b in zip(hit["hl"], (0.01, 0, 0)))
    return [(1, CR), (3, a1, "out"), (5, mid, "lin"), (7, hit, "out"), (9, over, "lin"),
            (11, mix(hit, CR, 0.45), "io"), (13, mix(hit, CR, 0.8), "io"), (15, CR, "io")]


def act_crouch_kick():
    """rasteira: afunda, mão da frente apoia no chão, perna de trás (perto) varre rente ao chão bem à frente."""
    s0 = P_(CR, pel=(0.04, 0.0, 0.42), pr=(18, 16, 0), ch=(14, 14, -2), hd=(-30, -22, 2),
            fl=(0.14, 0.15, GND), kl=(1.0, 0.25, 0.4), ftl=(12, 0, 0),
            hl=(0.44, 0.16, 0.90), el=(-0.2, 0.5, -1.0), fist=1.0,
            hr=(0.26, -0.14, 0.86), er=(-0.3, -0.55, -1.0),
            fr=(-0.26, -0.30, 0.10), kr=(0.8, -0.6, 0.3), ftr=(40, 20, 0), tor=20.0)
    s1 = P_(s0, pel=(0.07, 0.0, 0.40), fr=(0.30, -0.36, GND + 0.03), kr=(0.5, -0.9, 0.5), ftr=(10, 30, -10), tor=0.0)
    s2 = P_(s0, pel=(0.10, -0.02, 0.38), pr=(16, 12, 0), ch=(14, 12, -2), hd=(-30, -18, 2),
            hl=(0.46, 0.16, 0.82), hr=(0.26, -0.14, 0.80),
            fr=(1.02, -0.26, GND + 0.015), kr=(0.0, -0.4, 1.0), ftr=(0, -20, 0), tor=0.0)
    s3 = P_(s2, fr=(1.05, -0.26, GND + 0.015))
    return [(1, CR), (3, s0, "out"), (5, s1, "in"), (7, s2, "out"), (9, s3, "lin"), (11, s2, "lin"),
            (13, mix(s2, s0, 0.55), "io"), (15, mix(s0, CR, 0.35), "io"), (17, mix(s0, CR, 0.75), "io"), (19, CR, "io")]


# ---------------------------------------------------------------- pulo (o jogo faz a parábola; a bacia fica parada)
UP = P_(G, pel=(0.0, 0.0, 0.96), pr=(22, 2, 0), ch=(14, 4, -2), hd=(-30, -4, 2),
        fl=(0.10, 0.12, 0.10), ftl=(12, 35, 0), kl=(1.0, 0.2, 0.0),
        fr=(-0.10, -0.15, 0.12), ftr=(38, 40, 0), kr=(1.0, -0.4, 0.0),
        hl=(0.36, 0.12, 1.50), hr=(0.20, -0.12, 1.46))
TUCK = P_(UP, pr=(22, 20, 0), ch=(14, 14, -2), hd=(-30, -22, 2),
          fl=(0.22, 0.12, 0.50), ftl=(12, 25, 0), kl=(1.0, 0.2, 0.5),
          fr=(0.06, -0.15, 0.46), ftr=(38, 30, 0), kr=(1.0, -0.4, 0.5),
          hl=(0.42, 0.12, 1.30), hr=(0.26, -0.12, 1.26))
LAND = P_(TUCK, pr=(22, 8, 0), ch=(14, 8, -2), hd=(-30, -10, 2),
          fl=(0.24, 0.12, 0.16), ftl=(12, 15, 0), kl=(1.0, 0.2, 0.15),
          fr=(-0.18, -0.15, 0.18), ftr=(38, 20, 0), kr=(1.0, -0.4, 0.15),
          hl=(0.42, 0.12, 1.40), hr=(0.25, -0.12, 1.36))


def act_jump():
    return [(1, UP), (3, mix(UP, TUCK, 0.25), "out"), (5, mix(UP, TUCK, 0.6), "out"), (7, mix(UP, TUCK, 0.88), "out"),
            (9, TUCK, "out"), (17, add(TUCK, fl=(0, 0, 0.02), fr=(0, 0, 0.02)), "io"),
            (19, mix(TUCK, LAND, 0.3), "io"), (21, mix(TUCK, LAND, 0.6), "io"), (23, mix(TUCK, LAND, 0.85), "io"),
            (25, LAND, "out"), (29, LAND, "lin")]


def act_jump_kick():
    """chute no ar: perna de perto estica para frente e para baixo, a outra recolhe, tronco para trás."""
    c1 = P_(TUCK, pr=(18, 8, 0), ch=(14, 0, -2), fr=(0.20, -0.16, 0.62), kr=(1.0, -0.3, 0.6))
    k = P_(TUCK, pr=(14, -10, 0), ch=(14, -6, -2), hd=(-30, 8, 2),
           fl=(-0.02, 0.14, 0.52), kl=(1.0, 0.2, 0.5),
           hl=(0.30, 0.16, 1.42), hr=(0.08, -0.08, 1.40))
    k["fr"] = reach(k, "r", (1.0, 0.05, -0.55), leg=True, frac=0.99)
    k.update(kr=(0.3, -0.3, 1.0), ftr=(20, -25, 0))
    mid = mix(c1, k, 0.55); mid["fr"] = lerp3(c1["fr"], k["fr"], 0.55)
    return [(1, TUCK), (3, c1, "out"), (5, mid, "in"), (7, k, "out"), (9, add(k, fr=(0.008, 0, -0.004)), "lin"),
            (11, k, "io"), (13, k, "lin"), (15, k, "lin")]


def act_jump_punch():
    """soco no ar: mão da frente (esq.) para frente e para baixo, corpo compacto."""
    a1 = P_(TUCK, ch=(18, 10, -2), hl=(0.30, 0.12, 1.36))
    k = P_(TUCK, pr=(24, 22, 0), ch=(22, 18, -2), hd=(-36, -22, 2), hr=(0.20, -0.12, 1.30))
    k["hl"] = reach(k, "l", (1.0, -0.12, -0.45)); k["el"] = (0.0, 0.3, -1.0); k["twl"] = -40.0
    mid = mix(a1, k, 0.5); mid["hl"] = lerp3(a1["hl"], k["hl"], 0.55)
    return [(1, TUCK), (3, a1, "out"), (5, mid, "lin"), (7, k, "out"), (9, add(k, hl=(0.008, 0, -0.004)), "lin"),
            (11, k, "io"), (13, k, "lin")]


# ---------------------------------------------------------------- queda e levantar (de costas, em arco)
def lying(pel_f, breath=0.0):
    """deitado de costas: cabeça para trás (-f), pernas para frente, joelhos um pouco dobrados."""
    return P_(G, pel=(pel_f, 0.0, 0.17 + breath), pr=(0, -86, 0), ch=(0, 4 + 40 * breath, 0), hd=(0, 6, 0),
              fl=(pel_f + 0.80, 0.18, GND), ftl=(0, -60, 0), kl=(0.0, 0.2, 1.0),
              fr=(pel_f + 0.72, -0.22, GND + 0.02), ftr=(10, -55, 0), kr=(0.1, -0.3, 1.0),
              hl=(pel_f - 0.30, 0.44, 0.07), el=(0.0, 1.0, 0.3), hr=(pel_f - 0.25, -0.46, 0.07), er=(0.0, -1.0, 0.3),
              fist=0.4)


def act_knockdown():
    imp = add(G, pel=(-0.06, 0, 0.0), pr=(0, -10, 0), ch=(0, -16, 0), hd=(0, -24, 0),
              hl=(-0.10, 0.04, 0.10), hr=(-0.10, -0.02, 0.12), el=(0.3, 0, 0))
    st1 = P_(imp, pel=(-0.16, 0.0, 0.90), pr=(22, -14, 0), ch=(14, -18, -2), hd=(-30, -22, 2),
             fl=(0.12, 0.12, GND), fr=(-0.40, -0.15, GND + 0.02), hl=(0.18, 0.20, 1.52), hr=(0.04, -0.20, 1.50), fist=0.6)
    st2 = P_(st1, pel=(-0.26, 0.0, 0.86), pr=(22, -20, 0), fl=(0.00, 0.12, GND + 0.05), fr=(-0.46, -0.15, GND),
             hl=(0.06, 0.30, 1.58), hr=(-0.06, -0.30, 1.56))
    st3 = P_(st2, pel=(-0.34, 0.0, 0.78), pr=(20, -30, 0), ch=(14, -14, -2), fl=(-0.10, 0.12, GND), fr=(-0.50, -0.15, GND),
             kl=(1.0, 0.2, 0.4), kr=(1.0, -0.4, 0.4), hl=(-0.04, 0.36, 1.52), hr=(-0.16, -0.36, 1.50))
    L = lying(-0.86)
    def arc(t):
        """t 0..1: do cambaleio (st3) até bater no chão (deitado)."""
        P = mix(st3, L, t)
        e = math.sin(math.pi * t) * 0.10
        P["pel"] = (P["pel"][0], 0.0, P["pel"][2] + e)
        P["pr"] = (st3["pr"][0] * (1 - t), st3["pr"][1] + (L["pr"][1] - st3["pr"][1]) * t, 0)
        P["fl"] = (P["fl"][0], P["fl"][1], P["fl"][2] + 0.35 * math.sin(math.pi * min(1, t * 1.2)))
        P["fr"] = (P["fr"][0], P["fr"][1], P["fr"][2] + 0.30 * math.sin(math.pi * min(1, t * 1.2)))
        return P
    bounce = add(L, pel=(0.0, 0, 0.06), pr=(0, 5, 0), fl=(0, 0, 0.08), fr=(0, 0, 0.06), hl=(0, 0, 0.05), hr=(0, 0, 0.05))
    keys = [(1, G), (3, imp, "out"), (5, mix(imp, st1, 0.5), "io"), (7, st1, "io"), (9, mix(st1, st2, 0.5), "io"),
            (11, st2, "io"), (13, mix(st2, st3, 0.5), "io"), (15, st3, "io"), (17, add(st3, pel=(-0.02, 0, -0.03)), "io")]
    for k, t in enumerate((0.12, 0.26, 0.41, 0.56, 0.70, 0.83, 0.93, 1.0)):
        keys.append((19 + 2 * k, arc(t), "lin"))
    keys += [(35, bounce, "out"), (37, mix(bounce, L, 0.6), "in"), (39, L, "out"), (41, L, "io")]
    for f in range(45, 70, 4):
        keys.append((f, lying(-0.86, 0.006 * ((f // 4) % 2)), "io"))
    if keys[-1][0] != 69: keys.append((69, L, "io"))
    return keys


def act_getup():
    L = lying(-0.86)
    sit = P_(L, pel=(-0.82, 0.0, 0.20), pr=(0, -40, 0), ch=(0, 10, 0), hd=(0, 0, 0),
             fl=(-0.30, 0.18, GND), kl=(0.3, 0.2, 1.0), ftl=(10, -10, 0),
             fr=(-0.38, -0.24, GND), kr=(0.3, -0.3, 1.0), ftr=(30, -10, 0),
             hl=(-1.08, 0.40, 0.08), el=(-0.6, 0.6, 0.2), hr=(-1.05, -0.42, 0.08), er=(-0.6, -0.6, 0.2), fist=0.4)
    # ajoelhado: joelho de trás (dir.) no chão, pé da frente (esq.) plantado, mão de trás apoiada
    kneel = P_(CR, pel=(-0.78, 0.0, 0.50), pr=(20, 18, 0), ch=(14, 16, -2), hd=(-30, -22, 2),
               fl=(-0.48, 0.14, GND), ftl=(12, 0, 0), kl=(1.0, 0.2, 0.3),
               fr=(-1.18, -0.18, 0.10), ftr=(38, -70, 0), tor=50.0, kr=(0.2, -0.3, -1.0),
               hl=(-0.42, 0.20, 0.78), el=(-0.3, 0.5, -1.0), hr=(-0.58, -0.30, 0.12), er=(-0.8, -0.5, 0.2), fist=0.6)
    crouch = add(CR, pel=(-0.75, 0, 0.02), fl=(-0.75, 0, 0), fr=(-0.75, 0, 0), hl=(-0.75, 0, 0), hr=(-0.75, 0, 0))
    stand = add(G, pel=(-0.75, 0, 0), fl=(-0.75, 0, 0), fr=(-0.75, 0, 0), hl=(-0.75, 0, 0), hr=(-0.75, 0, 0))
    k_up = mix(kneel, crouch, 0.5)
    k_up["fr"] = (-1.08, -0.18, 0.15)
    return [(1, L), (3, mix(L, sit, 0.35), "io"), (5, mix(L, sit, 0.7), "io"), (7, sit, "out"),
            (9, mix(sit, kneel, 0.3), "io"), (11, mix(sit, kneel, 0.55), "io"), (13, mix(sit, kneel, 0.8), "io"), (15, kneel, "out"),
            (17, mix(kneel, k_up, 0.6), "io"), (19, k_up, "io"), (21, mix(k_up, crouch, 0.7), "io"), (23, crouch, "io"),
            (25, mix(crouch, stand, 0.4), "io"), (27, mix(crouch, stand, 0.75), "io"), (29, mix(crouch, stand, 0.93), "io"), (31, stand, "io")]


# ---------------------------------------------------------------- vitória e intro
def act_victory():
    wide = P_(G, pel=(0.0, 0.0, 0.95), pr=(26, -2, 0), ch=(14, -10, 0), hd=(-34, -18, 0),
              fl=(0.24, 0.16, GND), fr=(-0.26, -0.18, GND),
              hl=(0.30, 0.62, 2.00), el=(-0.3, 0.6, -0.6), hr=(0.10, -0.66, 1.96), er=(-0.3, -0.6, -0.6),
              fist=0.0, claw=1.0, wl=(0, -20, 0), wr=(0, -20, 0))
    gather = P_(G, pel=(0.0, 0.0, 0.90), ch=(14, 20, 0), hd=(-30, -22, 2),
                hl=(0.30, 0.08, 1.12), el=(-0.3, 0.5, -0.6), hr=(0.22, -0.10, 1.08), er=(-0.3, -0.5, -0.6))
    return [(1, G), (3, mix(G, gather, 0.6), "io"), (5, gather, "out"), (7, add(gather, pel=(0, 0, -0.01)), "io"),
            (9, mix(gather, wide, 0.25), "in"), (11, mix(gather, wide, 0.5), "lin"), (13, mix(gather, wide, 0.75), "lin"),
            (15, wide, "out"), (19, add(wide, hl=(0, 0.01, 0.015), hr=(0, -0.01, 0.015), ch=(0, -1, 0)), "io"),
            (23, wide, "io"), (27, add(wide, hl=(0, 0.01, 0.015), hr=(0, -0.01, 0.015)), "io"), (29, wide, "io")]


def act_intro():
    """ergue-se do chão como árvore (agachado com as garras na terra), abre os galhos e fecha na guarda."""
    i0 = P_(CR, pel=(-0.04, 0.0, 0.46), pr=(20, 30, 0), ch=(14, 34, -2), hd=(-30, 10, 2),
            hl=(0.42, 0.24, 0.10), el=(-0.5, 0.6, 0.2), hr=(0.30, -0.28, 0.10), er=(-0.5, -0.6, 0.2),
            fist=0.0, claw=1.0)
    i1 = P_(G, pel=(-0.02, 0.0, 0.80), pr=(20, 14, 0), ch=(14, 18, -2), hd=(-30, -8, 2),
            hl=(0.32, 0.40, 0.96), el=(-0.6, 0.6, -0.2), hr=(0.20, -0.44, 0.92), er=(-0.6, -0.6, -0.2),
            fist=0.0, claw=1.0)
    roar = P_(G, pel=(-0.02, 0.0, 0.95), pr=(24, -4, 0), ch=(14, -12, 0), hd=(-32, -24, 0),
              hl=(0.18, 0.66, 1.86), el=(-0.3, 0.5, -0.8), hr=(0.04, -0.70, 1.80), er=(-0.3, -0.5, -0.8),
              fist=0.0, claw=1.0, wl=(0, -20, 0), wr=(0, -20, 0))
    return [(1, i0), (3, add(i0, pel=(0, 0, 0.01)), "io"), (5, mix(i0, i1, 0.3), "io"), (7, mix(i0, i1, 0.65), "io"),
            (9, i1, "io"), (11, mix(i1, roar, 0.3), "io"), (13, mix(i1, roar, 0.6), "lin"), (15, mix(i1, roar, 0.85), "lin"),
            (17, roar, "out"), (19, add(roar, hl=(0, 0.02, 0.03), hr=(0, -0.02, 0.03), ch=(0, -2, 0)), "io"),
            (21, mix(roar, G, 0.22), "io"), (23, mix(roar, G, 0.45), "io"), (25, mix(roar, G, 0.68), "io"),
            (27, mix(roar, G, 0.87), "io"), (29, mix(roar, G, 0.97), "io"), (31, G, "io")]


# ---------------------------------------------------------------- especial (Semente / Muralha): uma ação só
def act_special():
    """q0 guarda; q1-q2 junta as mãos e ergue o joelho de perto (pisada); q3 PISA forte; q4-q8 afunda para
    ajoelhar com as mãos descendo; q9 (lancar) mãos cravam na terra; q9-q13 ajoelhado plantando (mão de perto
    enterra a semente); q14-q18 levanta de volta à guarda."""
    g1 = P_(G, pel=(0.20, 0.08, 0.95), pr=(22, 0, 0), ch=(14, 2, -2), hd=(-30, -10, 2),
            hl=(0.34, 0.06, 1.30), el=(-0.3, 0.5, -1.0), hr=(0.30, -0.06, 1.28), er=(-0.3, -0.5, -1.0),
            fr=(-0.12, -0.15, 0.30), kr=(1.0, -0.4, 0.4), ftr=(38, 10, 0), fist=0.5, claw=0.5)
    g2 = P_(g1, pel=(0.25, 0.09, 0.97), ch=(14, -4, -2), hd=(-30, -6, 2),
            hl=(0.32, 0.06, 1.20), hr=(0.28, -0.06, 1.18),
            fr=(-0.02, -0.16, 0.52), kr=(1.0, -0.3, 0.6), ftr=(38, 15, 0), fist=0.0, claw=1.0)
    stomp = P_(g2, pel=(0.10, 0.0, 0.86), pr=(22, 14, 0), ch=(14, 14, -2), hd=(-30, -16, 2),
               hl=(0.38, 0.10, 1.06), hr=(0.34, -0.10, 1.04), el=(-0.4, 0.5, -0.8), er=(-0.4, -0.5, -0.8),
               fr=(-0.08, -0.20, GND), kr=(1.0, -0.4, 0.1), ftr=(38, 0, 0))
    # ajoelhado: joelho de trás (perto) no chão, pé da frente plantado, mãos espalmadas no chão à frente
    kn = P_(CR, pel=(0.08, 0.0, 0.48), pr=(20, 40, 0), ch=(14, 30, -2), hd=(-30, -48, 2),
            fl=(0.38, 0.14, GND), kl=(1.0, 0.2, 0.3), ftl=(12, 0, 0),
            fr=(-0.42, -0.18, 0.10), ftr=(38, -70, 0), tor=50.0, kr=(0.2, -0.3, -1.0),
            hl=(0.80, 0.18, 0.08), el=(-0.8, 0.6, 0.5), hr=(0.74, -0.20, 0.06), er=(-0.8, -0.6, 0.5),
            wl=(0, -55, 0), wr=(0, -55, 0), fist=0.0, claw=1.0)
    d4 = mix(stomp, kn, 0.18); d4["hl"] = (0.48, 0.12, 0.90); d4["hr"] = (0.44, -0.12, 0.88)
    d5 = mix(stomp, kn, 0.38); d5["hl"] = (0.58, 0.14, 0.74); d5["hr"] = (0.54, -0.14, 0.72)
    d6 = mix(stomp, kn, 0.60); d6["hl"] = (0.66, 0.16, 0.57); d6["hr"] = (0.62, -0.16, 0.55)
    d7 = mix(stomp, kn, 0.80); d7["hl"] = (0.73, 0.17, 0.40); d7["hr"] = (0.68, -0.18, 0.38)
    d8 = mix(stomp, kn, 0.94); d8["hl"] = (0.78, 0.18, 0.23); d8["hr"] = (0.72, -0.19, 0.21)
    sq = add(kn, pel=(0, 0, -0.025), ch=(0, 4, 0), hr=(0.01, 0, -0.02))           # crava/enterra (mão de perto afunda)
    pl = add(kn, pel=(0, 0, -0.015), ch=(0, 2, 0), hr=(0.02, 0, -0.025))
    def up(t):
        u = mix(mix(kn, CR, min(1, t / 0.55)), G, max(0, (t - 0.55) / 0.45))
        u["hl"] = lerp3(kn["hl"], G["hl"], t); u["hr"] = lerp3(kn["hr"], G["hr"], t)
        u["fist"] = min(1.0, t * 1.5); u["claw"] = max(0.0, 1 - t * 1.5)
        return u
    pl2 = add(kn, hr=(0.0, 0, 0.02))
    return [(1, G), (3, g1, "io"), (5, g2, "out"), (7, stomp, "in"), (9, d4, "out"), (11, d5, "lin"), (13, d6, "lin"),
            (15, d7, "lin"), (17, d8, "lin"), (19, sq, "in"), (21, pl, "out"), (23, kn, "io"), (25, pl2, "io"),
            (27, up(0.10), "io"), (29, up(0.26), "io"), (31, up(0.44), "io"), (33, up(0.62), "io"), (35, up(0.82), "io"), (37, G, "io")]


ACTS = {
    "idle": act_idle, "walk_fwd": lambda: walk(30, 1.17 / 30),
    "walk_back": lambda: walk(32, -0.99 / 32, back=True),
    "jab": act_jab, "cross": act_cross, "kick_front": act_kick_front, "kick_round": act_kick_round,
    "hit_high": act_hit_high, "hit_low": act_hit_low, "block": act_block,
    "knockdown": act_knockdown, "getup": act_getup, "victory": act_victory, "intro": act_intro,
    "crouch": act_crouch, "crouch_down": act_crouch_down, "crouch_block": act_crouch_block,
    "crouch_punch": act_crouch_punch, "crouch_kick": act_crouch_kick,
    "jump": act_jump, "jump_kick": act_jump_kick, "jump_punch": act_jump_punch, "special": act_special,
}
LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}


def main():
    global rig
    src = arg("src", SRC)
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    for b in arm.data.bones: b.inherit_scale = "FULL"
    rig = Rig(arm)
    names = ONLY or list(ACTS)
    for n in names:
        keys = ACTS[n]()
        act = make_action(rig, n, keys)
        for k in list(act.keys()):
            del act[k]
        if n == "special": act["evento"] = {"lancar": 9}
        print("ACT", n, act.frame_range[:], len(range(int(act.frame_range[0]), int(act.frame_range[1]) + 1, 2)))
    # nenhum canal de escala em nenhuma ação (sem smear)
    for a in bpy.data.actions:
        if a.name in ACTS:
            for sl in a.slots:
                cb = g["action_get_channelbag_for_slot"](a, sl)
                for c in list(cb.fcurves):
                    if c.data_path.endswith(".scale"): cb.fcurves.remove(c)
    arm.animation_data.action = None
    bpy.ops.file.make_paths_absolute()
    os.makedirs(os.path.dirname(OUTB), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUTB)
    print("SALVO", OUTB)


main()
