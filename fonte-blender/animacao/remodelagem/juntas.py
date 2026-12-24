"""Acerta braços, mãos, pernas e pés: cada junta dobra para o lado que um corpo de verdade dobra, e a mão e o pé não saem do lugar na tela.
As poses foram recuperadas do desenho (cassio/poses.py), e visto de lado um osso pode estar indo para a câmera ou fugindo dela. Quando a
profundidade errada ganhava, o joelho dobrava para trás, a bacia virava ao contrário do peito e o pé apontava para o lado oposto.
  1. tronco: em cada quadro a bacia e o peito têm duas leituras possíveis (a do jogo e a espelhada). Fica a sequência que não torce a cintura
     além do que ela torce, deixa joelhos e cotovelos naturais e não pula de um quadro para o outro.
  2. membros: mão e pé ficam presos no ponto da tela. A profundidade deles e o giro do cotovelo/joelho são escolhidos para a ação inteira
     (programação dinâmica): natural, perto do desenho antigo, sem atravessar o tronco e sem pular.
  3. os ossos são remontados como dobradiça; a mão que mudou de lado pega o giro dos quadros bons vizinhos; a cabeça não gira além do pescoço.
  4. gesto=<id>: poses refeitas à mão que estão no gestos.json.
uso: python juntas.py <modelo.blend> <poses.npz> <saida.npz> [ações] [arma=ossos das mãos que seguram arma, separados por +] [gesto=id]"""
import bpy, sys, os, json, math
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline")]
import sprite_common as SC
ent, pz, sai = sys.argv[1:4]; EXT = dict(a.split("=", 1) for a in sys.argv[4:] if "=" in a); QUAIS = next((a.split(",") for a in sys.argv[4:] if "=" not in a), None)
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones; ESC = arm.scale[0]; PX = 63 * ESC
Z = dict(np.load(pz)); OS = [str(b) for b in Z["ossos"]]; IX = {b: i for i, b in enumerate(OS)}; PAI = [IX[BS[b].parent.name] if b in BS and BS[b].parent and BS[b].parent.name in IX else -1 for b in OS]
VIVO = [i for i, b in enumerate(OS) if b in BS]; R0 = {i: np.array(BS[OS[i]].matrix_local) for i in VIVO}; D = np.array(list(SC.view_dirs()[0])); ARMADA = [b for b in EXT.get("arma", "").split("+") if b]
EMP = json.loads(arm.get("pano_cfg", "{}")).get("empunha"); HASTE = "hand_" + EMP["l"] if EMP else None      # arma de haste: o pano.py refaz a pegada, mas parte da mão daqui
if HASTE and HASTE not in ARMADA: ARMADA.append(HASTE)
CIMA = np.array([0, 0, 1.]); G_ = np.degrees; dot = lambda a, b: (a * b).sum(-1); un = lambda v: v / np.maximum(1e-9, np.linalg.norm(v, axis=-1, keepdims=True))
def fk(L, T):
    G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[i] if p < 0 else np.linalg.inv(R0[p]) @ R0[i]) @ L[:, i]; m = m if p < 0 else G[p] @ m
        if OS[i] == "pelvis": m = m.copy(); m[:, :3, 3] += T
        G[i] = m
    return G
def rigido(M): return M[..., :3, :3] / np.maximum(1e-9, np.linalg.norm(M[..., :3, :3], axis=-2, keepdims=True))
def rot(e, g):
    """giro de g graus em volta do eixo e; em lote: (n,3), (n,)"""
    e = un(np.asarray(e, float)); g = np.radians(np.asarray(g, float)); z = np.zeros_like(g); x, y, w = e[..., 0] + z, e[..., 1] + z, e[..., 2] + z; K = np.stack([np.stack([z, -w, y], -1), np.stack([w, z, -x], -1), np.stack([-y, x, z], -1)], -2)
    return np.eye(3) + np.sin(g)[..., None, None] * K + (1 - np.cos(g))[..., None, None] * (K @ K)
def leva(a, b):
    """menor giro que leva a direção a até b"""
    a, b = un(a), un(b); x = np.cross(a, b); s = np.linalg.norm(x, axis=-1); return rot(np.where(s[..., None] > 1e-6, x, CIMA), G_(np.arctan2(s, dot(a, b))))
def entre(A, B, w):
    """caminho de A até B, na fração w (n,)"""
    R = np.swapaxes(A, -1, -2) @ B; e = np.stack([R[..., 2, 1] - R[..., 1, 2], R[..., 0, 2] - R[..., 2, 0], R[..., 1, 0] - R[..., 0, 1]], -1); g = np.arctan2(np.linalg.norm(e, axis=-1), np.trace(R, axis1=-2, axis2=-1) - 1); return A @ rot(np.where(np.linalg.norm(e, axis=-1, keepdims=True) > 1e-6, e, CIMA), G_(g) * w)
