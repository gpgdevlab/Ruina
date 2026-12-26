"""Os sons de cada lutador: golpe da arma (fraco e forte), corte no ar, voz e a assinatura (o que toca ao escolhê-lo).
A voz de quem é gente está em vozes.py (gravações de pessoas). Aqui ficam os outros: o Grael é sino, o Quillon é relógio, o Varko
rosna, o Hexagor é um robô de seis feras. O Limiar é mudo."""
from icones import *

def nota(r, *n, instr=9, d=0.5, v=90): return norma(toca([(0, k, d * .8, v) for k in n], instr, d=d))
def neve(r, d): return norma(banda(ruido(d, r), 3500, 11000) * curva(d, (0, 0), (d * .2, 1), (d, 0)) ** 2)      # ar gelado, liso: frio sem estalo
def R(n, s=0.0, **k): return norma(no_ataque(grav("real:coisas/" + n, s, **k)))                                   # gravação de uma coisa de verdade
def cristal(r, *n, d=0.9): return norma(toca([(i * .02, k, d * .8, 95) for i, k in enumerate(n)], 98, d=d))

def trinca_sal(r, d=.26): return soma((gelo(r, d, .9), .6), (areia(r, d, d * .3, d * .22, 5400), .6))      # crosta de sal que racha

# ---------------------------------------------------------------- o golpe da arma: camadas somadas ao soco. (peso, brilho) do soco e o que vai por cima
def _golpe(id, forte):
    def f(r):
        F = forte; p, b, vol, cam = GOLPE[id](r, F); x = soma((soco(r, p, b), vol), *cam); return bordas(x, .0004, .04)
    return f
