"""Pele pintada, olhos, sobrancelhas, cílios e cabelo do herói."""
import numpy as np, gzip
from PIL import Image
from roupa import *
from heroi_forma import *
from mathutils.kdtree import KDTree

lin = lambda c: np.where(np.asarray(c) <= .04045, np.asarray(c) / 12.92, ((np.asarray(c) + .055) / 1.055) ** 2.4)
srgb = lambda c: np.where(np.clip(c, 0, 1) <= .0031308, np.clip(c, 0, 1) * 12.92, 1.055 * np.clip(c, 0, 1) ** (1 / 2.4) - .055)
grava = lambda a, p, q=93: Image.fromarray((np.clip(a, 0, 1) * 255 + .5).astype(np.uint8)).save(p, quality=q)


def ruido(P, f, semente=0):
    """Ruído suave em 3D, -1..1."""
    P = P * f + semente * 17.3; i = np.floor(P).astype(np.int64); t = P - i; t = t * t * (3 - 2 * t); r = 0
    def h(a): n = (a[:, 0] * 374761393 + a[:, 1] * 668265263 + a[:, 2] * 2147483647 + semente * 144665) & 0xffffffff; n = ((n ^ (n >> 13)) * 1274126177) & 0xffffffff; return ((n ^ (n >> 16)) & 0xffff) / 32767.5 - 1
    for k in range(8): d = np.array([k & 1, k >> 1 & 1, k >> 2]); r = r + h(i + d) * np.prod(np.where(d, t, 1 - t), 1)
    return r


def celulas(P, f, semente=0):
    """Distância ao ponto de célula mais perto: dá os poros."""
    P = P * f; i = np.floor(P).astype(np.int64); m = np.full(len(P), 9.)
    for k in range(27):
        c = i + np.array([k % 3, k // 3 % 3, k // 9]) - 1; n = (c[:, 0] * 73856093 ^ c[:, 1] * 19349663 ^ c[:, 2] * 83492791) + semente
        o = np.stack([((n * q) >> 7 & 1023) / 1023. for q in (1103515245, 12345677, 69069)], 1); m = np.minimum(m, np.linalg.norm(c + o - P, axis=1))
    return m


def rasteriza(T, uv, attr, prof, tam):
    """Pinta triângulos na textura. T [t x 3] cantos; uv [cantos x 2]; attr [cantos x k]; o de maior prof ganha."""
    H, L = tam; img = np.zeros((H, L, attr.shape[1])); zb = np.full((H, L), -1e9); X = uv[:, 0] * L - .5; Y = (1 - uv[:, 1]) * H - .5
    for a, b, c in T:
        x0, x1 = max(int(np.floor(min(X[a], X[b], X[c]))) - 1, 0), min(int(np.ceil(max(X[a], X[b], X[c]))) + 2, L); y0, y1 = max(int(np.floor(min(Y[a], Y[b], Y[c]))) - 1, 0), min(int(np.ceil(max(Y[a], Y[b], Y[c]))) + 2, H)
        if x1 <= x0 or y1 <= y0: continue
        d = (Y[b] - Y[c]) * (X[a] - X[c]) + (X[c] - X[b]) * (Y[a] - Y[c])
        if abs(d) < 1e-9: continue
        gx, gy = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1)); u = ((Y[b] - Y[c]) * (gx - X[c]) + (X[c] - X[b]) * (gy - Y[c])) / d; v = ((Y[c] - Y[a]) * (gx - X[c]) + (X[a] - X[c]) * (gy - Y[c])) / d; w = 1 - u - v
        z = u * prof[a] + v * prof[b] + w * prof[c]; k = (u > -.02) & (v > -.02) & (w > -.02) & (z > zb[y0:y1, x0:x1]); s = zb[y0:y1, x0:x1]; s[k] = z[k]; img[y0:y1, x0:x1][k] = (u[..., None] * attr[a] + v[..., None] * attr[b] + w[..., None] * attr[c])[k]
    return img, zb > -1e8


def sangra(im, m, n=6):
    """Espalha a borda pintada para fora, senão aparece costura."""
    for _ in range(n):
        s = np.zeros_like(im); c = np.zeros(m.shape)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)): r = np.roll(m, (dy, dx), (0, 1)); s += np.roll(im, (dy, dx), (0, 1)) * r[..., None]; c += r
        k = ~m & (c > 0); im[k] = s[k] / c[k][:, None]; m = m | k
    return im


