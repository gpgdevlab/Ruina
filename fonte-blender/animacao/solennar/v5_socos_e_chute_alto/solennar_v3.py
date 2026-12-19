"""SOLENNAR v3 (18/12): as 23 ações refeitas do zero, poses-chave à mão com IK (núcleo solennar_anim_core).
Lógica de movimento estudada nas folhas de referência (contagem de desenhos, antecipação, extensão total, peso,
leitura de perfil); desenho, proporção e jeito do Solennar continuam nossos (rei caído, garra aberta, sem pressa).
Câmera do jogo: ortográfica, yaw 20, pitch 6 -> perfil puro = giro -20 no mundo; de frente = +70.
Mantemos o peito entre ~-15 e +45 (nunca de frente nem de costas). Coroa presa na cabeça (osso 'coroa' parado).
uso:
  ~/bvenv/bin/python solennar_v3.py -- --save               (grava /root/anim3/solennar/anim_v3.blend)
  ~/bvenv/bin/python solennar_v3.py -- --preview pasta [--only a,b]  (bonecos de palito na câmera do jogo)
"""
import sys, os, math, json
import bpy
from mathutils import Vector, Quaternion
sys.path.insert(0, "C:/home/ruina/v4/sol")
from solennar_anim_core import *

SRC = "C:/home/ruina/v4/fonte/blends/b/solennar_final.blend"
DST = "C:/home/ruina/v4/sol/solennar_v5.blend"
ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = ARGS[ARGS.index("--only") + 1].split(",") if "--only" in ARGS else []
ANK = 0.073
RIG = None


def S(base, **kw):
    P = dict(base); P.update(kw); return P


def sf(P, df=0.0):
    Q2 = dict(P)
    for k in ("pel", "hl", "hr", "fl", "fr"):
        f, l, u = Q2[k]; Q2[k] = (f + df, l, u)
    return Q2


def joint(P, b):
    _, _, H = RIG.solve(P)
    return Vector(C(H[b]))


def armreach(P, s, d, ext=0.995, pole=(0.0, 0.0, -1.0)):
    """braço TOTALMENTE esticado a partir do ombro real da pose, na direção d (f, l, u)."""
    sh = joint(P, "upperarm_" + s)
    L = sum(RIG.len["arm_" + s])
    dv = Vector(d).normalized()
    t = sh + dv * (L * ext)
    return S(P, **{"h" + s: tuple(t), "e" + s: pole})


def legreach(P, s, d, ext=0.995, pole=(0.0, 0.0, 1.0)):
    """perna esticada a partir do quadril real da pose, na direção d (o tornozelo vai até lá)."""
    hp = joint(P, "thigh_" + s)
    L = sum(RIG.len["leg_" + s])
    dv = Vector(d).normalized()
    t = hp + dv * (L * ext)
    return S(P, **{"f" + s: tuple(t), "k" + s: pole})


# ============================================================ guarda régia (a mesma em todas as ações de pé)
ST = {
    "pel": (0.0, 0.0, 0.985), "pr": (24, 4, 0), "ch": (6, -2, -2), "hd": (-10, -6, 0),
    "fl": (0.27, 0.13, ANK), "ftl": (10, 0, 0), "kl": (1.0, 0.25, 0.0), "tol": 0.0,
    "fr": (-0.27, -0.15, ANK), "ftr": (38, 0, 0), "kr": (1.0, -0.5, 0.0), "tor": 0.0,
    "hl": (0.42, 0.17, 1.38), "el": (-0.4, 0.8, -0.6), "wl": (0, -10, 0),
    "hr": (0.17, -0.30, 1.20), "er": (-0.35, -0.5, -0.8), "wr": (0, 12, 0),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "twl": -30.0, "twr": 0.0,
    "fist": 0.0, "claw": 0.75, "brilho": 1.0,
}
# agachado: fundo e compacto, tronco inclinado à frente, guarda alta
CR = S(ST, pel=(-0.02, 0.0, 0.58), pr=(24, 26, 0), ch=(6, 8, -2), hd=(-10, -26, 0),
       fl=(0.33, 0.16, ANK), ftl=(10, 0, 0), kl=(1.0, 0.35, 0.3),
       fr=(-0.30, -0.19, ANK + 0.03), ftr=(38, 30, 0), tor=30.0, kr=(1.0, -0.5, -0.2),
       hl=(0.40, 0.18, 1.04), hr=(0.18, -0.30, 0.86))