def tira(v, e): return v - dot(v, e)[..., None] * e
def ang(a, b): return G_(np.arccos(np.clip(dot(un(a), un(b)), -1, 1)))
def ang_em(e, a, b): a, b = un(tira(a, e)), un(tira(b, e)); return G_(np.arctan2(dot(np.cross(a, b), e), dot(a, b)))
def espelha(v): return v - 2 * dot(v, D)[..., None] * D
def suave(x, a, b): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def passa(x, lim, passo, teto=12): return np.minimum(teto, (np.maximum(0, x - lim) / passo) ** 2)
def base(Y, F): Y = un(Y); F = un(tira(F, Y)); return np.stack([Y, F, np.cross(Y, F)], -1)
def gira(u, a, b): x = np.cross(a, u); c = dot(a, u)[..., None]; return b * c + np.cross(x, b) + x * dot(x, b)[..., None] / np.maximum(1e-6, 1 + c)
giro = lambda R, v: np.einsum("...ij,...j->...i", R, v); volta180 = lambda x: (x + 180) % 360 - 180; rumo = lambda q: G_(np.arctan2(q[..., 0], -q[..., 1]))
# eixos locais tirados da pose parada: frente do osso e lado para onde a junta dobra
P0 = {OS[i]: R0[i][:3, 3] for i in VIVO}; loc = lambda b, v: R0[IX[b]][:3, :3].T @ v; FRENTE = np.array([0, -1., 0]); LOC = {}
for s in "lr":
    t, c = "thigh_" + s, "calf_" + s; LOC[t] = loc(t, -FRENTE); LOC[c] = loc(c, -FRENTE); a, b = "upperarm_" + s, "lowerarm_" + s; ua, fa = R0[IX[a]][:3, 1], R0[IX[b]][:3, 1]; LOC[a] = loc(a, tira(fa, ua)); LOC[b] = loc(b, -tira(ua, fa))
for b in ("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"): LOC[b] = loc(b, FRENTE)
for b in LOC: LOC[b][1] = 0; LOC[b] = un(LOC[b])
COMP = {b: np.linalg.norm(P0[f] - P0[b]) for b, f in [(x + s, y + s) for s in "lr" for x, y in (("thigh_", "calf_"), ("calf_", "foot_"), ("upperarm_", "lowerarm_"), ("lowerarm_", "hand_"))]}
def tronco():
    """meia largura e meia espessura do tronco deste lutador (armadura e barriga contam; pano solto não)"""
    V = []
    for o in bpy.data.objects:
        if o.type != "MESH" or o.hide_render or o.parent != arm or not len(o.data.polygons): continue
        n = [g.name for g in o.vertex_groups]; M = np.array(arm.matrix_world.inverted() @ o.matrix_world)
        for v in o.data.vertices:
            if v.groups and n[max(v.groups, key=lambda g: g.weight).group] in ("spine_01", "spine_02", "pelvis"): V.append(M[:3, :3] @ np.array(v.co) + M[:3, 3])
    V = np.array(V) if V else np.array([[.15, .115, 0], [-.15, -.115, 0]]); return float(np.clip(np.percentile(np.abs(V[:, 0]), 70), .12, .24)), float(np.clip(np.percentile(np.abs(V[:, 1] - np.median(V[:, 1])), 70), .09, .22))
LX, LY = tronco()
def quadro(cima, lado, s):
    """x para fora do lado s, y para a frente, z para cima"""
    z = un(cima); x = un(tira(lado, z)); return x, np.cross(x, z) if s == "l" else np.cross(z, x), z
def custo_perna(H, K, A, x, y, z, s):
    u, f = un(K - H), un(A - K); fl = ang(u, f); n = gira(u, -z, -y); med = np.cross(u, n) * (1 if s == "l" else -1); t = np.abs(G_(np.arctan2(dot(f, med), dot(f, n))))
    c = suave(fl, 8, 35) * passa(t, 38, 22); al = G_(np.arctan2(dot(u, y), -dot(u, z))); be = G_(np.arcsin(np.clip(dot(u, x), -1, 1))); w = 1 - suave(np.abs(be), 60, 85)
    return c + w * (passa(-al, 25, 15) + passa(al, 128, 15)) + passa(be, 50, 20) + passa(-be, 28, 12) + passa(fl, 150, 10)
def custo_braco(S, E, W, x, y, z, s, cab, pel, dedo=None):
    u, f = un(E - S), un(W - E); fl = ang(u, f); n = gira(u, -z, y); med = np.cross(u, n) * (1 if s == "l" else -1); t = G_(np.arctan2(dot(f, med), dot(f, n)))
    alto = G_(np.arccos(np.clip(-dot(u, z), -1, 1))); c = suave(fl, 12, 40) * (1 - .8 * suave(alto, 120, 155)) * (passa(t, 88, 22) + passa(-t, 62, 22))
    c = c + passa(-dot(u, x), .55, .2) * (dot(u, y) > -.2) + passa(-dot(u, y), .8, .1) + 2 * ((dot(u, y) < -.25) & (dot(u, x) < -.15)) + passa(fl, 148, 8); eixo = un(cab - pel); alt = np.linalg.norm(cab - pel, axis=-1)
    for X, w in ((W, 6), (.5 * (E + W), 6), (E, 3)):      # antebraço dentro do tronco
        r = X - pel; h = dot(r, eixo) / alt; r = r - dot(r, eixo)[..., None] * eixo; q = np.sqrt((dot(r, x) / LX) ** 2 + (dot(r, y) / LY) ** 2); c = c + w * np.maximum(0, 1 - q) * ((h > -.05) & (h < .8))
    if dedo is not None: c = c + passa(ang(f, dedo), 48, 18)      # mão armada não muda de rumo: o antebraço é que tem que chegar nela sem quebrar o punho
    return c + 5 * np.maximum(0, 1 - np.linalg.norm(W - cab, axis=-1) / .13)
