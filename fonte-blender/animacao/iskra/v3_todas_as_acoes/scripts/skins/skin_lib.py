"""[agente E / skins] Biblioteca das SKINS: re-estiliza os passes brutos do pixelB (work/out/pixelB/<id>/raw) com
materiais novos, usando o passe extra "rpos" (posição de repouso da superfície, rev/e_raw/<id>/raw) para desenhar
padrões que GRUDAM no corpo durante a animação (vitrais, colunas de basalto, moedas costuradas, linhas de circuito...).

Reaproveita do pixelB_style.py (sem editar): voto 4x4 -> 1, limpeza, linhas internas, realce, contraluz e contorno.
Cada skin = lista de categorias novas (mesmo formato do CATS do pixelB) + função build(ctx) que devolve, por subpixel,
a categoria nova, a intensidade de brilho (categorias glow) e um ajuste de luz dv (padrões de relevo).
A silhueta é forçada a ser IGUAL à do sprite normal (o atlas da skin usa o mesmo layout/JSON do normal).
"""
import sys, os, json
import numpy as np
sys.path.append("/home/ruina/work/scripts")
import pixelB_style as ST

F32 = np.float32
BASE = os.environ["B_BASE"]
RPOS = os.environ["B_RPOS"]


# ------------------------------------------------------------------ ruído e padrões 3D (no espaço de repouso, metros)
def _h(i, j, k, seed):
    """hash inteiro -> [0,1) (vetorizado)."""
    n = (i.astype(np.int64) * 73856093) ^ (j.astype(np.int64) * 19349663) ^ (k.astype(np.int64) * 83492791) ^ (seed * 2654435761)
    n = (n ^ (n >> 13)) * 1274126177
    n = n ^ (n >> 16)
    return ((n & 0xFFFFFF).astype(F32)) / F32(16777216.0)


def vnoise(P, s, seed=0):
    """ruído de valor 3D suave, período ~s metros. P (...,3)."""
    q = P / s
    i = np.floor(q); f = q - i
    u = f * f * (3 - 2 * f)
    i = i.astype(np.int64)
    out = 0
    for dz in (0, 1):
        for dy in (0, 1):
            for dx in (0, 1):
                w = (u[..., 0] if dx else 1 - u[..., 0]) * (u[..., 1] if dy else 1 - u[..., 1]) * (u[..., 2] if dz else 1 - u[..., 2])
                out = out + w * _h(i[..., 0] + dx, i[..., 1] + dy, i[..., 2] + dz, seed)
    return out


def fbm(P, s, seed=0, oct=3):
    a, t, n = 0.5, 0, 0
    for o in range(oct):
        t = t + a * vnoise(P, s / (2 ** o), seed + 17 * o); n += a; a *= 0.5
    return t / n


def voronoi(P, s, jit=0.8, seed=0, metric="e", aniso=(1, 1, 1)):
    """células 3D de tamanho ~s. Devolve (hash da célula mais perto, d1, d2-d1 em metros, hash da 2a célula).
    metric 'e' euclidiana, 'c' chebyshev (bordas retas, cara de painel)."""
    an = np.array(aniso, F32)
    q = P / (s * an)
    i0 = np.floor(q).astype(np.int64)
    best = np.full(q.shape[:-1], 1e9, F32); sec = np.full(q.shape[:-1], 1e9, F32)
    hid = np.zeros(q.shape[:-1], F32); hid2 = np.zeros(q.shape[:-1], F32)
    for dz in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                c = i0 + np.array([dx, dy, dz])
                jx = _h(c[..., 0], c[..., 1], c[..., 2], seed + 1); jy = _h(c[..., 0], c[..., 1], c[..., 2], seed + 2)
                jz = _h(c[..., 0], c[..., 1], c[..., 2], seed + 3)
                fp = c + 0.5 + jit * (np.stack([jx, jy, jz], -1) - 0.5)
                d = (q - fp) * an
                dd = np.abs(d).max(-1) if metric == "c" else np.sqrt((d * d).sum(-1))
                hh = _h(c[..., 0], c[..., 1], c[..., 2], seed)
                m1 = dd < best
                m2 = ~m1 & (dd < sec)
                sec = np.where(m1, best, np.where(m2, dd, sec)); hid2 = np.where(m1, hid, np.where(m2, hh, hid2))
                best = np.where(m1, dd, best); hid = np.where(m1, hh, hid)
    return hid, best * s, (sec - best) * s, hid2