JZ, CZ, KZ = -0.38, -0.22, 0.36   # inclinação do braço/perna no impacto (jab, direto, chute alto)
def moves():
    M = {}; EXTRA = {}
    # ------------------------------------------------------------------ idle: respiração lenta (2 cm)
    inh = add(ST, pel=(-0.004, 0, -0.012), ch=(0, -3, 0), hd=(0, -2, 0), hl=(0.0, 0, 0.012), hr=(0.0, 0, 0.004))
    M["idle"] = [(1, ST), (16, inh, "io"), (31, ST, "io")]

    # ------------------------------------------------------------------ andar: passo de procissão, guarda mantida
    def walk(back=False):
        N = 30; STR = 0.40
        def ex(f, P):
            ph = (((f - 1) % N) / N + 0.71) % 1.0   # começa com os dois pés na base da guarda
            out = dict(P)
            for s, (sw0, sw1), base in (("l", (0.0, 0.42), ST["fl"]), ("r", (0.5, 0.92), ST["fr"])):
                q = (ph - sw0) % 1.0; dur = sw1 - sw0
                if q < dur:
                    t = q / dur; e = t * t * (3 - 2 * t)
                    df = (-STR / 2 + STR * e); du = 0.09 * math.sin(math.pi * t) ** 1.2
                    pitch = -12 * math.sin(math.pi * t)
                else:
                    t = (q - dur) / (1 - dur)
                    df = STR / 2 - STR * t; du = 0.0; pitch = 0.0
                if back: df = -df; pitch = -pitch * 0.6
                out["f" + s] = (base[0] + df, base[1], base[2] + du)
                ft = P["ft" + s]; out["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
            sway = math.sin(2 * math.pi * (ph - 0.2))
            bob = math.cos(4 * math.pi * ph)
            pel = P["pel"]
            out["pel"] = (pel[0], pel[1] + 0.010 * sway, pel[2] - 0.016 * bob)
            pr = P["pr"]; out["pr"] = (pr[0] + 3 * sway, pr[1], pr[2] - 2 * sway)
            ch = P["ch"]; out["ch"] = (ch[0] - 3 * sway, ch[1], ch[2] + 1.5 * sway)
            for k in ("hl", "hr"):
                h = P[k]; out[k] = (h[0], h[1], h[2] - 0.012 * bob)
            return out
        return ex
    EXTRA["walk_fwd"] = walk(False); EXTRA["walk_back"] = walk(True)
    M["walk_fwd"] = [(1, ST), (31, ST, "lin")]
    wb = S(ST, ch=(6, -6, -2), hd=(-10, -10, 0))
    M["walk_back"] = [(1, ST), (5, wb, "io"), (27, wb, "lin"), (31, ST, "io")]

    # ------------------------------------------------------------------ jab: palma esquerda, braço todo esticado
    jant = S(ST, pel=(-0.02, 0.0, 0.98), ch=(10, 0, -2), hl=(0.30, 0.16, 1.40), el=(-0.6, 0.7, -0.4))
    jhit0 = S(ST, pel=(0.12, 0.0, 0.90), pr=(26, 14, 0), ch=(14, 12, -2), hd=(-18, -18, 0), cvl=(8, 0, 0),
              hr=(0.12, -0.30, 1.28), wl=(0, -60, 0), twl=-70.0, claw=0.15,
              fl=(0.27, 0.13, ANK), fr=(-0.27, -0.15, ANK), kl=(1.0, 0.25, 0.25))
    jhit = armreach(jhit0, "l", (1.0, -0.05, JZ))
    jover = armreach(add(jhit0, pel=(0.015, 0, 0)), "l", (1.0, -0.05, JZ - 0.02))
    M["jab"] = [(1, ST), (3, jant, "out"), (5, jhit, "out3"), (7, jover, "lin"), (9, mix(jhit, ST, 0.30), "io"),
                (11, mix(jhit, ST, 0.62), "io"), (13, mix(jhit, ST, 0.88), "io"), (15, ST, "io")]

    # ------------------------------------------------------------------ cross: GARRA direita reta, com passo
    # (19/12, v5) o direto tem que ir mais longe que o jab: pé de trás empurra e gira, bacia e ombro direito entram,
    # cabeça vai junto, pulso firme (garra aberta batendo de frente), braço esquerdo recolhe na guarda.
    cwind = S(ST, pel=(-0.07, 0.0, 0.955), pr=(34, 2, 0), ch=(18, -4, 0), hd=(-22, -4, 0), cvr=(10, 0, 0),
              hr=(-0.10, -0.34, 1.32), er=(-0.8, -0.5, -0.2), wr=(0, -20, 0), claw=0.9,
              hl=(0.44, 0.17, 1.36), kr=(1.0, -0.5, 0.2))
    cstep = S(cwind, pel=(0.08, 0.0, 0.955), pr=(18, 5, 0), ch=(4, 2, 0), fl=(0.44, 0.13, ANK + 0.07), ftl=(10, -12, 0))
    chit0 = S(ST, pel=(0.28, 0.0, 0.855), pr=(-2, 17, 0), ch=(-22, 14, 2), hd=(20, -24, 0), cvr=(-20, 0, 0),
              fl=(0.57, 0.13, ANK), ftl=(10, 0, 0), kl=(1.0, 0.12, 0.2),
              fr=(-0.21, -0.15, ANK + 0.055), ftr=(16, 34, 0), tor=34.0, kr=(1.0, -0.25, 0.0),
              hl=(0.36, 0.22, 1.33), el=(-0.5, 0.6, -0.7), wr=(0, -60, 0), twr=70.0, claw=0.15)
    chit = armreach(chit0, "r", (1.0, 0.06, CZ), pole=(0.0, -0.3, -1.0))
    cover = armreach(add(chit0, pel=(0.03, 0, -0.008), ch=(-3, 1, 0)), "r", (1.0, 0.06, CZ - 0.02), pole=(0.0, -0.3, -1.0))
    cset = S(mix(chit, ST, 0.13), fl=chit["fl"], fr=chit["fr"], ftr=chit["ftr"], tor=34.0)
    crec = S(mix(chit, ST, 0.45), pel=(0.21, 0.0, 0.905), fl=(0.57, 0.13, ANK))
    cback = S(mix(chit, ST, 0.75), pel=(0.10, 0.0, 0.945), fl=(0.43, 0.13, ANK + 0.06))
    M["cross"] = [(1, ST), (3, mix(ST, cwind, 0.60), "out"), (5, cwind, "out"), (7, S(mix(cstep, chit, 0.40), fl=(0.50, 0.13, ANK + 0.05)), "io"),
                  (9, chit, "out3"), (11, cover, "out"), (13, chit, "io"), (15, cset, "io"),
                  (19, crec, "io"), (23, cback, "io"), (27, mix(cback, ST, 0.7), "io"), (31, ST, "io")]

    # ------------------------------------------------------------------ kick_front: pisão do pé esquerdo (quadril)
    # pé de apoio (direito) fixo; bacia recua sobre ele numa rampa; joelho recolhe à frente; perna estica inteira.
    kwt = S(ST, pel=(-0.20, 0.0, 0.975), pr=(22, -2, 0), ch=(6, -6, -2), hd=(-10, 0, 0),
            hl=(0.32, 0.20, 1.40), hr=(0.10, -0.32, 1.26))
    kch = S(kwt, pel=(-0.20, 0.0, 0.99), pr=(18, -8, 0), ch=(6, -8, -2),
            fl=(0.16, 0.13, 0.62), ftl=(10, 40, 0), kl=(1.0, 0.15, 1.0), tol=10.0)
    kpu0 = S(kch, pel=(-0.22, 0.0, 0.995), pr=(14, -16, 0), ch=(6, -12, -4), hd=(-12, 10, 0),
             hl=(0.24, 0.24, 1.42), hr=(0.02, -0.34, 1.28), ftl=(10, -55, 0), tol=-20.0)
    kpu = legreach(kpu0, "l", (1.0, 0.0, -0.02), pole=(0.0, 0.0, 1.0))
    kov = legreach(add(kpu0, pel=(0.01, 0, 0)), "l", (1.0, 0.0, -0.01), pole=(0.0, 0.0, 1.0))
    M["kick_front"] = [(1, ST), (3, mix(ST, kwt, 0.6), "out"), (5, S(kwt, fl=(0.25, 0.13, ANK + 0.12), ftl=(10, 20, 0)), "io"),
                       (7, mix(kwt, kch, 0.75), "io"), (9, kch, "out"), (11, mix(kch, kpu, 0.5), "lin"), (13, kpu, "out3"),
                       (15, kov, "lin"), (17, mix(kpu, kch, 0.45), "io"), (19, S(kch, fl=(0.22, 0.13, 0.62)), "io"),
                       (21, S(kwt, pel=(-0.23, 0.0, 0.975), fl=(0.25, 0.13, 0.36)), "io"), (23, S(kwt, fl=(0.27, 0.13, ANK + 0.08)), "io"),
                       (25, S(mix(kwt, ST, 0.5), fl=(0.27, 0.13, ANK)), "io"), (27, ST, "io")]

    # ------------------------------------------------------------------ kick_round: chute ALTO com a perna de trás
    # (direita, lado da câmera: a perna fica sempre à vista). Peso passa para o pé esquerdo (fixo), joelho direito
    # sobe à frente do corpo na altura do peito, a perna estica na altura da cabeça e o tronco tomba para trás.
    rsh = S(ST, pel=(0.16, 0.0, 0.965), pr=(18, 0, 0), ch=(4, -6, -2), hd=(-10, -2, 0),
            hl=(0.36, 0.22, 1.38), hr=(0.06, -0.34, 1.26), ftr=(38, 30, 0), tor=25.0)
    rlift = S(rsh, pel=(0.34, 0.0, 0.975), fr=(-0.06, -0.14, 0.34), ftr=(36, 40, 0), kr=(1.0, -0.3, 0.6), tor=15.0)
    rch = S(rsh, pel=(0.345, 0.0, 0.99), pr=(4, -10, 0), ch=(2, -12, 0), hd=(-6, 4, 0),
            fr=(0.77, -0.12, 0.62), ftr=(30, 50, 0), kr=(1.0, -0.1, 0.8), tor=10.0,
            hl=(0.24, 0.28, 1.40), hr=(-0.04, -0.36, 1.30), kl=(1.0, 0.25, 0.2))
    rex0 = S(rch, pel=(0.355, 0.0, 0.995), pr=(-4, -22, 0), ch=(0, -18, 2), hd=(0, 16, 0),
             hl=(0.08, 0.32, 1.36), el=(-0.7, 0.6, 0.0), hr=(-0.20, -0.36, 1.22), er=(-0.8, -0.4, 0.0),
             ftr=(20, -40, 0), tor=-10.0)
    rex = legreach(rex0, "r", (1.0, 0.0, KZ), pole=(0.0, 0.0, 1.0))
    rov = legreach(add(rex0, pel=(0.01, 0, 0)), "r", (1.0, 0.0, KZ + 0.02), pole=(0.0, 0.0, 1.0))
    rdn = S(rsh, pel=(0.31, 0.0, 0.975), fr=(-0.10, -0.14, 0.28), ftr=(38, 20, 0), kr=(1.0, -0.4, 0.4))
    M["kick_round"] = [(1, ST), (3, mix(ST, rsh, 0.6), "out"), (5, rlift, "io"), (7, mix(rlift, rch, 0.55), "io"), (9, rch, "out"),
                       (11, mix(rch, rex, 0.5), "lin"), (13, rex, "out3"), (15, rov, "lin"), (17, mix(rex, rch, 0.55), "io"),
                       (19, rch, "io"), (21, mix(rch, rdn, 0.6), "io"), (23, S(rdn, fr=(-0.20, -0.15, ANK + 0.10)), "io"),
                       (25, S(rsh, fr=(-0.27, -0.15, ANK)), "io"), (27, mix(rsh, ST, 0.6), "io"), (29, ST, "io")]

    # ------------------------------------------------------------------ hit_high: cabeça e tronco jogados para trás
    hh = S(ST, pel=(-0.09, 0.0, 0.965), pr=(26, -12, 0), ch=(8, -26, 4), hd=(-6, 34, 6),
           hl=(0.22, 0.32, 1.50), el=(-0.6, 0.7, 0.2), hr=(-0.02, -0.36, 1.12), er=(-0.8, -0.5, 0.0),
           claw=1.0, kl=(1.0, 0.25, 0.3))
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (5, add(hh, pel=(-0.012, 0, 0), hd=(0, 4, 0)), "lin"),
                     (7, mix(hh, ST, 0.4), "io"), (10, mix(hh, ST, 0.8), "io"), (13, ST, "io")]
    # hit_low: soco no estômago, dobra na cintura
    hlw = S(ST, pel=(-0.08, 0.0, 0.93), pr=(26, 18, 0), ch=(6, 30, 0), hd=(-8, -20, 0),
            hl=(0.30, 0.16, 1.00), el=(-0.5, 0.8, -0.4), hr=(0.18, -0.28, 0.92), er=(-0.6, -0.7, -0.2),
            kl=(1.0, 0.25, 0.3), kr=(1.0, -0.5, 0.2), claw=1.0)
    M["hit_low"] = [(1, ST), (3, hlw, "out3"), (5, add(hlw, pel=(-0.012, 0, -0.005), ch=(0, 3, 0)), "lin"),
                    (7, mix(hlw, ST, 0.4), "io"), (10, mix(hlw, ST, 0.8), "io"), (13, ST, "io")]

    # ------------------------------------------------------------------ block: os dois antebraços na frente do rosto
    bl = S(ST, pel=(-0.04, 0.0, 0.965), pr=(24, 8, 0), ch=(6, 8, -2), hd=(-10, -12, 0),
           hl=(0.32, 0.15, 1.66), el=(0.1, 0.6, -1.0), wl=(0, -50, 0), twl=-70.0, claw=0.3,
           hr=(0.24, -0.20, 1.52), er=(0.0, -0.6, -1.0), wr=(0, -30, 0), brilho=1.3)
    M["block"] = [(1, mix(ST, bl, 0.36), "out"), (3, mix(ST, bl, 0.74), "out"), (5, bl, "io")]

    # ------------------------------------------------------------------ knockdown: arco para trás, deita, quica
    kd1 = S(ST, pel=(-0.10, 0.0, 0.97), pr=(26, -14, 0), ch=(8, -22, 4), hd=(-6, 26, 4),
            hl=(0.16, 0.34, 1.52), el=(-0.6, 0.7, 0.2), hr=(-0.08, -0.34, 1.20), er=(-0.8, -0.4, 0.0), claw=1.0)
    kd2 = S(kd1, pel=(-0.26, 0.0, 0.92), pr=(16, -34, 0), ch=(4, -16, 0), hd=(0, 20, 0),
            fl=(0.20, 0.13, 0.30), ftl=(10, -30, 0), kl=(1.0, 0.2, 1.0), fr=(-0.30, -0.15, ANK), ftr=(30, 0, 0),
            hl=(-0.20, 0.34, 1.62), hr=(-0.44, -0.30, 1.40))
    kd3 = S(kd2, pel=(-0.46, 0.0, 0.70), pr=(8, -58, 0), ch=(2, -10, 0), hd=(0, 16, 0),
            fl=(0.10, 0.15, 0.56), ftl=(10, -60, 0), kl=(0.6, 0.2, 1.0), fr=(-0.12, -0.17, 0.40),
            ftr=(20, -50, 0), kr=(0.6, -0.3, 1.0), hl=(-0.62, 0.32, 1.30), hr=(-0.78, -0.28, 1.12))
    lie = {"pel": (-0.66, 0.0, 0.20), "pr": (6, -86, 0), "ch": (0, 4, 0), "hd": (0, 14, 0),
           "fl": (0.26, 0.16, 0.10), "ftl": (10, -70, 0), "kl": (0.0, 0.2, 1.0), "tol": 0.0,
           "fr": (0.18, -0.18, 0.10), "ftr": (0, -70, 0), "kr": (0.0, -0.2, 1.0), "tor": 0.0,
           "hl": (-1.02, 0.30, 0.16), "el": (0.0, 0.5, 1.0), "hr": (-1.06, -0.28, 0.14), "er": (0.0, -0.5, 1.0),
           "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
           "fist": 0.0, "claw": 0.6, "brilho": 0.7}
    bounce = add(lie, pel=(0.0, 0, 0.05), pr=(0, 6, 0), hd=(0, -10, 0), fl=(0, 0, 0.10), fr=(0, 0, 0.07),
                 hl=(0.04, 0, 0.06), hr=(0.04, 0, 0.06))
    M["knockdown"] = [(1, ST), (3, kd1, "out"), (6, kd2, "io"), (9, kd3, "io"), (11, mix(kd3, lie, 0.6), "in"),
                      (13, lie, "in"), (15, bounce, "out"), (17, lie, "in"), (21, add(lie, hd=(0, 3, 0)), "io"),
                      (25, add(lie, hd=(0, 4, 0)), "io")]
    # getup: senta, apoia a mão e o joelho, sobe, guarda (4 desenhos-chave)
    g1 = S(lie, pel=(-0.62, 0.0, 0.24), pr=(6, -40, 0), ch=(0, 30, 0), hd=(0, -10, 0),
           fl=(0.02, 0.16, 0.10), ftl=(10, -10, 0), kl=(0.6, 0.2, 1.0), fr=(0.12, -0.18, 0.10), ftr=(0, -20, 0),
           hl=(-0.40, 0.30, 0.70), hr=(-0.86, -0.30, 0.08), er=(-0.4, -0.6, 0.6), brilho=1.1)
    g2 = S(g1, pel=(-0.50, 0.0, 0.42), pr=(20, 14, 0), ch=(4, 24, 0), hd=(-6, -24, 0),
           fl=(-0.20, 0.16, ANK), ftl=(10, 10, 0), kl=(1.0, 0.3, 0.4),
           fr=(-0.66, -0.18, 0.08), ftr=(30, 60, 0), tor=50.0, kr=(0.2, -0.3, -1.0),
           hr=(-0.30, -0.32, 0.08), er=(-0.6, -0.7, 0.3), hl=(-0.04, 0.30, 0.86), brilho=1.3)
    g3 = S(ST, pel=(-0.40, 0.0, 0.76), pr=(24, 22, 0), ch=(6, 20, 0), hd=(-8, -26, 0),
           fl=(-0.08, 0.14, ANK), fr=(-0.64, -0.16, ANK), ftr=(38, 10, 0),
           hl=(-0.04, 0.22, 1.10), hr=(-0.18, -0.32, 0.86), brilho=1.2)
    end = sf(ST, df=-0.34)
    M["getup"] = [(1, lie), (5, g1, "io"), (11, g2, "io"), (17, g3, "io"), (23, mix(g3, end, 0.7), "io"),
                  (27, end, "out"), (31, end, "lin")]

    # ------------------------------------------------------------------ victory: ergue a garra direita, no plano
    v0 = S(ST, pel=(0.0, 0.0, 0.99), pr=(24, -2, 0), ch=(6, -8, -2), hd=(-10, -10, 0),
           hl=(0.36, 0.30, 1.18), el=(-0.5, 0.8, -0.3), wl=(0, -40, 0),
           hr=(0.18, -0.30, 1.56), er=(-0.6, -0.6, -0.2), wr=(0, -30, 0), claw=0.6)
    vup = S(v0, ch=(6, -10, -2), hd=(-10, -12, 0), wr=(0, -10, 0), hl=(0.50, 0.30, 1.20), claw=1.0, brilho=1.8)
    # garra erguida para a frente e para cima (fica na frente da coroa, de perfil)
    vup = armreach(vup, "r", (0.85, -0.05, 1.0), ext=0.97, pole=(-0.3, -0.6, -0.5))
    M["victory"] = [(1, ST), (5, mix(ST, v0, 0.5), "io"), (9, v0, "io"), (13, mix(v0, vup, 0.6), "io"),
                    (17, vup, "out"), (25, add(vup, pel=(0, 0, 0.006), hr=(0, 0, 0.01), brilho=0.1), "io"),
                    (33, add(vup, brilho=-0.1), "io"), (41, add(vup, pel=(0, 0, 0.006), brilho=0.05), "io"),
                    (46, vup, "io")]

    # ------------------------------------------------------------------ intro: ergue-se de um joelho, guarda
    i0 = S(CR, pel=(-0.04, 0.0, 0.48), pr=(24, 30, 0), ch=(4, 32, 0), hd=(-6, 24, 0),
           fl=(0.30, 0.16, ANK), kl=(1.0, 0.3, 0.3),
           fr=(-0.38, -0.20, 0.10), ftr=(30, 80, 0), tor=60.0, kr=(0.6, -0.3, -1.0),
           hr=(0.30, -0.28, 0.10), er=(-0.6, -0.7, 0.3), wr=(0, -10, 0),
           hl=(0.30, 0.24, 0.62), el=(-0.4, 0.8, -0.2), brilho=0.15, claw=0.9)
    i1 = add(i0, hd=(0, -18, 0), ch=(0, -6, 0), brilho=0.35)
    i2 = S(ST, pel=(-0.04, 0.0, 0.80), pr=(24, 18, 0), ch=(6, 12, -2), hd=(-10, -12, 0),
           fr=(-0.30, -0.18, ANK), ftr=(38, 0, 0), hr=(0.22, -0.32, 0.86), hl=(0.36, 0.22, 1.08), brilho=0.8)
    rise = S(ST, pel=(-0.02, 0.0, 1.00), pr=(24, -4, 0), ch=(6, -12, -2), hd=(-10, -18, 0),
             hl=(0.48, 0.28, 1.30), el=(-0.5, 0.7, -0.6), wl=(0, -40, 0),
             hr=(0.20, -0.30, 1.40), er=(-0.6, -0.6, -0.4), wr=(0, -40, 0), brilho=1.7, claw=1.0)
    M["intro"] = [(1, i0), (5, i0, "lin"), (11, i1, "io"), (17, add(i1, brilho=0.2), "io"), (23, i2, "io"),
                  (29, rise, "out"), (35, add(rise, brilho=0.1), "io"), (40, ST, "io")]

    # ------------------------------------------------------------------ crouch / crouch_down / crouch_block
    br = add(CR, pel=(0, 0, -0.010), ch=(0, 2, 0), hl=(0, 0, -0.008), hr=(0, 0, -0.006))
    M["crouch"] = [(1, CR), (16, br, "io"), (31, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.36)), (3, mix(ST, CR, 0.74), "out"), (5, CR, "out")]
    cb = S(CR, pel=(-0.05, 0.0, 0.57), ch=(6, 14, -2), hd=(-10, -30, 0),
           hl=(0.32, 0.14, 1.26), el=(0.1, 0.6, -1.0), wl=(0, -50, 0), twl=-70.0, claw=0.3,
           hr=(0.24, -0.20, 1.12), er=(0.0, -0.6, -1.0), wr=(0, -30, 0), brilho=1.3)
    M["crouch_block"] = [(1, mix(CR, cb, 0.4), "out"), (3, mix(CR, cb, 0.78), "out"), (5, cb, "io")]

    # ------------------------------------------------------------------ crouch_punch: palma baixa, braço esticado
    cpa = S(CR, ch=(10, 8, -2), hl=(0.30, 0.17, 1.06), el=(-0.6, 0.7, -0.4))
    cph0 = S(CR, pel=(0.05, 0.0, 0.57), pr=(26, 28, 0), ch=(12, 12, -2), hd=(-16, -26, 0),
             hr=(0.14, -0.30, 0.94), wl=(0, -60, 0), twl=-70.0, claw=0.2)
    cph = armreach(cph0, "l", (1.0, -0.05, 0.0))
    cpo = armreach(add(cph0, pel=(0.012, 0, 0)), "l", (1.0, -0.05, -0.02))
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, cph, "out3"), (7, cpo, "lin"), (9, mix(cph, CR, 0.3), "io"),
                         (11, mix(cph, CR, 0.62), "io"), (13, mix(cph, CR, 0.88), "io"), (15, CR, "io")]

    # ------------------------------------------------------------------ crouch_kick: rasteira longa rente ao chão
    s0 = S(CR, pel=(-0.06, 0.0, 0.48), pr=(24, 40, 0), ch=(6, 18, -2), hd=(-10, -40, 0),
           hr=(0.40, -0.30, 0.15), er=(-0.4, -0.7, 0.4), wr=(0, -20, 0), claw=1.0,
           fl=(0.24, 0.17, ANK), kl=(1.0, 0.3, 0.6), fr=(-0.40, -0.22, 0.08), ftr=(38, 50, 0), tor=45.0,
           kr=(1.0, -0.4, -0.5), hl=(0.20, 0.28, 0.84))
    s1 = S(s0, pel=(-0.04, 0.0, 0.42), fl=(0.50, 0.20, ANK), kl=(0.8, 0.3, 1.0), ftl=(20, 0, 0))
    s2_0 = S(s0, pel=(-0.02, 0.0, 0.38), pr=(22, 46, 0), ch=(6, 18, -2), hd=(-10, -44, 0),
             hl=(-0.04, 0.34, 0.66), el=(-0.6, 0.6, 0.2), ftl=(30, -50, 0), tol=-10.0)
    s2 = legreach(s2_0, "l", (1.0, 0.03, -0.44), pole=(0.0, 0.0, 1.0))
    s3 = legreach(add(s2_0, pel=(0.01, 0, 0)), "l", (1.0, 0.03, -0.45), pole=(0.0, 0.0, 1.0))
    M["crouch_kick"] = [(1, CR), (3, mix(CR, s0, 0.6), "out"), (5, s0, "io"), (7, s1, "in"), (9, s2, "out3"),
                        (11, s3, "lin"), (13, s2, "io"), (15, mix(s2, s1, 0.6), "io"), (17, s0, "io"),
                        (20, mix(s0, CR, 0.6), "io"), (23, CR, "io")]

    # ------------------------------------------------------------------ jump: sobe esticado, encolhe, desce
    jup = S(ST, pel=(0.0, 0.0, 1.00), pr=(24, 0, 0), ch=(6, -6, -2), hd=(-10, -12, 0),
            fl=(0.08, 0.14, -0.04), ftl=(10, 50, 0), kl=(1.0, 0.2, 0.0), fr=(-0.16, -0.17, -0.02), ftr=(30, 55, 0),
            kr=(1.0, -0.4, 0.0), hl=(0.30, 0.26, 1.56), el=(-0.4, 0.7, -0.4), hr=(0.06, -0.30, 1.50),
            er=(-0.5, -0.6, -0.3))
    tuck = S(jup, pr=(24, 18, 0), ch=(6, 14, -2), hd=(-10, -22, 0),
             fl=(0.26, 0.16, 0.60), ftl=(10, 30, 0), kl=(1.0, 0.2, 0.6), fr=(0.04, -0.18, 0.50), ftr=(30, 30, 0),
             kr=(1.0, -0.3, 0.6), hl=(0.40, 0.22, 1.30), hr=(0.20, -0.30, 1.16))
    land = S(ST, pel=(0.0, 0.0, 1.00), pr=(24, 8, 0), ch=(6, 4, -2), hd=(-10, -14, 0),
             fl=(0.24, 0.14, 0.14), ftl=(10, 10, 0), kl=(1.0, 0.25, 0.3),
             fr=(-0.22, -0.16, 0.12), ftr=(36, 10, 0), kr=(1.0, -0.4, 0.2))
    M["jump"] = [(1, mix(ST, jup, 0.45)), (3, jup, "out"), (6, mix(jup, tuck, 0.55), "io"), (9, tuck, "out"),
                 (17, add(tuck, fl=(0, 0, 0.02), fr=(0, 0, 0.02)), "io"),
                 (21, mix(tuck, land, 0.5), "io"), (25, land, "out"), (29, land, "lin")]
    # jump_kick: perna esquerda esticada para a frente e para baixo, a outra encolhida (corpo compacto)
    jkc = S(tuck, fl=(0.34, 0.15, 0.66), kl=(1.0, 0.2, 0.8), pr=(20, 6, 0), ch=(6, 4, -2))
    jkk0 = S(tuck, pel=(-0.04, 0.0, 1.00), pr=(18, -12, 0), ch=(6, -8, -2), hd=(-10, -2, 0),
             fr=(-0.04, -0.18, 0.56), hl=(0.20, 0.26, 1.42), el=(-0.5, 0.7, -0.4), hr=(-0.06, -0.34, 1.24),
             ftl=(10, -40, 0), tol=-10.0)
    jkk = legreach(jkk0, "l", (1.0, 0.0, -0.55), pole=(0.0, 0.0, 1.0))
    M["jump_kick"] = [(1, tuck), (3, jkc, "out"), (5, jkk, "out3"), (7, legreach(add(jkk0, pel=(0.01, 0, 0)), "l", (1.0, 0.0, -0.56)), "lin"),
                      (11, jkk, "lin"), (15, add(jkk, pel=(0, 0, 0.004)), "lin")]
    # jump_punch: tronco inclina à frente e a garra direita estica reta à frente (longe dos joelhos)
    jpa = S(tuck, ch=(10, 8, -2), hr=(0.0, -0.32, 1.34), er=(-0.8, -0.5, -0.2), claw=1.0)
    jph0 = S(tuck, pr=(14, 24, 0), ch=(-8, 22, 2), hd=(4, -30, 0),
             fl=(0.10, 0.16, 0.56), fr=(-0.16, -0.18, 0.50), kl=(1.0, 0.2, 0.5), kr=(1.0, -0.3, 0.5),
             hl=(0.18, 0.30, 1.18), el=(-0.7, 0.6, -0.2), wr=(0, 20, 0), claw=1.0)
    jph = armreach(jph0, "r", (1.0, 0.02, -0.12), pole=(0.0, -0.3, -1.0))
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (5, mix(jpa, jph, 0.5), "lin"), (7, jph, "out3"),
                       (9, armreach(add(jph0, pel=(0.01, 0, 0)), "r", (1.0, 0.02, -0.14), pole=(0.0, -0.3, -1.0)), "lin"),
                       (12, jph, "lin")]

    # ------------------------------------------------------------------ special: TRONO DE ESTILHAÇOS
    # a garra direita sobe por cima e um pouco atrás da cabeça (longe da coroa, de perfil), fecha, desce em arco
    # pela frente (2 desenhos de descida) e bate no chão no quadro 19 (lancar = 9). Tempo igual ao de antes.
    sp1b = S(ST, pel=(-0.07, 0.0, 0.99), pr=(30, -8, 0), ch=(10, -16, 0), hd=(-12, -14, 0),
             wr=(0, -40, 0), claw=1.0,
             hl=(0.54, 0.24, 1.34), el=(-0.4, 0.8, -0.6), brilho=1.6, fistr=0.0, clawr=1.0,
             fl=(0.27, 0.13, ANK), fr=(-0.27, -0.15, ANK))
    # garra bem acima e ATRÁS da cabeça (braço reto para cima e para trás): de perfil não cobre a coroa
    sp1 = armreach(sp1b, "r", (-0.55, -0.08, 1.0), ext=0.97, pole=(-0.6, -0.4, 0.4))
    sp2 = armreach(S(sp1b, pel=(-0.08, 0.0, 1.00), ch=(10, -20, 0)), "r", (-0.62, -0.08, 1.0), ext=0.98,
                   pole=(-0.6, -0.4, 0.4))
    sp2 = S(sp2, fistr=0.85, clawr=0.0, brilho=2.0)
    d1 = armreach(S(sp2, pel=(0.00, 0.0, 0.97), pr=(24, 4, 0), ch=(4, -4, 0), hd=(-10, -16, 0),
                    hl=(0.34, 0.26, 1.20)), "r", (0.60, -0.05, 1.0), ext=0.97, pole=(-0.8, -0.4, 0.3))
    d2 = S(d1, pel=(0.05, 0.0, 0.88), pr=(18, 16, 0), ch=(0, 16, -2), hd=(-6, -26, 0),
           hr=(0.64, -0.26, 1.40), er=(-0.6, -0.4, -0.4), hl=(0.20, 0.32, 1.10), fl=(0.36, 0.13, ANK + 0.05))
    d3 = S(d2, pel=(0.08, 0.0, 0.78), pr=(18, 26, 0), ch=(0, 24, -2), hd=(-6, -34, 0),
           hr=(0.70, -0.25, 0.72), er=(-0.4, -0.5, 0.2), fl=(0.42, 0.14, ANK + 0.01))
    slam = S(ST, pel=(0.09, 0.0, 0.70), pr=(18, 32, 0), ch=(0, 28, -2), hd=(-6, -40, 0),
             hr=(0.66, -0.24, 0.14), er=(-0.3, -0.6, 0.6), wr=(0, 30, 0), fistr=1.0, clawr=0.0,
             hl=(0.04, 0.36, 1.02), el=(-0.6, 0.6, -0.2),
             fl=(0.44, 0.14, ANK), kl=(1.0, 0.35, 0.0), fr=(-0.36, -0.17, ANK), ftr=(36, 30, 0), tor=30.0,
             kr=(1.0, -0.5, -0.2), brilho=2.2)
    rec = S(mix(slam, ST, 0.55), brilho=1.4, fl=(0.40, 0.13, ANK))
    M["special"] = [(1, ST), (5, mix(ST, sp1, 0.6), "out"), (9, sp1, "out"), (11, sp2, "io"),
                    (13, d1, "in"), (15, d2, "lin"), (17, d3, "lin"), (19, slam, "out"),
                    (21, add(slam, pel=(0, 0, -0.012), hr=(0.01, 0, -0.01)), "out"),
                    (25, add(slam, pel=(0, 0, -0.008)), "lin"), (29, mix(slam, rec, 0.6), "io"), (33, rec, "io"),
                    (38, S(ST, fistr=0.0, clawr=0.75), "io")]
    return M, EXTRA


