"""OGRUM — 4ª passada (19/12): só o kick_round refeito (kick_round_v4); resto = 3ª passada.\nOGRUM — terceira passada (18/12): poses-chave refeitas do zero nas 23 ações + avental com 2 ossos próprios.
uso: ~/bvenv/bin/python o_anim3.py -- [--only a,b] [--src blend] [--dst blend]
Lê o blend original (rig/malha/materiais), recria as actions com IK (núcleo ogrum_anim_core, só leitura) e grava
/root/anim3/ogrum/anim_v3.blend.

Câmera do jogo: ortográfica, yaw 20 / pitch 6, câmera do lado -X (lado DIREITO dele = perto da câmera).
Convenção de giro (pr/ch yaw): +70 = peito de frente para a câmera, -20 = perfil puro. Guarda em +18 (3/4 fechado);
nenhum quadro passa de +35 (frente) nem de -38 (costas).
Lado perto da câmera: braço direito (punho-bigorna) e perna direita (de trás). Por isso o direto, os chutes e
o chute no ar usam o lado direito: o membro que bate passa NA FRENTE do corpo, nunca atrás dele.
Escala 1,0 sempre (só rotação + posição da bacia); nada de smear.
"""
import sys, os, math
import bpy
from mathutils import Vector, Quaternion, Matrix
sys.path.insert(0, "/home/ruina/work/scripts")
from ogrum_anim_core import *          # Rig, expand, sample, mix, add, ease, W, C

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d):
    return ARGS[ARGS.index(k) + 1] if k in ARGS else d
ONLY = [x for x in arg("--only", "").split(",") if x]
SRC = arg("--src", "/root/blends6/out/ogrum/o_final.blend")
DST = arg("--dst", "/root/anim4/ogrum/anim_v4.blend")
ANK = 0.102


def S(base, **kw):
    P = dict(base); P.update(kw); return P


def sf(P, df=0.0, du=0.0, keys=("pel", "hl", "hr", "fl", "fr")):
    Q2 = dict(P)
    for k in keys:
        f, l, u = Q2[k]; Q2[k] = (f + df, l, u + du)
    return Q2


# ============================================================ guarda (todas as ações partem/voltam daqui)
ST = {
    "pel": (0.0, 0.0, 0.93), "pr": (12, 6, 0), "ch": (6, 16, -2), "hd": (-6, -16, 0),
    "fl": (0.34, 0.15, ANK), "ftl": (8, 0, 0), "kl": (1.0, 0.25, 0.15), "tol": 0.0,
    "fr": (-0.36, -0.22, ANK), "ftr": (28, 0, 0), "kr": (1.0, -0.35, 0.05), "tor": 0.0,
    "hl": (0.50, 0.10, 1.46), "el": (-0.35, 0.55, -0.75),
    "hr": (0.38, -0.30, 1.32), "er": (-0.35, -0.30, -0.9),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, -10, 0), "wr": (0, 10, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0, "brilho": 1.0,
}
# agachado: base larga, tronco curvado, guarda baixa na frente do peito
CR = S(ST, pel=(-0.04, 0.0, 0.53), pr=(12, 24, 0), ch=(6, 22, -2), hd=(-6, -40, 0),
       fl=(0.36, 0.17, ANK), kl=(1.0, 0.35, 0.3),
       fr=(-0.38, -0.24, ANK + 0.02), ftr=(28, 18, 0), tor=20.0, kr=(1.0, -0.5, 0.1),
       hl=(0.50, 0.12, 1.06), el=(-0.3, 0.6, -0.8), hr=(0.40, -0.28, 0.90), er=(-0.3, -0.3, -0.9))


# ============================================================ KICK_ROUND v4 (19/12): chute forte de gigante
RIG = None
OFS_L0 = (0.256, -0.124, 0.011)     # mão - ombro na guarda (medido no ST)
OFS_R0 = (0.296, -0.010, -0.153)


def kick_round_v4():
    """Bota do gigante: a perna de trás (lado da câmera) sobe quase reta num arco NO PLANO DA TELA, como um pêndulo
    pesado, e acerta com a sola na altura do peito. A bacia vai e fica em cima do pé de apoio (nunca passa dele),
    o tronco tomba para trás de perfil e os DOIS punhos ficam fechados na frente do peito, presos aos ombros
    (nada de braço aberto para trás). A perna desce pela frente e volta para o lugar com uma pisada que afunda a
    bacia (peso). Escala 1,0; só rotações e posição da bacia."""
    KT = dict(pr=(-4.0, -26.0, 0.0), ch=(-4.0, -2.0, 0.0), hd=(-2.0, 26.0, 0.0))
    OFS_LK = (0.23, -0.13, 0.0); OFS_RK = (0.17, -0.03, -0.14)
    # (quadro blender, bacia f, bacia u, tronco s, ângulo da perna (graus a partir de "para baixo", + = frente), R/L)
    K = [(3, 0.07, 0.915, -0.15, None, None), (5, 0.16, 0.895, -0.10, None, None), (7, 0.23, 0.905, 0.25, -30, 0.92),
         (9, 0.27, 0.925, 0.45, -10, 0.82), (11, 0.39, 0.945, 0.65, 15, 0.80), (13, 0.38, 0.960, 0.82, 45, 0.82),
         (15, 0.42, 0.968, 0.94, 60, 0.72), (17, 0.44, 0.972, 1.00, 98, 0.56), (19, 0.43, 0.975, 1.00, 125, 0.995),
         (21, 0.43, 0.975, 1.00, 127, 0.995), (23, 0.43, 0.974, 1.00, 126, 0.99), (25, 0.44, 0.968, 0.92, 100, 0.60),
         (27, 0.40, 0.955, 0.78, 62, 0.72), (29, 0.37, 0.940, 0.60, 42, 0.82), (31, 0.36, 0.925, 0.42, 12, 0.80),
         (33, 0.26, 0.905, 0.25, -22, 0.80)]
    L = sum(RIG.len["leg_r"])

    def torso(P, s):
        for k in ("pr", "ch", "hd"):
            a0 = ST[k]; a1 = KT[k]
            if s >= 0: P[k] = tuple(x + (y - x) * s for x, y in zip(a0, a1))
            else:      P[k] = tuple(x + d * (-s) for x, d in zip(a0, ((0, 0, 0), (0, 8, 0), (0, -8, 0))[("pr", "ch", "hd").index(k)]))
        return P

    def arms(P, s, du=0.0):
        _, _, H = RIG.solve(P)
        t = max(0.0, min(1.0, s))
        for sd, o0, o1 in (("l", OFS_L0, OFS_LK), ("r", OFS_R0, OFS_RK)):
            sh = C(H["upperarm_" + sd])
            o = tuple(x + (y - x) * t for x, y in zip(o0, o1))
            P["h" + sd] = (sh[0] + o[0], sh[1] + o[1], sh[2] + o[2] + du)
        return P

    def leg(P, phi, r):
        _, _, H = RIG.solve(P)
        hp = C(H["thigh_r"]); R = r * L; a = math.radians(phi)
        P["fr"] = (hp[0] + R * math.sin(a), -0.20, max(ANK + 0.02, hp[2] - R * math.cos(a)))
        P["kr"] = (math.cos(a), -0.15, math.sin(a))
        yaw = 28.0 * max(0.0, 1.0 - max(0.0, phi + 30) / 60.0)
        P["ftr"] = (yaw, -0.72 * max(0.0, phi), 0.0); P["tor"] = 0.0
        return P

    keys = [(1, ST)]
    for fr, pf, pu, s, phi, r in K:
        P = dict(ST); P["pel"] = (pf, 0.0, pu); torso(P, s)
        if phi is None:     # carrega o peso: calcanhar de trás sobe, base afunda
            P["fr"] = (-0.35, -0.22, ANK + (0.02 if fr == 3 else 0.04)); P["ftr"] = (28, 14 if fr == 3 else 28, 0)
            P["tor"] = 14.0 if fr == 3 else 28.0
        else:
            leg(P, phi, r)
        arms(P, s)
        keys.append((fr, P, "lin"))
    # pisada pesada: o pé volta para o lugar, a bacia afunda e os punhos descem junto, depois sobe para a guarda
    for fr, pf, pu, dc, du in ((35, 0.08, 0.875, 7, -0.05), (37, 0.035, 0.885, 5, -0.04), (39, 0.01, 0.915, 2, -0.015)):
        P = dict(ST); P["pel"] = (pf, 0.0, pu)
        P["ch"] = (ST["ch"][0], ST["ch"][1] + dc, ST["ch"][2]); P["hd"] = (ST["hd"][0], ST["hd"][1] - dc, ST["hd"][2])
        arms(P, 0.0, du)
        keys.append((fr, P, "lin"))
    keys.append((41, ST, "io"))
    return keys