GOLPE = {
    "ysolde": lambda r, F: (.65, .8, .95, [(lamina(r, .7, 2500, .6), .5), (metal(r, 470, .5), .3), (cristal(r, 74, 81, 86), .22)]) if F else (.2, .7, .85, [(lamina(r, .35, 3000, .28, .5), .5), (nota(r, 86, d=.35), .14)]),
    "morrowen": lambda r, F: (.7, .5, .55, [(madeira(r, 300, 1), 1.1), (folhas(r, .5), .2, .05)]) if F else (.25, .4, .5, [(madeira(r, 350, .15), 1.0), (folhas(r, .25), .2)]),
    "calyx": lambda r, F: (.5, .6, .9, [(vidro(r, .6, .7), .6), (bolhas(r, .5), .22, .05)]) if F else (.15, .6, .8, [(tilinta(r, .3, 1900), .42), (vidro(r, .25, .25), .28)]),
    "grael": lambda r, F: (.85, .6, .85, [(sino(r, 50, 1.5), .6), (metal(r, 294, .6), .3)]) if F else (.4, .5, .8, [(metal(r, 392, .35), .5), (nota(r, 62, instr=14, d=.5), .3)]),
    "vespera": lambda r, F: (.55, .6, .9, [(sombra(r, .5, .15, 420), .45), (pingos(r, .6, 22, 3000, 7000, .05, .2), .2), (baque(r, 90, 34, .4, .5), .4)]) if F else (.15, .6, .8, [(vento(r, .16, 900, 3200, 1200, meio=.2), .35), (pingos(r, .3, 10, 3500, 8000, .03, .1), .2)]),
    "ogrum": lambda r, F: (.95, .5, .6, [(pedra(r, .9, .9), 1.0), (metal(r, 330, .7), .3)]) if F else (.5, .4, .5, [(pedra(r, .35, .4, .5), .9)]),
    "crysse": lambda r, F: (.5, .7, .85, [(lamina(r, .6, 3000, .5), .45), (neve(r, .55), .4), (nota(r, 81, 88, instr=8, d=.8, v=76), .16)]) if F else (.15, .5, .8, [(lamina(r, .3, 3800, .22), .35), (neve(r, .3), .35)]),
    "quillon": lambda r, F: (.45, .7, .85, [(lamina(r, .55, 3600, .45), .55), (tique(r, .8), .5, .05), (tique(r, .95), .5, .1), (tique(r, .7), .55, .16), (nota(r, 81, 86, instr=8, d=.5), .2, .02)]) if F else (.1, .8, .7, [(lamina(r, .28, 4200, .2), .45), (tique(r), .5, .02)]),
    "thallow": lambda r, F: (.45, .8, .85, [(lamina(r, .5, 3900, .4, .9), .7), (sombra(r, .5, .2, 700), .3, .03)]) if F else (.1, .8, .7, [(lamina(r, .2, 4600, .14, .9), .42), (lamina(r, .2, 5100, .14, .9), .42, .045)]),
    "odrane": lambda r, F: (.8, .5, .85, [(respingo(r, .8, .9), .55), (metal(r, 250, .6), .28)]) if F else (.3, .4, .8, [(respingo(r, .35, .35), .5)]),
    "vessra": lambda r, F: (.5, .8, .9, [(lamina(r, .4, 3600, .3), .42), (areia(r, .55, .12, .18), .5)]) if F else (.1, .8, .75, [(lamina(r, .22, 4300, .15, .9), .36), (areia(r, .25, .15, .2), .35)]),
    "iskra": lambda r, F: (.75, .6, .85, [(madeira(r, 390, .2), .7), (grav("sp:tabla_ghe8", -4), .6), (sino(r, 74, .8, .8), .14)]) if F else (.15, .5, .5, [(madeira(r, 520), .85), (nota(r, 81, instr=8, d=.4), .12)]),
    "varko": lambda r, F: (.8, .7, .9, [(trava(r, 260), .5), (corrente(r, .5), .35, .02), (metal(r, 230, .4), .35)]) if F else (.35, .6, .8, [(metal(r, 620, .16), .4), (metal(r, 410, .2), .4, .012), (corrente(r, .2), .25)]),
    "tisne": lambda r, F: (.7, .4, .75, [(gosma(r, .5, 520, 1), .85), (sombra(r, .5, .15, 300), .3)]) if F else (.2, .3, .55, [(gosma(r, .3, 800, .5), .8)]),
    "roma": lambda r, F: (.85, .8, .85, [(trava(r, 250), .5), (metal(r, 350, .55, .8), .42), (vapor(r, .5), .4, .05)]) if F else (.5, .6, .85, [(metal(r, 340, .22), .45), (vapor(r, .15), .28)]),
    "limiar": lambda r, F: (.7, .6, .9, [(metal(r, 293.7, .9, .4), .42), (portal(r, .6, 50, .12, .5), .3), (cristal(r, 74, 81), .18)]) if F else (.25, .5, .8, [(metal(r, 587.3, .5, .35), .32)]),
    "vaelor": lambda r, F: (.8, .7, .9, [(pedra(r, .6, .5, .6), .4), (lamina(r, .6, 1900, .5), .36), (fogo(r, .7, .12, 800, .8), .6)]) if F else (.35, .6, .85, [(lamina(r, .3, 2400, .25, .8), .4), (fogo(r, .3, .12, 900), .5)]),
    "kessa": lambda r, F: (.6, .8, .95, [(corrente(r, .45), .4, .01), (metal(r, 520, .4), .4), (nota(r, 86, d=.5), .13)]) if F else (.2, .7, .85, [(metal(r, 880, .15), .4), (corrente(r, .15), .28)]),
    "nyra": lambda r, F: (.6, .8, .95, [(raio(r, .45, 85, 1), .6)]) if F else (.2, .7, .85, [(raio(r, .2, 110, .5), .5)]),
    "sael": lambda r, F: (.7, .6, 1, []) if F else (.3, .55, .95, []),
    "cassio": lambda r, F: (1, .9, 1, [(metal(r, 900, .2, .7), .24)]) if F else (.4, .9, 1, [(metal(r, 1250, .1, .8), .2)]),
    "thor": lambda r, F: (1, .7, .95, [(metal(r, 290, .8, .8), .45), (trovao(r, .9, .5), .4), (raio(r, .3, 70, .8), .25)]) if F else (.5, .6, .9, [(metal(r, 430, .25), .42), (raio(r, .15, 100, .4), .25)]),
    "kobar": lambda r, F: (.65, .7, .95, [(lamina(r, .4, 3000, .3), .42), (madeira(r, 300, .3), .4)]) if F else (.2, .6, .85, [(lamina(r, .22, 3600, .16), .38), (madeira(r, 420, .1), .3)]),
    "ilvar": lambda r, F: (.55, .7, .95, [(lamina(r, .4, 3300, .3), .45), (nota(r, 74, instr=9, d=.5), .14)]) if F else (.2, .6, .85, [(lamina(r, .2, 4100, .15), .4), (madeira(r, 480, .08), .2)]),
    "zahrak": lambda r, F: (.9, .7, .95, [(metal(r, 260, .35, .7), .42), (madeira(r, 170, .4), .45), (corrente(r, .3, 40, 2300), .3)]) if F else (.2, .6, .85, [(lamina(r, .2, 3800, .16), .42), (tapa(r, 900, .03), .25)]),
    "aster": lambda r, F: (.55, .65, .95, [(lamina(r, .45, 3500, .3), .45), (lamina(r, .3, 4700, .15), .2, .04), (nota(r, 81, instr=11, d=.5), .12)]) if F else (.18, .55, .85, [(lamina(r, .22, 4400, .14), .42), (tapa(r, 1200, .03), .2)]),
    "tilde": lambda r, F: (.5, .6, .95, [(pincel(r, .34), .55), (respingo(r, .45, .5, 1900), .3), (tapa(r, 760, .05), .3)]) if F else (.16, .55, .85, [(tapa(r, 980, .035), .4), (pincel(r, .16, 2600), .28)]),
    "cambara": lambda r, F: (.6, .5, .9, [(leque(r, .1, 4, 900), .5), (norma(grav("kit:foley/foley-fabric-slide", -5)), .4), (folhas(r, .35), .3, .03)]) if F else (.18, .5, .8, [(leque(r, .04, 2, 1500), .5), (folhas(r, .18), .25)]),
    "vigia": lambda r, F: (.8, .6, .8, [(gaveta(r, .3, 190), .5), (madeira(r, 210, .8), .6), (folhas(r, .4), .3, .05)]) if F else (.25, .45, .6, [(madeira(r, 330, .1), .5), (pagina(r, .22), .4)]),
    "colosso": lambda r, F: (1, .4, .95, [(metal(r, 92, .8), .55), (pistao(r, .4), .4), (baque(r, 90, 36, .25, .35), .5)]) if F else (.7, .4, .85, [(metal(r, 170, .22), .5), (trava(r, 190), .3)]),
    "peregrino": lambda r, F: (.5, .6, .9, [(madeira(r, 230, .5), .5), (gelo(r, .3, .6), .3), (tique(r, .7), .3)]) if F else (.2, .55, .8, [(madeira(r, 360, .12), .42), (neve(r, .15), .3)]),
    "porteiro": lambda r, F: (.7, .6, .9, [(metal(r, 270, .5, .8), .48), (trava(r, 190), .3, .02), (pedra(r, .4, .3), .2)]) if F else (.25, .55, .85, [(metal(r, 420, .2, .6), .42), (trava(r, 260), .2)]),
    "mae": lambda r, F: (.72, .5, .6, [(madeira(r, 280, .9), 1.0), (rangido(r, .3, 85, 1), .3, .04), (folhas(r, .4), .3, .03)]) if F else (.28, .45, .55, [(madeira(r, 390, .3), .95), (folhas(r, .22), .3)]),
    "serpente": lambda r, F: (.8, .55, .95, [(pedra(r, .4, .6, .35), .5), (norma(trinca_sal(r)), .4), (baque(r, 100, 44, .14, .25), .35)]) if F else (.3, .6, .85, [(norma(trinca_sal(r)), .45), (tapa(r, 800, .03), .3)]),
    "hexagor": lambda r, F: (1, .6, .9, [(trava(r, 220), .55), (metal(r, 180, .5), .4), (zumbido(r, .5, 38, .4), .25)]) if F else (.45, .6, .85, [(metal(r, 300, .14), .5), (servo(r, .16, 300, 520), .22)]),
    "solennar": lambda r, F: (.9, .6, .9, [(vidro(r, .8, .9), .45), (pedra(r, .6, .5), .4), (cristal(r, 38, 50, 57), .3)]) if F else (.45, .6, .85, [(tilinta(r, .4, 1200), .32), (gelo(r, .3, .3), .2)]),
}

# ---------------------------------------------------------------- o golpe cortando o ar
def _ar(id, forte):
    def f(r):
        b, cam = AR[id]; d, f0, f1, f2, q, peso = b; k = 1.35 if forte else 1.0; x = vento(r, d * k, f0 / k ** .7, f1 / k ** .6, f2 / k ** .7, q, peso=peso * k); return soma((x, 1), *cam(r, forte))
    return f
