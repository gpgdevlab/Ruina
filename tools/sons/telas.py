"""telas/: menus, escolha, mapa, VS e avisos da luta. A interface do Ruina é pedra e cristal: mover = lasca de cristal,
confirmar = pedra que encaixa e o cristal acende, voltar = a mesma coisa ao contrário. Tudo em ré menor, como as músicas."""
from lutadores import nota, cristal, _acorde
from icones import *

def K(n, s=0.0, **k): return norma(no_ataque(grav("kit:" + n, s, **k)))
def Q(nome, alvo, eco=(.5, .1), **op):
    def m(f): junta("telas/" + nome, alvo, lambda r: bordas(sala(soma(*[c if isinstance(c, tuple) else (c,) for c in f(r)]), eco[0], eco[1], .7), .0005, .04), **op); return f
    return m
def lasca(r, f=1960, d=.12): return norma(modos(d, [(f, 1, .09), (f * 2.71, .4, .05), (f * 4.9, .2, .03)], r, .004))      # toque curto num cristal pequeno
def encaixa(r, f=150): return soma((baque(r, f, f * .5, .07, .12), 1), (madeira(r, 300), .35), (areia(r, .1, .02, .025, 2400), .35))   # pedra assentando

@Q("mover", -25, (.25, .05))
def _(r): return [(lasca(r, 784), .5), (K("interface/click-tap-medium", -10), .5), (baque(r, 165, 95, .03, .07), .8)]
@Q("ok", -18, (.8, .14))
def _(r): return [(encaixa(r), .9), (nota(r, 74, 81, d=.8, instr=9), .4, .015), (nota(r, 86, d=.8, instr=9), .35, .075), (nota(r, 62, 69, d=.8, instr=8), .4, .015)]
@Q("voltar", -20, (.6, .1))
def _(r): return [(encaixa(r, 130), .8, .05), (nota(r, 81, d=.5, instr=9), .35), (nota(r, 74, d=.6, instr=9), .35, .06), (areia(r, .2, .06, .05, 1500), .35)]
@Q("nao", -19, (.3, .06))
def _(r): return [(encaixa(r, 110), 1), (encaixa(r, 100), .9, .085), (nota(r, 50, 51, d=.3, instr=8), .3)]          # pedra que não abre
@Q("entra", -17, (.7, .12))
def _(r): return [(encaixa(r, 160), .8), (lamina(r, .6, 2800, .45, .5), .35), (nota(r, 69, 74, 81, d=.8, instr=9), .35, .02)]     # o 2º jogador entrou
@Q("roupa", -21, (.3, .05))
def _(r): return [(norma(grav("kit:foley/foley-fabric-slide", 1)), 1), (norma(grav("kit:foley/foley-fabric-touch", -1)), .7, .08), (lasca(r, 2350), .25, .1)]
@Q("pagina", -24, (.4, .08))
def _(r): return [(norma(grav("kit:everyday-props/props-page-turn", -1)), .8), (lasca(r, 1470), .2)]
@Q("pausa", -19, (.7, .12))
def _(r): return [(encaixa(r, 120), 1), (inverte(nota(r, 62, 69, d=.5, instr=8)), .3), (nota(r, 62, d=.8, instr=14), .35)]

# ---- o título: o nome cai (0,16 s), a luz corta (0,30 s) e o cristal fica soando
@Q("logo", -13.5, (2.2, .2))
def _(r): return [(vento(r, .16, 1200, 500, 260, 1, .7, .3, 1), .6), (pedra(r, 1, .7, 1.2), .8, .16), (K("cinematic-hits/cinematic-slam-big", -2, d=2.2), .8, .16), (lamina(r, 1.4, 2350, 1.2, .8), .55, .30), (vento(r, .25, 1500, 7000, 2500, 1.5, .4, .2, 0), .5, .28), (vidro(r, .8, .5), .3, .32), (brilho(r, (0, 3, 5, 7), .11, 62, 98, 2.6), .35, .36), (_acorde((38, 50, 57, 62, 65), 52, 2.6, 104).mean(1), .4, .2)]
# ---- mapa: chegar perto de um planeta, sair dele, e a cara de cada mundo
@Q("mapa_entra", -17, (1.2, .16))
def _(r): return [(K("whooshes/whoosh-slow-medium", -4), .8), (varre(ruido(.6, r, .5), curva_exp(.6, (0, 200), (.6, 1500)), 1.2) * sino_env(.6, .4, .15) * 3, .7), (nota(r, 50, 57, 62, d=1.0, instr=98), .3, .15)]
@Q("mapa_sai", -20, (1.0, .14))
def _(r): return [(K("whooshes/whoosh-slow-medium", -6), .8), (nota(r, 62, 57, d=.8, instr=98), .25)]
@Q("mundo_ruina", -20, (1.6, .2))
def _(r): return [(cristal(r, 62, 69, 74, 81, d=1.4), .7), (nota(r, 74, 77, 81, d=1.2, instr=98), .3, .05), (areia(r, .4, .1, .1, 1800), .15)]
@Q("mundo_ossara", -20, (1.0, .12))
def _(r): return [(areia(r, .9, .35, .22, 2300), .6), (norma(no_ataque(grav("sp:tabla_ghe8", -3))), .6), (norma(no_ataque(grav("sp:tabla_ghe1", 0))), .4, .18), (guizo(r, .6), .15), (nota(r, 62, 63, 67, d=1.0, instr=104), .35)]
@Q("mundo_karvan", -20, (1.4, .16))
def _(r): return [(trava(r, 190), .6), (servo(r, .5, 120, 240, .4), .2), (_acorde((38, 45, 50, 57), 60, 1.1, 104).mean(1), .7, .05), (zumbido(r, .9, 26, .6), .4)]
@Q("mundo_selvara", -20, (1.0, .14))
def _(r): return [(folhas(r, .7), .35), (nota(r, 62, 69, d=1.0, instr=12), .6), (nota(r, 74, d=1.0, instr=12), .5, .1), (nota(r, 81, d=1.0, instr=12), .45, .2), (np.sin(fase(curva_exp(.22, (0, 2300), (.06, 3300), (.22, 2500)))) * sino_env(.22, .08, .05), .12, .35)]
@Q("mundo_nocthera", -20, (2.4, .26))
def _(r): return [(sino(r, 45, 2.4), .8), (vento(r, 1.6, 300, 900, 350, 2.4, .5, .3, .5), .3), (sussurro(r, .8), .3, .2)]
@Q("mundo_aureon", -20, (1.8, .2))
def _(r): return [(toca([(i * .055, n, .8, 92) for i, n in enumerate((50, 57, 62, 66, 69, 74, 78, 81))], 46, d=1.5, cauda=1.5), .8), (_acorde((62, 66, 69), 52, 1.4, 74).mean(1), .3), (nota(r, 74, d=1.4, instr=14), .3, .4)]
@Q("mundo_sorte", -20, (.8, .12))
def _(r): return [(lasca(r, f), .5, i * .05) for i, f in enumerate((1568, 2093, 1760, 2349, 1976, 2637))] + [(nota(r, 69, 74, d=.8, instr=9), .4, .32)]

