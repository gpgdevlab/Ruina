
# ============================================================ (v3) TERCEIRA PASSADA — poses refeitas do zero
# Lógica do movimento estudada nas folhas de referência (só a lógica: contagem de desenhos, antecipação, extensão,
# peso e leitura de perfil). Regras desta passada:
#  - guarda única (GUARD) no primeiro e no último desenho de toda ação que parte da guarda;
#  - escala 1,0 sempre (sem smear); membro que golpeia fica do lado da câmera ou passa à frente do corpo;
#  - giro do tronco limitado: peito entre 0 e 42 graus de abertura (nunca de frente nem de costas);
#  - chutes com a perna da FRENTE (perto da câmera), pé de apoio parado, bacia em rampa;
#  - o cajado fica sempre do mesmo lado da cabeça durante o golpe (nada de trocar de lado);
#  - véu com atraso automático (segue a velocidade da bacia).
YAW_MAX = 42.0


def build(name, keys, nframes=None, loop=False, offset=None, props=None, lag=True):
    if name in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[name])
    keys = expand(keys)
    act = bpy.data.actions.new(name); act.use_fake_user = True
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    _prev.clear()
    last = nframes or keys[-1][0]
    if loop: last = keys[-1][0] - 1
    Ps = []
    for f in range(1, last + 1):
        P = dict(sample(keys, f))
        if offset: P = offset(f, P)
        Ps.append(P)
    if lag:   # véu atrasado: responde à velocidade da bacia de 2 quadros antes (gravidade + inércia)
        hf = [P["hip"].dot(V(1, 0, 0)) / (K * K) for P in Ps]
        hz = [P["hip"].z / K for P in Ps]
        for i, P in enumerate(Ps):
            j = max(0, i - 2)
            vf = hf[j] - hf[max(0, j - 2)]
            vz = hz[j] - hz[max(0, j - 2)]
            if loop:
                j2 = (i - 2) % len(Ps); vf = hf[j2] - hf[(j2 - 2) % len(Ps)]; vz = hz[j2] - hz[(j2 - 2) % len(Ps)]
            P["vlag"] = max(-0.45, min(0.55, P.get("vlag", 0.0) + vf * 4.0))
            P["vsw"] = max(-0.8, min(0.8, P.get("vsw", 0.0) - vz * 4.0))
    for f, P in enumerate(Ps, 1):
        for k in ("chest", "pel"):          # trava de giro (câmera do jogo)
            a = list(P[k]) + [0, 0, 0, 0]
            if a[0] > YAW_MAX: a[0] = YAW_MAX
            P[k] = tuple(a[:4])
        key_pose(P, f)
    arm.animation_data.action_slot = act.slots[0]
    for fc in _fcurves(act):
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    for k, v in (props or {}).items(): act[k] = v
    print("ACTION", name, last, "quadros (", len(range(1, last + 1, 2)), "sprites )")
    return act