_nada = lambda r, F: []
AR = {   # (duração, começa, passa, termina, fino, grave), o que vai junto
    "ysolde": ((.26, 500, 2600, 800, 1.1, .3), lambda r, F: [(lamina(r, .3, 3400, .2, .2), .12, .04)]), "morrowen": ((.32, 260, 1200, 380, .9, .5), lambda r, F: [(folhas(r, .3), .35)]),
    "calyx": ((.24, 600, 2700, 900, 1.2, .2), lambda r, F: [(tilinta(r, .3, 2900), .07, .05)]), "grael": ((.36, 220, 1100, 300, .9, .7), lambda r, F: [(nota(r, 50, instr=14, d=.4), .08)]),
    "vespera": ((.24, 500, 2200, 700, .9, .2), lambda r, F: [(asas(r, .3, 13, 700), .5)]), "ogrum": ((.42, 140, 700, 180, .8, 1.0), _nada), "crysse": ((.27, 700, 3400, 1100, 1.3, .2), lambda r, F: [(neve(r, .26), .2)]),
    "quillon": ((.19, 1300, 5200, 1900, 1.7, .05), _nada), "thallow": ((.18, 900, 3900, 1200, 1.3, .1), lambda r, F: [(sussurro(r, .25), .2)]), "odrane": ((.36, 220, 1000, 300, .9, .7), lambda r, F: [(bolhas(r, .3, 6), .22)]),
    "vessra": ((.22, 800, 3600, 1200, 1.1, .1), lambda r, F: [(areia(r, .26), .45)]), "iskra": ((.28, 480, 2000, 650, 1.0, .3), lambda r, F: [(pingos(r, .3, 7, 3000, 6000, .05, .15), .1)]), "varko": ((.34, 230, 1300, 320, .9, .7), lambda r, F: [(corrente(r, .3, 26), .22)]),
    "tisne": ((.3, 300, 1300, 340, 1.4, .5), lambda r, F: [(bolhas(r, .25, 5, 150, 500), .25)]), "roma": ((.36, 220, 1200, 300, .9, .8), lambda r, F: [(vapor(r, .18), .22)]), "limiar": ((.3, 420, 2000, 600, 1.0, .3), lambda r, F: [(portal(r, .3, 62, .4, .3), .2)]),
    "vaelor": ((.32, 300, 1600, 420, .9, .6), lambda r, F: [(fogo(r, .34, .4, 900, .3), .55)]), "kessa": ((.25, 600, 2700, 850, 1.1, .3), lambda r, F: [(corrente(r, .22, 30, 3200), .2)]), "nyra": ((.23, 600, 2600, 900, 1.1, .2), lambda r, F: [(raio(r, .18, 120, .2), .16)]),
    "sael": ((.24, 600, 2700, 900, 1.1, .2), _nada), "cassio": ((.24, 420, 2000, 600, .9, .4), lambda r, F: [(norma(grav("kit:foley/foley-fabric-slide", 1)), .22)]), "thor": ((.44, 150, 850, 190, .8, 1.1), _nada),
    "kobar": ((.22, 520, 3000, 900, 1.3, .3), lambda r, F: [(madeira(r, 240, 0, .1), .08)]),
    "ilvar": ((.2, 700, 3700, 1100, 1.4, .15), lambda r, F: [(folhas(r, .22), .16)]),
    "zahrak": ((.3, 380, 2100, 600, 1, .5), lambda r, F: [(corrente(r, .28, 34, 2400), .3 if F else .1)]),
    "aster": ((.22, 640, 3300, 1000, 1.4, .2), lambda r, F: [(lamina(r, .25, 5200, .2), .1 if F else .05), (norma(grav("kit:foley/foley-fabric-slide", 0)), .16 if F else .08)]),
    "tilde": ((.24, 560, 2500, 800, 1, .25), lambda r, F: [(norma(grav("kit:foley/foley-fabric-slide", 1)), .2 if F else .12), (pincel(r, .2, 2400), .16 if F else .07)]),
    "cambara": ((.28, 380, 1800, 520, .8, .35), lambda r, F: [(leque(r, .16 if F else .09, 5 if F else 3, 1300), .3 if F else .2), (norma(grav("kit:foley/foley-fabric-slide", -4)), .3 if F else .16)]),
    "vigia": ((.3, 420, 1900, 620, .9, .3), lambda r, F: [(pagina(r, .3), .4 if F else .28)]),
    "colosso": ((.46, 110, 620, 150, .9, 1.0), lambda r, F: [(servo(r, .36, 85, 190), .32), (vapor(r, .25), .15, .1)]),
    "peregrino": ((.24, 480, 2600, 800, 1.2, .3), lambda r, F: [(neve(r, .2), .3 if F else .2), (tilinta(r, .3, 2100), .06)]),
    "porteiro": ((.3, 300, 1800, 480, 1, .6), lambda r, F: [(norma(grav("kit:foley/foley-fabric-slide", 0)), .2), (metal(r, 760, .12, .2), .07 if F else .04)]),
    "mae": ((.27, 380, 2000, 620, 1, .4), lambda r, F: [(folhas(r, .28), .42 if F else .28)]),
    "serpente": ((.32, 300, 1700, 420, 1, .7), lambda r, F: [(areia(r, .28, .14, .1, 4600), .4 if F else .25)]),
    "hexagor": ((.4, 170, 900, 220, .9, .9), lambda r, F: [(servo(r, .3, 150, 330), .25)]), "solennar": ((.38, 220, 1300, 300, .9, .7), lambda r, F: [(tilinta(r, .4, 1400), .08)]),
}

