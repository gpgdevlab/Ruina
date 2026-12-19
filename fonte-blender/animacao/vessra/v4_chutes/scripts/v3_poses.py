"""Vessra v3 — poses-chave refeitas do zero (18/12), em QUADROS DO JOGO (15 fps): chave g = quadro g da tira.
Espaço do personagem: f = frente, l = lado LONGE da câmera (+), u = cima. Lado de perto = direito (adaga).
Regras: guarda G igual no começo e no fim de tudo que parte dela; tronco quase de perfil (giro total pr+ch entre
-12 e +24 graus); membro que golpeia TOTALMENTE esticado no quadro ativo, no plano da tela; bacia em rampa."""
from v3_posekit import add, mix
import math

# ---------------------------------------------------------------- guarda (mesmo desenho da guarda aprovada,
# mais de perfil: o peito abria 36 graus para a câmera, agora 14)
G = {
    "pel": (0.0, 0.0, 0.745), "pr": (12, 12, 0), "ch": (2, 10, 0), "hd": (-2, -20, 0),
    "fr": (0.29, -0.17, 0.075), "ftr": (-12, 0, 0), "kr": (1.0, -0.22, 0.1), "tor": 0.0,
    "fl": (-0.28, 0.14, 0.095), "ftl": (-30, 28, 0), "kl": (1.0, 0.22, -0.1), "tol": 28.0,
    "hr": (0.42, -0.20, 1.10), "er": (-0.1, -0.6, -0.8),
    "hl": (0.31, 0.03, 1.24), "el": (-0.3, 0.5, -0.8),
    "cvl": (0, 0, 0), "cvr": (0, 0, 0), "wl": (0, 0, 0), "wr": (0, 0, 0), "twl": 0.0, "twr": 0.0,
    "fist": 1.0, "claw": 0.0, "fistl": 1.0, "fistr": 1.0, "clawl": 0.0, "clawr": 0.0,
}
# agachada: joelho da frente alto, joelho de trás baixo (quase no chão), tronco de perfil, guarda no queixo
CR = dict(G)
CR.update({"pel": (-0.03, 0.0, 0.44), "pr": (12, 24, 0), "ch": (2, 14, 0), "hd": (-2, -34, 0),
           "fr": (0.28, -0.19, 0.075), "ftr": (-10, 0, 0), "kr": (1.0, -0.25, 0.4),
           "fl": (-0.32, 0.15, 0.10), "ftl": (-25, 45, 0), "kl": (1.0, 0.2, -0.6), "tol": 50.0,
           "hr": (0.40, -0.21, 0.82), "er": (-0.1, -0.6, -0.8),
           "hl": (0.30, 0.04, 0.93), "el": (-0.3, 0.5, -0.8)})
# no ar, encolhida: joelhos ao peito, pés separados na tela (o de perto à frente, o de longe atrás)
TUCK = dict(G)
TUCK.update({"pel": (0.0, 0.0, 0.96), "pr": (12, 26, 0), "ch": (2, 22, 0), "hd": (-2, -40, 0),
             "fr": (0.20, -0.18, 0.56), "ftr": (-10, 40, 0), "kr": (1, -0.15, 0.7), "tor": 0.0,
             "fl": (-0.10, 0.15, 0.50), "ftl": (-10, 50, 0), "kl": (1, 0.15, 0.5), "tol": 0.0,
             "hr": (0.40, -0.20, 1.10), "er": (-0.2, -0.6, -0.7),
             "hl": (0.32, 0.04, 1.22), "el": (-0.3, 0.5, -0.8)})


