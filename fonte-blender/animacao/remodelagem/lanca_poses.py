"""Poses de quem luta com lança nas duas mãos, criadas do zero (o resto do elenco partiu de poses antigas).
Cada pose do golpes_<id>.py diz onde está a lança, não as mãos: "c" (ponto da haste, contado da bacia: frente, lado de longe, cima), "sp" (graus: para cima,
para o lado de longe), "sr"/"sl" (onde cada mão segura, em metros a partir de c) e "two" (1 = a mão esquerda segura; 0 = está livre, em "hl").
Aqui sai o giro de cada punho em volta da haste: em cada quadro testa pegadas e escolhe, para a ação inteira, a de punho mais reto e sem trocar de repente.
A lança é um osso próprio, então as mãos escorregam nela à vontade.
uso: python lanca_poses.py <modelo.blend> <id> <saida.npz> [ações] [folha=palitos.png]"""
import bpy, sys, os, math, json, importlib
import numpy as np
from mathutils import Quaternion, Matrix, Vector
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(AQ, "..", "novos_20_12")]
import posekit as K
ent, cid, sai = sys.argv[1:4]; OP = dict(a.split("=", 1) for a in sys.argv[4:] if "=" in a); SO = next((a.split(",") for a in sys.argv[4:] if "=" not in a), None)
bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); CFG = json.loads(arm["pano_cfg"]); ESC = CFG["escala"]; BS = arm.data.bones
rig = K.Rig(arm); h = K.Helper(rig); PZ = importlib.import_module("golpes_" + cid); M = PZ.moves(h); EXTRA = getattr(PZ, "EXTRA", {}); LOOP = {"idle", "walk_fwd", "walk_back", "crouch"} | set(getattr(PZ, "LOOP", ()))
BASE = [b.name for b in BS if b.name.split("_")[0] in ("Root", "root", "pelvis", "spine", "clavicle", "upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb", "neck", "head", "thigh", "calf", "foot", "ball")]; OSSOS = BASE + ["lanca"]
un = lambda v: v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9); q3 = lambda M: Matrix(M.tolist()).to_quaternion(); m3 = lambda q: np.array(q.to_matrix()); W = lambda v: np.array([v[1], -v[0], v[2]])
def rots(e, g):
    """giros de g graus (vetor) em volta do eixo e"""
    e = un(np.asarray(e, float)); g = np.radians(np.asarray(g, float)); k = np.array([[0, -e[2], e[1]], [e[2], 0, -e[0]], [-e[1], e[0], 0]]); return np.eye(3) + np.sin(g)[..., None, None] * k + (1 - np.cos(g))[..., None, None] * (k @ k)
PEGA = {"r": {k: np.array(v) if isinstance(v, list) else v for k, v in CFG["lanca"].items()}, "l": {k: np.array(v) if isinstance(v, list) else v for k, v in CFG["lanca_l"].items()}}; ME = CFG.get("mestre", "r"); D0 = PEGA[ME]["la"]; PA0 = PEGA[ME]["pa"]      # mestre: a mão que carrega a arma ("l" = lâmina curta na mão de lá; a outra mão fica livre, em "hr")
TH, PH, PS = np.arange(-180, 180, 12.), np.array([-24., -12, 0, 12, 24]), np.arange(-60, 61, 20.); E3 = np.array([(a, b, e) for a in TH for b in PH for e in PS]); dif = np.abs(E3[:, None, 0] - E3[None, :, 0]); dif = np.minimum(dif, 360 - dif)
TR = (dif / 22) ** 2 + ((E3[:, None, 1] - E3[None, :, 1]) / 22) ** 2 + ((E3[:, None, 2] - E3[None, :, 2]) / 26) ** 2
def direcao(sp): a, b = math.radians(sp[0]), math.radians(sp[1]); return W((math.cos(a) * math.cos(b), math.cos(a) * math.sin(b), math.sin(a)))
def quadros(nome):
    keys = [(int(round(2 * g + 1)), P, *e) for g, P, *e in M[nome]]; full = K.expand(keys); n = int(full[-1][0]) - (1 if nome in LOOP else 0); R = []
    for f in range(1, n + 1, 2):
        P = K.sample(full, f); R.append(EXTRA[nome](f, dict(P)) if nome in EXTRA else P)
    return R
