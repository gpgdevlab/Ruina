"""HEXAGOR, a união dos seis: as poses dos golpes. A guarda e parte da base (apanhar, pular, cair, corte de espada) vêm do Vaelor, que tem
o mesmo esqueleto; o que é dele: a fera de cada membro morde no golpe, o punho dispara, a espada dos seis e a entrada em que as peças se encaixam.
r = lado da câmera (pantera com a espada, Abissal na perna de trás); l = lado de longe (Aurilo no punho, Brasenho na perna da frente)."""
import math
from posekit import add, mix
from golpes_comum import andar, D
import golpes_vaelor as VA
G, CR, TUCK = VA.G, VA.CR, VA.TUCK


def ergue(P, alto=.105):
    z = P["pel"][2]; k = max(0.0, min(1.0, (.68 - z) / .14)) * max(0.0, min(1.0, (z - .32) / .10))      # inteiro perto de .5 (agachado), nada em pé nem deitado
    return add(P, pel=(0, 0, alto * k), hl=(0, 0, alto * k), hr=(0, 0, alto * k)) if k else P


def moves(h):
    M = VA.moves(h); del M["ascensao"], M["ascensao_cai"]
    # CHUTE FRACO: o Abissal vai de cara (o pé aponta para a frente, não para cima)
    M["kick_front"] = [(q, D(P, ftr=(0, -14, 0)) if q in (3, 4) else P, *e) for q, P, *e in M["kick_front"]]
    # RASTEIRA: a espada fica deitada para trás, senão a ponta fura o chão
    M["crouch_kick"] = [(q, D(P, wr=(0, -80, 0)) if 2 <= q <= 6 else P, *e) for q, P, *e in M["crouch_kick"]]
    # SOCO FORTE: talho de cima para baixo. A estocada reta do Vaelor com esta espada pegava a 2,8 m (a mediana do elenco é 1,5 m)
    # e ganhava a luta sozinha; na diagonal a ponta vai mais perto, e o desenho e a área de acerto continuam iguais
    M["cross"] = [(q, D(P, wr=(0, {4: 0, 5: 104, 6: 112, 7: 58}[q], 0)) if q in (4, 5, 6, 7) else P, *e) for q, P, *e in M["cross"]]
    M["cross"] = [(q, D(P, er=(-.15, -1, .45)) if q == 2 else P, *e) for q, P, *e in M["cross"]]      # espada atrás da cabeça: o cotovelo abre para o lado, não para as costas
    # CHUTE FORTE "Coice de Brasa": o pé de trás chega embaixo do corpo e a perna do Brasenho sobe até o queixo
    q1 = D(G, pel=(.04, 0, .80), pr=(10, 14, 0), ch=(6, 12, 0), hd=(-8, -22, 0), fr=(-.18, -.20, .15), ftr=(20, 14, 0), tor=8.0, hr=(.16, -.42, .96))
    q2 = D(q1, pel=(.12, 0, .80), pr=(6, 8, 0), fr=(.04, -.19, .10), ftr=(16, 0, 0), tor=0.0, kr=(.9, -.4, .2), fl=(.40, .17, .20), ftl=(-6, 22, 0), kl=(1, .15, .5))
    q3 = D(q2, pel=(.16, 0, .87), pr=(2, -8, 0), ch=(4, 2, 0), hd=(-4, 4, 0), fl=(.52, .15, .74), ftl=(0, 6, 0), kl=(.7, .1, 1), hr=(.02, -.46, 1.00), hl=(.40, .20, 1.24))
    q4 = h.kick(D(q3, pel=(.20, 0, .90), pr=(-2, -24, 0), ch=(0, -4, 0), hd=(2, 22, 0), ftl=(0, -30, 0), kl=(.2, .1, 1), hr=(-.26, -.48, 1.02), er=(-1, -.5, 0), hl=(.24, .30, 1.30)), "l", .80, .52, 1.08, lat=.16)
    q5 = h.kick(add(q4, pel=(.02, 0, .0), pr=(0, -3, 0), hd=(0, 2, 0)), "l", .80, .58, 1.08, lat=.16)
    q6 = D(q3, pel=(.18, 0, .85), fl=(.56, .16, .52), ftl=(0, 14, 0), hr=(.04, -.44, .98)); q7 = D(q2, pel=(.14, 0, .81), fl=(.52, .17, .17), ftl=(-6, 12, 0))
    q8 = D(mix(q7, G, .5), fr=(-.16, -.20, .17), ftr=(22, 26, 0), tor=16.0)
    M["kick_round"] = [(0, G), (1, q1, "io"), (2, q2, "io"), (3, mix(q2, q3, .6), "in"), (4, q3, "lin"), (5, q4, "out3"), (6, q5, "lin"), (7, q6, "io"), (8, q7, "io"), (9, q8, "io"), (10, D(mix(q8, G, .7), fr=(-.33, -.20, .125)), "io"), (11, G, "io")]
    # AGACHADO FRACO: bote do Aurilo
    p1 = D(CR, pel=(-.05, 0, .49), pr=(2, 20, 0), ch=(-4, 14, 0), hd=(2, -28, 0), hl=(.20, .24, .84), el=(-.8, .6, .1))
    p2 = h.punch(D(CR, pel=(.08, 0, .50), pr=(16, 22, 0), ch=(14, 12, 0), hd=(-18, -30, 0), el=(0, .3, -1), fr=(-.34, -.21, .17), ftr=(22, 54, 0), tor=52.0), "l", 1, .04, 1.12)
    p3 = h.punch(add(p2, pel=(.015, 0, -.004)), "l", 1, .0, 1.12)
    M["crouch_punch"] = [(0, CR), (1, p1, "out"), (2, p2, "out3"), (3, p3, "lin"), (4, mix(p3, CR, .5), "io"), (5, mix(p3, CR, .9), "io"), (6, CR, "io")]
    # NO AR: mergulho com o Brasenho na frente
    m1 = D(TUCK, pr=(8, 6, 0), ch=(6, 10, 0), hd=(-6, -18, 0), fl=(.30, .16, .80), ftl=(0, 10, 0), kl=(.8, .2, .9))
    mx = h.kick(D(m1, pel=(.03, 0, 1.08), pr=(2, -14, 0), ch=(2, 0, 0), hd=(0, 10, 0), ftl=(0, 34, 0), kl=(.1, .1, 1), hr=(-.26, -.46, 1.30), er=(-1, -.5, 0), hl=(.30, .26, 1.46), fr=(-.02, -.20, .72), kr=(1, -.2, .8)), "l", 1, -.62, 1.08, lat=.17)
    M["jump_kick"] = [(0, TUCK), (1, m1, "io"), (2, mx, "out"), (4, add(mx, pr=(0, 1, 0)), "lin"), (6, add(mx, pr=(0, 2, 0)), "lin")]
    # ESPECIAL 1 "Punho Aurilo": arma o braço, estica e o punho sai voando no quadro 5; o antebraço dá o coice e outro punho se encaixa
    a1 = D(G, pel=(-.08, 0, .79), pr=(0, 12, 0), ch=(-10, 8, 0), hd=(8, -18, 0), hl=(.10, .26, 1.12), el=(-.9, .5, .0), hr=(.20, -.40, .90))
    a2 = add(a1, pel=(-.025, 0, -.015), ch=(-4, 0, 0), hd=(4, 0, 0), hl=(-.05, .02, .0))
    a3 = h.punch(D(G, pel=(.16, 0, .775), pr=(18, 14, 0), ch=(16, 8, 0), hd=(-20, -18, 0), fl=(.56, .17, .10), ftl=(-8, 0, 0), el=(0, .2, -1), fr=(-.33, -.20, .16), ftr=(20, 42, 0), tor=40.0, hr=(.00, -.44, .92), er=(-1, -.5, 0)), "l", 1, .06, 1.12)
    a4 = h.punch(add(a3, pel=(-.07, 0, .015), pr=(-4, -8, 0), ch=(-4, -8, 0), hd=(4, 10, 0)), "l", 1, .22, 1.02); a5 = add(a4, pel=(.02, 0, -.01), ch=(0, 3, 0))
    a6 = D(mix(a5, G, .55), hl=(.40, .16, 1.36), el=(-.1, .5, -.9), fl=(.50, .17, .13)); a7 = D(mix(a5, G, .85), hl=(.42, .12, 1.30))
    M["special"] = [(0, G), (1, a1, "out"), (3, a2, "io"), (4, mix(a2, a3, .7), "in"), (5, a3, "out3"), (6, a4, "out"), (9, a5, "io"), (11, a6, "io"), (12, add(a7, pel=(0, 0, -.02)), "io"), (14, G, "io")]
    # ESPECIAL 2 "Lâmina dos Seis": a espada sobe e acende (quadros 2 a 8), o passo leva o corpo e ela desce até o chão no quadro 10
    b1 = D(G, pel=(-.05, 0, .77), pr=(12, 14, 0), ch=(10, 8, 0), hd=(-14, -16, 0), hr=(.10, -.40, 1.20), hl=(.30, .10, 1.24))
    b2 = D(G, pel=(-.05, 0, .88), pr=(10, -6, 0), ch=(10, -8, 0), hd=(-12, 8, 0), hr=(.10, -.26, 1.92), er=(.5, -.9, .0), wr=(0, 22, 0), hl=(.16, .06, 1.78), el=(.6, .8, -.1), fl=(.34, .17, .10), ftr=(24, 10, 0), tor=8.0)
    b3 = add(b2, pel=(-.005, 0, .008), ch=(0, -2, 0)); bt = D(b3, pel=(-.09, 0, .82), pr=(10, -10, 0), ch=(10, -12, 0), hr=(-.02, -.26, 1.84), wr=(0, -50, 0), hl=(.06, .06, 1.72))
    b4 = D(bt, pel=(.14, 0, .82), pr=(4, 8, 0), ch=(4, 6, 0), hd=(-6, -12, 0), fl=(.62, .17, .18), ftl=(-8, -6, 0), hr=(.30, -.28, 1.76), wr=(0, -20, 0), hl=(.34, .14, 1.52))
    b5 = h.punch(D(b4, pel=(.30, 0, .69), pr=(-6, 28, 0), ch=(-8, 18, 0), hd=(10, -40, 0), fl=(.70, .17, .10), ftl=(-8, 0, 0), kl=(1, .3, .3), fr=(-.26, -.21, .17), ftr=(14, 52, 0), tor=50.0, er=(0, -.5, -.8), hl=(.10, .30, .92), el=(-.9, .4, 0)), "r", 1, -.30, 1.10)
    b5 = D(b5, wr=(0, 58, 0)); b6 = D(h.punch(add(b5, pel=(.01, 0, -.02), ch=(0, 3, 0)), "r", 1, -.42, 1.10), wr=(0, 80, 0)); b7 = D(mix(b6, G, .5), hr=(.44, -.38, .74), wr=(0, 6, 0), fl=(.58, .17, .13)); b8 = D(mix(b6, G, .82), hr=(.32, -.38, .84), wr=(0, 0, 0), fl=(.46, .17, .13))
    M["lamina"] = [(0, G), (1, b1, "io"), (3, b2, "out"), (6, b3, "io"), (8, bt, "io"), (9, b4, "in"), (10, b5, "out3"), (11, b6, "out"), (14, add(b6, ch=(0, -1, 0)), "io"), (16, b7, "io"), (18, b8, "io"), (20, G, "io")]
    # GANCHO (baixo + soco forte): a espada sai de perto do chão e sobe até apontar para o céu, com as pernas esticando
    u1 = D(CR, pel=(-.02, 0, CR["pel"][2] - .015), pr=(6, 22, 0), ch=(-4, 20, 0), hd=(0, -30, 0), hr=(.12, -.44, .56), er=(-.8, -.6, .2), wr=(0, 27, 0))
    u2 = D(mix(CR, G, .5), pr=(14, 12, 0), ch=(14, 8, 0), hd=(-18, -14, 0), hr=(.60, -.26, .98), er=(-.1, -.7, -.7), wr=(0, 8, 0), fl=(.52, .17, .11))
    u3 = D(G, pel=(.10, 0, .85), pr=(12, -4, 0), ch=(14, -8, 0), hd=(-14, 6, 0), hr=(.50, -.22, 1.60), er=(.4, -.8, -.4), wr=(0, 0, 0), hl=(.20, .26, 1.10), fl=(.50, .17, .10))
    u4 = D(u3, pel=(.08, 0, .90), pr=(10, -8, 0), ch=(10, -12, 0), hd=(-12, 10, 0), hr=(.22, -.24, 1.90), er=(.5, -.9, 0), wr=(0, 10, 0), ftr=(24, 10, 0), tor=8.0)
    M["gancho"] = [(0, CR), (1, u1, "out"), (2, u2, "in"), (3, u3, "lin"), (4, u4, "out"), (5, add(u4, ch=(0, -2, 0), pel=(0, 0, .004)), "io"), (6, D(u3, pel=(.06, 0, .85), hr=(.50, -.24, 1.44)), "io"), (7, D(mix(u2, G, .5), pel=(.04, 0, .82), hr=(.54, -.30, 1.16)), "io"), (8, mix(u2, G, .85), "io"), (9, G, "io")]
    # ENTRADA: o tronco paira, as peças chegam uma a uma (ver CHEGA), ele cai em pé e ergue a espada
    i0 = D(G, pel=(0, 0, 1.12), pr=(8, 2, 0), ch=(6, 6, 0), hd=(-6, -26, 0), fl=(.16, .18, .30), ftl=(-6, 14, 0), kl=(1, .2, 0), fr=(-.12, -.20, .27), ftr=(12, 20, 0), tor=0.0, kr=(1, -.3, 0), hr=(.18, -.52, 1.02), er=(-.6, -.8, 0), hl=(.30, .42, 1.08), el=(-.4, .9, 0))
    i1 = D(i0, hd=(-6, 0, 0), ch=(6, -6, 0), pel=(0, 0, 1.16)); i2 = D(CR, pel=(.02, 0, .52), pr=(10, 24, 0), fl=(.36, .18, .10), hr=(.16, -.44, .60), hl=(.44, .22, .66))
    i3 = D(G, pel=(.0, 0, .88), pr=(12, -6, 0), ch=(10, -10, 0), hd=(-12, 6, 0), fl=(.32, .18, .10), fr=(-.28, -.21, .10), ftr=(26, 4, 0), tor=0.0, hr=(.16, -.36, 1.88), er=(.3, -.9, -.1), wr=(0, 24, 0), hl=(.36, .34, 1.02), el=(-.6, .8, 0))
    M["intro"] = [(0, i0), (6, add(i0, pel=(0, 0, .02)), "io"), (11, i0, "io"), (13, i1, "io"), (15, i2, "in"), (16, add(i2, pel=(0, 0, -.03)), "out"), (18, i3, "io"), (22, add(i3, ch=(0, -2, 0), pel=(0, 0, .004)), "io"), (25, G, "io")]
    # VITÓRIA: a espada para o céu e o Aurilo ruge
    v1 = D(i3, pel=(0, 0, .91), hr=(.12, -.34, 1.94), hl=(.30, .36, 1.44), el=(-.4, .8, -.5), hd=(-14, 10, 0))
    M["victory"] = [(0, G), (4, D(mix(G, i3, .5), pel=(0, 0, .78)), "io"), (8, v1, "out"), (13, add(v1, ch=(0, -3, 0), hd=(0, 3, 0), pel=(0, 0, .006)), "io"), (18, v1, "io"), (22, add(v1, ch=(0, -2, 0)), "io")]
    # APANHAR AGACHADO: o tronco vai para trás e as pernas ficam dobradas
    hc = D(CR, pel=(CR["pel"][0] - .07, 0, CR["pel"][2] + .01), pr=(10, 2, 0), ch=(8, -12, 0), hd=(-6, -26, 0), hr=(-.02, -.42, .70), hl=(.20, .24, .86))
    M["crouch_hit"] = [(0, CR), (1, mix(CR, hc, .6), "lin"), (2, hc, "out"), (3, mix(hc, CR, .32), "io"), (4, mix(hc, CR, .65), "io"), (5, mix(hc, CR, .9), "io"), (6, CR, "io")]
    # CORRIDINHA: o corpo mergulha e o pé de trás empurra; para trás, é o da frente que empurra
    f1 = D(G, pel=(.09, 0, .775), pr=(14, 22, 0), ch=(8, 16, 0), hd=(-10, -34, 0), fl=(.54, .17, .15), ftl=(-8, 16, 0), fr=(-.36, -.20, .17), ftr=(24, 40, 0), tor=36.0, hr=(.06, -.42, .88), hl=(.42, .14, 1.10))
    f2 = D(f1, pel=(.13, 0, .765), fl=(.60, .17, .11), ftl=(-8, 4, 0), fr=(-.38, -.20, .21), ftr=(24, 52, 0), tor=44.0)
    M["dash_fwd"] = [(0, f1), (1, f2, "out"), (2, add(f2, pel=(-.01, 0, .005)), "lin"), (3, mix(f2, G, .6), "io")]
    t1 = D(G, pel=(-.10, 0, .785), pr=(12, 0, 0), ch=(6, 2, 0), hd=(-8, -4, 0), fl=(.26, .17, .16), ftl=(-8, 18, 0), fr=(-.46, -.20, .13), ftr=(24, 10, 0), tor=0.0, hr=(.24, -.40, .94), hl=(.40, .14, 1.16))
    t2 = D(t1, pel=(-.14, 0, .775), fl=(.22, .17, .12), ftl=(-8, 8, 0), fr=(-.52, -.20, .12))
    M["dash_back"] = [(0, t1), (1, t2, "out"), (2, add(t2, pel=(.01, 0, .005)), "lin"), (3, mix(t2, G, .6), "io")]
    # CAIR E LEVANTAR: as mãos são cabeças de fera e o joelho é grosso; como estavam na pose do Vaelor, levantavam o corpo inteiro do chão
    def deita(P):
        z = P["pel"][2]; k = max(0.0, min(1.0, (.60 - z) / .30)); u = max(0.0, .50 - z) * max(0.0, min(1.0, (z - .24) / .08)); return add(P, pel=(0, 0, u), hl=(0, 0, .19 * k + u), hr=(0, 0, .13 * k + u))
    for a in ("knockdown", "getup"): M[a] = [(q, deita(P), *e) for q, P, *e in M[a]]
    # agachado: a joelheira é mais grossa que o joelho do Vaelor e furava o chão; o quadril e as mãos sobem e os pés ficam
    for a in M:
        if a != "knockdown": M[a] = [(q, ergue(P), *e) for q, P, *e in M[a]]
    return M


