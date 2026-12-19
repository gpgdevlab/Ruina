FUN = {}
FUN["hit_high"] = '''
def HIT_HI():
    return stance(hip=V(-0.11, 0, 0.86), pel=(8, -8, 0), chest=(14, -32, -4), head=(10, -46, 0),
                  hand_l=V(0.12, 0.20, 1.48), elb_l=V(-0.6, 0.4, -0.5), hand_r=V(0.26, -0.20, 1.32), elb_r=V(-0.6, -0.3, -0.6),
                  grip_r="claw", grip_l="claw", foot_l=V(-0.30, 0.15, 0.10), aba=-0.2)


@act
def hit_high():
    """golpe no rosto: cabeça e tronco vão para trás, dobra na cintura, mãos abertas; volta em 2 tempos."""
    hit = HIT_HI()
    reb = dict(hit, hip=V(-0.07, 0, 0.88), chest=(14, -18, -3), head=(8, -24, 0), hand_r=V(0.32, -0.18, 1.28))
    return build("hit_high", [(1, G, "o"), (3, hit, "oo"), (6, hit, "l"), (9, reb, "io"), (13, G, "io")])
'''
FUN["hit_low"] = '''
@act
def hit_low():
    """golpe na barriga: dobra para a frente na cintura, quadril vai para trás, mãos fechando na frente da barriga."""
    hit = stance(hip=V(-0.13, 0, 0.84), pel=(8, 24, 0), chest=(12, 42, 0), head=(6, 22, 0),
                 hand_l=V(0.27, 0.10, 1.25), elb_l=V(-0.5, 0.4, -0.6), hand_r=V(0.40, -0.12, 1.10), elb_r=V(-0.5, -0.3, -0.6),
                 grip_r="claw", foot_l=V(-0.30, 0.15, 0.10), aba=0.2)
    reb = dict(hit, hip=V(-0.09, 0, 0.86), chest=(12, 30, 0), head=(6, 10, 0))
    return build("hit_low", [(1, G, "o"), (3, hit, "oo"), (6, hit, "l"), (9, reb, "io"), (13, G, "io")])
'''
FUN["block"] = '''
@act
def block():
    """antebraços empilhados na frente do rosto (luva na testa, vidro no queixo), cabeça baixa atrás deles, corpo recuado.
    O q1 já é a pose cheia (o Espelho do Braço segura este quadro)."""
    blk = stance(hip=V(-0.08, 0, 0.85), pel=(8, 2, 0), chest=(10, 6, -2), head=(4, 18, 0),
                 hand_r=V(0.38, -0.08, 1.40), elb_r=V(0.8, -0.2, -1), grip_r="fist", wrist_r=(0, 0, 0),
                 hand_l=V(0.34, 0.02, 1.50), elb_l=V(0.8, 0.2, -1), foot_l=V(-0.30, 0.15, 0.10))
    return build("block", [(1, G, "io"), (3, blk, "o"), (6, blk, "l")])
'''
FUN["crouch_block"] = '''
@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.09, 0, 0.49), pel=(8, 14, 0), chest=(10, 14, -2), head=(4, 18, 0),
                      hand_r=V(0.40, -0.08, 1.06), elb_r=V(0.8, -0.2, -1), grip_r="fist", wrist_r=(0, 0, 0),
                      hand_l=V(0.36, 0.02, 1.14), elb_l=V(0.8, 0.2, -1))
    return build("crouch_block", [(1, C, "io"), (3, blk, "o"), (6, blk, "l")])
'''
FUN["crouch_kick"] = '''
@act
def crouch_kick():
    """rasteira: a bacia desce em rampa, o tronco inclina sobre a perna de apoio, as mãos ficam em guarda baixa e a perna
    esquerda varre longa e HORIZONTAL rente ao chão, com a ponta do pé para cima."""
    ant = crouch_pose(hip=V(-0.05, 0, 0.45), pel=(12, 24, 0), chest=(14, 32, 0), head=(6, -12, 0),
                      hand_l=V(0.28, 0.12, 0.94), hand_r=V(0.40, -0.12, 0.82), foot_l=V(-0.22, 0.17, 0.12))
    sweep = dict(ant, hip=V(-0.03, 0.0, 0.30), pel=(14, 30, -3), chest=(14, 38, 0), head=(6, -18, 0),
                 foot_r=V(0.02, -0.22, 0.08), knee_r=V(1, -0.3, 0.7), toe_r=V(0.88, -0.1, -0.47),
                 hand_l=V(0.26, 0.14, 0.80), hand_r=V(0.42, -0.12, 0.68), knee_l=V(0.2, 0, 1))
    early = dict(sweep, hip=V(-0.04, 0, 0.37), foot_l=V(0.30, 0.14, 0.12), knee_l=V(0.6, 0.1, 1), toe_l=V(0.7, 0.2, -0.3),
                 hand_l=V(0.27, 0.13, 0.87), hand_r=V(0.41, -0.12, 0.75))
    full = dict(sweep, foot_l=V(1.25, 0.08, 0.10), toe_l=V(0.95, 0.0, 0.25), lext_l=0.999, aba=0.3)
    ret = dict(sweep, foot_l=V(0.50, 0.12, 0.10), knee_l=V(0.6, 0.1, 1), hip=V(-0.04, 0, 0.38),
               hand_l=V(0.28, 0.12, 0.88), hand_r=V(0.41, -0.12, 0.78))
    return build("crouch_kick", [(1, C, "io"), (3, ant, "io"), (5, early, "l"), (7, full, "oo"), (9, dict(full, foot_l=V(1.28, 0.08, 0.10)), "l"),
                                 (12, full, "l"), (15, ret, "io"), (19, C, "io")])
'''
FUN["jump"] = '''
@act
def jump():
    """agacha, sobe esticada, encolhe no alto (joelhos no peito) e desce abrindo as pernas para pousar."""
    sq = stance(hip=V(-0.03, 0, 0.82), pel=(10, 14, 0), chest=(14, 18, -2), head=(6, 2, 0),
                hand_l=V(0.20, 0.12, 1.29), hand_r=V(0.32, -0.12, 1.14), toe_l=V(0.6, 0.15, -0.8))
    take = stance(hip=V(0.0, 0, 0.95), pel=(10, 0, 0), chest=(12, 2, -2), head=(6, -8, 0),
                  foot_l=V(-0.16, 0.14, 0.12), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.08, -0.14, 0.12), toe_r=V(0.35, -0.1, -0.94),
                  lext_l=0.999, lext_r=0.999,
                  hand_l=V(0.26, 0.12, 1.42), hand_r=V(0.34, -0.12, 1.30), aba=-0.3)
    top = dict(A, aba=0.1)
    fall = air_pose(foot_l=V(-0.14, 0.14, 0.34), foot_r=V(0.10, -0.14, 0.30), pel=(10, 8, 0), chest=(12, 12, -2),
                    knee_l=V(1, 0.1, 0.2), knee_r=V(1, -0.1, 0.2), toe_l=V(0.5, 0.1, -0.85), toe_r=V(0.5, -0.1, -0.85),
                    hand_l=V(0.27, 0.12, 1.36), hand_r=V(0.37, -0.12, 1.22), aba=0.4)
    land = stance(hip=V(0.0, 0, 0.88), aba=0.3)
    return build("jump", [(1, G, "io"), (3, sq, "io"), (5, take, "l"), (11, top, "o"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], props={"chao": "livre"})
'''
FUN["knockdown"] = '''
@act
def knockdown():
    """começa na pose do golpe no rosto, o corpo sai em arco para trás (pernas sobem), bate deitada, quica e fica.
    Tudo em rampa de 2 em 2 quadros (nada salta mais de ~10 px por desenho)."""
    hit = HIT_HI()
    hit2 = dict(hit, hip=V(-0.13, 0, 0.84), chest=(12, -40, -2), head=(8, -50, 0), hand_r=V(0.18, -0.24, 1.36))
    arc1 = dict(hit, hip=V(-0.18, 0, 0.74), pel=(6, -30, 0, 4), chest=(8, -50, 0, 6), head=(6, -46, 0, 6),
                foot_r=V(0.24, -0.16, 0.16), knee_r=V(1, -0.1, 0.6), foot_l=V(-0.10, 0.14, 0.12),
                hand_l=V(-0.02, 0.26, 1.34), hand_r=V(0.06, -0.30, 1.26), aba=-0.4)
    arc2 = dict(arc1, hip=V(-0.22, 0, 0.56), pel=(4, -54, 0, 6), chest=(4, -66, 0, 8), head=(4, -58, 0, 10),
                foot_r=V(0.30, -0.18, 0.36), foot_l=V(0.12, 0.14, 0.26), knee_r=V(0.6, -0.1, 1), knee_l=V(0.6, 0.1, 1),
                toe_l=V(0.6, 0.1, 0.6), toe_r=V(0.6, -0.1, 0.6),
                hand_l=V(-0.18, 0.32, 1.10), hand_r=V(-0.10, -0.36, 1.04))
    arc3 = dict(arc2, hip=V(-0.16, 0, 0.36), pel=(2, -72, 0, 8), chest=(2, -80, 0, 10), head=(2, -66, 0, 12),
                foot_r=V(0.46, -0.20, 0.52), foot_l=V(0.40, 0.15, 0.44),
                hand_l=V(-0.30, 0.36, 0.76), hand_r=V(-0.20, -0.40, 0.72))
    slam = lying_pose(hip=V(-0.07, 0, 0.18), foot_l=V(0.62, 0.15, 0.42), foot_r=V(0.58, -0.20, 0.52),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -62, 0, 16),
                      hand_l=V(-0.36, 0.40, 0.42), hand_r=V(-0.24, -0.44, 0.40))
    bounce = lying_pose(hip=V(-0.05, 0, 0.22), pel=(0, -80, 0, 10), chest=(0, -78, 0, 12), head=(0, -58, 0, 14),
                        foot_l=V(0.74, 0.14, 0.24), foot_r=V(0.66, -0.20, 0.32), hand_l=V(-0.40, 0.40, 0.22), hand_r=V(-0.24, -0.44, 0.22))
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    return build("knockdown", [(1, hit, "l"), (3, hit2, "l"), (7, arc1, "l"), (11, arc2, "l"), (15, arc3, "l"),
                               (19, slam, "o"), (23, bounce, "io"), (27, lie, "io"), (31, lie, "l")])
'''
FUN["getup"] = '''
@act
def getup():
    """levanta: senta apoiando as mãos, recolhe as pernas, fica de cócoras e sobe para a guarda (rampas de 3 em 3)."""
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    sit = lying_pose(hip=V(-0.10, 0, 0.22), pel=(4, -40, 0, 4), chest=(6, -20, 0, 4), head=(4, -4, 0, 2),
                     hand_l=V(-0.36, 0.30, 0.10), hand_r=V(-0.30, -0.34, 0.10), elb_l=V(1, 0.4, 0.3), elb_r=V(1, -0.4, 0.3),
                     foot_l=V(0.50, 0.15, 0.10), foot_r=V(0.42, -0.20, 0.12), knee_l=V(0.4, 0.1, 1), knee_r=V(0.4, -0.1, 1),
                     toe_l=V(0.6, 0.1, 0.6), toe_r=V(0.6, -0.1, 0.6), grip_l="open", grip_r="open")
    tuck = dict(sit, hip=V(-0.12, 0, 0.30), pel=(6, -10, 0, 0), chest=(8, 20, 0, 0), head=(6, -6, 0, 0),
                foot_l=V(-0.10, 0.17, 0.10), foot_r=V(0.10, -0.18, 0.08), knee_l=V(1, 0.2, 0.6), knee_r=V(1, -0.2, 0.6),
                toe_l=V(0.6, 0.15, -0.8), toe_r=V(0.8, -0.1, -0.6),
                hand_l=V(-0.02, 0.30, 0.20), hand_r=V(0.18, -0.28, 0.24))
    squat = crouch_pose(hip=V(-0.08, 0, 0.50), foot_l=V(-0.24, 0.17, 0.10), foot_r=V(0.18, -0.17, 0.08))
    dx = -0.04
    sit, tuck, squat = shift(sit, 0.0, hip_only=True), shift(tuck, dx * 0.5), shift(squat, dx)
    rise = shift(stance(hip=V(0.0, 0, 0.74), chest=(14, 16, -2), hand_l=V(0.26, 0.10, 1.24), hand_r=V(0.40, -0.12, 1.08)), dx)
    keys = [(1, lie, "l"), (4, mixp(lie, sit, 0.5), "l"), (7, sit, "l"), (10, mixp(sit, tuck, 0.5), "l"), (13, tuck, "l"),
            (16, mixp(tuck, squat, 0.5), "l"), (19, squat, "l"), (22, mixp(squat, rise, 0.5), "l"), (25, rise, "l"),
            (28, shift(G, dx), "io")]
    return build("getup", keys)
'''
FUN["victory"] = '''
@act
def victory():
    """pose forte de perfil: tira o frasco do cinto e o ergue em diagonal para a frente e para cima com o braço de vidro
    todo esticado, punho esquerdo na cintura, peito para cima; o frasco pulsa."""
    tall = stance(hip=V(0.0, 0, 0.95), pel=(6, -2, 0), chest=(10, -6, 0), head=(4, -6, 0),
                  foot_l=V(-0.22, 0.15, 0.08), toe_l=V(0.85, 0.15, -0.5), foot_r=V(0.16, -0.15, 0.08), toe_r=V(0.9, -0.12, -0.4),
                  knee_l=V(1, 0.15, 0), knee_r=V(1, -0.15, 0),
                  hand_l=V(-0.02, 0.24, 1.00), elb_l=V(-0.4, 1, 0.0), grip_l="fist")
    pull = dict(tall, hand_r=V(0.10, -0.06, 1.22), elb_r=V(-0.6, -0.3, -0.5), grip_r="claw", wrist_r=(0, 0, 0))
    got = dict(tall, hand_r=V(0.30, -0.14, 1.34), grip_r="fist", frasco=1.6, head=(4, 8, 0))
    up = dict(tall, hand_r=V(0.75, -0.10, 2.15), elb_r=V(-0.4, -0.3, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, -20, 0),
              frasco=1.8, brilho=0.4, head=(4, -26, 0), chest=(8, -12, 0), pel=(6, -4, 0))
    keys = [(1, G, "l"), (9, tall, "io"), (13, pull, "io"), (16, got, "o"), (20, dict(up, hand_r=V(0.50, -0.12, 1.66), ext_r=0.97), "l"),
            (24, up, "oo")]
    f = 26
    while f <= 47:
        keys.append((f, dict(up, brilho=1.25 if (f // 3) % 2 == 0 else 0.95), "io")); f += 3
    return build("victory", keys, nframes=47)
'''
FUN["intro"] = '''
@act
def intro():
    """baixa os óculos com a luva, chacoalha o frasco no braço de vidro, guarda e entra em guarda num passo firme."""
    rel = stance(hip=V(0.0, 0, 0.95), pel=(6, -2, 0), chest=(10, -4, 0), head=(4, 4, 0),
                 foot_l=V(-0.16, 0.15, 0.08), toe_l=V(0.85, 0.15, -0.5), foot_r=V(0.10, -0.15, 0.08), toe_r=V(0.9, -0.12, -0.4),
                 knee_l=V(1, 0.15, 0), knee_r=V(1, -0.15, 0), hand_l=V(0.12, 0.16, 1.20), elb_l=V(-0.3, 1, -0.4), grip_l="open",
                 hand_r=V(0.26, -0.16, 1.14), elb_r=V(-0.4, -0.4, -0.8), grip_r="fist", wrist_r=(0, 0, 0), frasco=1.6)
    gog = dict(rel, hand_l=V(0.14, 0.04, 1.66), elb_l=V(-0.2, 0.8, -0.4), grip_l="point", head=(4, 0, 0))
    gog2 = dict(gog, hand_l=V(0.15, 0.04, 1.58), head=(4, 6, 0))
    shk_u = dict(rel, hand_r=V(0.40, -0.12, 1.36), head=(4, 12, 0), hand_l=V(0.16, 0.14, 1.32))
    shk_d = dict(shk_u, hand_r=V(0.38, -0.12, 1.27))
    stow = dict(rel, hand_r=V(0.12, -0.06, 1.22), elb_r=V(-0.6, -0.3, -0.5), grip_r="claw", hand_l=V(0.20, 0.13, 1.34),
                frasco=1.6, head=(4, 6, 0))
    step = stance(hip=V(0.0, 0, 0.88), chest=(14, 10, -2), hand_r=V(0.28, -0.12, 1.22))
    return build("intro", [(1, rel, "l"), (7, gog, "io"), (9, gog2, "io"), (15, shk_u, "l"), (17, shk_d, "io"),
                           (19, shk_u, "io"), (21, shk_d, "io"), (24, stow, "io"), (25, dict(stow, frasco=0.0), "l"),
                           (28, step, "io"), (32, G, "io")])
'''