def stance(**kw):
    P = dict(hip=V(0.0, 0.0, 0.89), pel=(30, 4, 0), chest=(36, 8, 0), head=(16, 2, 0),
             hand_r=V(0.18, -0.22, 1.12), elb_r=V(-0.3, -0.6, -1), stf=V(0.62, 0, 0.78),
             hand_l=V(0.30, 0.06, 1.30), elb_l=V(-0.3, 0.4, -1), grip_l="open", wrist_l=(0, -62, 0),
             foot_l=V(-0.30, 0.14, 0.075), knee_l=V(1, 0.25, 0.1), toe_l=V(0.60, 0.50, -0.45),
             foot_r=V(0.22, -0.12, 0.075), knee_r=V(1, -0.10, 0.1), toe_r=V(0.90, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0, vlag=0.0, vsw=0.0)
    P.update(kw); return P


GUARD = stance()
G = lambda **kw: stance(**kw)


def crouch_pose(**kw):
    """agachada compacta: tronco quase em pé, mãos na guarda, cajado na diagonal à frente."""
    P = dict(hip=V(-0.04, 0.0, 0.52), pel=(28, 18, 0), chest=(32, 16, 0), head=(14, -8, 0),
             hand_r=V(0.20, -0.24, 0.86), elb_r=V(-0.3, -0.6, -1), stf=V(0.78, 0, 0.62),
             hand_l=V(0.30, 0.06, 1.00), elb_l=V(-0.3, 0.5, -1), grip_l="open", wrist_l=(0, -55, 0),
             foot_l=V(-0.36, 0.16, 0.11), knee_l=V(0.9, 0.2, -0.35), toe_l=V(0.62, 0.45, -0.60),
             foot_r=V(0.28, -0.16, 0.075), knee_r=V(1, -0.12, 0.30), toe_r=V(0.9, -0.15, -0.45),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0, vlag=0.0, vsw=0.0)
    P.update(kw); return P


CROUCH = crouch_pose()


def air_pose(**kw):
    """no alto do pulo: corpo encolhido, joelhos no peito, guarda alta."""
    P = dict(hip=V(0.0, 0.0, 1.02), pel=(24, 22, 0), chest=(30, 18, 0), head=(12, -10, 0),
             hand_r=V(0.16, -0.26, 1.14), elb_r=V(-0.3, -0.6, -1), stf=V(0.45, 0, 0.89),
             hand_l=V(0.28, 0.10, 1.26), elb_l=V(-0.3, 0.5, -1), grip_l="open", wrist_l=(0, -50, 0),
             foot_l=V(-0.14, 0.15, 0.66), knee_l=V(1, 0.15, 0.5), toe_l=V(0.2, 0.1, -0.97),
             foot_r=V(0.04, -0.14, 0.62), knee_r=V(1, -0.1, 0.5), toe_r=V(0.3, -0.1, -0.95),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0, vlag=0.3, vsw=0.0)
    P.update(kw); return P


AIR = air_pose()


def lying_pose(**kw):
    """deitada de costas, cabeça para trás, cajado ao lado do corpo."""
    P = dict(hip=V(-0.22, 0.0, 0.17), pel=(0, -86, 0, 18), chest=(0, -88, 0, 22), head=(0, -70, 0, 30),
             hand_l=V(-0.70, 0.42, 0.10), elb_l=V(0, 0.6, -0.4), hand_r=V(-0.46, -0.50, 0.11), elb_r=V(0, -0.6, -0.4),
             stf=V(1.0, -0.12, -0.04), grip_l="claw",
             foot_l=V(0.70, 0.16, 0.10), knee_l=V(0, 0, 1), toe_l=V(0.35, 0.25, 0.9),
             foot_r=V(0.62, -0.22, 0.12), knee_r=V(0, -0.1, 1), toe_r=V(0.4, -0.2, 0.9),
             grip_r="fist", clav_l=(0, 0, 0), clav_r=(0, 0, 0), veu=0.0, vlag=0.0, vsw=0.0)
    P.update(kw); return P


ACTS = {}
def act(fn):
    ACTS[fn.__name__] = fn; return fn


def osc(f, n, ph=0.0):
    return math.sin(2 * math.pi * ((f - 1) / n + ph))


def _mixp(A, B, t):
    out = {}
    for k in set(A) | set(B):
        a = A.get(k, B.get(k)); b = B.get(k, a)
        out[k] = slerp_dir(a, b, t) if k == "stf" else lerp_val(a, b, t)
    return out


def M(A, B, t, **kw):
    o = _mixp(A, B, t); o.update(kw); return o


def D(A, **kw):
    o = dict(A); o.update(kw); return o


# ============================================================ em pé: guarda, andar
@act
def idle():
    """balanço de lutadora (4 tempos): joelhos sobem e descem, ombros respiram, mãos seguem com atraso."""
    def bounce(f, P):
        P = dict(P)
        s = osc(f, 24); s2 = osc(f, 24, -0.12)                   # mãos atrasadas
        P["hip"] = P["hip"] + V(0.0, 0, 0.024 * s)
        ch = list(P["chest"]); ch[1] += 2.5 * s; P["chest"] = tuple(ch)
        hd = list(P["head"]); hd[1] -= 1.5 * s; P["head"] = tuple(hd)
        P["hand_r"] = P["hand_r"] + V(0.0, 0, 0.018 * s2)
        P["hand_l"] = P["hand_l"] + V(0.008 * s2, 0, 0.022 * s2)
        P["stf"] = (P["stf"] + V(0, 0, 0.06 * s2)).normalized()
        P["vsw"] = 0.5 * osc(f, 24, -0.2)
        return P
    return build("idle", [(1, GUARD, "l"), (25, GUARD, "l")], loop=True, offset=bounce, props={"loop": True}, lag=False)


def walk(name, sign, A):
    """passo de lutadora: o pé da frente abre, o de trás acompanha, sem cruzar; calcanhar-ponta, bacia desce no
    apoio duplo, ombros balançam contra a bacia; guarda mantida e corpo de perfil."""
    n = 24; ph0 = 0.275
    def gait(f, P):
        ph = ((f - 1) / n + ph0) % 1.0
        P = dict(P)
        for foot, off, toe in (("foot_r", 0.0, "toe_r"), ("foot_l", 0.5, "toe_l")):
            q = (ph + off) % 1.0
            if q < 0.55:
                u = q / 0.55; dx = A * (1 - 2 * u); lift = 0.0
                tz = 0.0 if u < 0.8 else -0.35 * (u - 0.8) / 0.2          # tira o calcanhar no fim do apoio
            else:
                u = (q - 0.55) / 0.45; e = u * u * (3 - 2 * u)
                dx = A * (-1 + 2 * e); lift = 0.10 * math.sin(math.pi * u)
                tz = 0.30 * math.sin(math.pi * u) - 0.35 * (1 - u) * (u < 0.3)
            dx *= sign
            P[foot] = P[foot] + V(dx, 0, lift)
            t = P[toe]; P[toe] = (t + V(0, 0, -tz if sign > 0 else tz * 0.5)).normalized()
        dbl = math.cos(4 * math.pi * (ph - 0.0))
        P["hip"] = P["hip"] + V(0.02 * sign, 0, -0.022 * (0.5 + 0.5 * dbl))
        s = math.sin(2 * math.pi * ph)
        pl = list(P["pel"]); pl[0] += 6 * s; pl[1] += 2 * sign; P["pel"] = tuple(pl)
        ch = list(P["chest"]); ch[0] -= 4 * s; ch[1] += 3 * sign + 1.5 * dbl; P["chest"] = tuple(ch)
        P["stf"] = (P["stf"] + V(0, 0, 0.05 * s)).normalized()
        P["hand_r"] = P["hand_r"] + V(0.012 * s, 0, 0.012 * dbl)
        P["hand_l"] = P["hand_l"] + V(-0.015 * s, 0, 0.012 * dbl)
        P["vlag"] = 0.22 * sign; P["vsw"] = 0.35 * math.sin(4 * math.pi * ph)
        return P
    return build(name, [(1, GUARD, "l"), (n + 1, GUARD, "l")], loop=True, offset=gait, props={"loop": True}, lag=False)


@act
def walk_fwd(): return walk("walk_fwd", 1, 0.22)


@act
def walk_back(): return walk("walk_back", -1, 0.18)


# ============================================================ socos
@act
def jab():
    """golpe fraco (mão de feitiço): antecipação curta, a mão sai em lança (dedos à frente) com o braço TODO
    esticado na altura do ombro; ombro esquerdo entra, peito fica de perfil, pé da frente desliza um palmo."""
    ant = G(hip=V(-0.03, 0, 0.88), pel=(26, 2, 0), chest=(28, 2, 0), head=(16, 4, 0),
            hand_l=V(0.24, 0.10, 1.31), elb_l=V(-0.6, 0.4, -0.6), wrist_l=(0, -45, 0), clav_l=(6, 0, 0))
    ext = G(hip=V(0.10, 0, 0.86), pel=(30, 8, 0), chest=(38, 16, 0), head=(20, 12, 0), clav_l=(-20, 0, 0),
            hand_l=V(1.02, 0.02, 1.34), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, wrist_l=(0, -8, 0),
            hand_r=V(0.12, -0.22, 1.18), stf=V(0.42, 0, 0.91),
            foot_r=V(0.31, -0.12, 0.075), knee_r=V(1, -0.05, 0.15),
            foot_l=V(-0.29, 0.14, 0.10), toe_l=V(0.60, 0.40, -0.68), knee_l=V(1, 0.2, 0.0))
    mid = M(ant, ext, 0.5, hand_l=V(0.58, 0.07, 1.33), elb_l=V(-0.5, 0.2, -1), ext_l=0.997, wrist_l=(0, -25, 0),
            foot_r=V(0.27, -0.12, 0.09))
    hold = D(ext, hand_l=V(0.99, 0.02, 1.34), hip=V(0.11, 0, 0.857), chest=(38, 14, 0))
    r1 = M(hold, GUARD, 0.42, hand_l=V(0.64, 0.06, 1.32), elb_l=V(-0.4, 0.3, -1))
    r2 = M(hold, GUARD, 0.78)
    return build("jab", [(1, GUARD, "io"), (3, ant, "io"), (5, mid, "l"), (7, ext, "oo"), (9, hold, "l"),
                         (11, r1, "io"), (13, r2, "io"), (15, GUARD, "io")])


@act
def cross():
    """golpe forte (estocada do cajado): carrega com o peso atrás, explode num passo largo; a mão do cajado vai
    TODA esticada na altura do ombro, o cajado na horizontal na altura da cabeça, a mão de feitiço solta o cabo e
    volta para o queixo; tronco de perfil entregando o ombro; recuperação longa e legível."""
    load1 = G(hip=V(-0.05, 0, 0.885), pel=(36, 2, 0), chest=(40, 0, 0), head=(14, 2, 0),
              hand_r=V(0.06, -0.21, 1.20), elb_r=V(-0.6, -0.5, -0.5), stf=V(0.93, 0, 0.36), lg=0.26,
              elb_l=V(-0.3, 0.5, -0.6))
    load = G(hip=V(-0.09, 0, 0.88), pel=(40, -2, 0), chest=(42, -6, 0), head=(14, 0, 0),
             hand_r=V(-0.06, -0.20, 1.26), elb_r=V(-0.7, -0.4, -0.4), stf=V(0.99, 0, 0.12), lg=0.30,
             elb_l=V(-0.3, 0.5, -0.6), foot_r=V(0.21, -0.12, 0.09), toe_r=V(0.8, -0.1, -0.6), knee_l=V(1, 0.2, 0.2))
    ext = G(hip=V(0.32, 0, 0.76), pel=(14, 16, 0), chest=(16, 26, 0), head=(14, 18, 0), clav_r=(0, 0, 0),
            hand_r=V(1.02, -0.12, 1.36), elb_r=V(-0.3, -0.3, -1), ext_r=0.999, stf=V(1.0, 0, 0.0), lg=-0.46,
            elb_l=V(-0.4, 0.4, -0.8),
            foot_r=V(0.70, -0.13, 0.075), knee_r=V(1, -0.05, 0.3), toe_r=V(0.9, -0.15, -0.42),
            foot_l=V(-0.24, 0.12, 0.13), toe_l=V(0.58, -0.05, -0.81), knee_l=V(1, 0.0, 0.0), lext_l=0.999)
    mid = M(load, ext, 0.45, hand_r=V(0.42, -0.17, 1.32), stf=V(1.0, 0, 0.06), lg=-0.08,
            foot_r=V(0.46, -0.13, 0.13), knee_r=V(1, -0.05, 0.3))
    hold = D(ext, hand_r=V(0.99, -0.12, 1.355), hip=V(0.31, 0, 0.765), chest=(16, 24, 0))
    r1 = M(hold, GUARD, 0.22, foot_r=V(0.62, -0.13, 0.075), lg=-0.32)
    r2 = M(hold, GUARD, 0.45, foot_r=V(0.50, -0.13, 0.11), lg=-0.14)
    r3 = M(hold, GUARD, 0.68, foot_r=V(0.36, -0.13, 0.10), lg=0.04)
    r4 = M(hold, GUARD, 0.88, foot_r=V(0.25, -0.12, 0.075), lg=0.16)
    return build("cross", [(1, GUARD, "io"), (3, load1, "io"), (5, load, "io"), (7, D(load, hip=V(-0.10, 0, 0.875)), "io"),
                           (9, mid, "l"), (11, ext, "oo"), (13, hold, "l"), (15, r1, "io"), (17, r2, "io"),
                           (19, r3, "io"), (21, r4, "io"), (23, GUARD, "io")])


# ============================================================ chutes (perna da frente, do lado da câmera)
KICK_ARMS = dict(hand_l=V(0.22, 0.10, 1.28), hand_r=V(0.08, -0.23, 1.16), stf=V(0.30, 0, 0.95))


@act
def kick_front():
    """chute médio (empurrão): o peso vai para a perna de trás, o joelho sobe na frente do corpo, a perna estica
    INTEIRA na altura do quadril com a sola à frente; tronco inclina para trás, pé de apoio fixo, bacia em rampa;
    cajado em pé na frente do peito (não troca de lado)."""
    shift_ = G(hip=V(-0.04, 0, 0.885), pel=(26, 0, 0), chest=(30, -4, 0), foot_r=V(0.21, -0.12, 0.10),
               toe_r=V(0.80, -0.1, -0.6), hand_r=V(0.14, -0.22, 1.14), stf=V(0.48, 0, 0.88))
    lift = G(hip=V(-0.07, 0, 0.89), pel=(22, -4, 0), chest=(26, -8, 0), head=(14, 4, 0),
             foot_r=V(0.20, -0.12, 0.30), knee_r=V(0.6, 0, 1), toe_r=V(0.5, 0, -0.86), **KICK_ARMS)
    cham = D(lift, hip=V(-0.07, 0, 0.90), pel=(18, -10, 0), chest=(22, -14, 0), foot_r=V(0.20, -0.12, 0.62),
             knee_r=V(0.5, 0, 1), toe_r=V(0.6, 0, -0.8))
    cho = D(cham, hip=V(-0.05, 0, 0.895), pel=(16, -13, 0), chest=(20, -18, 0), foot_r=V(0.38, -0.115, 0.80),
            knee_r=V(0.4, 0, 1), toe_r=V(0.6, 0, -0.3))
    opn = D(cham, hip=V(-0.04, 0, 0.89), pel=(14, -20, 0), chest=(18, -28, 0), foot_r=V(0.66, -0.11, 0.92),
            knee_r=V(0.3, 0, 1), toe_r=V(0.4, 0, 0.6))
    ext = D(opn, hip=V(-0.01, 0, 0.885), pel=(12, -24, 0), chest=(16, -34, 0), head=(12, 16, 0),
            foot_r=V(0.94, -0.10, 0.98), knee_r=V(0.2, 0, 1), toe_r=V(0.2, 0, 0.98), lext_r=0.999)
    hold = D(ext, foot_r=V(0.90, -0.10, 0.97), hip=V(-0.015, 0, 0.885), chest=(16, -32, 0))
    ret = D(opn, foot_r=V(0.62, -0.11, 0.88), lext_r=0.997)
    ret2 = D(cho, foot_r=V(0.36, -0.115, 0.74))
    cham2 = D(cham, foot_r=V(0.22, -0.12, 0.54), hip=V(-0.06, 0, 0.895))
    down = M(cham2, GUARD, 0.6, foot_r=V(0.23, -0.12, 0.26), toe_r=V(0.7, -0.1, -0.7))
    plant = D(GUARD, hip=V(-0.01, 0, 0.875), foot_r=V(0.22, -0.12, 0.08))
    return build("kick_front", [(1, GUARD, "io"), (3, shift_, "io"), (5, lift, "io"), (7, cham, "o"), (9, cho, "l"),
                                (11, opn, "l"), (13, ext, "oo"), (15, hold, "l"), (17, ret, "io"), (19, ret2, "io"),
                                (21, cham2, "io"), (23, down, "io"), (25, plant, "io"), (27, GUARD, "io")])


@act
def kick_round():
    """chute forte (alto, giratório com a perna da frente): passinho do pé de trás para dar alcance, o joelho sobe
    alto na frente do corpo, o pé de apoio gira no lugar (sem escorregar), o quadril fecha de lado e o tronco deita
    para trás; a perna estica INTEIRA na altura da cabeça e volta pela mesma câmara; tudo no plano da tela."""
    coil = G(hip=V(-0.02, 0, 0.86), pel=(26, 6, 0), chest=(30, 10, 0), head=(14, 6, 0),
             hand_r=V(0.14, -0.22, 1.12), stf=V(0.48, 0, 0.88))
    skip = D(coil, hip=V(0.05, 0, 0.875), foot_l=V(-0.16, 0.14, 0.13), toe_l=V(0.6, 0.4, -0.7),
             foot_r=V(0.22, -0.12, 0.09), toe_r=V(0.8, -0.1, -0.6), **KICK_ARMS)
    SUP = dict(foot_l=V(-0.03, 0.14, 0.075), toe_l=V(0.30, 0.85, -0.43), knee_l=V(1, 0.3, 0.1))
    plant = G(hip=V(0.10, 0, 0.89), pel=(22, -2, 0), chest=(26, -6, 0), head=(14, 4, 0),
              foot_r=V(0.25, -0.12, 0.24), knee_r=V(0.7, 0, 1), toe_r=V(0.6, 0, -0.8), **SUP, **KICK_ARMS)
    lift = D(plant, hip=V(0.12, 0, 0.90), pel=(16, -8, 0), chest=(22, -12, 0), foot_r=V(0.28, -0.11, 0.50),
             knee_r=V(0.6, 0, 1))
    cham = D(lift, hip=V(0.12, 0, 0.91), pel=(10, -12, 0), chest=(18, -18, 0), foot_r=V(0.32, -0.10, 0.78),
             knee_r=V(0.5, 0, 1), toe_r=V(0.2, 0, -0.98))
    high = D(cham, hip=V(0.13, 0, 0.92), pel=(6, -16, 0), chest=(14, -22, 0), head=(12, 10, 0),
             foot_r=V(0.38, -0.09, 1.04), knee_r=V(0.6, 0, 1), toe_r=V(0.0, 0, -1.0),
             toe_l=V(0.10, 0.95, -0.30))
    whip0 = D(high, pel=(5, -18, 0), chest=(13, -25, 0), foot_r=V(0.58, -0.08, 1.30), knee_r=V(0.3, 0, 1),
              toe_r=V(0.5, 0, 0.1))
    whip = D(high, pel=(3, -22, 0), chest=(11, -30, 0), foot_r=V(0.80, -0.07, 1.47), knee_r=V(0.1, 0, 1),
             toe_r=V(0.7, 0, 0.45))
    ext = D(whip, pel=(2, -24, 0), chest=(10, -32, 0), head=(12, 18, 0), foot_r=V(0.98, -0.06, 1.54),
            knee_r=V(-0.1, 0, 1), toe_r=V(0.80, 0, 0.55), lext_r=0.999)
    hold = D(ext, foot_r=V(0.95, -0.06, 1.51), chest=(10, -30, 0))
    reb = D(whip0, foot_r=V(0.70, -0.07, 1.36), chest=(14, -24, 0), toe_r=V(0.5, 0, 0.1))
    rech = D(high, foot_r=V(0.40, -0.09, 1.02), chest=(18, -16, 0), pel=(12, -10, 0))
    low1 = D(cham, foot_r=V(0.32, -0.10, 0.70), hip=V(0.11, 0, 0.905), chest=(22, -10, 0), toe_l=V(0.2, 0.9, -0.4))
    low2 = D(lift, foot_r=V(0.27, -0.11, 0.38), hip=V(0.09, 0, 0.89), chest=(26, -4, 0), toe_l=V(0.3, 0.85, -0.43))
    land = D(plant, foot_r=V(0.23, -0.12, 0.12), hip=V(0.06, 0, 0.87), pel=(26, 4, 0), chest=(32, 6, 0), toe_r=V(0.85, -0.12, -0.5))
    set1 = G(hip=V(0.03, 0, 0.865), foot_l=V(-0.15, 0.14, 0.11), toe_l=V(0.6, 0.45, -0.6), **KICK_ARMS)
    set2 = G(hip=V(0.01, 0, 0.88), foot_l=V(-0.27, 0.14, 0.085))
    return build("kick_round", [(1, GUARD, "io"), (3, coil, "io"), (5, skip, "io"), (7, plant, "io"), (9, lift, "l"),
                                (11, cham, "l"), (13, high, "o"), (15, whip0, "l"), (17, whip, "l"),
                                (19, ext, "oo"), (21, hold, "l"),
                                (23, reb, "io"), (25, rech, "io"), (27, low1, "io"), (29, low2, "io"), (31, land, "io"),
                                (33, set1, "io"), (35, set2, "io"), (37, GUARD, "io")])


# ============================================================ dano, defesa, queda
@act
def hit_high():
    """dano alto: a cabeça e o tronco vão para trás, a pessoa dobra na cintura para trás e volta em 4 desenhos."""
    full = G(hip=V(-0.09, 0, 0.90), pel=(26, -6, 0), chest=(28, -24, 0), head=(16, -36, 0),
             hand_l=V(0.12, 0.26, 1.40), elb_l=V(-0.6, 0.6, -0.4), grip_l="claw", wrist_l=(0, -20, 0),
             hand_r=V(0.04, -0.28, 1.08), stf=V(0.50, 0, 0.87), foot_r=V(0.20, -0.12, 0.10), toe_r=V(0.7, -0.1, -0.7))
    first = M(GUARD, full, 0.45)
    return build("hit_high", [(1, first, "o"), (3, full, "oo"), (5, D(full, hip=V(-0.10, 0, 0.895), head=(16, -32, 0)), "io"),
                              (7, M(full, GUARD, 0.40), "io"), (9, M(full, GUARD, 0.72), "io"), (11, M(full, GUARD, 0.92), "io"),
                              (13, GUARD, "io")])


@act
def hit_low():
    """dano baixo (na barriga): dobra para a frente na cintura, braços recolhem na barriga, bacia vai para trás."""
    full = G(hip=V(-0.12, 0, 0.88), pel=(26, 28, 0), chest=(28, 52, 0), head=(14, 34, 0),
             hand_l=V(0.18, 0.10, 0.94), elb_l=V(-0.6, 0.6, -0.4), grip_l="claw", wrist_l=(0, -10, 0),
             hand_r=V(0.12, -0.24, 0.92), stf=V(0.70, 0, 0.71), foot_r=V(0.20, -0.12, 0.09), toe_r=V(0.8, -0.1, -0.6))
    first = M(GUARD, full, 0.45)
    return build("hit_low", [(1, first, "o"), (3, full, "oo"), (5, D(full, hip=V(-0.13, 0, 0.875), chest=(28, 54, 0)), "io"),
                             (7, M(full, GUARD, 0.40), "io"), (9, M(full, GUARD, 0.72), "io"), (11, M(full, GUARD, 0.92), "io"),
                             (13, GUARD, "io")])


@act
def block():
    """defesa de perfil: cajado em pé à frente do corpo com as duas mãos, antebraço na frente do rosto, queixo baixo."""
    b = G(hip=V(-0.05, 0, 0.87), pel=(26, 4, 0), chest=(28, 6, 0), head=(14, 14, 0),
          hand_r=V(0.26, -0.20, 1.06), stf=V(0.14, 0, 0.99), lg=0.34, elb_l=V(-0.2, 0.7, -1), elb_r=V(-0.3, -0.7, -1),
          foot_r=V(0.22, -0.12, 0.075), knee_r=V(1, -0.1, 0.25))
    return build("block", [(1, GUARD, "io"), (3, M(GUARD, b, 0.55), "io"), (5, b, "oo"), (7, D(b, hip=V(-0.055, 0, 0.868)), "l")])


@act
def knockdown():
    """queda: recua com a cabeça para trás, perde as pernas, cai em arco de costas, quica e fica deitada."""
    hit = G(hip=V(-0.08, 0, 0.91), pel=(22, -12, 0), chest=(24, -30, 0), head=(16, -40, 0),
            hand_l=V(0.08, 0.36, 1.46), elb_l=V(-0.6, 0.5, -0.4), grip_l="claw",
            hand_r=V(0.02, -0.36, 1.30), elb_r=V(-0.6, -0.5, -0.4), stf=V(0.6, 0, 0.8))
    first = M(GUARD, hit, 0.45)
    stag = G(hip=V(-0.16, 0, 0.80), pel=(16, -24, 0), chest=(18, -42, 0), head=(14, -34, 0),
             hand_l=V(-0.10, 0.48, 1.30), elb_l=V(-0.4, 0.5, -0.6), hand_r=V(-0.10, -0.50, 1.20),
             elb_r=V(-0.4, -0.5, -0.6), stf=V(0.8, 0, 0.6), grip_l="claw",
             foot_r=V(0.30, -0.18, 0.18), knee_r=V(1, -0.1, 0.4), foot_l=V(-0.24, 0.16, 0.075))
    fall = dict(hip=V(-0.20, 0, 0.52), pel=(12, -46, 0, 6), chest=(12, -62, 0, 8), head=(10, -40, 0, 10),
                hand_l=V(-0.40, 0.46, 0.96), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.34, -0.48, 0.90),
                elb_r=V(-0.2, -0.5, -0.4), stf=V(0.9, 0, 0.45), grip_l="claw",
                foot_l=V(0.12, 0.18, 0.10), knee_l=V(0.6, 0.1, 1), toe_l=V(0.7, 0.2, -0.2),
                foot_r=V(0.36, -0.22, 0.36), knee_r=V(0.5, -0.1, 1), toe_r=V(0.75, -0.1, 0.4))
    sit = dict(hip=V(-0.22, 0, 0.24), pel=(8, -60, 0, 8), chest=(10, -72, 0, 10), head=(8, -46, 0, 14),
               hand_l=V(-0.60, 0.42, 0.50), elb_l=V(-0.2, 0.5, -0.4), hand_r=V(-0.52, -0.46, 0.46),
               elb_r=V(-0.2, -0.5, -0.4), stf=V(0.95, -0.05, 0.3), grip_l="claw",
               foot_l=V(0.34, 0.20, 0.24), knee_l=V(0.3, 0.1, 1), toe_l=V(0.7, 0.2, 0.3),
               foot_r=V(0.44, -0.22, 0.44), knee_r=V(0.3, -0.1, 1), toe_r=V(0.75, -0.1, 0.4))
    slam = lying_pose(hip=V(-0.22, 0, 0.18), foot_l=V(0.50, 0.18, 0.52), foot_r=V(0.44, -0.22, 0.66),
                      toe_l=V(0.6, 0.2, 0.7), toe_r=V(0.6, -0.2, 0.7), head=(0, -62, 0, 30),
                      hand_l=V(-0.74, 0.50, 0.30), hand_r=V(-0.58, -0.55, 0.30), stf=V(1.0, -0.1, 0.20))
    bounce = lying_pose(hip=V(-0.22, 0, 0.22), pel=(0, -78, 0, 16), chest=(0, -74, 0, 20), head=(0, -52, 0, 26),
                        foot_l=V(0.62, 0.16, 0.24), foot_r=V(0.56, -0.22, 0.32))
    lie = lying_pose()
    return build("knockdown", [(1, first, "o"), (3, hit, "io"), (6, stag, "io"), (11, fall, "l"), (15, sit, "l"),
                               (18, slam, "o"), (21, bounce, "io"), (25, lie, "io"), (31, lie, "l")])