EXTRA = {"walk_fwd": andar(G, False, .25, .09, 24.0, 5), "walk_back": andar(G, True, .25, .08, 26.0)}
PROPS = {"special": {"evento": {"lancar": 5}}, "lamina": {"evento": {"lancar": 10}}, "intro": {"chao": "livre"}}

# mandíbula: {ação: {osso: [(quadro, graus aberta)]}}. A do pé esquerdo (boca_pl) nunca abre: ele é o pé da frente, e a boca aberta batia no chão;
# pelo mesmo motivo a do direito fica fechada na rasteira
BOCAS = {"gancho": {"boca_l": [(1, 0), (3, 36), (5, 30), (8, 0)]}, "jab": {"boca_l": [(0, 0), (1, 40), (2, 34), (3, 0)]}, "crouch_punch": {"boca_l": [(0, 0), (1, 40), (2, 34), (3, 0)]}, "kick_front": {"boca_pr": [(1, 0), (2, 38), (3, 34), (4, 4), (5, 0)]},
         "special": {"boca_l": [(0, 0), (1, 36), (4, 40), (5, 40), (10, 0)]}, "lamina": {"boca_l": [(1, 0), (3, 26), (8, 30), (10, 0)]},
         "intro": {"boca_l": [(16, 0), (18, 38), (22, 38), (25, 0)]}, "victory": {"boca_l": [(5, 0), (8, 40), (18, 36), (22, 40)]}}