SPECIAL_LAUNCH_SRC = 19
LOOP_ACTS = {"idle", "crouch", "walk_fwd", "walk_back"}


def frames_of(name, keys, extra=None, trim=0):
    full = expand(keys)
    n = int(full[-1][0]) - trim
    out = []
    for f in range(1, n + 1):
        P = sample(full, f)
        if extra: P = extra(f, dict(P))
        out.append(P)
    return out


def make_action3(rig, name, keys, extra=None, trim=0):
    arm = rig.arm
    old = bpy.data.actions.get(name)
    if old: bpy.data.actions.remove(old)
    act = bpy.data.actions.new(name)
    arm.animation_data_create(); arm.animation_data.action = act
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
    prev = {}
    for f, P in enumerate(frames_of(name, keys, extra, trim), start=1):
        basis, loc, H = rig.solve(P)
        basis["coroa"] = Quaternion()          # coroa presa: o osso nunca gira nem sobe
        for b in rig.order:
            q = basis[b]
            if b in prev and q.dot(prev[b]) < 0: q = -q
            prev[b] = q
            pb = arm.pose.bones[b]; pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=f, group=b)
        pb = arm.pose.bones["pelvis"]; pb.location = loc
        pb.keyframe_insert("location", frame=f, group="pelvis")
        pc = arm.pose.bones["coroa"]; pc.location = (0.0, 0.0, 0.0)
        pc.keyframe_insert("location", frame=f, group="coroa")
        arm["brilho"] = float(P.get("brilho", 1.0))
        arm.keyframe_insert('["brilho"]', frame=f)
    act.use_fake_user = True
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    return act