def moves():
    M = {}; EXTRA = {}
    # ------------------------------------------------------------------ idle: respiração pesada (fole)
    inh = add(ST, pel=(-0.005, 0, -0.016), ch=(0, -3, 0), hd=(0, 3, 0), hl=(0, 0, 0.018), hr=(0, 0, 0.012))
    M["idle"] = [(1, ST), (11, add(ST, pel=(0, 0, 0.004)), "io"), (19, inh, "io"), (33, ST, "io")]

    # ------------------------------------------------------------------ andar: 4 apoios por ciclo, guarda parada
    def walk(back=False):
        N = 24; STR = 0.46
        def ex(f, P):
            ph = ((f - 1) % N) / N
            out = dict(P)
            for s, sw0, base in (("l", 0.0, ST["fl"]), ("r", 0.5, ST["fr"])):
                a0 = sw0 if not back else (sw0 + 0.5) % 1.0
                dur = 0.40
                q = (ph - a0) % 1.0
                if q < dur:
                    t = q / dur; e = t * t * (3 - 2 * t)
                    df = (-STR / 2 + STR * e); du = 0.11 * math.sin(math.pi * t)
                    pitch = -10 * math.sin(math.pi * t) if not back else 8 * math.sin(math.pi * t)
                else:
                    t = (q - dur) / (1 - dur)
                    df = STR / 2 - STR * t; du = 0.0; pitch = 0.0
                if back: df = -df
                out["f" + s] = (base[0] + df, base[1], base[2] + du)
                ft = P["ft" + s]; out["ft" + s] = (ft[0], ft[1] + pitch, ft[2])
            land = [0.40, 0.90] if not back else [0.90, 0.40]
            dip = sum(math.exp(-(((ph - c + 0.5) % 1.0 - 0.5) / 0.08) ** 2) for c in land)
            sway = math.sin(2 * math.pi * (ph - 0.2))
            pel = P["pel"]
            out["pel"] = (pel[0], pel[1] + 0.02 * sway, pel[2] - 0.03 * dip + 0.01)
            pr = P["pr"]; out["pr"] = (pr[0] + 3 * sway, pr[1], pr[2] - 4 * sway)
            ch = P["ch"]; out["ch"] = (ch[0] - 3 * sway, ch[1] + 2 * dip, ch[2] + 3 * sway)
            for k in ("hl", "hr"):
                h = P[k]; out[k] = (h[0], h[1], h[2] - 0.02 * dip)
            return out
        return ex
    EXTRA["walk_fwd"] = walk(False); EXTRA["walk_back"] = walk(True)
    M["walk_fwd"] = [(1, ST), (25, ST, "lin")]
    M["walk_back"] = [(1, ST), (25, ST, "lin")]

    # ------------------------------------------------------------------ JAB (8 quadros): braço da frente
    # q0 guarda | q1 antecipação curta | q2-q3 ESTICADO na altura do ombro (ativo) | q4-q7 recolhe em 4 passos
    ja = add(ST, pel=(-0.02, 0, -0.01), pr=(-2, 0, 0), ch=(-2, 2, 0), hl=(-0.05, 0, -0.02))
    js = S(ST, pel=(0.07, 0.0, 0.92), pr=(20, 4, 0), ch=(12, 8, -2), hd=(-14, -10, 0),
           hl=(1.12, 0.06, 1.50), el=(0.0, 0.5, -1.0), twl=-50.0, wl=(0, 0, 0),
           hr=(0.38, -0.26, 1.38), er=(-0.35, -0.3, -0.9))
    jo = add(js, hl=(0.02, 0, 0.0), pel=(0.005, 0, 0))
    M["jab"] = [(1, ST), (3, ja, "out"), (5, js, "out3"), (7, jo, "lin"),
                (9, mix(js, ST, 0.26), "io"), (11, mix(js, ST, 0.52), "io"), (13, mix(js, ST, 0.78), "io"), (16, ST, "io")]

    # ------------------------------------------------------------------ CROSS (18 quadros): punho-bigorna reto
    # q1-q4 arma o punho ATRÁS da cabeça, na altura da orelha (no plano da tela) | q5-q6 segura armado (mais alto)
    # q7 lança com passo do pé da frente | q8-q10 ESTICADO na altura do ombro, ombro direito dentro (ativo)
    # q11-q17 recolhida legível em 7 passos e o pé da frente volta.
    c1 = S(ST, pel=(-0.07, 0.0, 0.91), pr=(22, 4, 0), ch=(10, 12, 0), hd=(-14, -12, 0),
           hr=(-0.12, -0.36, 1.56), er=(-0.6, -0.5, -0.5), wr=(0, 20, 0),
           hl=(0.52, 0.12, 1.48))
    c2 = add(c1, pel=(-0.015, 0, -0.005), hr=(-0.04, 0, 0.05), ch=(1, 0, 0))
    cgo = S(c2, pel=(0.06, 0.0, 0.91), pr=(4, 6, 0), ch=(-6, 14, 0), hd=(2, -16, 0),
            hr=(0.40, -0.32, 1.54), er=(-0.6, -0.6, -0.4),
            fl=(0.44, 0.15, ANK + 0.03), ftl=(8, -8, 0))
    cx = S(ST, pel=(0.17, 0.0, 0.90), pr=(-14, 8, 0), ch=(-20, 12, 0), hd=(10, -16, 0),
           hr=(1.40, -0.14, 1.50), er=(-0.2, -0.6, -0.8), twr=-30.0, wr=(0, 0, 0),
           hl=(0.36, 0.08, 1.38), el=(-0.5, 0.6, -0.6),
           fl=(0.50, 0.15, ANK), ftl=(8, 0, 0), kl=(1.0, 0.3, 0.1),
           fr=(-0.36, -0.22, ANK + 0.03), ftr=(28, 20, 0), tor=20.0, kr=(1.0, -0.3, 0.1))
    cxo = add(cx, hr=(0.03, 0, 0), pel=(0.01, 0, -0.005))
    def crec(t):
        P = mix(cx, ST, t); P["fl"] = lerp_param(cx["fl"], ST["fl"], min(1.0, t * 1.15)); return P
    M["cross"] = [(1, ST), (3, mix(ST, c1, 0.25), "io"), (5, mix(ST, c1, 0.5), "lin"), (7, mix(ST, c1, 0.75), "lin"),
                  (9, c1, "out"), (11, c2, "io"), (13, add(c2, hr=(-0.01, 0, 0.03)), "io"),
                  (15, cgo, "in"), (17, cx, "out3"), (19, cxo, "lin"), (21, mix(cx, cxo, 0.4), "lin"),
                  (23, crec(0.15), "io"), (25, crec(0.30), "lin"), (27, crec(0.45), "lin"), (29, crec(0.60), "lin"),
                  (31, crec(0.75), "lin"), (33, crec(0.90), "lin"), (35, ST, "io")]

    # ------------------------------------------------------------------ KICK_FRONT (19 q): chute médio, perna de trás
    # q1-q3 o peso vai para o pé da frente (rampa) | q4-q8 joelho sobe NA FRENTE do corpo | q9-q11 perna inteira
    # esticada na altura do quadril, tronco para trás (ativo) | q12-q14 recolhe o joelho | q15-q18 pousa e volta.
    kw = S(ST, pel=(0.43, 0.0, 0.98), pr=(4, 2, 0), ch=(0, 10, -2), hd=(-6, -10, 0),
           fr=(-0.08, -0.21, 0.26), ftr=(14, 20, 0), tor=10.0, kr=(1.0, -0.2, 0.4),
           hl=(0.50, 0.12, 1.46), hr=(0.32, -0.30, 1.30))
    kc = S(kw, pel=(0.45, 0.0, 1.01), pr=(-6, -4, 0), ch=(-2, 6, 0), hd=(-4, -4, 0),
           fr=(0.42, -0.20, 0.60), ftr=(0, 30, 0), kr=(1.0, -0.15, 0.6), tor=0.0,
           hl=(0.50, 0.14, 1.46), hr=(0.16, -0.36, 1.28), er=(-0.6, -0.3, -0.7),
           kl=(1.0, 0.2, 0.05))
    kx = S(kc, pel=(0.45, 0.0, 1.02), pr=(-10, -10, 0), ch=(-4, 2, 0), hd=(-4, 6, 0),
           fr=(1.44, -0.20, 1.03), ftr=(0, -62, 0), kr=(0.2, -0.05, 1.0), tor=-10.0,
           hl=(0.46, 0.16, 1.48), hr=(0.04, -0.38, 1.26), er=(-0.6, -0.3, -0.6))
    kxo = add(kx, fr=(0.02, 0, 0.01))
    def kup(t, A=None, B=None):     # pé sobe em arco: primeiro levanta, depois vai para a frente
        A = A or kw; B = B or kc
        P = mix(A, B, t); f0, l0, u0 = A["fr"]; f1, l1, u1 = B["fr"]
        P["fr"] = (f0 + (f1 - f0) * t * t * (3 - 2 * t), l0 + (l1 - l0) * t, u0 + (u1 - u0) * math.sin(math.pi / 2 * t))
        return P
    def tira(A, t1, t2):     # pé de trás sai do chão (calcanhar sobe, depois levanta) enquanto o peso vai à frente
        return (S(mix(ST, A, t1), fr=(-0.32, -0.22, ANK + 0.04), ftr=(28, 25, 0), tor=25.0, kr=(1.0, -0.3, 0.2)),
                S(mix(ST, A, t2), fr=(-0.22, -0.22, 0.17), ftr=(20, 20, 0), tor=12.0, kr=(1.0, -0.25, 0.3)))
    def pousa(A):            # pousa o pé um pouco à frente e volta à guarda com um passinho
        return (S(mix(A, ST, 0.4), fr=(-0.12, -0.22, ANK), ftr=ST["ftr"], tor=0.0, kr=ST["kr"]),
                S(mix(A, ST, 0.72), fr=(-0.26, -0.22, ANK + 0.03), ftr=ST["ftr"], tor=0.0, kr=ST["kr"]))
    k1, k2 = tira(kw, 0.38, 0.78); kl1, kl2 = pousa(kw)
    M["kick_front"] = [(1, ST), (3, k1, "io"), (5, k2, "lin"), (7, kw, "out"),
                       (9, kup(0.2), "lin"), (11, kup(0.42), "lin"), (13, kup(0.64), "lin"), (15, kup(0.84), "lin"), (17, kc, "out"),
                       (19, kx, "out3"), (21, kxo, "lin"), (23, kx, "lin"),
                       (25, mix(kx, kc, 0.36), "io"), (27, mix(kx, kc, 0.7), "io"), (29, kc, "out"),
                       (31, kup(0.62), "io"), (33, kup(0.3), "lin"), (35, kl1, "in"), (37, kl2, "io"), (39, ST, "io")]

    M["kick_round"] = kick_round_v4()
    # ------------------------------------------------------------------ HIT_HIGH / HIT_LOW / BLOCK
    hh = S(ST, pel=(-0.08, 0.0, 0.93), pr=(10, -6, 0), ch=(10, -20, 4), hd=(-4, 24, 8),
           hl=(0.38, 0.18, 1.52), el=(-0.6, 0.5, -0.4), hr=(0.22, -0.36, 1.36), er=(-0.6, -0.3, -0.6),
           fl=(0.34, 0.15, ANK), kl=(1.0, 0.25, 0.1))
    M["hit_high"] = [(1, ST), (3, hh, "out3"), (5, add(hh, ch=(0, -3, 0), hd=(0, 4, 0)), "out"),
                     (7, mix(hh, ST, 0.3), "io"), (9, mix(hh, ST, 0.6), "io"), (11, mix(hh, ST, 0.85), "io"), (13, ST, "io")]
    hlw = S(ST, pel=(-0.08, 0.0, 0.88), pr=(10, 22, 0), ch=(4, 34, 0), hd=(-4, -30, 0),
            hl=(0.44, 0.14, 1.24), el=(-0.4, 0.6, -0.7), hr=(0.34, -0.30, 1.14), er=(-0.4, -0.3, -0.8))
    M["hit_low"] = [(1, ST), (3, hlw, "out3"), (5, add(hlw, ch=(0, 4, 0), pel=(-0.01, 0, -0.01)), "out"),
                    (7, mix(hlw, ST, 0.3), "io"), (9, mix(hlw, ST, 0.6), "io"), (11, mix(hlw, ST, 0.85), "io"), (13, ST, "io")]
    bl = S(ST, pel=(-0.05, 0.0, 0.91), pr=(12, 8, 0), ch=(6, 12, -2), hd=(-6, -4, 0),
           hl=(0.46, 0.08, 1.60), el=(-0.2, 0.5, -1.0), twl=-30.0,
           hr=(0.42, -0.22, 1.46), er=(-0.2, -0.4, -1.0), twr=20.0)
    M["block"] = [(1, mix(ST, bl, 0.5), "out"), (3, bl, "out"), (5, add(bl, pel=(-0.008, 0, 0)), "io")]

    # ------------------------------------------------------------------ KNOCKDOWN: arco para trás, deita, quica
    kd1 = S(ST, pel=(-0.16, 0.0, 0.94), pr=(10, -14, 0), ch=(6, -26, 0), hd=(0, 20, 0),
            hl=(0.32, 0.30, 1.58), el=(-0.4, 0.8, 0.2), hr=(0.20, -0.42, 1.44), er=(-0.4, -0.8, 0.2),
            fl=(0.40, 0.15, 0.26), ftl=(8, -20, 0), kl=(1.0, 0.2, 0.4))
    kd2 = S(kd1, pel=(-0.44, 0.0, 0.70), pr=(8, -40, 0), ch=(4, -12, 0), hd=(0, 26, 0),
            fl=(0.24, 0.16, 0.50), kl=(0.5, 0.2, 1.0), fr=(-0.06, -0.22, 0.36), kr=(0.5, -0.2, 1.0),
            hl=(-0.40, 0.46, 1.10), hr=(-0.56, -0.50, 1.00))
    kd3 = S(kd2, pel=(-0.60, 0.0, 0.42), pr=(4, -66, 0), ch=(2, -4, 0),
            fl=(0.20, 0.18, 0.50), fr=(0.06, -0.22, 0.42), hl=(-0.80, 0.56, 0.50), hr=(-0.90, -0.56, 0.44))
    lie = {"pel": (-0.64, 0.0, 0.22), "pr": (0, -84, 0), "ch": (0, 6, 0), "hd": (0, 22, 0),
           "fl": (0.30, 0.20, 0.11), "ftl": (10, -70, 0), "kl": (0.0, 0.3, 1.0), "tol": 0.0,
           "fr": (0.24, -0.24, 0.11), "ftr": (-10, -70, 0), "kr": (0.0, -0.3, 1.0), "tor": 0.0,
           "hl": (-0.80, 0.62, 0.10), "el": (0.0, 0.6, 1.0), "hr": (-0.86, -0.64, 0.10), "er": (0.0, -0.6, 1.0),
           "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
           "fist": 0.6, "fistr": 1.0, "claw": 0.0, "brilho": 1.0}
    bounce = add(lie, pel=(0, 0, 0.05), hd=(0, -8, 0), fl=(0, 0, 0.10), fr=(0, 0, 0.06))
    M["knockdown"] = [(1, ST), (3, kd1, "out"), (7, kd2, "lin"), (10, kd3, "in"), (13, lie, "in"), (16, bounce, "out"),
                      (19, lie, "in"), (25, add(lie, hd=(0, 4, 0)), "io")]
    # ------------------------------------------------------------------ GETUP: senta, apoia joelho, agacha, guarda
    g1 = S(lie, pel=(-0.62, 0.0, 0.28), pr=(0, -34, 0), ch=(-8, 26, 0), hd=(0, -12, 0),
           fl=(0.04, 0.22, 0.11), ftl=(10, -10, 0), kl=(0.5, 0.3, 1.0), fr=(0.14, -0.24, 0.11), ftr=(-10, -20, 0),
           hl=(-0.82, 0.50, 0.12), hr=(-0.74, -0.48, 0.12), er=(-0.6, -0.6, 0.4))
    g2 = S(g1, pel=(-0.54, 0.0, 0.42), pr=(14, 14, 0), ch=(4, 26, 0), hd=(-4, -28, 0),
           fl=(-0.20, 0.22, 0.10), ftl=(10, 10, 0), kl=(1.0, 0.4, 0.4),
           fr=(-0.66, -0.22, 0.06), ftr=(30, 60, 0), tor=50.0, kr=(0.0, -0.3, -1.0),
           hr=(-0.14, -0.40, 0.10), er=(-0.6, -0.7, 0.3), hl=(-0.10, 0.30, 0.66))
    g3 = S(ST, pel=(-0.38, 0.0, 0.62), pr=(12, 26, 0), ch=(6, 26, 0), hd=(-6, -40, 0),
           fl=(-0.06, 0.16, ANK), fr=(-0.68, -0.24, ANK), ftr=(28, 10, 0),
           hl=(0.08, 0.14, 1.00), hr=(-0.02, -0.30, 0.80))
    end = sf(ST, df=-0.34)
    M["getup"] = [(1, lie), (6, g1, "io"), (12, g2, "io"), (18, g3, "io"), (24, mix(g3, end, 0.7), "io"), (28, end, "out"),
                  (31, end, "lin")]
    # ------------------------------------------------------------------ VICTORY: punho contra punho, bigorna ao alto
    v0 = S(ST, pel=(-0.02, 0.0, 0.95), pr=(16, 2, 0), ch=(10, 8, 0), hd=(-6, -10, 0),
           hl=(0.40, 0.24, 1.40), el=(-0.5, 0.7, -0.5), hr=(0.40, -0.40, 1.40), er=(-0.5, -0.6, -0.5))
    vbang = S(v0, hl=(0.48, 0.04, 1.38), hr=(0.48, -0.10, 1.38), ch=(10, 14, 0), pel=(0.0, 0.0, 0.92), brilho=1.5)
    vtop = S(ST, pel=(-0.04, 0.0, 1.00), pr=(14, -6, 0), ch=(14, -12, 4), hd=(-10, -6, 0),
             hr=(0.44, -0.34, 2.12), er=(-0.6, -0.5, 0.3), wr=(0, -20, 0),
             hl=(0.30, 0.22, 1.12), el=(-0.6, 0.7, -0.3), fl=(0.30, 0.16, ANK), brilho=1.3)
    M["victory"] = [(1, ST), (6, v0, "io"), (9, vbang, "in3"), (12, add(v0, brilho=0.2), "out"), (15, vbang, "in3"),
                    (18, add(v0, brilho=0.2), "out"), (21, vbang, "in3"), (26, mix(vbang, vtop, 0.5), "io"),
                    (31, vtop, "out"), (38, add(vtop, hr=(0, 0, 0.02)), "io"), (45, vtop, "io")]
    # ------------------------------------------------------------------ INTRO: ajoelhado com a bigorna no chão, ergue, ruge, pisa
    i0 = S(CR, pel=(-0.02, 0.0, 0.50), pr=(12, 30, 0), ch=(4, 26, 0), hd=(0, 18, 0),
           fl=(0.32, 0.18, ANK), kl=(1.0, 0.3, 0.3),
           fr=(-0.38, -0.24, 0.10), ftr=(28, 80, 0), tor=60.0, kr=(0.6, -0.3, -1.0),
           hr=(0.40, -0.30, 0.10), er=(-0.6, -0.5, 0.3), wr=(0, -10, 0),
           hl=(0.38, 0.22, 0.70), el=(-0.4, 0.8, -0.2), brilho=0.0)
    i1 = add(i0, hd=(0, -20, 0), brilho=0.35)
    i2 = S(ST, pel=(-0.04, 0.0, 0.78), pr=(12, 22, 0), ch=(8, 18, 0), hd=(-8, -24, 0),
           hr=(0.32, -0.36, 0.72), hl=(0.40, 0.18, 1.10), brilho=0.8)
    roar = S(ST, pel=(-0.04, 0.0, 0.98), pr=(14, -6, 0), ch=(14, -16, 0), hd=(-6, -24, 0),
             hl=(0.22, 0.44, 1.56), el=(-0.5, 0.7, -0.6), hr=(0.20, -0.56, 1.54), er=(-0.5, -0.6, -0.6), brilho=1.5)
    stomp_up = S(roar, fl=(0.30, 0.15, 0.34), kl=(1.0, 0.2, 0.5), pel=(-0.06, 0.0, 0.97))
    stomp = S(ST, pel=(0.0, 0.0, 0.89), brilho=1.2)
    M["intro"] = [(1, i0), (5, i0, "lin"), (9, i1, "io"), (13, add(i1, brilho=0.15), "io"), (19, i2, "io"),
                  (24, roar, "out"), (28, stomp_up, "io"), (32, stomp, "in"),
                  (35, add(stomp, pel=(0, 0, 0.02), brilho=-0.2), "out"), (39, ST, "io")]
    # ------------------------------------------------------------------ CROUCH / CROUCH_DOWN / CROUCH_BLOCK
    br = add(CR, pel=(0, 0, -0.012), ch=(0, 3, 0), hl=(0, 0, -0.01), hr=(0, 0, -0.01))
    M["crouch"] = [(1, CR), (17, br, "io"), (33, CR, "io")]
    M["crouch_down"] = [(1, mix(ST, CR, 0.35)), (3, mix(ST, CR, 0.8), "out"), (5, add(CR, pel=(0, 0, -0.015)), "out")]
    cb = S(CR, pel=(-0.07, 0.0, 0.52), ch=(6, 16, 0), hd=(-6, -30, 0),
           hl=(0.44, 0.08, 1.20), el=(-0.2, 0.5, -1.0), twl=-30.0, hr=(0.40, -0.20, 1.08), er=(-0.2, -0.4, -1.0), twr=20.0)
    M["crouch_block"] = [(1, mix(CR, cb, 0.55), "out"), (3, add(cb, pel=(-0.01, 0, -0.008)), "out"), (5, cb, "io")]
    # ------------------------------------------------------------------ CROUCH_PUNCH (8 q): soco agachado curto, braço da frente
    cpa = add(CR, pel=(-0.02, 0, 0), hl=(-0.06, 0, -0.01))
    cph = S(CR, pel=(0.06, 0.0, 0.52), pr=(20, 22, 0), ch=(8, 14, -2), hd=(-10, -30, 0),
            hl=(1.08, 0.08, 1.04), el=(0.0, 0.5, -1.0), twl=-50.0, wl=(0, 0, 0), hr=(0.40, -0.26, 0.98))
    M["crouch_punch"] = [(1, CR), (3, cpa, "out"), (5, cph, "out3"), (7, add(cph, hl=(0.02, 0, 0)), "lin"),
                         (9, mix(cph, CR, 0.28), "io"), (11, mix(cph, CR, 0.55), "io"), (13, mix(cph, CR, 0.8), "io"), (15, CR, "io")]
    # ------------------------------------------------------------------ CROUCH_KICK (12 q): rasteira longa, rente ao chão
    # pivô no pé da frente; a perna de trás (lado da câmera) varre de trás para a frente, reta e horizontal,
    # corpo baixo sobre o pé de apoio, mão-bigorna perto do joelho.
    s0 = S(CR, pel=(0.25, 0.0, 0.47), pr=(8, 24, 0), ch=(4, 20, 0), hd=(-4, -34, 0),
           fl=(0.36, 0.17, ANK), kl=(1.0, 0.35, 0.3), ftl=(8, 0, 0),
           fr=(-0.30, -0.26, 0.14), ftr=(10, 10, 0), tor=0.0, kr=(1.0, -0.3, 0.4),
           hl=(0.50, 0.18, 1.00), hr=(0.36, -0.30, 0.80))
    s1 = S(s0, pel=(0.29, 0.0, 0.43), fr=(0.30, -0.32, 0.14), ftr=(-10, -20, 0), kr=(0.7, -0.3, 0.7))
    s2 = S(s0, pel=(0.30, 0.0, 0.40), pr=(-4, 18, 0), ch=(-2, 16, 0), hd=(-4, -28, 0),
           fr=(1.18, -0.24, 0.12), ftr=(-10, -55, 0), kr=(0.1, -0.2, 1.0), tor=-10.0,
           fl=(0.36, 0.17, ANK), kl=(1.0, 0.45, 0.35),
           hl=(0.52, 0.20, 0.92), hr=(0.40, -0.30, 0.70), er=(-0.5, -0.3, -0.6))
    s3 = add(s2, fr=(0.02, 0, 0.0))
    M["crouch_kick"] = [(1, CR), (3, mix(CR, s0, 0.5), "io"), (5, s0, "out"), (7, s1, "in"), (9, s2, "out3"), (11, s3, "lin"),
                        (13, s2, "lin"), (15, mix(s2, s1, 0.33), "io"), (17, mix(s2, s1, 0.66), "lin"), (19, s1, "io"),
                        (21, mix(s1, s0, 0.5), "io"), (23, s0, "io"), (25, mix(s0, CR, 0.6), "io"), (27, CR, "io")]
    # ------------------------------------------------------------------ JUMP: esticado, encolhe no alto, desce
    jup = S(ST, pel=(0.0, 0.0, 0.97), pr=(12, 2, 0), ch=(6, 10, 0), hd=(-6, -12, 0),
            fl=(0.26, 0.16, 0.10), ftl=(8, 40, 0), kl=(1.0, 0.2, 0.1), fr=(-0.24, -0.22, 0.08), ftr=(28, 45, 0),
            kr=(1.0, -0.3, 0.1), hl=(0.46, 0.14, 1.56), el=(-0.3, 0.6, -0.5), hr=(0.36, -0.32, 1.42), er=(-0.4, -0.4, -0.6))
    tuck = S(jup, pr=(12, 18, 0), ch=(6, 20, 0), hd=(-6, -30, 0),
             fl=(0.26, 0.18, 0.56), ftl=(8, 20, 0), kl=(1.0, 0.2, 0.5), fr=(0.04, -0.24, 0.48), ftr=(28, 20, 0),
             kr=(1.0, -0.3, 0.5), hl=(0.46, 0.16, 1.30), hr=(0.36, -0.30, 1.14))
    land = S(tuck, pr=(12, 8, 0), ch=(6, 14, 0), hd=(-6, -16, 0), fl=(0.28, 0.16, 0.14), ftl=(8, 8, 0),
             fr=(-0.26, -0.22, 0.10), ftr=(28, 8, 0), hl=(0.48, 0.12, 1.42), hr=(0.36, -0.30, 1.24))
    M["jump"] = [(1, jup), (5, mix(jup, tuck, 0.6), "out"), (9, tuck, "out"), (17, add(tuck, fl=(0, 0, 0.02), fr=(0, 0, 0.02)), "io"),
                 (23, mix(tuck, land, 0.6), "io"), (27, land, "out"), (29, land, "lin")]
    # ------------------------------------------------------------------ JUMP_KICK (8 q): perna de trás estica para a frente e baixo
    jkc = S(tuck, fr=(0.30, -0.22, 0.62), kr=(1.0, -0.2, 0.7), pr=(4, 10, 0), ch=(4, 16, 0))
    jkk = S(tuck, pel=(0.0, 0.0, 0.98), pr=(-8, 0, 0), ch=(-2, 14, 0), hd=(-4, -16, 0),
            fr=(0.92, -0.22, 0.30), ftr=(0, -40, 0), kr=(0.3, -0.1, 1.0), tor=-10.0,
            fl=(0.10, 0.16, 0.56), kl=(1.0, 0.2, 0.5),
            hl=(0.42, 0.18, 1.40), el=(-0.4, 0.6, -0.5), hr=(0.04, -0.38, 1.26), er=(-0.6, -0.3, -0.5))
    M["jump_kick"] = [(1, tuck), (3, jkc, "out"), (5, mix(jkc, jkk, 0.6), "in"), (7, jkk, "out3"),
                      (11, add(jkk, fr=(0.01, 0, -0.01)), "lin"), (15, add(jkk, fr=(0.0, 0, -0.02)), "lin")]
    # ------------------------------------------------------------------ JUMP_PUNCH (6 q): punho-bigorna para a frente e baixo
    jpa = S(tuck, hr=(0.22, -0.34, 1.30), er=(-0.6, -0.5, -0.3), ch=(10, 14, 0), wr=(0, -20, 0))
    jph = S(tuck, pr=(0, 22, 0), ch=(-8, 20, 0), hd=(2, -34, 0),
            hr=(0.96, -0.24, 0.92), er=(-0.3, -0.6, -0.6), twr=-30.0, wr=(0, 0, 0), hl=(0.30, 0.18, 1.26))
    M["jump_punch"] = [(1, tuck), (3, jpa, "out"), (5, mix(jpa, jph, 0.6), "in"), (7, jph, "out3"),
                       (9, add(jph, hr=(0.02, 0, -0.01)), "out"), (12, add(jph, hr=(0.0, 0, -0.01)), "lin")]

    # ------------------------------------------------------------------ SPECIAL (23 q): Três Golpes de Forja
    # q0 guarda | q1-q2 joelho sobe (pisada) | q3 pisa | q4 base baixa, mãos recuadas | q5 agarra a nuca (lancar)
    # q6 punho-bigorna ACIMA da cabeça (mão esquerda segura) | q7 desce em diagonal | q8-q9 bate baixo na bigorna
    # q10 rebate | q11 recolhe as duas mãos | q12 empurra com as duas mãos (têmpera) | q13-q16 segura | q17-q22 volta
    sp_up = S(ST, pel=(-0.06, 0.0, 0.96), pr=(10, -2, 0), ch=(8, 8, 0), hd=(-6, -10, 0),
              fl=(0.30, 0.15, 0.46), ftl=(8, 10, 0), kl=(1.0, 0.2, 0.6),
              hl=(0.40, 0.24, 1.52), el=(-0.5, 0.6, -0.4), hr=(0.30, -0.40, 1.44), er=(-0.5, -0.4, -0.5), brilho=1.3)
    sp_hit = S(ST, pel=(0.02, 0.0, 0.80), pr=(12, 14, 0), ch=(6, 16, 0), hd=(-6, -26, 0),
               fl=(0.40, 0.17, ANK), kl=(1.0, 0.35, 0.2), fr=(-0.40, -0.24, ANK), ftr=(28, 14, 0), tor=14.0,
               hl=(0.40, 0.24, 1.10), hr=(0.30, -0.38, 1.00), brilho=1.7)
    sp_base = S(sp_hit, pel=(0.0, 0.0, 0.81), hl=(0.24, 0.24, 1.06), el=(-0.6, 0.6, -0.3),
                hr=(0.10, -0.40, 0.98), er=(-0.7, -0.4, -0.3), brilho=1.6)
    sp_grab = S(sp_base, pel=(0.08, 0.0, 0.83), pr=(14, 18, 0), ch=(4, 16, 0), hd=(-6, -28, 0),
                hl=(0.92, 0.10, 1.16), el=(-0.2, 0.6, -0.8), claw=0.0, fistl=0.3,
                hr=(0.20, -0.38, 1.24), er=(-0.6, -0.4, -0.4), brilho=1.7)
    sp_raise = S(sp_grab, pel=(0.04, 0.0, 0.86), pr=(16, 6, 0), ch=(10, 2, 0), hd=(-8, -16, 0),
                 hl=(0.88, 0.10, 1.10), hr=(-0.02, -0.40, 2.06), er=(-0.7, -0.5, 0.2), wr=(0, -20, 0), brilho=1.9)
    sp_diag = S(sp_raise, pel=(0.09, 0.0, 0.84), pr=(8, 14, 0), ch=(2, 14, 0), hd=(-4, -24, 0),
                hr=(0.62, -0.32, 1.62), er=(-0.5, -0.6, -0.2), wr=(0, 0, 0), brilho=1.9)
    sp_bang = S(sp_raise, pel=(0.12, 0.0, 0.78), pr=(4, 26, 0), ch=(-2, 24, 0), hd=(0, -34, 0),
                hl=(0.86, 0.10, 1.02), hr=(0.90, -0.24, 0.92), er=(-0.3, -0.6, -0.6), twr=-20.0, wr=(0, 10, 0),
                fl=(0.40, 0.17, ANK), fr=(-0.40, -0.24, ANK), brilho=2.0)
    sp_pull = S(sp_base, pel=(-0.02, 0.0, 0.80), pr=(14, 14, 0), ch=(6, 14, 0),
                hl=(0.22, 0.22, 1.18), hr=(0.12, -0.36, 1.12), fistl=0.0, fistr=0.4, brilho=1.6)
    sp_push = S(sp_pull, pel=(0.18, 0.0, 0.82), pr=(0, 10, 0), ch=(-6, 10, 0), hd=(0, -18, 0),
                hl=(1.12, 0.10, 1.30), el=(0.0, 0.5, -1.0), twl=-60.0,
                hr=(1.16, -0.20, 1.24), er=(0.0, -0.5, -1.0), twr=-40.0,
                fl=(0.50, 0.17, ANK), fr=(-0.40, -0.24, ANK + 0.04), ftr=(28, 30, 0), tor=30.0,
                fistl=0.0, fistr=0.3, brilho=2.0)
    sp_hold = add(sp_push, hl=(0.02, 0, 0.01), hr=(0.02, 0, 0.01), pel=(0.01, 0, 0))
    M["special"] = [(1, ST), (3, mix(ST, sp_up, 0.6), "out"), (5, sp_up, "out"), (7, sp_hit, "in3"), (9, sp_base, "out"),
                    (11, sp_grab, "out3"), (13, sp_raise, "out"), (15, sp_diag, "in"), (17, sp_bang, "in3"),
                    (19, add(sp_bang, pel=(0, 0, -0.01), hr=(0, 0, -0.01)), "out"),
                    (21, mix(sp_bang, sp_diag, 0.35), "out"), (23, sp_pull, "io"), (25, sp_push, "out3"),
                    (27, sp_hold, "lin"), (29, sp_hold, "lin"), (31, sp_push, "lin"), (33, sp_hold, "lin"),
                    (35, mix(sp_push, ST, 0.3), "io"), (38, mix(sp_push, ST, 0.6), "io"), (41, mix(sp_push, ST, 0.88), "io"),
                    (45, ST, "io")]
    return M, EXTRA