# entrada: osso -> (quadro em que encaixa, de onde vem: frente e cima, em metros)
CHEGA = {"thigh_r": (4, -1.5, -.25), "thigh_l": (6, 1.6, -.2), "upperarm_l": (8, 1.7, .5), "upperarm_r": (10, -1.6, .8), "fita": (12, -1.4, .3)}
VOO = 3               # quadros de voo de cada peça


# asas: 0 = abertas para trás, 1 = deitadas nas costas. Sem isso ele caía em cima delas e o corpo ficava no ar
ASAS = {"knockdown": [(0, 0), (3, .5), (7, 1)], "getup": [(0, 1), (2, .85), (5, .3), (8, 0)]}
DEITADO = {"knockdown": (9, 14), "getup": (0, 1)}      # quadros em que a espada descansa no chão


def no_chao(arm, nome, n):
    """altura de cada quadro: quem encosta no chão é o corpo. A espada, as asas e as fitas não levantam ninguém; a espada que furaria o chão gira no punho"""
    import bpy, numpy as np
    from mathutils import Matrix, Vector
    PB = arm.pose.bones; sc = bpy.context.scene; livre = nome.startswith("jump") or nome == "intro"; C, E = {}, []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.name.startswith(("asa", "elitro", "cst_")): continue
        b = o.vertex_groups[0].name; I = arm.data.bones[b].matrix_local.inverted() @ arm.matrix_world.inverted() @ o.matrix_world; v = np.array([I @ x.co for x in o.data.vertices]); E.append(v) if o.name.startswith("esp_") else C.setdefault(b, []).append(v)
    C = {b: np.concatenate(v) for b, v in C.items()}; E = np.concatenate(E); alto = lambda b, v: v @ np.array(PB[b].matrix)[2, :3] + PB[b].matrix[2][3]
    for g in range(n):
        sc.frame_set(1 + 2 * g); dz = 0 if livre else -min(alto(b, v).min() for b, v in C.items())
        PB["pelvis"].matrix = Matrix.Translation((0, 0, dz)) @ PB["pelvis"].matrix; PB["pelvis"].keyframe_insert("location", frame=1 + 2 * g, group="pelvis"); bpy.context.view_layer.update()
        if livre: continue
        m = PB["hand_r"]; X = E @ np.array(m.matrix)[:3, :3].T; z0 = m.head.z; d = PB["arma"].head - m.head; ex = np.cross(np.array(d), [0, 0, 1.]); ex /= np.linalg.norm(ex) + 1e-9; z = lambda a: z0 + (X @ np.array(Matrix.Rotation(math.radians(a), 3, Vector(ex))).T)[:, 2].min()
        cai = nome in DEITADO and DEITADO[nome][0] <= g <= DEITADO[nome][1]
        if z(0) >= .004 and not cai: continue
        a = 0
        if z(0) < .004: a = next((k for k in range(1, 80) if z(k) >= .004), 80)
        else: a = -next((k for k in range(1, 60) if z(-k) < .004), 1) + 1
        if a: c = Matrix.Translation(m.head); m.matrix = c @ Matrix.Rotation(math.radians(a), 4, Vector(ex)) @ c.inverted() @ m.matrix; m.keyframe_insert("rotation_quaternion", frame=1 + 2 * g, group="hand_r"); print("ESPADA %-12s quadro %2d gira %d graus" % (nome, g, a))


