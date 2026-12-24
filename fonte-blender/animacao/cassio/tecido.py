"""Tecido do CÁSSIO: simula o sobretudo e a gravata e grava o resultado em ossos (dá para abrir e mexer no Blender).
O casaco é um lençol só de partículas com massa (dinâmica por posições), de uma beira da frente até a outra, passando pelas costas.
O alto é preso no peito; daí para baixo o corpo vai soltando o pano aos poucos, sem uma linha onde "começa a saia". O fio não estica,
o pano resiste a dobrar, pesa, pega vento e bate no tronco, nas pernas e no chão.
Também cria uma ação para cada animação do jogo, com as poses recuperadas pelo poses.py.
uso: python tecido.py <modelo.blend> <poses1.npz,poses2.npz,...> <saida.blend> [ações] [pasta com simulações prontas]
O modelo pode ser o ../../modelos/cassio_casaco.blend, que já passou por aqui: aí só refaz a simulação com as poses novas.
Com a pasta, cada ação simulada fica guardada: dá para simular em vários processos e juntar tudo num .blend só."""
import bpy, sys, os, math
import numpy as np
from mathutils import Matrix
from bpy_extras.anim_utils import action_ensure_channelbag_for_slot
ent, pz, sai = sys.argv[1:4]; SO = set(sys.argv[4].split(",")) if len(sys.argv) > 4 and sys.argv[4] else None
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); ESC = arm.scale[0]; I = np.interp
POSE = {}
for f in pz.split(","):
    z = np.load(f); OSSOS = [str(b) for b in z["ossos"]]
    for k in z.files:
        if k.endswith("|L"): POSE[k[:-2]] = (z[k], z[k[:-1] + "T"])
IX = {b: i for i, b in enumerate(OSSOS)}; NC, NL = (int(x) for x in arm["grade_dim"]); PR = 2
PROPS = {a.name: {k: (v.to_dict() if hasattr(v := a[k], "to_dict") else v) for k in a.keys()} for a in bpy.data.actions}
for b in list(bpy.data.actions): bpy.data.actions.remove(b)
REFAZ = "pano_0_0" in arm.data.bones      # modelo que já passou por aqui (modelos/cassio_casaco.blend): ossos e pesos do pano prontos, só simula de novo com as poses dadas
bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT")
for b in [b for b in arm.data.edit_bones if b.name.startswith("solto_")]: arm.data.edit_bones.remove(b)
GC = np.array(arm["grade_casaco"]).reshape(NL, NC, 3); ZL = GC[:, 0, 2]; TOR = arm["grade_ossos"].split(","); WT = np.array(arm["grade_pesos"]).reshape(NL * NC, len(TOR))
PRENDE = np.repeat(I(ZL, [1.0, 1.07, 1.14, 1.21, 1.28, 1.33], [0, .012, .05, .16, .40, 1.0]), NC)[:, None]      # quanto o corpo segura cada altura do pano por passo
og = bpy.data.objects["gravata"]; Pg = np.array([v.co for v in og.data.vertices]); ZG = np.linspace(Pg[:, 2].max(), Pg[:, 2].min(), 7); CG = np.array([[0, Pg[np.argsort(np.abs(Pg[:, 2] - z))[:4], 1].mean(), z] for z in ZG])
NOVOS = []
def osso(n, p, pai):
    if REFAZ: NOVOS.append(n); return
    b = arm.data.edit_bones.new(n); b.head = p; b.tail = p + np.array([0, 0, -.03]); b.parent = arm.data.edit_bones[pai]; b.use_connect = False; NOVOS.append(n)
for j in range(NL):
    for i in range(NC): osso("pano_%d_%d" % (j, i), GC[j, i], "pelvis")