# ============================================================ prévia (bonecos de palito, câmera do jogo)
CHAINS = [("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head", "coroa"),
          ("spine_03", "clavicle_l", "upperarm_l", "lowerarm_l", "hand_l", "middle_01_l"),
          ("spine_03", "clavicle_r", "upperarm_r", "lowerarm_r", "hand_r", "middle_01_r"),
          ("pelvis", "thigh_l", "calf_l", "foot_l", "ball_l"),
          ("pelvis", "thigh_r", "calf_r", "foot_r", "ball_r")]


def project(H):
    y, p = math.radians(20.0), math.radians(6.0)
    d = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)))
    right = Vector((d.y, -d.x, 0)).normalized(); up = right.cross(d).normalized()
    k = 63 * 1.27
    return {b: (v.dot(right) * k, -v.dot(up) * k, v.dot(d)) for b, v in H.items()}


def preview(outdir, names, M, EXTRA):
    from PIL import Image, ImageDraw
    os.makedirs(outdir, exist_ok=True)
    stats = {}
    for name in names:
        fr = frames_of(name, M[name], EXTRA.get(name), 1 if name in LOOP_ACTS else 0)
        draws = fr[::2]
        pts = [project(RIG.solve(P)[2]) for P in draws]
        cw = 150; W = cw * len(pts); Hh = 240
        im = Image.new("RGB", (W, Hh), (24, 24, 34)); dr = ImageDraw.Draw(im)
        for i, pp in enumerate(pts):
            ox = cw * i + 60; oy = 220
            dr.line([(cw * i, oy), (cw * i + cw, oy)], fill=(60, 60, 70))
            for ch in sorted(CHAINS, key=lambda c: -pp[c[-2]][2]):
                col = (110, 90, 170) if ch[-1].endswith("_l") else ((230, 200, 255) if ch[-1].endswith("_r") else (200, 200, 210))
                dr.line([(ox + pp[b][0], oy + pp[b][1]) for b in ch], fill=col, width=3)
            hx, hy = pp["head"][:2]; dr.ellipse([ox + hx - 6, oy + hy - 14, ox + hx + 6, oy + hy - 2], outline=(220, 220, 230))
            dr.text((cw * i + 3, 3), str(i), fill=(255, 220, 120))
        dr.text((3, Hh - 14), name, fill=(255, 220, 120))
        im.save(os.path.join(outdir, name + ".png"))
        jumps = []
        for a, b in zip(pts, pts[1:]):
            jumps.append(max(math.hypot(a[k][0] - b[k][0], a[k][1] - b[k][1]) for k in ("hand_l", "hand_r", "foot_l", "foot_r", "pelvis")))
        st = project(RIG.solve(ST if not name.startswith("crouch") or name == "crouch_down" else CR)[2])
        def dif(p): return max(math.hypot(p[k][0] - st[k][0], p[k][1] - st[k][1]) for k in ("hand_l", "hand_r", "foot_l", "foot_r", "pelvis"))
        stats[name] = dict(n=len(pts), salto_max=round(max(jumps) if jumps else 0, 1),
                           salto_q=int(max(range(len(jumps)), key=lambda i: jumps[i])) if jumps else -1,
                           ini=round(dif(pts[0]), 1), fim=round(dif(pts[-1]), 1))
        # equilíbrio aproximado (mesma regra do equilibrio.py, na projeção da câmera)
        SEG = [("head", "neck_01", 0.081), ("spine_03", "pelvis", 0.497)]
        for sd in "lr":
            SEG += [("upperarm_" + sd, "lowerarm_" + sd, 0.028), ("lowerarm_" + sd, "hand_" + sd, 0.022),
                    ("thigh_" + sd, "calf_" + sd, 0.100), ("calf_" + sd, "foot_" + sd, 0.061)]
        fora = []
        for i, pp in enumerate(pts):
            ms = sum(w for *_, w in SEG)
            c = sum((pp[a][0] + pp[b][0]) / 2 * w for a, b, w in SEG) / ms / 80.0
            gy = max(pp[k][1] for k in ("ball_l", "ball_r", "foot_l", "foot_r")) + 3
            mid = {sd: ((pp["foot_" + sd][0] + pp["ball_" + sd][0]) / 160.0, (gy - (pp["foot_" + sd][1] + pp["ball_" + sd][1]) / 2) / 80.0) for sd in "lr"}
            chs = [mid[sd][0] for sd in "lr" if mid[sd][1] < 0.16]
            if not chs: continue
            lo, hi = min(chs) - 0.06, max(chs) + 0.18
            fo = max(lo - c, c - hi, 0)
            if fo > 0.01: fora.append("q%d:%+.0fcm" % (i, (fo if c > hi else -fo) * 100))
        stats[name]["fora_base"] = fora
        print("PREV", name, stats[name])
    json.dump(stats, open(os.path.join(outdir, "stats.json"), "w"), indent=1)


def main():
    global RIG
    bpy.ops.wm.open_mainfile(filepath=SRC)
    arm = bpy.data.objects["Solennar"]
    RIG = Rig(arm)
    M, EXTRA = moves()
    names = [n for n in M if not ONLY or n in ONLY]
    if "--preview" in ARGS:
        preview(ARGS[ARGS.index("--preview") + 1], names, M, EXTRA); return
    for name in names:
        act = make_action3(RIG, name, M[name], extra=EXTRA.get(name), trim=1 if name in LOOP_ACTS else 0)
        if name == "special": act["evento"] = {"lancar": (SPECIAL_LAUNCH_SRC - 1) // 2}
        if name == "getup": act["origem_de"] = "knockdown"
        print("ACT", name, act.frame_range[:])
    arm.animation_data.action = None
    arm["brilho"] = 1.0
    if "--manto" in ARGS:
        import manto_pesos; manto_pesos.run()
    bpy.ops.file.make_paths_absolute()
    bpy.ops.wm.save_as_mainfile(filepath=DST, copy=True)
    print("SALVO", DST)


main()
