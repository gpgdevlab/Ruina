"""Cria a animação de rolar para trás (levantar segurando "trás") a partir das poses que o lutador já tem: deitado, agachado e guarda.
Quem cai fica de costas, com os pés para o rival: basta puxar os joelhos, passar por cima dos ombros e sair agachado. O corpo gira 270 graus;
as juntas vão de uma pose para a outra. Quem anda para trás é o jogo (lutador.gd, "rolando"): aqui o centro do corpo quase não sai do lugar.
uso: python rola.py <modelo.blend> <poses.npz> <saida.npz> [coxa=125] [joelho=128] [curva=52] [arma=]
     arma=1:28,2:10  arma comprida: em cada quadro (de 0 a 10), quantos graus o punho abre para fora, para a haste não cruzar a perna
     coxa, joelho: o quanto a perna encolhe, em graus (menos para barriga e armadura grossas).  curva: o quanto as costas arredondam.
Depois: pano.py (seco) e assenta.py só para a ação "rola", como no gancho."""
import bpy, sys, math
import numpy as np
from mathutils import Matrix
ent, pz, sai = sys.argv[1:4]; OP = dict(a.split("=", 1) for a in sys.argv[4:]); COXA, JOELHO, CURVA = (float(OP.get(k, v)) for k, v in (("coxa", 125), ("joelho", 128), ("curva", 52)))
ARMA = {int(a): float(b) for a, b in (x.split(":") for x in OP.get("arma", "").split(",") if x)}
bpy.ops.wm.open_mainfile(filepath=ent); BS = next(o for o in bpy.data.objects if o.type == "ARMATURE").data.bones
z = np.load(pz); OS = [str(b) for b in z["ossos"]]; IX = {b: i for i, b in enumerate(OS)}; PAI = [IX[BS[b].parent.name] if b in BS and BS[b].parent else -1 for b in OS]
VIVO = [i for i, b in enumerate(OS) if b in BS]; R0 = {i: np.array(BS[OS[i]].matrix_local) for i in VIVO}; QD = IX["pelvis"]; inv = np.linalg.inv
base = lambda G, i: (G[PAI[i]] @ inv(R0[PAI[i]]) if PAI[i] >= 0 else np.eye(4)) @ R0[i]      # osso antes do giro próprio
def fk(P):
    L, tr = P; G = {}
    for i in VIVO:
        G[i] = base(G, i) @ L[i]
        if i == QD: G[i][:3, 3] += tr
    return G
def rigido(A): U, _, V = np.linalg.svd(A[:3, :3]); return U @ V
def rot(e, g): e = np.array(e, float) / np.linalg.norm(e); K = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); g = math.radians(g); return np.eye(3) + math.sin(g) * K + (1 - math.cos(g)) * K @ K
def mistura(A, B, u):
    L = A[0].copy(); q = lambda M: Matrix(rigido(M).tolist()).to_quaternion()
    for i in range(len(L)):
        e = np.linalg.norm(A[0][i][:3, :3], axis=0) * (1 - u) + np.linalg.norm(B[0][i][:3, :3], axis=0) * u; L[i] = A[0][i] * (1 - u) + B[0][i] * u; L[i][:3, :3] = np.array(q(A[0][i]).slerp(q(B[0][i]), u).to_matrix()) * e
    return L, A[1] * (1 - u) + B[1] * u
def gira(P, b, R):
    """gira o osso b (e tudo abaixo dele) em volta da própria raiz, nos eixos do lutador"""
    G = fk(P); i = IX[b]; L = P[0].copy(); N = np.eye(4); N[:3, :3] = R @ G[i][:3, :3]; L[i] = inv(base(G, i)) @ N; L[i][:3, 3] = P[0][i][:3, 3]; return L, P[1]
def aponta(P, b, filho, d):
    """menor giro que leva o osso b (até a raiz do filho) para a direção d"""
    G = fk(P); a = G[IX[filho]][:3, 3] - G[IX[b]][:3, 3]; a /= np.linalg.norm(a); d = np.array(d, float) / np.linalg.norm(d); v = np.cross(a, d); return gira(P, b, rot(v + 1e-9, math.degrees(math.atan2(np.linalg.norm(v), a @ d))))
def inclina(P):
    """graus que o tronco está tombado para trás (0 em pé, 90 deitado de costas)"""
    u = (fk(P)[QD] @ inv(R0[QD]))[:3, 2]; return math.degrees(math.atan2(u[1], u[2]))
def poe(P, g): return gira(P, "pelvis", rot((1, 0, 0), inclina(P) - g))      # a mesma pose, tombada em g graus
def centro(P): G = fk(P); return np.mean([G[IX[b]][:3, 3] for b in ("pelvis", "pelvis", "spine_02", "spine_03", "head", "calf_l", "calf_r")], 0)
q = lambda a, k: (z[a + "|L"][k].copy(), z[a + "|T"][k].copy())
KD, CR, ID = q("knockdown", -1), q("crouch", 0), q("idle", 0); a_kd, a_cr, a_id = inclina(KD), inclina(CR), inclina(ID); kd, cr, idl = poe(KD, 0), poe(CR, 0), poe(ID, 0)
# encolhido: joelhos no peito, costas redondas, queixo baixo. Parte do agachado, que já tem os joelhos dobrados e a guarda (e a arma) perto do corpo
E = cr
for b, g in (("spine_01", .3), ("spine_02", .35), ("spine_03", .35), ("head", .72)): E = gira(E, b, rot((1, 0, 0), CURVA * g))
for s, x in (("l", .13), ("r", -.13)):
    c, j = math.radians(COXA), math.radians(COXA - JOELHO); E = aponta(E, "thigh_" + s, "calf_" + s, (x, -math.sin(c), -math.cos(c))); E = aponta(E, "calf_" + s, "foot_" + s, (x * .3, -math.sin(j), -math.cos(j)))
F = 360; Q = [(mistura(kd, E, .40), a_kd + 4), (mistura(kd, E, .82), 112), (E, 150), (E, 194), (E, 238), (mistura(E, cr, .30), 282), (mistura(E, cr, .72), 318), (mistura(E, cr, .96), F + a_cr - 4), (cr, F + a_cr), (mistura(cr, idl, .55), F + a_cr * .45 + a_id * .55), (idl, F + a_id)]
c0, c1, n = centro(KD), centro(ID), len(Q); R = []
for k, (P, g) in enumerate(Q):
    P = poe(P, g); P = gira(P, "hand_r", rot((0, 1, 0), -ARMA.get(k, 0))) if k in ARMA else P; P = (P[0], P[1].copy()); u = min(1, k / (n - 3)); u = u * u * (3 - 2 * u); P[1][:2] += (c0 * (1 - u) + c1 * u - centro(P))[:2]; G = fk(P); P[1][2] += .10 - min(G[i][2, 3] for i in VIVO if OS[i].split("_")[0] in ("pelvis", "spine", "head", "foot", "ball", "calf")); R.append(P)      # o assenta.py acerta a altura pelo corpo de verdade
R[-1] = ID; np.savez_compressed(sai, **{k: z[k] for k in z.files if k[:5] != "rola|"}, **{"rola|L": np.array([p[0] for p in R]), "rola|T": np.array([p[1] for p in R])})
print("ROLA OK", len(R), "quadros | tomba %.0f, agacha %.0f, guarda %.0f | centro (y): %s" % (a_kd, a_cr, a_id, " ".join("%.2f" % centro(p)[1] for p in R)))