@act
def getup():
    """levanta em 4 desenhos: senta, apoia num joelho com o cajado cravado, agacha e fica de pé na guarda."""
    lie = lying_pose()
    sitp = dict(hip=V(-0.24, 0, 0.22), pel=(10, -40, 0, 8), chest=(14, -24, 0, 10), head=(14, -2, 0, 6),
                hand_l=V(-0.58, 0.36, 0.10), elb_l=V(-0.6, 0.4, 0.2), grip_l="spread",
                hand_r=V(-0.04, -0.30, 0.44), elb_r=V(-0.4, -0.6, -0.2), stf=V(0.20, 0, 0.98),
                foot_l=V(0.24, 0.20, 0.08), knee_l=V(0.4, 0.1, 1), toe_l=V(0.85, 0.2, -0.3),
                foot_r=V(0.16, -0.22, 0.08), knee_r=V(0.4, -0.1, 1), toe_r=V(0.85, -0.1, -0.3))
    kneel = dict(sitp, hip=V(-0.16, 0, 0.44), pel=(20, 12, 0), chest=(26, 22, 0), head=(16, -4, 0),
                 hand_r=V(0.10, -0.30, 0.66), stf=V(0.12, 0, 0.99), hand_l=V(0.06, 0.20, 0.60), elb_l=V(-0.3, 0.6, -0.4),
                 grip_l="open", foot_l=V(-0.40, 0.20, 0.13), knee_l=V(0.6, 0.3, -0.6), toe_l=V(0.5, 0.3, -0.8),
                 foot_r=V(0.10, -0.22, 0.075), knee_r=V(1, -0.3, 0.6), toe_r=V(0.88, -0.1, -0.47))
    rise = crouch_pose(hip=V(-0.08, 0, 0.64), hand_r=V(0.16, -0.28, 0.90), stf=V(0.30, 0, 0.95),
                       foot_l=V(-0.32, 0.16, 0.075), foot_r=V(0.20, -0.14, 0.075))
    up = G(hip=V(-0.02, 0, 0.84), chest=(32, 12, 0))
    return build("getup", [(1, lie, "io"), (8, sitp, "io"), (15, kneel, "io"),
                           (21, rise, "io"), (25, up, "io"), (29, GUARD, "io")],
                 props={"origem_de": "knockdown"})


