"""Cria a animação do gancho (baixo + soco forte) de um lutador a partir das poses que ele já tem: agacha, desce o braço que bate e sobe
esticando as pernas. O braço vem do direto (punho e pegada da arma ficam iguais) e só gira no ombro, então a arma aponta para cima sozinha;
quem dá o direto de braço esticado ganha o cotovelo dobrado, que é o que faz um gancho parecer gancho.
uso: python gancho.py <modelo.blend> <poses.npz> <saida.npz> [l|r] [altura do golpe em graus] [quanto o punho vira para cima, para arma de haste]"""
import bpy, sys, math
import numpy as np
ent, pz, sai = sys.argv[1:4]; LADO = sys.argv[4] if len(sys.argv) > 4 and sys.argv[4] in "lr" else ""; ALTO = float(sys.argv[5]) if len(sys.argv) > 5 else 72.
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); BS = arm.data.bones
z = np.load(pz); OS = [str(b) for b in z["ossos"]]; IX = {b: i for i, b in enumerate(OS)}; PAI = [IX[BS[b].parent.name] if b in BS and BS[b].parent else -1 for b in OS]
VIVO = [i for i, b in enumerate(OS) if b in BS]; R0 = {i: np.array(BS[OS[i]].matrix_local) for i in VIVO}
def fk(P):
    L, tr = P; G = {}
    for i in VIVO:
        p = PAI[i]; m = (R0[i] if p < 0 else np.linalg.inv(R0[p]) @ R0[i]) @ L[i]
        if OS[i] == "pelvis": m = (G[p] if p >= 0 else np.eye(4)) @ m; m[:3, 3] += tr
        elif p >= 0: m = G[p] @ m
        G[i] = m
    return G
def rigido(A): U, _, V = np.linalg.svd(A[:3, :3]); return U @ V
def rot(e, g): e = np.array(e, float) / np.linalg.norm(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); g = math.radians(g); return np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K
def quat(M): from mathutils import Matrix; return Matrix(M.tolist()).to_quaternion()
def mistura(A, B, u, so=None):
    """pose entre A e B. so: só nestes ossos (o resto fica o de A)"""
    L = A[0].copy()
    for i in range(len(L)):
        if so and OS[i] not in so: continue
        e = np.linalg.norm(A[0][i][:3, :3], axis=0) * (1 - u) + np.linalg.norm(B[0][i][:3, :3], axis=0) * u      # osso encolhido = peça escondida (a pistola do Cássio)
        L[i] = A[0][i] * (1 - u) + B[0][i] * u; L[i][:3, :3] = np.array(quat(rigido(A[0][i])).slerp(quat(rigido(B[0][i])), u).to_matrix()) * e
    return L, (A[1] * (1 - u) + B[1] * u if not so or "pelvis" in so else A[1].copy())
def gira_osso(P, b, R):
    """gira o osso b (e tudo abaixo dele) em volta da própria raiz, no espaço do lutador"""
    G = fk(P); i = IX[b]; N = np.eye(4); N[:3, :3] = R @ G[i][:3, :3]; N[:3, 3] = G[i][:3, 3]; p = PAI[i]; L = P[0].copy(); L[i] = np.linalg.inv(G[p] @ np.linalg.inv(R0[p]) @ R0[i]) @ N; L[i][:3, 3] = P[0][i][:3, 3]; return L, P[1]
def braco(P, s, graus, fora=.10):
    """aponta o braço inteiro (ombro até a mão) para a frente e para cima: 0 = horizontal, 90 = reto para o alto"""
    G = fk(P); v = G[IX["hand_" + s]][:3, 3] - G[IX["upperarm_" + s]][:3, 3]; v /= np.linalg.norm(v); a = math.radians(graus); d = np.array([(fora if s == "l" else -fora), -math.cos(a), math.sin(a)]); d /= np.linalg.norm(d)
    x = np.cross(v, d); c = float(v @ d); K = np.array([[0, -x[2], x[1]], [x[2], 0, -x[0]], [-x[1], x[0], 0]]); return gira_osso(P, "upperarm_" + s, np.eye(3) + K + K @ K / max(1e-3, 1 + c))
LOC = {}      # lado para onde o ombro e o antebraço dobram, no eixo de cada osso (pose de descanso)
def un(v): return v / max(1e-9, np.linalg.norm(v))
for s_ in "lr":
    a_, b_ = "upperarm_" + s_, "lowerarm_" + s_; A_, B_ = R0[IX[a_]][:3, :3], R0[IX[b_]][:3, :3]; v = A_.T @ (B_[:, 1] - (B_[:, 1] @ A_[:, 1]) * A_[:, 1]); v[1] = 0; LOC[a_] = un(v)
