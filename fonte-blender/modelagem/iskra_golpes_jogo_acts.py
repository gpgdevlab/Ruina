@act
def jab():
    """Palma rápida (padrão jogo de luta): mão de feitiço sai da guarda alta em linha reta até o queixo do oponente,
    o ombro esquerdo entrega, a bacia avança um palmo e o pé da frente desliza; o cajado sobe para proteger o queixo."""
    st = stance()
    prep = stance(hip=V(-0.03, 0, 0.88), pel=(24, 2, 0), chest=(26, 4, 0),
                  hand_l=V(0.22, 0.10, 1.30), elb_l=V(-0.6, 0.4, -0.6), wrist_l=(0, -40, 0), vsw=-0.3)
    hit = stance(hip=V(0.10, 0, 0.865), pel=(36, 10, 0), chest=(54, 14, 0), head=(16, 6, 0),
                 hand_l=V(0.92, 0.02, 1.32), elb_l=V(-0.3, 0.15, -1), ext_l=0.99, wrist_l=(0, -88, 0), clav_l=(-14, 0, 0),
                 hand_r=V(0.20, -0.22, 1.24), stf=V(0.45, 0, 0.89),
                 foot_r=V(0.32, -0.12, 0.075), knee_r=V(1, -0.05, 0.15),
                 foot_l=V(-0.26, 0.14, 0.10), toe_l=V(0.60, 0.40, -0.68), vlag=0.25, vsw=0.3)
    mid = _mixp(prep, hit, 0.5)
    mid.update(hand_l=V(0.58, 0.06, 1.31), elb_l=V(-0.4, 0.25, -1), ext_l=0.997, wrist_l=(0, -70, 0),
               foot_r=V(0.27, -0.12, 0.09))
    hold = dict(hit, hand_l=V(0.93, 0.02, 1.32), hip=V(0.105, 0, 0.862), vlag=0.15)
    ret = _mixp(hold, st, 0.5); ret.update(hand_l=V(0.56, 0.06, 1.31), elb_l=V(-0.4, 0.3, -1))
    ret2 = _mixp(ret, st, 0.65)
    return build("jab", [(1, st, "io"), (3, prep, "io"), (5, mid, "l"), (7, hit, "oo"), (9, hold, "l"),
                         (11, ret, "io"), (13, ret2, "io"), (14, dict(st, vsw=0.2), "io")])


@act
def cross():
    """Estocada do cajado (padrão jogo de luta): carrega com as duas mãos no cajado, peso atrás e quadril girado
    para trás; explode num passo largo do pé da frente, a bacia desce e avança, o tronco entrega ~25°, o pé de trás
    gira na ponta e o calcanhar sobe; o cajado sai reto na altura da cabeça do oponente. Alcança bem mais que o jab."""
    st = stance()
    load = stance(hip=V(-0.08, 0, 0.90), pel=(44, -2, 0), chest=(56, -6, 0), head=(14, 0, 0),
                  hand_r=V(-0.04, -0.20, 1.22), elb_r=V(-0.6, -0.5, -0.4), stf=V(0.98, 0, 0.20), lg=-0.32,
                  elb_l=V(-0.3, 0.5, -0.6), knee_l=V(1, 0.2, 0.2), vsw=-0.4)
    hit = stance(hip=V(0.26, 0, 0.84), pel=(12, 14, 0), chest=(4, 24, 0), head=(12, 4, 0),
                 hand_r=V(0.86, -0.14, 1.30), elb_r=V(-0.4, -0.3, -0.8), ext_r=0.999, stf=V(1.0, 0, 0.02), lg=-0.30,
                 elb_l=V(-0.4, 0.4, -0.8),
                 foot_r=V(0.58, -0.13, 0.075), knee_r=V(1, -0.05, 0.2),
                 foot_l=V(-0.22, 0.12, 0.13), toe_l=V(0.58, -0.05, -0.81), knee_l=V(1, 0.0, 0.0), lext_l=0.999,
                 vlag=0.40)
    hold = dict(hit, hand_r=V(0.88, -0.14, 1.29), hip=V(0.27, 0, 0.835), vlag=0.30)
    mid = _mixp(load, hit, 0.45)
    mid.update(hand_r=V(0.30, -0.18, 1.26), stf=V(1.0, 0, 0.10), foot_r=V(0.40, -0.13, 0.10), vlag=0.25)
    r1 = _mixp(hold, st, 0.45); r1.update(foot_r=V(0.40, -0.13, 0.075))
    r2 = _mixp(hold, st, 0.80)
    return build("cross", [(1, st, "io"), (3, _mixp(st, load, 0.5), "io"), (5, load, "io"), (7, mid, "l"),
                           (9, hit, "oo"), (11, hold, "l"), (15, r1, "io"), (19, r2, "io"), (22, dict(st, vsw=0.15), "io")])