FAIXA, VOLTA = np.linspace(-1, 1, 13), np.radians(np.arange(0, 360, 15))
def estados(O, J1, J2, c1, c2):
    """todas as posições de cotovelo e mão com a mão no mesmo ponto da tela: (n, estados, 3) cada, e o custo de se afastar do desenho antigo"""
    v = J2 - O; d0 = dot(v, D); vp = tira(v, D); r = np.linalg.norm(vp, axis=-1); m = (c1 + c2) * .999; falta = np.maximum(0, r - m); vp = vp * np.minimum(1, m / np.maximum(r, 1e-9))[:, None]; dm = np.sqrt(np.maximum(0, m * m - np.minimum(r, m) ** 2)); d0 = np.clip(d0, -dm, dm)
    d = np.concatenate([d0[:, None], dm[:, None] * FAIXA], 1); w = vp[:, None] + d[..., None] * D; R = np.maximum(np.linalg.norm(w, axis=-1), abs(c1 - c2) * 1.01 + 1e-4); e = un(w); x = (c1 * c1 - c2 * c2 + R * R) / (2 * R); h = np.sqrt(np.maximum(0, c1 * c1 - x * x))
    q0 = un(tira((J1 - O)[:, None], e)); q1 = np.cross(e, q0); E = O[:, None, None] + (e * x[..., None])[:, :, None] + h[..., None, None] * (np.cos(VOLTA)[:, None] * q0[:, :, None] + np.sin(VOLTA)[:, None] * q1[:, :, None]); W = np.broadcast_to((O[:, None] + w)[:, :, None], E.shape); n = len(O)
    f = (np.linalg.norm(tira(E - J1[:, None, None], D), axis=-1) * PX / 8) ** 2 + .3 * ((d - d0[:, None]) / .35)[..., None] ** 2 + (falta * PX / 3)[:, None, None] ** 2; return E.reshape(n, -1, 3), W.reshape(n, -1, 3), f.reshape(n, -1)
def caminho(U, passo, n, laco, ini=None, fim=None):
    """sequência de estados mais barata. U: (n, estados); passo(k0, k1): custo de cada troca"""
    seq = list(range(n)) * (3 if laco else 1); C = U[0] + (0 if ini is None else ini); V = []; TR = {}
    for k0, k1 in zip(seq, seq[1:]):
        if (k0, k1) not in TR: TR[(k0, k1)] = passo(k0, k1)
        S = C[:, None] + TR[(k0, k1)]; b = S.argmin(0); V.append(b); C = S[b, np.arange(S.shape[1])] + U[k1]
    if fim is not None: C = C + fim
    j = int(C.argmin()); E = [j]
    for b in reversed(V): j = int(b[j]); E.append(j)
    E = np.array(E[::-1]); return E[n:2 * n] if laco else E
def longe(P, Q): return np.minimum(7., ((P[:, None] - Q[None]) ** 2).sum(-1) / .26 ** 2)
def resolve(L, T, ini, fim, laco):
    """escolhe, por quadro, o giro da bacia e do peito e as posições de joelho, pé, cotovelo e mão"""
    G = fk(L, T); n = len(L); k_ = np.arange(n); P = lambda b: G[IX[b]][:, :3, 3]; R = lambda b: rigido(G[IX[b]]); zp, zc = R("pelvis")[:, :, 1], un(P("neck_01") - P("spine_03")); cab = P("head") + .08 * R("head")[:, :, 1]; pel = P("pelvis")
    hip = P("thigh_l") - P("thigh_r"); omb = P("upperarm_l") - P("upperarm_r"); gp = np.stack([np.zeros(n), ang_em(zp, hip, espelha(hip))], 1); gc = np.stack([np.zeros(n), ang_em(zc, omb, espelha(omb))], 1); QP, QC = [], []
    for a in (0, 1):
        r = rot(zp, gp[:, a]); QP.append({s: pel + giro(r, P("thigh_" + s) - pel) for s in "lr"}); QC.append({s: (P("upperarm_" + s) if a == 0 else P("spine_03") + espelha(P("upperarm_" + s) - P("spine_03"))) for s in "lr"})
    FP = [quadro(zp, QP[a]["l"] - QP[a]["r"], "l") for a in (0, 1)]; FC = [quadro(zc, QC[a]["l"] - QC[a]["r"], "l") for a in (0, 1)]; M = {}
    for s in "lr":
        for tipo, raiz, F, (o1, o2, o3) in (("perna", QP, FP, ("thigh_", "calf_", "foot_")), ("braco", QC, FC, ("upperarm_", "lowerarm_", "hand_"))):
            for a in (0, 1):
                O = raiz[a][s]; x, y, z = (v[:, None] for v in F[a]); x = x if s == "l" else -x; E, W, f = estados(O, P(o2 + s), P(o3 + s), COMP[o1 + s], COMP[o2 + s]); S_ = np.broadcast_to(O[:, None], E.shape)
                dedo = R(o3 + s)[:, None, :, 1] if o3 + s in ARMADA and o3 + s != HASTE else None; c = custo_perna(S_, E, W, x, y, z, s) if tipo == "perna" else custo_braco(S_, E, W, x, y, z, s, cab[:, None], pel[:, None], dedo); M[(tipo + s, a)] = (E, W, c + f)
    m = lambda key, a: M[(key, a)][2].min(1)
    U = np.stack([passa(np.abs(ang_em(un(zp + zc), FP[a][1], FC[b][1])), 38, 18) + passa(-G_(np.arctan2(dot(zc, FP[a][1]), dot(zc, zp))), 28, 14) + (.3 * a + .3 * b if a + b < 2 else .4) + m("pernal", a) + m("pernar", a) + m("bracol", b) + m("bracor", b) for a in (0, 1) for b in (0, 1)], 1)
    vira = lambda F, a, b, k0, k1: min(9., float((ang_em(un(F[a][2][k0] + F[b][2][k1]), F[a][1][k0], F[b][1][k1]) / 50) ** 2)); AB = [(a, b) for a in (0, 1) for b in (0, 1)]
    gruda = lambda k, A: None if A is None else np.array([min(9., float((ang_em(FP[a][2][k], FP[a][1][k], A["yp"]) / 50) ** 2)) + min(9., float((ang_em(FC[b][2][k], FC[b][1][k], A["yc"]) / 50) ** 2)) for a, b in AB])
    e = caminho(U, lambda k0, k1: np.array([[vira(FP, a, a2, k0, k1) + vira(FC, b, b2, k0, k1) for a2, b2 in AB] for a, b in AB]), n, laco, gruda(0, ini), gruda(n - 1, fim)); ap, ac = e // 2, e % 2
    esc = lambda X, i: np.where((i == 1).reshape(-1, *[1] * (X[0].ndim - 1)), X[1], X[0]); o = {"ap": ap, "ac": ac, "gp": gp[k_, ap], "gc": gc[k_, ac], "yp": esc([f[1] for f in FP], ap), "yc": esc([f[1] for f in FC], ac), "omb": {s: esc([q[s] for q in QC], ac) for s in "lr"}}; EX = {}
    for s in "lr":
        for tipo, i, F, raiz in (("perna", ap, FP, QP), ("braco", ac, FC, QC)):
            key = tipo + s; E, W, c = (esc([M[(key, 0)][q], M[(key, 1)][q]], i) for q in range(3)); B = np.stack([esc([f[q] for f in F], i) for q in range(3)], -1); O = esc([q[s] for q in raiz], i); lE, lW = (np.einsum("nqi,nij->nqj", X - O[:, None], B) for X in (E, W)); gE, gW = E - pel[:, None], W - pel[:, None]
            passo = lambda k0, k1: np.minimum(longe(lE[k0], lE[k1]) * .7 + longe(lW[k0], lW[k1]), longe(gE[k0], gE[k1]) * .7 + longe(gW[k0], gW[k1]))      # o membro acompanha o tronco ou fica parado no mundo (pé de apoio)
            cola = lambda k, A: None if A is None else 1.5 * (longe(lE[k], A[key][0][None])[:, 0] * .7 + longe(lW[k], A[key][1][None])[:, 0]); e = caminho(c, passo, n, laco, cola(0, ini), cola(n - 1, fim)); o[key] = (E[k_, e], W[k_, e]); EX[key] = (lE[0, e[0]], lW[0, e[0]]); o["custo " + key] = c[k_, e]
    o["guarda"] = {**EX, "yp": o["yp"][0], "yc": o["yc"][0]}; return o, G, pel
