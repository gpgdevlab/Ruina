

# ============================================================ v3: pesos da saia (frente/lados seguem a coxa do mesmo lado)
def reweight_saia():
    """A frente e os lados da saia tinham 51% na bacia e só 9% em cada coxa: no chute a perna saía do meio do pano.
    Agora cada metade (esquerda/direita) segue a coxa do seu lado, cada vez mais quanto mais perto da barra, com uma
    costura suave no meio. As costas continuam nas abas (aba_c/l/r), que têm mola e acompanham a coxa."""
    import numpy as np
    o = bpy.data.objects["saia"]
    if o.get("v3_pesos"): return
    M = o.matrix_world
    G = {g.name: g for g in o.vertex_groups}
    for nm in ("thigh_l", "thigh_r", "pelvis"):
        if nm not in G: G[nm] = o.vertex_groups.new(name=nm)
    gi = {g.index: g.name for g in o.vertex_groups}
    for v in o.data.vertices:
        co = M @ v.co
        old = {gi[g.group]: g.weight for g in v.groups}
        tot = sum(old.values()) or 1.0
        old = {k: w / tot for k, w in old.items()}
        # quanto da coxa: 0 na cintura (z 0,86) até 0,80 na barra (z 0,46)
        t = min(1.0, max(0.0, (0.86 - co.z) / 0.40))
        t = t * t * (3 - 2 * t) * 0.80
        # frente/lados (y < 0,04); costas ficam como estavam
        fr = min(1.0, max(0.0, (0.06 - co.y) / 0.08))
        if fr <= 0: continue
        sl = min(1.0, max(0.0, (co.x + 0.05) / 0.10))          # 0 = lado direito, 1 = lado esquerdo
        sl = sl * sl * (3 - 2 * sl)
        new = {k: w * (1 - t) for k, w in old.items() if not k.startswith("thigh_")}
        rest = sum(new.values())
        if rest < 1e-6: new = {"pelvis": 1 - t}
        new["thigh_l"] = new.get("thigh_l", 0) + t * sl
        new["thigh_r"] = new.get("thigh_r", 0) + t * (1 - sl)
        s2 = sum(new.values())
        new = {k: w / s2 for k, w in new.items()}
        mix = {k: fr * new.get(k, 0) + (1 - fr) * old.get(k, 0) for k in set(new) | set(old)}
        for k, w in mix.items():
            if k in G:
                if w > 1e-4: G[k].add([v.index], w, "REPLACE")
                else: G[k].remove([v.index])
    o["v3_pesos"] = 1


reweight_saia()


# ============================================================ poses-base v3 (perfil; giro efetivo: 0 = de lado, >0 abre o peito)
# Guarda única: a mesma em todas as ações que saem dela e voltam a ela.
def stance(**kw):
    """guarda de perfil: perna direita (perto da câmera) à frente, calcanhar de trás erguido, punho esquerdo no queixo,
    mão de vidro à frente na altura do peito (pronta para disparar). Peito só um pouco aberto (14 graus)."""
    P = dict(hip=V(0.0, 0.0, 0.90), pel=(10, 5, 0), chest=(14, 8, -2), head=(6, -4, 0),
             hand_l=V(0.24, 0.10, 1.40), elb_l=V(-0.3, 0.4, -1), hand_r=V(0.38, -0.12, 1.24), elb_r=V(-0.4, -0.35, -1),
             foot_l=V(-0.28, 0.15, 0.10), knee_l=V(1, 0.15, 0), toe_l=V(0.62, 0.15, -0.78),
             foot_r=V(0.22, -0.15, 0.08), knee_r=V(1, -0.15, 0), toe_r=V(0.80, -0.12, -0.60),
             grip_l="fist", grip_r="claw", clav_l=(0, 0, 0), clav_r=(0, 0, 0), wrist_r=(0, 20, 0), wrist_l=(0, 0, 0),
             ext_l=0.997, ext_r=0.997, lext_l=0.997, lext_r=0.997,
             frasco=0.0, brilho=0.0, aba=0.0)
    P.update(kw); return P


def crouch_pose(**kw):
    P = stance(hip=V(-0.04, 0.0, 0.52), pel=(10, 20, 0), chest=(14, 26, -2), head=(6, -8, 0),
               hand_l=V(0.30, 0.10, 1.02), elb_l=V(-0.2, 0.4, -1), hand_r=V(0.42, -0.12, 0.90), elb_r=V(-0.3, -0.35, -1),
               foot_l=V(-0.26, 0.17, 0.10), knee_l=V(1, 0.25, 0.4), toe_l=V(0.6, 0.15, -0.8),
               foot_r=V(0.24, -0.17, 0.08), knee_r=V(1, -0.2, 0.3), toe_r=V(0.88, -0.1, -0.47))
    P.update(kw); return P


