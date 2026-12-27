"""Corpo humano a partir da malha-base CC0 do MakeHuman (mpfb2), encaixado no esqueleto CC0 do Mesh2Motion.

Os dois usam os mesmos nomes de osso. A malha sai na pose de descanso dos movimentos, e o esqueleto
ganha as proporções do nosso corpo mantendo a orientação de cada osso: assim os giros das animações
servem sem conversão nenhuma.
"""
import gzip, json, os, struct
import numpy as np

FONTES = os.environ.get("FONTES", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fontes"))
MP = f"{FONTES}/mp/src/mpfb/data"
MOV = f"{FONTES}/mov_ok"


def le_obj(p):
    v, uv, faces, grupos, g = [], [], [], [], ""
    for l in open(p):
        t = l.split()
        if not t: continue
        if t[0] == "v": v.append([float(x) for x in t[1:4]])
        elif t[0] == "vt": uv.append([float(x) for x in t[1:3]])
        elif t[0] == "g": g = t[1]
        elif t[0] == "f":
            q = [x.split("/") for x in t[1:]]
            faces.append(([int(a[0]) - 1 for a in q], [int(a[1]) - 1 for a in q])); grupos.append(g)
    return np.array(v), np.array(uv), faces, grupos


def alvo(v, nome, peso):
    """Soma um alvo de forma (deslocamento de vértices) com o peso dado."""
    if abs(peso) < 1e-4: return
    a = np.loadtxt(gzip.open(f"{MP}/targets/{nome}.target.gz", "rt"), ndmin=2)
    if len(a): v[a[:, 0].astype(int)] += a[:, 1:4] * peso


def molda(v, raca, musculo, peso, altura, proporcao, detalhes, idade=0.0):
    """raca: {african, asian, caucasian}. musculo/peso: -1..1 (0 = médio). altura/proporcao: -1..1."""
    for r, w in raca.items(): alvo(v, f"macrodetails/{r}-male-young", w)
    m = {"minmuscle": max(-musculo, 0), "averagemuscle": 1 - abs(musculo), "maxmuscle": max(musculo, 0)}
    p = {"minweight": max(-peso, 0), "averageweight": 1 - abs(peso), "maxweight": max(peso, 0)}
    for mk, mw in m.items():
        for pk, pw in p.items():
            alvo(v, f"macrodetails/universal-male-young-{mk}-{pk}", mw * pw)
            alvo(v, f"macrodetails/height/male-young-{mk}-{pk}-{'max' if altura > 0 else 'min'}height", mw * pw * abs(altura))
            alvo(v, f"macrodetails/proportions/male-young-{mk}-{pk}-{'ideal' if proporcao > 0 else 'uncommon'}proportions", mw * pw * abs(proporcao))
    for nome, w in detalhes.items():
        # "eyes/*-eye-x" vale para os dois lados
        if "*" in nome: [alvo(v, nome.replace("*", l), w) for l in "lr"]
        else: alvo(v, nome, w)


# ------------------------------------------------------------------ esqueleto
def le_glb(p):
    b = open(p, "rb").read(); n = struct.unpack("<I", b[12:16])[0]
    return json.loads(b[20:20 + n]), b[28 + n:]


def quat_mat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w)], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w)], [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y)]])


def esqueleto_mov(p=None):
    """Nome -> (pai, giro global, posição global) do esqueleto dos movimentos."""
    j, _ = le_glb(p or f"{MOV}/rest-pose.glb"); N = j["nodes"]
    pai = {c: i for i, n in enumerate(N) for c in n.get("children", [])}; r = {}
    def m(i):
        nome = N[i]["name"]
        if nome in r: return r[nome][1], r[nome][2]
        R = quat_mat(N[i].get("rotation", [0, 0, 0, 1])); t = np.array(N[i].get("translation", [0, 0, 0]), float)
        if i in pai:
            Rp, tp = m(pai[i]); R, t = Rp @ R, Rp @ t + tp
        r[nome] = (N[pai[i]]["name"] if i in pai else None, R, t); return R, t
    for i in range(len(N)): m(i)
    return r


def une(a, b):
    """Menor giro que leva a direção a até b."""
    a, b = a / np.linalg.norm(a), b / np.linalg.norm(b); c = np.cross(a, b); d = a @ b
    if np.linalg.norm(c) < 1e-9: return np.eye(3)
    K = np.array([[0, -c[2], c[1]], [c[2], 0, -c[0]], [-c[1], c[0], 0]]); return np.eye(3) + K + K @ K / (1 + d)