def ik2(O, p1, p2, c1, c2):
    """remonta as duas juntas a partir de onde o ombro ficou de verdade; a mão (ou o pé) cai no ponto exato da tela sempre que o braço alcança"""
    v = p2 - O; d = dot(v, D); vp = tira(v, D); r = np.linalg.norm(vp, axis=1); m = (c1 + c2) * .999; vp = vp * np.minimum(1, m / np.maximum(r, 1e-9))[:, None]; t = np.sqrt(np.maximum(0, m * m - np.minimum(r, m) ** 2)); v = vp + np.clip(d, -t, t)[:, None] * D
    R = np.maximum(np.linalg.norm(v, axis=1), abs(c1 - c2) * 1.001 + 1e-6); e = un(v); x = (c1 * c1 - c2 * c2 + R * R) / (2 * R); q = tira(p1 - O, e); return O + e * x[:, None] + un(q) * np.sqrt(np.maximum(0, c1 * c1 - x * x))[:, None], O + v
def desce(i, C={}):
    if i not in C:
        def sob(j):
            while j >= 0:
                if j == i: return True
                j = PAI[j]
        C[i] = [j for j in VIVO if j != i and sob(j)]
    return C[i]
def preenche(bom, X, padrao):
    """quadro ruim pega o valor dos quadros bons vizinhos (X: ângulos ou rotações); sem nenhum bom, o padrão"""
    n = len(bom); g = np.flatnonzero(bom)
    if not len(g): return np.repeat(np.asarray(padrao)[None], n, 0)
    k = np.arange(n); a = g[np.clip(np.searchsorted(g, k, "right") - 1, 0, len(g) - 1)]; b = g[np.clip(np.searchsorted(g, k), 0, len(g) - 1)]; w = np.where(b > a, (k - a) / np.maximum(1, b - a), 0.).clip(0, 1); return X[a] + volta180(X[b] - X[a]) * w if X.ndim == 1 else entre(X[a], X[b], w)
GESTOS = {k: v if isinstance(v, list) else [v] for k, v in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "gestos.json"))).get(EXT.get("gesto", ""), {}).items() if k[0] != "_"}; DEDOS = [b for b in OS if b in BS and b[:-2].rsplit("_", 1)[0] in ("thumb", "index", "middle", "ring", "pinky")]
def eixo_mao(s):
    """direção dos dedos e da palma no osso da mão (pose parada)"""
    p = lambda b: P0[b + "_" + s]; f = un(p("middle_01") - p("hand")); n = un(np.cross(p("index_01") - p("pinky_01"), f)); n = n * np.sign(n @ (p("thumb_03" if "thumb_03_" + s in P0 else "thumb_02") - p("thumb_01"))); return loc("hand_" + s, f), loc("hand_" + s, un(tira(n, f)))