def air_pose(**kw):
    """no alto do pulo: corpo compacto, joelhos no peito, mãos em guarda."""
    P = stance(hip=V(0.0, 0.0, 1.02), pel=(10, 16, 0), chest=(12, 20, -2), head=(6, -10, 0),
               hand_l=V(0.28, 0.12, 1.30), elb_l=V(-0.2, 0.4, -1), hand_r=V(0.36, -0.12, 1.18), elb_r=V(-0.3, -0.35, -1),
               foot_l=V(-0.08, 0.14, 0.60), knee_l=V(1, 0.1, 0.6), toe_l=V(0.2, 0.1, -0.98),
               foot_r=V(0.08, -0.14, 0.56), knee_r=V(1, -0.1, 0.6), toe_r=V(0.25, -0.1, -0.97))
    P.update(kw); return P


def lying_pose(**kw):
    P = stance(hip=V(-0.05, 0.0, 0.17), pel=(0, -86, 0, 10), chest=(0, -88, 0, 12), head=(0, -72, 0, 16),
               hand_l=V(-0.36, 0.40, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.20, -0.44, 0.10), elb_r=V(0, -0.6, -0.4),
               foot_l=V(0.82, 0.14, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.2, 0.9),
               foot_r=V(0.72, -0.20, 0.16), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
               grip_l="claw", grip_r="claw")
    P.update(kw); return P


def shift(P, df, hip_only=False, hip_f=None):
    P = dict(P)
    if hip_f is not None:
        h = P["hip"] / SCL; P["hip"] = V(hip_f, h.x, h.z)
    for k in (("hip",) if hip_only else ("hip", "hand_l", "hand_r", "foot_l", "foot_r")):
        P[k] = P[k] + V(df, 0, 0)
    return P


def mixp(A, B, t):
    """pose intermediária entre duas especificações completas (t=0 -> A, t=1 -> B)."""
    return {k: lerp_val(A[k], B.get(k, A[k]), t) for k in A}


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


G = stance()
C = crouch_pose()
A = air_pose()


# ============================================================ andar / parado
@act
def idle():
    """quica leve nas pontas dos pés (duas vezes por ciclo); mãos acompanham com atraso; guarda fixa."""
    N = 20
    def bounce(f, P):
        t = (f - 1) / N
        b = math.sin(2 * math.pi * 2 * t) ** 2
        lag = math.sin(2 * math.pi * 2 * (t - 0.06)) ** 2
        P = dict(P)
        P["hip"] = P["hip"] + V(0.0, 0, -0.040 * b)
        c = list(P["chest"]); c[1] += 2.5 * b; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0.0, 0, -0.030 * lag)
        P["hand_r"] = P["hand_r"] + V(0.012 * math.sin(2 * math.pi * t), 0, -0.026 * lag)
        P["toe_l"] = V(0.62 + 0.10 * b, 0.15, -0.78 + 0.18 * b)
        P["aba"] = 0.05 * math.sin(2 * math.pi * 2 * (t - 0.1))
        return P
    return build("idle", [(1, G, "l"), (N + 1, G, "l")], loop=True, offset=bounce)


def step_cycle(name, sign):
    """6 tempos por passo, guarda mantida, corpo de perfil: o pé que avança sobe pouco (passo curto e leve)."""
    N = 16; S = 0.20
    fl0 = G["foot_l"] / SCL; fr0 = G["foot_r"] / SCL
    def cyc(f, P):
        t = ((f - 1) % N) / N
        P = dict(P)
        for foot, f0, ph in (("foot_r", fr0, 0.0), ("foot_l", fl0, 0.5)):
            u = (t - ph + 0.25) % 1.0            # começa no meio do apoio: q0 = guarda
            if u < 0.5:
                w = u / 0.5; e = w * w * (3 - 2 * w)
                df = sign * S * (e - 0.5); dz = 0.075 * math.sin(math.pi * w)
            else:
                w = (u - 0.5) / 0.5
                df = sign * S * (0.5 - w); dz = 0.0
            P[foot] = V(-f0.y + df, f0.x, f0.z + dz)
            if dz > 0.01: P["toe_" + foot[-1]] = V(0.5, 0.1 if foot[-1] == "l" else -0.1, -0.86)
        hop = abs(math.sin(2 * math.pi * 2 * t))
        P["hip"] = P["hip"] + V(0.010 * sign * math.sin(2 * math.pi * 2 * t), 0, -0.020 * (1 - hop))
        c = list(P["chest"]); c[1] += 3 * sign; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.015 * math.sin(2 * math.pi * 2 * t + 1))
        P["hand_r"] = P["hand_r"] + V(0, 0, 0.015 * math.sin(2 * math.pi * 2 * t + 1.5))
        P["aba"] = (0.18 if sign > 0 else -0.08) + 0.06 * math.sin(2 * math.pi * 2 * t)
        return P
    return build(name, [(1, G, "l"), (N + 1, G, "l")], loop=True, offset=cyc)