# ---------------------------------------------------------------- vozes de quem não é gente (as outras estão em vozes.py): ataque (2), dor (2) e nocaute
VOZ = ["voz_1", "voz_2", "dor_1", "dor_2", "ko"]
GENTE = {"solennar": (96, .85, .45, .4), "odrane": (110, .93, .5, .4)}     # voz feita aqui, escondida por capacete ou cristal: altura (Hz), tamanho (1 = homem médio), sopro, rouquidão
def _voz(id, t):
    def f(r):
        ko = t == "ko"; dor = t.startswith("dor")
        if id in GENTE: b, c, s, u = GENTE[id]; x = esforco(r, t, b, c, s, u)
        if id == "odrane": x = soma((baixa(pico(x, 480, 2, 8), 1100, 3), 1.2), (bolhas(r, len(x) / SR + .12, 14 if ko else 6, 200, 900), .4))             # fala de dentro do capacete
        elif id == "solennar": x = sala(soma((x, .9), (tom(x, -12), .5)), 1.6, .3)
        elif id == "morrowen":
            if ko: x = soma((rangido(r, 1.4, 34, .8), 1), (madeira(r, 180, 1), .7), (madeira(r, 150, 1), .9, .85), (folhas(r, .7), .5, .8))
            elif dor: x = soma((madeira(r, 420 if t[-1] == "1" else 330, .8), .8), (rangido(r, .35, 70, 1.1), .6))
            else: x = soma((esforco(r, t, 76, .78, .9, .7), .9), (madeira(r, 300 if t[-1] == "1" else 380, .7), .65, .02), (folhas(r, .45), .7))
        elif id == "grael":
            if ko: x = soma((sino(r, 38, 2.4), 1), (metal(r, 97, 1.4), .35), (metal(r, 139, .9), .3, .02), (corrente(r, .7, 20, 1400), .25, .25))
            elif dor: x = soma((metal(r, 233 if t[-1] == "1" else 208, .5), .7), (nota(r, 49, 50, instr=14, d=.6), .5))
            else: x = soma((nota(r, 50 if t[-1] == "1" else 53, instr=14, d=.55, v=110), .8), (esforco(r, t, 92, .85, .8, .5), .35))
        elif id == "quillon":
            if ko: x = soma((caixinha(r, (86, 81, 77, 74, 72, 69, 65), .12, morre=True), .9), (corda_dada(r, .8, .07), .35), (metal(r, 520, .5), .4))
            elif dor: x = soma((metal(r, 620 if t[-1] == "1" else 520, .35, .9), .9), (vidro(r, .3, .3), .3), (tique(r, 1.1), .6, .06), (tique(r, 1.2), .5, .1))      # latão amassado e relógio pulando
            else: x = soma((tique(r), .9), (tique(r, .85), .9, .085), (nota(r, *((86, 93) if t[-1] == "1" else (81, 88)), instr=10, d=.45), .55, .02))
        elif id == "varko":
            if ko: x = soma((rugido(r, ((0, 3), (.2, 6), (.7, -6)), .5), 1), (rugido(r, ((0, -2), (.7, -12)), .6, .3), .6, .55))      # rosna e apaga
            elif dor: x = rugido(r, ((0, 9), (.08, 11), (.32, 3)), .3, .3, (190, 260, 120))
            else: x = rugido(r, ((0, 2), (.12, 5), (.42, -2)), .4, .4 if t[-1] == "1" else .15, (85, 125, 70))
        elif id == "tisne":
            y = esforco(r, t, 95, .82, .8, .5); y = soma((inverte(y), .6), (y, .5)); x = soma((baixa(y, 1700), .9), (bolhas(r, len(y) / SR + .1, 18 if ko else 8, 120, 520), .6), (gosma(r, .4, 420, 1), .4 if dor or ko else .15))
        elif id == "hexagor": x = _fera_robo(r, t, "normal")
        elif id == "colosso":     # caldeira, buzina de navio e chapa: a máquina não tem voz, tem sirene
            um = t[-1] == "1"; buzina = lambda d, n, v=105: baixa(norma(toca([(0, n, d * .8, v), (0, n - 12, d * .8, v), (.01, n + 7, d * .7, v - 25)], 58, d=d)), 1500)
            if ko: x = soma((buzina(1.0, 38), .8), (desliga(r, 1.7, 36), .7, .3), (metal(r, 74, 1.4), .6, .9), (vapor(r, 1.0), .35, .7), (pedra(r, .8, .5), .35, 1.1))
            elif dor: x = soma((metal(r, 118 if um else 96, .6), .9), (rangido(r, .4, 44, 1.2), .45, .04), (vapor(r, .22), .25, .05))
            else: x = soma((buzina(.42, 41 if um else 38), .75), (servo(r, .4, 70, 150), .4), (vapor(r, .3), .3, .08))
        elif id == "peregrino":   # fala com o ar preso: a voz para no meio, como ele
            y = esforco(r, t, 118, .95, .55, .35); n = len(y)
            if ko: x = soma((baixa(y, 2600), .8), (norma(inverte(baixa(y, 2000))), .3, .1), (neve(r, .5), .5, .5), (vidro(r, .7, .5), .35, .8), (areia(r, .7, .2, .5, 4300), .4, .8))      # a ampulheta quebra e a areia, enfim, corre
            elif dor: x = soma((baixa(y, 2800), .9), (neve(r, .2), .35), (tique(r, .9), .35))
            else: x = soma((baixa(y, 3000)[:int(n * .72)] * 1.0, .85), (tique(r, .8), .4, n * .72 / SR), (vento(r, .3, 500, 1600, 700), .15))
        elif id == "porteiro":    # a voz vem de longe, por dentro do arco, e chega três vezes: uma por porta
            y = norma(baixa(esforco(r, t, 92, .85, .45, .3), 2600)); x = soma((y, .75), (baixa(y, 1700), .4, .11), (baixa(y, 1000), .26, .23))
            if ko: x = soma((x, .8), (pedra(r, .9, .8, 1.1), .5, .4), (metal(r, 240, .9, .6), .35, .75), (vento(r, .8, 900, 500, 200, .8, .3, .4, .2), .3, .7))      # as três portas batem
            elif dor: x = soma((x, .9), (metal(r, 300, .25, .5), .3), (pedra(r, .3, .4, .3), .25))
        elif id == "serpente":    # sopro grosso com água no fundo da garganta; a dor racha a crosta
            um = t[-1] == "1"
            if ko: x = soma((fera(r, 1.5, [(0, 105), (.3, 120), (1.5, 38)], (300, 700, 1700, 2600, 3500), .9, .8, 22), .9), (trinca_sal(r, .6), .5, .5), (baixa(agua(r, 1.1), 1100), .5, .6), (pedra(r, .8, .9, 1.0), .5, .9))
            elif dor: x = soma((fera(r, .42, [(0, 170 if um else 140), (.1, 190), (.42, 90)], (380, 950, 2100, 3000, 3900), .7, .7, 34), .85), (trinca_sal(r, .25), .5))
            else: x = soma((fera(r, .6, [(0, 70), (.18, 105 if um else 88), (.6, 60)], (300, 700, 1700, 2600, 3500), .8, .8, 26), .85), (alta(ruido(.6, r), 2600) * curva(.6, (0, 0), (.15, .6), (.6, 0)), .35), (baixa(agua(r, .5), 1200), .3))
        elif id == "mae":         # todo mundo que ela guarda fala junto, cada um com a sua altura, por trás da madeira
            um = t[-1] == "1"; coro = [(esforco(r, t, f, c, .5, .3), v, a) for f, c, v, a in ((108, .95, .55, 0), (163, 1.08, .5, .018), (228, 1.18, .42, .035), (300, 1.3, .3, .055))]; x = baixa(norma(soma(*(coro if um else coro[::-1]))), 3300)
            if ko: x = soma((x, .85), (rangido(r, 1.2, 38, .8), .5, .2), (madeira(r, 170, 1), .7, .7), (folhas(r, .9), .5, .7), (madeira(r, 420, .5), .4, 1.0), (madeira(r, 520, .4), .35, 1.12))      # as máscaras caem uma a uma
            elif dor: x = soma((x, .85), (madeira(r, 400 if um else 320, .7), .45), (rangido(r, .25, 90, 1), .25))
            else: x = soma((x, .9), (folhas(r, .4), .4), (rangido(r, .3, 70, .9), .15, .05))
        elif id == "vigia":       # não tem ninguém dentro: só cochicho e papel, sem corda vocal nenhuma
            if ko: x = soma((baixa(norma(sussurro(r, 1.3, .8)), 3200) * np.linspace(1, .15, N(1.3)), .8), (pagina(r, .6), .5, .1), (folhas(r, .9), .5, .5), (madeira(r, 140, .6), .6, .9))
            elif dor: x = soma((folhas(r, .3), .7), (baixa(norma(sussurro(r, .32, 1.15)), 4200), .7), (madeira(r, 260 if t[-1] == "1" else 210, .5), .45))
            else: x = soma((baixa(norma(sussurro(r, .55, .9 if t[-1] == "1" else 1.0)), 3800), .9), (inverte(baixa(norma(sussurro(r, .45, .8)), 2400)), .45, .05), (pagina(r, .3), .3))
        return sala(x, .22, .14, .5) if id not in ("solennar", "grael") else x
    return f