# ------------------------------------------------------------------ contexto de um quadro
_HEAD = {}


def head_info(cid):
    """centro da cabeça em repouso + direção 'frente' em repouso, medidos no idle_00 pelo osso head do meta."""
    if cid in _HEAD: return _HEAD[cid]
    meta = json.load(open(os.path.join(BASE, cid, "meta", "idle.json")))
    q = meta["quadros"][0]
    rb = load(os.path.join(BASE, cid, "raw", "idle_00.npz")); rp = load(os.path.join(RPOS, cid, "raw", "idle_00.npz"))
    ss = int(rb["ss"]); org = rb["org"].astype(F32) * ss
    hb = q["ossos"]["head"]; nb = q["ossos"]["neck_01"]
    hp = org + np.array([hb[0], -hb[1]], F32) * 63 * ss
    yy, xx = np.mgrid[0:rb["alpha"].shape[0], 0:rb["alpha"].shape[1]]
    near = rb["alpha"] & (np.hypot(xx - hp[0], yy - hp[1]) < 0.07 * 63 * ss)
    P = rp["rpos"].astype(F32)
    c = np.median(P[near], 0)
    # frente em repouso: a normal média dos pontos da cabeça virados para a câmera aponta para o lado da câmera;
    # no repouso MakeHuman a frente é -Y (conferido nas prévias)
    info = {"c": c, "fwd": np.array([0, -1, 0], F32), "neck_z": float(np.median(P[near][:, 2])) - 0.09}
    _HEAD[cid] = info
    return info


_SEGS = {}


def rest_segs(cid):
    """segmentos do esqueleto em repouso (mesmo espaço do rpos)."""
    if cid in _SEGS: return _SEGS[cid]
    B = json.load(open(os.path.join(RPOS, cid, "rest_bones.json")))
    h = lambda n: np.array(B[n][0], F32); tl = lambda n: np.array(B[n][1], F32)
    segs = [("tronco", h("pelvis"), h("neck_01")), ("cabeca", h("neck_01"), tl("head"))]
    for s in ("l", "r"):
        ha = h("hand_" + s); fa = h("lowerarm_" + s)
        segs += [("braco_" + s, h("upperarm_" + s), fa), ("antebraco_" + s, fa, ha),
                 ("mao_" + s, ha, ha + (ha - fa) / max(np.linalg.norm(ha - fa), 1e-6) * 0.09),
                 ("ombro_" + s, h("spine_03") + (h("upperarm_" + s) - h("spine_03")) * 0.3, h("upperarm_" + s)),
                 ("coxa_" + s, h("thigh_" + s), h("calf_" + s)), ("canela_" + s, h("calf_" + s), h("foot_" + s)),
                 ("pe_" + s, h("foot_" + s), tl("foot_" + s))]
    _SEGS[cid] = segs
    return segs


def load(p):
    z = np.load(p, allow_pickle=False)
    return {k: z[k] for k in z.files}