@act
def walk_fwd():
    return step_cycle("walk_fwd", +1)


@act
def walk_back():
    return step_cycle("walk_back", -1)


# ============================================================ socos
@act
def jab():
    """jab da mão de vidro (a da frente): antecipação de 1 tempo (a mão recua um palmo), braço TODO esticado na
    altura do ombro com o ombro e o peito fechando para dentro do golpe, segura 2 tempos (o especial usa o q4),
    volta para a guarda."""
    prep = stance(hip=V(-0.01, 0, 0.895), chest=(18, 9, -2), hand_r=V(0.30, -0.12, 1.30), elb_r=V(-0.6, -0.3, -0.7),
                  grip_r="fist", wrist_r=(0, 8, 0))
    hit = stance(hip=V(0.14, 0, 0.86), pel=(4, 12, 0), chest=(-4, 22, -2), head=(2, 10, 0),
                 hand_r=V(1.25, -0.06, 1.42), elb_r=V(-0.3, -0.2, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -40),
                 clav_r=(-10, 0, 0), hand_l=V(0.24, 0.08, 1.43),
                 foot_r=V(0.32, -0.15, 0.08), foot_l=V(-0.25, 0.15, 0.11), toe_l=V(0.42, 0.15, -0.9), knee_l=V(1, 0.1, 0.1))
    snap = dict(hit, hand_r=V(1.28, -0.06, 1.42))
    back = mixp(hit, G, 0.55); back["ext_r"] = 0.997; back["grip_r"] = "fist"
    return build("jab", [(1, G, "io"), (3, prep, "io"), (5, hit, "oo"), (7, snap, "l"), (9, hit, "l"),
                         (11, back, "io"), (13, G, "io")])


@act
def cross():
    """direto da mão de trás (luva): antecipação de 2 tempos (bacia recua, punho armado na bochecha, peito fecha),
    passo largo do pé da frente, a bacia e o ombro entram, o braço estica inteiro na altura do ombro; o giro do peito
    fica limitado (24 graus) para os ombros não virarem de frente; a mão de vidro volta ao queixo."""
    load = stance(hip=V(-0.06, 0, 0.885), pel=(4, 5, 0), chest=(4, 6, -3), head=(4, -2, 0),
                  hand_l=V(0.12, 0.13, 1.42), elb_l=V(-0.6, 0.4, -0.7), hand_r=V(0.36, -0.12, 1.30), grip_r="fist")
    hit = stance(hip=V(0.17, 0, 0.85), pel=(16, 8, 0), chest=(24, 12, 0), head=(12, -2, 0),
                 hand_l=V(1.45, 0.02, 1.36), elb_l=V(-0.3, 0.3, -1), ext_l=0.999, clav_l=(14, 0, 0), wrist_l=(0, 0, 30),
                 hand_r=V(0.30, -0.10, 1.40), elb_r=V(-0.4, -0.3, -1), grip_r="fist", wrist_r=(0, 0, 0),
                 foot_r=V(0.36, -0.15, 0.08), foot_l=V(-0.20, 0.14, 0.12), toe_l=V(0.35, 0.1, -0.93), knee_l=V(1, 0.05, 0.1),
                 aba=0.15)
    mid = mixp(load, hit, 0.5); mid.update(hand_l=V(0.62, 0.06, 1.40), elb_l=V(-0.5, 0.3, -0.8), ext_l=0.80)
    r1 = mixp(hit, load, 0.40); r1["ext_l"] = 0.997
    r2 = mixp(G, r1, 0.40)
    return build("cross", [(1, G, "io"), (3, mixp(G, load, 0.5), "io"), (6, load, "io"), (8, mid, "l"), (10, hit, "oo"),
                           (12, hit, "l"), (15, r1, "io"), (18, r2, "io"), (21, G, "io")])