def lado(P, l, S, cru):
    """para todas as pegadas: ombro, cotovelo, punho, giro da mão e custo"""
    g = PEGA[l]; d = direcao(P["sp"]); c = W(P["pel"]) + W(P["c"]); inv = P.get("inv" + l, 0) > .5; d_ = -d if inv else d; gp = c + d * P["s" + l]
    a0 = g["la"]; v = np.cross(a0, d_); cs = float(a0 @ d_); k = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); R0_ = np.eye(3) + k + k @ k / max(1e-6, 1 + cs)
    Rm = rots(d_, E3[:, 0]) @ R0_ @ rots(g["pa"], E3[:, 1]); Wp = gp - Rm @ (g["pc"] - g["o"]); l1, l2 = rig.len["arm_" + l]; vv = Wp - S; r = np.linalg.norm(vv, axis=1); falta = np.maximum(0, r - (l1 + l2) * .995); perto = np.maximum(0, .16 - r); vv = un(vv); r = np.clip(r, .14, (l1 + l2) * .995)
    x = (l1 * l1 - l2 * l2 + r * r) / (2 * r); hh = np.sqrt(np.maximum(0, l1 * l1 - x * x)); po = W(P["e" + l]); q = un(po - vv * (vv @ po)[:, None]); ps = np.radians(E3[:, 2])[:, None]; q = q * np.cos(ps) + np.cross(vv, q) * np.sin(ps); E = S + vv * x[:, None] + q * hh[:, None]; Wr = S + vv * r[:, None]
    f = un(Wr - E); u = un(E - S); fr, pa = Rm @ g["fr"], Rm @ g["pa"]; b = np.degrees(np.arccos(np.clip((f * fr).sum(1), -1, 1))); s_ = 1. if l == "r" else -1.
    x_ = np.cross(u, f); dobra = np.linalg.norm(x_, axis=1); x_ = un(x_) * s_; tau = np.degrees(np.arctan2((pa * np.cross(x_ * s_, f)).sum(1), -(pa * x_).sum(1))); tau = (tau + 180) % 360 - 180
    H = cru; eixo = H["spine_02"] * .5 + H["spine_03"] * .5; dentro = lambda X: np.maximum(0, .17 - np.linalg.norm((X - eixo)[:, :2] * [1, 1.15], axis=1)) * (X[:, 2] < H["neck_01"][2]) * (X[:, 2] > H["pelvis"][2] - .05); meio = .5 * (E + Wr)
    custo = (b / 30) ** 2 + np.maximum(0, b - 50) ** 2 / 90 + (np.maximum(0, np.abs(tau) - 70) / 22) ** 2 * np.minimum(1, dobra * 1.6) + (E3[:, 1] / 30) ** 2 + (E3[:, 2] / 45) ** 2 + (falta / .010) ** 2 + (perto / .02) ** 2 + (dentro(E) / .03) ** 2 + (dentro(meio) / .03) ** 2 + (dentro(Wr) / .03) ** 2 + 8 * np.maximum(0, (E - S)[:, 2]) ** 2 / .02
    return dict(E=E, W=Wr, R=Rm, falta=falta, b=b, tau=tau, custo=custo, S=S)
# ---------------------------------------------------------------- a haste passa ao lado do corpo, nunca por dentro
from mathutils.bvhtree import BVHTree
FOLGA = float(OP.get("folga", .045)); _o = bpy.data.objects["Corpo"]; _g = {x.index: x.name for x in _o.vertex_groups}; _d = [_g[max(v.groups, key=lambda x: x.weight).group] if v.groups else "" for v in _o.data.vertices]
_t = [i for i, b in enumerate(_d) if b[:5] in ("spine", "pelvi", "neck_", "thigh", "calf_") or b == "head"]; _n = {v: i for i, v in enumerate(_t)}; _F = [tuple(_n[i] for i in f.vertices) for f in _o.data.polygons if all(i in _n for i in f.vertices)]; _V = np.array([_o.data.vertices[i].co for i in _t]); _B = [_d[i] for i in _t]; _I = {b: np.array([k for k, x in enumerate(_B) if x == b]) for b in set(_B)}
def corpo_em(P):
    """o tronco, as pernas e a cabeça na pose P, cada pedaço duro com o seu osso"""
    _, _, H = rig.solve(P); X = np.empty_like(_V)
    for b, k in _I.items(): X[k] = (_V[k] - np.array(rig.H0[b])) @ m3(rig.D[b]).T + np.array(H[b])
    return BVHTree.FromPolygons([tuple(x) for x in X], _F)