class Ctx:
    def __init__(self, cid, name, base_cfg):
        self.cid = cid; self.name = name; self.ctr = (base_cfg or {}).get("contraste")
        self.raw = load(os.path.join(BASE, cid, "raw", name + ".npz"))
        rp = load(os.path.join(RPOS, cid, "raw", name + ".npz"))
        r = self.raw
        if rp["alpha"].shape != r["alpha"].shape or (rp["alpha"] != r["alpha"]).sum() > 0.002 * r["alpha"].size:
            raise RuntimeError("rpos não bate com o bruto: %s %s" % (cid, name))
        self.A = r["alpha"].astype(bool)
        self.P = rp["rpos"].astype(F32)
        self.alb = r["alb"].astype(F32); self.emi = r["emi"].astype(F32)
        N = r["nrm"].astype(F32); self.N = N / np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-6)
        self.L = ST.lum(self.alb); self.E = ST.lum(self.emi)
        names = np.concatenate([[""], r["matnames"].astype(str)])
        mat = r["mat"].astype(np.int32); mat[~self.A] = 0; mat = np.clip(mat, 0, len(names) - 1)
        self.matname = names[mat]
        bc = ST.classify(cid, self.matname, self.alb, self.emi, base_cfg["cats"])
        bc[~self.A] = -1
        self.bcat = bc
        self.bnames = [c["nome"] for c in base_cfg["cats"]]
        self.head = head_info(cid)
        self.luz = json.loads(str(r["luz"]))

    def m(self, *nomes):
        out = np.zeros(self.A.shape, bool)
        for n in nomes:
            if n in self.bnames: out |= self.bcat == self.bnames.index(n)
        return out

    def glow_base(self):
        """máscara das categorias brilhantes originais."""
        out = np.zeros(self.A.shape, bool)
        for i, n in enumerate(self.bnames):
            if ST.CATS[self.cid][i].get("glow"): out |= self.bcat == i
        return out

    def crev(self, mask):
        """sulcos/gravuras do albedo original dentro da máscara (estáveis na malha)."""
        if not mask.any(): return np.zeros(mask.shape, bool)
        med = np.median(self.L[mask]) + 1e-4
        return mask & (self.L / med < 0.62)

    def body(self):
        """coordenadas do corpo em REPOUSO para cada subpixel: segmento mais perto (SEGS), t ao longo dele (0..1),
        distância ao eixo (m), comprimento do segmento e vetor radial unitário. Calculado uma vez por quadro."""
        if hasattr(self, "_body"): return self._body
        segs = rest_segs(self.cid)
        A = self.A; Q = self.P[A]
        best = np.full(len(Q), 1e9, F32); sid = np.zeros(len(Q), np.int16); tt = np.zeros(len(Q), F32)
        rad = np.zeros((len(Q), 3), F32)
        for i, (nm, a, b) in enumerate(segs):
            v = b - a; L2 = float(v @ v) + 1e-9
            t = np.clip((Q - a) @ v / L2, 0, 1)
            r = Q - (a + t[:, None] * v); d = np.sqrt((r * r).sum(1))
            m = d < best
            best[m] = d[m]; sid[m] = i; tt[m] = t[m]; rad[m] = r[m]
        def sc(x, fill):
            o = np.full(A.shape + x.shape[1:], fill, x.dtype); o[A] = x; return o
        lens = np.array([np.linalg.norm(b - a) for _, a, b in segs], F32)
        rad = rad / np.maximum(np.linalg.norm(rad, axis=1, keepdims=True), 1e-6)
        self._body = {"seg": sc(sid, -1), "t": sc(tt, 0), "d": sc(best, 9), "len": lens,
                      "rad": sc(rad, 0), "names": [n for n, _, _ in segs]}
        return self._body

    def seg(self, *nomes):
        b = self.body()
        out = np.zeros(self.A.shape, bool)
        for n in nomes:
            for i, nm in enumerate(b["names"]):
                if nm == n or (n.endswith("*") and nm.startswith(n[:-1])): out |= b["seg"] == i
        return out

    def ring(self, nomes, t0, w=0.008):
        """anel em volta do segmento na posição t0 (0..1) com meia-largura w metros."""
        b = self.body(); m = self.seg(*nomes)
        L = b["len"][np.maximum(b["seg"], 0)]
        return m & (np.abs(b["t"] - t0) * L < w)

    def visor(self, h=0.02, f=0.42, frente=0.35):
        """faixa de visor na altura dos olhos (fração f do segmento da cabeça), só na frente da cabeça (repouso)."""
        b = self.body(); m = self.seg("cabeca")
        for nm, a, bb in rest_segs(self.cid):
            if nm == "cabeca": z0 = a[2] + (bb[2] - a[2]) * f
        return m & (np.abs(self.P[..., 2] - z0) < h) & (b["rad"][..., 1] < -frente)


