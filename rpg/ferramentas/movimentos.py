"""Copia os movimentos do Mesh2Motion (CC0) para dentro do herói.

Só os giros são aproveitados, porque o tamanho dos ossos é o do nosso corpo; da bacia vem também o sobe e
desce, na proporção da perna. O deslocamento para a frente sai: quem anda é o jogo, não a animação.
"""
import json, struct, numpy as np
from corpo import le_glb, MOV

# nome no jogo: (arquivo, começo, fim) em segundos; None = inteiro
CLIPES = {
    "parado": ("idle-subtle", 0, None), "guarda": ("polearm-idle", 0, None), "investida": ("sword-dash-rm", 0, None), "andar": ("walk", 0, None), "correr": ("run-anime", 0, None), "disparar": ("sprint", 0, None),
    "rolar": ("roll", 0, None), "golpe1": ("sword-regular-a", 0, None), "golpe2": ("sword-regular-b", 0, None), "golpe3": ("sword-regular-c", 0, None), "pesado": ("two-handed-overhead-slam", 0, None), "giro": ("two-handed-horizontal-swing", 0, None),
    "apanha": ("hit-chest", 0, None), "derruba": ("hit-knockback", 0, None), "morre": ("death-a", 0, None), "reza": ("pray", 0, None), "martela": ("hammering", 0, None),
    "pega": ("pick-up", 0, None), "bebe": ("consume", 0, None), "joga": ("grenade-throw", 0, None),
    # armas novas: o combo de duas lâminas vira três golpes soltos, e inteiro é a habilidade
    "lamina1": ("dual-wield-combo", 0.02, .62), "lamina2": ("dual-wield-combo", 0.38, .92), "lamina3": ("dual-wield-combo", 0.84, 1.80), "enxame": ("dual-wield-combo", 0, None), "cruz": ("dual-wield-cross-slash", 0, None), "estoca": ("dagger-stab", 0, None),
    "salto": ("jump-attack", 0.25, None), "sopapo": ("attack-ground-pound", 0.95, 2.7),
    # defesa e pés de quem está de olho no inimigo
    "defende": ("sword-block", 0, .45), "defende2": ("weapon-block", 0, .60), "chute": ("kick-front", 0.05, None), "recua": ("dodge-back", 0, None), "desvia_e": ("dodge-left", 0, None), "desvia_d": ("dodge-right", 0, None),
    "lado_e": ("strafe-left", 0, None), "lado_d": ("strafe-right", 0, None), "re": ("walk-backwards", 0, None),
}
# ciclos de passada: todos começam com o pé esquerdo tocando o chão, para o jogo poder misturar um com o outro
CICLOS = ("andar", "correr", "disparar")
# quanto da altura sobrando debaixo do pé sai da bacia. Corrida guarda um pouco de voo; quem pula, rola ou cai fica como está
ASSENTA = {"correr": .60, "disparar": .65, "golpe3": .75, "salto": 0, "rolar": 0, "derruba": 0, "morre": 0, "desvia_e": .5, "desvia_d": .5, "recua": .6}
SOLA = .017   # altura do osso da ponta do pé, parado
# usam a mão direita na origem, mas a direita dele segura a lâmina ("bebe" já vem com a esquerda)
ESPELHA = {"pega", "joga"}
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