for j in range(2, 7): osso("pano_g_%d" % j, CG[j], "spine_03")
bpy.ops.object.mode_set(mode="OBJECT")
# ---- pesos do pano: cada vértice do casaco segue as partículas em volta, com os coeficientes de uma spline cúbica (por isso dobra liso)
def bases(n, us):
    """pesos dos n pontos de controle em cada parâmetro de us (0..n-1), passando pelas pontas"""
    W = np.zeros((len(us), n))
    for a, u in enumerate(us):
        k = min(int(u), n - 2); f = u - k; w = [(1-f)**3/6, (3*f**3-6*f*f+4)/6, (-3*f**3+3*f*f+3*f+1)/6, f**3/6]
        for o, x in zip((-1, 0, 1, 2), w):
            q = k + o
            if q < 0: W[a, 0] += 2 * x; W[a, 1] -= x
            elif q >= n: W[a, n - 1] += 2 * x; W[a, n - 2] -= x
            else: W[a, q] += x
    return np.maximum(W, 0) / np.maximum(W, 0).sum(1, keepdims=True)
def normais(G):
    N = np.cross(np.gradient(G, axis=-2), np.gradient(G, axis=-3)); return N / (np.linalg.norm(N, axis=-1, keepdims=True) + 1e-9)
SINAL = np.sign((normais(GC)[NL // 2, NC // 2] * (GC[NL // 2, NC // 2] * [1, 1, 0])).sum()); ALTO = np.repeat(ZL > .97, NC)
ob = bpy.data.objects["sobretudo"]; me = ob.data; nv = len(me.vertices); le = lambda a: (lambda z: (me.attributes[a].data.foreach_get("value", z), z)[1])(np.zeros(nv, np.float32))
WU, WV, PW = bases(NC, le("pano_u")), bases(NL, le("pano_v")), le("pano_w")
for v in [] if REFAZ else np.where(PW > 1e-3)[0]:      # o que era do corpo passa para o pano, na medida de "pano_w"
    for g in me.vertices[v].groups: g.weight *= 1 - PW[v]
for j in range(0 if REFAZ else NL):
    for i in range(NC):
        w = WV[:, j] * WU[:, i] * PW; g = ob.vertex_groups.new(name="pano_%d_%d" % (j, i))
        for v in np.where(w > 1e-4)[0]: g.add([int(v)], float(w[v]), "REPLACE")
ob["solto"] = 1
for g in list(og.vertex_groups): og.vertex_groups.remove(g)
WG = bases(7, np.linspace(0, 6, 60))
for j in range(7):
    g = og.vertex_groups.get("spine_03" if j < 2 else "pano_g_%d" % j) or og.vertex_groups.new(name="spine_03" if j < 2 else "pano_g_%d" % j)
    for v, p in enumerate(Pg):
        w = WG[min(59, max(0, int(round((ZG[0] - p[2]) / (ZG[0] - ZG[-1]) * 59)))), j]
        if w > 1e-4: g.add([v], float(w), "ADD")
og["solto"] = 1
# ---- cinemática (igual à do poses.py), já no espaço do esqueleto
BS = arm.data.bones; PAI = [IX[BS[b].parent.name] if b in BS and BS[b].parent else -1 for b in OSSOS]; VIVO = [i for i, b in enumerate(OSSOS) if b in BS]
R0 = {i: np.array(BS[OSSOS[i]].matrix_local) for i in VIVO}
def fk(L, tr):
    G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[i] if p < 0 else np.linalg.inv(R0[p]) @ R0[i]) @ L[i]
        if OSSOS[i] == "pelvis": m = (G[p] if p >= 0 else np.eye(4)) @ m; m = m.copy(); m[:3, 3] += tr
        elif p >= 0: m = G[p] @ m
        G[i] = m
    return G
def rigido(M):
    U, _, Vt = np.linalg.svd(M[:3, :3]); R = U @ Vt; T = np.eye(4); T[:3, :3] = R; T[:3, 3] = M[:3, 3]; return T
def mistura(A, C, u):      # interpola duas matrizes rígidas (os passos são pequenos: média + ortonormalização basta)
    M = A * (1 - u) + C * u; return rigido(M)
def mistura_tudo(A, C, u): return {b: mistura(A[b], C[b], u) for b in A}
USO = ["pelvis", "spine_01", "spine_02", "clavicle_l", "clavicle_r", "spine_03", "neck_01", "head", "thigh_l", "thigh_r", "calf_l", "calf_r", "foot_l", "foot_r", "ball_l", "ball_r", "hand_l", "hand_r", "middle_01_l", "middle_01_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"]
# raios medidos por fora da calça e do sapato, não da perna
CAPS = [("thigh_l", "calf_l", .108, .104), ("thigh_r", "calf_r", .108, .104), ("calf_l", "foot_l", .106, .114), ("calf_r", "foot_r", .106, .114), ("foot_l", "ball_l", .082, .062), ("foot_r", "ball_r", .082, .062), ("pelvis", "spine_01", .140, .140)]
# braço e mão ficam por fora do casaco: o pano recua para o lado do corpo em vez de deixar entrar
MAOS = [("lowerarm_%s" % l, "hand_%s" % l, .066, .058) for l in "lr"] + [("hand_%s" % l, "middle_01_%s" % l, .056, .056) for l in "lr"]
# ---- malha de ligações: fio (não estica), diagonal (cisalha) e pulo de um (resiste a dobrar)
def ligas(G):
    L = []; id_ = lambda j, i: j * NC + i
    for j in range(NL):
        for i in range(NC):
            for dj, di, k in ((0, 1, 1.0), (1, 0, 1.0), (1, 1, .45), (1, -1, .45), (0, 2, .035), (2, 0, .14)):
                a, b = j + dj, i + di
                if 0 <= a < NL and 0 <= b < NC: L.append((id_(j, i), id_(a, b), np.linalg.norm(G[j, i] - G[a, b]), k))
    L = np.array(L); cores = []      # separa em grupos sem partícula repetida, para resolver cada grupo de uma vez
    for x in L:
        for c in cores:
            if x[0] not in c[0] and x[1] not in c[0]: c[0].update(x[:2]); c[1].append(x); break
        else: cores.append(({x[0], x[1]}, [x]))
    return [(np.array([y[0] for y in c], int), np.array([y[1] for y in c], int), np.array([y[2] for y in c]), np.array([y[3] for y in c])) for _, c in cores]
LG = ligas(GC)
G9 = 9.8
# vento de cada ação (m/s, x = para trás do lutador é +y; z para cima): é o ar que ele corta, porque o jogo move o boneco e a animação fica parada
def vento(a, k, n):
    q = k / max(1, n - 1); v = np.array([0., .35, 0.])
    if a == "walk_fwd": v[1] = 1.5
    elif a == "walk_back": v[1] = -1.0
    elif a == "dash_fwd": v[1] = 5.0
    elif a == "dash_back": v[1] = -4.2
    elif a == "jump": v[1] = .8; v[2] = I(q, [0, .25, .5, .8, 1], [-2.6, -1.6, 1.0, 2.7, 3.1])
    elif a in ("jump_kick", "jump_punch"): v[1] = 1.0; v[2] = I(q, [0, .3, 1], [.6, 1.7, 2.7])
    elif a in ("hit_high", "hit_low"): v[1] = I(q, [0, .25, .7, 1], [-1.0, -3.4, -1.0, .2])
    elif a == "knockdown": v[1] = I(q, [0, .3, .6, 1], [-3.5, -3.5, -.6, 0]); v[2] = I(q, [0, .25, .5, .6, 1], [-.5, 1.6, 2.6, 0, 0])
    elif a in ("intro", "victory", "special"): v[1] = 1.3
    return v
def simula(nome, L, T):
    n = len(L); GF = [fk(L[k], T[k]) for k in range(n)]; laco = bool(PROPS.get(nome, {}).get("loop", nome in ("idle", "walk_fwd", "walk_back", "crouch", "passinho")))
    E = [{b: rigido(g[IX[b]]) for b in USO} for g in GF]; dur = {"jab": .050, "crouch_punch": .050, "cross": .055, "kick_front": .055, "kick_round": .060, "dash_fwd": .055, "dash_back": .055}.get(nome, 1 / 15)
    SUB = 10; dt = dur / SUB; IP = {b: np.linalg.inv(rigido(R0[IX[b]])) for b in USO}
    hom = lambda P: np.c_[P, np.ones(len(P))]; HG = hom(GC.reshape(-1, 3))
    def corpo(e): return sum(WT[:, i:i + 1] * (HG @ (e[b] @ IP[b]).T)[:, :3] for i, b in enumerate(TOR))      # onde o pano estaria se fosse colado no corpo
    e0 = E[0]; X = {"c": corpo(e0)}; VEL = {"c": np.zeros((NL * NC, 3))}; Xg = (hom(CG) @ (e0["spine_03"] @ IP["spine_03"]).T)[:, :3]; Vg = np.zeros_like(Xg); Lg = np.linalg.norm(np.diff(CG, axis=0), axis=1)
    rg = np.random.default_rng(abs(hash(nome)) % 1000 if False else len(nome) * 7)
    def passo(e, ea, ven, t):
        """um subpasso: e = pose agora, ea = pose antes"""
        cap = [(e[a][:3, 3], e[b][:3, 3], r0, r1) for a, b, r0, r1 in CAPS]
        def bate(P, folga=0.0):
            for a, b, r0, r1 in cap:
                ax = b - a; q = np.clip((P - a) @ ax / (ax @ ax), 0, 1)[:, None]; c = a + ax * q; D = P - c; d = np.linalg.norm(D, axis=1, keepdims=True); r = r0 + (r1 - r0) * q + folga; m = (d < r)[:, 0]
                if m.any(): P[m] = c[m] + D[m] / np.maximum(d[m], 1e-6) * r[m]
            P[:, 2] = np.maximum(P[:, 2], .014); return P
        dq = e["pelvis"][:3, 3] - ea["pelvis"][:3, 3]
        if True:
            x, v = X["c"], VEL["c"]; q = x.reshape(NL, NC, 3); N = normais(q).reshape(-1, 3); alvo = corpo(e); NA = normais(alvo.reshape(NL, NC, 3)).reshape(-1, 3) * SINAL
            raj = np.array([0, .30 * math.sin(t * 5.1), 0]) + np.array([.22, .12, .10]) * np.sin(t * 7.3 + np.arange(len(x)) * .61)[:, None]     # rajada leve, desigual pelo pano
            rel = ven + raj - v; pn = (rel * N).sum(1, keepdims=True); f = N * pn * 4.6 + rel * .60; f[:, 2] -= G9      # o vento empurra mais o pano que está de frente para ele
            v = (v + f * dt) * .986; p = x + v * dt + dq * .30 * np.repeat(I(-ZL, [-1.14, -.44], [.9, .0]), NC)[:, None]; k = PR * NC; p[:k] = alvo[:k]
            w = np.ones(len(p)); w[:k] = 0
            for it in range(16):
                for a, b, L0, kk in LG:
                    d = p[b] - p[a]; l = np.linalg.norm(d, axis=1); W = w[a] + w[b]; c = np.where(W > 0, (l - L0) / np.maximum(l, 1e-6) / np.maximum(W, 1e-6) * kk, 0)[:, None] * d; p[a] += c * w[a][:, None]; p[b] -= c * w[b][:, None]
                if it % 2 or it == 15:
                    d = ((p - alvo) * NA).sum(1); m = (d < -.010) & ALTO; p[m] -= NA[m] * (d[m] + .010)[:, None]; p[k:] = bate(p[k:], .016)      # o tronco segura o pano por dentro; a folga cobre o que a superfície lisa corta entre duas partículas
                    NO = N * SINAL
                    for a, b, r0, r1 in [] if nome == "passinho" else [m for m in MAOS if nome != "special" or m[0][-1] == "l"]:      # no especial a direita entra no casaco de propósito, para sacar a arma
                        a, b = e[a][:3, 3], e[b][:3, 3]; ax = b - a; qq = np.clip((p - a) @ ax / (ax @ ax), 0, 1)[:, None]; D = p - a - ax * qq; s_ = (D * NO).sum(1); lado = np.linalg.norm(D - NO * s_[:, None], axis=1); rr = (r0 + (r1 - r0) * qq)[:, 0] + .012; m = (lado < rr) & (s_ < .06); m[:k] = False
                        if m.any(): f_ = s_[m] + np.sqrt(rr[m] ** 2 - lado[m] ** 2); f_ = np.clip(f_, 0, .03); p[m] -= NO[m] * f_[:, None]
            p += (alvo - p) * PRENDE
            nv = (p - x) / dt; sp = np.linalg.norm(nv, axis=1, keepdims=True); VEL["c"] = nv * np.minimum(1, 7.0 / np.maximum(sp, 1e-6)); X["c"] = p
        # gravata: corrente presa no nó; bate no peito
        M = e["spine_03"] @ IP["spine_03"]; alvo = (hom(CG) @ M.T)[:, :3]; frente = M[:3, :3] @ np.array([0, -1, 0]); x = Xg; rel = ven * .8 + np.array([0, .25 * math.sin(t * 6), 0]) - Vg; nonlocal_v = (Vg + (rel * 1.5 + np.array([0, 0, -G9 * 2.0])) * dt) * .975; p = x + nonlocal_v * dt; p[:2] = alvo[:2]
        for _ in range(12):
            for j in range(1, 6):
                d = p[j + 1] - p[j]; l = np.linalg.norm(d); c = d * (l - Lg[j]) / max(l, 1e-6)
                if j == 1: p[2] -= c
                else: p[j] += c * .5; p[j + 1] -= c * .5
            for j in range(1, 5):      # não dobra mais do que uma fita grossa dobraria
                d = p[j + 2] - p[j]; l = np.linalg.norm(d); m_ = .93 * (Lg[j] + Lg[j + 1])
                if l < m_: c = d * (l - m_) / max(l, 1e-6) * .5; p[j + 2] -= c; p[j] += c * (j > 1)
            f = ((p - alvo) @ frente); m = f < 0; p[m] -= frente * f[m][:, None]; p = np.where((f > .30)[:, None], p - frente * (f - .30)[:, None], p)
        X["g"] = p; v = (p - x) / dt; return p, v * np.minimum(1, 5.0 / np.maximum(np.linalg.norm(v, axis=1, keepdims=True), 1e-6))
    t = 0.0
    # veste antes de começar: o pano nasce com o corpo em pé (onde ele não atravessa nada) e só depois as pernas vão para a pose
    pe = {b: e0["pelvis"] @ IP["pelvis"] @ rigido(R0[IX[b]]) for b in USO}; X["c"] = corpo(pe); ant = pe
    for h in range(190):
        e = mistura_tudo(pe, E[0], min(1, max(0, (h - 15) / 90))); Xg, Vg = passo(e, ant, vento(nome, 0, n) if laco or nome.startswith("jump") else np.array([0, .35, 0.]), t); ant = e; t += dt
    R = []
    def volta(grava):
        nonlocal Xg, Vg, t
        for k in range(n):
            if k or laco:
                A, C = E[(k - 1) % n], E[k]; ant = A
                for h in range(1, SUB + 1):
                    e = {b: mistura(A[b], C[b], h / SUB) for b in USO}; Xg, Vg = passo(e, ant, vento(nome, k, n), t); ant = e; t += dt
            if grava: R.append({"c": X["c"].copy(), "g": Xg.copy()})
    if laco:
        for _ in range(1 if n > 30 else 2): volta(False)
    volta(True)
    if not laco and not nome.startswith('jump') and nome != 'knockdown':      # chega ao fim já caindo no lugar: o golpe seguinte começa dali
        for _ in range(110): Xg, Vg = passo(E[-1], E[-1], np.array([0, .35, 0.]), t); t += dt
        F_ = {'c': X['c'], 'g': Xg}; m = min(4, max(1, n // 2))
        for k in range(n - m, n):
            w = (k - (n - m) + 1) / m; w = w * w * (3 - 2 * w); dp = E[k]['pelvis'][:3, 3] - E[-1]['pelvis'][:3, 3]
            for s in 'cg': R[k][s] = R[k][s] * (1 - w) + (F_[s] + dp) * w
    if laco:      # emenda o fim no começo, sem pulo
        A = [dict(r) for r in R]; R.clear(); volta(True); m = min(4, n // 2)
        for k in range(m):
            w = (k + 1) / (m + 1)
            for s in "cg": A[k][s] = R[k][s] * (1 - w) + A[k][s] * w
        R = A
    return GF, R
def quadro_local(P):      # base (tangente, normal) de cada partícula, para o osso também girar
    N = normais(P); T = np.gradient(P, axis=-3); T /= np.linalg.norm(T, axis=-1, keepdims=True) + 1e-9; Bn = np.cross(N, T); Bn /= np.linalg.norm(Bn, axis=-1, keepdims=True) + 1e-9; N = np.cross(T, Bn); return np.stack([Bn, T, N], -1)
Q0 = quadro_local(GC); REST = {b: np.array(BS[b].matrix_local) for b in NOVOS}; arm.animation_data_create()
def grava(nome, L, T, GF, R):
    a = bpy.data.actions.new(nome); a.use_fake_user = True; sl = a.slots.new("OBJECT", "Armature"); cb = action_ensure_channelbag_for_slot(a, sl); n = len(L); fr = 1 + 2 * np.arange(n)
    for k, v in PROPS.get(nome, {}).items(): a[k] = v
    a["chao"] = "livre"; a["origem_zero"] = 1
    if nome in ("idle", "walk_fwd", "walk_back", "crouch", "passinho"): a["loop"] = True
    def curva(b, canal, i, y):
        f = cb.fcurves.new('pose.bones["%s"].%s' % (b, canal), index=i); f.keyframe_points.add(n); f.keyframe_points.foreach_set("co", np.stack([fr, y], 1).astype(np.float32).ravel()); f.keyframe_points.foreach_set("interpolation", np.ones(n, np.uint8)); f.update()
    def matriz(b, M):
        q = [Matrix(m).to_quaternion() for m in M]
        for k in range(1, n):
            if q[k].dot(q[k - 1]) < 0: q[k].negate()
        q = np.array([x[:] for x in q]); esc = np.linalg.norm(M[:, :3, :3], axis=1)
        for i in range(4): curva(b, "rotation_quaternion", i, q[:, i])
        if np.abs(M[:, :3, 3]).max() > 1e-6:
            for i in range(3): curva(b, "location", i, M[:, i, 3])
        if np.abs(esc - 1).max() > 1e-3:
            for i in range(3): curva(b, "scale", i, esc[:, i])
    for i in VIVO:
        M = L[:, i].copy()
        if OSSOS[i] == "pelvis":      # o deslocamento da bacia volta para o espaço local dela
            r = R0[i][:3, :3]
            for k in range(n):
                gp = GF[k][PAI[i]][:3, :3] if PAI[i] >= 0 else np.eye(3); rp = np.linalg.inv(R0[PAI[i]][:3, :3]) if PAI[i] >= 0 else np.eye(3); M[k, :3, 3] += np.linalg.inv(gp @ rp @ r) @ T[k]
        arm.pose.bones[OSSOS[i]].rotation_mode = "QUATERNION"; matriz(OSSOS[i], M)
    GP = np.array([g[IX["pelvis"]] for g in GF]); GS = np.array([g[IX["spine_03"]] for g in GF]); rp, rs = R0[IX["pelvis"]], R0[IX["spine_03"]]
    def solto(b, alvo, pai, rpai):
        M = np.array([np.linalg.inv(pai[k] @ np.linalg.inv(rpai) @ REST[b]) @ alvo[k] for k in range(n)]); arm.pose.bones[b].rotation_mode = "QUATERNION"; matriz(b, M)
    P = np.array([r["c"] for r in R]).reshape(n, NL, NC, 3); Q = np.array([quadro_local(p) for p in P])
    for j in range(NL):
        for i in range(NC):
            A = np.tile(np.eye(4), (n, 1, 1)); b = "pano_%d_%d" % (j, i)
            for k in range(n): A[k, :3, :3] = Q[k, j, i] @ Q0[j, i].T @ REST[b][:3, :3]
            A[:, :3, 3] = P[:, j, i]; solto(b, A, GP, rp)
    P = np.array([r["g"] for r in R])
    for j in range(2, 7):
        A = np.tile(np.eye(4), (n, 1, 1)); b = "pano_g_%d" % j
        for k in range(n):
            d = P[k, j] - P[k, j - 1]; d /= np.linalg.norm(d) + 1e-9; x = GS[k][:3, :3] @ np.linalg.inv(rs[:3, :3]) @ np.array([1., 0, 0]); x = x - d * (x @ d); x /= np.linalg.norm(x) + 1e-9; y = np.cross(d, x)      # base: largura, espessura, comprimento
            d0 = CG[j] - CG[j - 1]; d0 /= np.linalg.norm(d0); x0 = np.array([1., 0, 0]); y0 = np.cross(d0, x0); A[k, :3, :3] = np.stack([x, y, d], 1) @ np.stack([x0, y0, d0], 1).T @ REST[b][:3, :3]
        A[:, :3, 3] = P[:, j]; solto(b, A, GS, rs)
    return a
# pose só do retrato: a da entrada, com a cabeça reta (a action começa com "_": o render dos sprites pula)
if "intro" in POSE:
    L, T = POSE["intro"][0][:1].copy(), POSE["intro"][1][:1].copy(); g = fk(L[0], T[0]); h, p = IX["head"], PAI[IX["head"]]; gi = lambda x, z: np.array(Matrix.Rotation(math.radians(z), 3, "Z") @ Matrix.Rotation(math.radians(x), 3, "X"))
    alvo = gi(-3, -8) @ R0[h][:3, :3]; base = g[p][:3, :3] @ np.linalg.inv(R0[p][:3, :3]) @ R0[h][:3, :3]; L[0, h, :3, :3] = np.linalg.inv(base) @ alvo; POSE["_retrato"] = (np.repeat(L, 2, 0), np.repeat(T, 2, 0))
for nome, (L, T) in POSE.items():
    if SO and nome not in SO: continue
    arq = os.path.join(sys.argv[5], nome + ".npz") if len(sys.argv) > 5 else None
    if arq and os.path.exists(arq): GF = [fk(L[k], T[k]) for k in range(len(L))]; z = np.load(arq); R = [{s: z[s][k] for s in "cg"} for k in range(len(L))]
    else:
        GF, R = simula(nome, L, T)
        if arq: np.savez(arq, **{s: np.array([x[s] for x in R]) for s in "cg"})
    grava(nome, L, T, GF, R); Q = np.array([r["c"] for r in R]).reshape(-1, NL, NC, 3); est = max(np.linalg.norm(np.diff(Q, axis=x), axis=-1).max() / np.linalg.norm(np.diff(GC, axis=x - 1), axis=-1).max() for x in (1, 2)); print("PANO %-12s %2d quadros, fio mais esticado %.0f%%, ponto mais baixo %.3f" % (nome, len(L), 100 * est, Q[..., 2].min()), flush=True)
arm.animation_data.action = bpy.data.actions[0]; arm.animation_data.action_slot = bpy.data.actions[0].slots[0]; arm.location = (0, 0, 0)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sai), compress=True); print("TECIDO OK")