# ============================================================ vitória e entrada
@act
def victory():
    """pose forte: gira o cajado à frente e crava o pé dele no chão ao lado, ergue a mão de feitiço aberta para o
    céu, peito para cima, véu aberto em asas."""
    gather = G(hip=V(0.0, 0, 0.90), pel=(26, 4, 0), chest=(30, 8, 0), head=(14, 10, 0),
               hand_r=V(0.26, -0.22, 1.08), stf=V(1.0, 0, 0.05), hand_l=V(0.22, 0.12, 1.10),
               elb_l=V(-0.3, 0.6, -1), wrist_l=(0, -30, 0), veu=0.15)
    plant = G(hip=V(0.0, 0, 0.93), pel=(24, -2, 0), chest=(26, -6, 0), head=(12, -6, 0),
              hand_r=V(0.44, -0.24, 0.80), elb_r=V(-0.4, -0.8, -0.3), stf=V(0.22, 0, 0.975),
              hand_l=V(0.12, 0.30, 1.30), elb_l=V(-0.3, 0.6, -0.6), grip_l="open", wrist_l=(0, -20, 0),
              foot_l=V(-0.18, 0.15, 0.075), foot_r=V(0.16, -0.13, 0.075), veu=0.55)
    up = D(plant, hip=V(0.0, 0, 0.95), chest=(26, -14, 0), head=(12, -26, 0),
           hand_l=V(0.08, 0.34, 1.86), elb_l=V(-0.2, 0.8, 0.2), grip_l="spread", wrist_l=(0, 30, 0), veu=1.0)
    keys = [(1, GUARD, "io"), (7, gather, "io"), (13, M(gather, plant, 0.5, stf=V(0.75, 0, 0.66)), "io"),
            (19, plant, "o"), (25, M(plant, up, 0.7), "io"), (31, up, "io"),
            (39, D(up, hip=V(0.0, 0, 0.955), veu=0.92), "io"), (47, up, "io")]
    return build("victory", keys)


