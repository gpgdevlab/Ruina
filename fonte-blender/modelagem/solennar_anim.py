"""SOLENNAR — as 23 ações da luta arcade, poses-chave à mão com IK (solennar_anim_core, cópia do núcleo do Ogrum).
uso: /home/ruina/bvenv/bin/python solennar_anim.py [-- --only a,b]
Abre out/solennar/s_geo.blend (ou s_final.blend com --only), cria as actions e grava out/solennar/s_final.blend.

Jeito de lutar do Solennar (rei caído, dominante, sem pressa): ereto, peito aberto, queixo erguido; pé ESQUERDO à
frente, mão esquerda aberta em garra estendida à altura do peito (como quem segura algo que lhe pertence) e a
direita baixa junto ao quadril, dedos abertos. Anda devagar, em procissão, o tronco quase parado. Golpes de mão
ABERTA (palma, garra, revés), chutes retos e altos de quem não se abaixa; agachar é raro e contrariado.
Regra da câmera: câmera do lado -X (lado direito dele); golpes rápidos com o braço/perna esquerda (o tronco abre
para a câmera); a garra direita (lado da câmera) golpeia de cima/de frente, de perfil.
Propriedade "brilho" (objeto) multiplica a emissão de todos os materiais solennar_* (drivers).
Osso extra "coroa" (filho de head): parâmetros cz (sobe, m), cs (gira em volta do eixo vertical, graus),
ct (inclina, graus): os estilhaços flutuam, sobem no especial e giram na vitória.
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion
sys.path.insert(0, "/home/ruina/work/scripts")
from solennar_anim_core import *

OUT = "/home/ruina/work/out/solennar/"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = []
if "--only" in ARGS: ONLY = ARGS[ARGS.index("--only") + 1].split(",")
ANK = 0.073


def sf(P, df=0.0, dl=0.0, du=0.0, keys=("pel", "hl", "hr", "fl", "fr")):
    Q2 = dict(P)
    for k in keys:
        f, l, u = Q2[k]; Q2[k] = (f + df, l + dl, u + du)
    return Q2


def S(base, **kw):
    P = dict(base); P.update(kw); return P


# ============================================================ pose base: guarda régia
ST = {
    "pel": (0.0, 0.0, 0.995), "pr": (28, 0, 0), "ch": (4, -5, -2), "hd": (-10, -7, 0),
    "fl": (0.27, 0.13, ANK), "ftl": (10, 0, 0), "kl": (1.0, 0.25, 0.0), "tol": 0.0,
    "fr": (-0.27, -0.15, ANK), "ftr": (38, 0, 0), "kr": (1.0, -0.5, 0.0), "tor": 0.0,
    "hl": (0.44, 0.18, 1.30), "el": (-0.4, 0.8, -0.6), "wl": (0, -10, 0),
    "hr": (0.12, -0.33, 1.00), "er": (-0.7, -0.5, 0.1), "wr": (0, 12, 0),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "twl": -30.0, "twr": 0.0,
    "fist": 0.0, "claw": 0.75, "brilho": 1.0, "cz": 0.0, "cs": 0.0, "ct": 0.0,
}
# agachado (contrariado: joelhos dobrados, tronco ainda alto, manto se abre)
CR = S(ST, pel=(-0.03, 0.0, 0.64), pr=(28, 18, 0), ch=(4, 12, -2), hd=(-10, -20, 0),
       fl=(0.34, 0.17, ANK), ftl=(10, 0, 0), kl=(1.0, 0.45, 0.2),
       fr=(-0.32, -0.20, ANK + 0.02), ftr=(38, 24, 0), tor=26.0, kr=(1.0, -0.7, 0.0),
       hl=(0.46, 0.20, 1.00), el=(-0.4, 0.8, -0.6), hr=(0.20, -0.34, 0.72), er=(-0.6, -0.6, 0.1))


def moves():
    M = {}
    EXTRA = {}
    # ------------------------------------------------------------------ idle: respiração lenta, coroa flutuando
    inh = add(ST, pel=(-0.004, 0, 0.010), ch=(0, -3, 0), hd=(0, -2, 0), hl=(0.0, 0, 0.018), hr=(0.0, 0, 0.008),
              cvl=(0, 0, -3), cvr=(0, 0, 3), cz=0.020, cs=8.0)
    M["idle"] = [(1, ST), (16, inh, "io"), (31, S(ST, cs=16.0), "io")]
    # ------------------------------------------------------------------ andar: procissão lenta, tronco quase parado
    def walk(back=False):
        N = 30; STR = 0.44
        def ex(f, P):
            ph = ((f - 1) % N) / N
            out = dict(P)
            for s, (sw0, sw1), base in (("l", (0.0, 0.40), ST["fl"]), ("r", (0.5, 0.90), ST["fr"])):
                a0 = sw0 if not back else (sw0 + 0.5) % 1.0
                q = (ph - a0) % 1.0; dur = sw1 - sw0
                if q < dur:
                    t = q / dur; e = t * t * (3 - 2 * t)
                    df = (-STR / 2 + STR * e); du = 0.07 * math.sin(math.pi * t) ** 1.4
                    pitch = -10 * math.sin(math.pi * t) if not back else 8 * math.sin(math.pi * t)
                else:
                    t = (q - dur) / (1 - dur)
                    df = STR / 2 - STR * t; du = 0.0; pitch = 0.0
                if back: df = -df
                out["f" + s] = (base[0] + df, base[1], base[2] + du)
                ft = P["ft" + s]; out["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
            sway = math.sin(2 * math.pi * (ph - 0.2))
            bob = math.cos(4 * math.pi * ph)
            pel = P["pel"]
            out["pel"] = (pel[0], pel[1] + 0.012 * sway, pel[2] - 0.010 * bob)
            pr = P["pr"]; out["pr"] = (pr[0] + 3 * sway, pr[1], pr[2] - 2 * sway)
            ch = P["ch"]; out["ch"] = (ch[0] - 3 * sway, ch[1], ch[2] + 1.5 * sway)
            h = P["hr"]; out["hr"] = (h[0] + 0.03 * sway, h[1], h[2] + 0.01 * bob)
            out["cz"] = 0.012 * math.sin(2 * math.pi * ph); out["cs"] = 12 * ph
            return out
        return ex
    EXTRA["walk_fwd"] = walk(False)
    EXTRA["walk_back"] = walk(True)
    M["walk_fwd"] = [(1, ST), (31, ST, "lin")]
    wb = S(ST, ch=(4, -8, -2), hd=(-10, -10, 0), hl=(0.40, 0.18, 1.36))
    M["walk_back"] = [(1, wb), (31, wb, "lin")]
    # ------------------------------------------------------------------ jab: palma aberta (empurrão de desdém)
    ant = add(ST, pel=(-0.02, 0, 0.0), ch=(3, -2, 0), hl=(-0.10, 0.0, 0.02))
    hit = S(ST, pel=(0.06, 0.0, 0.985), pr=(20, 4, 0), ch=(-12, 2, 2), hd=(4, -8, 0),
            hl=(1.02, 0.10, 1.38), el=(0.0, 0.6, -1.0), wl=(0, -55, 0), twl=-60.0,
            fl=(0.32, 0.13, ANK), claw=0.15)
    # rodada "corpo normal" (17/12): quadros de passagem entre preparação e impacto, chaves nos quadros ímpares
    M["jab"] = [(1, ST), (3, ant, "out"), (5, mix(ant, hit, 0.5), "lin"), (7, hit, "out3"), (9, add(hit, hl=(0.02, 0, 0)), "lin"),
                (11, mix(hit, ST, 0.35), "io"), (13, mix(hit, ST, 0.8), "io"), (15, ST, "io")]
    # ------------------------------------------------------------------ cross: GARRA DO TRONO (direita, de cima)
    up = S(ST, pel=(-0.05, 0.0, 1.00), pr=(34, -4, 0), ch=(20, -12, 6), hd=(-8, -8, 0),
           hr=(-0.06, -0.30, 1.98), er=(-0.6, -0.6, 0.5), wr=(0, -40, 0), claw=1.0,
           hl=(0.30, 0.20, 1.18), el=(-0.3, 0.8, -0.5))
    rake = S(ST, pel=(0.09, 0.0, 0.93), pr=(14, 12, 0), ch=(-2, 16, -4), hd=(-4, -16, 0),
             hr=(1.04, -0.18, 1.22), er=(-0.3, -0.8, 0.4), wr=(0, 30, 0), claw=1.0,
             hl=(0.06, 0.30, 1.12), el=(-0.6, 0.6, -0.4),
             fl=(0.36, 0.13, ANK), kl=(1.0, 0.3, 0.0), fr=(-0.30, -0.15, ANK), ftr=(30, 16, 0), tor=16.0)
    M["cross"] = [(1, ST), (5, mix(ST, up, 0.6), "out"), (9, up, "out"), (11, add(up, hr=(-0.03, 0, 0.03)), "io"),
                  (13, mix(up, rake, 0.3), "in"), (15, mix(up, rake, 0.65), "lin"), (17, rake, "out3"),
                  (19, add(rake, hr=(0.02, 0, -0.04)), "out"),
                  (22, add(rake, pel=(0, 0, -0.006)), "lin"), (27, mix(rake, ST, 0.55), "io"), (31, ST, "io")]
    # ------------------------------------------------------------------ kick_front: pisão régio (sola à frente, alto)
    chamber = S(ST, pel=(-0.05, 0.0, 1.00), pr=(24, -6, 0), ch=(8, -6, 0), hd=(-8, -4, 0),
                fl=(0.30, 0.13, 0.66), ftl=(10, 30, 0), kl=(1.0, 0.2, 0.6),
                hl=(0.36, 0.22, 1.38), hr=(0.06, -0.36, 1.06))
    push = S(chamber, pel=(-0.09, 0.0, 1.00), pr=(20, -14, 0), ch=(10, -10, 0), hd=(-8, 2, 0),
             fl=(1.02, 0.11, 0.84), ftl=(10, -60, 0), kl=(0.3, 0.2, 1.0), tol=-20.0,
             hl=(0.30, 0.26, 1.40), hr=(0.0, -0.40, 1.10))
    M["kick_front"] = [(1, ST), (5, mix(ST, chamber, 0.6), "out"), (7, chamber, "out"), (9, mix(chamber, push, 0.5), "lin"), (11, push, "out3"),
                       (14, add(push, fl=(0.015, 0, 0)), "lin"), (18, chamber, "io"), (23, mix(chamber, ST, 0.6), "io"),
                       (27, ST, "io")]
    # ------------------------------------------------------------------ kick_round: chute lateral ALTO, tronco para trás
    lift = S(ST, pel=(-0.08, 0.0, 1.00), pr=(40, -8, 0), ch=(14, -10, 4), hd=(-12, -4, 0),
             fl=(0.36, 0.20, 0.98), ftl=(70, 10, 0), kl=(0.6, 0.6, 0.6),
             hl=(0.20, 0.34, 1.36), el=(-0.4, 0.8, -0.3), hr=(-0.04, -0.42, 1.16))
    ext = S(lift, pel=(-0.12, 0.0, 0.99), pr=(50, -16, 6), ch=(18, -18, 12), hd=(-18, 8, -6),
            fl=(1.06, 0.12, 1.44), ftl=(80, -20, 0), kl=(0.0, 1.0, 0.3), tol=-10.0,
            hl=(-0.10, 0.36, 1.30), hr=(-0.10, -0.44, 1.22))
    M["kick_round"] = [(1, ST), (5, mix(ST, lift, 0.5), "out"), (9, lift, "out"), (11, mix(lift, ext, 0.5), "lin"), (13, ext, "out3"),
                       (15, add(ext, fl=(0.02, 0, 0.0)), "lin"), (18, mix(ext, lift, 0.6), "io"),
                       (23, mix(lift, ST, 0.5), "io"), (29, ST, "io")]
    # ------------------------------------------------------------------ hit_high / hit_low / block
    hh = S(ST, pel=(-0.06, 0.0, 0.99), pr=(34, -6, 0), ch=(12, -16, 6), hd=(-4, 22, 10),
           hl=(0.30, 0.26, 1.46), hr=(0.04, -0.40, 1.10), cz=0.04, cs=-10.0)
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (6, add(hh, pel=(-0.01, 0, 0)), "lin"), (9, mix(hh, ST, 0.5), "io"), (13, ST, "io")]
    hlw = S(ST, pel=(-0.05, 0.0, 0.95), pr=(30, 16, 0), ch=(4, 30, 0), hd=(-6, -26, 0),
            hl=(0.30, 0.20, 1.10), hr=(0.18, -0.30, 0.90), cz=-0.02)
    M["hit_low"] = [(1, ST), (3, hlw, "out3"), (6, add(hlw, pel=(-0.01, 0, 0)), "lin"), (9, mix(hlw, ST, 0.5), "io"), (13, ST, "io")]
    # defesa: antebraço esquerdo erguido de lado, palma aberta para fora (um gesto de "basta")
    bl = S(ST, pel=(-0.03, 0.0, 0.98), pr=(30, 4, 0), ch=(10, 4, -3), hd=(-6, -2, 0),
           hl=(0.34, 0.12, 1.62), el=(0.0, 0.7, -1.0), wl=(0, -60, 0), twl=-70.0, claw=0.2,
           hr=(0.28, -0.20, 1.34), er=(-0.1, -0.8, -0.6), brilho=1.3)
    M["block"] = [(1, mix(ST, bl, 0.5), "out"), (3, bl, "out"), (5, add(bl, pel=(-0.008, 0, 0)), "io")]
    # ------------------------------------------------------------------ knockdown (cai de costas) / getup
    kd1 = S(ST, pel=(-0.14, 0.0, 0.95), pr=(36, -16, 0), ch=(10, -24, 0), hd=(0, 20, 0),
            hl=(0.10, 0.40, 1.50), el=(-0.4, 0.8, 0.2), hr=(-0.05, -0.50, 1.30), er=(-0.4, -0.8, 0.2),
            fl=(0.36, 0.13, 0.20), ftl=(10, -20, 0), fr=(-0.30, -0.15, ANK), cz=0.05)
    kd2 = S(kd1, pel=(-0.44, 0.0, 0.60), pr=(20, -45, 0), ch=(4, -10, 0), hd=(0, 30, 0),
            fl=(0.20, 0.15, 0.32), kl=(0.4, 0.3, 1.0), fr=(-0.10, -0.18, 0.16), kr=(0.4, -0.3, 1.0),
            hl=(-0.64, 0.50, 0.62), hr=(-0.72, -0.52, 0.56), cz=0.09, cs=-20.0)
    lie = {"pel": (-0.66, 0.0, 0.20), "pr": (0, -84, 0), "ch": (0, 6, 0), "hd": (0, 24, 0),
           "fl": (0.30, 0.18, 0.10), "ftl": (10, -70, 0), "kl": (0.0, 0.3, 1.0), "tol": 0.0,
           "fr": (0.24, -0.20, 0.10), "ftr": (-10, -70, 0), "kr": (0.0, -0.3, 1.0), "tor": 0.0,
           "hl": (-0.82, 0.62, 0.10), "el": (0.0, 0.6, 1.0), "hr": (-0.86, -0.62, 0.10), "er": (0.0, -0.6, 1.0),
           "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
           "fist": 0.0, "claw": 0.6, "brilho": 0.7, "cz": 0.03, "cs": -30.0, "ct": 0.0}
    bounce = add(lie, pel=(0, 0, 0.04), hd=(0, -8, 0), fl=(0, 0, 0.08), fr=(0, 0, 0.05), cz=0.04)
    M["knockdown"] = [(1, ST), (4, kd1, "out"), (9, kd2, "in"), (13, lie, "in"), (16, bounce, "out"),
                      (19, lie, "in"), (25, add(lie, hd=(0, 4, 0)), "io")]
    # levanta como quem é erguido por fios: tronco sobe primeiro, pernas recolhem, fica de pé sem apoiar as mãos
    g1 = S(lie, pel=(-0.62, 0.0, 0.26), pr=(0, -50, 0), ch=(-6, 26, 0), hd=(0, -6, 0),
           fl=(0.06, 0.20, 0.10), ftl=(10, -10, 0), kl=(0.5, 0.3, 1.0), fr=(0.10, -0.20, 0.10), ftr=(-10, -20, 0),
           hl=(-0.70, 0.52, 0.30), hr=(-0.66, -0.52, 0.30), er=(-0.6, -0.6, 0.4), brilho=1.2, cz=0.06)
    g2 = S(g1, pel=(-0.52, 0.0, 0.46), pr=(20, 8, 0), ch=(6, 24, 0), hd=(-4, -24, 0),
           fl=(-0.22, 0.20, 0.08), ftl=(10, 10, 0), kl=(1.0, 0.4, 0.4),
           fr=(-0.64, -0.18, 0.06), ftr=(30, 60, 0), tor=50.0, kr=(0.0, -0.3, -1.0),
           hr=(-0.30, -0.44, 0.60), er=(-0.6, -0.7, 0.3), hl=(-0.10, 0.36, 0.80), brilho=1.4, cz=0.05)
    g3 = S(ST, pel=(-0.38, 0.0, 0.74), pr=(28, 22, 0), ch=(6, 22, 0), hd=(-6, -30, 0),
           fl=(-0.10, 0.15, ANK), fr=(-0.66, -0.18, ANK), ftr=(38, 10, 0),
           hl=(-0.10, 0.24, 1.06), hr=(-0.06, -0.40, 0.80), brilho=1.3, cz=0.03)
    end = sf(ST, df=-0.34)
    M["getup"] = [(1, lie), (6, g1, "io"), (12, g2, "io"), (18, g3, "io"), (24, mix(g3, end, 0.7), "io"), (28, end, "out"),
                  (31, end, "lin")]
    # ------------------------------------------------------------------ victory: a coroa se recompõe por um instante
    v0 = S(ST, pel=(0.0, 0.0, 1.00), pr=(30, -2, 0), ch=(6, -8, 0), hd=(-6, -14, 0),
           hl=(0.30, 0.42, 1.22), el=(-0.5, 0.8, -0.3), wl=(0, -40, 0),
           hr=(0.30, -0.46, 1.22), er=(-0.5, -0.8, -0.3), wr=(0, -40, 0), claw=0.3)
    vup = S(v0, ch=(6, -14, 0), hd=(-6, -26, 0), hl=(0.20, 0.52, 1.52), hr=(0.20, -0.56, 1.52),
            brilho=1.8, cz=0.10)
    M["victory"] = [(1, ST), (8, v0, "io"), (16, S(vup, cs=60.0), "io"), (24, S(vup, cs=150.0, cz=0.13), "lin"),
                    (32, S(vup, cs=240.0, cz=0.10), "lin"), (40, S(vup, cs=330.0, cz=0.12, brilho=1.6), "lin"),
                    (46, S(vup, cs=380.0, cz=0.11, brilho=1.7), "out")]
    # ------------------------------------------------------------------ intro: ergue-se de joelhos; os estilhaços sobem
    i0 = S(CR, pel=(-0.04, 0.0, 0.50), pr=(26, 30, 0), ch=(4, 34, 0), hd=(0, 26, 0),
           fl=(0.30, 0.17, ANK), kl=(1.0, 0.3, 0.3),
           fr=(-0.36, -0.20, 0.10), ftr=(30, 80, 0), tor=60.0, kr=(0.6, -0.3, -1.0),
           hr=(0.30, -0.30, 0.08), er=(-0.6, -0.7, 0.3), wr=(0, -10, 0),
           hl=(0.30, 0.26, 0.60), el=(-0.4, 0.8, -0.2), brilho=0.15, cz=-0.10, cs=-90.0, claw=0.9)
    i1 = add(i0, hd=(0, -16, 0), brilho=0.35, cz=0.04, cs=40.0)
    i2 = S(ST, pel=(-0.04, 0.0, 0.82), pr=(30, 18, 0), ch=(8, 14, 0), hd=(-8, -10, 0),
           fr=(-0.30, -0.18, ANK), ftr=(38, 0, 0), hr=(0.24, -0.40, 0.80), hl=(0.34, 0.24, 1.06),
           brilho=0.8, cz=0.02, cs=-20.0)
    rise = S(ST, pel=(-0.02, 0.0, 1.01), pr=(30, -4, 0), ch=(6, -12, 0), hd=(-8, -18, 0),
             hl=(0.26, 0.44, 1.40), el=(-0.5, 0.7, -0.6), wl=(0, -40, 0),
             hr=(0.26, -0.48, 1.38), er=(-0.5, -0.7, -0.6), wr=(0, -40, 0), brilho=1.7, cz=0.06, cs=0.0, claw=0.3)
    M["intro"] = [(1, i0), (5, i0, "lin"), (10, i1, "io"), (16, add(i1, brilho=0.2, cs=30.0), "io"), (23, i2, "io"),
                  (29, rise, "out"), (34, add(rise, brilho=0.1), "io"), (40, ST, "io")]
    # ------------------------------------------------------------------ crouch / crouch_down / crouch_block
    br = add(CR, pel=(0, 0, -0.010), ch=(0, 2, 0), hl=(0, 0, -0.010), hr=(0, 0, -0.008), cz=0.015, cs=8.0)
    M["crouch"] = [(1, CR), (16, br, "io"), (31, S(CR, cs=16.0), "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.35)), (3, mix(ST, CR, 0.8), "out"), (5, add(CR, pel=(0, 0, -0.015)), "out")]
    cb = S(CR, pel=(-0.05, 0.0, 0.63), ch=(10, 16, 0), hd=(-6, -26, 0),
           hl=(0.36, 0.12, 1.10), el=(0.0, 0.7, -1.0), wl=(0, -60, 0), twl=-70.0, claw=0.2,
           hr=(0.30, -0.20, 0.90), er=(-0.1, -0.8, -0.6), brilho=1.3)
    M["crouch_block"] = [(1, mix(CR, cb, 0.55), "out"), (3, add(cb, pel=(-0.01, 0, -0.006)), "out"), (5, cb, "io")]
    # ------------------------------------------------------------------ crouch_punch: estocada baixa de garra
    cpa = add(CR, ch=(5, 0, 0), hl=(-0.10, 0, 0.0))
    cph = S(CR, pel=(0.06, 0.0, 0.62), pr=(20, 22, 0), ch=(-10, 18, 2), hd=(4, -24, 0),
            hl=(1.04, 0.10, 0.82), el=(0.0, 0.6, -1.0), wl=(0, -10, 0), twl=-60.0, hr=(0.26, -0.34, 0.78),
            claw=1.0)
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, mix(cpa, cph, 0.5), "lin"), (7, cph, "out3"),
                         (9, add(cph, hl=(0.02, 0, 0)), "lin"),
                         (11, mix(cph, CR, 0.4), "io"), (13, mix(cph, CR, 0.85), "io"), (15, CR, "io")]
    # ------------------------------------------------------------------ crouch_kick: varrida longa, garra no chão
    s0 = S(CR, pel=(-0.04, 0.0, 0.56), pr=(30, 30, 6), ch=(6, 28, 0), hd=(-4, -34, 0),
           hr=(0.32, -0.34, 0.10), er=(-0.6, -0.7, 0.3), wr=(0, -20, 0), claw=1.0,
           fl=(0.22, 0.20, 0.12), kl=(1.0, 0.4, 0.4), fr=(-0.40, -0.24, 0.10), ftr=(38, 40, 0), tor=40.0,
           hl=(0.34, 0.26, 0.86))
    s1 = S(s0, fl=(0.66, 0.30, 0.12), ftl=(30, 0, -20), kl=(0.6, 0.6, 0.8), pel=(0.0, 0.0, 0.52))
    s2 = S(s0, pel=(0.04, 0.0, 0.48), pr=(26, 34, 8), ch=(4, 30, 2), hd=(-4, -40, 0),
           fl=(1.26, 0.18, 0.10), ftl=(20, -40, -10), kl=(0.2, 0.4, 1.0), tol=-10.0,
           hr=(0.36, -0.34, 0.10), hl=(0.10, 0.34, 0.84))
    s3 = add(s2, fl=(-0.02, -0.10, 0.0))
    M["crouch_kick"] = [(1, CR), (4, s0, "out"), (7, s1, "in"), (9, s2, "out"), (11, s3, "lin"), (13, add(s3, fl=(-0.04, -0.03, 0)), "lin"),
                        (17, mix(s3, s0, 0.6), "io"), (20, mix(s0, CR, 0.6), "io"), (23, CR, "io")]
    # ------------------------------------------------------------------ jump / jump_kick / jump_punch (raiz parada)
    jup = S(ST, pel=(0.0, 0.0, 1.00), pr=(24, 0, 0), ch=(8, -4, 0), hd=(-8, -10, 0),
            fl=(0.10, 0.15, 0.24), ftl=(10, 40, 0), kl=(1.0, 0.2, 0.2), fr=(-0.12, -0.18, 0.18), ftr=(30, 45, 0),
            kr=(1.0, -0.4, 0.2), hl=(0.20, 0.50, 1.44), el=(-0.3, 0.7, -0.4), hr=(0.10, -0.54, 1.40), er=(-0.4, -0.7, -0.3),
            cz=0.04)
    tuck = S(jup, pr=(24, 16, 0), ch=(8, 16, 0), hd=(-8, -20, 0),
             fl=(0.22, 0.18, 0.56), ftl=(10, 30, 0), kl=(1.0, 0.2, 0.6), fr=(0.04, -0.20, 0.48), ftr=(30, 30, 0),
             kr=(1.0, -0.3, 0.6), hl=(0.34, 0.46, 1.26), hr=(0.24, -0.50, 1.18), cz=0.07, cs=20.0)
    land = S(tuck, pr=(26, 8, 0), ch=(6, 6, 0), hd=(-8, -12, 0), fl=(0.24, 0.15, 0.24), ftl=(10, 10, 0),
             fr=(-0.20, -0.18, 0.18), ftr=(36, 10, 0), hl=(0.40, 0.26, 1.30), hr=(0.20, -0.40, 1.10), cz=0.02, cs=30.0)
    M["jump"] = [(1, jup), (5, mix(jup, tuck, 0.6), "out"), (9, tuck, "out"), (17, add(tuck, fl=(0, 0, 0.02), fr=(0, 0, 0.02), cs=8.0), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    jkc = S(tuck, fl=(0.38, 0.15, 0.64), kl=(1.0, 0.2, 0.8), pr=(20, 4, 0), ch=(8, 4, 0))
    jkk = S(tuck, pel=(-0.04, 0.0, 1.00), pr=(18, -10, 0), ch=(10, -4, 0), hd=(-8, -6, 0),
            fl=(0.92, 0.12, 0.40), ftl=(10, -30, 0), kl=(0.3, 0.2, 1.0), tol=-10.0,
            fr=(-0.06, -0.20, 0.52), hl=(0.24, 0.40, 1.40), el=(-0.4, 0.8, -0.4), hr=(-0.08, -0.46, 1.22))
    M["jump_kick"] = [(1, tuck), (3, jkc, "out"), (5, mix(jkc, jkk, 0.7), "out3"), (7, jkk, "out"),
                      (11, add(jkk, fl=(0.01, 0, -0.01)), "lin"), (15, add(jkk, fl=(0.0, 0, -0.01)), "lin")]
    # soco no ar: as duas garras descem juntas (como quem fecha a mão sobre algo)
    jpa = S(tuck, hr=(0.06, -0.30, 1.52), er=(-0.6, -0.6, 0.4), hl=(0.12, 0.30, 1.50), el=(-0.6, 0.6, 0.4),
            ch=(14, -8, 0), wr=(0, -30, 0), wl=(0, -30, 0), claw=1.0)
    jph = S(tuck, pr=(16, 20, 0), ch=(0, 24, -4), hd=(-2, -28, 0),
            hr=(0.82, -0.18, 0.84), er=(-0.3, -0.8, 0.4), wr=(0, 20, 0),
            hl=(0.78, 0.06, 0.90), el=(-0.3, 0.8, 0.4), wl=(0, 20, 0), claw=1.0)
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (5, mix(jpa, jph, 0.5), "lin"), (7, jph, "out3"),
                       (9, add(jph, hr=(0.02, 0, -0.02)), "out"),
                       (12, add(jph, hr=(0.0, 0, -0.01)), "lin")]
    # ------------------------------------------------------------------ special: TRONO DE ESTILHAÇOS (pilar)
    # ergue a garra direita, a coroa sobe e gira; fecha a mão e a desce até o chão: estilhaços irrompem à frente
    sp1 = S(ST, pel=(-0.04, 0.0, 1.00), pr=(32, -6, 0), ch=(8, -14, 4), hd=(-8, -20, 0),
            hr=(0.30, -0.34, 2.06), er=(-0.4, -0.8, 0.3), wr=(0, -50, 0), claw=1.0,
            hl=(0.50, 0.26, 1.30), el=(-0.4, 0.8, -0.6), brilho=1.6, cz=0.10, cs=90.0, fistr=0.0, clawr=1.0)
    sp2 = S(sp1, hr=(0.34, -0.32, 2.12), fistr=0.8, clawr=0.0, brilho=2.0, cz=0.14, cs=200.0)
    slam = S(ST, pel=(0.08, 0.0, 0.72), pr=(20, 30, 0), ch=(-4, 30, -4), hd=(-2, -40, 0),
             hr=(0.62, -0.24, 0.16), er=(-0.3, -0.8, 0.4), wr=(0, 30, 0), fistr=1.0, clawr=0.0,
             hl=(0.10, 0.40, 1.04), el=(-0.6, 0.6, -0.2),
             fl=(0.40, 0.15, ANK), kl=(1.0, 0.4, 0.0), fr=(-0.38, -0.18, ANK), ftr=(36, 30, 0), tor=30.0,
             brilho=2.2, cz=0.02, cs=260.0)
    rec = S(mix(slam, ST, 0.55), brilho=1.4, cz=0.03, cs=320.0)
    M["special"] = [(1, ST), (5, mix(ST, sp1, 0.6), "out"), (9, sp1, "out"), (13, sp2, "io"), (15, sp2, "lin"),
                    (18, slam, "in3"), (21, add(slam, pel=(0, 0, -0.012), hr=(0.01, 0, -0.01)), "out"),
                    (26, add(slam, pel=(0, 0, -0.008), cs=290.0), "lin"), (32, rec, "io"), (38, S(ST, cs=360.0, fistr=0.0, clawr=0.75), "io")]
    return M, EXTRA


SPECIAL_LAUNCH_SRC = 19            # frame da action em que a mão toca o chão (pilar começa)
LOOP_ACTS = {"idle", "crouch", "walk_fwd", "walk_back"}


def make_action2(rig, name, keys, extra=None, trim=0):
    """como make_action do núcleo + 'brilho' (propriedade do objeto) + osso da coroa (cz, cs, ct)."""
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
        # coroa: flutua (bob lento próprio) + parâmetros da pose
        bob = 0.006 * math.sin(2 * math.pi * f / 30.0)
        basis["coroa"] = (Quaternion((0, 1, 0), math.radians(P.get("cs", 0.0)))
                          @ Quaternion((1, 0, 0), math.radians(P.get("ct", 0.0))))
        for b in rig.order:
            q = basis[b]
            if b in prev and q.dot(prev[b]) < 0: q = -q
            prev[b] = q
            pb = arm.pose.bones[b]; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
        pb = arm.pose.bones["pelvis"]; pb.location = loc
        pb.keyframe_insert("location", frame=f, group="pelvis")
        pc = arm.pose.bones["coroa"]; pc.location = (0.0, P.get("cz", 0.0) + bob, 0.0)
        pc.keyframe_insert("location", frame=f, group="coroa")
        arm["brilho"] = float(P.get("brilho", 1.0))
        arm.keyframe_insert('["brilho"]', frame=f)
    act.use_fake_user = True
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    return act


def setup_drivers(arm):
    if "brilho" not in arm.keys(): arm["brilho"] = 1.0
    for m in bpy.data.materials:
        if not m.name.startswith("solennar_"): continue
        bs = m.node_tree.nodes["Principled BSDF"]
        inp = bs.inputs["Emission Strength"]
        base = float(m.get("estr_base", inp.default_value)); m["estr_base"] = base
        if base <= 0: continue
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
    src = OUT + ("s_final.blend" if ONLY and os.path.exists(OUT + "s_final.blend") else "s_geo.blend")
    bpy.ops.wm.open_mainfile(filepath=src)
    arm = bpy.data.objects["Solennar"]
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
    tmp = OUT + "s_final.tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, OUT + "s_final.blend")
    print("SALVO", sorted(a.name for a in bpy.data.actions))


main()