def _fera_robo(r, t, roupa):
    """a voz do Hexagor muda com a roupa: cada uma é outro bando de bichos"""
    ko = t == "ko"; dor = t.startswith("dor"); um = t[-1] == "1"
    pts = ((0, -2), (.35, 1), (1.4, -10)) if ko else (((0, 5), (.06, 7), (.3, 0)) if dor else (((0, -3), (.15, 1), (.45, -5)) if um else ((0, -1), (.12, 4), (.4, -3)))); base = rugido(r, pts, .4, 0 if um else .3, (65, 95, 50)); d = len(base) / SR
    if roupa == "furtivo": return soma((baixa(robo(r, base, 38), 1500), .9), (zumbido(r, d, 31, .3), .5))
    if roupa == "fossil": return soma((base, .8), (ossos(r, 11), .8, .75)) if ko else soma((base, .8), (rangido(r, d, 80, 1.6), .2), (ossos(r, 4, 800), .6, .04))
    if roupa == "enxame": return soma((inseto(r, d + (.4 if ko else .1)) * curva(d + (.4 if ko else .1), (0, 0), (.04, 1), (d * .7, .8), (d + (.4 if ko else .1), 0)), .9), (base, .15), (madeira(r, 900, .5), .35 if dor or ko else 0))
    if roupa == "mare": return soma((baleia(r, 1.7), .9), (bolhas(r, 1.7, 26, 160, 800), .4), (baixa(base, 900), .4)) if ko else soma((baixa(base, 1100), .9), (respingo(r, .6, .4), .5), (bolhas(r, d + .1, 14, 180, 900), .35))
    if roupa == "hidra": return soma((base, .7), (tom(base, 4), .5, .03), (tom(base, -5)[:N(d)], .5, .015), (banda(ruido(d, r), 2500, 7000) * curva(d, (0, 0), (.05, .8), (d, 0)), .4))
    if ko: return soma((base, .9), (robo(r, base, 96), .3), (desliga(r), .5), (trava(r, 170), .7, .95), (vapor(r, .5), .3, 1.0))
    return soma((robo(r, base, 52), .8), (base, .35), (servo(r, min(.4, d), 140, 260), .2))
def _varko(r, t, roupa):
    ko = t == "ko"; dor = t.startswith("dor"); um = t[-1] == "1"
    if roupa == "futurista":   # rinoceronte: bufa e urra grave
        d = 1.3 if ko else .4; b = rugido(r, ((0, -9), (d * .3, -5), (d, -13)), .8, .1, (48, 70, 40)); bufa = lambda q: banda(ruido(q, r, .3), 180, 1500) * curva(q, (0, 0), (.02, 1), (q, 0)) * 2; return soma((b, .9), (bufa(.18), .9), (bufa(.14), .7, .2)) if not dor else soma((bufa(.2), 1), (rugido(r, ((0, 0), (.25, -5)), .7, .3, (90, 120, 60)), .8))
    return _croco(r, 1.7 if ko else .4 if dor else .75, 2 if dor and not um else 0, 16 if um else 22, not dor)
def _croco(r, d, s=0.0, pulsa=16, bote=True):
    """crocodilo: réptil, cachorro grande e monstro gravados, em fita lenta, com o ronco vindo em pancadas (16 a 22 por segundo), e a bocarra que bate no fim"""
    f = lambda nome, k: norma(bordas(no_ataque(grav("real:coisas/" + nome, k + s))[:N(d)], .03, d * .3)); x = norma(soma((f("reptil_4.ogg", -3), 1), (f("cachorro_rosna.wav", -11), .8)))
    x = soma((x * (.4 + .6 * np.clip(.5 + .7 * np.sin(2 * np.pi * pulsa * T(d)[:len(x)]), 0, 1)), 1), (f("monstro_3.wav", -7), .5)); return soma((x, 1), (_bote(r), .9, d * .85)) if bote else x
def _bote(r): return norma(soma((madeira(r, 165, .3), 1), (baque(r, 190, 70, .07, .14), .9), (madeira(r, 310, .2), .45, .004)))      # dente com dente: oco e seco

# ---------------------------------------------------------------- a assinatura: o que se ouve ao escolher o lutador (e no VS)
def _acorde(notas, instr, d=1.8, v=100, passo=0.0, banco=0): return norma(toca([(i * passo, n, d * .75, v) for i, n in enumerate(notas)], instr, banco, d=d, est=True, cauda=1.5))
def _alaude(r):
    """frase de alaúde na escala hijaz (a que todo mundo reconhece como deserto), cordas em par e palheta seca"""
    P = [(0, 62), (.13, 63), (.26, 66), (.39, 67), (.52, 66), (.65, 63), (.78, 66), (.86, 63), (.94, 62), (1.02, 62), (1.09, 62), (1.16, 62)]; x = toca([(t, n, .4, 112 - 4 * (i % 2)) for i, (t, n) in enumerate(P)] + [(0, 50, .8, 104), (.52, 57, .4, 92), (.94, 50, 1.0, 110)], 24, d=1.9, cauda=1)
    return norma(soma((mono(x), 1), *[(corda(.5, hz(n) * 1.004, r, .55, .5), .3, t) for t, n in P]))