FORA = np.array(eval(OP.get("fora", "(0, -1, 0)" if ME == "r" else "(0, 1, 0)")), float); SAIU = {}      # sai para o lado da câmera: a ponta continua onde estava no sprite
def livre(T, c, d, de, ate):
    """a menor distância da haste até a pele (negativa = por dentro)"""
    r = 9.
    for x in np.arange(de, ate, .025):
        p = Vector(c + d * x); q, no, _, di = T.find_nearest(p); r = min(r, -di if (p - q).dot(no) < 0 else di)
    return r
def afasta(nome, Ps):
    """quanto a haste sai para o lado em cada quadro. Entra e sai aos poucos: o maior desvio da vizinhança, alisado, sem mexer na lâmina para a frente ou para cima"""
    n = len(Ps); q = np.zeros(n); de, ate = CFG["lanca"]["cabo"] - .02, .72 if ME == "r" else CFG["lanca"]["ponta"] + .02; u = W(FORA)
    for k, P in enumerate(Ps):
        T = corpo_em(P); d = direcao(P["sp"]); c = W(P["pel"]) + W(P["c"])
        while q[k] < .32 and livre(T, c + u * q[k], d, de, ate) < FOLGA: q[k] += .01
    if nome in LOOP: q = np.full(n, q.max())
    else:
        m = np.array([q[max(0, i - 2):i + 3].max() for i in range(n)]); e = np.r_[[m[0]] * 2, m, [m[-1]] * 2]; q = np.maximum(q, np.convolve(e, [.1, .2, .4, .2, .1], "valid"))
        for k in (0, n - 1):      # quem sai da guarda, ou volta para ela, começa e termina no desvio dela
            for gu in SAIU:
                if igual(Ps[k], SAIU[gu][0]): q[k] = SAIU[gu][1]
    if nome in ("idle", "crouch"): SAIU[nome] = (Ps[0], q[0])
    print("HASTE %-14s sai %.0f a %.0f cm" % (nome, q.min() * 100, q.max() * 100)); R = [dict(P, c=tuple(np.array(P["c"]) + FORA * x)) for P, x in zip(Ps, q)]
    al = sum(rig.len["arm_l"]) - .035; e = []
    for P in R:      # a mão da frente que não alcança escorrega na haste até alcançar
        _, _, H = rig.solve(P); o = np.array(H["upperarm_l"]); d = direcao(P["sp"]); c = W(P["pel"]) + W(P["c"]); m = float((o - c) @ d); a_ = al * al - float(((o - c - d * m) ** 2).sum()); r = math.sqrt(max(0., a_)); e.append(np.clip(P["sl"], max(P["sr"] + .15, m - r), max(P["sr"] + .15, m + r)) - P["sl"] if P["two"] > .5 else 0.)
    e = np.array(e)
    if np.abs(e).max() > .01: print("     mão da frente escorrega até %.0f cm" % (np.abs(e).max() * 100))
    return [dict(P, sl=P["sl"] + float(x)) for P, x in zip(R, e)]
