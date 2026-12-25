"""Palco "O ARQUIVO DOS SEM-NOME" (A RUÍNA): um poço redondo de gavetas que sobe até sumir, cada uma com a memória de alguém e nenhuma
com nome. A janela é o círculo que não fecha, o sinal de NHEVAR. Golpe forte abre gavetas (scripts/cenario_pixel.gd, "gavetas") e o nome
de quem apanhou perde uma letra por um instante (scripts/hud.gd, "esquece"). Tudo desenhado em código (original).
Formato: scripts/cenario_pixel.gd.      uso: python gerar_arquivo.py <pasta assets/cenarios>"""
import sys
from multiprocessing import Pool
from ferramentas import *

MADEIRA = hexs("140e26 241636 3a2142 56304a 78464e 9c6250 c08658 deb074")
PAREDE = hexs("120e2a 1c1638 2a2048 3c2c56 543c62 70506a 8e6a72 b08c80")       # a parede do poço: a mesma madeira, já dentro da sombra violeta
PAPEL = hexs("5c4c6c 8c7884 b8a498 dccaae f2e6c8 fffaea")
LATAO = hexs("2c1c34 5a3a3e 8e6242 c4944e ecc878 fff0c0")
LUZ = hexs("3c5aa0 5c94d0 94d0ee ccf2fa ffffff")                               # a memória solta dentro da gaveta
VAZIO = hexs("0c0826 180e3a 2a1656 442078 6a309a 9a48b0 c874bc eeb0cc")
PEDRA = hexs("181230 281e44 40305a 5e4a72 84708a ae9ca2 d8cabe f6ecd6")
CHAO = hexs("1a1230 2a1c40 3e2a50 56405e 725a6e 90787e b09a90 cebca6")
PANO = hexs("0e0a20 1a1432 2a2248 3e3460 584c7a 786a94")
CERA = hexs("7c5c6c b89484 e4cca8 fbf0d0 fffff0")
TRACO = (14, 9, 28)
P = None; CH = -73