def _darbuka(r):
    """dum = o meio da pele; tek = a borda; e o pandeiro de soalhas marcando"""
    dum = lambda v: norma(soma((baque(r, 150, 92, .16, .3), 1), (tapa(r, 420, .05), .35))) * v; tek = lambda v: norma(soma((tapa(r, 2300, .035), 1), (tapa(r, 1100, .03), .5))) * v
    return soma(*[(dum(v), 1, t) for t, v in ((0, 1), (.52, .9), (.94, 1.1))], *[(tek(v), .55, t) for t, v in ((.26, .8), (.39, .6), (.72, .7), (.78, .9), (1.2, .5), (1.33, .7))], (toca([(i * .13, 54, .1, 60 + 22 * (i % 2 == 0)) for i in range(11)], tambor=True, d=1.9), .3))
def _ney(r, d=1.5): f = curva(d, (0, hz(68)), (.12, hz(69)), (.75, hz(69)), (.95, hz(67)), (1.15, hz(66)), (d, hz(66))) * (1 + .009 * np.sin(2 * np.pi * 5.2 * T(d)) * curva(d, (0, 0), (.4, 1), (d, 1))); e = curva(d, (0, 0), (.1, 1), (d * .8, .8), (d, 0)); return norma((np.sin(fase(f)) + .28 * np.sin(fase(f * 2)) + .12 * np.sin(fase(f * 3))) * e + .5 * norma(varre(ruido(d, r), f * 2, 5) * e))     # flauta de cana, com ar
def _guerra(r):
    """tambores de guerra que aceleram até o tranco"""
    P = ((0, 104), (.17, 88), (.32, 100), (.45, 92), (.56, 108), (.65, 112), (.73, 118), (.80, 127)); return norma(soma((mono(toca([(t, 45, .3, v) for t, v in P], 116, d=2.0)), 1), *[(grav("sp:tabla_ghe8", -7), .5 * v / 127, t) for t, v in P], (baque(r, 120, 40, .3, .5), .8, .8)))
def _sucata(r):
    """o riff do Varko: ferro-velho batido no compasso e guitarra rasgada"""
    g = toca([(t, n + k, d, 118) for t, n, d in ((0, 38, .13), (.16, 38, .07), (.24, 38, .07), (.32, 41, .14), (.48, 38, 1.0)) for k in (0, 7, 12)], 30, d=1.9, cauda=.8)
    return soma((g, .5), *[(f(), v, t) for f, v, t in ((lambda: trava(r, 180), .8, 0), (lambda: metal(r, 310, .25, .9), .4, .16), (lambda: metal(r, 420, .2, .8), .35, .24), (lambda: trava(r, 200), .8, .32), (lambda: metal(r, 262, .5, .9), .5, .48))], (corrente(r, .4, 40, 1500), .25, .48))
