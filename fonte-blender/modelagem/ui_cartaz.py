"""Identidade "cartaz de luta" do RUINA: logotipo, ícone, letras dos avisos, retícula e fontes. Tudo desenhado em código.
As telas usam essas peças por scripts/cartaz.gd.
uso: python ui_cartaz.py <pasta do jogo> <pasta com russo-one.ttf, jersey-10.ttf, jersey-15.ttf, jersey-25.ttf e tiny5.ttf>
(precisa de pillow, numpy, fonttools e brotli)"""
import sys, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
VERM, VESC, OSSO, TINTA = (232, 54, 43), (176, 31, 34), (246, 234, 210), (20, 16, 15)
CHARS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,-:ÁÂÃÉÊÍÓÔÕÚÇ"      # a mesma ordem de scripts/hud.gd
CEL, COLS, BASE, CAP = (44, 46), 16, 36, 26                              # célula das letras; BASE = linha de base; CAP = altura


def letras(x, y, h, w, s, g):
    """RUINA em blocos chanfrados: h altura, w largura da letra, s haste, g espaço -> polígonos cheios, furos, x final"""
    P, B = [], []; c = s * .5; m = h * .56; b = s * .68
    P.append([(x, y), (x+w-c, y), (x+w, y+c), (x+w, y+m-c), (x+w-c, y+m), (x+w+s*.10, y+h), (x+w-s*1.02, y+h), (x+w-s*1.9, y+m+b*.1), (x+s, y+m+b*.1), (x+s, y+h), (x, y+h)])
    B.append([(x+s, y+b), (x+w-s-c*.3, y+b), (x+w-s, y+b+c*.3), (x+w-s, y+m-b-c*.3), (x+w-s-c*.3, y+m-b), (x+s, y+m-b)]); x += w+g
    P.append([(x, y), (x+s, y), (x+s, y+h-b-c*.4), (x+s+c*.4, y+h-b), (x+w-s-c*.4, y+h-b), (x+w-s, y+h-b-c*.4), (x+w-s, y), (x+w, y), (x+w, y+h-c), (x+w-c, y+h), (x+c, y+h), (x, y+h-c)]); x += w+g
    P.append([(x, y), (x+s, y), (x+s, y+h), (x, y+h)]); x += s+g
    P.append([(x, y), (x+s*1.05, y), (x+w-s, y+h*.58), (x+w-s, y), (x+w, y), (x+w, y+h), (x+w-s*1.05, y+h), (x+s, y+h*.42), (x+s, y+h), (x, y+h)]); x += w+g
    a = w*1.12; t = s*.62; cx = x+a/2
    P.append([(cx-t, y), (cx+t, y), (x+a, y+h), (x+a-s*1.05, y+h), (cx, y+s*1.0), (x+s*1.05, y+h), (x, y+h)])
    P.append([(cx-a*.29, y+h*.62), (cx+a*.29, y+h*.62), (cx+a*.33, y+h*.62+b*.8), (cx-a*.33, y+h*.62+b*.8)])
    return P, B, x+a


def mascara(tam, P, B, ss=8):
    m = Image.new("L", (tam[0]*ss, tam[1]*ss), 0); d = ImageDraw.Draw(m)
    for i, p in enumerate(P + B): d.polygon([(x*ss, y*ss) for x, y in p], fill=255 if i < len(P) else 0)
    return np.array(m.resize(tam, Image.BOX)) > 127


def desloca(m, dx, dy):
    o = np.zeros_like(m); h, w = m.shape
    o[max(0, dy):h+min(0, dy), max(0, dx):w+min(0, dx)] = m[max(0, -dy):h+min(0, -dy), max(0, -dx):w+min(0, -dx)]; return o


def corta(m, y0, incl, dx, dy):
    """o golpe que parte a palavra: y0 = altura do corte na borda esquerda, incl = quanto sobe por pixel"""
    yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]; f = y0 - xx*incl
    return (m & (yy < f-1)) | desloca(m & (yy >= f+1), dx, dy)


def pinta(tam, camadas):
    a = np.zeros((tam[1], tam[0], 4), np.uint8)
    for m, cor in camadas: a[m] = (*cor, 255)
    return Image.fromarray(a)


def logo(tam, x, y, h, w, s, g, corte, incl, desl, sombra, face, fundo):
    P, B, _ = letras(x, y, h, w, s, g); m = corta(mascara(tam, P, B), corte, incl, *desl); som = np.zeros_like(m)
    for k in range(1, sombra+1): som |= desloca(m, k, k)
    return pinta(tam, [(som, fundo), (m, face)])


def main(jogo, ttf):
    ui = os.path.join(jogo, "assets/ui"); fo = os.path.join(jogo, "assets/fontes")
    # logotipo do título (tinta com sombra vermelha) e a versão pequena, osso, para fundo escuro
    logo((480, 146), 10, 6, 124, 95, 35, 6, 96, .115, (7, 3), 4, TINTA, VESC).save(f"{ui}/logo.png")
    logo((150, 42), 3, 2, 34, 28, 10, 3, 27, .115, (3, 1), 1, OSSO, TINTA).save(f"{ui}/logo_p.png")
    # ícone: o R cortado
    P, B, _ = letras(12, 9, 46, 38, 14, 0); m = corta(mascara((64, 64), P[:1], B), 45, .22, 4, 2); yy, xx = np.mgrid[:64, :64]
    fundo = np.ones((64, 64), bool); som = desloca(m, 1, 1) | desloca(m, 2, 2); ret = (np.hypot(xx % 6-2.5, yy % 6-2.5) < (yy-24)/40*3.4)
    pinta((64, 64), [(fundo, VERM), (ret, VESC), (som, VESC), (m, TINTA)]).resize((256, 256), 0).save(f"{ui}/icone.png")
    # retícula de cartaz: pontos que crescem para baixo (branca: o jogo pinta com modulate)
    yy, xx = np.mgrid[:270, :480]; v = np.clip((yy-60)/210., 0, 1); m = np.hypot(xx % 6-2.5, yy % 6-2.5) < v*4.0
    pinta((480, 270), [(m, (255, 255, 255))]).save(f"{ui}/reticula.png")
    # letras dos avisos, brancas (a cor e o corte são feitos na hora por cartaz.gd)
    p = f"{ttf}/russo-one.ttf"; x = TTFont(p); t = round(CAP*x["head"].unitsPerEm/x["OS/2"].sCapHeight); f = ImageFont.truetype(p, t*8)
    at = Image.new("RGBA", (CEL[0]*COLS, CEL[1]*-(-len(CHARS)//COLS)))
    for i, ch in enumerate(CHARS):
        g = Image.new("L", (CEL[0]*8, CEL[1]*8), 0); ImageDraw.Draw(g).text((3*8, BASE*8), ch, font=f, fill=255, anchor="ls"); m = np.array(g.resize(CEL, Image.BOX)) > 120
        at.paste(pinta(CEL, [(m, (255, 255, 255))]), (i % COLS*CEL[0], i//COLS*CEL[1]))
    at.save(f"{ui}/letras_cartaz.png")
    # fontes pixel. A Jersey 10 tem 75 unidades por pixel em 1400: com 1350 o corpo 18 cai certinho nos pixels
    for n in ("jersey-10", "jersey-15", "jersey-25", "tiny5"):
        x = TTFont(f"{ttf}/{n}.ttf")
        if n == "jersey-10": x["head"].unitsPerEm = 1350
        x.flavor = "woff2"; x.save(f"{fo}/{n}-400.woff2")


if __name__ == "__main__": main(sys.argv[1], sys.argv[2])
