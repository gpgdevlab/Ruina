"""A SERPENTE DO SAL (chefe de OSSARA): modelo, esqueleto e movimentos, tudo do zero. Não tem braço nem perna, então não sai do corpo dos outros.
uso: python serpente.py <saida.blend> <poses.npz>     (o npz só diz ao render quais ações existem e o tamanho delas)
O corpo é uma fila de N vértebras sobre uma curva de 12 pontos, do rabo (0) à cabeça (11). Cada pose é essa curva; o corpo atrasa em relação à cabeça.
Os ossos que o jogo procura (mão, pé, bacia...) são pontos presos no corpo: ver OSSOS. Olha para -y (na tela, direita); x negativo = lado da câmera."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from base import *
import marca_do_rei as MR
import serpente_poses as SP; from mathutils import Matrix
N = 48; X, Y, Z_ = np.eye(3)
RAIO = [.02, .09, .15, .19, .215, .225, .215, .20, .175, .15, .14]
raio = lambda u: np.interp(u, np.linspace(0, 1, len(RAIO)), RAIO)
OSSOS = dict(foot_l=.012, calf_l=.17, thigh_l=.34, thigh_r=.56, calf_r=.47, foot_r=.40, pelvis=.62, spine_01=.72, spine_03=.83, neck_01=.95, upperarm_r=.82, lowerarm_r=.93, upperarm_l=.82, lowerarm_l=.93)
CAB = dict(head=(.10, 0, .06), hand_r=(.24, 0, -.02), hand_l=(.24, 0, -.02), arma=(.40, 0, -.02))      # na cabeça: frente, lado, cima
# ---------------------------------------------------------------- a curva
def curva(p, n):
    """catmull-rom pelos pontos, repartida em n pedaços do mesmo tamanho"""
    Q = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]]); u = np.linspace(0, 1, 16, endpoint=False)[:, None]; o = []
    for i in range(len(p) - 1):
        a, b, c, d = Q[i:i + 4]; o.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u ** 2 + (-a + 3 * b - 3 * c + d) * u ** 3))
    o = np.vstack(o + [p[-1:]]); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(o, axis=0), axis=1))]; g = np.linspace(0, s[-1], n); return np.stack([np.interp(g, s, o[:, k]) for k in range(3)], 1), s[-1]
def quadros(c, giro=0.):
    """direção e costas em cada ponto: deitada, as costas olham para cima; subindo, para trás; descendo, para a frente"""
    T = np.gradient(c, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); K = []
    for i, d in enumerate(T):
        w = min(1., abs(d[2])) ** .6; q = Z_ * (1 - w) + Y * w * np.sign(d[2]); q = un(q - d * (q @ d)); K.append(q)
    K = np.array(K)
    for _ in range(3): K[1:-1] = (K[:-2] + 2 * K[1:-1] + K[2:]) / 4      # sem dobra brusca de uma vértebra para a outra
    K -= T * (K * T).sum(1, keepdims=True); K /= np.linalg.norm(K, axis=1, keepdims=True); g = np.broadcast_to(giro, len(c))[:, None]; return T, K * np.cos(g) + np.cross(T, K) * np.sin(g)
def mq(p, d, k, e=1.):
    m = np.eye(4); k = un(k - d * (k @ d)); m[:3, 0] = np.cross(d, k); m[:3, 1] = d; m[:3, 2] = k; m[:3, :3] *= e; m[:3, 3] = p; return m
# ---------------------------------------------------------------- esqueleto: vértebras soltas umas das outras (quem as liga é a curva)
LONGE = 4.62; reta = np.stack([np.zeros(N), np.linspace(LONGE, 0, N), np.full(N, 1.)], 1); CP = np.array([0, -.06, 1.])
bpy.ops.wm.read_factory_settings(use_empty=True); a = bpy.data.armatures.new("Esqueleto"); arm = bpy.data.objects.new("Esqueleto", a); bpy.context.scene.collection.objects.link(arm); bpy.context.view_layer.objects.active = arm; bpy.ops.object.mode_set(mode="EDIT")
def osso(n, p):
    b = a.edit_bones.new(n); b.head = p; b.tail = np.asarray(p) + V(0, -.03, 0); b.roll = 0
for j in range(N): osso("v%02d" % j, reta[j])
osso("cabeca", CP); osso("boca", CP)
for n in list(OSSOS) + list(CAB): osso(n, CP)
bpy.ops.object.mode_set(mode="OBJECT"); arm.animation_data_create(); REST = {b.name: np.array(b.matrix_local) for b in a.bones}
M.id = "serpente"; M.arm = arm; M.panos = []; M.cfg = {}; rg = np.random.default_rng(4)
# ---------------------------------------------------------------- materiais
CO = dict(sal=(.9, .86, .84), sal_e=(.6, .55, .6), ventre=(.26, .5, .54), ventre_e=(.1, .2, .28), bronze=(.7, .45, .25), agua=(.5, .95, .97), escuro=(.04, .03, .1), osso=(.88, .8, .68))
m = {k: mat(k, v, 1. if k == "agua" else 0) for k, v in CO.items()}
for k, c_, e in (("rei_pedra", (.12, .10, .22), 0), ("rei_veia", (.6, .32, .95), 1.), ("rei_cristal", (.55, .32, .9), 0)): m[k] = mat(k, c_, e)
KS = list(m); L = list(m.values()); ix = KS.index
def monta(nome, P, peso):
    """uma malha só, com o peso de cada vértice pela posição dele na reta (peso=None) ou presa num osso"""
    V_, F, I = [], [], []; b = 0
    for v, f, k in P: V_.append(v); F += [tuple(x + b for x in y) for y in f]; I += [ix(k)] * len(f); b += len(v)
    me = bpy.data.meshes.new(nome); W = np.vstack(V_); me.from_pydata([tuple(p) for p in W], [], F); [me.materials.append(x) for x in L]; me.polygons.foreach_set("material_index", np.array(I, np.int32)); o = bpy.data.objects.new(nome, me); bpy.context.scene.collection.objects.link(o); o.parent = arm
    if peso: o.vertex_groups.new(name=peso).add(list(range(len(W))), 1., "REPLACE")
    else:
        g = [o.vertex_groups.new(name="v%02d" % j) for j in range(N)]; t = np.clip((LONGE - W[:, 1]) / LONGE * (N - 1), 0, N - 1); j = np.minimum(t.astype(int), N - 2); f = t - j
        for i in range(len(W)): g[j[i]].add([i], float(1 - f[i]), "REPLACE"); g[j[i] + 1].add([i], float(f[i]), "REPLACE")
    o.modifiers.new("arm", "ARMATURE").object = arm; bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return o
# ---------------------------------------------------------------- corpo: placas de sal sobrepostas, abertas para trás, com a barriga lisa por baixo
fino, _ = curva(reta, N * 4); T, K = quadros(fino); ld = np.cross(T, K); corpo, duro = [], []
def lasca(p, d, L_, g, giro=.4, k="sal", onde=None): (corpo if onde is None else onde).append((*MR.cristal(np.asarray(p, float), V(*d), L_, g, giro), k))
tb = tubo(fino, [raio(u) * .86 for u in np.linspace(0, 1, 24)], 14); corpo.append((tb[0], tb[1], "ventre"))
for j in range(N):
    i0, i1 = j * 4, min(N * 4 - 1, j * 4 + 6); u = j / N; R = raio(u); A = np.linspace(-2.25, 2.25, 15); base = "sal" if j % 3 else "sal_e"
    V0 = [fino[i0] + (K[i0] * math.cos(w) + ld[i0] * math.sin(w)) * R * .93 for w in A]; V1 = [fino[i1] + (K[i1] * math.cos(w) + ld[i1] * math.sin(w)) * R * (1.13 + .05 * math.cos(w * 5)) for w in A]
    for q in range(14):      # a pedra do Rei sobe torta pelo corpo, em vez de fechar um anel
        w = A[q]; d = abs(u - .79 - .035 * w) / .09 + .18 * math.sin(q * 2.3 + j * 1.7) + .32 * max(0, (w if w > 0 else -w * .2) - .8); k = "rei_pedra" if d < .80 else "rei_veia" if d < 1. else base
        corpo.append((np.array([V0[q], V0[q + 1], V1[q + 1], V1[q]]), [(0, 1, 2, 3)], k)); corpo.append((np.array([V1[q], V1[q + 1], fino[i1] + (V1[q + 1] - fino[i1]) * .86, fino[i1] + (V1[q] - fino[i1]) * .86]), [(0, 1, 2, 3)], "sal_e" if k == base else k))
    if j % 2 == 0 and .12 < u < .93:
        o = []; lasca(fino[i0] + K[i0] * R * .95, K[i0] - T[i0] * .7, R * 1.25 * (.7 + .5 * rg.random()), R * .26, .8, "sal" if j % 4 else "ventre", o); duro.append((j, o))      # a crista é dura: presa numa vértebra só
j = round(.80 * N); p = reta[j] + V(-.10, .02, raio(.8) * .55); o = []
for i, (q, d, l, g) in enumerate([((-.02, .04, .05), (-.25, .55, 1.), .30, .066), ((.04, .08, .03), (.1, .8, .8), .23, .054), ((-.05, .10, -.05), (-.35, 1., .45), .24, .052), ((-.08, -.03, .05), (-.7, 0, 1.), .16, .042)]): lasca(p + V(*q), d, l, g, .4 + i * .9, "rei_cristal", o)
duro.append((j, o)); monta("corpo", corpo, None)
for i, (j, o) in enumerate(duro): monta("crista%02d" % i, o, "v%02d" % j)
# ---------------------------------------------------------------- cabeça: cunha de sal sem olhos, crista de onda, a água acesa na garganta
ESC = 1.12; CQ = lambda a_, b, c_: CP + ESC * V(b, -a_, c_)      # frente, lado, cima
def cunha(onde, ex, k):
    V_ = []; n = 10
    for a_, w, h0, h1 in ex: V_ += [CQ(a_, w * math.cos(f), h0 + (h1 - h0) * (.5 + .5 * math.sin(f))) for f in np.arange(n) * 2 * math.pi / n + .3]
    onde.append((np.array(V_), [(i * n + q, i * n + (q + 1) % n, (i + 1) * n + (q + 1) % n, (i + 1) * n + q) for i in range(len(ex) - 1) for q in range(n)] + [tuple(range(n)), tuple((len(ex) - 1) * n + q for q in range(n))], k))
cab, boc = [], []; cunha(cab, [(-.16, .13, -.04, .17), (-.02, .19, -.02, .22), (.16, .16, .0, .19), (.36, .09, .0, .11), (.46, .03, -.02, .05)], "sal"); cunha(cab, [(-.10, .12, -.10, .03), (.10, .13, -.045, .03), (.32, .08, -.02, .02)], "ventre_e"); cunha(cab, [(-.13, .125, -.13, .0), (.0, .135, -.115, .0), (.10, .09, -.07, -.01)], "agua")
cunha(boc, [(-.14, .11, -.16, -.03), (.02, .15, -.20, -.09), (.20, .11, -.24, -.15), (.36, .05, -.27, -.20)], "sal_e"); cunha(boc, [(-.08, .10, -.14, -.045), (.06, .125, -.15, -.078), (.24, .075, -.20, -.135)], "ventre_e"); cunha(boc, [(.02, .035, -.12, -.066), (.16, .03, -.16, -.095), (.26, .008, -.18, -.128)], "agua")
for s in (1, -1):
    for i, (a_, b) in enumerate(((-.05, .16), (-.12, .12))): lasca(CQ(a_, s * b, .12), V(s * .75, 1., .55 - .5 * i), ESC * (.30 - .06 * i), ESC * .055, .5, "sal", cab)
    t = tubo([CQ(.02, s * .186, .06), CQ(.12, s * .180, .075), CQ(.22, s * .150, .07)], [.012 * ESC], 6); cab.append((t[0], t[1], "bronze"))
    for a_ in (.30, .36, .41): lasca(CQ(a_, s * .05, .01), V(0, 0, -1), ESC * .085, ESC * .016, .5, "osso", cab)
    for a_ in (.27, .33): lasca(CQ(a_, s * .055, -.165 - (a_ - .27) * .4), V(0, -.1, 1), ESC * .07, ESC * .014, .5, "osso", boc)
for f in range(5): lasca(CQ(-.06, 0, .19) + V((f - 2) * .045 * ESC, 0, 0), V((f - 2) * .25, .8, 1.), ESC * (.22 - .03 * abs(f - 2)), ESC * .034, .8, "ventre", cab)
monta("cabeca", cab, "cabeca"); monta("boca", boc, "boca"); DOBRA = CQ(-.13, 0, -.06)      # onde a mandíbula gira
# ---------------------------------------------------------------- movimentos
def poe(n, m_, f):
    pb = arm.pose.bones[n]; pb.rotation_mode = "QUATERNION"; pb.matrix_basis = Matrix(np.linalg.inv(REST[n]) @ m_)
    if n in QA and pb.rotation_quaternion.dot(QA[n]) < 0: pb.rotation_quaternion.negate()
    QA[n] = pb.rotation_quaternion.copy(); [pb.keyframe_insert(k, frame=f) for k in ("location", "rotation_quaternion", "scale")]
RQ = {n: mq(reta[int(n[1:])] if n[0] == "v" and n[1:].isdigit() else CP, V(0, -1, 0), Z_) for n in REST}      # o quadro de repouso; o osso vai junto com ele
def pose(c, f):
    """c: dict(p=12 pontos, cab=(y, z) para onde a cabeça aponta, boca=graus, giro=rolagem do corpo)"""
    p = c["p"]; k, comp = curva(p, N); u = np.linspace(0, 1, N); g = np.interp(u, (0, .5, 1), c["giro"]); cova = k[:, 2] < 0; T, K = quadros(k, g); k[:, 2] = np.where(cova, -.03, np.maximum(k[:, 2], raio(u) * 1.03)); T1, K1 = quadros(k + V(0, 0, 1) * np.where(cova, np.arange(N) * 1e-3, 0)[:, None], g); T, K = np.where(cova[:, None], T, T1), np.where(cova[:, None], K, K1); e = np.where(cova, .03, 1.)      # o que está abaixo do chão some no buraco; o resto se apoia nele
    leva = lambda n, alvo: poe(n, alvo @ np.linalg.inv(RQ[n]) @ REST[n], f)
    for j in range(N): leva("v%02d" % j, mq(k[j], T[j], K[j], e[j]))
    d = un(V(c["lado"], *c["cab"])); up = un(np.cross(np.cross(d, K[-1] * .55 + Z_ * .45 + V(0, .2, 0)), d)); q = mq(k[-1] + d * .06, d, up, .03 if cova[-1] else 1.); leva("cabeca", q); H = q @ np.linalg.inv(RQ["cabeca"])
    w = math.radians(c["boca"]); R = np.eye(4); R[1:3, 1:3] = [[math.cos(w), -math.sin(w)], [math.sin(w), math.cos(w)]]; D_ = np.eye(4); D_[:3, 3] = DOBRA; poe("boca", H @ D_ @ R @ np.linalg.inv(D_) @ REST["boca"], f)
    for n, x in OSSOS.items(): i = x * (N - 1); j = int(i); z = np.eye(4); z[:3, 3] = k[j] + (k[min(N - 1, j + 1)] - k[j]) * (i - j); poe(n, np.array(Matrix.Translation(z[:3, 3])) @ REST0, f)
    for n, x in CAB.items(): z = H @ np.r_[CQ(*x), 1.]; poe(n, np.array(Matrix.Translation(z[:3])) @ REST0, f)
    return comp
REST0 = REST["head"].copy(); REST0[:3, 3] = 0; saida = {}; so = os.environ.get("SO", "").split(",") if os.environ.get("SO") else None
for nome, qs in SP.acoes().items():
    if so and nome not in so: continue
    QA = {}; ac = bpy.data.actions.new(nome); ac.use_fake_user = True; arm.animation_data.action = ac; comp = [pose(q, 1 + 2 * i) for i, q in enumerate(qs)]
    ac["chao"] = "livre"; ac["origem_zero"] = 1; ac["loop"] = nome in SP.LOOPS
    if nome == "getup": ac["origem_de"] = "knockdown"; ac["desloc_final"] = [0., 0.]
    saida[nome + "|L"] = np.zeros(len(qs)); r = np.array(comp) / LONGE; print("%-18s %2d quadros  esticada %.2f a %.2f%s" % (nome, len(qs), r.min(), r.max(), "  <<<" if r.min() < .84 or r.max() > 1.17 else ""))
np.savez(sys.argv[2], **saida); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[1]), compress=True); print("SERPENTE OK", sum(len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"), "faces")