def _tam(r, n=38, d=1.2, v=120): return norma(toca([(0, n, .9, v)], 47, d=d, est=True))     # tímpano: o "tum" que abre todas elas
ASSINA = {
    "ysolde": lambda r: [(lamina(r, 1.2, 2600, 1.0), .5), (_acorde((62, 69, 74), 60, 1.8), .45, .12), (brilho(r, (0, 2, 5, 7), .06), .3, .1)],                                            # espada, trompas de cavaleiro e runa
    "morrowen": lambda r: [(rangido(r, 1.1, 40, .8), .7), (madeira(r, 220, .8), .8, .12), (_acorde((50, 57), 70, 1.6), .5, .15), (folhas(r, .9), .4, .3)],                                 # floresta acordando
    "calyx": lambda r: [(tilinta(r, .9, 1760), .35), (tilinta(r, .8, 2093), .3, .1), (bolhas(r, 1.2, 26), .4), (_acorde((77, 81, 86, 84), 9, 1.6, 85, .09), .35, .1), (vidro(r, .5, .3), .25, .5)],   # laboratório
    "grael": lambda r: [(sino(r, 50, 2.6), 1.0), (_tam(r), .4)],                                                                                                                      # um dobre de sino
    "vespera": lambda r: [(asas(r, 1.2, 7.5, 560), .8), (_acorde((74, 77, 80, 86), 8, 1.9, 80, .11), .45, .1), (sombra(r, 1.0, .5, 380), .5)],                                                 # asas no escuro
    "ogrum": lambda r: [(metal(r, 392, 1.0, .8), .55, .28), (metal(r, 370, .6, .7), .35), (pedra(r, .9, .9, 1.2), .6, .28), (_acorde((38, 45), 57, 1.7, 110), .5, .28)],                       # marteladas na bigorna
    "crysse": lambda r: [(gelo(r, 1.2, 1), .55), (vento(r, 1.3, 400, 1500, 500, 1.6, .4, .25, .3), .5), (_acorde((86, 81, 77, 74), 8, 2.0, 84, .12), .45, .05), (_acorde((62, 69, 77), 52, 2.0, 70), .3)],     # nevasca e celesta
    "quillon": lambda r: [(corda_dada(r, .45, .06), .55), (caixinha(r, (74, 77, 81, 86, 81), .11), .75, .42), (tique(r), .8, .45), (tique(r, .85), .8, .7), (tique(r), .8, .95)],                    # caixinha de música
    "thallow": lambda r: [(sombra(r, .8, .55, 480), .7), (lamina(r, .5, 4400, .4, .9), .4, .42), (_acorde((50, 53, 56, 50), 45, 1.4, 104, .13), .6, .45), (norma(grav("kit:money/money-coin-drop")), .3, .95)],   # passos de ladrão e uma moeda
    "odrane": lambda r: [(sonar(r, 1.5, 587.3), .6), (bolhas(r, 1.4, 26, 160, 900), .4), (baleia(r, 1.7, 110), .35, .1), (corrente(r, .5, 18, 1500), .25, .2)],                                    # sonar no fundo do mar
    "vessra": lambda r: [(_alaude(r), .85), (_darbuka(r), .6), (_ney(r), .3, .3), (areia(r, 1.4, .5, .3), .22, .1), (lamina(r, .5, 3800, .4), .2, 1.15)],                                            # deserto: alaúde, darbuka e flauta de cana
    "iskra": lambda r: [(sino(r, 50, 2.2, 1), .7), (_guerra(r), .9), (sino(r, 38, 2.2, 1), .8, .8), (_acorde((38, 44, 50), 57, 1.4, 122), .4, .8), (metal(r, 185, 1.2, 1), .4, .8), (madeira(r, 420), .5)],       # dobre, tambor de guerra e o tranco: santa, mas violenta
    "varko": lambda r: [(_sucata(r), .8), (rugido(r, ((0, 0), (.25, 5), (1.2, -6)), .6, .35, (80, 130, 60)), .9, .5)],                                                                      # sucata no compasso e o lobo rosnando por cima
    "tisne": lambda r: [(gosma(r, .6, 420, 1), .8), (bolhas(r, 1.0, 16, 110, 480), .5, .1), (_acorde((50, 51, 56), 52, 1.8, 92), .5, .08), (sombra(r, 1.0, .6, 260), .4)],                        # tinta viva
    "roma": lambda r: [(multidao(r, .4), .55, .0), (_acorde((50, 57, 62), 57, 1.5, 118), .6), (pistao(r, .6), .5), (_marcha(r), .35, .0)],                                                  # legião e trombones
    "limiar": lambda r: [(R("portao_corre.ogg", -3, d=1.4), .4), (metal(r, 146.8, 2.0, .35), .5), (portal(r, 1.4, 50, .35, .8), .5), (_acorde((50, 57, 62), 14, 2.2, 104), .5, .12), (brilho(r, (5, 7, 10), .08, 74, 98), .3, .25)],     # portão dourado se abrindo
    "vaelor": lambda r: [(fogo(r, 1.5, .2, 700, 1), .9), (_acorde((38, 45, 50, 53), 61, 1.6, 112), .5, .05), (lamina(r, .8, 1900, .7), .3, .1), (pedra(r, .8, .7), .4)],                             # brasa e metais
    "kessa": lambda r: [(corrente(r, .8, 34), .45), (_acorde((57, 62, 69), 60, 1.6, 104, .12), .6, .15), (vento(r, .3, 700, 3000, 900), .35, .1), (nota(r, 86, d=.8), .2, .5)],                        # trompa de caça e corrente
    "nyra": lambda r: [(raio(r, .5, 80, 1), .6), (raio(r, .2, 120, .5), .4, .62), (zumbido(r, 1.0, 38, .8), .5), (_acorde((62, 65, 69, 74), 81, 1.2, 84, .07), .28, .2)],                              # faísca e bobina
    "sael": lambda r: [(vento(r, 1.4, 300, 1100, 400, 1.6, .45, .28, .3), .5), (tilinta(r, 1.0, 1174.7), .3, .15), (tilinta(r, .9, 1760), .25, .3), (_acorde((62, 69, 76), 92, 2.0, 88), .5, .05), (gelo(r, .5, .4), .3, .55)],   # neve caindo, cristal
    "cassio": lambda r: [(_acorde((38, 41, 44, 45), 32, 1.9, 112, .17), .8), (_acorde((65, 68, 69, 72), 59, 1.9, 84, .0), .38, .55), (grav("sp:drum_cymbal_soft", -2), .16, .0), (grav("sp:perc_snap"), .22, .17), (grav("sp:perc_snap"), .22, .51)],   # contrabaixo e trompete de filme noir
    "thor": lambda r: [(trovao(r, 2.2, 1), .85), (_acorde((50, 57, 62), 60, 1.7, 116), .5, .12), (metal(r, 294, 1.1, .8), .3)],                                                                 # trovão e trompa
    "kobar": lambda r: [(inverte(norma(vento(r, .5, 300, 2600, 700, peso=.8))), .5), (norma(grav("kit:foley/foley-fabric-slide", -4)), .5, .32), (madeira(r, 190, .3), .7, .5), (lamina(r, .8, 2600, .6), .3, .52), (_acorde((50, 57, 60, 67), 12, 1.4, 104, .09), .5, .5)],   # o espaço dobra, o cabo bate no chão, marimba
    "ilvar": lambda r: [(neve(r, .5), .5), (norma(inverte(norma(_acorde((50, 57, 62, 65), 9, 1.4, 100, .12)))), .5, .1), (norma(grav("real:coisas/corda_zune.wav", 0)), .4, 1.1), (_acorde((50, 57, 62, 69), 9, 1.6, 104, .1), .5, 1.2)],   # um passo na neve, a mesma frase de trás para a frente e depois direito
    "zahrak": lambda r: [(corrente(r, .7, 26, 1700), .5), (madeira(r, 150, .4), .5, .62), (metal(r, 230, .8, .7), .3, .63), (respingo(r), .4, .8), (norma(_acorde((50, 57, 58, 62), 15, 1.5, 104, .11)), .5, .75)],   # a corrente desce, o balde bate na água, santur
    "aster": lambda r: [(soma(*[(tapa(r, 2300, .012), 1 - .06 * i, i * .075) for i in range(9)]), .4), (tilinta(r, 1.0, 1396.9), .28, .68), (metal(r, 420, .8, .4), .2, .68), (_acorde((57, 62, 64, 69), 11, 1.6, 100, .1), .5, .72)],   # os anéis correm estalando, travam no lugar, e a rota soa
    "tilde": lambda r: [(pincel(r, .42, 1700), .7), (pincel(r, .26, 2300), .6, .46), (pincel(r, .5, 1500), .75, .76), (gota(r, 900), .4, 1.3), (_acorde((50, 57, 60, 64), 106, 1.6, 100, .13), .5, .7)],   # três pinceladas, a gota que cai do pincel e um shamisen
    "cambara": lambda r: [(folhas(r, .7), .45), (leque(r, .5, 5, 1000), .8, .3), (vento(r, .5, 260, 1500, 420, .8, .4, .2, .6), .5, .55), (_acorde((57, 62, 64, 69), 75, 1.5, 104, .1), .55, .7), (_acorde((45, 57), 12, 1.4, 92, .2), .4, .7)],   # o botão mexe, as cinco pétalas abrem estalando e uma flauta de cana
    "vigia": lambda r: [(gaveta(r, .55, 190), .6), (gaveta(r, .6, 150), .5, .3), (norma(sussurro(r, 1.1)), .35, .35), (_acorde((38, 45, 50, 56), 49, 1.9, 96), .45, .5), (pagina(r, .5), .35, .85)],      # duas gavetas, alguém cochicha e um acorde que não resolve
    "colosso": lambda r: [(pistao(r, .6), .8), (pistao(r, .6), .7, .5), (servo(r, .7, 45, 120), .45, .2), (norma(toca([(0, 38, 1.1, 110), (0, 26, 1.1, 110), (.02, 45, 1.0, 85)], 58, d=1.6)), .6, .7), (banda(ruido(.5, r), 900, 3200) * curva(.5, (0, 0), (.03, .7), (.3, .5), (.5, 0)), .18, .1)],      # dois passos de pistão, chiado de rádio e a buzina da frota
    "peregrino": lambda r: [(neve(r, .3), .6), (tique(r, .8), .6, .5), (tique(r, .8), .6, .75), (tique(r, .8), .6, 1.0), (norma(inverte(neve(r, .3))), .6, 1.0), (_acorde((50, 57, 62, 64), 14, 1.6, 98, .0), .5, 1.0), (areia(r, .5, .3, .2, 4500), .25, .2)],   # um passo na neve, três tiques, e o segundo passo nunca chega inteiro
    "porteiro": lambda r: [(metal(r, 640, .1, .5), .3, .1), (trava(r, 210), .8, .3), (trava(r, 170), .9, .42), (baixa(ruido(.8, r), 420) * curva(.8, (0, 0), (.1, .8), (.65, .6), (.8, 0)), .5, .5), (sino(r, 50, 2.0, .6), .4, .62), (norma(_acorde((62, 69, 74, 78), 89, 1.6, 96)), .4, .7)],      # a chave entra, dá a volta, a porta corre e o céu aparece
    "mae": lambda r: [(rangido(r, .9, 52, .9), .5), (folhas(r, 1.0), .5, .1), (soma(*[(madeira(r, 300 + 70 * i, .4), .5, .38 + i * .085) for i in range(6)]), .8), (_acorde((45, 52, 57, 60), 49, 1.7, 92), .4, .5)],   # a flor range, abre, e as seis máscaras viram uma depois da outra
    "serpente": lambda r: [(baixa(agua(r, 1.6), 900) * curva(1.6, (0, 0), (.5, 1), (1.0, .8), (1.6, 0)), .6), (norma(trinca_sal(r, .5)), .6, .62), (pedra(r, .6, .9, .7), .5, .66), (fera(r, .9, [(0, 62), (.25, 92), (.9, 48)], (300, 700, 1700, 2600, 3500), .8, .7, 24), .55, .8), (_acorde((38, 45, 50, 53), 49, 1.8, 96), .4, .7)],   # o mar por baixo, a crosta que racha e ela abrindo a boca
    "hexagor": lambda r: [(trava(r, 190), .7), (trava(r, 230), .6, .24), (servo(r, .3, 140, 380), .35, .08), (zumbido(r, 1.1, 38, 1), .7, .35), (_acorde((50, 57, 62, 65), 62, 1.2, 104), .4, .62), (rugido(r, ((0, -4), (.3, 0), (.9, -7)), .4), .4, .65)],   # peças se encaixando e o rugido
    "solennar": lambda r: [(_acorde((26, 38, 50, 53, 57, 62), 19, 2.4, 108), .75), (vidro(r, 1.0, .8), .3), (_tam(r, 38, 1.6), .5), (cristal(r, 74, 77, 81, d=1.6), .25, .1)],                              # órgão de catedral e cristal
}
def _marcha(r): return norma(toca([(0, 38, .1, 110), (.16, 38, .1, 80), (.24, 38, .1, 90), (.32, 38, .1, 118), (.48, 36, .1, 110)], 56, d=1.0, tambor=True, est=True))
def _assina(id, roupa=None):
    def f(r):
        if roupa and id == "varko":       # o mesmo riff, outro bicho
            L = [(_sucata(r), .8), (_varko(r, "ko", roupa), .95, .5)] + ([(servo(r, .4, 120, 340), .3), (soma(*[(baque(r, 80, 36, .2, .3), .8 + .1 * i, i * .17) for i in range(4)]), .7, .95)] if roupa == "futurista" else [])
        elif roupa: L = [(trava(r, 190), .7), (trava(r, 230), .6, .24), (servo(r, .3, 140, 380), .35, .08), (zumbido(r, 1.1, 38, 1), .55, .35), (_acorde((50, 57, 62, 65), 62, 1.2, 104), .3, .62), (_fera_robo(r, "ko", roupa), .75, .6)]
        else: L = ASSINA[id](r)
        L = [(largo(x[0], r, 9) if x[0].ndim == 1 else x[0],) + tuple(x[1:]) for x in L]; x = soma(*L); return bordas(sala(x, 1.4, .2, .6, est=True), .002, .4)
    return f