def moves(h):
    M = {}
    # ============================================================ IDLE (loop 15): respira e balança o peso
    b1 = add(G, pel=(0.012, 0, -0.022), pr=(0, 2, 0), ch=(0, 3, 0), hd=(0, -3, 0),
             hr=(0.01, 0, -0.025), hl=(0.0, 0, -0.022))
    b2 = add(G, pel=(-0.006, 0, -0.008), ch=(0, -1, 0), hr=(0.0, 0, 0.008), hl=(0, 0, 0.006))
    M["idle"] = [(0, G), (4, b1, "io"), (8, add(G, pel=(0, 0, -0.01)), "io"), (11.5, b2, "io"), (15, G, "io")]

    # ============================================================ JAB (8): soco reto da mão de perto (adaga)
    ja = add(G, pel=(-0.015, 0, -0.01), pr=(3, 0, 0), ch=(3, 0, 0), hr=(-0.05, 0.0, 0.04))
    js = dict(G)
    js.update({"pel": (0.07, 0.0, 0.735), "pr": (2, 14, 0), "ch": (-8, 8, 0), "hd": (6, -16, 0),
               "fr": (0.32, -0.17, 0.075), "er": (0.0, -0.3, -1.0), "twr": -40.0,
               "hl": (0.30, 0.02, 1.22)})
    js = h.punch(js, "r", 1.0, 0.0, 1.12)
    jo = add(js, pel=(0.01, 0, 0), ch=(-1, 0, 0))
    jo = h.punch(jo, "r", 1.0, -0.02, 1.12)
    M["jab"] = [(0, G), (1, ja, "out"), (2, js, "out3"), (3, jo, "lin"), (4, mix(jo, G, 0.4), "io"),
                (5, mix(jo, G, 0.75), "io"), (6, mix(jo, G, 0.93), "io"), (7, G, "io")]

    # ============================================================ DIRETO (11): mão de longe, passo à frente
    ca = add(G, pel=(-0.04, 0, -0.02), pr=(-4, 2, 0), ch=(-6, 2, 0), hl=(-0.06, 0.02, 0.0), hr=(-0.02, 0, 0.02))
    cd = dict(G)
    cd.update({"pel": (0.20, 0.0, 0.70), "pr": (20, 18, 0), "ch": (6, 6, 0), "hd": (-10, -12, 0),
               "fr": (0.50, -0.17, 0.075), "kr": (1, -0.2, 0.2),
               "fl": (-0.28, 0.14, 0.11), "ftl": (-20, 45, 0), "tol": 45.0,
               "hr": (0.46, -0.24, 1.02), "er": (-0.2, -0.6, -0.8),
               "el": (0.0, 0.2, -1.0), "twl": -40.0})
    cd = h.punch(cd, "l", 1.0, 0.0, 1.12, lat=0.0)
    c2 = mix(ca, cd, 0.45); c2["fr"] = (0.40, -0.17, 0.11)
    co = add(cd, pel=(0.015, 0, 0)); co = h.punch(co, "l", 1.0, -0.02, 1.12, lat=0.0)
    M["cross"] = [(0, G), (1, ca, "io"), (2, c2, "in"), (3, cd, "out3"), (4, co, "lin"), (5, co, "lin"),
                  (6, mix(co, G, 0.3), "io"), (7, mix(co, G, 0.55), "io"), (8, mix(co, G, 0.78), "io"),
                  (9, mix(co, G, 0.94), "io"), (10, G, "io")]

    # ============================================================ CHUTE FRONTAL (12): perna de trás (longe)
    # passa à frente do corpo, joelho recolhido e estica na altura da barriga; pé de apoio (perto) fixo
    k1 = add(G, pel=(0.09, 0, 0.0), pr=(2, -2, 0), ch=(0, -2, 0), fl=(0.0, 0, 0.02), hl=(-0.03, 0, 0.0))
    kc = dict(G)    # câmara: joelho alto à frente, canela pendurada
    kc.update({"pel": (0.18, 0.0, 0.78), "pr": (10, 0, 0), "ch": (2, 2, 0), "hd": (-2, -6, 0),
               "fl": (0.30, 0.10, 0.50), "ftl": (-10, 50, 0), "kl": (1, 0.1, 0.6), "tol": 0.0,
               "kr": (1, -0.2, 0.05),
               "hr": (0.40, -0.24, 1.14), "hl": (0.28, 0.02, 1.26)})
    k2 = mix(k1, kc, 0.55); k2["pel"] = (0.16, k2["pel"][1], k2["pel"][2]); k2["fl"] = (0.10, 0.12, 0.30); k2["kl"] = (1, 0.1, 0.4)
    kx = dict(kc)   # extensão: perna toda reta na altura da barriga, tronco inclina para trás
    kx.update({"pel": (0.18, 0.0, 0.79), "pr": (10, -12, 0), "ch": (2, -4, 0), "hd": (0, 8, 0),
               "ftl": (0, -20, 0), "kl": (0, 0.1, 1), "hr": (0.34, -0.26, 1.18), "hl": (0.22, 0.04, 1.28)})
    kx = h.kick(kx, "l", 1.0, 0.18, 1.08, lat=0.06)
    ko = add(kx, pr=(0, -1, 0)); ko = h.kick(ko, "l", 1.0, 0.15, 1.08, lat=0.06)
    kr_ = dict(kc); kr_["fl"] = (0.26, 0.10, 0.46)
    kd = mix(kr_, G, 0.5); kd["fl"] = (-0.05, 0.13, 0.18)
    M["kick_front"] = [(0, G), (1, k1, "io"), (2, k2, "in"), (3, kc, "out"), (4, kx, "out3"), (5, ko, "lin"),
                       (6, add(ko, pr=(0, 1, 0)), "lin"), (7, kr_, "io"), (8, kd, "io"),
                       (9, mix(kd, G, 0.6), "io"), (10, mix(kd, G, 0.9), "io"), (11, G, "io")]

    # ============================================================ CHUTE ALTO (17): passo de troca + perna de
    # perto (toda visível) sobe esticada até a cabeça; tronco inclina para trás; pé de apoio fixo depois do passo
    r1 = add(G, pel=(0.02, 0, -0.03), pr=(0, 4, 0), ch=(0, 3, 0), fl=(0.10, 0, 0.04))
    r2 = dict(r1); r2.update({"pel": (0.06, 0.0, 0.73), "fl": (-0.03, 0.12, 0.12), "ftl": (-15, 25, 0), "tol": 20.0})
    rs = dict(G)    # pé de trás chegou embaixo da bacia: vira apoio
    rs.update({"pel": (0.10, 0.0, 0.77), "pr": (10, 4, 0), "ch": (2, 4, 0),
               "fl": (0.10, 0.12, 0.08), "ftl": (-10, 0, 0), "tol": 0.0, "kl": (1, 0.15, 0.0),
               "fr": (0.34, -0.17, 0.13), "kr": (1, -0.15, 0.3)})
    rc = dict(rs)   # câmara alta
    rc.update({"pel": (0.13, 0.0, 0.80), "pr": (12, -2, 0), "ch": (2, 0, 0), "hd": (-2, -4, 0),
               "fr": (0.34, -0.17, 0.72), "ftr": (-10, 40, 0), "kr": (1, -0.1, 0.9),
               "hr": (0.34, -0.23, 1.18), "hl": (0.24, 0.04, 1.28)})
    rx = dict(rc)   # extensão: perna reta na altura da cabeça
    rx.update({"pel": (0.13, 0.0, 0.83), "pr": (12, -16, 0), "ch": (2, -6, 0), "hd": (2, 14, 0),
               "ftr": (0, -10, 0), "kr": (0, -0.1, 1), "fl": (0.10, 0.12, 0.08), "ftl": (-10, -6, 0),
               "hr": (0.28, -0.25, 1.24), "hl": (0.10, 0.08, 1.24), "el": (-0.5, 0.5, -0.5)})
    rx = h.kick(rx, "r", 0.66, 0.76, 1.08, lat=-0.15)
    ro = add(rx, pr=(0, -1, 0)); ro = h.kick(ro, "r", 0.68, 0.73, 1.08, lat=-0.15)
    rf = add(ro, pr=(0, 2, 0)); rf = h.kick(rf, "r", 0.80, 0.52, 1.06, lat=-0.15)
    rrc = dict(rc); rrc["fr"] = (0.36, -0.17, 0.62)
    rl = dict(rs); rl.update({"fr": (0.44, -0.17, 0.08), "pel": (0.14, 0.0, 0.74), "kr": (1, -0.2, 0.2)})
    rb = dict(rl); rb.update({"fl": (-0.10, 0.13, 0.13), "pel": (0.08, 0.0, 0.74), "ftl": (-20, 25, 0), "tol": 20.0})
    rb2 = dict(rb); rb2.update({"fl": (-0.24, 0.14, 0.10), "fr": (0.34, -0.17, 0.075), "pel": (0.03, 0, 0.745)})
    M["kick_round"] = [(0, G), (1, r1, "io"), (2, r2, "io"), (3, rs, "out"), (4, rc, "io"), (5, mix(rc, rx, 0.6), "in"),
                       (6, rx, "out3"), (7, ro, "lin"), (8, ro, "lin"), (9, rf, "io"), (10, rrc, "io"),
                       (11, rl, "io"), (12, mix(rl, rb, 0.55), "lin"), (13, rb, "lin"), (14, mix(rb2, G, 0.45), "lin"),
                       (15, mix(rb2, G, 0.8), "lin"), (16, G, "lin")]

    # ============================================================ DANO
    hh = dict(G)   # no rosto: cabeça e peito para trás, braços abrem um pouco
    hh.update({"pel": (-0.06, 0.0, 0.75), "pr": (12, -4, 0), "ch": (4, -18, 0), "hd": (0, -18, 0),
               "hr": (0.16, -0.24, 1.20), "er": (-0.2, -0.6, -0.8), "hl": (0.08, 0.08, 1.30), "el": (-0.3, 0.6, -0.8)})
    M["hit_high"] = [(0, G), (1, mix(G, hh, 0.5), "lin"), (2, add(hh, ch=(0, 3, 0)), "out"), (3, mix(hh, G, 0.35), "io"),
                     (4, mix(hh, G, 0.65), "io"), (5, mix(hh, G, 0.88), "io"), (6, G, "io")]
    hb = dict(G)   # na barriga: dobra na cintura, cabeça cai, mãos vão à barriga
    hb.update({"pel": (-0.08, 0.0, 0.72), "pr": (12, 22, 0), "ch": (2, 30, 0), "hd": (0, 6, 0),
               "hr": (0.24, -0.20, 0.86), "er": (-0.2, -0.6, -0.8), "hl": (0.18, 0.04, 0.90), "el": (-0.3, 0.5, -0.8)})
    M["hit_low"] = [(0, G), (1, mix(G, hb, 0.36), "lin"), (2, mix(G, hb, 0.72), "lin"), (3, add(hb, ch=(0, 2, 0)), "out"),
                    (4, mix(hb, G, 0.4), "lin"), (5, mix(hb, G, 0.75), "lin"), (6, G, "lin")]

    # ============================================================ DEFESA: antebraços na frente do rosto, de perfil
    bk = dict(G)
    bk.update({"pel": (-0.03, 0.0, 0.73), "pr": (12, 16, 0), "ch": (2, 14, 0), "hd": (-2, -10, 0),
               "hr": (0.34, -0.17, 1.30), "er": (0.3, -0.4, -1.0), "twr": 30.0,
               "hl": (0.30, 0.02, 1.38), "el": (0.3, 0.4, -1.0), "twl": 30.0})
    M["block"] = [(0, mix(G, bk, 0.55), "out"), (1, mix(G, bk, 0.9), "out"), (2, bk, "io")]
    cbk = dict(CR)
    cbk.update({"pel": (-0.05, 0.0, 0.43), "ch": (2, 18, 0), "hd": (-2, -26, 0),
                "hr": (0.32, -0.17, 0.99), "er": (0.3, -0.4, -1.0), "twr": 30.0,
                "hl": (0.28, 0.02, 1.07), "el": (0.3, 0.4, -1.0), "twl": 30.0})
    M["crouch_block"] = [(0, mix(CR, cbk, 0.55), "out"), (1, mix(CR, cbk, 0.9), "out"), (2, cbk, "io")]

    # ============================================================ AGACHADO
    brc = add(CR, pel=(0, 0, -0.012), ch=(0, 2, 0), hr=(0, 0, -0.01), hl=(0, 0, -0.01))
    M["crouch"] = [(0, CR), (7.5, brc, "io"), (15, CR, "io")]
    M["crouch_down"] = [(0, mix(G, CR, 0.32)), (1, mix(G, CR, 0.68), "lin"), (2, CR, "out")]
    # soco agachado curto: mão de perto reta na altura do ombro
    cpa = add(CR, pel=(-0.01, 0, 0), ch=(2, 0, 0), hr=(-0.05, 0, 0.03))
    cph = dict(CR)
    cph.update({"pel": (0.06, 0.0, 0.43), "pr": (4, 22, 0), "ch": (-6, 10, 0), "hd": (4, -30, 0),
                "er": (0.0, -0.3, -1.0), "twr": -40.0, "hl": (0.28, 0.02, 0.92)})
    cph = h.punch(cph, "r", 1.0, -0.04, 1.12)
    cpo = add(cph, pel=(0.01, 0, 0)); cpo = h.punch(cpo, "r", 1.0, -0.06, 1.12)
    M["crouch_punch"] = [(0, CR), (1, cpa, "out"), (2, cph, "out3"), (3, cpo, "lin"), (4, cpo, "lin"),
                         (5, mix(cpo, CR, 0.45), "io"), (6, mix(cpo, CR, 0.78), "io"), (7, mix(cpo, CR, 0.94), "io"), (8, CR, "io")]
    # rasteira: corpo baixo, mão de longe no chão, perna de perto longa e horizontal rente ao chão (joelho para
    # cima, no plano da tela)
    s0 = dict(CR)
    s0.update({"pel": (-0.04, 0.0, 0.42), "pr": (12, 34, 0), "ch": (2, 18, 0), "hd": (-2, -40, 0),
               "hl": (0.34, 0.06, 0.07), "el": (-0.4, 0.6, 0.2), "fistl": 0.0, "clawl": 1.0,
               "fl": (-0.34, 0.15, 0.10), "kl": (1.0, 0.2, -0.25),
               "hr": (0.46, -0.22, 0.70)})
    s1 = dict(s0); s1.update({"fr": (0.16, -0.19, 0.10), "kr": (0.6, -0.05, 1.0), "ftr": (-10, 20, 0), "pel": (-0.02, 0.0, 0.41)})
    sx = dict(s0)
    sx.update({"pel": (0.06, 0.0, 0.39), "pr": (12, 40, 0), "ch": (2, 16, 0), "hd": (-2, -44, 0),
               "ftr": (-10, 10, 0), "kr": (0, -0.05, 1.0),
               "hl": (0.40, 0.06, 0.07), "hr": (0.52, -0.24, 0.62), "er": (-0.2, -0.6, -0.8)})
    sx = h.kick(sx, "r", 1.0, -0.33, 1.08, lat=-0.19)
    sxf = sx["fr"]; sx["fr"] = (sxf[0], sxf[1], max(0.10, sxf[2]))   # sola inclinada: abaixo disso a ponta entra no chão e ergue o corpo
    sm = mix(s1, sx, 0.6); sm["fr"] = (0.62, -0.19, 0.13); sm["kr"] = (0.3, -0.05, 1.0)
    so = dict(sx); so["fr"] = (sx["fr"][0] - 0.02, -0.19, sx["fr"][2])
    sr = mix(sx, s1, 0.6); sr["fr"] = (0.40, -0.19, 0.12)
    s05 = mix(CR, s0, 0.5)
    sr2 = mix(s1, CR, 0.45)
    sr3 = mix(s1, CR, 0.8)
    # mão de longe desce para a frente do joelho em 4 quadros e volta em 3 (mais rápido que isso pula na tela)
    for kp, z in ((s05, 0.82), (s1, 0.72), (sm, 0.62), (sx, 0.53), (so, 0.53), (sr, 0.62), (sr2, 0.72), (sr3, 0.82)):
        kp["hl"] = (0.36, 0.06, z); kp["el"] = (-0.4, 0.6, -0.4)
    M["crouch_kick"] = [(0, CR), (1, s05, "lin"), (2, s1, "lin"), (3, sm, "in"), (4, sx, "out3"), (5, so, "lin"),
                        (6, so, "lin"), (7, sr, "io"), (8, sr2, "lin"), (9, sr3, "lin"), (10, CR, "lin")]

    # ============================================================ PULO (15): sobe esticada, encolhe no alto, desce
    up = dict(G)
    up.update({"pel": (0.0, 0.0, 0.97), "pr": (12, 4, 0), "ch": (2, 4, 0), "hd": (-2, -8, 0),
               "fr": (0.08, -0.17, 0.08), "ftr": (-10, 55, 0), "kr": (1, -0.1, 0), "tor": 0.0,
               "fl": (-0.12, 0.14, 0.12), "ftl": (-12, 60, 0), "kl": (1, 0.1, 0), "tol": 0.0,
               "hr": (0.30, -0.26, 1.50), "er": (-0.3, -0.6, -0.4), "hl": (0.16, 0.08, 1.56), "el": (-0.3, 0.6, -0.4)})
    land = dict(TUCK)
    land.update({"pel": (0.0, 0.0, 0.90), "pr": (12, 16, 0), "ch": (2, 14, 0), "hd": (-2, -26, 0),
                 "fr": (0.24, -0.17, 0.12), "ftr": (-10, 20, 0), "kr": (1, -0.2, 0.2),
                 "fl": (-0.20, 0.14, 0.16), "ftl": (-20, 30, 0), "kl": (1, 0.2, 0.0),
                 "hr": (0.40, -0.22, 1.14), "hl": (0.30, 0.04, 1.26)})
    M["jump"] = [(0, up), (1, mix(up, TUCK, 0.28), "lin"), (2, mix(up, TUCK, 0.58), "lin"), (3, mix(up, TUCK, 0.86), "lin"), (4, TUCK, "out"),
                 (6, add(TUCK, fr=(0, 0, 0.02), fl=(0, 0, 0.02), ch=(0, 2, 0)), "io"), (9, TUCK, "io"),
                 (11, mix(TUCK, land, 0.6), "io"), (13, land, "out"), (14, land, "lin")]
    # chute no ar: perna de perto estica para frente-baixo, a de longe fica encolhida (pés separados)
    jc = dict(TUCK); jc.update({"fr": (0.26, -0.18, 0.74), "kr": (1, -0.1, 0.8), "pr": (12, 20, 0)})
    jk = dict(TUCK)
    jk.update({"pel": (0.02, 0.0, 0.96), "pr": (12, 6, 0), "ch": (2, 6, 0), "hd": (-2, -18, 0),
               "ftr": (-10, -15, 0), "kr": (0, -0.1, 1),
               "fl": (-0.14, 0.15, 0.56), "kl": (1, 0.15, 0.5),
               "hr": (0.30, -0.24, 1.20), "hl": (0.22, 0.04, 1.28)})
    jk = h.kick(jk, "r", 1.0, -0.55, 1.08, lat=-0.18)
    M["jump_kick"] = [(0, TUCK), (1, jc, "io"), (2, mix(jc, jk, 0.75), "in"), (3, jk, "out"),
                      (5, add(jk, pr=(0, -1, 0)), "lin"), (7, add(jk, pr=(0, -2, 0)), "lin")]
    # soco no ar: mão de perto estica para frente e um pouco para baixo, corpo compacto
    jpa = add(TUCK, ch=(2, 0, 0), hr=(-0.06, 0, 0.06))
    jp = dict(TUCK)
    jp.update({"pel": (0.02, 0.0, 0.96), "pr": (4, 22, 0), "ch": (-6, 14, 0), "hd": (4, -30, 0),
               "er": (0.0, -0.3, -1.0), "twr": -40.0, "hl": (0.28, 0.04, 1.18)})
    jp = h.punch(jp, "r", 1.0, -0.35, 1.12)
    M["jump_punch"] = [(0, TUCK), (1, jpa, "out"), (2, jp, "out3"), (4, add(jp, pr=(0, 1, 0)), "lin"),
                       (6, add(jp, pr=(0, 2, 0)), "lin")]

    # ============================================================ QUEDA (16) e LEVANTAR (15)
    kd0 = dict(hh)
    kd1 = dict(G); kd1.update({"pel": (-0.10, 0.0, 0.80), "pr": (12, -20, 0), "ch": (2, -20, 0), "hd": (0, -10, 0),
                               "fr": (0.30, -0.17, 0.20), "kr": (1, -0.2, 0.4), "fl": (-0.20, 0.14, 0.12),
                               "hr": (0.20, -0.30, 1.30), "er": (-0.5, -0.6, -0.2), "hl": (0.00, 0.20, 1.36), "el": (-0.5, 0.6, -0.2)})
    kd2 = dict(kd1); kd2.update({"pel": (-0.20, 0.0, 0.74), "pr": (12, -48, 0), "ch": (2, -16, 0), "hd": (0, 4, 0),
                                 "fr": (0.28, -0.17, 0.40), "kr": (1, -0.2, 0.6), "fl": (-0.04, 0.14, 0.30), "kl": (1, 0.2, 0.6),
                                 "hr": (0.02, -0.34, 1.20), "hl": (-0.20, 0.24, 1.20)})
    kd3 = dict(kd2); kd3.update({"pel": (-0.28, 0.0, 0.50), "pr": (12, -72, 0), "ch": (2, -10, 0), "hd": (0, 10, 0),
                                 "fr": (0.24, -0.17, 0.60), "fl": (0.10, 0.14, 0.52),
                                 "hr": (-0.26, -0.34, 0.86), "hl": (-0.44, 0.26, 0.80)})
    LY = dict(G)   # deitada de costas, joelhos dobrados para cima, cabeça para trás
    LY.update({"pel": (-0.32, 0.0, 0.14), "pr": (12, -88, 0), "ch": (2, -4, 0), "hd": (0, 8, 0),
               "fr": (0.12, -0.17, 0.09), "ftr": (-10, 10, 0), "kr": (0, -0.2, 1),
               "fl": (0.22, 0.14, 0.09), "ftl": (-10, 0, 0), "kl": (0, 0.2, 1), "tol": 0.0,
               "hr": (-0.46, -0.36, 0.06), "er": (0.0, -1.0, 0.3), "hl": (-0.56, 0.32, 0.06), "el": (0.0, 1.0, 0.3)})
    LYb = add(LY, pel=(0.0, 0, 0.04), pr=(0, 6, 0), fr=(0, 0, 0.05), fl=(0, 0, 0.03))
    kd3["fr"] = (0.24, -0.17, 0.45); kd3["fl"] = (0.12, 0.14, 0.40)
    # mãos descem em linha reta e por igual da guarda até o chão (9 quadros), sem chicotear
    for kp, fr_ in ((kd1, 2 / 11), (kd2, 4 / 11), (kd3, 8 / 11)):
        for kk in ("hr", "hl", "er", "el"):
            kp[kk] = tuple(a + (b - a) * fr_ for a, b in zip(kd0[kk], LY[kk]))
    M["knockdown"] = [(0, kd0), (2, kd1, "lin"), (4, kd2, "lin"), (8, kd3, "lin"), (11, LY, "lin"), (12, LYb, "out"),
                      (13, LY, "in"), (15, LY, "io")]
    # levantar em 4 desenhos: senta, apoia no joelho de trás, sobe agachada, guarda
    gu1 = dict(LY); gu1.update({"pel": (-0.30, 0.0, 0.14), "pr": (12, -30, 0), "ch": (2, 10, 0), "hd": (0, -10, 0),
                                "hr": (-0.38, -0.30, 0.10), "er": (-0.3, -0.6, 0.6), "hl": (-0.40, 0.30, 0.12), "el": (-0.3, 0.6, 0.6),
                                "fistl": 0.0, "fistr": 0.0, "clawl": 1.0, "clawr": 1.0})
    gu2 = dict(CR); gu2.update({"pel": (-0.16, 0.0, 0.30), "pr": (12, 30, 0), "ch": (2, 20, 0),
                                "fr": (0.16, -0.19, 0.075), "fl": (-0.34, 0.15, 0.06), "ftl": (-20, 60, 0), "tol": 60.0,
                                "kl": (1.0, 0.2, -0.9),
                                "hr": (0.10, -0.24, 0.32), "er": (-0.3, -0.6, 0.4), "hl": (0.00, 0.24, 0.50),
                                "fistl": 1.0, "fistr": 0.0, "clawr": 1.0, "clawl": 0.0})
    gu3 = dict(CR); gu3.update({"pel": (-0.06, 0.0, 0.50), "pr": (12, 26, 0), "hl": (0.32, 0.04, 0.89), "hr": (0.34, -0.22, 0.74)})
    M["getup"] = [(0, LY), (2, gu1, "lin"), (7, gu2, "lin"), (9, add(mix(gu2, gu3, 0.5), hl=(0.08, 0, 0)), "lin"), (11, gu3, "lin"),
                  (14, G, "lin")]

    # ============================================================ ESPECIAL — Chamado da Duna (20 quadros):
    # 3 batidas da adaga no chão nos quadros 2, 4 e 6 (tum-tum-TUM); "lancar" continua no 6
    sp1 = dict(G)
    sp1.update({"pel": (0.02, 0.0, 0.60), "pr": (12, 22, 0), "ch": (2, 10, 0), "hd": (-2, -22, 0),
                "fr": (0.30, -0.17, 0.075), "kr": (1, -0.25, 0.3),
                "fl": (-0.30, 0.14, 0.09), "ftl": (-25, 40, 0), "tol": 40.0, "kl": (1.0, 0.2, -0.5),
                "hr": (0.44, -0.24, 1.24), "er": (-0.5, -0.6, 0.3), "twr": -30.0,
                "hl": (0.30, 0.08, 1.10), "el": (-0.3, 0.5, -0.8)})
    hit = dict(CR)   # adaga cravada no chão à frente, joelho de trás quase no chão, mão de longe espalmada
    hit.update({"pel": (0.06, 0.0, 0.42), "pr": (12, 40, 0), "ch": (2, 24, 0), "hd": (-2, -40, 0),
                "fr": (0.32, -0.19, 0.075), "kr": (1.0, -0.2, 0.5),
                "hr": (0.60, -0.22, 0.17), "er": (0.3, -0.7, 0.4), "twr": -50.0,
                "hl": (0.26, 0.10, 0.96), "el": (-0.5, 0.6, -0.6), "fistl": 0.0, "clawl": 0.8})
    lift1 = dict(hit); lift1.update({"pel": (0.05, 0.0, 0.45), "pr": (12, 32, 0), "hr": (0.52, -0.23, 0.56), "er": (-0.2, -0.7, 0.2), "ch": (2, 18, 0)})
    lift2 = dict(hit); lift2.update({"pel": (0.03, 0.0, 0.50), "pr": (12, 22, 0), "ch": (2, 8, 0), "hd": (-2, -28, 0),
                                     "hr": (0.40, -0.24, 0.98), "er": (-0.5, -0.6, 0.4)})
    hit3 = add(hit, pel=(0.01, 0, -0.03), pr=(0, 6, 0), ch=(0, 4, 0), hr=(0.02, 0, -0.01))
    hold = add(hit3, pel=(0, 0, 0.01), ch=(0, -3, 0), hd=(0, 6, 0))
    up1 = mix(hold, G, 0.45)
    M["special"] = [(0, G), (1, sp1, "io"), (2, hit, "in3"), (3, lift1, "out"), (4, hit, "in3"), (5, lift2, "out"),
                    (6, hit3, "in3"), (7, add(hit3, pel=(0, 0, 0.012)), "out"), (9, hold, "io"), (10, hold, "io"),
                    (19, G, "lin")]

    # ============================================================ INTRO (18): ergue-se do vento, sacode a areia do
    # turbante com as duas mãos, saca a adaga e cai na guarda
    i0 = dict(G); i0.update({"pel": (0.0, 0.0, 0.88), "pr": (12, 4, 0), "ch": (2, 4, 0), "hd": (8, -8, 0),
                             "fr": (0.16, -0.16, 0.075), "fl": (-0.14, 0.14, 0.08), "ftl": (-10, 10, 0), "tol": 10.0,
                             "hr": (0.12, -0.14, 1.60), "er": (-0.2, -0.8, 0.4), "hl": (0.10, 0.10, 1.62), "el": (-0.2, 0.8, 0.4),
                             "fistl": 0.0, "fistr": 1.0, "clawl": 0.3})
    sh1 = add(i0, hd=(4, -12, 0), hr=(0.0, -0.02, 0.03), hl=(0.0, 0.02, -0.02), ch=(0, 3, 0))
    sh2 = add(i0, hd=(-4, 6, 0), hr=(0.0, 0.01, -0.02), hl=(0.0, -0.01, 0.03), ch=(0, -3, 0))
    i1 = dict(i0); i1.update({"hd": (-2, -6, 0), "hr": (0.50, -0.24, 1.20), "er": (-0.3, -0.7, -0.4), "twr": -30.0,
                              "hl": (0.10, 0.20, 1.02), "el": (-0.5, 0.6, -0.3), "fistl": 1.0, "clawl": 0.0})
    M["intro"] = [(0, i0), (2, sh1, "io"), (3.5, sh2, "io"), (5, sh1, "io"), (6.5, sh2, "io"), (8, i0, "io"),
                  (9, add(mix(i0, i1, 0.2), hl=(0.05, 0, 0)), "lin"), (10, add(mix(i0, i1, 0.4), hl=(0.10, 0, 0)), "lin"), (11, add(mix(i0, i1, 0.6), hl=(0.12, 0, 0)), "lin"),
                  (12, add(mix(i0, i1, 0.8), hl=(0.07, 0, 0)), "lin"), (13, i1, "lin"), (15, mix(i1, G, 0.5), "lin"), (17, G, "lin")]

    # ============================================================ VITÓRIA (28): endireita, gira a adaga, pose
    # forte final (meio ajoelhada, adaga invertida apontada para o chão, mão de longe aberta para trás)
    v0 = dict(G); v0.update({"pel": (-0.02, 0.0, 0.88), "pr": (12, 4, 0), "ch": (2, 0, 0), "hd": (-2, 4, 0),
                             "fr": (0.20, -0.17, 0.075), "fl": (-0.18, 0.14, 0.08), "ftl": (-20, 10, 0), "tol": 10.0,
                             "hr": (0.28, -0.32, 1.52), "er": (-0.3, -0.8, -0.2),
                             "hl": (0.10, 0.06, 1.36), "el": (-0.3, 0.6, -0.7)})
    v1 = add(v0, hr=(0.02, -0.01, 0.10), hd=(0, 6, 0))
    v2 = dict(v1); v2.update({"hl": (0.04, 0.40, 1.16), "el": (-0.3, 0.8, -0.2), "fistl": 0.0, "clawl": 0.3, "hd": (-2, 12, 0)})
    v3 = dict(CR); v3.update({"pel": (-0.02, 0.0, 0.54), "pr": (12, 20, 0), "ch": (2, 10, 0), "hd": (-2, -16, 0),
                              "fr": (0.26, -0.19, 0.075), "kr": (1.0, -0.25, 0.4),
                              "fl": (-0.28, 0.15, 0.10), "ftl": (-25, 45, 0), "tol": 50.0,
                              "hr": (0.40, -0.30, 0.68), "er": (-0.2, -0.7, -0.6), "twr": 60.0,
                              "hl": (-0.30, 0.30, 0.86), "el": (-0.3, 0.6, -0.3), "fistl": 0.0, "clawl": 0.2})
    M["victory"] = [(0, G), (1, mix(G, v0, 0.25), "lin"), (2, mix(G, v0, 0.5), "lin"), (3, mix(G, v0, 0.75), "lin"),
                    (4, v0, "lin"), (6, v1, "io"), (12, add(v1, hr=(0, 0, 0.02)), "io"), (15, v2, "io"),
                    (17, add(v2, hl=(0.02, 0.03, -0.05)), "io"), (23, v3, "lin"), (27, add(v3, pel=(0, 0, -0.012)), "io")]
    return M