def apoia(PB, pecas, osso):
    """o pé é uma cabeça de fera, mais comprida que um pé: gira o tornozelo até o focinho apoiar em z=0 em vez de furar o chão e empurrar o corpo para cima.
    pecas = [(osso, vértices em repouso no espaço do osso)]. Não mexe na posição do tornozelo, então os ossos que acertam o golpe ficam onde estavam.
    Serve também para a mão que apoia na rasteira"""
    import numpy as np
    from mathutils import Matrix
    pe = PB[osso]; A = np.array(pe.head); X = np.concatenate([v @ np.array(PB[o].matrix)[:3, :3].T + np.array(PB[o].matrix)[:3, 3] for o, v in pecas[osso]]) - A
    if X[:, 2].min() + A[2] >= -.001: return
    baixo = X[X[:, 2].argmin()]; s = 1 if baixo[1] > 0 else -1; melhor = (-9, 0)      # sobe o lado que está furando
    for g in range(1, 71):
        a = math.radians(g * s); z = float((X[:, 1] * math.sin(a) + X[:, 2] * math.cos(a)).min()) + float(A[2]); melhor = max(melhor, (z, a))
        if z >= -.001: melhor = (z, a); break
    c = Matrix.Translation(pe.head); pe.matrix = c @ Matrix.Rotation(melhor[1], 4, "X") @ c.inverted() @ pe.matrix