# ------------------------------------------------------------------ estilizar com categorias novas
def prep_cats(cats):
    for c in cats:
        c["pal_a"] = np.array(c["pal"], F32); c["line_a"] = np.array(c["line"], F32); c["nb"] = len(c["pal"])
    return cats


def stylize_skin(ctx, skin):
    cats = skin["cats"]
    res = skin["build"](ctx)
    scat = res["cat"].astype(np.int16); scat[~ctx.A] = -1
    Eg = res.get("E", ctx.E); dv = res.get("dv", 0.0)
    if np.isscalar(dv): dv = np.full(ctx.A.shape, dv, F32)
    luz = ctx.luz
    K = np.array(luz["key"], F32); K[2] += ST.KEY_UP; K /= np.linalg.norm(K)
    V = np.array(luz["view"], F32); Hh = K + V; Hh /= np.linalg.norm(Hh)
    N = ctx.N
    wrap = np.clip(N @ K, 0, 1); sky = 0.5 + 0.5 * N[..., 2]; spec = np.clip(N @ Hh, 0, 1)
    band = np.zeros(scat.shape, np.int16); crev = np.zeros(scat.shape, bool)
    for ci, c in enumerate(cats):
        m = scat == ci
        if not m.any(): continue
        if c.get("glow"):
            band[m] = np.digitize(Eg[m], c["thr"]); continue
        v = c["kd"] * wrap[m] + c["ka"] * sky[m] + c["ks"] * spec[m] ** c["sp"] + dv[m]
        med = np.median(ctx.L[m]) + 1e-4
        crev[m] = (ctx.L[m] / med) < ST.CREV_R
        band[m] = np.digitize(v, c["thr"])
    ss = int(ctx.raw["ss"])
    lab, Nf, Zf = ST.vote(scat, band, N, ctx.raw["z"].astype(F32), ctx.A, ss, cats, crev)
    lab = ST.clean(lab, cats)
    old = ST.RIM_COL
    ST.RIM_COL = np.array(skin.get("rim", (176, 136, 255)), F32)
    try:
        rgba = ST.finalize(lab, Nf, Zf, ctx.raw, {"cats": cats, "id": ctx.cid, "contraste": ctx.ctr})
    finally:
        ST.RIM_COL = old
    return rgba


def match_alpha(rgba, base_rgba, fill):
    """silhueta idêntica à do sprite normal (o atlas reaproveita rects e origens do JSON normal)."""
    a = base_rgba[..., 3] > 127
    out = rgba.copy()
    miss = a & (out[..., 3] < 128)
    out[miss, :3] = fill; out[..., 3] = np.where(a, 255, 0)
    out[~a, :3] = 0
    return out, int(miss.sum())


# ------------------------------------------------------------------ helpers de cor
def ramp(*cs): return [tuple(int(v) for v in c) for c in cs]


def mk(nome, pal, thr, kd=0.78, ka=0.22, ks=0.0, sp=1, crev=0.5, line=None, voto=1.0, glow=False, cob=None):
    d = dict(nome=nome, pal=ramp(*pal), thr=list(thr), kd=kd, ka=ka, ks=ks, sp=sp, crev=crev,
             line=tuple(line if line else [max(0, int(v * 0.3)) for v in pal[0]]), voto=voto)
    if glow: d["glow"] = True
    if cob is not None: d["cob"] = cob
    return d