@act
def intro():
    """ajoelhada num joelho, cabeça baixa e mão no peito, cajado em pé; levanta, ergue o véu e gira o cajado para a
    guarda."""
    kneel = G(hip=V(-0.08, 0, 0.47), pel=(20, 14, 0), chest=(24, 28, 0), head=(10, 40, 0),
              hand_r=V(0.30, -0.24, 0.82), elb_r=V(-0.3, -0.7, -1), stf=V(0.22, 0, 0.975),
              hand_l=V(0.12, 0.06, 1.06), elb_l=V(-0.3, 0.6, -1), grip_l="open", wrist_l=(0, 10, 0),
              foot_r=V(0.24, -0.14, 0.075), knee_r=V(1, -0.1, 0.3), toe_r=V(0.9, -0.15, -0.45),
              foot_l=V(-0.40, 0.15, 0.07), knee_l=V(0.9, 0.1, -0.5), toe_l=V(-0.96, 0.1, -0.25), veu=0.55)
    rise = G(hip=V(-0.04, 0, 0.76), pel=(22, 8, 0), chest=(26, 10, 0), head=(12, 8, 0),
             hand_r=V(0.30, -0.24, 1.00), stf=V(0.26, 0, 0.965), hand_l=V(0.20, 0.12, 1.14), grip_l="open",
             wrist_l=(0, -20, 0), foot_l=V(-0.24, 0.15, 0.075), veu=0.40)
    open_ = G(hip=V(0.0, 0, 0.93), pel=(24, -2, 0), chest=(26, -10, 0), head=(12, -14, 0),
              hand_r=V(0.30, -0.26, 1.10), stf=V(0.30, 0, 0.95), hand_l=V(0.02, 0.44, 1.40), elb_l=V(-0.3, 0.6, -0.4),
              grip_l="spread", wrist_l=(0, 10, 0), foot_l=V(-0.22, 0.15, 0.075), veu=1.0)
    return build("intro", [(1, kneel, "l"), (5, kneel, "io"), (11, D(kneel, head=(10, 24, 0)), "io"), (17, rise, "io"),
                           (23, open_, "io"), (29, D(open_, veu=0.85), "io"),
                           (33, M(open_, GUARD, 0.6, veu=0.3, vsw=-0.5), "io"), (37, D(GUARD, vsw=0.4), "io"),
                           (41, GUARD, "io")])


