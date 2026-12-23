"""Recupera a pose 3D de cada quadro que está no jogo a partir dos ossos gravados no .json do atlas.
O cassio.blend antigo não tinha vários golpes do jogo (jab, golpes no ar, rasteira, corridas, passinho): eles foram refeitos depois.
Aqui cada quadro parte da pose mais parecida do blend e é ajustado (cinemática inversa por mínimos quadrados) até os 17 ossos
caírem no mesmo lugar da tela. Assim o desenho pode mudar sem mexer em tempo, alcance nem equilíbrio dos golpes.
uso: python poses.py <cassio.blend> <cassio.json> <cassio_passinho.json> <saida.npz>"""
import bpy, sys, os, json
import numpy as np
sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "pipeline")]
import sprite_common as SC
ent, ja, jp, sai = sys.argv[1:5]
bpy.ops.wm.open_mainfile(filepath=ent); sc = bpy.context.scene
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); arm.animation_data_create(); ESC = arm.scale[0]
B = [b.name for b in arm.data.bones]; IX = {b: i for i, b in enumerate(B)}; PAI = [IX[b.parent.name] if b.parent else -1 for b in arm.data.bones]
R0 = np.array([np.array(b.matrix_local) for b in arm.data.bones]); COMP = np.array([b.length for b in arm.data.bones])
REL = np.array([R0[i] if p < 0 else np.linalg.inv(R0[p]) @ R0[i] for i, p in enumerate(PAI)])
def quat_m(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True); w, x, y, z = np.moveaxis(q, -1, 0)
    return np.stack([1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)], -1).reshape(q.shape[:-1] + (3, 3))
def exp_m(v):
    a = np.linalg.norm(v, axis=-1, keepdims=True); s = np.where(a > 1e-8, np.sin(a / 2) / np.maximum(a, 1e-8), .5); return quat_m(np.concatenate([np.cos(a / 2), v * s], -1))
# ---- biblioteca: toda pose do blend (rotação, posição e escala locais)
BIB = []
for a in bpy.data.actions:
    arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]; f0, f1 = a.frame_range
    for t in np.arange(f0, f1 + .01, .5):
        sc.frame_set(int(t), subframe=float(t % 1)); M = np.array([np.array(arm.pose.bones[b].matrix_basis) for b in B]); BIB.append((a.name, float(t), M))
print("biblioteca", len(BIB))
SOLVE = ["pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"] + [x + s for x in ("clavicle", "upperarm", "lowerarm", "hand", "thigh", "calf", "foot") for s in ("_l", "_r")]
SI = [IX[b] for b in SOLVE]; ORD = [i for i in range(len(B))]
NEC = sorted({j for b in SOLVE for j in [IX[b]]} | {0}); JB = [b for b in SC.BONES if b in IX]; JI = np.array([IX[b] for b in JB]); MEIO = np.array([.5 * COMP[IX[b]] if b in SC.MID else 0. for b in JB])
d, right, up = SC.view_dirs(); PRJ = np.array([list(right), list(up)]) * ESC; FUNDO = np.array(list(d))
def fk(L, tr):
    """L: (n, ossos, 4, 4) local; tr: (n, 3) deslocamento da bacia. Devolve as matrizes no espaço do esqueleto (só os ossos do corpo)."""
    n = len(L); G = {}
    for i in NEC:
        p = PAI[i]; m = REL[i] @ L[:, i]; G[i] = m if p < 0 or p not in G else G[p] @ m
    for i in G: G[i] = G[i].copy(); G[i][:, :3, 3] += tr
    return G
def tela(G):
    P = np.stack([G[i][:, :3, 3] + G[i][:, :3, 1] * m for i, m in zip(JI, MEIO)], 1); return P, P @ PRJ.T