def gesto(L, N, poe, g, yc, zc):
    """troca os braços pela pose do gestos.json, entrando e saindo aos poucos; o antebraço balança de leve para a pose não congelar"""
    n = len(L); k = np.arange(n); w = suave(np.interp(k, *zip(*g["pesos"])), 0, 1); R = lambda b: rigido(N[IX[b]]); X = lambda b: N[IX[b]][:, :3, 3]
    for s in g.get("lados", "lr"):
        x = np.cross(yc, zc) * (1 if s == "r" else -1); x = x * np.sign(dot(x, X("upperarm_" + s) - X("neck_01")))[:, None]; d = lambda v: un(v[0] * x + v[1] * yc + v[2] * zc); u, f = d(g["braco"]), d(g["ante"]); f = giro(rot(x, 3.5 * np.sin(k * .8 + (s == "r") * 1.3)), f); t, c, h = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; I_ = np.array([0, 1., 0]); den = un(tira(f, u)); dc = -un(tira(u, f))
        m, p = d(g["mao"]), d(g["palma"]); a, b = eixo_mao(s); H = base(m, p) @ base(a, b).T; tau = ang_em(f, giro(base(f, dc) @ base(I_, LOC[c]).T, LOC[c]), giro(leva(H[:, :, 1], f) @ H @ np.swapaxes(REL0[h], 0, 1), LOC[c]))
        for b, A in ((t, base(u, den) @ base(I_, LOC[t]).T), (c, rot(f, np.clip(tau, -90, 90)) @ base(f, dc) @ base(I_, LOC[c]).T), (h, H)): poe(b, entre(R(b), A, w), w > .01)
def punho(s):
    """mão fechada montada pela anatomia (mesmos ângulos do pega() do base.py), para quem tem a guarda de mão aberta e não tem punho para copiar"""
    p = lambda b: P0[b + "_" + s]; ponta = lambda b: np.array(BS[b].tail_local); raiz = lambda b: np.array(BS[b].head_local); r = lambda b: np.array(BS[b].matrix_local)[:3, :3]
    fr = un(p("middle_01") - p("hand")); la = un(tira(p("index_01") - p("pinky_01"), fr)); pa = np.cross(la, fr); pa = pa * np.sign(pa @ (p("thumb_02") - p("thumb_01"))); Q, sai_ = {}, {}
    alvo = {"%s_0%d_%s" % (f, k + 1, s): fr * math.cos(math.radians(g)) + pa * math.sin(math.radians(g)) for f in ("index", "middle", "ring", "pinky") for k, g in enumerate((62, 154, 220))}
    alvo.update({"thumb_0%d_%s" % (k + 1, s): un(d) for k, d in enumerate((pa * .80 + la * .35 + fr * .45, pa * .45 + fr * .85 - la * .20, fr * .85 - pa * .35 - la * .45))})
    for b, d in alvo.items():
        if b in BS: v = un(ponta(b) - raiz(b)); x = np.cross(v, d); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); Q[b] = np.eye(3) + K + K @ K / max(1e-6, 1 + v @ d); sai_[b] = (Q.get(BS[b].parent.name, np.eye(3)) @ r(b)).T @ Q[b] @ r(b)
    return sai_
def fecha(Z, a, w, quanto, lados):
    """dedos meio fechados (garra): entre a mão aberta e o punho da guarda. Guarda de mão aberta não tem punho para copiar: de 0.5 em diante ele é montado"""
    L = Z[a + "|L"]; k0 = int(np.argmax(w)); abre = lambda s: np.arccos(np.clip((np.trace(rigido(Z["idle|L"][:1, IX["middle_01_" + s]])[0]) - 1) / 2, -1, 1)) < math.radians(35); PU = {b: m for s in lados if quanto > .5 and abre(s) for b, m in punho(s).items()}
    for b in DEDOS:
        if b[-1] not in lados: continue
        i = IX[b]; e = np.linalg.norm(L[:, i, :3, :3], axis=-2, keepdims=True); A, F = rigido(L[:, i]), np.repeat(PU[b][None] if b in PU else rigido(Z["idle|L"][:1, i]), len(L), 0); aberta = np.repeat(np.eye(3)[None], len(L), 0); alvo = entre(aberta, F, np.full(len(L), quanto)); L[:, i, :3, :3] = entre(A, alvo, w) * e
def guarda(Z, a, w, lados):
    """braços da guarda em cima do tronco desta ação: na arrancada o tronco deita para a frente e os braços giravam para trás, com a mão parando na nuca"""
    L = Z[a + "|L"]
    for i, b in enumerate(OS):
        if b[:-2] in ("clavicle", "upperarm", "lowerarm", "hand") and b[-1] in lados: e = np.linalg.norm(L[:, i, :3, :3], axis=-2, keepdims=True); L[:, i, :3, :3] = entre(rigido(L[:, i]), np.repeat(rigido(Z["idle|L"][:1, i]), len(L), 0), w) * e
def olha(Z, a, w, alvo):
    """vira o rosto para onde o gesto manda (no mundo: [para o lado de cá, para a frente, para cima]), metade no pescoço e metade na cabeça"""
    L, T = Z[a + "|L"], Z[a + "|T"]; v = un(np.array([-alvo[0], -alvo[1], alvo[2]], float))
    for b, q in (("neck_01", .5), ("head", 1.)):
        G = fk(L, T); i, p = IX[b], PAI[IX[b]]; H = rigido(G[IX["head"]]) @ rigido(R0[IX["head"]]).T; f = H @ np.array([0, -1., 0]); e = np.cross(f, v); g = ang(f, np.repeat(v[None], len(f), 0)) * w * q
        N = rot(e, g) @ rigido(G[i]); s = np.linalg.norm(L[:, i, :3, :3], axis=-2, keepdims=True); L[:, i, :3, :3] = np.swapaxes(rigido(G[p]) @ rigido(R0[p]).T @ rigido(R0[i]), 1, 2) @ N * s