@act
def kick_front():
    """Chute de empurrão com a perna da FRENTE (padrão jogo de luta): o peso vai para a perna de trás, o joelho
    sobe à frente (câmara, canela pendurada no plano da tela), o quadril empurra e a sola sai reta na altura da
    barriga do oponente; tronco inclina para trás, mão de feitiço no queixo, cajado atrás como contrapeso."""
    st = stance()
    shift_ = stance(hip=V(-0.06, 0, 0.885), pel=(26, 0, 0), chest=(30, -2, 0),
                    foot_r=V(0.20, -0.12, 0.10), toe_r=V(0.80, -0.1, -0.6), vsw=-0.3)
    cham = stance(hip=V(-0.05, 0, 0.90), pel=(20, -8, 0), chest=(24, -12, 0), head=(14, 6, 0),
                  foot_r=V(0.14, -0.12, 0.56), knee_r=V(0.4, 0, 1), toe_r=V(0.50, 0, -0.85),
                  knee_l=V(1, 0.1, 0.25),
                  hand_l=V(0.26, 0.08, 1.30), hand_r=V(0.10, -0.24, 1.18), stf=V(0.40, 0, 0.92))
    ext = stance(hip=V(0.04, 0, 0.89), pel=(18, -16, 0), chest=(22, -22, 0), head=(14, 10, 0),
                 foot_r=V(0.86, -0.10, 0.80), knee_r=V(0.2, 0, 1), toe_r=V(0.20, 0, 0.98), lext_r=0.999,
                 knee_l=V(1, 0.1, 0.25),
                 hand_l=V(0.18, 0.10, 1.28), hand_r=V(-0.02, -0.24, 1.14), stf=V(-0.20, 0, 0.98), vlag=0.25)
    hold = dict(ext, foot_r=V(0.87, -0.10, 0.80))
    opening = _mixp(cham, ext, 0.5)
    opening.update(foot_r=V(0.50, -0.12, 0.70), knee_r=V(0.4, 0, 1), toe_r=V(0.50, 0, 0.3))
    down = _mixp(cham, st, 0.6); down.update(foot_r=V(0.22, -0.12, 0.22), toe_r=V(0.6, -0.1, -0.8))
    return build("kick_front", [(1, st, "io"), (3, shift_, "io"), (7, cham, "o"), (9, opening, "l"), (11, ext, "oo"),
                                (13, hold, "l"), (15, dict(opening, vlag=0.2), "io"), (17, cham, "io"), (19, down, "io"),
                                (22, dict(st, vsw=0.2), "io")])


@act
def kick_round():
    """Chute alto com a perna de trás (padrão jogo de luta): o peso passa para a perna da frente, o joelho sobe alto
    à frente (canela pendurada, no plano da tela), o pé de apoio gira com o calcanhar para o alvo, o quadril vira por
    completo (de lado) e o tronco deita para trás; a canela estala na altura da cabeça e volta pela câmara."""
    st = stance()
    coil = stance(hip=V(0.00, 0, 0.87), pel=(36, 6, 0), chest=(40, 8, 0),
                  foot_l=V(-0.27, 0.14, 0.11), toe_l=V(0.55, 0.40, -0.73), knee_r=V(1, -0.2, 0.25), veu=0.1)
    cham = stance(hip=V(0.04, 0, 0.90), pel=(70, -4, -6), chest=(66, -8, -10), head=(20, 2, 0),
                  foot_l=V(0.10, 0.02, 0.76), knee_l=V(0.3, 0, 1), toe_l=V(0.30, 0, -0.90),
                  foot_r=V(0.22, -0.12, 0.075), toe_r=V(0.20, -0.90, -0.40), knee_r=V(0.7, -0.4, 0.2),
                  hand_l=V(0.14, 0.10, 1.32), hand_r=V(0.12, -0.28, 1.20), stf=V(0.30, 0, 0.95), veu=0.25)
    ext = stance(hip=V(0.02, 0, 0.92), pel=(88, -6, -16), chest=(84, -10, -30), head=(26, 8, 0),
                 foot_l=V(0.80, 0.0, 1.42), knee_l=V(-0.1, 0, 1), toe_l=V(0.70, 0, 0.60), lext_l=0.999,
                 foot_r=V(0.22, -0.12, 0.075), toe_r=V(-0.10, -0.95, -0.40), knee_r=V(0.3, -1, 0.15),
                 hand_l=V(0.04, 0.06, 1.30), hand_r=V(-0.18, -0.28, 1.00), stf=V(-0.30, 0, 0.95),
                 veu=0.45, vlag=0.3)
    hold = dict(ext, foot_l=V(0.79, 0.0, 1.40), veu=0.5)
    turn = _mixp(cham, ext, 0.35)
    turn.update(foot_l=V(0.40, 0.0, 1.16), knee_l=V(0.2, 0, 1), toe_l=V(0.50, 0, -0.20))
    whip = _mixp(cham, ext, 0.7)
    whip.update(foot_l=V(0.66, 0.0, 1.38), knee_l=V(0.0, 0, 1), toe_l=V(0.70, 0, 0.40))
    thru = dict(ext, foot_l=V(0.62, 0.0, 1.16), toe_l=V(0.60, 0, 0.20), pel=(76, -4, -10), chest=(70, -6, -18), veu=0.4)
    rech = _mixp(cham, st, 0.25); rech.update(foot_l=V(0.06, 0.04, 0.66), knee_l=V(0.3, 0, 1), toe_l=V(0.3, 0, -0.9), vsw=-0.4)
    land = stance(hip=V(-0.02, 0, 0.88), foot_l=V(-0.26, 0.14, 0.12), toe_l=V(0.55, 0.45, -0.70), veu=0.1, vsw=0.4)
    return build("kick_round", [(1, st, "io"), (5, coil, "io"), (7, cham, "o"), (9, turn, "l"), (11, whip, "l"),
                                (13, ext, "oo"), (15, hold, "l"), (17, thru, "io"), (21, rech, "io"), (25, land, "io"),
                                (30, dict(st, vsw=-0.15), "io")])