def marcos(D):
    """Pontos do rosto que as outras contas usam."""
    g = np.array(D["grupos"]); G = lambda n: D["v"][sorted({i for (f, _), k in zip(D["faces"], g) if k == n for i in f})]; m = {}
    for l in "lr":
        P = G(f"helper-{l}-eye"); A = np.c_[2 * P, np.ones(len(P))]; s = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]; m["olho_" + l] = s[:3]; m["raio"] = np.sqrt(s[3] + s[:3] @ s[:3]); m["cil1_" + l], m["cil2_" + l] = G(f"helper-{l}-eyelashes-1"), G(f"helper-{l}-eyelashes-2")
    m["boca"] = G("joint-mouth").mean(0); cab = D["v"][[i for q, o in zip(D["corpo"], D["osso"]) if o == "head" for i in q]]; f = cab[(np.abs(cab[:, 0]) < .012) & (cab[:, 1] < m["olho_l"][1]) & (cab[:, 1] > m["boca"][1])]; m["nariz"] = f[f[:, 2].argmax()]
    m["topo"] = cab[:, 1].max(); q = cab[(np.abs(cab[:, 0]) < .02) & (cab[:, 1] < m["boca"][1] - .02)]; m["queixo"] = q[q[:, 2].argmax()]; m["eixo"] = np.array([0, m["olho_l"][1], (cab[:, 2].min() + cab[:, 2].max()) / 2]); return m


def couro_cabeludo(P, M):
    """1 onde nasce cabelo, 0 na pele, com borda macia (a linha do cabelo)."""
    q = P - M["eixo"]; ang = np.degrees(np.arctan2(np.abs(q[:, 0]), q[:, 2])); y = P[:, 1] - M["olho_l"][1]
    # altura mínima do cabelo por ângulo: testa, entrada, costeleta, atrás da orelha, nuca
    lim = np.interp(ang, [0, 18, 34, 48, 62, 74, 80, 92, 112, 125, 180], [.074, .078, .083, .060, .030, -.012, .012, .036, .024, -.020, -.055])
    return np.clip((y - lim + ruido(P, 220, 4) * .004) / .010 + .5, 0, 1)


def sobrancelha(M, l):
    """Curva da sobrancelha no plano do rosto."""
    s = 1 if l == "l" else -1; o = M["olho_" + l]; t = np.linspace(0, 1, 30); x = np.interp(t, [0, .3, .65, 1], [-.0215, -.006, .016, .035]); y = np.interp(t, [0, .3, .65, 1], [.0185, .0220, .0265, .0190]); k = np.ones(5) / 5
    y = np.convolve(np.pad(y, 2, "edge"), k, "valid"); return np.stack([o[0] + s * x, o[1] + y, np.zeros(30)], 1), t


def densa(Z, n=60):
    """Linha contínua que passa pelos pontos da raiz dos cílios."""
    Z = Z[np.argsort(Z[:, 0])]; x = np.linspace(Z[0, 0], Z[-1, 0], n); return np.stack([x, *(np.polyval(np.polyfit(Z[:, 0], Z[:, i], 3), x) for i in (1, 2))], 1)


def caretas(p, D, sel):
    """Alisa a cabeça e guarda quanto cada ponto anda em cada expressão."""
    r = subdivide(p, 1); r.caretas = {}
    for n, mais in CARETAS.items():
        q = subdivide(recorta({**D, "v": forma(mais)["v"]}, sel, "careta", "cabeca"), 1); d = q.v - r.v; perto = np.clip((D["marcos"]["olho_l"][2] - .055 - r.v[:, 2]) / -.02, 0, 1)[:, None]; r.caretas[n] = d * perto; print("careta", n, "anda até", round(np.linalg.norm(d * perto, axis=1).max() * 1000, 1), "mm; fora do rosto", round(np.linalg.norm(d * (1 - perto), axis=1).max() * 1000, 1), "mm")
    return r


