"""Copia os movimentos do Mesh2Motion (CC0) para dentro do herói.

Só os giros são aproveitados, porque o tamanho dos ossos é o do nosso corpo; da bacia vem também o sobe e
desce, na proporção da perna. O deslocamento para a frente sai: quem anda é o jogo, não a animação.
"""
import json, struct, numpy as np
from corpo import le_glb, MOV

# nome no jogo: (arquivo, começo, fim) em segundos; None = inteiro
CLIPES = {
    "parado": ("idle-subtle", 0, None), "guarda": ("polearm-idle", 0, None), "investida": ("sword-dash-rm", 0, None), "andar": ("walk", 0, None), "correr": ("jog", 0, None), "disparar": ("sprint", 0, None),
    "rolar": ("roll", 0, None), "golpe1": ("sword-regular-a", 0, None), "golpe2": ("sword-regular-b", 0, None), "golpe3": ("sword-regular-c", 0, None), "pesado": ("two-handed-overhead-slam", 0, None), "giro": ("two-handed-horizontal-swing", 0, None),
    "apanha": ("hit-chest", 0, None), "derruba": ("hit-knockback", 0, None), "morre": ("death-a", 0, None), "reza": ("pray", 0, None), "martela": ("hammering", 0, None),
}
TIPO = {5126: np.float32, 5122: np.int16, 5120: np.int8, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}; N = {"SCALAR": 1, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def le(j, b, i):
    a = j["accessors"][i]; v = j["bufferViews"][a["bufferView"]]; n = N[a["type"]]; o = v.get("byteOffset", 0) + a.get("byteOffset", 0); t = TIPO[a["componentType"]]; w = np.dtype(t).itemsize; passo = v.get("byteStride", n * w)
    r = np.lib.stride_tricks.as_strided(np.frombuffer(b, t, offset=o, count=(passo * (a["count"] - 1)) // w + n), (a["count"], n), (passo, w)).copy()
    return np.maximum(r / np.iinfo(t).max, -1) if a.get("normalized") else r


def gira(v, R):
    """Quatérnios locais v [n x 4] depois de aplicar o giro R (matriz 3x3) no espaço do pai."""
    from corpo import quat_mat
    r = []
    for q in v:
        m = R @ quat_mat(q); w = np.sqrt(max(0, 1 + m[0, 0] + m[1, 1] + m[2, 2])) / 2; x, y, z = [np.copysign(np.sqrt(max(0, 1 + a)) / 2, b) for a, b in ((m[0, 0] - m[1, 1] - m[2, 2], m[2, 1] - m[1, 2]), (m[1, 1] - m[0, 0] - m[2, 2], m[0, 2] - m[2, 0]), (m[2, 2] - m[0, 0] - m[1, 1], m[1, 0] - m[0, 1]))]; r.append([x, y, z, w])
    return np.array(r)


def abaixa_arma(arq, v):
    """Na parada relaxada a lâmina cruzaria o corpo: gira o pulso até ela apontar para o chão, um pouco à frente."""
    from corpo import esqueleto_mov, une, quat_mat
    aj, ab = le_glb(f"{MOV}/{arq}.glb"); ns = aj["nodes"]; pai = {c: i for i, n in enumerate(ns) for c in n.get("children", [])}; rot = {c["target"]["node"]: le(aj, ab, aj["animations"][0]["samplers"][c["sampler"]]["output"])[0] for c in aj["animations"][0]["channels"] if c["target"]["path"] == "rotation"}
    def glob(i): r = quat_mat(rot.get(i, ns[i].get("rotation", [0, 0, 0, 1]))); return glob(pai[i]) @ r if i in pai else r
    h = next(i for i, n in enumerate(ns) if n["name"] == "hand_r"); lamina = esqueleto_mov()["hand_r"][1].T @ np.array([0, 0, 1.]); atual = glob(h) @ lamina; R = une(atual, np.array([-.30, -.78, .42])); P = glob(pai[h]); return gira(v, P.T @ R @ P)


def grava(base, destino, clipes=CLIPES):
    j, b = le_glb(base); b = bytearray(b[:j["buffers"][0]["byteLength"]]); nos = {n["name"]: i for i, n in enumerate(j["nodes"])}
    def poe(a, tipo):
        while len(b) % 4: b.append(0)
        a = np.asarray(a, np.float32); j["bufferViews"].append({"buffer": 0, "byteOffset": len(b), "byteLength": a.nbytes}); b.extend(a.tobytes()); r = {"bufferView": len(j["bufferViews"]) - 1, "componentType": 5126, "count": len(a), "type": tipo}
        if tipo == "SCALAR": r["min"], r["max"] = [float(a.min())], [float(a.max())]
        j["accessors"].append(r); return len(j["accessors"]) - 1
    j["animations"] = []; rj, _ = le_glb(f"{MOV}/rest-pose.glb"); rest = {n["name"]: n for n in rj["nodes"]}; bacia0 = np.array(rest["pelvis"]["translation"]); alt0 = np.linalg.norm(bacia0); minha = np.array(j["nodes"][nos["pelvis"]]["translation"]); esc = np.linalg.norm(minha) / alt0
    for nome, (arq, ini, fim) in clipes.items():
        aj, ab = le_glb(f"{MOV}/{arq}.glb"); A = aj["animations"][0]; an = {"name": nome, "samplers": [], "channels": []}; tempos = {}
        for c in A["channels"]:
            alvo = aj["nodes"][c["target"]["node"]]["name"]; cam = c["target"]["path"]
            if alvo not in nos or not (cam == "rotation" and alvo != "root" or cam == "translation" and alvo == "pelvis"): continue
            s = A["samplers"][c["sampler"]]; t = le(aj, ab, s["input"])[:, 0].astype(float); v = le(aj, ab, s["output"]).astype(float)
            if s.get("interpolation") == "CUBICSPLINE": v = v.reshape(len(t), 3, -1)[:, 1]
            k = (t >= ini - 1e-4) & (t <= (fim or 1e9) + 1e-4); t, v = t[k] - t[k][0], v[k]
            if cam == "translation": v = minha + (v - bacia0) * esc
            else:
                v /= np.linalg.norm(v, axis=1, keepdims=True)
                if nome == "parado" and alvo == "hand_r": v = abaixa_arma(arq, v)
            if np.ptp(v, 0).max() < 1e-5: t, v = t[:1], v[:1]
            ch = t.tobytes(); tempos[ch] = tempos.get(ch) if ch in tempos else poe(t, "SCALAR")
            an["samplers"].append({"input": tempos[ch], "output": poe(v, "VEC3" if cam == "translation" else "VEC4"), "interpolation": "LINEAR"}); an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": nos[alvo], "path": cam}})
        j["animations"].append(an)
    while len(b) % 4: b.append(0)
    j["buffers"][0]["byteLength"] = len(b); s = json.dumps(j, separators=(",", ":")).encode(); s += b" " * (-len(s) % 4)
    open(destino, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(b)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(b), b"BIN\0") + b); print(destino, round(len(b) / 1e6, 1), "MB", len(j["animations"]), "movimentos")