def depois(arm, feitas):
    """mandíbulas, fitas que balançam com o corpo, punho que sai voando e as peças da entrada"""
    import bpy, numpy as np
    from mathutils import Vector, Quaternion
    sc = bpy.context.scene; PB = arm.pose.bones; RQ = {b.name: b.matrix_local.to_quaternion() for b in arm.data.bones}
    lerp = lambda K, g: K[0][1] if g <= K[0][0] else next((a + (b - a) * (g - x) / (y - x) for (x, a), (y, b) in zip(K, K[1:]) if g <= y), K[-1][1])
    fitas = [[PB["fita%d_%d" % (i, j)] for j in range(4)] for i in range(3)]; ang0 = [[math.atan2((b.bone.tail_local - b.bone.head_local).z, (b.bone.tail_local - b.bone.head_local).y) for b in F] for F in fitas]
    LEVE = (.70, .55, .44, .36); BOCA_DE = {"foot_l": "boca_pl", "foot_r": "boca_pr", "hand_l": "boca_l"}; pecas = {b: [] for b in BOCA_DE}
    for o in bpy.data.objects:
        if o.type == "MESH":
            for pai, boca in BOCA_DE.items():
                for b in (pai, boca):
                    if b in o.vertex_groups: I = arm.data.bones[b].matrix_local.inverted() @ arm.matrix_world.inverted() @ o.matrix_world; pecas[pai].append((b, np.array([I @ v.co for v in o.data.vertices])))
    for nome in feitas:
        act = bpy.data.actions[nome]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]; n = (int(round(act.frame_range[1])) + 1) // 2; volta = nome in ("idle", "walk_fwd", "walk_back", "crouch")
        for osso in ("boca_l", "boca_pr", "boca_pl"):      # toda ação grava as três, senão a boca fica como a ação anterior deixou
            K = BOCAS.get(nome, {}).get(osso, [(0, 0)])
            for g in range(n): PB[osso].rotation_quaternion = Quaternion((1, 0, 0), -math.radians(lerp(K, g))); PB[osso].keyframe_insert("rotation_quaternion", frame=1 + 2 * g, group=osso)
        for g in range(n):
            sc.frame_set(1 + 2 * g)
            for b in ("foot_l", "foot_r") + (("hand_l",) if nome == "crouch_kick" else ()): apoia(PB, pecas, b); PB[b].keyframe_insert("rotation_quaternion", frame=1 + 2 * g, group=b)
        for l, n_ in ((-1, "asa_l"), (1, "asa_r")):      # como as bocas: toda ação grava, para não herdar a pose da anterior
            for g in range(n): PB[n_].rotation_mode = "QUATERNION"; PB[n_].rotation_quaternion = Quaternion((0, 1, 0), math.radians(78 * l * lerp(ASAS.get(nome, [(0, 0)]), g))); PB[n_].keyframe_insert("rotation_quaternion", frame=1 + 2 * g, group=n_)
        act["chao"] = "livre"; no_chao(arm, nome, n)
        # onde está a base das fitas em cada quadro do jogo
        base = []
        for g in range(n): sc.frame_set(1 + 2 * g); m = PB["spine_01"].matrix; q = m.to_quaternion() @ RQ["spine_01"].inverted(); y = q @ Vector((0, 1, 0)); base.append((fitas[1][0].head.copy(), math.atan2(y.z, y.y)))
        A = [[a + base[0][1] * .3 for a in F] for F in ang0]
        for g in range(-3 * n if volta else -8, n):
            gg = g % n if volta else max(g, 0); ant = (gg - 1) % n if volta else max(gg - 1, 0); v = (base[gg][0] - base[ant][0]) if g > -8 or volta else Vector((0, 0, 0)); fase = math.tau * gg / n if volta else math.tau * g / 15
            for i in range(3):
                z = base[gg][0].z + (.0, .0, -.02)[i]; pai = base[gg][1]
                for j in range(4):
                    b = fitas[i][j]; alvo = ang0[i][j] + .20 * math.sin(fase - j * 1.15 + i * .8) * (.5 + .3 * j); vx, vz = math.cos(alvo) - v.y * 5.5, math.sin(alvo) - v.z * 5.5; al = math.atan2(vz, vx); al = max(-1.5, min(1.7, al))
                    A[i][j] += (al - A[i][j]) * LEVE[j]; L = b.bone.length
                    if z + math.sin(A[i][j]) * L < .05: A[i][j] = math.asin(max(-1, min(1, (.05 - z) / L)))      # não entra no chão
                    z += math.sin(A[i][j]) * L
                    if g >= 0: b.rotation_quaternion = Quaternion((1, 0, 0), A[i][j] - ang0[i][j] - pai); b.keyframe_insert("rotation_quaternion", frame=1 + 2 * g, group=b.name)
                    pai = A[i][j] - ang0[i][j]
        # o punho sai no quadro 6 e outro se encaixa no 11
        if nome == "special":
            for g in range(n): e = .001 if 6 <= g <= 10 else (1.22 if g == 11 else 1.0); PB["hand_l"].scale = (e, e, e); PB["hand_l"].keyframe_insert("scale", frame=1 + 2 * g, group="hand_l")
            PB["hand_l"].scale = (1, 1, 1)
        if nome == "intro":
            for peca, (q0, f, u) in CHEGA.items():
                for osso in (["fita%d_0" % i for i in range(3)] if peca == "fita" else [peca]):
                    pb = PB[osso]
                    for g in range(n):
                        sc.frame_set(1 + 2 * g); k = max(0.0, min(1.0, (q0 - g) / VOO)); e = 1.0 if g > q0 - VOO else .001; q = pb.parent.matrix.to_quaternion() @ (RQ[pb.parent.name].inverted() @ RQ[osso])
                        pb.scale = (e, e, e); pb.location = q.inverted() @ Vector((0, -f * k, u * k)) if e == 1.0 else (0, 0, 0)
                        pb.keyframe_insert("scale", frame=1 + 2 * g, group=osso); pb.keyframe_insert("location", frame=1 + 2 * g, group=osso)
                    pb.scale = (1, 1, 1); pb.location = (0, 0, 0)