def espelho(aj, ab, rj):
    """Troca esquerda e direita de um movimento. A conta é feita no espaço do mundo, em relação à pose de descanso,
    porque o eixo próprio de cada osso não é espelhado. Devolve {osso: (tempos, giros locais)}."""
    from corpo import quat_mat
    ns = rj["nodes"]; idx = {n["name"]: i for i, n in enumerate(ns)}; pai = {c: i for i, n in enumerate(ns) for c in n.get("children", [])}; M = np.diag([-1., 1, 1]); A = aj["animations"][0]; giros = {}
    for c in A["channels"]:
        n = aj["nodes"][c["target"]["node"]]["name"]
        if c["target"]["path"] == "rotation" and n in idx: s = A["samplers"][c["sampler"]]; giros[n] = le(aj, ab, s["input"])[:, 0].astype(float), le(aj, ab, s["output"]).astype(float)
    T = np.arange(0, max(t[-1] for t, _ in giros.values()) + 1e-6, 1 / 30); L = {}
    for n, (t, q) in giros.items():
        q = q.copy(); [q.__setitem__(i, -q[i]) for i in range(1, len(q)) if q[i] @ q[i - 1] < 0]; q = np.stack([np.interp(T, t, q[:, k]) for k in range(4)], 1); L[n] = q / np.linalg.norm(q, axis=1, keepdims=True)
    troca = lambda n: n[:-2] + {"_l": "_r", "_r": "_l"}[n[-2:]] if n[-2:] in ("_l", "_r") else n; R0 = {n: quat_mat(ns[i].get("rotation", [0, 0, 0, 1])) for n, i in idx.items()}; ordem = []
    def anda(i): ordem.append(ns[i]["name"]); [anda(c) for c in ns[i].get("children", [])]
    [anda(i) for i in range(len(ns)) if i not in pai]; sobe = lambda n: ns[pai[idx[n]]]["name"] if idx[n] in pai else None; G0 = {}; [G0.__setitem__(n, G0[sobe(n)] @ R0[n] if sobe(n) else R0[n]) for n in ordem]; sai = {n: [] for n in ordem}
    for k in range(len(T)):
        G, E = {}, {}
        for n in ordem: r = quat_mat(L[n][k]) if n in L else R0[n]; G[n] = G[sobe(n)] @ r if sobe(n) else r
        for n in ordem:
            o = troca(n) if troca(n) in G else n; E[n] = M @ G[o] @ G0[o].T @ M @ G0[n]; r = E[sobe(n)].T @ E[n] if sobe(n) else E[n]; sai[n].append(gira([[0, 0, 0, 1]], r)[0])
    return {n: (T, np.array(v)) for n, v in sai.items()}


def abaixa_arma(arq, v):
    """Na parada relaxada a lâmina cruzaria o corpo: gira o pulso até ela apontar para o chão, um pouco à frente."""
    from corpo import esqueleto_mov, une, quat_mat
    aj, ab = le_glb(f"{MOV}/{arq}.glb"); ns = aj["nodes"]; pai = {c: i for i, n in enumerate(ns) for c in n.get("children", [])}; rot = {c["target"]["node"]: le(aj, ab, aj["animations"][0]["samplers"][c["sampler"]]["output"])[0] for c in aj["animations"][0]["channels"] if c["target"]["path"] == "rotation"}
    def glob(i): r = quat_mat(rot.get(i, ns[i].get("rotation", [0, 0, 0, 1]))); return glob(pai[i]) @ r if i in pai else r
    h = next(i for i, n in enumerate(ns) if n["name"] == "hand_r"); lamina = esqueleto_mov()["hand_r"][1].T @ np.array([0, 0, 1.]); atual = glob(h) @ lamina; R = une(atual, np.array([-.30, -.78, .42])); P = glob(pai[h]); return gira(v, P.T @ R @ P)


def quadros(cs, n):
    """Refaz os canais {(osso, caminho): (tempos, valores)} em n quadros iguais."""
    T = np.linspace(0, max(t[-1] for t, _ in cs.values()), n); r = {}
    for k, (t, v) in cs.items():
        v = v.copy()
        if v.shape[1] == 4: [v.__setitem__(i, -v[i]) for i in range(1, len(v)) if v[i] @ v[i - 1] < 0]
        x = np.stack([np.interp(T, t, v[:, q]) for q in range(v.shape[1])], 1); r[k] = x / np.linalg.norm(x, axis=1, keepdims=True) if x.shape[1] == 4 else x
    return T, r