# ============================================================ chutes (perna esquerda, a de trás; pé direito fixo)
@act
def kick_front():
    """chute frontal médio: bacia passa por cima do pé da frente em rampa, joelho recolhe na frente do corpo, a perna
    estica inteira na altura do quadril (sola para a frente), o tronco inclina para trás; o pé de apoio não sai do
    lugar; recolhe o joelho e pousa atrás."""
    shift_ = stance(hip=V(0.05, 0, 0.91), pel=(10, 3, 0), chest=(12, 4, -2),
                    foot_l=V(-0.26, 0.15, 0.13), toe_l=V(0.40, 0.15, -0.90), knee_l=V(1, 0.15, 0.2),
                    hand_r=V(0.34, -0.13, 1.30), grip_r="fist")
    ch = stance(hip=V(0.10, 0, 0.93), pel=(10, -4, 0), chest=(10, -6, -2), head=(6, -6, 0),
                foot_l=V(0.12, 0.08, 0.56), knee_l=V(1, 0.0, 0.7), toe_l=V(0.5, 0, -0.85),
                hand_l=V(0.15, 0.13, 1.33), hand_r=V(0.32, -0.14, 1.32), grip_r="fist")
    ext = dict(ch, hip=V(0.17, 0, 0.94), pel=(10, -24, 0), chest=(8, -34, -2), head=(6, -8, 0),
               foot_l=V(1.10, 0.06, 1.02), knee_l=V(0.3, 0, 1), toe_l=V(0.45, 0, 0.89), lext_l=0.999,
               hand_l=V(0.03, 0.16, 1.23), elb_l=V(0.1, 0.4, -1), hand_r=V(0.28, -0.14, 1.42), aba=0.3)
    opening = mixp(ch, ext, 0.5); opening.update(foot_l=V(0.60, 0.07, 0.86), knee_l=V(0.8, 0.0, 0.8), toe_l=V(0.5, 0, 0.2),
                                                  lext_l=0.997)
    land = stance(hip=V(0.03, 0, 0.895), foot_l=V(-0.24, 0.15, 0.12), toe_l=V(0.5, 0.15, -0.85), aba=0.1)
    return build("kick_front", [(1, G, "io"), (3, shift_, "io"), (5, ch, "o"), (7, ext, "oo"), (9, dict(ext, foot_l=V(1.13, 0.06, 0.97)), "l"),
                                (12, dict(ext, foot_l=V(1.12, 0.06, 0.96)), "l"), (14, opening, "io"),
                                (15, dict(ch, hip=V(0.12, 0, 0.93)), "io"), (18, dict(land, hip=V(0.09, 0, 0.90)), "io"), (21, G, "io")])


@act
def kick_round():
    """chute alto (forte): antecipação maior (agacha e recolhe), a bacia vai em rampa até ficar sobre o pé de apoio,
    o joelho sobe na frente do corpo, a perna estica inteira na altura da cabeça, NO PLANO da tela; o tronco tomba
    para trás (lado oposto), o braço esquerdo vai para baixo e para trás equilibrando e o direito guarda o rosto."""
    coil = stance(hip=V(0.09, 0, 0.86), pel=(10, 9, 0), chest=(16, 13, -2), head=(6, -2, 0),
                  hand_l=V(0.22, 0.12, 1.34), hand_r=V(0.32, -0.14, 1.26), grip_r="fist")
    ch = stance(hip=V(0.13, 0, 0.93), pel=(12, -6, 0), chest=(10, -10, -3), head=(6, -6, 0),
                foot_l=V(0.12, 0.10, 0.80), knee_l=V(1, 0.0, 0.9), toe_l=V(0.4, 0, -0.9),
                toe_r=V(0.75, -0.30, -0.58),
                hand_l=V(0.16, 0.15, 1.32), hand_r=V(0.30, -0.15, 1.40), grip_r="fist", aba=0.15)
    whip = dict(ch, hip=V(0.14, 0, 0.945), pel=(14, -18, 2), chest=(8, -22, 3), head=(6, -4, 0),
                foot_l=V(0.70, 0.08, 1.30), knee_l=V(0.6, 0, 1), toe_l=V(0.8, 0, 0.5), lext_l=0.997,
                hand_l=V(0.04, 0.18, 1.24), elb_l=V(0.0, 0.4, -1))
    ext = dict(whip, hip=V(0.15, 0, 0.95), pel=(16, -26, 4), chest=(8, -32, 5), head=(6, -8, 0),
               foot_l=V(1.00, 0.06, 1.62), knee_l=V(-0.2, 0, 1), toe_l=V(0.7, 0, 0.7), lext_l=0.999,
               hand_l=V(-0.08, 0.20, 1.14), elb_l=V(0.2, 0.4, -1), hand_r=V(0.28, -0.16, 1.44), aba=0.35)
    hold = dict(ext, foot_l=V(1.02, 0.06, 1.64))
    fol = dict(ext, foot_l=V(0.74, 0.07, 1.36), knee_l=V(0.6, 0, 1), lext_l=0.997, pel=(14, -18, 2), chest=(8, -22, 3),
               hand_l=V(-0.06, 0.19, 1.16))
    rech = dict(ch, hip=V(0.13, 0, 0.92), hand_l=V(0.12, 0.14, 1.30))
    land = stance(hip=V(0.07, 0, 0.88), foot_l=V(-0.25, 0.15, 0.12), toe_l=V(0.5, 0.15, -0.85), aba=0.15)
    return build("kick_round", [(1, G, "io"), (4, coil, "io"), (7, mixp(coil, ch, 0.6), "o"), (9, ch, "o"), (11, whip, "l"),
                                (13, ext, "oo"), (15, hold, "l"), (17, hold, "l"), (19, fol, "io"), (22, rech, "io"),
                                (25, land, "io"), (28, G, "io")])