SPECIAL_LANCAR = 5                 # quadro do jogo (blender 11): a mão agarra
LOOP_ACTS = {"idle", "crouch", "walk_fwd", "walk_back"}


FALTA = []
def make_action2(rig, name, keys, extra=None, trim=0):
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
        for sd in "lr":
            e = (H["foot_" + sd] - W(P["f" + sd])).length
            if e > 0.02: FALTA.append(f"{name}:{(f - 1) / 2:.1f}:f{sd}:{e * 100:.0f}cm")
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


# ============================================================ avental: 2 ossos (atraso + gravidade + não atravessa o joelho)
AV = [("avental_1", Vector((0.0, -0.20, 1.06)), Vector((0.0, -0.155, 0.66)), "pelvis"),
      ("avental_2", Vector((0.0, -0.155, 0.66)), Vector((0.0, -0.10, 0.43)), "avental_1")]
LEGS = ("thigh_l", "thigh_r", "calf_l", "calf_r")


def add_apron_bones(arm):
    if "avental_1" in arm.data.bones: return
    bpy.context.view_layer.objects.active = arm
    for o in bpy.context.view_layer.objects: o.select_set(False)
    arm.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.data.edit_bones
    for nm, h, t, p in AV:
        b = eb.new(nm); b.head = h; b.tail = t; b.roll = 0.0; b.parent = eb[p]; b.use_deform = True
        b.use_connect = (p == "avental_1")
    bpy.ops.object.mode_set(mode="OBJECT")