GUARDA = {}; SAI = {"ossos": np.array(OSSOS)}; PIOR = []; FOLHA = {}
igual = lambda A, B: max(np.abs(np.subtract(A[k], B[k])).max() for k in ("pel", "c", "sp", "pr", "ch", "sr", "sl")) < 1e-3
R0L = np.array(BS["lanca"].matrix_local); O0 = {b: np.array(BS[b].matrix_local) for b in BASE}
def faz(nome):
    Ps = afasta(nome, quadros(nome)); n = len(Ps); HH = []
    for P in Ps: _, _, H = rig.solve(P); HH.append({k: np.array(v) for k, v in H.items()})
    esc = {}
    for l in "rl":
        C = [lado(P, l, H["upperarm_" + l], H) for P, H in zip(Ps, HH)]; Q = np.array([c["custo"] for c in C]) * (np.array([1. if l == ME else max(.02, P["two"]) for P in Ps])[:, None])
        for k in (0, n - 1):
            for gu in ("idle", "crouch"):
                if (gu, l) in GUARDA and igual(Ps[k], GUARDA[gu][0]): Q[k] = Q[k] + TR[GUARDA[(gu, l)]] * 8
        if nome in LOOP:
            cu = Q.sum(0) + (TR[GUARDA[("idle", l)]] * 2 if ("idle", l) in GUARDA else 0); cam = [int(cu.argmin())] * n
        else:
            V_, B_ = Q[0], []
            for k in range(1, n): Z = V_[:, None] + TR; B_.append(Z.argmin(0)); V_ = Z.min(0) + Q[k]
            cam = [int(V_.argmin())]
            for b in B_[::-1]: cam.append(int(b[cam[-1]]))
            cam = cam[::-1]
        if nome in ("idle", "crouch"): GUARDA[(nome, l)] = cam[0]; GUARDA[nome] = (Ps[0],)
        esc[l] = (C, cam)
    L = np.tile(np.eye(4), (n, len(OSSOS), 1, 1)); T = np.zeros((n, 3)); av = []; pal = []
    for k, P in enumerate(Ps):
        two = P["two"]; P = dict(P); alvo = {}
        for l in "rl":
            C, cam = esc[l]; c, j = C[k], cam[k]; w = 1. if l == ME else two; hw = np.array([-c["W"][j][1], c["W"][j][0], c["W"][j][2]]); po = c["E"][j] - .5 * (c["S"] + c["W"][j]); po = np.array([-po[1], po[0], po[2]]) / (np.linalg.norm(po) + 1e-9)
            P["h" + l] = tuple(hw * w + np.array(P["h" + l]) * (1 - w)); P["e" + l] = tuple(po * w + np.array(P["e" + l]) * (1 - w)); alvo[l] = (c["R"][j], w)
            if w > .5: av.append((c["falta"][j] * 100, c["b"][j], abs(c["tau"][j]), l, k))
        basis, loc, H = rig.solve(P); Dw = rig.D
        for l in "rl":
            Rm, w = alvo[l]; a, m = "lowerarm_" + l, "hand_" + l; f1 = un(np.array(H[m] - H[a])); fr0 = Rm @ un(np.array(BS[m].head_local - BS[a].head_local)); v = np.cross(fr0, f1); cs = float(fr0 @ f1); kx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); al = (np.eye(3) + kx + kx @ kx / max(1e-6, 1 + cs)) @ Rm
            ga = m3(Dw[a]); ref = np.array([1., 0, 0]) if abs(f1[0]) < .8 else np.array([0, 0, 1.]); ref = un(ref - f1 * (ref @ f1)); e1 = al @ ga.T @ ref; e1 = un(e1 - f1 * (e1 @ f1)); tw = math.degrees(math.atan2(np.cross(ref, e1) @ f1, ref @ e1)); Da = Quaternion(f1.tolist(), math.radians(np.clip(tw * .6, -75, 75) * w)) @ Dw[a]; Dh = Dw[m].slerp(q3(Rm), w)
            basis[a] = rig.R0[a].inverted() @ Dw["upperarm_" + l].inverted() @ Da @ rig.R0[a]; basis[m] = rig.R0[m].inverted() @ Da.inverted() @ Dh @ rig.R0[m]; Dw[m] = Dh
        T[k] = np.array(H["pelvis"] - rig.H0["pelvis"])
        for i, b in enumerate(BASE): L[k, i, :3, :3] = m3(basis[b])
        Gh = np.eye(4); Gh[:3, :3] = m3(Dw["hand_" + ME]) @ O0["hand_" + ME][:3, :3]; Gh[:3, 3] = np.array(H["hand_" + ME]); d = direcao(P["sp"]); c = W(P["pel"]) + W(P["c"]); v = np.cross(D0, d); cs = float(D0 @ d); kx = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); R1 = np.eye(3) + kx + kx @ kx / max(1e-6, 1 + cs)
        pr = R1 @ PA0; alvo_ = np.array([0, 0, 1.]) if abs(d[2]) < .9 else np.array([0, -1., 0]); alvo_ = un(alvo_ - d * (alvo_ @ d)); R1 = rots(d, math.degrees(math.atan2(np.cross(pr, alvo_) @ d, pr @ alvo_)) + 90. + P.get("rl", 0.)) @ R1      # a lâmina mostra sempre a mesma face
        Gl = np.eye(4); Gl[:3, :3] = R1 @ R0L[:3, :3]; Gl[:3, 3] = c; e = ESC["hand_" + ME]; E_ = np.diag([e, e, e, 1.]); X = np.linalg.inv(Gh @ E_ @ np.linalg.inv(O0["hand_" + ME]) @ R0L) @ Gl; X[:3, :3] *= e; L[k, -1] = X
        pal.append(({b: np.array(H[b]) for b in H}, c + d * CFG["lanca"]["cabo"], c + d * CFG["lanca"]["ponta"]))
    SAI[nome + "|L"], SAI[nome + "|T"] = L, T; FOLHA[nome] = pal; w = max(av) if av else (0, 0, 0, "", 0); b = max(av, key=lambda x: x[1]); print("LANCA %-14s %2d quadros | mão longe %.1f cm (%s%d) | punho dobra %.0f (%s%d) | ponta: %s" % (nome, n, w[0], w[3], w[4], b[1], b[3], b[4], " ".join("%.2f,%.2f" % (-p[2][1], p[2][2]) for p in pal[:: max(1, n // 7)])))
for a in ["idle", "crouch"] + [x for x in M if x not in ("idle", "crouch")]:
    if SO and a not in SO and a not in ("idle", "crouch"): continue
    faz(a)
if OP.get("junta") and os.path.exists(OP["junta"]):
    z = np.load(OP["junta"]); assert [str(x) for x in z["ossos"]] == OSSOS; [SAI.setdefault(k, z[k]) for k in z.files]
np.savez_compressed(sai, **SAI)
if "folha" in OP:
    from PIL import Image, ImageDraw
    d_, right, up = (np.array(list(x)) for x in K.view_dirs()); E_ = 62; LG, AL = 170, 150; NC = 14; linhas = []
    for a, pal in FOLHA.items(): linhas += [(a, i, pal[i:i + NC]) for i in range(0, len(pal), NC)]
    im = Image.new("RGB", (LG * NC, AL * len(linhas)), (24, 24, 32)); dr = ImageDraw.Draw(im); px = lambda p, x, y: (x + float(p @ right) * E_ + LG * .42, y + AL - 14 - float(p @ up) * E_)
    for li, (a, i0, pal) in enumerate(linhas):
        for q, (H, b0, b1) in enumerate(pal):
            x, y = q * LG, li * AL; dr.line([(x, y + AL - 14), (x + LG - 6, y + AL - 14)], fill=(60, 60, 80))
            for cad, cor, lg in ((("thigh_l", "calf_l", "foot_l", "ball_l"), (90, 110, 190), 4), (("upperarm_l", "lowerarm_l", "hand_l"), (110, 150, 230), 3), (("pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head"), (200, 200, 210), 6), (("thigh_r", "calf_r", "foot_r", "ball_r"), (220, 120, 70), 4)): dr.line([px(H[b], x, y) for b in cad], fill=cor, width=lg)
            dr.line([px(b0, x, y), px(b1, x, y)], fill=(120, 240, 200), width=2); dr.line([px(H[b], x, y) for b in ("upperarm_r", "lowerarm_r", "hand_r")], fill=(255, 170, 90), width=3); cx, cy = px(H["head"] + np.array([0, 0, .10]), x, y); dr.ellipse((cx - 7, cy - 8, cx + 7, cy + 8), fill=(230, 210, 200)); dr.text((x + 4, y + 3), "%s %d" % (a, i0 + q), fill=(180, 180, 190))
    im.save(OP["folha"])
print("LANCA OK", len(FOLHA))