# ============================================================ agachado
@act
def crouch():
    def breath(f, P):
        s = osc(f, 16); s2 = osc(f, 16, -0.12)
        P = dict(P)
        P["hip"] = P["hip"] + V(0, 0, 0.012 * s)
        c = list(P["chest"]); c[1] += 2.0 * s; P["chest"] = tuple(c)
        P["hand_l"] = P["hand_l"] + V(0, 0, 0.014 * s2); P["hand_r"] = P["hand_r"] + V(0, 0, 0.012 * s2)
        return P
    return build("crouch", [(1, CROUCH, "l"), (17, CROUCH, "l")], loop=True, offset=breath, props={"loop": True}, lag=False)


@act
def crouch_down():
    return build("crouch_down", [(1, GUARD, "io"), (3, M(GUARD, CROUCH, 0.55, hip=V(-0.03, 0, 0.70)), "o"), (5, CROUCH, "io")])


@act
def crouch_block():
    """defesa agachada: desce num joelho só, curvada, cajado em pé na frente e antebraço sobre a cabeça
    (o último desenho também serve de pose "ajoelhado" do especial)."""
    blk = crouch_pose(hip=V(-0.10, 0, 0.47), pel=(26, 20, 0), chest=(28, 26, 0), head=(12, 22, 0),
                      hand_r=V(0.24, -0.22, 0.74), stf=V(0.12, 0, 0.99), lg=0.32, elb_r=V(-0.3, -0.7, -1),
                      elb_l=V(-0.2, 0.7, -1), foot_l=V(-0.42, 0.16, 0.07), knee_l=V(0.9, 0.1, -0.5), toe_l=V(-0.96, 0.1, -0.25))
    return build("crouch_block", [(1, CROUCH, "io"), (3, M(CROUCH, blk, 0.55), "io"), (5, blk, "o"), (7, blk, "l")])