def pele(D, dst):
    """Malhas de cabeça e mãos, mais as texturas delas."""
    M = D["marcos"]; C = D["centro"]; osso = D["osso"]; mao = np.isin([o.split("_")[0] for o in osso], ["hand", "index", "middle", "ring", "pinky", "thumb"]) | np.char.startswith(osso.astype(str), "lowerarm") & (np.abs(C[:, 0]) > D["J"]["hand_l"][2][0] - .06)
    cab = np.isin(osso, ["head", "neck_01"]) | (osso == "spine_03") & (C[:, 1] > D["J"]["neck_01"][2][1] - .03) & (np.abs(C[:, 0]) < .12); ms = {n: np.asarray(Image.open(f"{MP}/textures/mpfb_{n}.jpg").convert("L"), float) / 255 for n in ("lips", "ears", "eyelids", "fingernails")}
    r = []
    for nome, sel, tam in (("cabeca", cab, (2048, 2048)), ("maos", mao, (512, 1024))):
        p = recorta(D, sel, nome, nome); p = caretas(p, D, sel) if nome == "cabeca" else p; orig = p.uv.copy(); n = normais(p.v, p.f); can = np.array([i for q in p.f for i in q]); P = p.v[can]
        if nome == "cabeca":
            # cilindro em volta da cabeça, com a frente do rosto ocupando a maior parte da largura
            q = P - (M["eixo"] - [0, 0, .010]); a = np.arctan2(q[:, 0], q[:, 2]); ini = np.cumsum([0] + [len(f) for f in p.f]); fr = lambda a: .5 + np.sign(a) * np.interp(np.abs(a), [0, 1.05, np.pi, 1.5 * np.pi], [0, .34, .5, .65]); 
            for i, f in enumerate(p.f): s = slice(ini[i], ini[i+1]); a[s] = np.where((np.ptp(a[s]) > np.pi) & (a[s] < 0), a[s] + 2 * np.pi, a[s])
            ylo, yhi = p.v[:, 1].min(), M["topo"]; el = np.arctan2(np.linalg.norm(q[:, [0, 2]], axis=1), np.maximum(P[:, 1] - (yhi - .09), 0)); v_ = np.where(P[:, 1] < yhi - .09, (P[:, 1] - ylo) / (yhi - .09 - ylo) * .74, .74 + (1 - el / (np.pi / 2)) * .25)
            p.uv = np.stack([fr(a), v_ + .005], 1); prof = np.linalg.norm(q[:, [0, 2]], axis=1)
        else: p.uv = (orig - [325 / 900, 1 - 892 / 900]) / [365 / 900, 175 / 900]; prof = np.zeros(len(can))
        T = []; k = 0
        for f in p.f: T += [(k, k + i, k + i + 1) for i in range(1, len(f) - 1)]; k += len(f)
        T = np.array(T); uvt = p.uv
        im, m = rasteriza(T, uvt, np.c_[P, orig], prof, tam)
        if nome == "cabeca":   # a emenda da nuca passa de 1 e volta pelo outro lado
            volta = T[(uvt[T, 0].max(1) > 1)]; im2, m2 = rasteriza(volta, uvt - [1, 0], np.c_[P, orig], prof, tam); im[m2 & ~m] = im2[m2 & ~m]; m |= m2
        X = im[m]; Q, U = X[:, :3], X[:, 3:]; amostra = lambda a: a[np.clip(((1 - U[:, 1]) * 2048).astype(int), 0, 2047), np.clip((U[:, 0] * 2048).astype(int), 0, 2047)]
        gau = lambda c, s: np.exp(-(((Q - c) / s) ** 2).sum(1)); med = ruido(Q, 160, 2); gro = ruido(Q, 42, 3)
        cor = np.tile(lin([.690, .452, .335]), (len(Q), 1)); mul = lambda k, c: cor * (1 + k[:, None] * (np.array(c) - 1))
        cor = cor * (1 + .07 * gro + .02 * med)[:, None]; alt = np.zeros(len(Q)); rug = .58 + .03 * gro
        if nome == "cabeca":
            lab, ore, pal = amostra(ms["lips"]), amostra(ms["ears"]), amostra(ms["eyelids"]); el, er, bo, na, qu = M["olho_l"], M["olho_r"], M["boca"], M["nariz"], M["queixo"]; frente = np.clip(Q[:, 2] / .05 + .2, 0, 1)
            cor = mul(gau(na, .015) * .9 + sum(gau(e + [s * .014, -.034, .012], [.022, .017, .03]) for e, s in ((el, 1), (er, -1))) * .9 + ore * .8 + gau(qu, .016) * .3, [1.04, .74, .66]); cor = mul(np.clip((bo[1] - .040 - Q[:, 1]) / .03, 0, 1) * .5, [.72, .60, .62]); cor = mul(gau(na + [0, -.010, -.006], [.014, .005, .012]) * .6, [.70, .52, .50])
            cor = mul(np.clip(pal * .8 + sum(gau(e + [0, -.013, .012], [.016, .008, .02]) for e in (el, er)) * .55, 0, 1), [.80, .70, .72])
            # volume pintado: fundo dos olhos, lado do nariz, bochecha e têmpora escuros; testa, osso do nariz e maçã claros
            esp = lambda x, y, z: [np.array([x * s, y, z]) for s in (-1, 1)]; ey, ez = el[1], el[2]; ex = abs(el[0]); borra = 1 + .35 * ruido(Q, 70, 12); escuro = lambda k, c: mul(np.clip(k * borra, 0, 1), c)
            cor = escuro(sum(gau(c, [.021, .0075, .03]) for c in esp(ex, ey + .0125, ez)) * .75, [.56, .40, .40]); cor = escuro(sum(gau(c, [.008, .015, .02]) for c in esp(.0135, ey - .002, na[2] - .022)) * .55, [.66, .48, .46]); cor = escuro(sum(gau(c, [.0055, .012, .012]) for c in esp(.0165, na[1] + .003, na[2] - .017)) * .55, [.62, .45, .44])
            cor = escuro(sum(gau(c, [.017, .024, .06]) for c in esp(.050, bo[1] + .014, bo[2])) * .60, [.64, .49, .48]); cor = escuro(sum(gau(c, [.016, .030, .05]) for c in esp(.066, ey + .020, ez - .02)) * .45, [.68, .54, .56]); cor = escuro(gau(bo + [0, -.0125, .01], [.017, .0045, .03]) * .55, [.62, .47, .46])
            luzes = gau(na + [0, .020, -.006], [.0042, .021, .02]) * .9 + gau(na + [0, .001, 0], [.0055, .0045, .01]) + sum(gau(c, [.015, .0085, .04]) for c in esp(ex + .012, ey - .025, ez)) * .7 + gau([0, ey + .046, na[2] - .02], [.030, .017, .05]) * .45 + gau(qu + [0, .004, 0], [.010, .008, .03]) * .4; cor = cor * (1 + np.clip(luzes, 0, 1)[:, None] * [.34, .30, .24])
            # risco escuro na raiz dos cílios: sem ele o olho some de longe
            for l in "lr":
                for cil, gros, forca in ((f"cil2_{l}", .0022, 1.), (f"cil1_{l}", .0013, .62)): Z = M[cil]; o = M["olho_" + l]; Z = Z[np.linalg.norm(Z - o, axis=1) < M["raio"] * 1.18]; perto = np.sum((Q - o) ** 2, 1) < .0011; dd = np.full(len(Q), 9.); dd[perto] = np.min([np.linalg.norm(Q[perto] - z, axis=1) for z in densa(Z)], 0); cor = mul(np.clip(1.5 - dd / gros, 0, 1) * forca, [.13, .085, .09])
            # barba por fazer: tom frio no maxilar e bigode, com pontinhos
            y = Q[:, 1] - bo[1]; barba = frente * np.clip(1 - (y - np.interp(np.abs(Q[:, 0]), [0, .02, .045, .075], [.018, .012, .010, .040])) / .012, 0, 1) * np.clip((y + .075) / .03, 0, 1) * (1 - lab) * (1 - gau(bo + [0, -.013, .02], [.012, .004, .02]) * .4); 
            cor = mul(barba * .55, [.80, .84, .90]); cor = mul(lab, [.80, .56, .56]); cor = mul(lab * gau(bo + [0, 0, .02], [.05, .0016, .05]), [.45, .35, .35])
            alt += 0
            sb = np.zeros(len(Q))
            for l in "lr":
                c, t = sobrancelha(M, l); d = np.linalg.norm(Q[:, None, :2] - c[None, :, :2], axis=2) if len(Q) < 2e5 else np.min([np.linalg.norm(Q[:, :2] - a[:2], axis=1) / b for a, b in zip(c, np.interp(t, [0, .3, 1], [.0068, .0070, .0032]))], 0); sb = np.maximum(sb, np.clip(1.25 - d, 0, 1) * (Q[:, 2] > .02))
            cor = mul(np.clip(sb, 0, 1) * .97, [.15, .11, .10]); cc = couro_cabeludo(Q, M); cor = mul(cc * .97, [.10, .085, .08]); rug += cc * .2 - .10 * gau(na, .02) - .06 * gau([0, el[1] + .05, na[2] - .02], [.03, .03, .05]) - .12 * lab; alt *= 1 - .8 * lab
            # marcas de vida: pintas e uma queimadura antiga na maçã do rosto esquerda
            for c, s in (((-.031, bo[1] + .022), .0011), ((.012, bo[1] - .021), .0009), ((-.045, el[1] - .028), .0008)): cor = mul(.7 * np.exp(-((Q[:, 0] - c[0]) ** 2 + (Q[:, 1] - c[1]) ** 2) / s ** 2) * (Q[:, 2] > .03), [.35, .25, .22])
            k = gau(el + [.024, -.030, .0], [.013, .0045, .04]) * (ruido(Q, 260, 9) * .5 + .7) * (Q[:, 2] > 0); cor = mul(np.clip(k, 0, 1), [1.16, .92, .88]); rug -= .1 * k
        else: un = amostra(ms["fingernails"]); cor = mul(un, [1.12, 1.02, 1.0]); rug -= un * .2; cor = mul(np.clip(gro, 0, 1) * .5, [1.02, .85, .8]); alt += .00006 * ruido(Q * [1, 2.5, 2.5], 500, 4)
        c = np.zeros((*tam, 3)); c[m] = srgb(cor); a = np.zeros((*tam, 1)); a[m] = alt[:, None]; ro = np.zeros((*tam, 3)); ro[m] = np.stack([np.ones(len(Q)), np.clip(rug, .25, .9), np.zeros(len(Q))], 1); a = sangra(a, m.copy()); Pm = im[..., :3]
        du = np.maximum(np.linalg.norm(np.gradient(Pm, axis=1), axis=2), 2e-5); dv = np.maximum(np.linalg.norm(np.gradient(Pm, axis=0), axis=2), 2e-5); gx = np.clip(np.gradient(a[..., 0], axis=1) / du, -.6, .6) * m; gy = np.clip(np.gradient(a[..., 0], axis=0) / dv, -.6, .6) * m; N = np.stack([-gx, gy, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True)
        grava(sangra(c, m.copy(), 8), f"{dst}/{nome}_cor.jpg"); grava(N * .5 + .5, f"{dst}/{nome}_nor.jpg"); grava(sangra(ro, m.copy()), f"{dst}/{nome}_arm.jpg"); r.append(p)
    return r


def olhos(D, dst):
    M = D["marcos"]; r = M["raio"]; ps = []; n = 512; y, x = np.mgrid[0:n, 0:n] / (n / 2) - 1 + 1 / n; R = np.hypot(x, y); a = np.arctan2(y, x); iris = .47
    P = np.stack([np.cos(a) * 3, np.sin(a) * 3, R * 2], -1).reshape(-1, 3); fib = (ruido(np.stack([np.cos(a).ravel() * 22, np.sin(a).ravel() * 22, R.ravel() * 5], 1), 1, 1) * .5 + ruido(np.stack([np.cos(a).ravel() * 48, np.sin(a).ravel() * 48, R.ravel() * 7], 1), 1, 2) * .5).reshape(n, n)
    q = R / iris; esc = np.ones((n, n, 1)) * lin([.93, .90, .87]); veia = np.clip(1 - np.abs(ruido(P, 3.1, 7).reshape(n, n)) * 14, 0, 1) * np.clip((R - .42) * 2, 0, 1); esc = esc * (1 - veia[..., None] * [.10, .45, .45]) * (1 - np.clip(R - .45, 0, 1)[..., None] * [.4, .55, .6])
    # íris âmbar, clara por dentro, anel escuro na borda
    k = np.clip((q - .35) / .65, 0, 1)[..., None]; ir = (lin([.93, .62, .20]) * (1 - k) + lin([.52, .25, .08]) * k) * (1 + fib[..., None] * .75) * 1.35; ir *= 1 - np.clip((q - .80) / .2, 0, 1)[..., None] * .82; pup = np.clip((q - .40) / .04, 0, 1)[..., None]; ir *= pup
    b = np.clip((q - .97) / .08, 0, 1)[..., None]; c = ir * (1 - b) + esc * b; br = np.clip(1.4 - np.hypot(x + .15, y + .15) / .075, 0, 1) + .7 * np.clip(1.4 - np.hypot(x - .17, y - .16) / .036, 0, 1); c *= (1 - .60 * np.clip((-y - .12) / .30, 0, 1) - .15 * np.clip((y - .22) / .3, 0, 1))[..., None]; c = c * (1 - br[..., None].clip(0, 1)) + br[..., None].clip(0, 1) * .95; grava(srgb(c), f"{dst}/olho_cor.jpg", 95)
    for l, s in (("l", 1), ("r", -1)):
        th = np.r_[0, np.linspace(.06, 1.9, 22)]; ph = np.arange(33) / 32 * 2 * np.pi; F = np.array([s * .035, -.01, 1.]); F /= np.linalg.norm(F); X = np.cross([0, 1, 0], F); X /= np.linalg.norm(X); Y = np.cross(F, X); G = np.zeros((23, 33, 3)); U = np.zeros((23, 33, 2))
        for i, t in enumerate(th):
            rr = r * (1 + .055 * np.clip(1 - (t / .52) ** 2, 0, 1)); G[i] = M["olho_" + l] + rr * (np.cos(t) * F + np.sin(t) * (np.cos(ph)[:, None] * X + np.sin(ph)[:, None] * Y)); g = min(t / (np.pi / 2), .99); U[i] = .5 + .5 * g * np.stack([np.cos(ph), np.sin(ph)], 1)
        v, f, uv = grade(G, U); p = Peca("olho", v, f, uv, "olho")
        if ((normais(p.v, p.f) * (p.v - M["olho_" + l])).sum(1)).mean() < 0: p.f = [q[::-1] for q in p.f]; p.uv = p.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
        ps.append(fixa(p, D, head=1))
    return ps


def fio(P, w, lado, mat="pelo"):
    """Um pelo: tirinha que afina."""
    P = np.asarray(P); e = np.linspace(1, .12, len(P))[:, None] * w * .5; V = np.stack([P - lado * e, P + lado * e], 1); return V


def pelos(D, cab):
    """Sobrancelhas e cílios em fios de verdade."""
    M = D["marcos"]; R = np.random.default_rng(3); bv = BVHTree.FromPolygons(cab.v.tolist(), cab.f); V = []
    for l, s in (("l", 1), ("r", -1)):
        c, t = sobrancelha(M, l); larg = np.interp(t, [0, .15, .4, 1], [.0058, .0072, .0060, .0020])
        for _ in range(720):
            u = R.random() ** .9; k = u * 29; i = min(int(k), 28); p = c[i] + (c[i+1] - c[i]) * (k - i); lg = np.interp(u, t, larg) * (R.random() * 2 - 1); p = p + [0, lg, 0]; tg = c[i+1] - c[i]; tg /= np.linalg.norm(tg)
            d = tg * (.35 + .9 * u) + np.array([0, 1., 0]) * (.95 * (1 - u) - .15 - lg * 90) ; d /= np.linalg.norm(d); comp = .0082 * (.6 + .5 * R.random()) * (1 - .3 * u); pts = []
            for a in (0, .5, 1): q = p + d * comp * a; h = bv.ray_cast(Vector((q[0], q[1], .3)), Vector((0, 0, -1))); pts.append(np.array(h[0]) + np.array(h[1]) * (.0002 + .0011 * np.sin(a * 2.4)) if h[0] else None)
            if any(x is None for x in pts): continue
            V.append(fio(pts, 0.00092, np.cross(d, [0, 0, 1.])))
        for cil, cima, n, comp in (("cil2_" + l, 1, 80, .0072), ("cil1_" + l, -1, 0, .0028)):
            P = M[cil]; o = M["olho_" + l]; d = np.linalg.norm(P - o, axis=1); xs = np.linspace(P[:, 0].min() + .001, P[:, 0].max() - .001, 12); raiz = np.array([P[np.argsort(np.abs(P[:, 0] - x) * 2 + d)[0]] for x in xs]); co = [np.polyfit(xs, raiz[:, i], 3) for i in (1, 2)]
            for x in np.linspace(xs[0], xs[-1], n): 
                x += R.normal() * .0002; p = np.array([x, np.polyval(co[0], x), np.polyval(co[1], x)]); fora = (x - o[0]) / .018; e = np.array([fora * .55, .10 * cima, 1.]); e /= np.linalg.norm(e); L = comp * (.75 + .35 * R.random()) * (1 + .25 * fora * s); V.append(fio([p + e * L * a + np.array([0, cima, 0]) * L * .75 * a * a - e * .0008 for a in (0, .4, .75, 1)], 0.00085, np.array([1., 0, 0])))
    v, f, k = [], [], 0
    for q in V: m = len(q); v.append(q.reshape(-1, 3)); f += [[k+2*i, k+2*i+1, k+2*i+3, k+2*i+2] for i in range(m - 1)]; k += 2 * m
    p = fixa(Peca("pelos", np.concatenate(v), f, np.zeros((len(f) * 4, 2)), "pelo"), D, head=1)
    # cada fio acompanha o pedaço de pele onde nasce
    arv = KDTree(len(cab.v)); [arv.insert(Vector(q), i) for i, q in enumerate(cab.v.tolist())]; arv.balance(); quem = np.concatenate([np.full(q.shape[0] * 2, arv.find(Vector(q[0].mean(0).tolist()))[1]) for q in V]); p.caretas = {n: d[quem] for n, d in cab.caretas.items()}; return p


def textura_cabelo(dst, n=1024, col=4):
    """Quatro mechas lado a lado: cor, transparência e relevo dos fios. Raiz em cima."""
    R = np.random.default_rng(8); al = np.zeros((n, n)); br = np.zeros((n, n)); hh = np.zeros((n, n)); L = n // col; y = np.arange(n) / n; xs = np.arange(L)
    for c in range(col):
        for _ in range(120 - c * 12):
            x0 = R.random() * .86 + .07; fim = .70 + .32 * R.random(); x = (.5 + (x0 - .5) * (1 - .62 * y ** 1.6) + .025 * np.sin(y * (3 + 3 * R.random()) + R.random() * 6)) * L; w = (4 + 5 * R.random()) * np.clip((fim - y) / .28, .12, 1) * (y < fim); b = .72 + .45 * R.random(); h = R.random()
            d = np.exp(-((xs[None] - x[:, None]) / np.maximum(w[:, None], .3)) ** 2) * (w[:, None] > 0); s = (slice(None), slice(c * L, (c + 1) * L)); k = d > al[s] * .8 * (h * .5 + .6); al[s] = np.maximum(al[s], d); br[s] = np.where(k, b * (.7 + .3 * d), br[s]); hh[s] = np.where(k, h * .5 + d * .6, hh[s])
    raiz = np.clip(y / .05, 0, 1)[:, None]; cor = srgb((lin([.260, .165, .125])[None, None] * (.55 + .75 * y[:, None, None] ** 1.5)) * np.maximum(br, .45)[..., None]); gx = np.gradient(hh, axis=1) * 1.3; N = np.stack([-gx, 0 * gx, np.ones_like(gx)], -1); N /= np.linalg.norm(N, axis=2, keepdims=True)
    Image.fromarray((np.clip(np.dstack([cor, np.clip(al * 1.7 - .15, 0, 1)]), 0, 1) * 255).astype(np.uint8)).save(f"{dst}/cabelo_cor.png"); grava(N * .5 + .5, f"{dst}/cabelo_nor.jpg")


def cabelo(D, cab):
    """Ondulado, volumoso em cima e jogado para trás e para o lado; laterais e nuca curtas."""
    M = D["marcos"]; R = np.random.default_rng(21); bv = BVHTree.FromPolygons(cab.v.tolist(), cab.f); n = normais(cab.v, cab.f); cc = couro_cabeludo(cab.v, M); F = np.array([[cab.v[q[a]] for a in (0, 1, 2)] for q in cab.f if cc[q].min() > .5]); NF = np.array([[n[q[a]] for a in (0, 1, 2)] for q in cab.f if cc[q].min() > .5]); ar = np.linalg.norm(np.cross(F[:, 1] - F[:, 0], F[:, 2] - F[:, 0]), axis=1); ar /= ar.sum()
    eixo = M["eixo"]; yo = M["olho_l"][1]; V, U = [], []; seg = 10
    def mecha(p, nn, L, w, lev, curva, ond, alvo, col, solta=0., grav=.0):
        d = nn * lev + alvo * (1 - lev); d /= np.linalg.norm(d); x = p - nn * .003; pts, ns = [x], [nn]; fase = R.random() * 6.28; passo = L / seg; amp = ond
        for k in range(1, seg + 1):
            t = k / seg; lado = np.cross(nn, d); lado /= max(np.linalg.norm(lado), 1e-6); d = d + (alvo - d) * curva + lado * np.cos(fase + t * 7.5) * amp + nn * np.sin(fase * 1.7 + t * 6.5) * amp * .6 - np.array([0, 1., 0]) * grav * t; d /= np.linalg.norm(d); x = x + d * passo
            h, no, _, dist = bv.find_nearest(Vector(x)); h, no = np.array(h), np.array(no); s = (x - h) @ no; mn = .0045 + .010 * lev * min(t * 3, 1) * (1 - solta)
            if s < mn: x = x + no * (mn - s)
            pts.append(x); ns.append(no)
        P = np.array(pts); N_ = np.array(ns); T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); B = np.cross(T, N_); B /= np.maximum(np.linalg.norm(B, axis=1, keepdims=True), 1e-6); N_ = np.cross(B, T); g = np.linspace(-.35, .35, 1)[0] * R.normal(); B = B * np.cos(g) + N_ * np.sin(g); t = np.linspace(0, 1, seg + 1)[:, None]; e = w * .5 * (.55 + .75 * np.sin(np.clip(t * 1.25 + .15, 0, 1) * np.pi) ** .8) * (1 - .55 * t ** 3)
        V.append(np.stack([P - B * e, P + N_ * e * .42, P + B * e], 1)); u0 = col / 4; U.append(np.stack([np.stack([np.full(seg + 1, u0 + .002 + a * .246), 1 - np.linspace(0, .995, seg + 1)], 1) for a in ((0, .5, 1) if R.random() < .5 else (1, .5, 0))], 1))
    k = 0; total = 820
    while k < total:
        i = R.choice(len(F), p=ar); a, b = R.random(2); (a, b) = (1 - a, 1 - b) if a + b > 1 else (a, b); p = F[i][0] * (1 - a - b) + F[i][1] * a + F[i][2] * b; nn = NF[i][0] * (1 - a - b) + NF[i][1] * a + NF[i][2] * b; nn /= np.linalg.norm(nn); k += 1
        q = p - eixo; alto = np.clip((p[1] - yo - .050) / .045, 0, 1); frente = np.clip(q[2] / .07 + .15, 0, 1); lado = np.sign(q[0])
        if alto < .35 and R.random() < .25: continue
        # em cima: para trás e para a direita dele, com altura; do lado: rente, para trás e para baixo
        cima = np.array([-.42, .10 + .25 * frente, -.85]); rente = np.array([-.0 * lado, -.55, -.80]); alvo = cima * alto + rente * (1 - alto); alvo -= nn * (alvo @ nn) * (1 - .3 * alto); alvo /= np.linalg.norm(alvo)
        L = (.026 + .014 * R.random()) * (1 - alto) + (.085 + .050 * R.random() + .02 * frente) * alto; w = (.014 + .008 * R.random()) * (1 - alto) + (.026 + .018 * R.random()) * alto; lev = .20 * (1 - alto) + (.42 + .32 * frente) * alto; mecha(p, nn, L, w, lev, .20, .05 + .20 * alto, alvo, int(R.integers(0, 4)), 0, .10 * alto)
    # algumas mechas soltas caindo na testa: quebram a silhueta
    for x, L, dx in ((.022, .105, .55), (.012, .120, .35), (.030, .095, .60), (-.004, .085, -.25), (.034, .085, .70), (-.028, .070, -.6), (.018, .075, .15), (.027, .125, .62)):
        h = bv.ray_cast(Vector((x, yo + .082, .3)), Vector((0, 0, -1)))
        if h[0]: 
            for j in range(3): mecha(np.array(h[0]) + R.normal(size=3) * .002, np.array(h[1]), L * (.9 + .2 * R.random()), 0.017, .80, .20, .10, np.array([dx, -.80, .28]) / np.linalg.norm([dx, .80, .28]), int(R.integers(2, 4)), .3, .12)
    ps = [Peca("m", *grade(v, u), "cabelo") for v, u in zip(V, U)]; p = junta("cabelo", ps); return fixa(p, D, head=1)


def cabeca(D, dst):
    D["marcos"] = marcos(D); a, b = pele(D, dst); pesa(a, D, 0); pesa(b, D, 0); textura_cabelo(dst); return [a, b, *olhos(D, dst), pelos(D, a), cabelo(D, a)]
