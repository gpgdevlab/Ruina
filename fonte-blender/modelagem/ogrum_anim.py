"""Ogrum — todas as 23 ações da luta arcade, poses-chave à mão com IK (ogrum_anim_core).
uso: /home/ruina/bvenv/bin/python ogrum_anim.py [-- --only a,b]
Abre out/ogrum/o_geo.blend (ou o_final.blend se --only), cria as actions e grava out/ogrum/o_final.blend.

Jeito de lutar do Ogrum: colosso pesado, guarda baixa com o pé ESQUERDO à frente, antebraço esquerdo de escudo e o
punho-bigorna direito engatilhado na cintura; tronco curvado, cabeça afundada. Golpes amplos e lentos, pisadas fortes.
Regra da câmera: câmera do lado -X (lado direito dele); golpes rápidos com o braço/perna esquerda (o tronco abre
para a câmera); os golpes do punho-bigorna (direito) vêm por cima/de frente, de perfil, sem virar as costas.
Propriedade "brilho" (objeto Ogrum) multiplica a emissão de todos os materiais (drivers): intro acende as
rachaduras, especial deixa o magma mais forte.
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion
sys.path.insert(0, "/home/ruina/work/scripts")
from ogrum_anim_core import *          # Rig, make_action-like helpers, ease, expand, sample, mix, add, FIST, CLAW

OUT = "/home/ruina/work/out/ogrum/"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = []
if "--only" in ARGS: ONLY = ARGS[ARGS.index("--only") + 1].split(",")
ANK = 0.102


def sf(P, df=0.0, dl=0.0, du=0.0, keys=("pel", "hl", "hr", "fl", "fr")):
    """translada a pose inteira (bacia + alvos de IK)."""
    Q2 = dict(P)
    for k in keys:
        f, l, u = Q2[k]; Q2[k] = (f + df, l + dl, u + du)
    return Q2


def S(base, **kw):
    P = dict(base); P.update(kw); return P


# ============================================================ pose base: guarda
ST = {
    "pel": (0.0, 0.0, 0.955), "pr": (30, 7, 0), "ch": (6, 20, -3), "hd": (-8, -22, 0),
    "fl": (0.30, 0.16, ANK), "ftl": (14, 0, 0), "kl": (1.0, 0.35, 0.0), "tol": 0.0,
    "fr": (-0.32, -0.25, ANK), "ftr": (42, 0, 0), "kr": (1.0, -0.7, 0.0), "tor": 0.0,
    "hl": (0.40, 0.14, 1.36), "el": (-0.3, 0.75, -0.8),
    "hr": (0.22, -0.37, 1.06), "er": (-0.45, -0.7, -0.5),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 20, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0, "brilho": 1.0,
}
# agachado (guarda baixa)
CR = S(ST, pel=(-0.02, 0.0, 0.52), pr=(30, 26, 0), ch=(6, 28, -2), hd=(-6, -44, 0),
       fl=(0.36, 0.20, ANK), ftl=(14, 0, 0), kl=(1.0, 0.5, 0.2),
       fr=(-0.34, -0.30, ANK + 0.02), ftr=(42, 22, 0), tor=22.0, kr=(1.0, -0.8, 0.0),
       hl=(0.44, 0.16, 0.96), el=(-0.3, 0.75, -0.8), hr=(0.32, -0.36, 0.64), er=(-0.4, -0.7, -0.5))


def moves():
    M = {}
    EXTRA = {}
    # ------------------------------------------------------------------ idle: respiração pesada de fole
    inh = add(ST, pel=(-0.006, 0, -0.018), ch=(0, -3, 0), hd=(0, 2, 0), hl=(0.0, 0, 0.022), hr=(0.0, 0, 0.012),
              cvl=(0, 0, -4), cvr=(0, 0, 4))
    M["idle"] = [(1, ST), (11, add(ST, pel=(0, 0, 0.006)), "io"), (19, inh, "io"), (33, ST, "io")]
    # ------------------------------------------------------------------ andar (pisadas de colosso, no lugar)
    def walk(back=False):
        N = 24; STR = 0.50
        def ex(f, P):
            ph = ((f - 1) % N) / N
            out = dict(P)
            for s, (sw0, sw1), base in (("l", (0.0, 0.36), ST["fl"]), ("r", (0.5, 0.86), ST["fr"])):
                a0 = sw0 if not back else (sw0 + 0.5) % 1.0
                a1 = a0 + (sw1 - sw0)
                q = (ph - a0) % 1.0; dur = a1 - a0
                if q < dur:        # balanço: pé sobe e vai para a frente (ou para trás)
                    t = q / dur; e = t * t * (3 - 2 * t)
                    df = (-STR / 2 + STR * e); du = 0.13 * math.sin(math.pi * t) ** 1.2
                    pitch = -12 * math.sin(math.pi * t) if not back else 10 * math.sin(math.pi * t)
                else:              # apoio: desliza linearmente (o jogo move o corpo)
                    t = (q - dur) / (1 - dur)
                    df = STR / 2 - STR * t; du = 0.0; pitch = 0.0
                if back: df = -df
                out["f" + s] = (base[0] + df, base[1], base[2] + du)
                ft = P["ft" + s]; out["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
            # pisada: a bacia afunda no impacto de cada pé e o tronco balança para o lado do apoio
            sl = [0.36, 0.86] if not back else [0.86, 0.36]
            dip = sum(math.exp(-(((ph - c + 0.5) % 1.0 - 0.5) / 0.07) ** 2) for c in sl)
            sway = math.sin(2 * math.pi * (ph - 0.18))
            pel = P["pel"]
            out["pel"] = (pel[0], pel[1] + 0.025 * sway, pel[2] - 0.035 * dip + 0.012 * (1 - dip))
            pr = P["pr"]; out["pr"] = (pr[0] + 4 * sway, pr[1], pr[2] - 5 * sway)
            ch = P["ch"]; out["ch"] = (ch[0] - 5 * sway, ch[1] + 3 * dip, ch[2] + 3 * sway)
            for k, amp in (("hl", 0.02), ("hr", 0.035)):
                h = P[k]; out[k] = (h[0] + amp * sway * (1 if k == "hr" else -1), h[1], h[2] - 0.03 * dip)
            return out
        return ex
    EXTRA["walk_fwd"] = walk(False)
    EXTRA["walk_back"] = walk(True)
    M["walk_fwd"] = [(1, ST), (25, ST, "lin")]
    wb = S(ST, ch=(6, 12, -3), hd=(-8, -14, 0), hl=(0.36, 0.14, 1.44), hr=(0.20, -0.33, 1.18))
    M["walk_back"] = [(1, wb), (25, wb, "lin")]
    # ------------------------------------------------------------------ jab / cross / kick_front / kick_round
    # (refeitos 17/12, rodada "golpes naturais": preparação, giro de quadril/ombro, peso e recolhida)
    M.update(golpes_ogrum())
    # ------------------------------------------------------------------ hit_high / hit_low / block
    hh = S(ST, pel=(-0.07, 0.0, 0.95), pr=(36, -6, 0), ch=(14, -14, 6), hd=(-4, 18, 10),
           hl=(0.30, 0.24, 1.46), hr=(0.08, -0.42, 1.12))
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (6, add(hh, pel=(-0.01, 0, 0)), "lin"), (9, mix(hh, ST, 0.5), "io"), (13, ST, "io")]
    hlw = S(ST, pel=(-0.06, 0.0, 0.92), pr=(30, 18, 0), ch=(4, 40, 0), hd=(-6, -40, 0),
            hl=(0.30, 0.18, 1.12), hr=(0.20, -0.30, 0.94))
    M["hit_low"] = [(1, ST), (3, hlw, "out3"), (6, add(hlw, pel=(-0.01, 0, 0)), "lin"), (9, mix(hlw, ST, 0.5), "io"), (13, ST, "io")]
    bl = S(ST, pel=(-0.04, 0.0, 0.94), pr=(30, 4, 0), ch=(12, 8, -3), hd=(-6, -4, 0),
           hl=(0.36, 0.12, 1.62), el=(0.0, 0.7, -1.0), twl=-40.0,
           hr=(0.32, -0.20, 1.36), er=(-0.1, -0.8, -0.6))
    M["block"] = [(1, mix(ST, bl, 0.5), "out"), (3, bl, "out"), (5, add(bl, pel=(-0.008, 0, 0)), "io")]
    # ------------------------------------------------------------------ knockdown (cai de costas) / getup
    kd1 = S(ST, pel=(-0.14, 0.0, 0.92), pr=(36, -16, 0), ch=(10, -24, 0), hd=(0, 20, 0),
            hl=(0.10, 0.40, 1.50), el=(-0.4, 0.8, 0.2), hr=(-0.05, -0.52, 1.30), er=(-0.4, -0.8, 0.2),
            fl=(0.36, 0.16, 0.20), ftl=(14, -20, 0), fr=(-0.30, -0.25, ANK))
    kd2 = S(kd1, pel=(-0.42, 0.0, 0.58), pr=(20, -45, 0), ch=(4, -10, 0), hd=(0, 30, 0),
            fl=(0.20, 0.17, 0.32), kl=(0.4, 0.3, 1.0), fr=(-0.10, -0.24, 0.16), kr=(0.4, -0.3, 1.0),
            hl=(-0.62, 0.50, 0.60), hr=(-0.70, -0.55, 0.55))
    lie = {"pel": (-0.62, 0.0, 0.22), "pr": (0, -84, 0), "ch": (0, 6, 0), "hd": (0, 24, 0),
           "fl": (0.30, 0.20, 0.11), "ftl": (10, -70, 0), "kl": (0.0, 0.3, 1.0), "tol": 0.0,
           "fr": (0.26, -0.24, 0.11), "ftr": (-10, -70, 0), "kr": (0.0, -0.3, 1.0), "tor": 0.0,
           "hl": (-0.80, 0.62, 0.10), "el": (0.0, 0.6, 1.0), "hr": (-0.84, -0.64, 0.10), "er": (0.0, -0.6, 1.0),
           "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
           "fist": 0.6, "fistr": 1.0, "claw": 0.0, "brilho": 1.0}
    bounce = add(lie, pel=(0, 0, 0.05), hd=(0, -8, 0), fl=(0, 0, 0.10), fr=(0, 0, 0.06))
    M["knockdown"] = [(1, ST), (4, kd1, "out"), (9, kd2, "in"), (13, lie, "in"), (16, bounce, "out"),
                      (19, lie, "in"), (25, add(lie, hd=(0, 4, 0)), "io")]
    g1 = S(lie, pel=(-0.60, 0.0, 0.26), pr=(0, -40, 0), ch=(-8, 30, 0), hd=(0, -10, 0),
           fl=(0.05, 0.22, 0.11), ftl=(10, -10, 0), kl=(0.5, 0.3, 1.0), fr=(0.12, -0.24, 0.11), ftr=(-10, -20, 0),
           hl=(-0.80, 0.50, 0.12), hr=(-0.72, -0.48, 0.12), er=(-0.6, -0.6, 0.4))
    g2 = S(g1, pel=(-0.52, 0.0, 0.40), pr=(20, 10, 0), ch=(6, 30, 0), hd=(-4, -30, 0),
           fl=(-0.20, 0.24, 0.10), ftl=(10, 10, 0), kl=(1.0, 0.4, 0.4),
           fr=(-0.62, -0.22, 0.06), ftr=(30, 60, 0), tor=50.0, kr=(0.0, -0.3, -1.0),
           hr=(-0.14, -0.40, 0.10), er=(-0.6, -0.7, 0.3), hl=(-0.10, 0.36, 0.62))
    g3 = S(ST, pel=(-0.36, 0.0, 0.66), pr=(28, 30, 0), ch=(6, 30, 0), hd=(-6, -44, 0),
           fl=(-0.08, 0.18, ANK), fr=(-0.64, -0.26, ANK), ftr=(42, 10, 0),
           hl=(-0.10, 0.22, 1.00), hr=(0.0, -0.40, 0.62))
    end = sf(ST, df=-0.34)
    M["getup"] = [(1, lie), (6, g1, "io"), (12, g2, "io"), (18, g3, "io"), (24, mix(g3, end, 0.7), "io"), (28, end, "out"),
                  (31, end, "lin")]
    # ------------------------------------------------------------------ victory: punho contra punho (faíscas)
    v0 = S(ST, pel=(-0.02, 0.0, 0.99), pr=(34, 2, 0), ch=(14, 8, 0), hd=(-6, -10, 0),
           hl=(0.36, 0.30, 1.40), el=(-0.6, 0.7, -0.4), hr=(0.36, -0.42, 1.40), er=(-0.6, -0.7, -0.4))
    vbang = S(v0, hl=(0.42, 0.02, 1.36), hr=(0.42, -0.12, 1.36), ch=(14, 14, 0), pel=(0.0, 0.0, 0.96), brilho=1.5)
    vtop = S(ST, pel=(-0.04, 0.0, 1.02), pr=(36, -4, 0), ch=(22, -10, 4), hd=(-10, -2, 0),
             hr=(0.10, -0.36, 2.10), er=(-0.5, -0.7, 0.2), wr=(0, -20, 0),
             hl=(0.34, 0.30, 1.16), el=(-0.6, 0.7, -0.4), fl=(0.30, 0.18, ANK), brilho=1.3)
    M["victory"] = [(1, ST), (6, v0, "io"), (9, vbang, "in3"), (12, add(v0, brilho=0.2), "out"), (15, vbang, "in3"),
                    (18, add(v0, brilho=0.2), "out"), (21, vbang, "in3"), (26, mix(vbang, vtop, 0.5), "io"),
                    (31, vtop, "out"), (38, add(vtop, hr=(0, 0, 0.02)), "io"), (45, vtop, "io")]
    # ------------------------------------------------------------------ intro: estátua de forja que desperta
    i0 = S(CR, pel=(-0.02, 0.0, 0.50), pr=(26, 34, 0), ch=(4, 30, 0), hd=(0, 22, 0),
           fl=(0.32, 0.20, ANK), kl=(1.0, 0.3, 0.3),
           fr=(-0.36, -0.24, 0.10), ftr=(30, 80, 0), tor=60.0, kr=(0.6, -0.3, -1.0),
           hr=(0.36, -0.30, 0.10), er=(-0.6, -0.7, 0.3), wr=(0, -10, 0),
           hl=(0.34, 0.26, 0.68), el=(-0.4, 0.8, -0.2), brilho=0.0)
    i1 = add(i0, hd=(0, -20, 0), brilho=0.35)
    i2 = S(ST, pel=(-0.04, 0.0, 0.80), pr=(30, 22, 0), ch=(10, 18, 0), hd=(-8, -24, 0),
           fr=(-0.34, -0.25, ANK), ftr=(42, 0, 0), hr=(0.30, -0.40, 0.70), hl=(0.36, 0.20, 1.10), brilho=0.8)
    roar = S(ST, pel=(-0.04, 0.0, 1.00), pr=(32, -6, 0), ch=(20, -16, 0), hd=(-6, -24, 0),
             hl=(0.24, 0.40, 1.52), el=(-0.5, 0.7, -0.6), hr=(0.24, -0.52, 1.50), er=(-0.5, -0.7, -0.6), brilho=1.5)
    stomp = S(ST, pel=(0.0, 0.0, 0.92), brilho=1.2)
    M["intro"] = [(1, i0), (5, i0, "lin"), (9, i1, "io"), (13, add(i1, brilho=0.15), "io"), (19, i2, "io"),
                  (24, roar, "out"), (28, add(roar, ch=(2, -2, 0), brilho=0.1), "io"), (32, stomp, "in"),
                  (35, add(stomp, pel=(0, 0, 0.02), brilho=-0.2), "out"), (39, ST, "io")]
    # ------------------------------------------------------------------ crouch / crouch_down / crouch_block
    br = add(CR, pel=(0, 0, -0.014), ch=(0, 3, 0), hl=(0, 0, -0.012), hr=(0, 0, -0.01), cvl=(0, 0, -3), cvr=(0, 0, 3))
    M["crouch"] = [(1, CR), (17, br, "io"), (33, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.35)), (3, mix(ST, CR, 0.8), "out"), (5, add(CR, pel=(0, 0, -0.02)), "out")]
    cb = S(CR, pel=(-0.05, 0.0, 0.51), ch=(12, 30, 0), hd=(-6, -46, 0),
           hl=(0.36, 0.10, 1.04), el=(0.0, 0.7, -1.0), twl=-40.0, hr=(0.34, -0.20, 0.84), er=(-0.1, -0.8, -0.6))
    M["crouch_block"] = [(1, mix(CR, cb, 0.55), "out"), (3, add(cb, pel=(-0.01, 0, -0.008)), "out"), (5, cb, "io")]
    # ------------------------------------------------------------------ crouch_punch: direto baixo com a esquerda
    cpa = add(CR, ch=(6, 0, 0), hl=(-0.08, 0, -0.02))
    cph = S(CR, pel=(0.06, 0.0, 0.50), pr=(22, 24, 0), ch=(-12, 22, 2), hd=(4, -42, 0),
            hl=(1.00, 0.10, 0.74), el=(0.0, 0.6, -1.0), twl=-60.0, hr=(0.30, -0.34, 0.72))
    # rodada "corpo normal" (17/12): quadro de passagem entre a preparação e o impacto, chaves nos quadros ímpares
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, mix(cpa, cph, 0.5), "lin"), (7, cph, "out3"),
                         (9, add(cph, hl=(0.02, 0, 0)), "lin"),
                         (11, mix(cph, CR, 0.4), "io"), (13, mix(cph, CR, 0.85), "io"), (15, CR, "io")]
    # ------------------------------------------------------------------ crouch_kick: rasteira com bigorna no chão
    s0 = S(CR, pel=(-0.04, 0.0, 0.46), pr=(30, 34, 6), ch=(6, 32, 0), hd=(-4, -52, 0),
           hr=(0.30, -0.34, 0.10), er=(-0.6, -0.7, 0.3), wr=(0, -20, 0),
           fl=(0.20, 0.22, 0.12), kl=(1.0, 0.4, 0.4), fr=(-0.40, -0.30, 0.10), ftr=(40, 40, 0), tor=40.0,
           hl=(0.30, 0.26, 0.80))
    s1 = S(s0, fl=(0.62, 0.32, 0.12), ftl=(30, 0, -20), kl=(0.6, 0.6, 0.8), pel=(0.0, 0.0, 0.44))
    s2 = S(s0, pel=(0.04, 0.0, 0.40), pr=(26, 36, 8), ch=(4, 34, 2), hd=(-4, -56, 0),
           fl=(1.18, 0.20, 0.11), ftl=(20, -40, -10), kl=(0.2, 0.4, 1.0), tol=-10.0,
           hr=(0.34, -0.34, 0.10), hl=(0.12, 0.32, 0.74))
    s3 = add(s2, fl=(-0.02, -0.10, 0.0))
    M["crouch_kick"] = [(1, CR), (4, s0, "out"), (7, s1, "in"), (9, s2, "out"), (11, s3, "lin"), (13, add(s3, fl=(-0.04, -0.03, 0)), "lin"),
                        (17, mix(s3, s0, 0.6), "io"), (20, mix(s0, CR, 0.6), "io"), (23, CR, "io")]
    # ------------------------------------------------------------------ jump / jump_kick / jump_punch (raiz parada)
    jup = S(ST, pel=(0.0, 0.0, 0.98), pr=(24, 4, 0), ch=(10, 8, 0), hd=(-6, -12, 0),
            fl=(0.10, 0.18, 0.20), ftl=(14, 40, 0), kl=(1.0, 0.2, 0.2), fr=(-0.12, -0.24, 0.16), ftr=(30, 45, 0),
            kr=(1.0, -0.4, 0.2), hl=(0.36, 0.22, 1.56), el=(-0.3, 0.7, -0.4), hr=(0.20, -0.40, 1.40), er=(-0.4, -0.7, -0.3))
    tuck = S(jup, pr=(24, 22, 0), ch=(10, 24, 0), hd=(-6, -34, 0),
             fl=(0.20, 0.20, 0.54), ftl=(14, 30, 0), kl=(1.0, 0.2, 0.6), fr=(0.02, -0.26, 0.46), ftr=(30, 30, 0),
             kr=(1.0, -0.3, 0.6), hl=(0.42, 0.18, 1.24), hr=(0.30, -0.38, 1.04))
    land = S(tuck, pr=(26, 10, 0), ch=(8, 16, 0), hd=(-6, -18, 0), fl=(0.22, 0.18, 0.22), ftl=(14, 10, 0),
             fr=(-0.20, -0.25, 0.18), ftr=(36, 10, 0), hl=(0.44, 0.24, 1.34), hr=(0.26, -0.42, 1.18))
    M["jump"] = [(1, jup), (5, mix(jup, tuck, 0.6), "out"), (9, tuck, "out"), (17, add(tuck, fl=(0, 0, 0.02), fr=(0, 0, 0.02)), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    jkc = S(tuck, fl=(0.36, 0.18, 0.62), kl=(1.0, 0.2, 0.8), pr=(20, 6, 0), ch=(10, 10, 0))
    jkk = S(tuck, pel=(-0.04, 0.0, 0.98), pr=(18, -8, 0), ch=(12, 4, 0), hd=(-6, -8, 0),
            fl=(0.86, 0.14, 0.36), ftl=(10, -30, 0), kl=(0.3, 0.2, 1.0), tol=-10.0,
            fr=(-0.06, -0.26, 0.50), hl=(0.30, 0.32, 1.42), el=(-0.4, 0.8, -0.4), hr=(-0.04, -0.44, 1.22))
    M["jump_kick"] = [(1, tuck), (3, jkc, "out"), (5, mix(jkc, jkk, 0.7), "out3"), (7, jkk, "out"),
                      (11, add(jkk, fl=(0.01, 0, -0.01)), "lin"), (15, add(jkk, fl=(0.0, 0, -0.01)), "lin")]
    jpa = S(tuck, hr=(0.04, -0.34, 1.50), er=(-0.6, -0.6, 0.4), ch=(18, 4, 4), wr=(0, -30, 0))
    jph = S(tuck, pr=(16, 24, 0), ch=(0, 30, -4), hd=(-2, -40, 0),
            hr=(0.78, -0.22, 0.74), er=(-0.3, -0.8, 0.4), wr=(0, 10, 0), hl=(0.14, 0.32, 1.20))
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (5, mix(jpa, jph, 0.5), "lin"), (7, jph, "out3"),
                       (9, add(jph, hr=(0.02, 0, -0.02)), "out"),
                       (12, add(jph, hr=(0.0, 0, -0.01)), "lin")]
    # ------------------------------------------------------------------ special: MARRETADA DE BRASA (investida)
    wind = S(ST, pel=(-0.10, 0.0, 0.80), pr=(40, 24, 0), ch=(20, 30, 6), hd=(-10, -40, 0),
             hr=(-0.24, -0.42, 0.98), er=(-0.7, -0.6, 0.0), wr=(0, 30, 0),
             hl=(0.46, 0.20, 1.02), el=(-0.3, 0.8, -0.5),
             fl=(0.34, 0.18, ANK), kl=(1.0, 0.4, 0.2), fr=(-0.40, -0.26, ANK), ftr=(42, 20, 0), tor=20.0,
             brilho=1.5)
    # avanço: ombro abaixado, punho-bigorna estendido, tronco bem inclinado, passadas no lugar
    ch0 = S(ST, pel=(0.06, 0.0, 0.82), pr=(14, 30, 0), ch=(-4, 26, -4), hd=(-2, -50, 0),
            hr=(1.00, -0.18, 1.12), er=(-0.2, -0.8, 0.3), wr=(0, 10, 0),
            hl=(-0.30, 0.38, 1.04), el=(-0.5, 0.7, 0.2),
            fl=(0.40, 0.17, ANK), ftl=(14, 0, 0), kl=(1.0, 0.3, 0.0),
            fr=(-0.46, -0.25, ANK + 0.03), ftr=(20, 40, 0), tor=40.0, kr=(1.0, -0.4, 0.0), brilho=1.9)
    def stride(P, ph):
        """ph em [0,1): passada de corrida pesada no lugar (pernas trocam)."""
        a = math.sin(2 * math.pi * ph)
        Q2 = dict(P)
        Q2["fl"] = (0.40 * a - 0.02, 0.17, ANK + 0.12 * max(0.0, -math.cos(2 * math.pi * ph)) * (a < 0.9))
        Q2["fr"] = (-0.40 * a - 0.04, -0.25, ANK + 0.12 * max(0.0, math.cos(2 * math.pi * ph)) * (a > -0.9))
        Q2["ftl"] = (14, 25 * max(0, -a), 0); Q2["ftr"] = (24, 25 * max(0, a), 0)
        Q2["tol"] = 25 * max(0, -a); Q2["tor"] = 25 * max(0, a)
        Q2["pel"] = (P["pel"][0], P["pel"][1], P["pel"][2] - 0.025 * abs(math.cos(2 * math.pi * ph)))
        return Q2
    imp = S(ch0, pel=(0.10, 0.0, 0.78), ch=(-6, 32, -4), hd=(-2, -54, 0), hr=(1.08, -0.16, 1.08),
            fl=(0.46, 0.17, ANK), ftl=(14, 0, 0), tol=0.0, fr=(-0.50, -0.25, ANK), ftr=(36, 30, 0), tor=30.0, brilho=2.0)
    rec = mix(imp, ST, 0.5); rec["brilho"] = 1.3
    M["special"] = [(1, ST), (5, mix(ST, wind, 0.6), "out"), (9, wind, "out"), (11, ch0, "in3"),
                    (14, stride(ch0, 0.25), "lin"), (17, stride(ch0, 0.5), "lin"), (20, stride(ch0, 0.75), "lin"),
                    (23, stride(ch0, 1.0), "lin"), (26, stride(ch0, 1.25), "lin"), (29, stride(ch0, 1.5), "lin"),
                    (32, imp, "out3"), (35, add(imp, hr=(0.02, 0, 0)), "lin"), (40, rec, "io"), (45, ST, "io")]
    return M, EXTRA


# ============================================================ golpes base (rodada "golpes naturais", 17/12)
def golpes_ogrum():
    """Colosso: pé/antebraço-escudo ESQUERDOS (longe da câmera) à frente, punho-bigorna direito engatilhado.
    yaw+ = peito para a câmera. Tudo mais largo e mais lento que os outros: preparação longa, impacto que afunda a
    bacia, recolhida pesada. O direto vira um 'overhand' de forja (bigorna sobe ao lado da cabeça e desce em arco)."""
    M = {}
    # ------------------------------------------------ JAB: antebraço-escudo, pé da frente desliza, ombro à frente
    ja = add(ST, pel=(-0.025, 0.0, -0.015), pr=(-2, 2, 0), ch=(-2, 3, 0), hl=(-0.08, 0.0, 0.02), hr=(0, 0.02, 0.05))
    js = S(ST, pel=(0.06, 0.0, 0.935), pr=(38, 9, 0), ch=(10, 16, -2), hd=(-14, -18, 0),
           hl=(0.97, 0.08, 1.46), el=(0.0, 0.6, -1.0), twl=-60.0,
           hr=(0.24, -0.30, 1.36), er=(-0.4, -0.7, -0.6),
           fl=(0.37, 0.16, ANK), kl=(1.0, 0.3, 0.1),
           fr=(-0.29, -0.25, ANK + 0.025), ftr=(42, 10, 0), tor=10.0, kr=(1.0, -0.6, 0.1))
    jr = add(mix(js, ST, 0.55), hl=(-0.04, 0, -0.03))
    M["jab"] = [(1, ST), (4, ja, "io"), (7, js, "out3"), (9, add(js, hl=(0.015, 0, -0.005)), "lin"),
                (12, jr, "io"), (16, ST, "io")]
    # ------------------------------------------------ CROSS: overhand de forja com a bigorna (quadril gira ~40 graus)
    cl = S(ST, pel=(-0.07, 0.0, 0.94), pr=(40, 6, 2), ch=(14, 16, 2), hd=(-12, -22, 0),
           hr=(-0.10, -0.36, 1.66), er=(-0.7, -0.6, 0.3), wr=(0, -20, 0),
           hl=(0.42, 0.14, 1.44), el=(-0.2, 0.75, -0.8),
           fr=(-0.34, -0.25, ANK), ftr=(42, 0, 0), kr=(1.0, -0.7, 0.0))
    cl2 = add(cl, pel=(-0.01, 0, -0.005), hr=(-0.03, 0.0, 0.04))
    ov = S(cl, pel=(0.06, 0.0, 0.93), pr=(22, 10, 0), ch=(6, 24, 0), hd=(-10, -26, 0),
           hr=(0.40, -0.30, 1.80), er=(-0.4, -0.7, 0.6), wr=(0, -10, 0),
           hl=(0.36, 0.12, 1.48),
           fr=(-0.31, -0.25, ANK + 0.05), ftr=(32, 20, 0), tor=20.0, kr=(1.0, -0.4, 0.2))
    sm = S(ST, pel=(0.10, 0.0, 0.895), pr=(4, 16, 0), ch=(-2, 28, -4), hd=(-4, -36, 0),
           hr=(1.04, -0.20, 1.42), er=(-0.2, -0.8, 0.5), wr=(0, 10, 0), twr=-20.0,
           hl=(0.32, 0.08, 1.50), el=(-0.4, 0.7, -0.8),
           fl=(0.34, 0.16, ANK), kl=(1.0, 0.3, 0.2),
           fr=(-0.27, -0.22, ANK + 0.085), ftr=(14, 40, 0), tor=40.0, kr=(1.0, -0.1, 0.3))
    M["cross"] = [(1, ST), (5, cl, "io"), (9, cl2, "io"), (11, mix(cl2, ov, 0.5), "lin"), (13, ov, "in"), (15, mix(ov, sm, 0.5), "lin"), (17, sm, "out3"),
                  (20, add(sm, pel=(0, 0, -0.01), hr=(0.01, 0, -0.02)), "out"), (25, mix(sm, ST, 0.45), "io"),
                  (31, ST, "io")]
    # ------------------------------------------------ KICK_FRONT: empurrão com a sola (perna da frente), câmara
    kw = S(ST, pel=(-0.04, 0.0, 0.94), pr=(32, 6, 0), ch=(6, 18, -2),
           fr=(-0.24, -0.25, ANK + 0.03), ftr=(36, 8, 0), kr=(1.0, -0.6, 0.2),
           fl=(0.30, 0.16, ANK + 0.02), ftl=(14, 10, 0), tol=10.0,
           hl=(0.40, 0.16, 1.40), hr=(0.20, -0.38, 1.14))
    kw2 = S(kw, fr=(-0.20, -0.25, ANK), ftr=(34, 0, 0), kr=(1.0, -0.6, 0.0), pel=(-0.06, 0.0, 0.96))
    kc = S(kw2, pel=(-0.08, 0.0, 0.98), pr=(30, -6, 0), ch=(6, 12, 0), hd=(-8, -14, 0),
           fl=(0.30, 0.15, 0.64), ftl=(10, -20, 0), kl=(1.0, 0.2, 0.7), tol=0.0,
           hl=(0.38, 0.20, 1.44), el=(-0.3, 0.75, -0.7), hr=(0.10, -0.42, 1.20))
    kx = S(kc, pel=(0.05, 0.0, 0.97), pr=(28, -18, 0), ch=(6, 8, 0), hd=(-6, -4, 0),
           fl=(0.92, 0.14, 0.86), ftl=(10, -60, 0), kl=(0.2, 0.2, 1.0), tol=-10.0,
           hl=(0.30, 0.26, 1.40), el=(-0.4, 0.8, -0.4), hr=(-0.08, -0.44, 1.16), er=(-0.5, -0.7, -0.4))
    kl_ = S(ST, pel=(0.04, 0.0, 0.93), fl=(0.36, 0.16, ANK), fr=(-0.22, -0.25, ANK), ftr=(38, 0, 0),
            ch=(6, 24, -3))
    M["kick_front"] = [(1, ST), (5, kw, "io"), (7, kw2, "io"), (11, kc, "out"), (13, mix(kc, kx, 0.5), "lin"),
                       (15, kx, "out3"), (17, add(kx, fl=(0.015, 0, 0.005)), "lin"), (19, mix(kc, kx, 0.5), "io"),
                       (21, kc, "io"), (25, kl_, "in"),
                       (28, add(kl_, pel=(0, 0, -0.012)), "out"), (32, ST, "io")]
    # ------------------------------------------------ KICK_ROUND: circular pesado da perna da frente
    # encolhe, joelho sobe de lado, pé de apoio gira (calcanhar ao alvo), tronco tomba para trás, canela chicoteia
    co = S(ST, pel=(-0.07, 0.0, 0.92), pr=(36, 10, 2), ch=(8, 22, -2), hd=(-10, -26, 0),
           fl=(0.28, 0.16, ANK + 0.02), ftl=(14, 12, 0), tol=12.0,
           fr=(-0.30, -0.25, ANK), ftr=(52, 0, 0), kr=(1.0, -0.6, 0.2),
           hl=(0.36, 0.20, 1.40), hr=(0.20, -0.40, 1.16))
    ck = S(co, pel=(-0.10, 0.0, 0.97), pr=(56, -4, 8), ch=(0, 10, 0), hd=(-14, -16, 0),
           fl=(0.20, 0.42, 0.88), ftl=(-30, 10, 40), kl=(0.6, 0.7, 0.6), tol=0.0,
           ftr=(90, 0, 0), kr=(1.0, -0.5, 0.0),
           hl=(0.30, 0.30, 1.46), el=(-0.4, 0.75, -0.5), hr=(0.20, -0.46, 1.36))
    rx = S(ck, pel=(-0.06, 0.0, 0.96), pr=(64, -8, 20), ch=(-10, 2, 0), hd=(-14, 14, 0),
           fl=(0.92, 0.10, 1.36), ftl=(-50, 0, 70), kl=(0.0, 0.6, 0.8),
           ftr=(122, 0, 0), kr=(1.0, -0.6, 0.1),
           hl=(-0.40, 0.42, 1.30), el=(-0.6, 0.7, 0.0), hr=(-0.04, -0.24, 1.58), er=(-0.3, -0.7, -0.6))
    th = S(rx, pr=(70, -6, 16), ch=(-6, 6, 0), fl=(0.62, -0.20, 1.12), ftr=(132, 0, 0), hl=(-0.30, 0.40, 1.30))
    rc = S(ck, pel=(-0.09, 0.0, 0.96), fl=(0.24, 0.18, 0.74), ftr=(96, 0, 0))
    M["kick_round"] = [(1, ST), (5, co, "out"), (9, mix(co, ck, 0.7), "out"), (11, ck, "lin"), (13, mix(ck, rx, 0.5), "lin"),
                       (15, rx, "out3"),
                       (17, add(rx, fl=(0.01, -0.06, -0.02)), "lin"), (20, th, "io"), (24, rc, "io"),
                       (29, mix(rc, ST, 0.6), "io"), (33, ST, "io")]
    return M


SPECIAL_LAUNCH_SRC = 11            # frame da action em que a investida começa (o jogo começa a mover o corpo)
LOOP_ACTS = {"idle", "crouch", "walk_fwd", "walk_back"}


def make_action2(rig, name, keys, extra=None, trim=0):
    """como make_action do núcleo + chave da propriedade 'brilho' do objeto em todo quadro."""
    arm = rig.arm
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
    full = expand(keys)
    n = int(full[-1][0]) - trim
    prev = {}
    for f in range(1, n + 1):
        P = sample(full, f)
        if extra: P = extra(f, dict(P))
        basis, loc, H = rig.solve(P)
        for b in rig.order:
            q = basis[b]
            if b in prev and q.dot(prev[b]) < 0: q = -q
            prev[b] = q
            pb = arm.pose.bones[b]; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
        pb = arm.pose.bones["pelvis"]; pb.location = loc
        pb.keyframe_insert("location", frame=f, group="pelvis")
        arm["brilho"] = float(P.get("brilho", 1.0))
        arm.keyframe_insert('["brilho"]', frame=f)
    act.use_fake_user = True
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    return act


def setup_drivers(arm):
    if "brilho" not in arm.keys(): arm["brilho"] = 1.0
    for m in bpy.data.materials:
        if not m.name.startswith("ogrum_"): continue
        bs = m.node_tree.nodes["Principled BSDF"]
        inp = bs.inputs["Emission Strength"]
        base = float(m.get("estr_base", inp.default_value)); m["estr_base"] = base
        ad = m.node_tree.animation_data
        if ad:
            for d in list(ad.drivers): ad.drivers.remove(d)
        fc = inp.driver_add("default_value")
        dr = fc.driver; dr.type = "AVERAGE"
        v = dr.variables.new(); v.name = "b"; v.type = "SINGLE_PROP"
        v.targets[0].id_type = "OBJECT"; v.targets[0].id = arm; v.targets[0].data_path = '["brilho"]'
        for mod in list(fc.modifiers): fc.modifiers.remove(mod)
        g = fc.modifiers.new("GENERATOR"); g.coefficients = (0.0, base)


def main():
    src = OUT + ("o_final.blend" if ONLY and os.path.exists(OUT + "o_final.blend") else "o_geo.blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = bpy.data.objects["Ogrum"]
    setup_drivers(arm)
    rig = Rig(arm)
    M, EXTRA = moves()
    for name in M:
        if ONLY and name not in ONLY: continue
        act = make_action2(rig, name, M[name], extra=EXTRA.get(name), trim=1 if name in LOOP_ACTS else 0)
        if name == "special":
            act["evento"] = {"lancar": (SPECIAL_LAUNCH_SRC - 1) // 2}
        if name == "getup":
            act["origem_de"] = "knockdown"
        print("ACT", name, act.frame_range[:])
    arm.animation_data.action = None
    arm["brilho"] = 1.0
    tmp = OUT + "o_final.tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, OUT + "o_final.blend")
    print("SALVO", sorted(a.name for a in bpy.data.actions))


main()