@act
def crouch_punch():
    """soco agachado curto: o cajado sai reto com UMA mão, braço todo esticado, rente; a mão de feitiço fica no
    queixo; volta rápido."""
    ant = crouch_pose(hip=V(-0.07, 0, 0.52), chest=(34, 14, 0), hand_r=V(0.06, -0.24, 0.84), elb_r=V(-0.6, -0.5, -0.4),
                      stf=V(0.99, 0, 0.10))
    ext = crouch_pose(hip=V(0.06, 0, 0.51), pel=(22, 20, 0), chest=(22, 22, 0), head=(14, -2, 0),
                      hand_r=V(0.72, -0.16, 0.88), elb_r=V(-0.3, -0.4, -1), ext_r=0.999, stf=V(1.0, 0, -0.06),
                      foot_r=V(0.34, -0.16, 0.075))
    mid = M(ant, ext, 0.5, hand_r=V(0.40, -0.19, 0.86), stf=V(1.0, 0, 0.02))
    hold = D(ext, hand_r=V(0.70, -0.16, 0.88), hip=V(0.055, 0, 0.512))
    return build("crouch_punch", [(1, CROUCH, "io"), (3, ant, "io"), (5, mid, "l"), (7, ext, "oo"), (9, hold, "l"),
                                  (11, M(hold, CROUCH, 0.6), "io"), (13, CROUCH, "io")])


@act
def crouch_kick():
    """rasteira: o corpo afunda sobre a perna de trás (joelho quase no chão), a mão de feitiço apoia atrás, e a
    perna da FRENTE varre esticada e horizontal rente ao chão; o tronco vai para o lado oposto."""
    drop = crouch_pose(hip=V(0.0, 0, 0.44), pel=(26, 20, 0), chest=(28, 14, 0), head=(14, -6, 0),
                       hand_l=V(0.14, 0.22, 0.78), elb_l=V(-0.4, 0.6, -0.4), grip_l="spread", wrist_l=(0, 0, 0),
                       foot_l=V(-0.36, 0.16, 0.13), knee_l=V(1.0, 0.2, -0.3), toe_l=V(0.5, 0.3, -0.8))
    LOW = dict(hip=V(0.08, 0, 0.38), pel=(22, 14, 0), chest=(24, 6, 0), head=(14, -4, 0),
               hand_l=V(-0.36, 0.30, 0.17), elb_l=V(-0.3, 0.6, -0.2), grip_l="spread", wrist_l=(0, 30, 0),
               hand_r=V(0.16, -0.28, 0.66), elb_r=V(-0.3, -0.7, -0.6), stf=V(0.52, 0, 0.85),
               foot_l=V(-0.56, 0.16, 0.14), knee_l=V(1.0, 0.2, 0.05), toe_l=V(0.5, 0.3, -0.8))
    cham = crouch_pose(**LOW, foot_r=V(0.22, -0.18, 0.08), knee_r=V(0.8, -0.1, 1), toe_r=V(0.9, -0.1, 0.1))
    cham["hand_l"] = V(-0.14, 0.27, 0.40); cham["hip"] = V(0.05, 0, 0.40)
    half = crouch_pose(**LOW, foot_r=V(0.60, -0.16, 0.10), knee_r=V(0.5, -0.1, 1), toe_r=V(0.92, -0.1, 0.25))
    full = crouch_pose(**LOW, foot_r=V(1.04, -0.12, 0.115), knee_r=V(0.0, 0, 1), toe_r=V(0.92, 0, 0.38), lext_r=0.999)
    full["chest"] = (22, 2, 0)
    hold = D(full, foot_r=V(1.01, -0.12, 0.115))
    ret1 = D(half, foot_r=V(0.66, -0.16, 0.085))
    ret2 = D(cham, foot_r=V(0.32, -0.17, 0.08), hip=V(0.04, 0, 0.40), hand_l=V(-0.16, 0.27, 0.36))
    up = M(drop, CROUCH, 0.5, hand_l=V(0.04, 0.24, 0.62))
    return build("crouch_kick", [(1, CROUCH, "io"), (3, drop, "io"), (5, cham, "io"), (7, half, "l"), (9, full, "oo"),
                                 (11, hold, "l"), (13, D(hold, foot_r=V(1.00, -0.12, 0.115)), "l"), (15, ret1, "io"),
                                 (17, ret2, "io"), (19, up, "io"),
                                 (21, M(up, CROUCH, 0.55, hand_l=V(0.20, 0.14, 0.86)), "io"), (23, CROUCH, "io")])


# ============================================================ pulo e ar
@act
def jump():
    """agacha, sobe esticada, encolhe no alto e desce abrindo as pernas para pousar."""
    sq = G(hip=V(-0.04, 0, 0.74), pel=(26, 14, 0), chest=(30, 16, 0), head=(12, 0, 0),
           hand_l=V(0.22, 0.14, 1.06), hand_r=V(0.12, -0.26, 0.96), stf=V(0.7, 0, 0.7))
    take = G(hip=V(0.0, 0, 1.06), pel=(26, 2, 0), chest=(30, 2, 0), head=(12, -8, 0),
             foot_l=V(-0.18, 0.14, 0.16), toe_l=V(0.3, 0.1, -0.95), foot_r=V(0.08, -0.14, 0.17), toe_r=V(0.35, -0.1, -0.93),
             knee_l=V(1, 0.15, 0), knee_r=V(1, -0.1, 0), hand_l=V(0.28, 0.14, 1.30), hand_r=V(0.16, -0.24, 1.20),
             stf=V(0.35, 0, 0.94))
    rise = air_pose(hip=V(0.0, 0, 1.04), foot_l=V(-0.18, 0.15, 0.40), foot_r=V(0.06, -0.14, 0.36), pel=(24, 12, 0),
                    chest=(30, 12, 0))
    fall = air_pose(hip=V(0.0, 0, 1.02), foot_l=V(-0.16, 0.15, 0.32), foot_r=V(0.10, -0.14, 0.28), pel=(24, 8, 0),
                    chest=(30, 8, 0), head=(12, -6, 0), hand_l=V(0.30, 0.20, 1.30), knee_l=V(1, 0.1, 0.1),
                    knee_r=V(1, -0.1, 0.1))
    land = air_pose(hip=V(0.0, 0, 0.98), pel=(26, 4, 0), chest=(32, 6, 0), head=(14, 0, 0),
                    foot_l=V(-0.24, 0.15, 0.10), toe_l=V(0.6, 0.3, -0.75), foot_r=V(0.16, -0.14, 0.09), toe_r=V(0.8, -0.1, -0.6),
                    knee_l=V(1, 0.2, 0), knee_r=V(1, -0.1, 0), hand_l=V(0.30, 0.08, 1.28), hand_r=V(0.18, -0.24, 1.10),
                    stf=V(0.6, 0, 0.8))
    return build("jump", [(1, GUARD, "io"), (3, sq, "io"), (5, take, "o"), (7, M(take, rise, 0.5), "o"), (9, rise, "o"),
                          (11, M(rise, AIR, 0.6), "o"), (13, AIR, "o"), (17, D(AIR, hip=V(0, 0, 1.03)), "l"),
                          (19, M(AIR, fall, 0.45), "io"), (21, fall, "io"), (23, M(fall, land, 0.5), "io"), (25, land, "io"),
                          (27, D(land, hip=V(0, 0, 0.97)), "io")], props={"chao": "livre"})