def reweight_apron():
    """abaixo do cinto: tira coxa/canela do avental e das tachas; mistura bacia (perto do cinto) com os 2 ossos."""
    def sstep(a, b, x):
        t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
    for name in ("Avental", "Tachas"):
        o = bpy.data.objects[name]
        g1 = o.vertex_groups.get("avental_1") or o.vertex_groups.new(name="avental_1")
        g2 = o.vertex_groups.get("avental_2") or o.vertex_groups.new(name="avental_2")
        gp = o.vertex_groups["pelvis"]
        gn = {g.index: g.name for g in o.vertex_groups}
        Mw = o.matrix_world
        n = 0
        for v in o.data.vertices:
            z = (Mw @ v.co).z
            if z >= 1.10: continue
            keep = {gn[g.group]: g.weight for g in v.groups
                    if gn[g.group] not in LEGS + ("foot_l", "foot_r", "ball_l", "ball_r", "avental_1", "avental_2")}
            tot = sum(keep.values())
            if tot <= 1e-6: keep = {"pelvis": 1.0}; tot = 1.0
            wp = sstep(0.93, 1.08, z)               # 1 perto do cinto -> 0 abaixo
            w2 = sstep(0.72, 0.60, z) * (1 - wp)    # metade de baixo
            w1 = (1 - wp) - w2
            for g in list(v.groups):
                o.vertex_groups[gn[g.group]].remove([v.index])
            for k, w in keep.items():
                if w * wp / tot > 1e-4: o.vertex_groups[k].add([v.index], w * wp / tot, "REPLACE")
            if w1 > 1e-4: g1.add([v.index], w1, "REPLACE")
            if w2 > 1e-4: g2.add([v.index], w2, "REPLACE")
            n += 1
        print("REWEIGHT", name, n)