# ============================================================ reações
def HIT_HI():
    return stance(hip=V(-0.07, 0, 0.865), pel=(8, -6, 0), chest=(14, -22, -4), head=(10, -40, 0),
                  hand_l=V(0.14, 0.20, 1.47), elb_l=V(-0.6, 0.4, -0.5), hand_r=V(0.28, -0.15, 1.34), elb_r=V(-0.6, -0.3, -0.6),
                  grip_r="claw", grip_l="claw", foot_l=V(-0.30, 0.15, 0.10), aba=-0.2)


@act
def hit_high():
    """golpe no rosto: cabeça e tronco vão para trás, dobra na cintura, mãos abertas; volta em 2 tempos."""
    hit = HIT_HI()
    reb = dict(hit, hip=V(-0.05, 0, 0.88), chest=(14, -14, -3), head=(8, -22, 0), hand_r=V(0.32, -0.14, 1.30))
    return build("hit_high", [(1, G, "o"), (3, hit, "oo"), (6, hit, "l"), (9, reb, "io"), (13, G, "io")])


@act
def hit_low():
    """golpe na barriga: dobra para a frente na cintura, quadril vai para trás, mãos fechando na frente da barriga."""
    hit = stance(hip=V(-0.13, 0, 0.84), pel=(8, 24, 0), chest=(12, 42, 0), head=(6, 22, 0),
                 hand_l=V(0.27, 0.10, 1.25), elb_l=V(-0.5, 0.4, -0.6), hand_r=V(0.40, -0.12, 1.10), elb_r=V(-0.5, -0.3, -0.6),
                 grip_r="claw", foot_l=V(-0.30, 0.15, 0.10), aba=0.2)
    reb = dict(hit, hip=V(-0.09, 0, 0.86), chest=(12, 30, 0), head=(6, 10, 0))
    return build("hit_low", [(1, G, "o"), (3, hit, "oo"), (6, hit, "l"), (9, reb, "io"), (13, G, "io")])


@act
def block():
    """antebraços empilhados na frente do rosto (luva na testa, vidro no queixo), cabeça baixa atrás deles, corpo recuado.
    O q1 já é a pose cheia (o Espelho do Braço segura este quadro)."""
    blk = stance(hip=V(-0.08, 0, 0.85), pel=(8, 2, 0), chest=(10, 6, -2), head=(4, 18, 0),
                 hand_r=V(0.38, -0.08, 1.40), elb_r=V(0.8, -0.2, -1), grip_r="fist", wrist_r=(0, 0, 0),
                 hand_l=V(0.34, 0.02, 1.50), elb_l=V(0.8, 0.2, -1), foot_l=V(-0.30, 0.15, 0.10))
    return build("block", [(1, G, "io"), (3, blk, "o"), (6, blk, "l")])


# ============================================================ agachados
@act
def crouch():
    def breath(f, P):
        s = math.sin(2 * math.pi * (f - 1) / 16)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.010 * s)
        c = list(P["chest"]); c[1] += 2.0 * s; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.012 * s); P["hand_r"] = P["hand_r"] + V(0, 0, 0.010 * s)
        return P
    return build("crouch", [(1, C, "l"), (17, C, "l")], loop=True, offset=breath)


@act
def crouch_down():
    """desce em 4 tempos (rampa: a bacia nunca salta mais de ~8 px por desenho)."""
    return build("crouch_down", [(1, G, "io"), (3, mixp(G, C, 0.30), "l"), (5, mixp(G, C, 0.70), "l"), (7, C, "io")])


@act
def crouch_block():
    blk = crouch_pose(hip=V(-0.09, 0, 0.49), pel=(8, 14, 0), chest=(10, 14, -2), head=(4, 18, 0),
                      hand_r=V(0.40, -0.08, 1.06), elb_r=V(0.8, -0.2, -1), grip_r="fist", wrist_r=(0, 0, 0),
                      hand_l=V(0.36, 0.02, 1.14), elb_l=V(0.8, 0.2, -1))
    return build("crouch_block", [(1, C, "io"), (3, blk, "o"), (6, blk, "l")])


@act
def crouch_punch():
    """soco agachado curto com a mão de vidro (a da frente): recua um palmo e estica inteira na altura do ombro."""
    ant = crouch_pose(hip=V(-0.06, 0, 0.51), chest=(18, 25, -2), hand_r=V(0.32, -0.12, 0.98), elb_r=V(-0.6, -0.3, -0.7),
                      grip_r="fist", wrist_r=(0, 8, 0))
    hit = crouch_pose(hip=V(0.05, 0, 0.51), pel=(6, 20, 0), chest=(-2, 22, -2), head=(2, -6, 0),
                      hand_r=V(1.15, -0.06, 0.98), elb_r=V(-0.3, -0.2, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -40),
                      clav_r=(-10, 0, 0), hand_l=V(0.26, 0.10, 1.08))
    back = mixp(hit, C, 0.5); back["ext_r"] = 0.997
    return build("crouch_punch", [(1, C, "io"), (3, ant, "io"), (5, hit, "oo"), (8, hit, "l"), (10, back, "io"), (13, C, "io")])