def walk_extra(back):
    """andar no lugar (o jogo move o corpo): pés por fase, guarda mantida, corpo de perfil. Começa na fase em que
    os pés estão perto da guarda (sem salto na troca idle <-> andar)."""
    A, LIFT, DUTY = (0.09, 0.05, 0.62) if back else (0.14, 0.07, 0.58)
    def ease(q): return q * q * (3 - 2 * q)
    def foot(p):
        if p < DUTY: return 1 - 2 * (p / DUTY), 0.0, 0.0
        q = (p - DUTY) / (1 - DUTY)
        return -1 + 2 * ease(q), LIFT * math.sin(math.pi * q), q
    if back:
        B = add(G, pel=(-0.02, 0, 0.015), pr=(0, -3, 0), ch=(0, -4, 0), hd=(0, 4, 0), hr=(0.04, 0, 0.03))
    else:
        B = add(G, pel=(0.02, 0, -0.03), pr=(0, 6, 0), ch=(0, 5, 0), hd=(0, -8, 0), hr=(0.02, 0, -0.03))
    PH0 = DUTY / 2
    def ex(f, P):
        ph = (f - 1) / 30.0
        if back: ph = -ph
        ph = ph + PH0
        P = dict(B)
        for key, o, ft, base_ft in (("fr", 0.0, "ftr", G["ftr"]), ("fl", 0.5, "ftl", G["ftl"])):
            s_, lift, q = foot((ph + o) % 1.0)
            f0, l0, u0 = G[key]
            P[key] = (f0 + A * s_, l0, u0 + lift)
            if lift > 0: P[ft] = (base_ft[0], base_ft[1] + 22 * math.sin(math.pi * q), base_ft[2])
        bob = math.cos(4 * math.pi * ph); sw = math.sin(2 * math.pi * ph)
        f, l, u = B["pel"]; P["pel"] = (f, l, u - (0.02 if not back else 0.012) * (1 + bob) / 2)
        P["pr"] = (B["pr"][0] + 3 * sw, B["pr"][1], B["pr"][2])
        P["ch"] = (B["ch"][0] - 4 * sw, B["ch"][1] + 2 * (1 + bob) / 2, B["ch"][2])
        c2 = math.sin(4 * math.pi * ph)
        hf, hl_, hu = B["hr"]; P["hr"] = (hf + 0.03 * sw, hl_, hu + 0.02 * c2)
        hf, hl_, hu = B["hl"]; P["hl"] = (hf - 0.03 * sw, hl_, hu - 0.01 * bob)
        return P
    return ex