def mundo(ns, cs, alvo):
    """Posição de um osso no espaço do modelo, quadro a quadro."""
    idx = {n["name"]: i for i, n in enumerate(ns)}; pai = {c: i for i, n in enumerate(ns) for c in n.get("children", [])}; n = len(next(iter(cs.values())))
    def m(q): x, y, z, w = q.T; return np.stack([1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w), 2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w), 2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)], -1).reshape(-1, 3, 3)
    def g(i):
        o = ns[i]["name"]; R = m(cs.get((o, "rotation"), np.tile(np.array(ns[i].get("rotation", [0, 0, 0, 1.])), (n, 1)))); p = cs.get((o, "translation"), np.tile(np.array(ns[i].get("translation", [0, 0, 0.])), (n, 1)))
        if i not in pai: return R, p
        Rp, pp = g(pai[i]); return Rp @ R, np.einsum("tij,tj->ti", Rp, p) + pp
    return g(idx[alvo])[1]


def macio(x, volta, n=1):
    """Média de três em três, n vezes."""
    for _ in range(n): a, d = (np.roll(x, 1), np.roll(x, -1)) if volta else (np.r_[x[:1], x[:-1]], np.r_[x[1:], x[-1:]]); x = (a + 2 * x + d) / 4
    return x


def assenta(nome, ns, cs):
    """Põe os pés no chão e alinha os ciclos. `cs` já está em quadros iguais."""
    from corpo import quat_mat
    volta = nome in CICLOS; raiz = next(n for n in ns if any(ns[c]["name"] == "pelvis" for c in n.get("children", [])))
    # o eixo de cima, visto pelo pai da bacia (o esqueleto nasce deitado)
    cima = quat_mat(np.array(raiz.get("rotation", [0, 0, 0, 1.]))).T @ np.array([0, 1., 0])
    def sola(l): return np.minimum(mundo(ns, cs, "ball_" + l)[:, 1], mundo(ns, cs, "foot_" + l)[:, 1] - .075)
    if volta:
        # o último quadro repete o primeiro: sai para rolar e volta no fim
        cs = {k: v[:-1] for k, v in cs.items()}; e = sola("l"); z = mundo(ns, cs, "foot_l")[:, 2]
        # toca o chão quando o pé está mais à frente e já baixo
        baixo = e < e.min() + .035; toca = max((i for i in range(len(e)) if baixo[i] and not baixo[i - 1]), key=lambda i: z[i]); cs = {k: np.roll(v, -toca, 0) for k, v in cs.items()}
    k = ASSENTA.get(nome, 1.); h = np.minimum(sola("l"), sola("r")) - SOLA
    # pé afundado sobe inteiro, sempre; pé no ar desce só a parte combinada
    dy = np.where(h > 0, h * k, h) if nome not in ("rolar", "derruba", "morre") else 0 * h
    cs["pelvis", "translation"] = cs["pelvis", "translation"] - np.outer(macio(dy, volta, 2), cima)
    if volta:
        q = mundo(ns, cs, "ball_l"); m = sola("l"); chao = m < m.min() + .03; n = len(m); print(f"  {nome}: sobra {np.median(np.minimum(sola('l'), sola('r')) - SOLA) * 100:+.1f} cm, contato {chao.mean():.0%}", end=" "); vz = (np.roll(q[:, 2], -1) - np.roll(q[:, 2], 1)); print(f"passada {-np.median(vz[chao]) / 2 * n:.2f} m por ciclo"); cs = {k: np.r_[v, v[:1]] for k, v in cs.items()}
    return cs


def A_fim(j, b, A): return max(le(j, b, s["input"])[-1, 0] for s in A["samplers"])