LB = np.array([m for *_, m in BIB]); GB = fk(LB, np.zeros((len(LB), 3))); PB, TB = tela(GB); ip = JB.index("pelvis"); TB0 = TB - TB[:, ip:ip + 1]
PESO = np.array([{"pelvis": 1.6, "head": 1.4, "hand_l": 1.4, "hand_r": 1.4, "foot_l": 1.4, "foot_r": 1.4}.get(b, 1.) for b in JB])
PRI = np.array([{"hand": .035, "foot": .035, "calf": .020, "lowe": .012, "clav": .040, "head": .030, "neck": .030}.get(b[:4], .018) for b in SOLVE])
def ajusta(L0, tr0, alvo, w_ref=1.0, it=14):
    """alvo (17, 2) em metros de tela; mínimos quadrados amortecidos com derivada numérica em lote"""
    k = len(SOLVE); x = np.zeros(3 * k + 3); x[-3:] = tr0; lam = 1e-3; g0 = fk(L0[None], tr0[None]); pe = [np.array(g0[IX["foot_" + s]][0, :3, :3]) for s in "lr"]; prof0 = float(tela(g0)[0][0, ip] @ FUNDO)
    def res(X):
        n = len(X); L = np.repeat(L0[None], n, 0); R = exp_m(X[:, :-3].reshape(n, k, 3))
        L[:, SI, :3, :3] = L[:, SI, :3, :3] @ R
        G = fk(L, X[:, -3:]); P, T = tela(G); r = [((T - alvo) * PESO[None, :, None]).reshape(n, -1), (X[:, :-3].reshape(n, k, 3) * PRI[None, :, None] * w_ref).reshape(n, -1), .05 * (P[:, ip] @ FUNDO - prof0)[:, None]]
        for s, q in zip("lr", pe): r.append(.05 * w_ref * (G[IX["foot_" + s]][:, :3, :3] - q).reshape(n, -1))      # o pé guarda a inclinação da pose de partida
        return np.concatenate(r, 1), L, T
    r, L, T = res(x[None]); c = (r[0] ** 2).sum()
    for _ in range(it):
        E = np.eye(len(x)) * 1e-4; J = ((res(x + E)[0] - r) / 1e-4).T; A = J.T @ J; b = J.T @ r[0]
        for _ in range(5):
            dx = np.linalg.solve(A + lam * np.eye(len(x)), -b); r2, L2, T2 = res((x + dx)[None]); c2 = (r2[0] ** 2).sum()
            if c2 < c: x = x + dx; g = c - c2; r, L, T, c = r2, L2, T2, c2; lam = max(lam / 4, 1e-7); break
            lam *= 6
        else: break
        if g < 1e-9: break
    return L[0], x[-3:], float(np.sqrt((((T[0] - alvo)) ** 2).sum(-1)).max()), c
OUT = {}; pior = {}
AN = [("", json.load(open(ja))["animacoes"]), ("", json.load(open(jp))["animacoes"] if os.path.exists(jp) else {})]      # o chefe não tem passinho
FILTRO = set(sys.argv[5].split(",")) if len(sys.argv) > 5 and sys.argv[5] else None
for _, D in AN:
    for a, v in D.items():
        if FILTRO and a not in FILTRO: continue
        Ls, Ts, er, ref = [], [], [], []; ant = None
        for k, q in enumerate(v["quadros"]):
            alvo = np.array([q["ossos"][b] for b in JB]); rel = alvo - alvo[ip]; ds = np.sqrt(((TB0 - rel) ** 2).sum(-1)).mean(1); ds = ds - np.array([.006 if n == a else 0 for n, *_ in BIB]); o = np.argsort(ds); C = []; vistos = set()
            for j in o[:200]:
                n, t, _ = BIB[j]
                if any(n == n2 and abs(t - t2) < 3 for n2, t2 in vistos): continue
                vistos.add((n, t)); C.append((LB[j], j))
                if len(C) >= (1 if ds[o[0]] < .004 else 4): break
            sol = []
            for L0, j in C + ([(ant[0], ant[1])] if ant is not None and ds[o[0]] >= .004 else []):
                T0 = tela(fk(L0[None], np.zeros((1, 3))))[1][0]; dv = alvo[ip] - T0[ip]; tr = np.linalg.lstsq(np.vstack([PRJ, FUNDO]), np.append(dv, 0), rcond=None)[0]
                L, t_, e, c = ajusta(L0, tr, alvo); sol.append((c * (1.0 if ant is None or j != ant[1] else .8), L, t_, e, j))
            c, L, t_, e, j = min(sol, key=lambda s: s[0]); ant = (L, j); Ls.append(L); Ts.append(t_); er.append(e); ref.append(j)
        OUT[a + "|L"] = np.array(Ls); OUT[a + "|T"] = np.array(Ts); pior[a] = max(er)
        print("%-12s %2d quadros, erro máximo %.1f px" % (a, len(er), max(er) * 63), flush=True)
OUT["ossos"] = np.array(B); np.savez_compressed(sai, **OUT)
print("POSES OK pior %.1f px" % (max(pior.values()) * 63))