PUNHO = {}      # giro do antebraço e da mão na guarda de cada lado (para quem não tem quadro bom por perto)
def canela(f, fr): z = -un(f); y = un(tira(fr, z)); return np.stack([np.cross(y, z), y, z], -1)
C0 = {s: canela(P0["foot_" + s] - P0["calf_" + s], FRENTE) for s in "lr"}; PE0 = {s: R0[IX["foot_" + s]][:3, :3].T @ np.array([-1., 0, 0]) for s in "lr"}
def tornozelo(R, f, fr, s, chao):
    """traz o pé para dentro do que o tornozelo faz. f: rumo da canela, fr: frente dela. Dobra em volta do eixo do joelho (ponta esticada até 78 graus no ar) e só um pouco de lado;
    pé virado ao contrário não é meio torto, é leitura errada do desenho: esse volta para o eixo da canela"""
    C = canela(f, fr); N = C @ C0[s].T @ R0[IX["foot_" + s]][:3, :3]; t_ = lambda M: np.swapaxes(M, -1, -2); M = t_(C) @ R @ t_(N) @ C; tr = lambda M: np.trace(M, axis1=-2, axis2=-1); X_ = np.broadcast_to(np.array([1., 0, 0]), f.shape); I = np.broadcast_to(np.eye(3), M.shape)
    d = 2 * G_(np.arctan2(M[:, 2, 1] - M[:, 1, 2], 1 + tr(M))); d = volta180(d); S = M @ rot(X_, -d); g = G_(np.arccos(np.clip((tr(S) - 1) / 2, -1, 1))); lim = np.where(chao, 48, 34); w = np.minimum(1, lim / np.maximum(g, 1e-6)) * suave(g, 150, 95)
    return C @ entre(I, S, w) @ rot(X_, np.clip(d, np.where(chao, -60, -78), np.where(chao, 55, 40))) @ t_(C) @ N