def grava(base, destino, clipes=CLIPES):
    j, b = le_glb(base); b = bytearray(b[:j["buffers"][0]["byteLength"]]); nos = {n["name"]: i for i, n in enumerate(j["nodes"])}
    def poe(a, tipo):
        while len(b) % 4: b.append(0)
        a = np.asarray(a, np.float32); j["bufferViews"].append({"buffer": 0, "byteOffset": len(b), "byteLength": a.nbytes}); b.extend(a.tobytes()); r = {"bufferView": len(j["bufferViews"]) - 1, "componentType": 5126, "count": len(a), "type": tipo}
        if tipo == "SCALAR": r["min"], r["max"] = [float(a.min())], [float(a.max())]
        j["accessors"].append(r); return len(j["accessors"]) - 1
    j["animations"] = []; rj, _ = le_glb(f"{MOV}/rest-pose.glb"); rest = {n["name"]: n for n in rj["nodes"]}; bacia0 = np.array(rest["pelvis"]["translation"]); alt0 = np.linalg.norm(bacia0); minha = np.array(j["nodes"][nos["pelvis"]]["translation"]); esc = np.linalg.norm(minha) / alt0
    for nome, (arq, ini, fim) in clipes.items():
        aj, ab = le_glb(f"{MOV}/{arq}.glb"); A = aj["animations"][0]; an = {"name": nome, "samplers": [], "channels": []}; canais = {}
        outro = espelho(aj, ab, rj) if nome in ESPELHA else {}
        for c in A["channels"]:
            alvo = aj["nodes"][c["target"]["node"]]["name"]; cam = c["target"]["path"]
            if alvo not in nos or not (cam == "rotation" and alvo != "root" or cam == "translation" and alvo == "pelvis"): continue
            s = A["samplers"][c["sampler"]]; t = le(aj, ab, s["input"])[:, 0].astype(float); v = le(aj, ab, s["output"]).astype(float)
            if s.get("interpolation") == "CUBICSPLINE": v = v.reshape(len(t), 3, -1)[:, 1]
            if outro and cam == "rotation": t, v = outro[alvo]
            if outro and cam == "translation": v = v * [-1, 1, 1]
            if ini or fim:   # um pedaço do clipe: refaz os quadros, porque osso parado só tem um
                T = np.arange(ini, (fim or A_fim(aj, ab, A)) + 1e-6, 1 / 30); [v.__setitem__(i, -v[i]) for i in range(1, len(v)) if cam == "rotation" and v[i] @ v[i - 1] < 0]; v = np.stack([np.interp(T, t, v[:, q]) for q in range(v.shape[1])], 1); t = T - ini
            if cam == "translation": v = minha + (v - bacia0) * esc
            else:
                v /= np.linalg.norm(v, axis=1, keepdims=True)
                if nome == "parado" and alvo == "hand_r": v = abaixa_arma(arq, v)
            canais[alvo, cam] = t - t[0], v
        T, canais = quadros(canais, int(round(max(t[-1] for t, _ in canais.values()) * 30)) + 1); canais = assenta(nome, j["nodes"], canais); tempo = poe(T, "SCALAR"); um = poe(T[:1], "SCALAR")
        for (alvo, cam), v in canais.items():
            parado = np.ptp(v, 0).max() < 1e-5; v = v[:1] if parado else v
            an["samplers"].append({"input": um if parado else tempo, "output": poe(v, "VEC3" if cam == "translation" else "VEC4"), "interpolation": "LINEAR"}); an["channels"].append({"sampler": len(an["samplers"]) - 1, "target": {"node": nos[alvo], "path": cam}})
        j["animations"].append(an)
    while len(b) % 4: b.append(0)
    j["buffers"][0]["byteLength"] = len(b); s = json.dumps(j, separators=(",", ":")).encode(); s += b" " * (-len(s) % 4)
    open(destino, "wb").write(struct.pack("<4sII", b"glTF", 2, 28 + len(s) + len(b)) + struct.pack("<I4s", len(s), b"JSON") + s + struct.pack("<I4s", len(b), b"BIN\0") + b); print(destino, round(len(b) / 1e6, 1), "MB", len(j["animations"]), "movimentos")