def apron_pass(arm, act, loop):
    """chaveia avental_1/2 em cada quadro: pendura pela gravidade com atraso; o joelho/canela empurram."""
    sc = bpy.context.scene
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    PB = arm.pose.bones; BB = arm.data.bones
    n = int(act.frame_range[1])
    R0 = {b: BB[b].matrix_local.to_quaternion() for b in ("pelvis", "avental_1", "avental_2")}
    L1 = (AV[0][2] - AV[0][1]).length; L2 = (AV[1][2] - AV[1][1]).length
    seq = list(range(1, n + 1)) * (2 if loop else 1)
    phi1 = phi2 = None; res = {}
    for f in seq:
        for b in ("avental_1", "avental_2"): PB[b].rotation_quaternion = Quaternion()
        sc.frame_set(f)
        for b in ("avental_1", "avental_2"): PB[b].rotation_quaternion = Quaternion()
        bpy.context.view_layer.update()
        Rp = PB["pelvis"].matrix.to_quaternion()
        a = (Rp @ R0["pelvis"].inverted()) @ Vector((1, 0, 0))
        dn = Vector((0, 0, -1)); dn = (dn - a * a.dot(dn)).normalized()
        fw = dn.cross(a).normalized()
        H1 = PB["avental_1"].head.copy()
        pts = []
        for s in "lr":
            th, kn, an = PB["thigh_" + s].head, PB["calf_" + s].head, PB["foot_" + s].head
            for i in range(6):
                t = i / 5; pts.append(("t" + s, th.lerp(kn, t), 0.08 - 0.01 * t))
            for i in range(1, 5):
                t = i / 4; pts.append(("c" + s, kn.lerp(an, t), 0.045 - 0.01 * t))
        def solve(H, L, phi_free, kinds, lo, hi):
            P2 = [((p - H).dot(fw), (p - H).dot(dn), r) for k, p, r in pts if k in kinds]
            phi = max(lo, min(hi, phi_free))
            while phi < hi:
                s_, c_ = math.sin(math.radians(phi)), math.cos(math.radians(phi))
                ok = (H + L * (s_ * fw + c_ * dn)).z >= 0.06     # não entra no chão
                for x, y, r in P2:
                    t = x * s_ + y * c_
                    if -0.05 <= t <= L + 0.05 and (-x * c_ + y * s_) < r: ok = False; break
                if ok: break
                phi += 1.0
            return min(phi, hi)
        # ângulo de repouso relativo à bacia (para não entrar no corpo): o avental não vai para trás da linha da bacia
        pel_dn = (Rp @ R0["pelvis"].inverted()) @ Vector((0, 0, -1))
        rel = math.degrees(math.atan2(pel_dn.dot(fw), pel_dn.dot(dn)))
        f1 = 0.0 if phi1 is None else phi1 * 0.5
        f2 = 0.0 if phi2 is None else phi2 * 0.55
        def both(H, L, fr, kinds, lo, hi):
            a_ = solve(H, L, fr, tuple(k + "l" for k in kinds), lo, hi)
            b_ = solve(H, L, fr, tuple(k + "r" for k in kinds), lo, hi)
            return max(min(a_, b_), 0.55 * max(a_, b_), max(lo, min(hi, fr)))
        phi1 = both(H1, L1, f1, ("t", "c"), rel - 4, 80.0)
        d1 = math.sin(math.radians(phi1)) * fw + math.cos(math.radians(phi1)) * dn
        H2 = H1 + d1 * L1
        phi2 = both(H2, L2, f2, ("c",), max(rel - 4, phi1 - 35), phi1 + 15)
        d2 = math.sin(math.radians(phi2)) * fw + math.cos(math.radians(phi2)) * dn
        # orientação: mapeia o eixo Y do osso (cabeça->cauda) para a direção desejada
        Rid1 = Rp @ R0["pelvis"].inverted() @ R0["avental_1"]
        q1 = (Rid1 @ Vector((0, 1, 0))).rotation_difference(d1)
        R1 = q1 @ Rid1
        Rid2 = R1 @ R0["avental_1"].inverted() @ R0["avental_2"]
        q2 = (Rid2 @ Vector((0, 1, 0))).rotation_difference(d2)
        R2 = q2 @ Rid2
        res[f] = (Rid1.inverted() @ R1, Rid2.inverted() @ R2, phi1, phi2)
    for f in range(1, n + 1):
        b1, b2, _, _ = res[f]
        PB["avental_1"].rotation_quaternion = b1; PB["avental_1"].keyframe_insert("rotation_quaternion", frame=f, group="avental_1")
        PB["avental_2"].rotation_quaternion = b2; PB["avental_2"].keyframe_insert("rotation_quaternion", frame=f, group="avental_2")
    return [round(res[f][2]) for f in range(1, n + 1, 2)], [round(res[f][3]) for f in range(1, n + 1, 2)]


def main():
    bpy.ops.wm.open_mainfile(filepath=SRC)
    arm = bpy.data.objects["Ogrum"]
    if "avental_1" not in arm.data.bones:
        add_apron_bones(arm); reweight_apron()
    for b in arm.data.bones:
        b.inherit_scale = "FULL"
    rig = Rig(arm)
    global RIG
    RIG = rig
    M, EXTRA = moves()
    for name in M:
        if ONLY and name not in ONLY: continue
        loop = name in LOOP_ACTS
        act = make_action2(rig, name, M[name], extra=EXTRA.get(name), trim=1 if loop else 0)
        if name == "special":
            act["evento"] = {"lancar": SPECIAL_LANCAR}
        if name == "getup":
            act["origem_de"] = "knockdown"
        p1, p2 = apron_pass(arm, act, loop)
        print("ACT", name, act.frame_range[:], "avental1", p1, "avental2", p2)
    print("PE_NAO_ALCANCA", " ".join(FALTA))
    arm.animation_data.action = None
    arm["brilho"] = 1.0
    bpy.ops.file.make_paths_absolute()
    tmp = DST + ".tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, DST)
    print("SALVO", DST, sorted(a.name for a in bpy.data.actions))


main()