def monta(L, T, G, o, mira, acao):
    """remonta os ossos com as posições escolhidas"""
    n = len(L); N = {i: g.copy() for i, g in G.items()}; L = L.copy(); R = {b: rigido(G[IX[b]]) for b in OS if b in BS}; X = lambda b: N[IX[b]][:, :3, 3]; I_ = base(np.array([0, 1., 0]), np.array([0, 0, 1.])); eixos = lambda Y, F, b: base(Y, F) @ base(np.array([0, 1., 0]), LOC[b]).T
    def poe(b, Rn, on=None):
        """troca a rotação do osso b (nos quadros 'on') e arrasta os filhos"""
        i = IX[b]; p = PAI[i]; on = np.ones(n, bool) if on is None else on; e = np.linalg.norm(L[:, i, :3, :3], axis=-2, keepdims=True); bs = N[p] @ np.linalg.inv(R0[p]) @ R0[i] if p >= 0 else np.broadcast_to(R0[i], N[i].shape); L[on, i, :3, :3] = (np.linalg.inv(rigido(bs)) @ Rn * e)[on]
        q = N[i].copy(); q[on, :3, :3] = (Rn * np.linalg.norm(N[i][:, :3, :3], axis=-2, keepdims=True))[on]; N[i] = q
        for j in desce(i): k = PAI[j]; N[j] = N[k] @ np.linalg.inv(R0[k]) @ R0[j] @ L[:, j]
    fp, fc = o["ap"] == 1, o["ac"] == 1; tr = fp | fc; zp, zc = R["pelvis"][:, :, 1], un(G[IX["neck_01"]][:, :3, 3] - G[IX["spine_03"]][:, :3, 3])
    if tr.any():
        poe("pelvis", rot(zp, o["gp"]) @ R["pelvis"], fp)
        for b, t in (("spine_01", .33), ("spine_02", .67)): poe(b, eixos(R[b][:, :, 1], un((1 - t) * o["yp"] + t * o["yc"]), b), tr)
        poe("spine_03", np.where(fc[:, None, None], rot(zc, o["gc"]) @ R["spine_03"], R["spine_03"]), tr)
        for s in "lr": c = "clavicle_" + s; q = rot(zc, o["gc"]) @ R[c]; poe(c, np.where(fc[:, None, None], leva(q[:, :, 1], o["omb"][s] - X(c)) @ q, R[c]), tr)
        poe("neck_01", rot(R["neck_01"][:, :, 1], np.where(fc, o["gc"], 0)) @ R["neck_01"], tr); poe("head", R["head"], tr)
    # cabeça: fica como era se o pescoço alcança; se não, olha o mais perto possível do rival. Quem está batendo de frente não tira o olho dele
    y = R["head"][:, :, 1]; f = giro(R["head"], LOC["head"]); v = ang_em(y, o["yc"], f); pra = ang_em(y, o["yc"], np.broadcast_to(FRENTE, f.shape)); quer = np.where(np.abs(v) <= 72, v, np.clip(pra, -72, 72))
    if mira: d = volta180(quer - pra); m = suave(np.abs(rumo(o["yc"])), 105, 80) * suave(np.abs(y[:, 2]), .5, .75); quer = quer + m * (np.clip(pra + np.clip(d, -30, 42), -72, 72) - quer)
    dg = quer - v; on = np.abs(volta180(dg)) > 1
    if on.any(): poe("head", rot(y, dg) @ R["head"], on)
    for s in "lr":
        # ---- pernas
        t, c, p = "thigh_" + s, "calf_" + s, "foot_" + s; Rf = R[p]; H = X(t).copy(); K, A = ik2(H, *o["perna" + s], COMP[t], COMP[c]); u, f = un(K - H), un(A - K); fl = ang(u, f); w = suave(fl, 7, 20)[:, None]
        # perna esticada: o joelho vira com a coxa (perna para a frente, joelho para cima) e o quadril ainda gira um pouco para o lado que o pé pede
        reto = giro(leva(-zp, u), o["yp"]); pede = np.cross(-f, tira(giro(Rf, PE0[s]), f)); g = ang_em(f, reto, pede); reto = giro(rot(u, np.clip(g, -40, 40) * suave(np.abs(g), 150, 100)), reto)
        tras = un(w * un(tira(f, u)) + (1 - w) * un(tira(-reto, u))); poe(t, eixos(u, tras, t)); tc = un(w * -un(tira(u, f)) + (1 - w) * un(tira(tras, f))); poe(c, eixos(f, tc, c))
        # pé no chão gira na vertical para acompanhar o joelho; todos ficam dentro do que o tornozelo faz
        m = Rf[:, :, 1]; w = suave(fl, 6, 25)[:, None]; fr = un(w * un(tira(-tc, CIMA)) + (1 - w) * un(tira(o["yp"], CIMA))); alt, alt2 = (G[IX["foot_" + q]][:, 2, 3] for q in (s, "rl"[s == "r"])); piso = min(alt.min(), alt2.min()); chao = ((alt < piso + .07) | (alt < alt2 + .03) & (alt < piso + .22)) & (np.abs(m[:, 2]) < .8); lado = 1 if s == "l" else -1; dv = volta180(rumo(m) - rumo(fr)); q = np.clip(dv * lado, -18, 42) * lado
        poe(p, tornozelo(np.where((chao & (np.abs(q - dv) >= 6))[:, None, None], rot(np.broadcast_to(CIMA, m.shape), q - dv) @ Rf, Rf), f, -tc, s, chao))
        # ---- braços
        t, c, h = "upperarm_" + s, "lowerarm_" + s, "hand_" + s; S = X(t).copy(); E, W = ik2(S, *o["braco" + s], COMP[t], COMP[c]); u, f = un(E - S), un(W - E); fl = ang(u, f); w = suave(fl, 8, 24)[:, None]; den = un(w * un(tira(f, u)) + (1 - w) * un(tira(giro(leva(R[t][:, :, 1], u), giro(R[t], LOC[t])), u))); poe(t, eixos(u, den, t)); dc = un(w * -un(tira(u, f)) + (1 - w) * un(tira(den, f))); B0 = eixos(f, dc, c)
        uv, fv = R[t][:, :, 1], R[c][:, :, 1]; bom = (np.linalg.norm(E - G[IX[c]][:, :3, 3], axis=1) < .05) & (np.linalg.norm(W - G[IX[h]][:, :3, 3], axis=1) < .05); tau = ang_em(fv, un(-tira(uv, fv)), giro(R[c], LOC[c])) * suave(ang(uv, fv), 10, 30); Rel = np.swapaxes(R[c], 1, 2) @ R[h]
        if h in ARMADA: tau = ang_em(f, giro(B0, LOC[c]), giro(leva(R[h][:, :, 1], f) @ R[h] @ np.swapaxes(REL0[h], 0, 1), LOC[c])); poe(c, rot(f, np.clip(tau, -95, 95)) @ B0); poe(h, R[h]); continue      # a arma aponta para onde sempre apontou; o antebraço torce junto com ela
        bom &= np.abs(tau) < 95; pt, pr = PUNHO.get(s, (0., REL0[h])); tau = np.clip(preenche(bom, tau, pt), -85, 85); poe(c, rot(f, tau) @ B0); poe(h, np.where(bom[:, None, None], R[h], rigido(N[IX[c]]) @ preenche(bom, Rel, pr)))
        if s not in PUNHO and bom.any(): k = int(np.flatnonzero(bom)[0]); PUNHO[s] = (tau[k], Rel[k])
    if not acao.startswith(NO_AR): pisa(N, X, R, poe)
    for g in GESTOS.get(acao, []): "braco" in g and gesto(L, N, poe, g, o["yc"], zc)
    return L, N
NO_AR = ("jump", "knockdown", "getup", "passinho", "tesoura", "limiar_", "ascensao", "lobo_", "vira_lobo")
def pisa(N, X, R, poe):
    """pé de apoio na ponta, com a canela em pé, é leitura errada do desenho (ninguém pousa como bailarina): a sola deita no chão, e a perna estica se o outro pé já estava mais baixo"""
    Z_ = lambda b: X(b)[:, 2]; ponta = {s: giro(rigido(N[IX["foot_" + s]]), R0[IX["foot_" + s]][:3, :3].T @ FRENTE) for s in "lr"}; can = {s: un(X("foot_" + s) - X("calf_" + s)) for s in "lr"}; baixo = np.minimum(Z_("foot_l"), Z_("foot_r")); w = {s: suave(-ponta[s][:, 2], .62, .82) * suave(-can[s][:, 2], .72, .84) * (Z_("foot_" + s) < baixo + .10) for s in "lr"}
    for s in "lr":
        if not (w[s] > .01).any(): continue
        fr = tira(giro(rigido(N[IX["calf_" + s]]), -LOC["calf_" + s]), CIMA); chato = canela(np.broadcast_to(-CIMA, fr.shape), fr) @ canela(-CIMA, FRENTE).T @ R0[IX["foot_" + s]][:3, :3]; poe("foot_" + s, entre(rigido(N[IX["foot_" + s]]), chato, w[s]), w[s] > .01); PISOU.setdefault(s, []).append(w[s])
    sola = {s: np.minimum(Z_("foot_" + s) - P0["foot_" + s][2], Z_("ball_" + s) - P0["ball_" + s][2]) for s in "lr"}; chao = np.minimum(sola["l"], sola["r"])
    for s in "lr":
        h = np.clip(sola[s] - chao, 0, .18) * w[s]
        if h.max() < .004: continue
        t, c, p = "thigh_" + s, "calf_" + s, "foot_" + s; H, K, A = X(t).copy(), X(c).copy(), X(p).copy(); K2, A2 = ik2(H, K, A - h[:, None] * CIMA, COMP[t], COMP[c]); pe = rigido(N[IX[p]]).copy(); on = h > .002
        poe(t, leva(K - H, K2 - H) @ rigido(N[IX[t]]), on); poe(c, leva(un(giro(rigido(N[IX[c]]), np.array([0, 1., 0]))), A2 - K2) @ rigido(N[IX[c]]), on); poe(p, pe, on)