# ---------------------------------------------------------------- catálogo
IDS = list(GOLPE); FALA_AQUI = ("morrowen", "grael", "quillon", "odrane", "varko", "tisne", "hexagor", "solennar", "vigia", "colosso", "peregrino", "porteiro", "serpente", "mae")
ROUPAS = {"varko": ["futurista", "propria"], "hexagor": ["furtivo", "fossil", "enxame", "mare", "hidra"]}     # roupas que são outro bicho
VOL_VOZ = {"voz_1": -21, "voz_2": -21, "dor_1": -20.5, "dor_2": -20, "ko": -16}
for _id in IDS:
    for _k in (1, 2): junta(f"lutadores/{_id}/fraco_{_k}", -15.5, _golpe(_id, False)); junta(f"lutadores/{_id}/forte_{_k}", -13, _golpe(_id, True))
    junta(f"lutadores/{_id}/ar_fraco", -19, _ar(_id, False)); junta(f"lutadores/{_id}/ar_forte", -17.5, _ar(_id, True)); junta(f"lutadores/{_id}/assinatura", -16, _assina(_id))
    if _id in FALA_AQUI:
        for _t in VOZ: junta(f"lutadores/{_id}/{_t}", VOL_VOZ[_t], _voz(_id, _t))
def _na_roupa(t, r): a, *n = t.split("_"); return "_".join([a, r, *n])     # "voz_1" na roupa hidra = "voz_hidra_1": o jogo pede "voz_hidra" e sorteia a variação
for _id, _L in ROUPAS.items():
    for _r in _L:
        junta(f"lutadores/{_id}/assinatura_{_r}", -16, _assina(_id, _r))
        for _t in VOZ: junta(f"lutadores/{_id}/{_na_roupa(_t, _r)}", VOL_VOZ[_t], (lambda t, u, i: lambda r: sala((_varko if i == "varko" else _fera_robo)(r, t, u), .22, .14, .5))(_t, _r, _id))