@act
def crouch_kick():
    """rasteira: a bacia desce em rampa, o tronco inclina sobre a perna de apoio, as mãos ficam em guarda baixa e a perna
    esquerda varre longa e HORIZONTAL rente ao chão, com a ponta do pé para cima."""
    ant = crouch_pose(hip=V(-0.05, 0, 0.45), pel=(12, 24, 0), chest=(14, 32, 0), head=(6, -12, 0),
                      hand_l=V(0.28, 0.12, 0.94), hand_r=V(0.40, -0.12, 0.82), foot_l=V(-0.22, 0.17, 0.12))
    sweep = dict(ant, hip=V(0.03, 0.0, 0.30), pel=(14, 30, -3), chest=(14, 38, 0), head=(6, -18, 0),
                 foot_r=V(0.14, -0.20, 0.08), knee_r=V(1, -0.3, 0.7), toe_r=V(0.88, -0.1, -0.47),
                 hand_l=V(0.26, 0.14, 0.80), hand_r=V(0.42, -0.12, 0.68), knee_l=V(0.2, 0, 1))
    early = dict(sweep, hip=V(0.00, 0, 0.37), foot_l=V(0.30, 0.14, 0.12), knee_l=V(0.6, 0.1, 1), toe_l=V(0.7, 0.2, -0.3),
                 hand_l=V(0.27, 0.13, 0.87), hand_r=V(0.41, -0.12, 0.75))
    full = dict(sweep, foot_l=V(1.25, 0.08, 0.10), toe_l=V(0.95, 0.0, 0.25), lext_l=0.999, aba=0.3)
    ret = dict(sweep, foot_l=V(0.50, 0.12, 0.10), knee_l=V(0.6, 0.1, 1), hip=V(0.00, 0, 0.38),
               hand_l=V(0.28, 0.12, 0.88), hand_r=V(0.41, -0.12, 0.78))
    return build("crouch_kick", [(1, C, "io"), (3, ant, "io"), (5, early, "l"), (7, full, "oo"), (9, dict(full, foot_l=V(1.28, 0.08, 0.10)), "l"),
                                 (12, full, "l"), (15, ret, "io"), (19, C, "io")])


# ============================================================ pulo e ar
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
    return build("jump", [(1, G, "io"), (3, sq, "io"), (5, take, "l"), (11, top, "l"), (19, top, "l"),
                          (23, fall, "io"), (27, land, "io")], props={"chao": "livre"})


@act
def jump_kick():
    """voadora: do corpo encolhido, o joelho vem na frente e a perna esquerda estica inteira em diagonal para baixo;
    a direita fica encolhida, o tronco inclina para trás, o braço de trás equilibra."""
    ch = air_pose(pel=(12, 6, 0), chest=(12, 2, -2), head=(6, -8, 0),
                  foot_l=V(0.16, 0.10, 0.66), knee_l=V(1, 0, 0.6), toe_l=V(0.6, 0.1, -0.7),
                  hand_l=V(0.14, 0.16, 1.32), hand_r=V(0.32, -0.14, 1.30), grip_r="fist")
    ext = air_pose(pel=(12, -24, 0), chest=(10, -30, -2), head=(6, -10, 0),
                   foot_l=V(1.05, 0.06, 0.72), knee_l=V(0.2, 0, 1), toe_l=V(0.75, 0.0, 0.2), lext_l=0.999,
                   foot_r=V(0.06, -0.14, 0.80), knee_r=V(1, -0.1, 0.9), toe_r=V(0.3, -0.1, -0.95),
                   hand_l=V(-0.08, 0.18, 1.38), elb_l=V(0.3, 0.4, -1), grip_l="open",
                   hand_r=V(0.22, -0.12, 1.38), grip_r="fist", aba=0.5)
    return build("jump_kick", [(1, A, "io"), (3, ch, "io"), (5, mixp(ch, ext, 0.55), "o"),
                               (7, ext, "oo"), (15, ext, "l")], props={"chao": "livre"})


@act
def jump_punch():
    """soco no ar com a mão de vidro esticada em diagonal para baixo, corpo compacto, pernas encolhidas."""
    ant = air_pose(chest=(18, 18, -2), hand_r=V(0.28, -0.12, 1.26), elb_r=V(-0.6, -0.3, -0.7), grip_r="fist")
    hit = air_pose(pel=(6, 20, 0), chest=(-2, 28, -2), head=(2, -4, 0),
                   hand_r=V(1.00, -0.06, 0.96), elb_r=V(-0.3, -0.2, -1), ext_r=0.999, grip_r="fist", wrist_r=(0, 0, -30),
                   clav_r=(-10, 0, 0), hand_l=V(0.24, 0.12, 1.28),
                   foot_l=V(-0.12, 0.14, 0.70), foot_r=V(0.04, -0.14, 0.66), aba=0.3)
    return build("jump_punch", [(1, A, "io"), (3, ant, "io"), (5, hit, "oo"), (11, hit, "l")], props={"chao": "livre"})