PISOU = {}
REL0 = {"hand_" + s: R0[IX["lowerarm_" + s]][:3, :3].T @ R0[IX["hand_" + s]][:3, :3] for s in "lr"}
def esticado(G): return np.any([np.abs(np.linalg.norm(G[IX[b]][:, :3, 3] - G[IX[f + b[-1]]][:, :3, 3], axis=1) / COMP[b] - 1) > .03 for b in COMP for f in [{"thigh_": "calf_", "calf_": "foot_", "upperarm_": "lowerarm_", "lowerarm_": "hand_"}[b[:-1]]]], axis=0)
def mudou(G, N):
    """em quantos quadros cada parte mudou de verdade: lugar (> 3 cm, contando a profundidade) ou giro do osso (> 15 graus)"""
    r = {}
    for nome, bs in (("bacia", ["pelvis"]), ("peito", ["spine_03"]), ("cabeça", ["head"]), *[(m + s, [b + s for b in q]) for s in ("_l", "_r") for m, q in (("braço", ("upperarm", "lowerarm", "hand")), ("perna", ("thigh", "calf")), ("pé", ("foot",)))]):
        r[nome] = np.any([(np.linalg.norm(G[IX[b]][:, :3, 3] - N[IX[b]][:, :3, 3], axis=1) > .03) | (np.einsum("nji,nji->n", rigido(G[IX[b]]), rigido(N[IX[b]])) < 1 + 2 * np.cos(np.radians(15))) for b in bs], axis=0)
    return r
MIRA = ("jab", "cross", "kick_", "crouch", "jump_", "block", "gancho", "dash_", "walk_")      # golpes e guarda: o olho fica no rival
JB = ["hand_l", "hand_r", "foot_l", "foot_r", "head", "calf_l", "calf_r", "lowerarm_l", "lowerarm_r", "upperarm_l", "upperarm_r", "thigh_l", "thigh_r"]
if __name__ == "__main__":
    ACS = [k[:-2] for k in Z if k.endswith("|L")]; ACS.sort(key=lambda a: (a not in ("idle", "crouch"), a != "idle", a)); FIXO = {}; LACO = {"idle", "walk_fwd", "walk_back", "crouch", "passinho"}
    for a in ACS:
        if QUAIS and a not in QUAIS and a not in ("idle", "crouch"): continue
        L, T = Z[a + "|L"], Z[a + "|T"]; G = fk(L, T); pel = G[IX["pelvis"]][:, :3, 3]; F = np.stack([tira(G[IX[b]][:, :3, 3] - pel, D) for b in JB], 1); ini = fim = None
        for f0, A in FIXO.values():      # começa ou termina na guarda (em pé ou agachado)? então a profundidade tem que bater com a dela
            if np.abs(F[0] - f0).max() < .03: ini = A
            if np.abs(F[-1] - f0).max() < .03 and a not in LACO: fim = A
        o, G, pel = resolve(L, T, ini, fim, a in LACO); Ln, N = monta(L, T, G, o, a.startswith(MIRA), a); mole = esticado(G)
        if mole.any(): Ln[mole] = L[mole]; N = fk(Ln, T)      # corpo que derrete e estica de propósito (Thallow) fica como foi feito
        mexe = mudou(G, N)
        if a in ("idle", "crouch"): FIXO[a] = (F[0], o["guarda"])
        er = np.stack([np.linalg.norm(tira(N[IX[b]][:, :3, 3] - G[IX[b]][:, :3, 3], D), axis=1) * PX for b in JB]); q = np.unravel_index(er[:4].argmax(), er[:4].shape); Z[a + "|L"] = Ln
        for g in GESTOS.get(a, []):
            w = suave(np.interp(np.arange(len(L)), *zip(*g["pesos"])), 0, 1)
            if g.get("guarda"): guarda(Z, a, w, g.get("lados", "lr"))
            if "olha" in g: olha(Z, a, w, g["olha"])
            if "dedos" in g: fecha(Z, a, w, g["dedos"], g.get("lados", "lr"))
        if HASTE and a + "|H" in Z: Z[a + "|H"][:, :3, 3] += N[IX[HASTE]][:, :3, 3] - G[IX[HASTE]][:, :3, 3]
        print("%-13s bacia %s peito %s | %s | mão/pé na tela %.1f px (%s q%d), outros %.0f | custo %.1f" % (a, "".join("x" if v else "." for v in o["ap"]), "".join("x" if v else "." for v in o["ac"]), " ".join(f"{k}:{int(v.sum())}" for k, v in mexe.items() if v.any()), er[:4].max(), JB[q[0]], q[1], er[4:].max(), max(o["custo " + k + s].max() for k in ("perna", "braco") for s in "lr")), flush=True)
    np.savez_compressed(sai, **Z); print("JUNTAS OK", sai, "tronco %.2f x %.2f" % (LX, LY))
