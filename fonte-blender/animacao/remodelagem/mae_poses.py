"""Os movimentos da Mãe das Mil Faces. Cada máscara luta como alguém que ela já engoliu: o corpo repete os golpes desse lutador, e as raízes das costas têm física própria.
uso: python mae_poses.py corpo <mae.blend> <rosto 0|1|2> <saida.npz>        as poses do lutador da máscara no corpo dela, mais as ações só dela
     python mae_poses.py raizes <mae.blend> <poses.npz já assentadas> <saida.npz>      calcula os ossos das raízes em cada quadro
Entre um e outro: pano.py (seco) e assenta.py."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix
AQ = os.path.dirname(os.path.abspath(__file__)); MODO, ent = sys.argv[1:3]; inv = np.linalg.inv; DE = ("sael", "calyx", "limiar")
TIRA = ("special", "rajada", "limiar_", "victory", "intro")
def ossos(arq):
    bpy.ops.wm.open_mainfile(filepath=arq); a = next(o for o in bpy.data.objects if o.type == "ARMATURE"); return {b.name: np.array(b.matrix_local) for b in a.data.bones}, {b.name: b.parent.name if b.parent else None for b in a.data.bones}, json.loads(a.get("pano_cfg", "{}"))
class Rig:
    def __init__(s, R0, PAI, OS): s.OS = OS; s.IX = {b: i for i, b in enumerate(OS)}; s.R0 = R0; s.PAI = PAI; s.V = [b for b in OS if b in R0]
    def base(s, G, b): p = s.PAI[b]; return (G[p] @ inv(s.R0[p]) if p in G else np.eye(4)) @ s.R0[b]
    def fk(s, L, tr):
        G = {}
        for b in s.V:
            G[b] = s.base(G, b) @ L[s.IX[b]]
            if b == "pelvis": G[b][:3, 3] += tr
        return G
def rig(A): U, _, W = np.linalg.svd(A[:3, :3]); return U @ W
def rot(e, g): e = np.array(e, float) / np.linalg.norm(e); g = math.radians(g); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); return np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K
def slerp(A, B, u): q = lambda M: Matrix(rig(M).tolist()).to_quaternion(); return np.array(q(A).slerp(q(B), u).to_matrix())
s3 = lambda u: (lambda u: u * u * (3 - 2 * u))(min(1., max(0., u)))
RD, PD, CFG = ossos(ent)
# ================================================================ corpo
if MODO == "corpo":
    ROSTO, sai = int(sys.argv[3]), sys.argv[4]; OD = [b for b in RD if not b.startswith(("raiz", "pano_"))]; D = Rig(RD, PD, OD); RT, PT, _ = ossos(AQ + "/../../modelos/thor.blend")
    def passa(quem, R0, PAI, so=None):
        """as poses de outro lutador neste corpo: o giro de cada osso, no mundo, é o mesmo"""
        z = np.load(AQ + "/poses/%s.npz" % quem); O = Rig(R0, PAI, [str(b) for b in z["ossos"]]); alt = RD["pelvis"][2, 3] / R0["pelvis"][2, 3]; R = {}
        for k in z.files:
            a = k[:-2]
            if not k.endswith("|L") or (so is not None and a not in so) or (so is None and a.startswith(TIRA)): continue
            LL, TT = [], []
            for L, tr in zip(z[k], z[a + "|T"]):
                G = O.fk(L, tr); N = np.tile(np.eye(4), (len(OD), 1, 1)); H = {}
                for b in D.V:
                    B = D.base(H, b); H[b] = B.copy()
                    if b in G: H[b][:3, :3] = rig(G[b]) @ R0[b][:3, :3].T @ RD[b][:3, :3]; N[D.IX[b]] = inv(B) @ H[b]
                    if b == "pelvis": t = tr * alt; H[b][:3, 3] += t
                LL.append(N); TT.append(tr * alt)
            R[a] = (np.array(LL), np.array(TT))
        return R
    A = passa(DE[ROSTO], *ossos(AQ + "/../../modelos/%s.blend" % DE[ROSTO])[:2]); A.update(passa("thor", RT, PT, ("passinho",)))
    def mistura(P, Q, u): L = P[0].copy(); [L[i].__setitem__((slice(0, 3), slice(0, 3)), slerp(P[0][i], Q[0][i], u)) for i in range(len(L))]; return L, P[1] * (1 - u) + Q[1] * u
    def gira(P, b, R): G = D.fk(*P); i = D.IX[b]; L = P[0].copy(); N = np.eye(4); N[:3, :3] = R @ G[b][:3, :3]; L[i][:3, :3] = rig(inv(D.base(G, b)) @ N); return L, P[1]
    q = lambda a, k: (A[a][0][k].copy(), A[a][1][k].copy()); ID, DEF, AG = q("idle", 0), q("block", -1), q("crouch", 0)
    def curva(P, g, cab=0.):      # dobra as costas para a frente
        for b, k in (("spine_01", .3), ("spine_02", .35), ("spine_03", .35)): P = gira(P, b, rot((1, 0, 0), g * k))
        return gira(P, "head", rot((1, 0, 0), cab)) if cab else P
    FE = curva(mistura(mistura(ID, DEF, .75), AG, .35), 26, 14)      # encolhida, com as mãos no rosto: é nela que a flor de raízes fecha
    def acao(nome, KS):      # KS: [(quadro, pose)]
        n = KS[-1][0] + 1; R = []
        for f in range(n):
            j = max(i for i, (k, _) in enumerate(KS) if k <= f); a, P = KS[j]; b, Q = KS[min(j + 1, len(KS) - 1)]; R.append(mistura(P, Q, s3((f - a) / max(1, b - a))) if b > a else P)
        A[nome] = (np.array([r[0] for r in R]), np.array([r[1] for r in R]))
    acao("mae_fecha", [(0, ID), (4, FE), (7, FE)])
    # abre já golpeando, com o golpe mais longo da máscara nova
    G_, ini = (("cross", 2), ("kick_round", 4), ("jump_kick", 1))[ROSTO]; gl, gt = A[G_]; n = len(gl); K = [(0, FE), (1, mistura(FE, (gl[ini], gt[ini]), .5))] + [(2 + i, (gl[ini + i], gt[ini + i])) for i in range(n - ini)]
    if ROSTO == 2: a = K[-1][0]; K += [(a + 1, (gl[-1], gt[-1])), (a + 3, mistura(q("jump_kick", 0), AG, .8)), (a + 6, ID)]      # joelhada voadora: quem sobe é o jogo; aqui ela pousa
    acao("mae_abre", K)
    PL = curva(mistura(ID, AG, .55), 24, -16); acao("special", [(0, ID), (3, curva(ID, -10, -4)), (6, PL), (12, PL), (17, ID)])      # crava as raízes no chão
    LV = curva(gira(gira(ID, "upperarm_l", rot((1, 0, 0), 10)), "upperarm_r", rot((1, 0, 0), 10)), -7, -6); acao("intro", [(0, curva(FE, 10)), (6, curva(FE, 10)), (10, LV), (14, LV), (20, ID)])
    tomba = lambda P, g: gira(P, "head", rot((0, 1, 0), g)); V0 = mistura(ID, q("walk_fwd", 0), .0); acao("victory", [(0, ID), (6, curva(ID, -8, -2)), (13, tomba(curva(ID, -8, 4), 20)), (18, tomba(curva(ID, -7, 4), 24)), (23, tomba(curva(ID, -8, 4), 20))])
    np.savez_compressed(sai, ossos=np.array(OD), **{a + "|L": v[0] for a, v in A.items()}, **{a + "|T": v[1] for a, v in A.items()}); print("CORPO OK", DE[ROSTO], {a: len(v[0]) for a, v in A.items()}); sys.exit()
# ================================================================ raízes: cada braço é uma corrente de 5 pontos + a máscara, puxada para a pose de descanso, com peso, atraso, chão e corpo
pz, sai = sys.argv[3:5]; z = np.load(pz); OS = [str(b) for b in z["ossos"] if not str(b).startswith("raiz")]; NV = ["raiz%d_%s" % (i, k) for i in range(6) for k in ("1", "2", "3", "4", "m")]; T = OS + NV; rg = Rig(RD, PD, T)
JU = np.array(CFG["raizes"]["juntas"]); MS = np.array(CFG["raizes"]["mascara"]); X0 = np.concatenate([JU, MS[:, None]], 1); CP = np.linalg.norm(np.diff(X0, axis=1), axis=2); S3 = RD["spine_03"]; SUB = 4; PISO = .035
LOOP = ("idle", "walk_fwd", "walk_back", "crouch", "passinho", "victory_"); SOBE = np.array([0., .10, .30, .55, .80, 1.])
def smooth(a, b, x): return s3((x - a) / (b - a))
def alvo(ac, f, n, Sg, G, i):
    """onde os 6 pontos do braço i querem ficar no quadro f (pode ser fração)"""
    a0 = (Sg @ np.append(X0[i, 0], 1))[:3]; pres = (Sg @ np.concatenate([X0[i], np.ones((6, 1))], 1).T).T[:, :3]; solto = X0[i] - X0[i, 0] + a0; u = np.array([0, .15, .35, .5, .6, .65])[:, None]; X = pres * (1 - u) + solto * u      # perto do ombro segue o corpo; a ponta fica em pé
    w = 2 * math.pi * f / n; am = np.array([0, .010, .024, .040, .055, .060])[:, None]; lp = ac.startswith(LOOP) or ac == "_"; k = 2 if n > 30 else 1
    if lp: X = X + am * np.array([math.sin(k * w + i * 1.9) * .5, math.sin(k * w + i * 1.1), math.cos(k * w + i * 2.3) * .8])
    cab = (G["head"] @ inv(RD["head"]) @ np.append([0, -.055, 1.735], 1))[:3]
    fecha = {"mae_fecha": smooth(1, 5.5, f), "mae_abre": 1 - smooth(0, 2.2, f), "intro": 1 - smooth(7, 10.5, f)}.get(ac, 0.)
    if fecha > 0:      # flor fechada: as máscaras em volta da cabeça, viradas para fora, sem deixar ver o rosto
        d = (-.24, -.10, .16) if i == 0 else None; an = math.radians(-60 + 60 * i); c = cab + np.array([-.16 if i % 2 else -.05, -.15 * math.cos(an) - .06, .17 * math.sin(an) + .01]); meio = (a0 + c) / 2 + np.array([.10 if i % 2 else -.16, .30, .16 + .05 * i]); t = np.linspace(0, 1, 6)[:, None]; F = (1 - t) ** 2 * a0 + 2 * t * (1 - t) * meio + t * t * c; X = X * (1 - fecha) + F * fecha
    leque = {"victory": smooth(3, 9, f), "intro": smooth(8.5, 11, f) * (1 - smooth(14, 19, f))}.get(ac, 0.)
    if leque > 0:      # roda aberta atrás dela
        an = math.radians((8, 40, 72, 108, 140, 172)[(0, 5, 2, 3, 1, 4)[i]] + (3 * math.sin(2 * math.pi * (f - 13) / 10 + i) if ac == "victory" else 0)); c = a0 + np.array([(-1) ** i * .16, .34 - .86 * math.cos(an) * .75, .10 + .88 * math.sin(an)]); t = np.linspace(0, 1, 6)[:, None]; F = a0 * (1 - t) + c * t + np.sin(t * math.pi) * np.array([0, .10, .05]); X = X * (1 - leque) + F * leque
    crava = smooth(3.2, 6, f) * (1 - smooth(12, 16, f)) if ac == "special" else 0.
    ergue = smooth(.5, 3.2, f) * (1 - smooth(3.4, 5.4, f)) if ac == "special" else 0.
    if crava > 0:      # sobe em arco e entra no chão, atrás e dos lados
        c = np.array([(-1) ** i * (.12 + .05 * i), .06 + .11 * i, -1.15]); t = np.linspace(0, 1, 6)[:, None]; F = (1 - t) ** 2 * a0 + 2 * t * (1 - t) * np.array([c[0] * 1.2, c[1] * .9 + .14, a0[2] + .62]) + t * t * c; X = X * (1 - crava) + F * crava
    if ergue > 0: X = X + np.array([0, .02, .20])[None] * SOBE[:, None] * ergue
    dur = max(fecha, crava, leque * .6); return X, dur, 1 + 1.35 * crava      # para chegar ao chão a raiz cresce
def simula(ac, L, TR, X=None, V=None, grava=True):
    n = len(L); Gs = [rg.fk(np.concatenate([L[f], np.tile(np.eye(4), (len(NV), 1, 1))]), TR[f]) for f in range(n)]; Ss = [Gs[f]["spine_03"] @ inv(S3) for f in range(n)]; lp = ac.startswith(LOOP) or ac == "_"; R = []
    for f in range(n):
        for s in range(SUB):
            t_ = f - 1 + (s + 1) / SUB; a = int(math.floor(t_)); u = t_ - a; A_, B_ = (Ss[a % n], Ss[(a + 1) % n]) if lp else (Ss[max(0, a)], Ss[min(n - 1, max(0, a + 1))]); Sg = np.eye(4); Sg[:3, :3] = slerp(A_, B_, u); Sg[:3, 3] = A_[:3, 3] * (1 - u) + B_[:3, 3] * u; G = Gs[f]
            Y = [alvo(ac, max(0, t_) if not lp else t_ % n, n, Sg, G, i) for i in range(6)]; al = np.array([y[0] for y in Y]); du = np.array([y[1] for y in Y])[:, None, None]; CE = CP * Y[0][2]
            if X is None: X, V = al.copy(), np.zeros_like(al)
            rj = np.array([1., .55, .34, .25, .20, .18])[None, :, None]; rj = rj + (1 - rj) * du * .75; V = V * (.80 - .35 * du) + (al - X) * rj * .55; X = X + V * .62 * (1 + 0 * du); Xa = X.copy(); X[:, 0] = al[:, 0]
            livre = ac == "special"
            for _ in range(5):
                for k in range(5): d = X[:, k + 1] - X[:, k]; m = np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; e = d * (1 - CE[:, k:k + 1] / m); X[:, k + 1] -= e * (1. if k == 0 else .75); X[:, k] += 0 if k == 0 else e * .25
                if not livre: X[:, 1:4, 2] = np.maximum(X[:, 1:4, 2], PISO); X[:, 4, 2] = np.maximum(X[:, 4, 2], .13); X[:, 5, 2] = np.maximum(X[:, 5, 2], .185)
                if du.max() < .3:      # não atravessa o corpo: cilindro da bacia à cabeça
                    p0, p1 = G["pelvis"][:3, 3], G["head"][:3, 3] + G["head"][:3, 1] * .16; e = p1 - p0; c = np.clip(((X - p0) @ e) / (e @ e), 0, 1)[..., None]; w = X - p0 - c * e; m = np.linalg.norm(w, axis=2, keepdims=True) + 1e-9; r = np.array([0, .15, .20, .22, .24, .27])[None, :, None]; X = np.where(m < r, X + w / m * (r - m) * .7, X)
                X[:, 0] = al[:, 0]
            V = V + (X - Xa) * .35
        R.append((X.copy(), V.copy()))
    return R, Gs
def ossifica(X, G, vol):
    """pontos -> matrizes dos ossos das raízes"""
    H = dict(G); SR = rig(G["spine_03"]) @ S3[:3, :3].T; L = []
    for i in range(6):
        Q = SR.copy()
        for k in range(4):
            b = "raiz%d_%d" % (i, k + 1); d0 = Q @ (X0[i, k + 1] - X0[i, k]); d1 = X[i, k + 1] - X[i, k]; d0, d1 = d0 / np.linalg.norm(d0), d1 / np.linalg.norm(d1); v = np.cross(d0, d1); m = np.linalg.norm(v); Q = (rot(v, math.degrees(math.atan2(m, d0 @ d1))) if m > 1e-6 else np.eye(3)) @ Q
            B = rg.base(H, b); M_ = np.eye(4); M_[:3, :3] = Q @ RD[b][:3, :3]; M_[:3, 3] = X[i, k]; H[b] = M_; L.append(inv(B) @ M_)
        b = "raiz%d_m" % i; e = X[i, 5] - X[i, 4]; e0 = X0[i, 5] - X0[i, 4]; bal = np.clip((e / np.linalg.norm(e) - e0 / np.linalg.norm(e0)) * 24, -26, 26); R_ = rot((0, 1, 0), bal[0] * .6) @ rot((1, 0, 0), -bal[1]) @ rot((0, 0, 1), vol[i])      # a máscara olha sempre para fora, e balança um pouco com a raiz
        B = rg.base(H, b); M_ = np.eye(4); M_[:3, :3] = R_ @ RD[b][:3, :3]; c0 = X0[i, 5] - RD[b][:3, 3]; M_[:3, 3] = X[i, 5] - R_ @ c0; H[b] = M_; L.append(inv(B) @ M_)
    return np.array(L)
A = {k[:-2]: (z[k], z[k[:-1] + "T"]) for k in z.files if k.endswith("|L")}; nb = len(OS); ix = [list(map(str, z["ossos"])).index(b) for b in OS]; A = {a: (L[:, ix], t) for a, (L, t) in A.items()}; SAI = {}
def roda(ac, X=None, V=None):
    L, t = A[ac]; lp = ac.startswith(LOOP) or ac == "_"
    if lp:
        for _ in range(3): R, Gs = simula(ac, L, t, X, V); X, V = R[-1]
    else: R, Gs = simula(ac, L, t, X, V)
    return R, Gs
Ri, _ = roda("idle"); X1, V1 = Ri[-1]; VOL = lambda ac, f: [(-28 if i % 2 else 24) * {"mae_fecha": smooth(1, 5, f), "mae_abre": 1 - smooth(0, 2, f), "intro": 1 - smooth(7, 10, f)}.get(ac, 0.) for i in range(6)]
INI = {"getup": "knockdown", "rola": "knockdown", "jump_kick": "jump", "jump_punch": "jump", "crouch_punch": "crouch", "crouch_kick": "crouch", "gancho": "crouch", "crouch_block": "crouch", "crouch_hit": "crouch", "mae_abre": "mae_fecha"}; FIM = {}
VOLTA = ("jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "getup", "rola", "special", "intro", "mae_abre"); CRC = ("crouch_punch", "crouch_kick", "crouch_hit")
for ac in sorted(A, key=lambda a: (a in INI, a)):
    if INI.get(ac) in FIM: X, V = FIM[INI[ac]]
    elif ac == "intro": X = V = None
    else: X, V = X1, V1
    R, Gs = roda(ac, None if X is None else X.copy(), None if V is None else V.copy()); FIM[ac] = R[min(len(R) - 1, 6) if ac == "jump" else -1]; n = len(R)
    if ac in VOLTA + CRC:      # os últimos quadros encostam na guarda, para emendar sem salto
        F = Ri[0][0] if ac in VOLTA else FIM["crouch"][0]
        for j, u in ((n - 1, .85), (n - 2, .5), (n - 3, .22)): R[j] = (R[j][0] * (1 - u) + F * u, R[j][1])
    SAI[ac + "|L"] = np.array([np.concatenate([A[ac][0][f], ossifica(R[f][0], Gs[f], VOL(ac, f))]) for f in range(n)]); SAI[ac + "|T"] = A[ac][1]
np.savez_compressed(sai, ossos=np.array(T), **SAI); print("RAIZES OK", len(A), "ações")