# ---- VS: escolheu o palco, as duas faixas correm (0,12 s) e batem (0,34 s)
@Q("comeca", -11.5, (1.4, .16))
def _(r): return [(encaixa(r), .5), (norma(grav("kit:risers-and-fallers/riser-1s-strong", 5))[:N(.34)], .25), (vento(r, .24, 500, 2300, 1400, 1, .85, .3, .8), .8, .1), (K("cinematic-hits/cinematic-metal-big", 0, d=2.0), .8, .34), (pedra(r, 1, .7, 1.2), .6, .34), (lamina(r, 1.0, 2350, .8, .4), .3, .34), (toca([(0, 38, 1.4, 122), (0, 50, 1.4, 118), (0, 57, 1.4, 112), (0, 62, 1.4, 112), (0, 65, 1.4, 104)], 61, d=1.8, cauda=1.5), .5, .34)]
# ---- luta
def _bronze(r, n, v=112, d=2.6): return toca([(0, n, d, v), (0, n - 12, d, v - 10)], 14, 8, d=d, cauda=1.5)
@Q("round", -15, (1.6, .18))
def _(r): return [(_bronze(r, 62), .7), (K("cinematic-hits/cinematic-drum-big", 0, d=1.6), .7), (toca([(.42, 38, .3, 88), (.62, 38, .3, 96), (.78, 38, .3, 104), (.92, 38, .3, 110), (1.04, 38, .3, 116), (1.14, 38, .3, 122)], 47, d=1.9, cauda=1.0), .5)]       # sino e o rufo que pede a luta
@Q("round_final", -13.5, (2.2, .22))
def _(r): return [(_bronze(r, 57, 120), .7), (_bronze(r, 50, 118), .6, .02), (K("cinematic-hits/cinematic-drum-massive", -2, d=2.0), .7), (_acorde((38, 50, 57, 62, 65), 52, 1.8, 112).mean(1), .5), (toca([(.3 + i * .085 * (1 - i * .02), 38, .2, 84 + 4 * i) for i in range(10)], 47, d=1.9, cauda=1.0), .5)]
@Q("lutem", -11.5, (1.2, .14))
def _(r): return [(lamina(r, 1.0, 2600, .8, .9), .4), (K("cinematic-hits/cinematic-slam-big", 0, d=1.6), .9), (toca([(0, 38, .5, 124), (0, 50, .5, 122), (0, 57, .5, 116), (0, 62, .5, 116)], 61, d=1.0, cauda=1.0), .6), (toca([(0, 38, .5, 124)], 47, d=1.0), .5)]
@Q("tempo", -14, (1.8, .2))
def _(r): return [(_bronze(r, 62, 118), .8, i * .38) for i in range(3)] + [(tique(r), .3, i * .19) for i in range(6)]
@Q("perfeito", -14.5, (2.4, .22))
def _(r): return [(toca([(i * .06, n, 2.0, 100) for i, n in enumerate((38, 50, 57, 62, 65, 69, 74, 77, 81))], 46, d=2.6, cauda=1.6), .6), (_acorde((50, 57, 62, 66, 69), 52, 2.4, 112).mean(1), .75), (_bronze(r, 62, 108), .35, .1), (lamina(r, 1.0, 2800, .8, .4), .25, .5)]
@Q("nocaute", -9.5, (2.2, .2))
def _(r): return [(K("cinematic-hits/cinematic-slam-massive", -1, d=3.4), 1), (vidro(r, 1.6, 1), .55, .02), (norma(grav("kit:booms-and-bass/bass-sub-drop-long")), .6, .03), (_bronze(r, 50, 122, 3.4), .5, .06), (pedra(r, 1, 1, 1.6), .5), (_acorde((38, 45, 50, 53), 52, 2.6, 96).mean(1), .3, .25)]
@Q("conta", -19, (1.2, .16))
def _(r): return [(encaixa(r, 120), .7), (nota(r, 50, d=1.0, instr=14), .5)]             # CONTINUAR? 9, 8, 7...