def poco():
    """a parede redonda vista de dentro: cada pixel acha o seu ponto no cilindro, então as fileiras fecham em perspectiva para os lados"""
    W, H = 640, 200; x, y = malha(W, H); X = x - 320; h = 262 - y; FO, h0, c = 300., 106., .80
    a = X / FO; q = 1 + a * a; t = (c + np.sqrt(c * c - q * (c * c - 1))) / q; an = np.arctan2(a * t, t - c); v = t * (h - h0) / FO; px = t / FO      # px = quanto mede 1 pixel ali
    N, AL = 66, .066; ua = an / (2 * np.pi) * N + .5; vb = v / AL + 40.3; cu, cv = np.floor(ua).astype(int), np.floor(vb).astype(int); fu, fv = ua - cu, vb - cv
    pil = np.mod(cu, 6) == 3; gal = np.mod(cv, 8) == 0; larg, alt = 2 * np.pi / N / px, AL / px                                             # tamanho da gaveta em pixels
    so = np.random.RandomState(4).rand(256, 256); s1, s2 = so[cu % 256, cv % 256], so[cv % 256, (cu * 7 + 31) % 256]
    luz = .34 + .20 * np.cos(an) - .22 * np.clip((h - 130) / 110, 0, 1) - .16 * np.clip(np.abs(an) - 1.0, 0, 1) + (fbm(x / 40, y / 40, 3, 3) - .5) * .20
    dx, dy = np.minimum(fu, 1 - fu) * larg, np.minimum(fv, 1 - fv) * alt; frente = (dx > 1.0) & (dy > 1.0)
    im = vazio(W, H); im[..., 3] = 255; g = luz + (s1 - .5) * .16; g = np.where(frente, g + (((1 - fv) * alt < 2.1) * .16 - (fv * alt < 2.0) * .10), g - .34)
    im[..., :3] = dith(g, PAREDE, .5)
    aber = frente & (s2 > .90); im[aber, :3] = PAREDE[0]; pinta(im, aber & (fv < .55), dith(luz * .9 + .1, PAREDE, .5))                                  # gavetas puxadas
    folha = aber & (fv > .5) & (fv < .5 + .28 * s1 + .1); pinta(im, folha, dith(luz + .15, PAPEL[:4], .5))
    placa = frente & ~aber & (np.abs(fu - .5) * larg < larg * .22) & (np.abs(fv - .60) * alt < 1.6); pinta(im, placa, dith(luz + .02 + (s1 - .5) * .3, hexs('3a2c50 54426a 766080 9a8494 bca6a4'), .4))
    pux = frente & ~aber & (np.abs(fu - .5) * larg < 1.1) & (np.abs(fv - .26) * alt < 1.0); pinta(im, pux, dith(luz + .10, LATAO[:5], .4))
    p = (fu - .5) * 2; pinta(im, pil, dith(luz + .10 - p * .16 - (np.abs(p) > .72) * .22 - (np.abs(np.abs(p) - .32) < .09) * .16, PAREDE, .5))
    pinta(im, gal, dith(luz + .18 - (fv < .34) * .42 + (fv > .80) * .14, PAREDE, .5)); viv = gal & (fv > .34) & (fv < .66) & (np.mod(an * 60, 1) < .5); pinta(im, viv, dith(luz + .12, LATAO[:5], .5))
    # velas nas galerias, com o clarão em volta
    k = np.zeros((H, W)); r = np.random.RandomState(9); velas = []
    for linha_ in (40, 48):
        for i in range(-13, 14, 2):
            an0 = (i * 3 + 1.5) / N * 2 * np.pi * .84; vv = (linha_ + 1 - 40.3) * AL; zz = c + np.cos(an0); xx = np.sin(an0)
            if zz < .3: continue
            sx, sh = 320 + xx / zz * FO, 262 - (h0 + vv * FO / zz)
            if not (4 < sx < W - 4 and 3 < sh < H) or np.hypot(sx - 320, sh - 140) < 66: continue
            k = np.maximum(k, np.clip(1 - np.hypot(x - sx, (y - sh) * 1.1) / 25, 0, 1) ** 1.5); velas.append((int(sx), int(sh)))
    q = k * .80 > bayer(H, W); im[q, :3] = np.minimum(255, im[q, :3].astype(int) * 1.12 + (34, 16, 0)).astype(np.uint8); q = k * .55 > np.roll(bayer(H, W), 2, 1); im[q, :3] = np.minimum(255, im[q, :3].astype(int) + (30, 16, 2)).astype(np.uint8)
    for a_, b_ in velas:
        im[b_ - 4:b_ + 1, a_:a_ + 2, :3] = CERA[2]; im[b_ - 7:b_ - 4, a_:a_ + 2, :3] = LATAO[5]; im[b_ - 8, a_, :3] = (255, 200, 110)
    # a janela: o anel que não fecha, com o vazio atrás
    cx, cy = 320., 262. - 124; d = np.hypot(X, y - cy); ang = np.arctan2(cy - y, X); vao = np.abs(np.angle(np.exp(1j * (ang - .95)))) < .30 + .05 * np.sin(d * .9); torto = d + 1.6 * np.sin(ang * 9) * 0
    ceu = d < 47; cv_ = .30 + .42 * fbm(x / 34, y / 22, 31, 4) + .34 * np.clip(1 - np.hypot(X + 10, (y - cy - 18) * 1.5) / 60, 0, 1); pinta(im, ceu, dith((cv_ - .22) * 1.25, VAZIO, .8))
    for i in range(46):
        a_, b_ = r.uniform(-44, 44), r.uniform(-44, 44)
        if np.hypot(a_, b_) < 44: im[int(cy + b_), int(cx + a_), :3] = (255, 240, 250) if i % 3 == 0 else VAZIO[6]
    # pedaços da cidade boiando no vazio, contra a luz
    for i, (ox, oy, la) in enumerate(((-21, 14, 13), (20, 24, 9), (9, -14, 6), (-30, -15, 4), (31, 0, 4))):
        u, w_ = x - cx - ox, y - cy - oy; m = (np.abs(u) < la) & (np.abs(w_) < 1.6)      # a laje, com torres em cima e raízes de pedra embaixo
        rr = np.random.RandomState(40 + i)
        for k in range(max(2, la // 2)):
            c_, l_, a_ = rr.uniform(-la * .8, la * .8), rr.uniform(.9, 1.9), rr.uniform(.5, 1.7) * la * .8; m |= (np.abs(u - c_) < l_ * np.where(-w_ > a_ - 3, np.clip((a_ + w_) / 3, 0, 1), 1)) & (w_ < 0) & (-w_ < a_)
            c_, a_ = rr.uniform(-la * .7, la * .7), rr.uniform(.3, .9) * la; m |= (np.abs(u - c_) < 2.2 * np.clip(1 - w_ / a_, 0, 1)) & (w_ > 0)
        m &= ceu; pinta(im, m, VAZIO[1]); pinta(im, m & ~np.roll(m, 1, 1), VAZIO[4]); jan = m & (w_ < -2) & (ruido(x * .9, y * .9, 77 + i) > .80); pinta(im, jan, LATAO[4])
    an_ = (d >= 47) & (d < 59) & ~vao; bis = (d - 47) / 12; pinta(im, an_, dith(.52 + .26 * np.sin(ang + .5) * np.where(bis < .3, -1, 1) - (np.abs(bis - .30) < .05) * .3 - (np.abs(bis - .82) < .05) * .25 + (fbm(x / 5, y / 5, 61, 2) - .5) * .3, PEDRA, .5))
    marca = an_ & (np.abs(bis - .56) < .15) & (np.mod(ang * 24 / (2 * np.pi) * 2, 2) < .9); pinta(im, marca, dith(.72 - .1 * np.sin(ang), LATAO, .4)); pinta(im, (np.abs(d - 59.5) < .8) & ~vao | (np.abs(d - 46.6) < .7) & ~vao, np.array(TRACO, np.uint8))
    rompe = vao & (d >= 46) & (d < 60 + 5 * ruido(ang * 14, d * 0, 71)); pinta(im, rompe, dith((cv_ - .22) * 1.1, VAZIO, .8))      # o vão: a parede também falta ali
    for da, rr, tam in ((-.12, 52, 3.4), (.10, 57, 2.6), (.02, 63, 2.0), (-.02, 47, 1.8)):      # pedras do anel que nunca chegaram
        a_, b_ = cx + np.cos(.95 + da) * rr, cy - np.sin(.95 + da) * rr; m = np.abs(x - a_) + np.abs(y - b_) * .8 < tam; pinta(im, m, PEDRA[5]); pinta(im, m & (y > b_), PEDRA[3])
    P.camada("poco", im, -320, -262, .14, .35, -100); P.l["janela"] = [0, -124]


def armario(par):
    """armário de gavetas em 3D. ab: {(coluna, fileira): quanto a gaveta saiu}; vivas: as que brilham"""
    nc, nl, giro_, tomba, ab, vivas, W, H, ox, oy, sd = par; cw, ch = 18., 12.; LX, LY = nc * cw / 2, nl * ch; D = 20.
    A = np.zeros((nc, nl)); B = np.zeros((nc, nl), bool)
    for (i, j), o in ab.items(): A[i, j] = o
    for (i, j) in vivas: B[i, j] = A[i, j] > 1

    def cena(Q):
        p = F.gira(Q, 0, 19); p = F.gira(p, 1, giro_); p = F.gira(p, 2, tomba); x, y, z = p[..., 0], p[..., 1], p[..., 2]
        cx = lambda u, v, w, a, b, c: (lambda q: np.linalg.norm(np.maximum(q, 0), axis=-1) + np.minimum(q.max(-1), 0))(np.stack([np.abs(u) - a, np.abs(v) - b, np.abs(w) - c], -1))
        corpo = cx(x, y - LY / 2, z + D, LX + 2.5, LY / 2 + 1, D - .2); topo = cx(x, y - LY - 2.5, z + D - 1.5, LX + 5, 1.8, D + 1.5); pe = cx(x, y + 2, z + D - 1, LX + 4.5, 2.6, D + 1.2); corpo = np.minimum(np.minimum(corpo, topo), pe)
        fr = pl = pu = pa = lu = np.full(x.shape, 60., np.float32); i = np.clip(np.floor((x + LX) / cw).astype(int), 0, nc - 1); j0 = np.floor(y / ch).astype(int)
        for dj in (0, -1):
            j = np.clip(j0 + dj, 0, nl - 1); o = A[i, j]; u = x + LX - (i + .5) * cw; v = y - (j + .5) * ch; w = z - o
            fr = np.minimum(fr, cx(u, v, w - .4, cw / 2 - 1.1, ch / 2 - .9, 1.0)); fr = np.minimum(fr, np.where(o > .5, cx(u, v + 1.2, z - o / 2, cw / 2 - 2.2, ch / 2 - 2.4, o / 2), 60))
            pl = np.minimum(pl, cx(u, v - 1.6, w - 1.5, cw / 2 - 5.0, 1.7, .35)); pu = np.minimum(pu, np.hypot(np.hypot(u, v + 2.4), w - 2.0) - 1.25)
            f = np.where(o > 2, cx(u, v - 1.4 + .35 * np.sin(z * 2.2), z - o / 2 + .3, cw / 2 - 3.2, ch / 2 - 2.3, o / 2 - 1.0), 60); viva = B[i, j]; pa = np.minimum(pa, np.where(viva, 60, f)); lu = np.minimum(lu, np.where(viva, f - .4, 60))
        return [(corpo, "corpo"), (fr, "frente"), (pl, "placa"), (pu, "puxador"), (pa, "folha"), (lu, "luz")]
    return volume(cena, W, H, ox, oy, {"corpo": (MADEIRA[:7], .72, .04, .20), "frente": (MADEIRA, .80, .10, .26), "placa": (hexs("4a3448 6a4e5c 8e7070 b09486 ccb49a"), .62, .14, .10), "puxador": (LATAO, .9, .12, 0), "folha": (PAPEL, .6, .30, .1), "luz": (LUZ, .4, .62, 0)}, luz=(.10, .62, .78), prof=120, passos=90, traco=TRACO, sd=sd)


# x do pé, colunas, fileiras, giro, tombo, gavetas já puxadas, gavetas que abrem no golpe, semente
ARM = [(-196, 5, 11, 30, 0, {(1, 8): 9, (3, 3): 13, (4, 6): 5}, [(0, 5), (2, 9), (3, 6), (2, 2), (4, 8)], 3),
       (212, 5, 10, -30, 2.5, {(2, 7): 12, (0, 4): 7, (4, 2): 10}, [(1, 5), (3, 8), (2, 3), (0, 7), (4, 5)], 7),
       (132, 4, 4, -20, -9, {(1, 2): 14, (3, 0): 6}, [(0, 1), (2, 3), (3, 2)], 12),
       (-352, 5, 13, 24, -1.5, {(3, 10): 8, (1, 5): 12}, [(4, 7), (2, 3), (3, 5)], 17),
       (356, 5, 12, -24, 0, {(1, 9): 11, (3, 4): 9}, [(0, 6), (2, 8), (1, 2)], 23)]
AW, AH = 168, 204


def folhas_caidas(im, X, Y, r, n, x0, x1, yb):
    """pilha de folhas em branco, um pouco desencontradas"""
    for k in range(n):
        d = r.uniform(-2, 2); m = (X > x0 + d) & (X < x1 + d) & (Y <= yb - k * 2) & (Y > yb - k * 2 - 2); pinta(im, m, dith(.52 + .4 * (X - x0) / (x1 - x0) * .6 + (r.rand() - .5) * .3 + X * 0, PAPEL, .3)); pinta(im, m & (Y > yb - k * 2 - 1), PAPEL[1])


def perto(renders):
    W, H = 800, 212; T = Tela(W, H, -400, CH + 8 - 212, 60); X, Y = T.X, T.Y; im = T.im; P.l["gavetas"] = []
    ordem = [3, 4, 0, 1, 2]
    for n in ordem:
        base, meio_, cheio = renders[n]; x0 = ARM[n][0]; ox, oy = AW // 2, AH - 12; T.cola(base, x0, CH + 2, ox, oy)
        for k, (cel, _) in enumerate(zip(ARM[n][6], range(9))):
            qs = [base, meio_[k], cheio[k]]; dif = np.any(cheio[k] != base, -1) | np.any(meio_[k] != base, -1); lin, col = np.nonzero(dif)
            if not len(lin): continue
            a, b, c, d = lin.min(), lin.max() + 1, col.min(), col.max() + 1; corte = []
            for q in qs[1:]: q = q[a:b, c:d].copy(); q[~dif[a:b, c:d]] = 0; corte.append(q)
            nome = f"gaveta_{n}{k}.png"; P.tex(nome, np.concatenate(corte, 1)); P.l["gavetas"].append(dict(tex=nome, pos=[int(x0 - ox + c), int(CH + 2 - oy + a)], f=.5, z=-59, centro=[int((d - c) // 2), int((b - a) // 2)]))
    r = np.random.RandomState(8)
    for x0, la, n in ((-262, 26, 7), (-128, 22, 5), (-108, 24, 3), (14, 24, 3), (170, 22, 9), (286, 28, 12), (-296, 22, 4), (268, 20, 5)): folhas_caidas(im, X, Y, r, n, x0, x0 + la, CH + 3)
    velas = []
    for x0, alt, la in ((-146, 13, 3.4), (-138, 8, 3), (-152, 6, 3.2), (84, 11, 3.2), (92, 6, 2.8), (276, 14, 3.4), (268, 24, 3), (-284, 12, 3.2), (-276, 7, 3), (180, 25, 3)):      # velas derretidas em grupo
        b = CH + 3 - (18 if x0 == 180 else (10 if x0 == 268 else 0)); alt_ = alt - (18 if x0 == 180 else (10 if x0 == 268 else 0)); hh = b - Y; esc = 2.4 * np.exp(-np.clip(hh, 0, 99) / 2.2) + .5 * np.sin(Y * 1.3 + x0); m = (np.abs(X - x0) < la + esc - .6) & (hh > 0) & (hh < alt_); pinta(im, m, dith(.86 - (alt_ - hh) * 0 - (X - x0) / 14 - (hh < 3) * .12, CERA, .4)); velas.append((x0, int(b - alt_)))
    for i in range(30):      # folhas soltas no pé de tudo
        a, la = r.uniform(-396, 396), r.uniform(6, 13); t = r.uniform(-.35, .35); m = (np.abs(X - a) < la) & (np.abs(CH + 5 - Y + t * (X - a) * .4) < 1.3); pinta(im, m, dith(.62 + t + X * 0, PAPEL, .4))
    im2 = F.contorna(im, TRACO); P.camada("perto", im2, -400, CH + 8 - 212, .5, 1., -60)
    qs = []
    for n in range(6):      # chama: gota que balança
        q = vazio(9, 13); x, y = malha(9, 13); f = 2 * np.pi * n / 6; hh = 12 - y; c = 4.5 + .9 * np.sin(f) * (hh / 10) ** 1.6; al = 9 + .9 * np.sin(2 * f + 1); w = 2.5 * np.sqrt(np.clip(hh / 3, 0, 1)) * np.clip(1 - hh / al, 0, 1) ** .7
        for k, cor in ((1.0, (226, 104, 48)), (.72, (255, 184, 82)), (.42, (255, 246, 196))): pinta(q, (np.abs(x - c) < w * k + .1) & (hh > 0) & (hh < al * (.35 + .65 * k)), np.array(cor, np.uint8))
        qs.append(q)
    P.anim("chama", qs, 9, [(a - 4, b - 13, i * 1.7) for i, (a, b) in enumerate(velas)], .5, 1., -58)
    P.l["animados"].append(dict(tex="chama.png", quadros=6, fps=9, pos=[73, -130], f=.32, fy=.68, z=-85, fase=2))      # a vela do guardião
    P.pulso("clarao", halo(74, (92, 50, 20), 1.6, 6), [(a - 37, b - 44) for a, b in velas if a in (-146, 84, 276, -284)], .5, 1., -57, .55, .9, 2.6)
    pts = [(a, b - 6) for a, b in velas] + [(int(a) - 400, int(b) + CH + 8 - 212) for b, a in zip(*np.nonzero((im2[..., :3].astype(int).sum(-1) > 640) & (im2[..., 3] > 0) & (Y < -110)))][::97]; P.l["brilhos"] = [list(map(int, p)) for p in pts[:18]]


def guardiao(costas):
    """um Sem-Nome: capa aberta em pontas, gola larga, o círculo que não fecha atrás da cabeça e, onde haveria rosto, nada.
    De frente, curvado sobre a vela; de costas, debruçado numa gaveta da parede"""
    def cena(Q):
        p = F.gira(Q, 2, 13 if costas else -5); p = F.gira(p, 1, 196 if costas else 26); x, y, z = p[..., 0], p[..., 1], p[..., 2]; an = np.arctan2(z, x); k = np.clip(1 - y / 42, 0, 1)
        rr = np.hypot(x / (1 + .28 * k), z); capa = np.maximum((rr - (5.6 + 13.5 * k ** 1.25 + (1.1 * np.sin(an * 8 + .6) + .8 * np.sin(an * 13)) * k)) * .72, y - 42); barra = 3.2 + 3.0 * np.sin(an * 5 + 1) + 1.8 * np.sin(an * 11); capa = np.maximum(capa, barra - y)
        murca = np.maximum((np.hypot(x / 1.35, z) - (3.4 + (46 - y) * 1.0)) * .6, np.maximum(y - 46, 34 + 1.6 * np.sin(an * 6) - y))      # a gola em pontas, larga nos ombros
        cab = ovo(p, (0, 51, 1.5), (5.4, 6.4, 5.6)); cap = funde(cab, ovo(p, (0, 47, -1), (6.4, 4, 5.4)), 2.5); cap = np.maximum(cap, -ovo(p, (0, 49.4, 6.0), (3.3, 4.4, 4.2)))
        br = fundir([capsula(p, (9, 40, 2), (10, 33, 8), 2.6, 2.4), capsula(p, (10, 33, 8), (3, 36, 14), 2.4, 3.0), capsula(p, (-9, 40, 2), (-10, 33, 7), 2.6, 2.4), capsula(p, (-10, 33, 7), (-1, 34, 13), 2.4, 2.8)], 1.5)
        manto = funde(capa, br, 1.4); aa = np.arctan2(y - 51, x); halo_ = np.maximum(np.maximum(np.abs(np.hypot(x, y - 51) - 11.5) - 1.1, np.abs(z + (-5.5 if costas else 4.5)) - .8), np.where(np.abs(np.angle(np.exp(1j * (aa - (2.85 if costas else .45))))) < .42, 3., -9.))
        maos = np.minimum(bola(p, (2.4, 36.6, 15), 1.8), bola(p, (-.6, 35, 14.6), 1.7)); vela = capsula(p, (1, 37, 16), (1, 44, 16), 1.4)
        return [(manto, "manto"), (cap, "capuz"), (murca, "gola"), (halo_, "aro"), (ovo(p, (0, 49.4, 3.4), (3.7, 4.6, 3.2)), "nada"), (maos, "mao"), (vela, "vela")]
    return volume(cena, 72, 80, 32, 74, {"manto": (PANO, .92, .02, .16), "capuz": (PANO, .80, .26, .12), "gola": (hexs("24142e 3c1f3e 5a2f4c 7c465a 9c6468"), .85, .06, .14), "aro": (LATAO, .8, .2, 0), "nada": (PANO[:1], 0, 0, 0), "mao": (PEDRA, .7, .1, 0), "vela": (CERA, .6, .4, 0)}, luz=(.35, .5, .78), prof=60, passos=80, traco=TRACO, sd=4)


def meio():
    """escada de correr com um Sem-Nome guardando uma folha, outro com a vela, e gavetas soltas no ar"""
    W, H = 720, 190; T = Tela(W, H, -360, -70 - 190, 90); X, Y = T.X, T.Y; im = T.im; b = -74
    for s in (-1, 1): d, l = segmento(X, Y, (-92 + s * 7, b), (-70 + s * 6, b - 142), 1.7, 1.5); pinta(im, d < 1, dith(.62 - l * .3 + T.gr, MADEIRA, .5))
    for k in range(17): y0 = b - 6 - k * 8; c = -92 + 22 * (b - y0) / 142; m = (np.abs(X - c) < 6.6) & (np.abs(Y - y0) < 1.1); pinta(im, m, dith(.52 + T.gr, MADEIRA, .5))
    m = np.abs(Y - (b - 143)) < 1.4; pinta(im, m, dith(.40 + (b - 143 - Y) * .16 + T.gr, LATAO, .5))      # o trilho
    T.cola(guardiao(True), -82, b - 44, 32, 74); T.cola(guardiao(False), 66, b + 2, 32, 74)
    im2 = F.contorna(im, TRACO); nevoa(im2, .20, PAREDE[2]); P.camada("meio", im2, -360, -260, .32, .68, -86)
    r = np.random.RandomState(3); qs = []
    for v in range(4):      # gavetas soltas, uma por variação (as quatro do fragmentos.png)
        g = 18 + 17 * v; q = volume(lambda Q, g=g, v=v: (lambda p: [(np.maximum(caixa(p, (0, 0, 0), EX, EY, EZ, (8, 4.6, 6), .4), -caixa(p, (0, 2.2, -.6), EX, EY, EZ, (6.6, 4.6, 4.6), .2)), "m"), (caixa(p, (0, .8, 6.2), EX, EY, EZ, (3.6, 1.5, .5), .1), "p"), (caixa(p, (0, 1.2 + v * .3, -.6), EX, EY, EZ, (5.4, 2.6, 4.2), .1), "f")])(F.gira(F.gira(F.gira(Q, 2, (-14, 20, -26, 9)[v]), 0, 24), 1, (28, -34, 16, -20)[v])), 30, 26, 15, 13, {"m": (MADEIRA, .8, .12, .2), "p": (PAPEL, .6, .3, 0), "f": (PAPEL, .6, .3, .1)}, luz=(-.1, .7, .7), prof=30, traco=TRACO, sd=v); qs.append(q)
    P.tex("fragmentos.png", np.concatenate(qs, 1)); P.l["fragmentos"] = [dict(var=v, pos=[a, c], fase=f) for v, a, c, f in ((0, -128, -128, 0), (1, 92, -190, 2.1), (2, -60, -196, 4.0), (3, 142, -156, 1.2), (1, -276, -196, 3.1), (2, 290, -210, .6))]


def chao():
    """lajes com placa de nome em branco, em volta do círculo que não fecha"""
    X, Z = chao3d(); w, h = 1520, 116; f = ((-76 + np.arange(h) + .5 + 152) / 152)[:, None]; ZC = 150.; nuv = fbm(X / 150, Z / 110, 9, 4); LA, LZ = 118., 66.; lin = np.floor(Z / LZ); u = X / LA + .5 * np.mod(lin, 2); col = np.floor(u); fx, fz = (u - col) * LA, (Z / LZ - lin) * LZ
    so = np.random.RandomState(6).rand(64, 64); s = so[lin.astype(int) % 64, col.astype(int) % 64]; pu, pz = 1.0 / np.maximum(f, .5), 1.0 / np.maximum(f, .5) ** 2 * 4.6      # quanto 1 pixel cobre no piso
    dx, dz = np.minimum(fx, LA - fx), np.minimum(fz, LZ - fz); junta = (dx < pu * .8) | (dz < pz * .55)
    v0 = .38 + (nuv - .5) * .44 + (1 - f) * .10 + .16 * np.exp(-(X / 330) ** 2) + (fbm(X / 9, Z / 14, 12, 2) - .5) * .10; v = v0 + (s - .5) * .18; im = vazio(w, h); im[..., 3] = 255; im[..., :3] = dith(v, CHAO, .7)
    pinta(im, (dz < pz * 1.4) & (fz > LZ / 2) & ~junta, dith(v + .12, CHAO, .5)); pinta(im, junta, CHAO[0])
    a, b = np.abs(fx - LA / 2), np.abs(fz - LZ / 2); placa = (a < 27) & (b < 11) & (s > .30); R = np.hypot(X, Z - ZC) / 150; livre = R > 1.14
    pinta(im, placa & livre, dith(v + .16, hexs("3a284c 543c5c 705466 8e7078 ae9490"), .5)); pinta(im, placa & livre & ((a > 27 - pu * 1.1) | (b > 11 - pz * .6)), CHAO[1])      # em branco: é essa a ideia
    rac = np.abs(fbm(X / 70, Z / 60, 14, 3) - .5) < .006 / np.maximum(f, .5); pinta(im, rac & (nuv > .5), CHAO[1])
    an = np.arctan2(Z - ZC, X); vao = np.abs(np.angle(np.exp(1j * (an + .85)))) < .30; e = .024 / np.sqrt(np.maximum(f, .5)); disco = R < 1.12; pinta(im, disco, dith(v0 - .10 + (np.mod(an * 24 / (2 * np.pi), 1) < .5) * .05 * (R > .5), CHAO, .6)); pinta(im, np.abs(R - 1.12) < e * .8, CHAO[0])
    aro_ = ((np.abs(R - .98) < e * 1.6) | (np.abs(R - .80) < e)) & ~vao; tr = (R > .84) & (R < .94) & (np.mod(an * 40 / (2 * np.pi), 1) < .32) & ~vao & (so[(an * 40 / (2 * np.pi)).astype(int) % 64, 3] > .25); den = (np.abs(R - .44) < e * 1.2) & (np.abs(np.angle(np.exp(1j * (an - 2.2)))) > .5)
    sinal = (aro_ | tr | den) & (fbm(X / 20, Z / 20, 25, 2) > .24); pinta(im, sinal, dith(v0 + .20, LATAO, .4)); qs = []
    for a_, c_, t, tam in [(float(r_[0]), float(r_[1]), float(r_[2]), float(r_[3])) for r_ in np.random.RandomState(11).uniform((-900, -130, 0, 13), (900, 460, 3.1, 19), (34, 4))]:      # folhas em branco no chão
        if abs(a_) < 120 and 60 < c_ < 250: continue
        p, q = (X - a_) * np.cos(t) + (Z - c_) * np.sin(t), -(X - a_) * np.sin(t) + (Z - c_) * np.cos(t); m = (np.abs(p) < tam) & (np.abs(q) < tam * .72); pinta(im, np.roll(m, 1, 0) & ~m, CHAO[0]); pinta(im, m, dith(.66 + p / 90 + (nuv - .5) * .4, PAPEL[:5], .5))
    for n in range(4):      # 0 apagado; 1 a 3: a luz corre pelo círculo e para no vão
        q = im.copy()
        if n:
            k = n / 3; anda = np.mod(an + .85 + np.pi, 2 * np.pi) - np.pi; q_ = sinal; pinta(q, q_, LUZ[min(4, n + 1)]); ha = (np.minimum(np.abs(R - .98), np.abs(R - .44)) < .05 + .07 * k) & ~sinal & ~vao & (.30 + .35 * k > bayer(h, w)); q[ha, :3] = np.minimum(255, q[ha, :3].astype(int) + (10, 34, 52))
            pl = placa & livre & (s > .62) & (np.hypot(X / 700, (Z - 120) / 500) < .5 + .5 * k); q[pl, :3] = np.minimum(255, q[pl, :3].astype(int) + (int(6 * n), int(22 * n), int(32 * n)))
        qs.append(q)
    P.chao(qs)


def trabalhos():
    L = []
    for (x0, nc, nl, g, tb, puxa, vivas, sd) in ARM:
        par = lambda extra, v: (nc, nl, g, tb, {**puxa, **extra}, v, AW, AH, AW // 2, AH - 12, sd); L.append(par({}, []))
        for c in vivas: L += [par({c: 8}, [c]), par({c: 18}, [c])]
    return L


if __name__ == "__main__":
    P = Palco(sys.argv[1], "arquivo", "O ARQUIVO DOS SEM-NOME", 25, [28, 20, 54], [244, 228, 255])
    with Pool(4) as pool: R_ = pool.map(armario, trabalhos(), chunksize=1)
    renders, i = [], 0
    for a in ARM: n = len(a[6]); renders.append((R_[i], R_[i + 1:i + 1 + 2 * n:2], R_[i + 2:i + 2 + 2 * n:2])); i += 1 + 2 * n
    poco(); meio(); perto(renders); chao()
    P.pulso("janela", halo(190, (40, 20, 62), 1.5, 6), [(-95, -124 - 95)], .14, .35, -99, .35, .8, 6.0); P.pulso("clarao_gaveta", halo(44, (60, 110, 150), 1.4, 6), [], .5, 1., -57, 0, 1, 1)
    P.l["esquece"] = True; P.l["vitrine"] = -20; P.l["vagalumes"] = [{"area": [-300, -190, 600, 90], "qtd": 8, "f": .5, "fy": 1.0, "z": -57}]
    miudos(P, [(255, 255, 255), (170, 214, 240), (96, 120, 190), (52, 44, 110)], [(255, 255, 255), (255, 224, 160)]); P.fim()