def base(x, y):
    x = x / np.linalg.norm(x); y = y - x * (x @ y); y = y / np.linalg.norm(y); return np.stack([x, y, np.cross(x, y)], 1)


def encaixa(v, faces, grupos):
    """Devolve (malha na pose de descanso, pesos [n x ossos], nomes, juntas {nome: (pai, R, pos)})."""
    cubos = {}
    for (f, _), g in zip(faces, grupos):
        if g.startswith("joint-"): cubos.setdefault(g, set()).update(f)
    rig = json.load(open(f"{MP}/rigs/standard/rig.game_engine.json")); rig = rig.get("bones", rig)
    pes = json.load(open(f"{MP}/rigs/standard/weights.game_engine.json"))["weights"]
    def ponto(d):
        if d["strategy"] == "CUBE": return v[list(cubos[d["cube_name"]])].mean(0)
        if d["strategy"] == "VERTEX": return v[d["vertex_index"]]
        if d["strategy"] == "MEAN": return v[d["vertex_indices"]].mean(0)
        raise ValueError(d)
    cab = {n: ponto(b["head"]) for n, b in rig.items()}; pont = {n: ponto(b["tail"]) for n, b in rig.items()}
    mov = esqueleto_mov(); nomes = [n for n in rig if n in mov and n != "Root"]
    filho = {"upperarm": "lowerarm", "lowerarm": "hand", "hand": "middle_01", "thigh": "calf", "calf": "foot"}
    for d in ("index", "middle", "ring", "pinky", "thumb"): filho[f"{d}_01"], filho[f"{d}_02"] = f"{d}_02", f"{d}_03"
    giro = {}
    for n in nomes:
        b, l = n[:-2], n[-2:]
        if b in filho or b.endswith("_03") and l in ("_l", "_r"):
            f = filho.get(b)
            a0 = (cab[f + l] if f else pont[n]) - cab[n]
            alvo_ = (mov[f + l][2] if f else mov[f"{b[:-3]}_04_leaf{l}"][2]) - mov[n][2]
            if b == "hand":   # a mão precisa também da torção da palma
                giro[n] = base(alvo_, mov["pinky_01" + l][2] - mov["index_01" + l][2]) @ base(a0, cab["pinky_01" + l] - cab["index_01" + l]).T
            else: giro[n] = une(a0, alvo_)
        else: giro[n] = np.eye(3)
    for l in ("_l", "_r"):
        # dedos partem do giro da mão; o antebraço divide a torção com ela
        H = giro["hand" + l]
        for n in nomes:
            if n.endswith(l) and n.split("_")[0] in ("index", "middle", "ring", "pinky", "thumb"):
                b = n[:-2]; f = filho.get(b); a0 = H @ ((cab[f + l] if f else pont[n]) - cab[n])
                alvo_ = (mov[f + l][2] if f else mov[f"{b[:-3]}_04_leaf{l}"][2]) - mov[n][2]; giro[n] = une(a0, alvo_) @ H
        A = giro["lowerarm" + l]; ex = mov["hand" + l][2] - mov["lowerarm" + l][2]; ex /= np.linalg.norm(ex)
        T = H @ A.T; ang = np.arctan2((np.cross(*(lambda u: (u, T @ u))(np.array([0, 0, 1.]))) @ ex), (T @ np.array([0, 0, 1.]))[2]); c, s = np.cos(ang / 2), np.sin(ang / 2)
        K = np.array([[0, -ex[2], ex[1]], [ex[2], 0, -ex[0]], [-ex[1], ex[0], 0]]); giro["lowerarm" + l] = (np.eye(3) + s * K + (1 - c) * K @ K) @ A
        giro["foot" + l] = np.eye(3)
    # cinemática direta com os giros globais
    novo = {}
    def pos(n):
        if n in novo: return novo[n]
        p = mov[n][0]
        novo[n] = cab[n] if p == "root" or p not in giro else pos(p) + giro[p] @ (cab[n] - cab[p]); return novo[n]
    for n in nomes: pos(n)
    W = np.zeros((len(v), len(nomes)))
    for i, n in enumerate(nomes):
        for k, w in pes.get(n, []): W[k, i] += w
    s = W.sum(1); W[s > 0] /= s[s > 0, None]
    out = np.zeros_like(v)
    for i, n in enumerate(nomes): out += W[:, i:i + 1] * ((v - cab[n]) @ giro[n].T + novo[n])
    out[s == 0] = v[s == 0]
    juntas = {"root": (None, mov["root"][1], np.zeros(3))}
    for n in nomes: juntas[n] = ("root" if mov[n][0] == "root" else mov[n][0], mov[n][1], novo[n])
    return out, W, nomes, juntas
