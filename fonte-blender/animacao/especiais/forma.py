"""Formas dos efeitos em 3D sem Blender: cada peça é uma conta de distância (SDF), vista de lado e pintada em pixel com a paleta do efeito.
Serve para água, mãos, âncora: o que é de volume e precisa da mesma luz e do mesmo tamanho de pixel dos lutadores.
Eixos: x para a frente, y para cima, z para quem olha. Unidade = 1 pixel do jogo."""
import numpy as np
SS = 3      # amostras por pixel em cada eixo
def V(*a): return np.array(a, np.float32)
def capsula(P, a, b, ra, rb=None):
    """tubo de ponta redonda que afina de ra até rb"""
    a, b = V(*a), V(*b); rb = ra if rb is None else rb; ab = b - a; h = np.clip(((P - a) @ ab) / max(float(ab @ ab), 1e-6), 0, 1); return np.linalg.norm(P - a - h[..., None] * ab, axis=-1) - (ra + (rb - ra) * h)
def bola(P, c, r): return np.linalg.norm(P - V(*c), axis=-1) - r
def ovo(P, c, r): r = V(*r); q = np.linalg.norm((P - V(*c)) / r, axis=-1); return (q - 1) * r.min()
def caixa(P, c, X, Y, Z, meia, redonda):
    """caixa de cantos redondos nos eixos X, Y, Z (unitários)"""
    p = P - V(*c); q = np.stack([np.abs(p @ X), np.abs(p @ Y), np.abs(p @ Z)], -1) - (V(*meia) - redonda); return np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0) - redonda
def aro(P, c, R, r, eixo=2):
    """rosca; eixo = o que atravessa o furo"""
    p = P - V(*c); o = [i for i in range(3) if i != eixo]; return np.hypot(np.hypot(p[..., o[0]], p[..., o[1]]) - R, p[..., eixo]) - r
def funde(a, b, k):
    """junta duas peças com a emenda macia (carne, água)"""
    h = np.clip(.5 + .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h - k * h * (1 - h)
def fundir(L, k): d = L[0]; [d := funde(d, x, k) for x in L[1:]]; return d
def desenha(cena, W, H, ox, oy, pal, traco, corte=(.16, .36, .60, .82), luz=(-.45, .72, .53), prof=40, passos=44, chao=None, xadrez=0.):
    """cena(P) -> [(distância, material)]; pal: {material: 5 tons, do escuro ao claro}; ox, oy: onde fica o (0, 0) na imagem.
    chao: some abaixo desta altura.  xadrez: px de pontilhado logo acima do chão (o corpo que se desfaz na água). Devolve RGBA"""
    w, h = W * SS, H * SS; x = (np.arange(w) + .5) / SS - ox; y = oy - (np.arange(h) + .5) / SS; X, Y = np.meshgrid(x, y); X, Y = X.astype(np.float32), Y.astype(np.float32); t = np.full((h, w), prof, np.float32); vivo = np.ones((h, w), bool)
    junta = lambda P: np.min([d for d, _ in cena(P)], 0)
    for _ in range(passos):
        i = np.nonzero(vivo); 
        if not len(i[0]): break
        d = junta(np.stack([X[i], Y[i], t[i]], -1)); t[i] -= np.maximum(d, .05) * .9; vivo[i] = (d > .04) & (t[i] > -prof)
    P = np.stack([X, Y, t], -1); D = cena(P); ds = np.stack([d for d, _ in D], -1); mat = ds.argmin(-1); toca = (ds.min(-1) < .25) & (t > -prof)
    if chao is not None: toca &= Y > chao
    e = .35; g = np.stack([junta(P + V(e, 0, 0)) - junta(P - V(e, 0, 0)), junta(P + V(0, e, 0)) - junta(P - V(0, e, 0)), junta(P + V(0, 0, e)) - junta(P - V(0, 0, e))], -1); g /= np.linalg.norm(g, axis=-1, keepdims=True) + 1e-6
    L = V(*luz); L /= np.linalg.norm(L); lum = np.clip(g @ L, 0, 1) * .8 + .2 * np.clip(g[..., 1] * .5 + .5, 0, 1); br = np.clip(2 * (g @ L) * g[..., 2] - L[2], 0, 1) ** 12; lum = np.clip(lum + br * .35, 0, 1)
    B = lambda a: a.reshape(H, SS, W, SS).swapaxes(1, 2).reshape(H, W, SS * SS); cob = B(toca).sum(-1); ok = cob * 2 >= SS * SS; lu = (B(lum) * B(toca)).sum(-1) / np.maximum(cob, 1); z = np.where(B(toca), B(t), -99).max(-1)
    votos = np.stack([(B(mat) == k).__and__(B(toca)).sum(-1) for k in range(len(D))], -1).argmax(-1); tom = np.digitize(lu, corte); zz = np.where(ok, z, -99); viz = np.max([np.roll(zz, s, a) for s, a in ((1, 0), (-1, 0), (1, 1), (-1, 1))], 0); tom = np.where(ok & (viz - zz > 3.2) & (viz > -90), np.minimum(tom, 1), tom)      # sombra onde uma peça passa na frente da outra
    im = np.zeros((H, W, 4), np.uint8)
    for k, (_, m) in enumerate(D): q = ok & (votos == k); im[q, :3] = np.array(pal[m], np.uint8)[tom[q]]; im[q, 3] = 255
    if xadrez and chao is not None:
        yy, xx = np.mgrid[:H, :W]; alt = oy - yy - chao; some = ok & (alt < xadrez) & (((xx + yy) % 2 == 0) | (alt < xadrez * .35) & (xx % 2 == 0)); im[some] = 0; ok = im[..., 3] > 0
    return contorna(im, traco)
def contorna(im, traco):
    ok = im[..., 3] > 0; p = np.pad(ok, 1); borda = ~ok & (p[:-2, 1:-1] | p[2:, 1:-1] | p[1:-1, :-2] | p[1:-1, 2:]); im[borda] = (*traco, 255); return im
def folha(anims, png, js, larg=1024):
    """empacota {nome: ([(RGBA, ox, oy)], laço)} numa página: corta o vazio e guarda o recorte e a origem de cada quadro"""
    import json; from PIL import Image; pecas = []
    for n, (Q, _) in anims.items():
        for k, (im, ox, oy) in enumerate(Q): ys, xs = np.nonzero(im[..., 3]); y0, y1, x0, x1 = (ys.min(), ys.max() + 1, xs.min(), xs.max() + 1) if len(ys) else (0, 1, 0, 1); pecas.append((n, k, im[y0:y1, x0:x1], ox - x0, oy - y0))
    x = y = alt = 0; pos = {}
    for n, k, im, ox, oy in sorted(pecas, key=lambda p: -p[2].shape[0]):
        h, w = im.shape[:2]
        if x + w > larg: x, y, alt = 0, y + alt + 1, 0
        pos[n, k] = (x, y, w, h, ox, oy, im); x += w + 1; alt = max(alt, h)
    F = np.zeros((y + alt, larg, 4), np.uint8); [F.__setitem__((slice(b, b + h), slice(a, a + w)), im) for a, b, w, h, _, _, im in pos.values()]; Image.fromarray(F).save(png)
    json.dump({n: {"loop": laco, "quadros": [[int(v) for v in pos[n, k][:6]] for k in range(len(Q))]} for n, (Q, laco) in anims.items()}, open(js, "w"), separators=(",", ":")) if js else None; return F.shape