def dobra(P, s, alvo):
    """cotovelo do gancho. O direto de alguns é de braço esticado, e o mesmo braço apontado para cima não é gancho nenhum: aqui o cotovelo dobra até 'alvo' graus,
    embaixo e na frente, com o antebraço em pé. A mão continua no rumo em que estava, só um pouco mais perto do ombro"""
    G = fk(P); S, E, H = (G[IX[b + s]][:3, 3] for b in ("upperarm_", "lowerarm_", "hand_")); a, b = np.linalg.norm(E - S), np.linalg.norm(H - E); u, f, d = un(E - S), un(H - E), un(H - S)
    if math.degrees(math.acos(np.clip(u @ f, -1, 1))) >= min(alvo, 34): return P
    F = math.radians(alvo); alfa = math.atan2(b * math.sin(F), a + b * math.cos(F)); baixo = un(np.array([0, -math.sin(math.asin(np.clip(d[2], -1, 1)) + .01), -math.cos(math.asin(np.clip(d[2], -1, 1)))])); baixo = un(baixo - (baixo @ d) * d)
    u2 = math.cos(alfa) * d + math.sin(alfa) * baixo; f2 = un(d * math.sqrt(a * a + b * b + 2 * a * b * math.cos(F)) - a * u2); RU, RF = rigido(G[IX["upperarm_" + s]]), rigido(G[IX["lowerarm_" + s]])
    base = lambda y, x: np.stack([y, x, np.cross(y, x)], -1); RU2 = base(u2, un(f2 - (f2 @ u2) * u2)) @ base(np.array([0, 1., 0]), LOC["upperarm_" + s]).T; leva = lambda x, y: rot(np.cross(x, y) + 1e-9, math.degrees(math.atan2(np.linalg.norm(np.cross(x, y)), x @ y)))
    P = gira_osso(P, "upperarm_" + s, RU2 @ RU.T); g = rigido(fk(P)[IX["lowerarm_" + s]]); return gira_osso(P, "lowerarm_" + s, leva(g[:, 1], f2))
def tronco(P, graus):
    """positivo curva para a frente, negativo joga o peito para trás; a cabeça compensa metade para continuar olhando o rival"""
    for b in ("spine_01", "spine_02", "spine_03"): P = gira_osso(P, b, rot((1, 0, 0), graus / 3))
    return gira_osso(P, "head", rot((1, 0, 0), -graus * .5))
q = lambda a, k: (z[a + "|L"][k].copy(), z[a + "|T"][k].copy())
frente = lambda P, s: -(fk(P)[IX["hand_" + s]][1, 3] - fk(P)[IX["pelvis"]][1, 3])
X = [q("cross", k) for k in range(len(z["cross|L"]))]; F = {s: [frente(P, s) for P in X] for s in "lr"}; s = LADO or max("lr", key=lambda s: max(F[s]) - F[s][0]); pico = int(np.argmax(F[s])); D = X[pico]
BR = {o + s for o in ("clavicle_", "upperarm_", "lowerarm_", "hand_", "index_01_", "index_02_", "index_03_", "middle_01_", "middle_02_", "middle_03_", "pinky_01_", "pinky_02_", "pinky_03_", "ring_01_", "ring_02_", "ring_03_", "thumb_01_", "thumb_02_", "thumb_03_")}
CR, ID = q("crouch", 0), q("idle", 0); T0 = fk(CR)[IX["pelvis"]][2, 3], fk(ID)[IX["pelvis"]][2, 3]
f0 = mistura(CR, D, .25, BR)
f1 = braco(tronco(mistura(CR, D, .55, BR), 14), s, -72); f1 = (f1[0], f1[1].copy())
f2 = braco(tronco(mistura(mistura(CR, D, .45), D, 1, BR), 6), s, -18)
f3 = dobra(braco(tronco(mistura(mistura(CR, D, .85), D, 1, BR), -6), s, ALTO * .66), s, 74)
f4 = dobra(braco(tronco(mistura(mistura(D, ID, .45), D, 1, BR), -13), s, ALTO), s, 58)
f5 = dobra(braco(tronco(mistura(mistura(D, ID, .55), D, 1, BR), -11), s, ALTO + 3), s, 54)
f6 = dobra(braco(tronco(mistura(mistura(D, ID, .6), D, .8, BR), -5), s, ALTO * .7), s, 66)
f7 = mistura(f6, ID, .5); f8 = mistura(f6, ID, .85)
PUNHO = float(sys.argv[6]) if len(sys.argv) > 6 else 0.
if PUNHO: f3, f4, f5, f6, f7 = [gira_osso(p, "hand_" + s, rot((1, 0, 0), -PUNHO * u)) for p, u in ((f3, .7), (f4, 1), (f5, 1.05), (f6, .8), (f7, .35))]
Q = [f0, f1, f2, f3, f4, f5, f6, f7, f8, ID]; np.savez(sai, **{k: z[k] for k in z.files if k[:7] != "gancho|"}, **{"gancho|L": np.array([p[0] for p in Q]), "gancho|T": np.array([p[1] for p in Q])})
H = lambda P: fk(P)[IX["hand_" + s]][:3, 3]; print("GANCHO OK braço", s, "pico do direto", pico, "| mão (frente, altura):", " ".join("%.2f,%.2f" % (-H(p)[1], H(p)[2]) for p in Q), "| bacia %.2f -> %.2f" % T0)