@act
def jump_kick():
    """chute no ar: a perna da frente recolhe o joelho no peito e estica INTEIRA em diagonal para baixo; a outra
    perna fica encolhida e o tronco inclina para trás (corpo compacto)."""
    ch = air_pose(pel=(22, 8, 0), chest=(28, 4, 0), head=(12, -6, 0),
                  foot_r=V(0.16, -0.12, 0.70), knee_r=V(1, -0.05, 0.9), toe_r=V(0.6, -0.1, -0.7),
                  foot_l=V(-0.12, 0.15, 0.70), knee_l=V(1, 0.1, 0.6))
    ext = air_pose(pel=(18, -14, 0), chest=(24, -22, 0), head=(12, 6, 0),
                   foot_r=V(0.88, -0.06, 0.48), knee_r=V(0.4, 0, 1), toe_r=V(0.8, 0.0, -0.40), lext_r=0.999,
                   foot_l=V(-0.10, 0.15, 0.74), knee_l=V(1, 0.1, 0.7),
                   hand_l=V(0.12, 0.20, 1.26), hand_r=V(0.00, -0.26, 1.18), stf=V(0.25, 0, 0.97))
    mid = M(ch, ext, 0.5, foot_r=V(0.52, -0.08, 0.62), knee_r=V(0.7, 0, 1), toe_r=V(0.8, 0, -0.3))
    hold = D(ext, foot_r=V(0.86, -0.06, 0.49))
    return build("jump_kick", [(1, AIR, "io"), (3, ch, "io"), (5, mid, "o"), (7, ext, "oo"), (9, hold, "l"), (15, hold, "l")],
                 props={"chao": "livre"})


@act
def jump_punch():
    """golpe no ar: pernas encolhidas, o cajado recua na horizontal e sai reto em diagonal para baixo com o braço
    todo esticado (o cajado não passa por cima da cabeça)."""
    tuck = dict(foot_l=V(-0.08, 0.15, 0.76), knee_l=V(1, 0.1, 0.7), foot_r=V(0.10, -0.14, 0.72), knee_r=V(1, -0.1, 0.7))
    ant = air_pose(chest=(32, 10, 0), head=(12, -8, 0), hand_r=V(-0.04, -0.24, 1.24), elb_r=V(-0.7, -0.5, -0.3),
                   stf=V(0.96, 0, 0.28), **tuck)
    hit = air_pose(hip=V(0.04, 0, 1.00), pel=(24, 28, 0), chest=(24, 36, 0), head=(14, 14, 0),
                   hand_r=V(0.62, -0.18, 1.00), elb_r=V(-0.3, -0.5, -1), ext_r=0.999, stf=V(0.86, 0, -0.50), **tuck)
    mid = M(ant, hit, 0.5, hand_r=V(0.32, -0.21, 1.14), stf=V(0.97, 0, -0.10))
    hold = D(hit, hand_r=V(0.60, -0.18, 1.01), chest=(24, 34, 0))
    return build("jump_punch", [(1, AIR, "io"), (3, ant, "io"), (5, mid, "l"), (7, hit, "oo"), (9, hold, "l"), (11, hold, "l")],
                 props={"chao": "livre"})


# ============================================================ especial
SPECIAL_LANCAR = 13
@act
def special():
    """PALAVRA DAS GERAÇÕES: recolhe as mãos no peito, ergue o véu com os braços abertos (os ancestrais chegam),
    e no 'lancar' crava o cajado à frente e lança a palma aberta para o oponente com o peito à frente (a voz sai);
    o véu fica aberto em asas e vibra; depois volta à guarda."""
    gath = G(hip=V(-0.03, 0, 0.87), pel=(26, 6, 0), chest=(28, 16, 0), head=(12, 22, 0),
             hand_r=V(0.26, -0.22, 1.04), stf=V(0.32, 0, 0.95), hand_l=V(0.16, 0.06, 1.16), elb_l=V(-0.3, 0.6, -1),
             wrist_l=(0, 0, 0), veu=0.1)
    raise_ = G(hip=V(-0.04, 0, 0.95), pel=(24, -4, 0), chest=(26, -14, 0), head=(12, -22, 0),
               hand_r=V(0.30, -0.30, 1.16), elb_r=V(-0.3, -0.9, -0.2), stf=V(0.30, 0, 0.95),
               hand_l=V(0.00, 0.46, 1.52), elb_l=V(-0.3, 0.7, -0.3), grip_l="spread", wrist_l=(0, 20, 0),
               foot_l=V(-0.28, 0.15, 0.075), veu=0.85)
    shout = G(hip=V(0.10, 0, 0.82), pel=(28, 12, 0), chest=(36, 20, 0), head=(16, 4, 0), clav_l=(-16, 0, 0),
              hand_r=V(0.52, -0.22, 0.92), elb_r=V(-0.4, -0.6, -0.4), stf=V(0.30, 0, 0.95),
              hand_l=V(1.00, 0.04, 1.40), elb_l=V(-0.2, 0.3, -1), ext_l=0.999, grip_l="spread", wrist_l=(0, -80, 0),
              foot_r=V(0.36, -0.14, 0.075), knee_r=V(1, -0.2, 0.3), foot_l=V(-0.28, 0.16, 0.10),
              toe_l=V(0.6, 0.4, -0.7), knee_l=V(1, 0.3, 0.1), veu=1.0)
    keys = [(1, GUARD, "io"), (5, gath, "io"), (9, raise_, "io"), (11, M(raise_, shout, 0.45), "i"),
            (SPECIAL_LANCAR, shout, "o"), (15, D(shout, hip=V(0.11, 0, 0.815)), "l"), (17, D(shout, hip=V(0.10, 0, 0.825)), "l"),
            (19, D(shout, hip=V(0.11, 0, 0.815)), "l"), (21, D(shout, hip=V(0.10, 0, 0.82)), "l"), (24, shout, "l"),
            (28, M(shout, GUARD, 0.45, veu=0.5), "io"), (32, M(shout, GUARD, 0.85, veu=0.15), "io"), (36, GUARD, "io")]
    return build("special", keys, props={"evento": {"lancar": (SPECIAL_LANCAR - 1) // 2}})