# ============================================================ especial (Amostra Viva / Catalisador)
SPECIAL_LANCAR_FRAME = 21          # frame (30 fps) em que o frasco deixa a mão (mesmo lugar de antes: quadro 10)
@act
def special():
    """DISPARO DO BRAÇO DE VIDRO: puxa o frasco da bandoleira, encaixa no braço, o braço de vidro estende devagar
    para a frente na altura do ombro com a luva firmando o pulso; recua um palmo e dá o tranco: a mão fecha e o frasco
    sai (quadro 'lancar'); o coice joga o braço um pouco para cima e ela volta à guarda."""
    grab = stance(hand_r=V(0.10, -0.06, 1.22), elb_r=V(-0.6, -0.3, -0.5), grip_r="claw", wrist_r=(0, 0, 0),
                  chest=(18, 12, -2), head=(6, 8, 0))
    pull = stance(hand_r=V(0.30, -0.12, 1.34), elb_r=V(-0.6, -0.3, -0.6), grip_r="fist", wrist_r=(0, -10, 0),
                  frasco=1.6, head=(6, 4, 0))
    aim1 = stance(hip=V(0.02, 0, 0.885), pel=(6, 6, 0), chest=(0, 8, -2), head=(2, -2, 0),
                  hand_r=V(0.66, -0.08, 1.42), elb_r=V(-0.5, -0.2, -0.8), ext_r=0.9, grip_r="fist", wrist_r=(0, -15, 0),
                  hand_l=V(0.40, -0.02, 1.36), elb_l=V(-0.4, 0.3, -1), grip_l="open", frasco=1.6,
                  foot_r=V(0.26, -0.15, 0.08))
    aim2 = dict(aim1, hip=V(0.04, 0, 0.88), hand_r=V(1.20, -0.06, 1.46), ext_r=0.985, hand_l=V(0.50, -0.04, 1.40),
                chest=(-4, 9, -2))
    cock = dict(aim2, hip=V(0.01, 0, 0.88), hand_r=V(0.78, -0.07, 1.44), ext_r=0.93, hand_l=V(0.40, -0.03, 1.38),
                chest=(2, 7, -2))
    rel = dict(aim2, hip=V(0.08, 0, 0.875), hand_r=V(1.40, -0.06, 1.48), ext_r=0.999, grip_r="open", wrist_r=(0, -25, 0),
               hand_l=V(0.30, 0.06, 1.36), grip_l="fist", chest=(-6, 10, -2), aba=0.2)
    kick = dict(rel, hip=V(0.03, 0, 0.88), hand_r=V(1.10, -0.06, 1.74), ext_r=0.97, chest=(-2, 2, -2), head=(2, -8, 0),
                frasco=0.0)
    keys = [(1, G, "io"), (4, grab, "io"), (8, pull, "o"), (12, aim1, "io"), (17, aim2, "io"), (19, cock, "io"),
            (SPECIAL_LANCAR_FRAME, rel, "oo"), (SPECIAL_LANCAR_FRAME + 1, dict(rel, frasco=0.0), "l"), (24, kick, "o"),
            (29, mixp(kick, G, 0.55), "io"), (35, G, "io")]
    return build("special", keys, props={"evento": {"lancar": (SPECIAL_LANCAR_FRAME - 1) // 2}})


# ============================================================ queda e levantar
@act
def knockdown():
    """começa na pose do golpe no rosto, o corpo sai em arco para trás (pernas sobem), bate deitada, quica e fica.
    Tudo em rampa de 2 em 2 quadros (nada salta mais de ~10 px por desenho)."""
    hit = HIT_HI()
    hit2 = dict(hit, hip=V(-0.13, 0, 0.84), chest=(12, -40, -2), head=(8, -50, 0), hand_r=V(0.22, -0.22, 1.36))
    arc1 = dict(hit, hip=V(-0.18, 0, 0.64), pel=(6, -30, 0, 4), chest=(8, -50, 0, 6), head=(6, -46, 0, 6),
                foot_r=V(0.24, -0.16, 0.16), knee_r=V(1, -0.1, 0.6), foot_l=V(-0.10, 0.14, 0.12),
                hand_l=V(-0.02, 0.26, 1.20), hand_r=V(0.06, -0.30, 1.12), aba=-0.4)
    arc2 = dict(arc1, hip=V(-0.22, 0, 0.50), pel=(4, -54, 0, 6), chest=(4, -66, 0, 8), head=(4, -58, 0, 10),
                foot_r=V(0.30, -0.18, 0.36), foot_l=V(0.12, 0.14, 0.26), knee_r=V(0.6, -0.1, 1), knee_l=V(0.6, 0.1, 1),
                toe_l=V(0.6, 0.1, 0.6), toe_r=V(0.6, -0.1, 0.6),
                hand_l=V(-0.20, 0.32, 0.98), hand_r=V(-0.12, -0.36, 0.94))
    arc3 = dict(arc2, hip=V(-0.16, 0, 0.38), pel=(2, -72, 0, 8), chest=(2, -80, 0, 10), head=(2, -66, 0, 12),
                foot_r=V(0.46, -0.20, 0.52), foot_l=V(0.40, 0.15, 0.44),
                hand_l=V(-0.28, 0.36, 0.78), hand_r=V(-0.18, -0.40, 0.74))
    slam = lying_pose(hip=V(-0.07, 0, 0.18), foot_l=V(0.62, 0.15, 0.42), foot_r=V(0.58, -0.20, 0.52),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -62, 0, 16),
                      hand_l=V(-0.34, 0.40, 0.50), hand_r=V(-0.22, -0.44, 0.48))
    bounce = lying_pose(hip=V(-0.05, 0, 0.22), pel=(0, -80, 0, 10), chest=(0, -78, 0, 12), head=(0, -58, 0, 14),
                        foot_l=V(0.74, 0.14, 0.24), foot_r=V(0.66, -0.20, 0.32), hand_l=V(-0.38, 0.40, 0.30), hand_r=V(-0.22, -0.44, 0.30))
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    return build("knockdown", [(1, hit, "l"), (3, hit2, "l"), (7, arc1, "l"), (13, arc2, "l"),
                               (17, arc3, "l"), (21, slam, "o"), (24, bounce, "io"), (27, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta: senta apoiando as mãos, recolhe as pernas, fica de cócoras e sobe para a guarda (rampas de 3 em 3)."""
    lie = lying_pose(hip=V(-0.06, 0, 0.17))
    sit = lying_pose(hip=V(-0.10, 0, 0.22), pel=(4, -40, 0, 4), chest=(6, -20, 0, 4), head=(4, -4, 0, 2),
                     hand_l=V(-0.36, 0.30, 0.10), hand_r=V(-0.30, -0.34, 0.10), elb_l=V(1, 0.4, 0.3), elb_r=V(1, -0.4, 0.3),
                     foot_l=V(0.40, 0.15, 0.10), foot_r=V(0.34, -0.20, 0.12), knee_l=V(0.4, 0.1, 1), knee_r=V(0.4, -0.1, 1),
                     toe_l=V(0.6, 0.1, 0.6), toe_r=V(0.6, -0.1, 0.6), grip_l="open", grip_r="open")
    tuck = dict(sit, hip=V(-0.12, 0, 0.30), pel=(6, -10, 0, 0), chest=(8, 20, 0, 0), head=(6, -6, 0, 0),
                foot_l=V(-0.10, 0.17, 0.10), foot_r=V(0.10, -0.18, 0.08), knee_l=V(1, 0.2, 0.6), knee_r=V(1, -0.2, 0.6),
                toe_l=V(0.6, 0.15, -0.8), toe_r=V(0.8, -0.1, -0.6),
                hand_l=V(0.00, 0.30, 0.28), hand_r=V(0.12, -0.28, 0.30))
    squat = crouch_pose(hip=V(-0.08, 0, 0.50), foot_l=V(-0.24, 0.17, 0.10), foot_r=V(0.18, -0.17, 0.08),
                        hand_l=V(0.18, 0.12, 0.72), hand_r=V(0.30, -0.12, 0.62))
    dx = -0.04
    sit, tuck, squat = shift(sit, 0.0, hip_only=True), shift(tuck, dx * 0.5), shift(squat, dx)
    rise = shift(stance(hip=V(0.0, 0, 0.76), chest=(14, 16, -2), hand_l=V(0.24, 0.10, 1.18), hand_r=V(0.36, -0.12, 1.04)), dx)
    keys = [(1, lie, "l"), (6, sit, "l"), (12, tuck, "l"), (18, squat, "l"), (24, rise, "l"), (27, shift(G, dx), "l"),
            (28, shift(G, dx), "l")]
    return build("getup", keys, aba0=ABA_END.get("knockdown"))


# ============================================================ vitória / entrada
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
    return build("intro", [(1, rel, "l"), (7, gog, "l"), (9, gog2, "io"), (15, shk_u, "l"), (17, shk_d, "io"),
                           (19, shk_u, "io"), (21, shk_d, "io"), (24, stow, "io"), (25, dict(stow, frasco=0.0), "l"),
                           (28, step, "io"), (32, G, "io")])


@act
def _retrato():
    P = stance(hand_r=V(0.30, -0.08, 1.50), elb_r=V(-0.4, -0.4, -1), grip_r="fist", wrist_r=(0, -20, 0), frasco=1.6,
               hand_l=V(0.22, 0.20, 1.16), head=(6, 4, 0), chest=(16, 8, -2))
    return build("_retrato", [(1, P, "l"), (3, P, "l")])
