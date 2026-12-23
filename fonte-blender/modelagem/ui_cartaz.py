"""Identidade do RUINA: a força de um cartaz de luta (letra pesada, corte na diagonal, cor chapada) com o pôr do sol, a noite
e as ruínas do Santuário. Gera logotipo, ícone, céus, ruínas em silhueta, letras dos avisos e fontes. Tudo desenhado em código.
As telas usam essas peças por scripts/cartaz.gd.
uso: python ui_cartaz.py <pasta do jogo> <pasta com russo-one.ttf, jersey-10.ttf, jersey-15.ttf, jersey-25.ttf e tiny5.ttf>
(precisa de pillow, numpy, fonttools e brotli)"""
import sys, os, io, struct
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
OSSO, TINTA, LUZ = (246, 234, 210), (21, 10, 36), (255, 243, 210)
TARDE = ["592e73", "803c7e", "ba5a8b", "d8697e", "e88a70", "f2ab72", "ffd08a"]       # céu do pôr do sol, do alto ao horizonte
NOITE = ["180e2c", "261546", "3a2068", "512e8c", "6f45b0", "9668d0"]                 # céu do outro lado, já de noite
hexa = lambda c: tuple(int(c[i:i+2], 16) for i in (0, 2, 4))
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16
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


def degraus(tam, ini, fim, n):
    """0..n-1 em faixas onduladas que se misturam em pontilhado, como o céu do Santuário"""
    yy, xx = np.mgrid[:tam[1], :tam[0]]; y = yy + 4*np.sin(xx/75.)
    return np.clip(np.round((y-ini)/(fim-ini)*(n-1) + (BAYER[yy % 4, xx % 4]-.47)*.45), 0, n-1).astype(int)


def ceu(tam, cores, ini, fim):
    return Image.fromarray(np.array([hexa(c) for c in cores], np.uint8)[degraus(tam, ini, fim, len(cores))])


def logo(tam, y, h, w, s, g, desl, face):
    """RUINA centrado, partido pelo golpe; devolve a imagem e a linha do corte (altura em x = 0)"""
    _, _, fim = letras(0, 0, h, w, s, g); x0 = (tam[0]-fim)/2 - desl[0]/2; P, B, _ = letras(x0, y, h, w, s, g)
    y0 = y + h*.80 + x0*INCL
    print("logo", tam, "corte em x=0:", round(y0, 1), "| palavra de", round(x0), "a", round(x0+fim+desl[0]))
    return pinta(tam, [(corta(mascara(tam, P, B), y0, INCL, *desl), face)])


def icone_exe(arte, destino):
    """icone.ico do Ruina.exe a partir da arte de 64x64. Um desenho por tamanho: os grandes repetem o pixel, os pequenos tiram a média
    (deixar o Windows encolher o de 256 borra). O de 256 vai em PNG e o resto em BMP, que qualquer Windows lê"""
    ent, dados = b"", b""; tams = (16, 24, 32, 48, 64, 128, 256)
    for n in tams:
        im = arte.convert("RGBA").resize((n, n), Image.BOX if n < 64 else Image.NEAREST)
        if n == 256: b = io.BytesIO(); im.save(b, "PNG", optimize=True); d = b.getvalue()
        else:      # cabeçalho (altura em dobro: imagem + máscara), pixels BGRA de baixo para cima e a máscara, zerada porque o ícone é todo opaco
            d = struct.pack("<3I2H6I", 40, n, n*2, 1, 32, 0, 0, 0, 0, 0, 0) + np.array(im)[::-1, :, [2, 1, 0, 3]].tobytes() + bytes(-(-n//32)*4*n)
        ent += struct.pack("<4B2H2I", n % 256, n % 256, 0, 0, 1, 32, len(d), 6 + 16*len(tams) + len(dados)); dados += d
    with open(destino, "wb") as f: f.write(struct.pack("<3H", 0, 1, len(tams)) + ent + dados)


INCL = .115     # quanto o corte sobe por pixel; scripts/titulo.gd usa a mesma conta


def main(jogo, ttf):
    ui = os.path.join(jogo, "assets/ui"); fo = os.path.join(jogo, "assets/fontes")
    # logotipo do título (escuro, para o céu claro). O risco de luz é do código do jogo
    logo((480, 100), 6, 78, 62, 22, 6, (5, 4), TINTA).save(f"{ui}/logo.png")
    # os dois céus (título e metades da escolha) e as ruínas do Santuário só em silhueta
    ceu((480, 270), TARDE, -10, 190).save(f"{ui}/ceu_tarde.png"); ceu((480, 270), NOITE, 0, 170).save(f"{ui}/ceu_noite.png")
    r = np.array(Image.open(os.path.join(jogo, "assets/cenario_pixel/ruinas.png")).convert("RGBA")); m = r[..., 3] > 127
    pinta((r.shape[1], r.shape[0]), [(m, (255, 255, 255))]).save(f"{ui}/ruinas_silhueta.png")
    # ícone: o R cortado contra o pôr do sol, com a luz na fresta
    P, B, _ = letras(12, 9, 46, 38, 14, 0); m = corta(mascara((64, 64), P[:1], B), 45, .22, 4, 3); yy, xx = np.mgrid[:64, :64]
    f = 45 - xx*.22; a = np.array(ceu((64, 64), TARDE, -4, 66)); a[m] = TINTA; a[(np.abs(yy-f-1.2) < .8) & ~m & (xx > 7) & (xx < 58)] = LUZ
    Image.fromarray(a).resize((256, 256), 0).save(f"{ui}/icone.png"); icone_exe(Image.fromarray(a), f"{ui}/icone.ico")
    # degraus de céu em branco transparente: escurecem uma cor chapada de cima para baixo (o jogo pinta com modulate)
    d = degraus((480, 270), 30, 205, 6); a = np.full((270, 480, 4), 255, np.uint8); a[..., 3] = (d*255//5); Image.fromarray(a).save(f"{ui}/reticula.png")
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
