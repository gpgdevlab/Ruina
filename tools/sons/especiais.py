"""Os sons dos especiais, um por momento. O nome é <tipo do especial>_<fase>, e o jogo toca quando a fase começa (som.gd):
"_solta" = o projétil saiu, "_acerta" = pegou no rival, "_acaba" = o projétil morreu no vazio. Sem fase = o começo do especial.
Os tempos (quanto dura a carga, quando bate) vieram das lutas gravadas, então cada som cabe no movimento dele."""
from lutadores import *
from lutadores import _acorde, _tam, _marcha, _varko, _fera_robo, _bote

def K(n, s=0.0, **k): return norma(no_ataque(grav("kit:" + n, s, **k)))
def SP(n, s=0.0, **k): return norma(no_ataque(grav("sp:" + n, s, **k)))
def boom(r, s=0.0, d=1.1): return soma((K("booms-and-bass/boom-hit-strong", s, d=d), 1), (baque(r, 90 * 2 ** (s / 12), 34, .5, .6, 2.2), .6))      # o grave dos golpes grandes
def sobe(r, d, s=0.0): x = norma(grav("kit:risers-and-fallers/riser-1s-strong", s)); x = x[:int(np.argmax(np.abs(x)))]; return bordas(x[-N(d):], d * .3, .012)   # sobe e corta no tempo certo
def puxa(r, d=0.45, s=0.0): x = norma(grav("kit:reverse-whooshes/reverse-whoosh-medium-strong", s)); k = int(np.argmax(np.abs(x))); return bordas(x[max(0, k - N(d)):k + N(.03)], .03, .02)
def voa(r, s=0.0, d=0.5): return dura(norma(grav("kit:whooshes/whoosh-medium-hard", s)), d, .1)
def esmaga(r, s=0.0, d=1.4): return K("cinematic-hits/cinematic-slam-big", s, d=d)
def brado(r, s=0.0, d=1.6): return K("cinematic-hits/cinematic-metal-big", s, d=d)
def trinca(r, d=0.5, s=0.0): return norma(dura(no_ataque(grav("kit:appear-and-vanish/appear-burst", s)), d))
def arpejo(r, notas, passo, instr=9, d=0.9, v=92, sobe_=True): return norma(toca([(i * passo, n, .5, v + (3 * i if sobe_ else 0)) for i, n in enumerate(notas)], instr, d=d, cauda=1.2))
def raspa(r, d, f0, f1, q=1.4): return bordas(varre(ruido(d, r), curva_exp(d, (0, f0), (d, f1)), q) * curva(d, (0, 0), (d * .3, 1), (d, .2)) * 2.4, .004, .03)

E = {}
def e(nome, alvo, eco=(0.5, 0.1), **op):
    """@e("ysolde/selo", -17): a função devolve as camadas (som, volume, começo)"""
    def m(f): E[nome] = (alvo, eco, op, f); return f
    return m

# ================================================================ A RUÍNA
# YSOLDE: cavaleira das runas. Lança, sinos de runa, portão de ferro.
@e("ysolde/selo", -18)
def _(r): return [(arpejo(r, (74, 77, 81, 86), .085, 9, .8), .5), (raspa(r, .43, 700, 2600), .3), (zumbido(r, .45, 50, .3), .4)]
@e("ysolde/selo_solta", -15)
def _(r): return [(voa(r, -2), .7), (nota(r, 62, 69, instr=14, d=.7), .45), (nota(r, 86, d=.5), .25), (baque(r, 120, 60, .2, .25), .4)]
@e("ysolde/selo_acerta", -12.5)
def _(r): return [(boom(r, 2, .8), .8), (nota(r, 62, 69, 74, instr=14, d=1.0, v=112), .6), (gelo(r, .5, .5), .25), (soco(r, .7, .7), .6)]
@e("ysolde/selo_acaba", -19)
def _(r): return [(arpejo(r, (86, 81, 77), .06, 9, .7), .4), (sombra(r, .4, .2, 900), .4)]
@e("ysolde/grade", -18)
def _(r): return [(arpejo(r, (62, 65, 69), .1, 14, .9), .5), (corrente(r, .4, 26, 1500), .4), (zumbido(r, .4, 38, .4), .5)]
@e("ysolde/grade_desce", -16)
def _(r): return [(corrente(r, .3, 90, 1700), .7), (raspa(r, .16, 2600, 500), .5)]
@e("ysolde/grade_pe", -12.5)
def _(r): return [(brado(r, 3, 1.2), .7), (metal(r, 196, 1.0, .8), .6), (trava(r, 170), .6), (pedra(r, .5, .5, .5), .35), (nota(r, 50, 57, instr=14, d=1.0), .3)]
@e("ysolde/grade_acerta", -12.5)
def _(r): return [(metal(r, 330, .6, .9), .6), (soco(r, .7, .8), .7), (nota(r, 74, 81, d=.6), .3)]
@e("ysolde/grade_some", -20)
def _(r): return [(arpejo(r, (81, 77, 74, 69), .07, 9, .8), .4), (corrente(r, .35, 22, 2300), .2), (sombra(r, .5, .3, 700), .35)]

# MORROWEN: raízes. Estalo, rangido e folha.
@e("morrowen/semente", -19)
def _(r): return [(folhas(r, .35), .6), (rangido(r, .35, 60, 1.2), .5)]
@e("morrowen/semente_plantada", -17)
def _(r): return [(madeira(r, 240, 0), .7), (areia(r, .3, .2, .2, 1500), .4), (folhas(r, .4), .4, .05)]
@e("morrowen/semente_brota", -14)
def _(r): return [(rangido(r, .4, 80, 1.1), .6), (trinca(r, .5, -3), .8, .05), (folhas(r, .5), .4, .05), (baque(r, 110, 45, .2, .3), .6)]
@e("morrowen/semente_acerta", -14)
def _(r): return [(madeira(r, 260, 1), 1), (rangido(r, .45, 95, .9), .5, .05), (soco(r, .4, .4), .4)]
@e("morrowen/muralha", -19)
def _(r): return [(rangido(r, .3, 55, .8), .8), (areia(r, .25, .6, .2, 900), .4)]
@e("morrowen/muralha_sobe", -12)
def _(r): return [(pedra(r, .8, .8, .9), .7), (madeira(r, 190, 1), .8, .02), (madeira(r, 240, 1), .6, .09), (rangido(r, .7, 60, .7), .55, .03), (folhas(r, .8), .35, .06), (boom(r, -2, .9), .6)]
@e("morrowen/raizes_acerta", -13)
def _(r): return [(madeira(r, 210, 1), 1), (soco(r, .8, .5), .6), (folhas(r, .4), .3)]
@e("morrowen/muralha_prende", -15)
def _(r): return [(rangido(r, .6, 75, .75), .9), (madeira(r, 300, .5), .5, .12), (madeira(r, 260, .4), .5, .24)]

# CALYX: alquimista. Vidro, rolha, poção borbulhando.
@e("calyx/agulha", -19)
def _(r): return [(tilinta(r, .35, 1700), .4), (K("pops/pop-medium-out"), .7, .1), (bolhas(r, .3, 7), .4, .08)]
@e("calyx/agulha_solta", -16)
def _(r): return [(K("whooshes/whoosh-fast-hard", 5), .6), (tilinta(r, .35, 2600), .35), (vapor(r, .16, 6500), .35)]
@e("calyx/agulha_acerta", -14.5)
def _(r):   # a amostra enche o frasco: "glu-glu" subindo
    L = [(soco(r, .1, .8), .55), (tilinta(r, .5, 2093), .5)]
    for i in range(7): L.append((bolha(r, 300 * 1.16 ** i, .07), .6, .06 + i * .055))
    return L
@e("calyx/agulha_acaba", -21)
def _(r): return [(vidro(r, .3, .2), .6), (tilinta(r, .3, 2300), .4)]
@e("calyx/catalisador", -17)
def _(r): return [(tilinta(r, .4, 1500), .4), (tilinta(r, .4, 1780), .4, .08), (tilinta(r, .4, 2100), .4, .16), (bolhas(r, .55, 26, 250, 1600), .55), (sobe(r, .4, 2), .25)]
@e("calyx/catalisador_solta", -16)
def _(r): return [(voa(r, 0), .6), (tilinta(r, .4, 1900), .35), (bolhas(r, .4, 10), .3)]
@e("calyx/catalisador_estoura", -12.5)
def _(r): return [(vidro(r, .7, 1), .7), (K("cinematic-hits/cinematic-slam-big", 6, d=.6), .6), (fogo(r, .6, .06, 900, .4), .6), (bolhas(r, .8, 24, 200, 1200), .4, .05), (vapor(r, .5), .35, .03)]
@e("calyx/catalisador_acerta", -13)
def _(r): return [(soco(r, .6, .7), .8), (vidro(r, .6, .8), .6), (vapor(r, .4), .35)]
@e("calyx/espelho", -17)
def _(r): return [(lamina(r, .7, 2400, .6, .3), .3), (bordas(SP("ambi_glass_rub", 5, d=.7), .1, .3), .4), (tilinta(r, .6, 2350), .35)]
@e("calyx/espelho_quebra", -12)
def _(r): return [(vidro(r, 1.1, 1), 1), (vidro(r, .8, .8), .6, .05), (puxa(r, .2, 4), .3), (boom(r, 3, .6), .5)]
@e("calyx/espelho_acerta", -13)
def _(r): return [(soco(r, .7, .8), .8), (vidro(r, .7, .8), .6)]

# GRAEL: sineiro. Bronze.
@e("grael/cupula", -18)
def _(r): return [(corrente(r, .2, 40, 1300), .5), (metal(r, 180, .3), .5)]
@e("grael/cupula_dobre", -11.5)
def _(r): return [(sino(r, 45, 3.2, 1.2), 1), (brado(r, 0, 1.6), .5), (boom(r, -3, 1.0), .5)]
@e("grael/cupula_eco", -19)
def _(r): return [(inverte(sino(r, 45, .8))[-N(.7):], .6), (baixa(sino(r, 38, 1.4), 500), .8, .3)]      # o silêncio engole o resto do som
@e("grael/cupula_acerta", -14)
def _(r): return [(soco(r, .9, .5), .9), (metal(r, 220, .6), .5)]
@e("grael/sino", -18)
def _(r): return [(corrente(r, .35, 30, 1200), .5), (metal(r, 160, .5), .4), (vento(r, .4, 160, 700, 240, peso=1), .5)]
@e("grael/sino_cai", -17)
def _(r): return [(vento(r, .22, 900, 420, 180, 1.0, .7, .3, 1), 1)]
@e("grael/sino_bate", -11)
def _(r): return [(sino(r, 38, 2.4, 1.5), .8), (brado(r, -2, 1.6), .7), (pedra(r, 1, .9, 1.0), .7), (boom(r, -4, 1.2), .7)]
@e("grael/sino_onda_ativa", -17)
def _(r): return [(baixa(ruido(.7, r, 1.2), 320) * curva(.7, (0, 0), (.08, 1), (.7, 0)) * 3, 1), (pingos(r, .6, 12, 500, 1400, .01, .03, .4), .4)]
@e("grael/sino_onda_acerta", -13.5)
def _(r): return [(soco(r, .8, .5), .9), (pedra(r, .5, .5, .5), .5)]

# VESPERA: mariposa. Asa, luz falsa, sino mole.
@e("vespera/voo", -17)
def _(r): return [(asas(r, .45, 11, 700), .9), (vento(r, .35, 300, 1500, 900), .5), (arpejo(r, (74, 77, 80), .07, 8, .6), .3)]
@e("vespera/voo_mergulho", -16)
def _(r): return [(raspa(r, .3, 2600, 600, 1.1), .8), (asas(r, .3, 15, 900), .4), (vento(r, .3, 1800, 900, 400, peso=.8), .6)]
@e("vespera/voo_acerta", -13)
def _(r): return [(soco(r, .65, .6), .8), (sombra(r, .6, .1, 520), .6), (nota(r, 74, 80, instr=8, d=.8), .35), (pingos(r, .6, 18, 3000, 8000, .04, .15), .2)]
@e("vespera/voo_volta_tras", -20)
def _(r): return [(asas(r, .5, 9, 600), 1)]
@e("vespera/lanterna", -19)
def _(r): return [(arpejo(r, (86, 80, 77, 74), .09, 8, 1.0), .5), (asas(r, .45, 13, 1100), .35)]
@e("vespera/lanterna_sobe", -16)
def _(r): return [(portal(r, .7, 50, .3, .3), .45), (fogo(r, .5, .2, 600, .1), .5), (nota(r, 62, 68, 74, instr=8, d=1.2), .45)]        # a luz acende: "vuuum" morno
@e("vespera/lanterna_paira", -21)
def _(r): return [(asas(r, 1.1, 12, 1200), .6), (_acorde((74, 77, 80), 92, 1.4, 80).mean(1), .4)]
@e("vespera/lanterna_mergulho", -17)
def _(r): return [(asas(r, .5, 16, 1300), .8), (raspa(r, .35, 1200, 3200), .4)]
@e("vespera/lanterna_acerta", -17)
def _(r): return [(tapa(r, 1300, .04), .7), (asas(r, .16, 14, 1500), .6), (nota(r, int(r.choice([74, 77, 80, 86])), instr=8, d=.35), .3)]

# ================================================================ OSSARA
# VESSRA: serpente das dunas. Areia, guizo, verme.
@e("vessra/duna", -18)
def _(r): return [(guizo(r, .7), .9), (areia(r, .5, .3, .2, 1900), .4), (sussurro(r, .4), .25)]          # o guizo chama o verme
for _n in (1, 2, 3): e(f"vessra/duna_batida_{_n}", -20 + _n * 1.7)(lambda r, n=_n: [(baque(r, 95 + 8 * n, 48, .22, .3, 2.2), 1), (areia(r, .3, .15, .15, 2200), .3 + .1 * n), (guizo(r, .25), .1 * n)])
@e("vessra/duna_onda", -17)
def _(r): return [(areia(r, .5, .5, .25, 1300), .9), (baixa(ruido(.5, r, 1.4), 160) * curva(.5, (0, 0), (.4, 1), (.5, .5)) * 3, 1), (guizo(r, .5), .2)]
@e("vessra/duna_funil", -16)
def _(r): return [(areia(r, .4, .8, .3, 1700), .8), (baixa(ruido(.4, r, 1.4), 140) * curva(.4, (0, .2), (.35, 1), (.4, .6)) * 3.4, 1), (rugido(r, ((0, -14), (.4, -8)), .3), .4)]
@e("vessra/duna_sobe", -11)
def _(r): return [(rugido(r, ((0, -9), (.18, -3), (1.2, -13)), .5, 0, (60, 95, 45)), .9), (areia(r, .9, .12, .2, 1600), .8), (pedra(r, 1, .8, .9), .5), (boom(r, -5, 1.2), .8)]
@e("vessra/duna_acerta", -13)
def _(r): return [(soco(r, 1, .6), .9), (areia(r, .4, .1, .15), .5), (madeira(r, 190, .6), .4)]       # a bocada
@e("vessra/duna_desce", -18)
def _(r): return [(areia(r, .9, .25, .25, 1100), 1), (baixa(ruido(.8, r, 1.4), 150) * curva(.8, (0, 1), (.8, 0)) * 3, .8)]
@e("vessra/nado", -16)
def _(r): return [(areia(r, .5, .2, .15, 1700), 1), (raspa(r, .35, 1900, 380, .8), .5), (baque(r, 100, 45, .2, .3), .4)]
@e("vessra/nado_viaja", -19)
def _(r): return [(areia(r, .75, .5, .35, 1500), .9), (guizo(r, .7), .18), (baixa(ruido(.7, r, 1.3), 190) * sino_env(.7, .35, .2) * 3, .7)]
@e("vessra/nado_sai", -14.5)
def _(r): return [(areia(r, .6, .1, .14, 2400), 1), (lamina(r, .5, 3700, .4), .45), (vento(r, .3, 500, 2600, 900), .5)]
@e("vessra/nado_acerta", -13)
def _(r): return [(soco(r, .6, .8), .9), (lamina(r, .4, 3500, .3), .4), (areia(r, .5, .1, .15), .5)]

# OGRUM: ferreiro de basalto. Bigorna, brasa, pedra.
@e("ogrum/forja", -16)
def _(r): return [(pedra(r, .5, .4, .4), .6), (vento(r, .3, 150, 800, 200, peso=1.2), .8)]
@e("ogrum/forja_martela", -14)
def _(r): return [(pedra(r, .8, .5, .6), .8), (metal(r, 261, .5), .4), (fogo(r, .5, .2, 600, .3), .4)]                               # a bigorna sai do chão
for _n, _f in ((1, 392), (2, 440), (3, 330)): e(f"ogrum/forja_batida_{_n}", -14 + _n)(lambda r, n=_n, f=_f: [(metal(r, f, .7 + .25 * n, .95), .8), (metal(r, f * 2.01, .4, .9), .3), (soco(r, .5 + .15 * n, .6), .6), (pingos(r, .4, 8 + 6 * n, 2500, 7000, .01, .04, .25), .3), (boom(r, 0, .8), .25 * (n - 1))])
@e("ogrum/forja_acerta", -19)
def _(r): return [(vapor(r, .5, 4600), 1), (fogo(r, .3, .1, 900, .2), .25)]                                                        # ferro em brasa na pele: "tssss"
@e("ogrum/forja_solta", -12)
def _(r): return [(boom(r, -2, 1.1), .9), (vapor(r, .8, 3600), .7), (fogo(r, .8, .08, 800, 1), .7), (pedra(r, .8, .6, .8), .4)]
def _bloco(r, f): return soma((madeira(r, f, .15), .5), (pedra(r, .35, .3, .35), .6))
@e("ogrum/armadura", -15)
def _(r): return [(raspa(r, .38, 700, 1500, 1), .6), (_bloco(r, 430), .7, .1), (_bloco(r, 300), 1, .3), (zumbido(r, .7, 31, .3), .5), (fogo(r, .6, .4, 500, .4), .2, .2)]    # placas de basalto se fechando
@e("ogrum/armadura_aguenta", -13)
def _(r): return [(pedra(r, .8, .6, .6), 1), (metal(r, 174, .4), .3), (pingos(r, .4, 10, 2500, 6000, .01, .03), .25)]
@e("ogrum/armadura_acerta", -11.5)
def _(r): return [(soco(r, 1, .3), .5), (pedra(r, 1, 1.4, 1.1), .9), (raspa(r, .5, 1300, 300, 1), .5, .03), (baque(r, 80, 30, .5, .7), .4), (fogo(r, .7, .35, 650, .8), .4, .1)]      # a placa revida: laje, cascalho e o fogo de dentro

# ================================================================ NOCTHERA
# CRYSSE: rainha do inverno. Estalo de gelo, celesta, vento.
@e("crysse/joia", -18)
def _(r): return [(gelo(r, .5, .8), .6), (arpejo(r, (74, 81, 86, 89), .08, 8, .8), .45), (sobe(r, .35, 7), .2)]
@e("crysse/joia_solta", -16.5)
def _(r): return [(vento(r, .6, 500, 1900, 800, 2.4, .3, .25, .3), .8), (pingos(r, .7, 20, 3500, 8000, .06, .25), .3), (nota(r, 86, 93, instr=8, d=.8), .3)]
@e("crysse/joia_acerta", -12.5)
def _(r): return [(gelo(r, .9, 1), .8), (vidro(r, .5, .6), .4), (trinca(r, .45, 6), .6), (soco(r, .4, .5), .5), (nota(r, 74, 81, 86, instr=8, d=1.0), .35)]             # congelou: "crrrsh-tim"
@e("crysse/joia_acaba", -19)
def _(r): return [(vidro(r, .6, .5), .6), (gelo(r, .5, .5), .5)]
@e("crysse/inverno", -17)
def _(r): return [(vento(r, .55, 300, 1400, 500, 2.0, .6, .25, .5), .8), (arpejo(r, (69, 74, 77), .1, 8, .8), .35), (gelo(r, .4, .4), .3, .1)]
@e("crysse/inverno_corre", -14.5)
def _(r):   # o gelo corre pelo chão: estalos cada vez mais longe
    L = [(baque(r, 120, 45, .2, .3), .7), (vento(r, .8, 700, 2200, 900, 1.6, .3, .3), .4)]
    for i in range(12): t = i * .055 + r.uniform(0, .02); L.append((soma((trinca(r, .2, 5 + r.uniform(-3, 3)), .8), (gelo(r, .2, .5), .4)), .95 * .93 ** i, t))
    return L
@e("crysse/inverno_acerta", -13)
def _(r): return [(trinca(r, .5, 3), .8), (gelo(r, .7, 1), .7), (soco(r, .5, .5), .5), (nota(r, 81, 86, instr=8, d=.8), .3)]
@e("crysse/inverno_some", -13.5)
def _(r): return [(vidro(r, .9, 1), .8), (gelo(r, .8, .8), .5), (boom(r, 4, .5), .4)]                                             # o gelo arrebenta

# TISNE: sombra líquida.
@e("tisne/plana", -20)
def _(r): return [(sombra(r, .8, .3, 420), .7), (bolhas(r, .6, 8, 120, 420), .4)]
@e("tisne/tisne_rajada", -17)
def _(r): return [(bolhas(r, .3, 14, 110, 520), .7), (gosma(r, .3, 380, 1), .5), (raspa(r, .25, 260, 900, 2.6), .5)]
for _n in (1, 2, 3): e(f"tisne/tisne_rajada_jato_{_n}", -15)(lambda r: [(gosma(r, .3, r.uniform(620, 900), 1), 1), (vento(r, .2, 700, 2200, 900, 1.8), .4)])
@e("tisne/tisne_rajada_fim", -13.5)
def _(r): return [(gosma(r, .5, 480, 1), 1), (vento(r, .35, 400, 1700, 500, 1.6, peso=.8), .6), (baque(r, 100, 40, .3, .4), .6)]
for _n in (1, 2): e(f"tisne/tisne_mancha_acerta_{_n}", -14.5)(lambda r: [(gosma(r, .35, r.uniform(480, 640), 1), 1), (soco(r, .3, .3), .45)])
@e("tisne/tisne_mancha_acaba", -20)
def _(r): return [(gosma(r, .3, 420, 1), .8), (bolhas(r, .3, 5, 120, 400), .4)]
@e("tisne/tisne_eclipse", -15.5)
def _(r): return [(puxa(r, .45, -7), .7), (_acorde((38, 39, 44), 52, .7, 96).mean(1) * 1.0, .45), (bolhas(r, .45, 16, 90, 380), .5), (sussurro(r, .5), .35)]       # a luz é puxada para dentro
@e("tisne/tisne_eclipse_onda", -11)
def _(r): return [(boom(r, -5, 1.4), 1), (gosma(r, .7, 330, 1), .8), (SP("ambi_dark_woosh", 0, d=1.6), .5), (bolhas(r, 1.0, 26, 100, 600), .4, .15)]
@e("tisne/tisne_eclipse_acerta", -13)
def _(r): return [(soco(r, 1, .4), .9), (gosma(r, .5, 400, 1), .7)]
@e("tisne/tisne_eclipse_refaz", -19)
def _(r): return [(inverte(gosma(r, .5, 420, 1)), .8), (bolhas(r, .5, 10, 110, 450), .5)]

# VAELOR: cavaleiro de brasa. Labareda e lâmina de energia.
def _energia(r, d, n=45): f = hz(n) * (1 + .02 * np.sin(2 * np.pi * 6 * T(d))); return norma(varre(serra(f) + serra(f * 1.008) + .6 * quadrada(f * .5), curva_exp(d, (0, 500), (d * .3, 2400), (d, 500)), 1.6, "baixa"))
@e("vaelor/vaelor_corte", -17)
def _(r): return [(fogo(r, .5, .5, 700, .7), .8), (_energia(r, .4, 38) * curva(.4, (0, 0), (.33, 1), (.4, .6)), .45), (lamina(r, .4, 1900, .3), .2)]
@e("vaelor/vaelor_corte_solta", -13.5)
def _(r): return [(vento(r, .5, 500, 2600, 500, 1.2, .25, .2, .8), .8), (_energia(r, .5, 45) * curva(.5, (0, 1), (.5, 0)), .5), (fogo(r, .6, .12, 1000, .8), .8), (lamina(r, .5, 2100, .4), .3)]
@e("vaelor/vaelor_corte_acerta", -12)
def _(r): return [(soco(r, .8, .8), .8), (_energia(r, .3, 50) * curva(.3, (0, 1), (.3, 0)), .4), (fogo(r, .6, .08, 1000, 1), .8), (boom(r, 1, .7), .4)]
@e("vaelor/vaelor_corte_acaba", -20)
def _(r): return [(fogo(r, .5, .1, 700, .8), 1)]
@e("vaelor/vaelor_ascensao", -18)
def _(r): return [(fogo(r, .3, .6, 600, .4), .8), (baque(r, 90, 40, .2, .3), .5)]
@e("vaelor/vaelor_ascensao_sobe", -12.5)
def _(r):   # sobe girando: três voltas de lâmina em chama
    L = [(fogo(r, .9, .35, 900, 1), 1), (boom(r, 0, .8), .4)]
    for i in range(4): L.append((soma((vento(r, .2, 700 * 1.12 ** i, 2300 * 1.1 ** i, 800, 1.1, peso=.6), 1), (_energia(r, .18, 45 + 2 * i) * sino_env(.18, .08, .04), .5)), .75, .02 + i * .13))
    return L
@e("vaelor/vaelor_ascensao_acerta", -13)
def _(r): return [(soco(r, .7, .8), .8), (lamina(r, .4, 2200, .3), .4), (fogo(r, .5, .08, 1000, 1), .7)]

# ================================================================ KARVAN
# ROMA: legionária de armadura a vapor.
@e("roma/roma_punho", -17)
def _(r): return [(trava(r, 230), .8), (servo(r, .4, 70, 160, .8), .35), (vento(r, .35, 160, 500, 250, peso=1), .4)]
@e("roma/roma_punho_vapor", -14)
def _(r): return [(vapor(r, .16, 4600), .7), (metal(r, 520, .1, .7), .35), (K("mechanical/mechanical-lock-heavy", -2), .5)]
@e("roma/roma_punho_soco", -12.5)
def _(r): return [(pistao(r, .5), .9), (vento(r, .3, 300, 1700, 400, peso=1.2), .7), (vapor(r, .7, 3800), .5, .04), (_marcha(r).mean(1), .15)]
@e("roma/roma_punho_acerta", -10.5)
def _(r): return [(soco(r, 1, .9), .9), (brado(r, 2, 1.4), .8), (metal(r, 208, .9, .8), .5), (boom(r, -2, 1.1), .7), (vapor(r, .6, 3600), .3, .08)]
@e("roma/roma_punho_aguenta", -13)
def _(r): return [(metal(r, 262, .7, .9), .8), (soco(r, .6, .6), .6)]
@e("roma/roma_via", -17)
def _(r): return [(servo(r, .3, 90, 220), .5), (trava(r, 210), .7), (vapor(r, .3), .4, .06)]
@e("roma/roma_via_via", -11.5)
def _(r): return [(brado(r, 0, 1.3), .7), (pedra(r, 1, .9, 1.0), .8), (pistao(r, .5), .5), (boom(r, -3, 1.1), .7)]
@e("roma/roma_via_coluna", -13)
def _(r): return [(pistao(r, .4), .8), (pedra(r, .6, .6, .5), .7), (metal(r, 300, .3), .4)]
@e("roma/roma_via_acerta", -12.5)
def _(r): return [(soco(r, 1, .8), .9), (metal(r, 247, .6, .8), .5), (vapor(r, .4), .35)]

# NYRA: choque. Bastão carregado.
@e("nyra/nyra_choque", -17)
def _(r): return [(sen(curva_exp(.32, (0, 500), (.32, 3400))) * curva(.32, (0, .2), (.28, 1), (.32, 0)), .16), (raio(r, .3, 120, .5), .6), (zumbido(r, .32, 50, .9), .5)]   # capacitor enchendo
@e("nyra/nyra_choque_bate", -16)
def _(r): return [(vento(r, .26, 600, 2600, 800, peso=.4), .9), (raio(r, .2, 130, .3), .35)]
@e("nyra/nyra_choque_acerta", -11.5)
def _(r): return [(raio(r, .85, 75, 1), .9), (soco(r, .7, .8), .7), (boom(r, 4, .5), .4), (raio(r, .3, 140, .6), .4, .4)]
@e("nyra/nyra_chave", -17)
def _(r): return [(vento(r, .3, 400, 2100, 700), .9), (norma(grav("kit:foley/foley-fabric-slide")), .3)]
@e("nyra/nyra_chave_torce", -14.5)
def _(r): return [(tapa(r, 900, .06), .8), (norma(grav("kit:foley/foley-fabric-touch", -3)), .5), (raio(r, .2, 110, .5), .5, .02)]
@e("nyra/nyra_chave_acerta", -11.5)
def _(r): return [(soco(r, 1, .7), .8), (baque(r, 110, 40, .35, .5, 2.4), .8), (raio(r, .5, 80, .9), .55), (K("cinematic-hits/cinematic-slam-big", 4, d=.6), .5)]

# HEXAGOR: seis feras, uma máquina.
@e("hexagor/hexagor_punho", -16)
def _(r): x = R("foguete_voa.ogg", d=.5); d = len(x) / SR; return [(R("chama.ogg", 2, d=.4), .6), (varre(x, curva_exp(d, (0, 260), (.3, 2600), (d, 3200)), .8) * curva(d, (0, .1), (.3, 1), (d, .6)) * 1.6, .8, .04)]                      # o motor pega
@e("hexagor/hexagor_punho_solta", -12.5)
def _(r): d = 1.3; v = fita(R("foguete_voa.ogg", d=1.6), (0, 3), (.25, 5), (1.3, -7))[:N(d)]; return [(boom(r, 0, .9), .7), (K("whooshes/whoosh-medium-hard", -5, d=.9), .8), (R("chama.ogg", -4), .8), (v * curva(len(v) / SR, (0, .3), (.08, 1), (.5, .7), (len(v) / SR, 0)), .7), (R("bola_de_fogo.ogg", -4), .4)]       # foguete saindo e indo embora
@e("hexagor/hexagor_punho_acerta", -11.5)
def _(r): return [(boom(r, -3, 1.2), 1), (K("booms-and-bass/boom-hit-strong", 3, d=.9), .5), (R("bola_de_fogo.ogg", -7), .7), (fogo(r, .7, .02, 900, .2), .5)]       # foguete explodindo
@e("hexagor/hexagor_punho_encaixa", -16)
def _(r): v = fita(R("foguete_voa.ogg", d=.6), (0, -3), (.45, 2)); return [(v * curva(len(v) / SR, (0, 0), (.12, 1), (.3, .7), (len(v) / SR, 0)), 1), (baque(r, 130, 60, .08, .14), .5, .3)]            # volta freando no jato
@e("hexagor/hexagor_lamina", -14.5)
def _(r):   # seis travas, uma por fera, e a energia sobe
    L = [(zumbido(r, .62, 38, 1), .7), (sobe(r, .57, -3), .35)]
    for i in range(6): L.append((trava(r, 170 * 1.12 ** i), .4 + .06 * i, i * .085));
    return L
@e("hexagor/hexagor_lamina_desce", -12)
def _(r): return [(vento(r, .5, 300, 1900, 300, 1.0, .35, .2, 1.5), 1), (_energia(r, .5, 38) * curva(.5, (0, 1), (.5, 0)), .6), (rugido(r, ((0, 0), (.2, 4), (.7, -5)), .5), .5)]
@e("hexagor/hexagor_lamina_acerta", -11.5)
def _(r): return [(soco(r, 1, .9), .8), (_energia(r, .4, 45) * curva(.4, (0, 1), (.4, 0)), .5), (brado(r, 1, 1.2), .6), (lamina(r, .6, 1700, .5), .3)]
@e("hexagor/hexagor_lamina_chao", -10.5)
def _(r): return [(esmaga(r, -1, 1.8), .8), (pedra(r, 1, 1, 1.2), .8), (boom(r, -5, 1.4), .9), (brado(r, -2, 1.8), .5)]
# a transformação da entrada: cada fera chega, encaixa, os olhos acendem e ele ruge
@e("hexagor/chega", -15)
def _(r): return [(vento(r, .9, 180, 1300, 260, .9, .45, .24, 1.2), 1), (asas(r, .9, 6, 420), .5), (servo(r, .5, 130, 330), .3, .1), (rugido(r, ((0, -1), (.2, 3), (.6, -5)), .5), .35, .15)]      # uma fera de aço passa voando
@e("hexagor/monta", -13)
def _(r): return [(vento(r, .35, 300, 1500, 500, peso=1), .5), (trava(r, 210), .9), (servo(r, .25, 200, 420), .4, .06), (rugido(r, ((0, 3), (.1, 6), (.3, 0)), .4), .25)]
@e("hexagor/monta_forte", -11.5)
def _(r): return [(trava(r, 160), 1), (brado(r, 1, 1.2), .6), (boom(r, 0, .9), .5), (vapor(r, .5), .35, .05)]
@e("hexagor/acende", -14)
def _(r): return [(zumbido(r, .7, 38, 1), .8), (sobe(r, .4, 0), .35), (_acorde((50, 57, 62), 62, .9, 104).mean(1), .4, .1)]
@e("hexagor/desperta", -11)
def _(r): return [(rugido(r, ((0, -4), (.35, 1), (1.4, -9)), .5), .9), (_acorde((38, 50, 57, 62, 66), 62, 1.8, 118).mean(1), .55), (boom(r, -3, 1.3), .7), (brilho(r, (0, 2, 5, 7, 10), .06, 74, 9, 1.4), .25, .05)]

# ================================================================ SELVARA
# ODRANE: mergulhador do abismo. Tudo debaixo d'água.
@e("odrane/mergulho", -15)
def _(r): return [(respingo(r, .9, 1), 1), (bolhas(r, .8, 18, 160, 700), .3, .15), (baque(r, 110, 40, .25, .35), .5)]
@e("odrane/mergulho_viaja", -19)
def _(r): return [(baixa(ruido(.5, r, 1.2), 340) * sino_env(.5, .25, .14) * 3, 1), (bolhas(r, .5, 14, 140, 600), .6)]
@e("odrane/mergulho_maos", -13.5)
def _(r): return [(respingo(r, .8, 1), .9), (baleia(r, .8, 95), .5), (coro(r, (38, 39, 44), .9, 105, 52), .35)]
@e("odrane/mergulho_acerta", -13)
def _(r): return [(soco(r, .8, .5), .8), (respingo(r, .5, .8), .7)]
@e("odrane/mergulho_emerge", -16.5)
def _(r): return [(respingo(r, .8, .8), 1), (bolhas(r, .5, 12), .4)]
@e("odrane/ancora", -17)
def _(r): return [(corrente(r, .35, 55, 1300), .8), (vento(r, .35, 200, 900, 400, peso=.8), .6)]
@e("odrane/ancora_solta", -14)
def _(r): return [(corrente(r, .5, 110, 1500), .8), (vento(r, .45, 300, 1500, 400, peso=1), .7), (metal(r, 180, .4), .3)]            # a corrente desenrola: "trrrrr"
@e("odrane/ancora_acerta", -12.5)
def _(r): return [(metal(r, 208, .9, .9), .7), (soco(r, .8, .6), .8), (respingo(r, .5, .6), .35), (corrente(r, .4, 60, 1500), .5, .08)]
@e("odrane/ancora_acaba", -19)
def _(r): return [(corrente(r, .5, 60, 1400), .8), (metal(r, 175, .4), .3)]

# KESSA: caçadora. Corrente, gancho, dardo de runa.
@e("kessa/kessa_dardo", -19)
def _(r): return [(K("mechanical/mechanical-latch-heavy"), .7), (nota(r, 81, d=.3), .3, .04), (corda_dada(r, .14, .04), .4)]
@e("kessa/kessa_dardo_solta", -14.5)
def _(r): return [(K("swishes-and-zips/zip-out-hard", 3), .5), (vento(r, .22, 1200, 5000, 1800, 1.6, .2, .16), .9), (nota(r, 86, 93, d=.6), .35), (tapa(r, 1700, .03), .4)]    # "thwip"
@e("kessa/kessa_dardo_acerta", -13)
def _(r): return [(soco(r, .45, .9), .8), (madeira(r, 480, .2), .4), (nota(r, 74, 81, 86, d=.8), .4), (raspa(r, .2, 3000, 700), .3)]
@e("kessa/kessa_dardo_acaba", -20)
def _(r): return [(nota(r, 86, 81, d=.5), .5), (madeira(r, 520), .5)]
def _zune(r, s=0.0, v=1.0): x = R("corda_zune.wav", s); return norma(soma((x, 1), (vento(r, len(x) / SR, 380 * 2 ** (s / 12), 1500 * 2 ** (s / 12), 520, 1.4, .5, .2, .4), .7))) * v          # laço cortando o ar
def _aperta(r, d=.4, s=0.0): x = R("madeira_range_%d.ogg" % r.integers(1, 4), 5 + s, d=d); return norma(soma((alta(x, 500), .6), (rangido(r, d, 90, .5), .5), (areia(r, d, .1, .2, 2200), .25)))      # fibra torcendo sob peso
@e("kessa/kessa_corrente", -18)
def _(r): return [(_zune(r, -7), .6), (_zune(r, -5), .75, .14), (_zune(r, -3), .9, .27), (R("corda_mao_2.wav"), .3)]       # gira o laço, cada volta mais depressa
@e("kessa/kessa_corrente_solta", -14.5)
def _(r): return [(_zune(r, -2), 1), (vento(r, .42, 500, 2400, 700, 1.2, .3, .16, .5), .8), (soma(*[(R("corda_mao_1.wav", 4 + i), .8 - .1 * i, i * .055) for i in range(5)]), .45, .05)]         # solta a mão: a corda corre
@e("kessa/kessa_corrente_acerta", -13)
def _(r): return [(tapa(r, 520, .07), .8), (soco(r, .5, .3), .7), (_zune(r, 1), .5, .04), (_zune(r, 4), .5, .11), (tapa(r, 640, .05), .5, .17), (_aperta(r, .3, 3), .7, .2)]       # laça, dá as voltas e aperta
@e("kessa/kessa_corrente_puxa", -15.5)
def _(r): return [(_aperta(r, .45), 1), (vento(r, .5, 260, 1300, 420, 1.1, .5, .24, .9), .7, .06), (R("corda_mao_1.wav", -3), .5, .02), (baque(r, 120, 60, .1, .16), .4)]      # corda esticada, tranco
@e("kessa/kessa_corrente_acaba", -20)
def _(r): return [(R("corda_mao_2.wav", -4), .7), (baque(r, 150, 90, .06, .12), .7, .09), (R("corda_mao_1.wav", -7), .5, .14), (areia(r, .2, .05, .08, 1800), .25, .1)]       # a corda cai no chão

# SAEL: pistola de gelo e cristal.
@e("sael/pistola_abre", -16.5)
def _(r): return [(gelo(r, .3, 1), .6), (arpejo(r, (81, 86, 93), .03, 98, .5), .4), (K("mechanical/mechanical-switch-heavy", 5), .5, .1)]
@e("sael/pistola_some", -20)
def _(r): return [(pingos(r, .4, 24, 3000, 8000, .03, .12), .7), (inverte(gelo(r, .3, .6)), .4)]
# o ar esfria enquanto a pistola se forma: um fôlego gelado puxado para dentro. A rajada começa mais grave, com duas notas
@e("sael/sael_tiro", -19)
def _(r): return [(puxa(r, .3, 5), .55), (vento(r, .32, 1300, 4300, 2600, 1.8, .2, .1), .5), (nota(r, 86, instr=98, d=.6), .3)]
@e("sael/sael_rajada", -18.5)
def _(r): return [(puxa(r, .34, 1), .6), (vento(r, .36, 900, 3400, 2000, 1.8, .22, .1), .5), (nota(r, 74, 81, instr=98, d=.7), .3), (gelo(r, .3, .5), .25, .06)]
def _tiro_gelo(r, k=1.0): return [(laser(r, .32, 3400 * k, 520 * k, .25), .3), (tapa(r, 1500, .04), .6), (tilinta(r, .5, 1760 * k), .35), (gelo(r, .35, .5), .3), (baque(r, 190, 60, .12, .2), .6)]
@e("sael/sael_tiro_solta", -13)
def _(r): return _tiro_gelo(r) + [(vento(r, .4, 900, 3600, 1300, 1.8, .2, .18), .5), (boom(r, 5, .5), .3)]
for _n, _k in ((1, 1.0), (2, 1.122), (3, 1.335)): e(f"sael/sael_rajada_solta_{_n}", -14.5)(lambda r, k=_k: _tiro_gelo(r, k))
@e("sael/sael_tiro_acerta", -12.5)
def _(r): return [(vidro(r, .7, .8), .6), (gelo(r, .7, .8), .5), (soco(r, .6, .8), .8), (nota(r, 74, 81, instr=98, d=.8), .25)]
@e("sael/sael_rajada_acerta", -14)
def _(r): return [(vidro(r, .35, .5), .6), (soco(r, .35, .8), .8)]
for _n in ("tiro", "rajada"): e(f"sael/sael_{_n}_acaba", -20)(lambda r: [(vidro(r, .4, .3), .6), (tilinta(r, .4, 2300), .4)])

# ================================================================ sem planeta certo
# QUILLON: autômato de relojoaria. Tique, corda, florete; a mola é aço soltando, nada de desenho animado.
@e("quillon/duelo", -17)
def _(r): return [(tique(r), .9), (lamina(r, .4, 4000, .3), .35, .03), (nota(r, 81, instr=10, d=.6), .4)]          # 1º tempo: saudação
@e("quillon/duelo_reverencia", -17)
def _(r): return [(tique(r, .85), .9), (vento(r, .16, 1500, 4600, 2000, 1.7, .4, .2, 0), .5), (nota(r, 77, instr=10, d=.6), .4)]
@e("quillon/duelo_golpe", -14)
def _(r): return [(tique(r, .7), 1), (vento(r, .2, 1500, 6000, 2200, 1.6, .3, .18, .1), .8), (lamina(r, .5, 4300, .4), .45), (nota(r, 74, 86, instr=10, d=.7), .4)]
@e("quillon/duelo_acerta", -13.5)
def _(r): return [(soco(r, .4, .8), .8), (lamina(r, .4, 3700, .3), .45), (nota(r, 86, instr=8, d=.5), .25), (tique(r, .8), .5, .06)]
@e("quillon/mola", -17)
def _(r): return [(corda_dada(r, .22, .034), .8), (servo(r, .2, 300, 700), .25)]                                              # dá corda e agacha
@e("quillon/mola_salto", -13.5)
def _(r):   # a mola solta: aço vibrando que vai parando, mais o vento da subida
    d = .6; t = T(d); aco = sum(np.sin(fase(f * (1 + .03 * np.exp(-t * 14)))) * g * np.exp(-t * k) for f, g, k in ((293.7, 1, 7), (589, .8, 9), (1108, .6, 11), (1861, .5, 14), (2790, .35, 18))) * (1 + .6 * np.sin(2 * np.pi * 27 * t) * np.exp(-t * 5))
    return [(norma(aco), .45), (metal(r, 740, .15, .9), .5), (K("mechanical/mechanical-latch-heavy"), .6), (vento(r, .4, 500, 2600, 900, peso=.4), .7), (corda_dada(r, .3, .045), .3, .08)]
@e("quillon/mola_acerta", -12.5)
def _(r): return [(soco(r, .8, .8), .9), (metal(r, 494, .5, .8), .4), (pingos(r, .7, 16, 1800, 5200, .02, .08, .3), .4, .04), (nota(r, 74, 81, 86, instr=10, d=.8), .3)]   # voam engrenagens
@e("quillon/duelo_quebra", -16)
def _(r): return [(metal(r, 660, .3), .6), (tique(r), .6, .05)]

# THALLOW: ladrão de sombra.
@e("thallow/passo", -16.5)
def _(r): return [(sombra(r, .5, .75, 520), .9), (sussurro(r, .45), .5), (puxa(r, .3, 0), .3)]
@e("thallow/passo_sombra", -21)
def _(r): return [(sussurro(r, .4), .8), (baixa(ruido(.4, r, 1), 420) * sino_env(.4, .2, .1) * 2.4, .7)]
@e("thallow/passo_golpe", -15)
def _(r): return [(sombra(r, .35, .15, 760), .8), (lamina(r, .4, 4400, .3, .9), .6), (vento(r, .16, 900, 3600, 1200), .6)]
@e("thallow/passo_acerta", -13)
def _(r): return [(soco(r, .5, .9), .8), (lamina(r, .3, 4100, .22, .9), .6), (lamina(r, .3, 4700, .22, .9), .5, .05), (sombra(r, .5, .15, 480), .4)]
@e("thallow/bolso", -17)
def _(r): return [(norma(grav("kit:foley/foley-fabric-slide", -4)), .7), (portal(r, .5, 38, .4, .2), .5), (sussurro(r, .4), .35)]
@e("thallow/bolso_engoliu", -13.5)
def _(r): return [(puxa(r, .22, 3), .7), (K("pops/pop-large-in", -5), .8, .2), (norma(grav("kit:money/money-coin-drop")), .5, .26), (baque(r, 140, 45, .2, .3), .5, .2)]    # "fluup" e a moeda cai
@e("thallow/bolso_devolve", -14)
def _(r): return [(sombra(r, .5, .12, 700), .8), (K("whooshes/whoosh-fast-hard", -2), .7), (nota(r, 74, 81, instr=8, d=.6), .3), (sussurro(r, .4), .4)]
@e("thallow/devolvido_acerta", -12.5)
def _(r): return [(soco(r, .9, .8), .8), (sombra(r, .6, .12, 460), .7), (nota(r, 62, 69, instr=8, d=.7), .25), (norma(grav("kit:money/money-coin-drop", -3)), .35, .05)]
@e("thallow/devolvido_acaba", -17)
def _(r): return [(sombra(r, .5, .15, 420), .9), (sussurro(r, .4), .5)]
@e("thallow/bolso_fecha", -21)
def _(r): return [(norma(grav("kit:foley/foley-fabric-touch", -2)), .8)]

# ISKRA: santa violenta. Sino, tambor de guerra e cajado; quem grita é a voz dela (grito_N).
@e("iskra/palavra", -17)
def _(r): return [(madeira(r, 420), .8), (inverte(sino(r, 62, .5, 1)), .6), (SP("tabla_ghe8", -7, d=.3), .6), (SP("tabla_ghe8", -6, d=.3), .8, .2)]          # o cajado bate e o sino é sugado
@e("iskra/palavra_solta", -14.5)
def _(r): return [(sino(r, 50, 1.6, 1), .8), (metal(r, 220, .9, 1), .4), (boom(r, 0, .9), .7), (vento(r, .5, 300, 2200, 500, 1.2, .25, .2, .5), .6)]
@e("iskra/palavra_acerta", -13)
def _(r): return [(SP("tabla_ghe8", -7), 1), (sino(r, 62, 1.2, 1), .6), (metal(r, 311, .5, 1), .35), (soco(r, .9, .8), .8), (baque(r, 120, 42, .25, .4), .7)]
@e("iskra/palavra_acaba", -20)
def _(r): return [(sino(r, 62, .9, .5), .7), (norma(sussurro(r, .5)), .3)]
@e("iskra/geracoes", -16.5)
def _(r): return [(madeira(r, 400), .8), (SP("tabla_ghe3", -5, d=.5), .7), (SP("tabla_ghe8", -7, d=.4), .8, .12), (SP("tabla_ghe8", -5, d=.4), .9, .24), (inverte(sino(r, 50, .5, 1)), .5)]
for _n, _k in ((1, 62), (2, 65), (3, 69), (4, 74)): e(f"iskra/geracoes_{_n}_acerta", -14.5 + .7 * _n)(lambda r, k=_k, n=_n: [(SP("tabla_ghe8", -8 + n), 1), (soco(r, .4 + .15 * n, .7), .8), (madeira(r, 360 + 30 * n, .1), .45), (sino(r, k, .9, 1), .3 + .07 * n)] + ([(boom(r, 0, .9), .7), (metal(r, 247, .8, 1), .35)] if n == 4 else []))   # quatro gerações, quatro pancadas, o sino subindo
@e("iskra/geracoes_fim", -20)
def _(r): return [(sino(r, 50, 1.4, .6), .7), (SP("tabla_ghe3", -7), .4)]

# LIMIAR: porteiro do limiar. Portas de luz e gongo.
def _gongo(r, n=38, d=2.0): f = hz(n); return norma(soma((modos(d, [(f * m, a, d * k) for m, a, k in ((1, 1, 1), (1.48, .7, .8), (2.03, .8, .7), (2.62, .6, .6), (3.31, .6, .5), (4.12, .5, .4), (5.4, .4, .3), (7.1, .3, .2), (9.3, .2, .15))], r, .004) * (1 + .15 * np.sin(2 * np.pi * 4.3 * T(d))), 1), (banda(ruido(d, r), 900, 5000) * curva(d, (0, 0), (.08, .5), (.5, .2), (d, 0)), .35)))
@e("limiar/limiar_distante", -17)
def _(r): return [(portal(r, .7, 50, .35, .7), .8), (nota(r, 62, 69, instr=14, d=.8), .35)]
@e("limiar/limiar_distante_saida", -19)
def _(r): return [(portal(r, .5, 57, .5, .8), .8), (nota(r, 74, d=.5), .3)]
@e("limiar/limiar_distante_soco", -12.5)
def _(r): return [(vento(r, .35, 250, 1500, 350, peso=1.4), .9), (_gongo(r, 45, 1.2), .5), (portal(r, .4, 38, .15, .5), .4)]
@e("limiar/limiar_distante_acerta", -11.5)
def _(r): return [(soco(r, 1, .8), .9), (_gongo(r, 38, 1.6), .7), (boom(r, -1, .9), .5)]
@e("limiar/limiar_distante_volta", -20)
def _(r): return [(inverte(portal(r, .5, 50, .4, .6)), .9), (nota(r, 69, 62, instr=14, d=.6), .3)]
@e("limiar/limiar_queda", -18)
def _(r): return [(zumbido(r, .3, 50, .5), .7), (nota(r, 62, instr=14, d=.6), .4)]
@e("limiar/limiar_queda_parte", -14.5)
def _(r): return [(raspa(r, .4, 500, 4200, 1.3), .8), (arpejo(r, (62, 69, 74, 81, 86), .035, 98, .8), .4), (portal(r, .5, 62, .2, 1), .4)]
@e("limiar/limiar_queda_mira", -20)
def _(r): return [(portal(r, .6, 57, .5, .5), .7), (nota(r, 74, instr=14, d=.7), .35)]
@e("limiar/limiar_queda_trava", -15.5)
def _(r): return [(nota(r, 74, 86, instr=14, d=.6, v=112), .7), (sobe(r, .35, 3), .45)]
@e("limiar/limiar_queda_raio", -14)
def _(r): return [(raspa(r, .16, 5200, 900, 1.0), 1), (metal(r, 587.3, .4, .5), .3), (nota(r, 62, 69, 74, instr=14, d=.5, v=112), .35)]
@e("limiar/limiar_queda_impacto", -10.5)
def _(r): return [(_gongo(r, 38, 2.4), .9), (boom(r, -4, 1.4), .9), (esmaga(r, 0, 1.4), .6), (nota(r, 50, 57, 62, instr=14, d=1.8, v=116), .35)]
@e("limiar/limiar_queda_acerta", -13)
def _(r): return [(soco(r, 1, .7), 1), (metal(r, 294, .6, .7), .4)]
@e("limiar/limiar_queda_pouso", -16.5)
def _(r): return [(metal(r, 220, .5, .6), .5), (baque(r, 110, 45, .25, .35), .9), (nota(r, 50, 62, instr=14, d=.8), .3)]

# VARKO: sucata viva. O bicho muda com a roupa: lobo, rinoceronte (futurista), crocodilo (ferro-velho).
def _urro(r, d=1.0, s=0.0):
    """rosnado de monstro, o mesmo para as três roupas: cachorro grande de verdade em fita lenta, com a garganta do Varko por baixo"""
    a = R("cachorro_rosna.wav", -5 + s); b = R("monstro_1.wav", -4 + s); k = rugido(r, ((0, -3 + s), (d * .3, 3 + s), (d, -5 + s)), .6, .3, (78, 120, 60)); f = lambda x: norma(bordas(x[:N(d)], .03, min(.2, d * .3))); return norma(soma((f(k), .8), (f(a), .8), (f(b), .5)))
def _mandibula(r, s=0.0):
    """a mordida: duas chapas grossas se fechando, osso no meio e o chão respondendo"""
    return [(_bote(r), .7), (metal(r, 147 * 2 ** (s / 12), .7, 1), .8), (metal(r, 98 * 2 ** (s / 12), .9, .9), .7, .008), (ossos(r, 6, 700), .45, .015), (baque(r, 110, 36, .3, .45, 2.4), 1), (esmaga(r, 1, .9), .6)]
@e("varko/varko_bocarra", -16)
def _(r): return [(_urro(r, .5, -2), 1), (baque(r, 60, 34, .4, .5), .6)]
@e("varko/varko_bocarra_planta", -13.5)
def _(r): return [(_urro(r, .9, -5), .9), (R("dobradica_1.ogg", -9, d=.8), .6), (boom(r, -3, .9), .7), (pedra(r, .5, .3, .5), .35)]      # a bocarra sai do chão se abrindo: dobradiça enferrujada e garganta
@e("varko/varko_bocarra_fecha", -11)
def _(r): return _mandibula(r) + [(_urro(r, .8, 1), .6, .1)]        # NHAC
@e("varko/varko_bocarra_acerta", -14)
def _(r): return [(soco(r, 1, .6), 1), (ossos(r, 8, 600), .6), (_urro(r, .45, 3), .5, .03)]
@e("varko/varko_bocarra_volta", -18)
def _(r): return [(_urro(r, .7, -6), .8), (baque(r, 70, 34, .4, .5), .6)]            # afunda rosnando
@e("varko/varko_matilha", -17)
def _(r): return [(trava(r, 210), .7), (fera(r, .35, [(0, 70), (.35, 105)], ronco=.8, ar=.7), .5), (corrente(r, .3, 40), .3)]
@e("varko/varko_matilha_corre", -17)
def _(r): return [(baque(r, 130, 60, .08, .12), .8, i * .075) for i in range(4)] + [(vento(r, .35, 300, 1500, 500, peso=.7), .7), (corrente(r, .3, 26), .25)]
for _n in (1, 2): e(f"varko/varko_matilha_zune_{_n}", -18)(lambda r: [(vento(r, .26, 350, 1800, 500, peso=.7), 1), (corrente(r, .2, 30), .2)])
@e("varko/varko_matilha_serra", -13.5)
def _(r):   # motosserra: motor + dente na chapa
    d = .36; f = curva_exp(d, (0, 95), (.08, 190), (d, 120)); m = norma(satura(serra(f) + .7 * quadrada(f * 2.02) + .3 * ruido(d, r), 1.4)); return [(banda(m, 160, 5200) * curva(d, (0, 0), (.03, 1), (.28, .8), (d, 0)), .5), (raspa(r, d, 3400, 5200, 2.2), .5), (pingos(r, d, 24, 3000, 8000, .01, .03, .5), .3)]
@e("varko/varko_matilha_corrente", -14)
def _(r): return [(corrente(r, .4, 90, 2000), .8), (metal(r, 520, .25), .5), (tapa(r, 1200, .04), .5)]
@e("varko/varko_matilha_marreta", -12)
def _(r): return [(metal(r, 196, .7, .9), .8), (boom(r, 1, .7), .6), (soco(r, 1, .7), .6)]
@e("varko/varko_matilha_garras", -14.5)
def _(r): return [(raspa(r, .1, 2200, 4200, 1.4), .8), (raspa(r, .1, 2000, 4600, 1.4), .8, .035), (raspa(r, .12, 1800, 4200, 1.4), .8, .07), (tapa(r, 1100, .05), .5)]
@e("varko/varko_matilha_bote", -12)
def _(r): return [(trava(r, 230), .6), (soco(r, 1, .8), .9), (boom(r, 0, .8), .5), (rugido(r, ((0, 2), (.1, 6), (.45, -3)), .4), .4)]
@e("varko/varko_matilha_humano", -19)
def _(r): return [(metal(r, r.uniform(260, 700), .18), r.uniform(.3, .6), i * .07) for i in range(5)] + [(corrente(r, .4, 30, 2000), .4)]
def _bichos(nome, alvo, normal, rino, croco):
    e(nome, alvo)(normal); e(nome + "_futurista", alvo)(rino); e(nome + "_propria", alvo)(croco)
_bichos("varko/varko_bocarra_rosna", -14.5, lambda r: [(rugido(r, ((0, -1), (.1, 3), (.35, -2)), .6, .35, (85, 130, 75)), 1), (corrente(r, .25, 40, 1300), .25)],
    lambda r: [(_varko(r, "voz_1", "futurista"), 1), (corrente(r, .25, 40, 1300), .25)], lambda r: [(_varko(r, "voz_1", "propria"), 1), (corrente(r, .25, 40, 1300), .25)])
@e("varko/varko_matilha_uiva", -12.5)
def _(r): return [(_urro(r, 1.5, -1), 1), (_urro(r, 1.2, 4), .45, .18), (_urro(r, 1.1, -7), .5, .3)]            # a matilha inteira rosna: serve para qualquer roupa

# CASSIO: detetive de filme antigo. Pistola de raio, soco inglês e metais de noir.
def _faisca(r, d, f=1500): return norma(alta(ruido(d, r) * (r.random(N(d)) > .997) * 30, f) * curva(d, (0, 1), (d * .4, .5), (d, 0)))      # estática: estalinhos soltos que rareiam
def _descarga(r, d=.5, forca=1.0):
    """tiro elétrico: o estalo que rasga o ar, o guincho que despenca em 90 ms, o tranco grave, o zumbido da rede e a estática que sobra"""
    f = curva_exp(.09, (0, 5200), (.022, 2600), (.09, 210)); c = norma(np.sin(fase(f) + 2.2 * np.sin(fase(f * 1.41)))) * curva(.09, (0, 1), (.05, .8), (.09, 0)); q = norma(alta(ruido(.03, r), 1800) * cai(.03, .02))
    return [(q, .8), (c, .6), (raio(r, .16, 130, 1), 1), (_faisca(r, d), .8, .02), (norma(alta(dura(R("eletrico.ogg", 5), d * .8, d * .4), 300)), .45, .02), (baque(r, 210, 48, .12, .22, 2.2), .65 * forca)]
@e("cassio/cassio_tiro", -17)
def _(r): d = .34; f = curva_exp(d, (0, 240), (d, 4800)); return [(sen(f) * (1 + .5 * np.sin(2 * np.pi * 100 * T(d))) * curva(d, (0, 0), (.06, .5), (d - .02, 1), (d, 0)), .3), (zumbido(r, d, 38, .8) * curva(d, (0, .2), (d, 1)), .6), (raio(r, d, 60, .4), .35), (K("mechanical/mechanical-switch-heavy"), .6)]     # o capacitor enchendo
@e("cassio/cassio_tiro_solta", -12.5)
def _(r): return _descarga(r, .55)
@e("cassio/cassio_tiro_acerta", -15)
def _(r): return [(raio(r, .5, 85, 1), 1), (_faisca(r, .5), .7), (norma(alta(dura(R("eletrico.ogg", 5), .45, .2), 300)), .5), (tapa(r, 1000, .06), .6)]          # choque
@e("cassio/cassio_tiro_some", -14.5)
def _(r): d = .45; f = curva_exp(d, (0, 180), (d, 4200)); return [(sen(f) * (1 + .6 * np.sin(2 * np.pi * 60 * T(d))) * curva(d, (0, .2), (d * .8, 1), (d, 0)), .3), (raio(r, .4, 60, .7), .7), (_faisca(r, .45), .5), (raio(r, .15, 140, 1), 1, .38), (baque(r, 200, 60, .08, .14), .6, .4)]      # a corrente leva o rival
@e("cassio/cassio_tiro_volta", -15)
def _(r): return [(raio(r, .14, 140, 1), 1), (baque(r, 180, 55, .1, .16), .6), (_faisca(r, .4), .7, .04)]
@e("cassio/cassio_tiro_queda_acerta", -11.5)
def _(r): return [(baque(r, 120, 38, .4, .5, 2.4), .9), (soco(r, 1, .6), .7), (esmaga(r, 3, .8), .6), (pedra(r, .5, .4, .5), .3)]
@e("cassio/cassio_tiro_acaba", -20)
def _(r): return [(_faisca(r, .35), .8), (zumbido(r, .3, 38, .6) * curva(.3, (0, 1), (.3, 0)), .4)]
@e("cassio/cassio_inter", -17)
def _(r): return [(vento(r, .22, 400, 1900, 600), .8), (_acorde((38, 45), 32, .5, 116).mean(1), .6)]
for _n in (1, 2): e(f"cassio/cassio_inter_soco_{_n}", -20)(lambda r: [(vento(r, .14, 600, 2300, 800, peso=.4), 1)])
@e("cassio/cassio_inter_gancho", -13.5)
def _(r): return [(vento(r, .3, 300, 2300, 700, peso=1), .8), (_acorde((57, 60, 63, 68), 59, .9, 122).mean(1), .5, .02)]            # os metais entram no gancho
for _n in (1, 2, 3): e(f"cassio/cassio_inter_acerta_{_n}", -13)(lambda r: [(soco(r, r.uniform(.45, .7), 1), 1), (metal(r, 1100 * r.uniform(.94, 1.06), .12, .8), .22)])

# THOR: martelo e trovão.
@e("thor/thor_martelo", -16)
def _(r): return [(raio(r, .5, 62, .7), .5), (zumbido(r, .5, 38, .7), .6), (vento(r, .24, 250, 1000, 350, peso=1), .5), (vento(r, .24, 280, 1200, 400, peso=1), .6, .22)]    # gira o martelo carregando
@e("thor/thor_martelo_solta", -12.5)
def _(r): return [(vento(r, .5, 220, 1400, 300, peso=1.6), 1), (raio(r, .4, 75, 1), .5), (trovao(r, .7, .4), .5)]
@e("thor/thor_martelo_acerta", -11.5)
def _(r): return [(metal(r, 262, .9, .9), .7), (soco(r, 1, .8), .9), (raio(r, .4, 70, 1), .5), (boom(r, 0, .9), .5)]
@e("thor/thor_martelo_volta", -14.5)
def _(r): return [(tapa(r, 700, .06), .9), (metal(r, 330, .4, .6), .5), (raio(r, .2, 100, .4), .35)]                            # "tac" na palma
@e("thor/thor_queda", -17)
def _(r): return [(vento(r, .3, 200, 1200, 350, peso=1.2), 1), (raio(r, .2, 110, .3), .3)]
@e("thor/thor_queda_ergue", -14.5)
def _(r): return [(tapa(r, 600, .08), .8), (raio(r, .45, 80, .8), .5), (sobe(r, .42, -4), .5), (trovao(r, .6, .3), .4)]
@e("thor/thor_queda_raio", -9.5)
def _(r): return [(K("cinematic-hits/cinematic-thunder-big", d=3.4), .9), (trovao(r, 3.0, 1.2), .7), (raio(r, .5, 55, 1), .5), (boom(r, -4, 1.5), .6), (metal(r, 233, 1.0, .8), .35), (pedra(r, .9, .8, .8), .35)]
@e("thor/thor_queda_acerta", -13)
def _(r): return [(soco(r, 1, .8), 1)]

# KOBAR: madeira, aço e o espaço que se dobra como pano grosso (puxa, estala e fecha).
def _pano(r, s=-4, d=.4): return dura(soma((norma(grav("kit:foley/foley-fabric-slide", s)), 1), (norma(grav("kit:foley/foley-fabric-touch", s - 4)), .6, .05)), d, .08)
def _vinco(r, d=.3, s=0.0): return soma((puxa(r, d, s), .8), (_pano(r, s - 3, d), .7), (portal(r, d, 44 + int(s), .3, .5), .4))
@e("kobar/kobar_lanca", -19)
def _(r): return [(vento(r, .3, 300, 1100, 500, peso=.6), .8), (madeira(r, 260, 0, .15), .25)]
@e("kobar/kobar_lanca_solta", -14)
def _(r): return [(vento(r, .4, 700, 3400, 900, 1.3, .2, .16, .6), 1), (lamina(r, .4, 3100, .25), .25)]
@e("kobar/kobar_lanca_acerta", -12.5)
def _(r): return [(soco(r, .7, .9), .9), (lamina(r, .5, 2900, .35), .5), (madeira(r, 280, .4), .5), (boom(r, 3, .6), .3)]
@e("kobar/kobar_lanca_crava", -13.5)
def _(r): m = np.sin(2 * np.pi * 27 * T(.45)); x = madeira(r, 210, .1, .45); x = x[:N(.45)]; return [(pedra(r, .45, .5, .5), .7), (madeira(r, 230, .5), .8), (norma(x * (.6 + .4 * m[:len(x)])), .4, .04), (baque(r, 120, 55, .1, .2), .6)]      # finca e o cabo fica vibrando
@e("kobar/kobar_lanca_volta", -18)
def _(r): return [(_vinco(r, .25, 4), .8), (tapa(r, 640, .05), .7, .2)]
@e("kobar/kobar_lanca_pega", -18)
def _(r): return [(tapa(r, 560, .06), .9), (madeira(r, 330, .1), .5), (vento(r, .15, 500, 1700, 700), .4)]
@e("kobar/kobar_lanca_some", -14.5)
def _(r): return [(_vinco(r, .2, 2), 1), (tapa(r, 1500, .03), .6, .17)]
@e("kobar/kobar_lanca_surge", -13)
def _(r): return [(inverte(_vinco(r, .22, 0)), .8), (pedra(r, .4, .4, .4), .5, .04), (vento(r, .3, 400, 2600, 800, peso=.7), .8, .05), (lamina(r, .4, 3000, .3), .3, .06)]
@e("kobar/kobar_dobra", -18)
def _(r): return [(vento(r, .22, 260, 900, 300, peso=.8), .8), (_pano(r, -6, .25), .4)]
@e("kobar/kobar_dobra_puxa", -12.5)
def _(r): return [(madeira(r, 170, .5), .8), (baque(r, 90, 38, .3, .4), .7), (_pano(r, -9, .6), .9, .03), (pedra(r, .7, .6, .9), .45, .03), (puxa(r, .45, -5), .5), (portal(r, .5, 38, .2, .6), .4)]      # o chão inteiro anda
@e("kobar/kobar_dobra_fura", -15)
def _(r): return [(vento(r, .22, 600, 3600, 1000, 1.4, .3, .16, .6), 1), (lamina(r, .3, 3300, .2), .25)]
@e("kobar/kobar_dobra_acerta", -11.5)
def _(r): return [(soco(r, 1, .9), .9), (lamina(r, .6, 2700, .4), .5), (madeira(r, 240, .6), .5), (boom(r, 0, .8), .55)]

# ILVAR: corda, pena e o som ao contrário. O que ele deixa para trás volta de trás para a frente.
def _ontem(r, d=.4, s=0): return dura(norma(inverte(arpejo(r, (86 + s, 81 + s, 74 + s), .05, 9, .8))), d, .06)
@e("ilvar/ilvar_flecha", -18)
def _(r): return [(norma(grav("real:coisas/corda_mao_1.wav", 3, d=.4)), .7), (rangido(r, .3, 90, 1.3), .5, .05), (_ontem(r, .4), .3)]
@e("ilvar/ilvar_flecha_solta", -13.5)
def _(r): return [(tapa(r, 420, .05), .7), (norma(grav("real:coisas/corda_zune.wav", 2, d=.35)), .6), (vento(r, .3, 900, 4200, 1200, 1.5, .2, .1, .6), .9, .01)]
@e("ilvar/ilvar_flecha_para", -17)
def _(r): return [(inverte(vento(r, .22, 1200, 3800, 700, 1.5, .2)), .6), (nota(r, 86, 93, instr=9, d=.9), .6, .16), (soma(*[(tapa(r, 1900, .015), 1 - i * .25, i * .11) for i in range(3)]), .4, .2)]
@e("ilvar/ilvar_flecha_volta", -14.5)
def _(r): return [(_ontem(r, .22, 5), .6), (vento(r, .32, 1000, 4800, 1400, 1.6, .2, .1, .6), 1, .05), (lamina(r, .3, 3900, .2), .25, .06)]
@e("ilvar/ilvar_flecha_acerta", -12.5)
def _(r): return [(soco(r, .65, .8), .9), (lamina(r, .35, 3300, .25), .4), (nota(r, 74, 81, instr=9, d=.7), .45), (boom(r, 4, .5), .3)]
@e("ilvar/ilvar_flecha_fim", -20)
def _(r): return [(tilinta(r, .35, 2300), .5), (sombra(r, .3, .2, 1200), .3)]
@e("ilvar/ilvar_eco", -18)
def _(r): return [(vento(r, .3, 300, 1300, 500, 1, .3), .6), (_ontem(r, .32, -5), .5)]
@e("ilvar/ilvar_eco_solta", -14)
def _(r): return [(_ontem(r, .3, -12), .6), (sussurro(r, .4), .5, .1), (nota(r, 62, 69, 74, instr=9, d=1.1), .6, .22), (sombra(r, .4, .1, 900), .4, .2)]
@e("ilvar/ilvar_eco_acerta", -13.5)
def _(r): return [(soco(r, .5, .6), .8), (lamina(r, .3, 3000, .2), .35), (inverte(lamina(r, .25, 3000, .2)), .3, .08), (nota(r, 74, instr=9, d=.6), .4)]

# ZAHRAK: corrente, balde de bronze e água funda.
@e("zahrak/zahrak_poco", -18)
def _(r): return [(corrente(r, .35, 36, 2100), .6), (vento(r, .4, 260, 1700, 500, 1, .35), .6)]
@e("zahrak/zahrak_poco_bate", -12.5)
def _(r): return [(metal(r, 185, .6, .8), .6), (baque(r, 120, 40, .3, .4, 2), .9), (madeira(r, 150, .4), .4), (corrente(r, .3, 40, 1900), .35, .04)]
@e("zahrak/zahrak_poco_abre", -16)
def _(r): return [(pedra(r, .5, .5, .5), .6), (areia(r, .5, .2, .2, 1500), .6), (bolhas(r, .5, 9, 160, 520), .6, .15)]
@e("zahrak/zahrak_poco_aviso", -14.5)
def _(r): return [(bolhas(r, .3, 14, 200, 900), .9), (sobe(r, .24, -8), .4), (baque(r, 90, 50, .1, .2), .4)]          # a água sobe: dá para ouvir antes de ver
@e("zahrak/zahrak_poco_sobe", -11.5)
def _(r): return [(respingo(r), 1), (agua(r, .7), .7), (vento(r, .5, 300, 2600, 700, 1, .15, .1, .7), .7), (boom(r, -3, .9), .7)]
@e("zahrak/zahrak_poco_acerta", -13)
def _(r): return [(soco(r, .8, .6), .8), (respingo(r), .7), (baque(r, 140, 50, .2, .3), .5)]
@e("zahrak/zahrak_poco_fim", -21)
def _(r): return [(areia(r, .5, .2, .2, 1200), .7), (bolhas(r, .4, 6, 140, 400), .5)]
@e("zahrak/zahrak_roda", -17)
def _(r): return [(corrente(r, .4, 60, 2400), .8), (vento(r, .3, 300, 1600, 600, 1, .3), .6)]
for _n in ("solta", "volta"): e(f"zahrak/zahrak_roda_{_n}", -15)(lambda r, n=_n: [(vento(r, .4, 260, 1500 if n == "solta" else 1800, 320, 1.1, .5, .22, .8), 1), (corrente(r, .4, 48, 2200), .55), (respingo(r), .12, .1)])
# na roupa Poço Seco sobe areia em vez de água
@e("zahrak/zahrak_poco_abre_seco", -16)
def _(r): return [(pedra(r, .6, .8, .6), .7), (areia(r, .6, .25, .25, 1300), .8)]
@e("zahrak/zahrak_poco_aviso_seco", -14.5)
def _(r): return [(areia(r, .3, .22, .16, 1700), .9), (sobe(r, .24, -10), .35), (baque(r, 80, 45, .1, .2), .5)]
@e("zahrak/zahrak_poco_sobe_seco", -11.5)
def _(r): return [(areia(r, .8, .12, .3, 2600), 1), (vento(r, .6, 220, 1900, 500, 1, .15, .1, .8), .8), (pedra(r, .4, .9, .6), .5, .05), (boom(r, -4, .9), .75)]
@e("zahrak/zahrak_poco_fim_seco", -21)
def _(r): return [(areia(r, .7, .15, .3, 1000), .9)]
@e("zahrak/zahrak_roda_volta_seco", -15)
def _(r): return [(vento(r, .4, 260, 1700, 320, 1.1, .5, .22, .8), .9), (corrente(r, .4, 38, 1500), .7), (areia(r, .35, .2, .16, 2800), .3, .08)]
@e("zahrak/zahrak_roda_acerta", -12.5)
def _(r): return [(metal(r, 240, .4, .8), .55), (soco(r, .8, .8), .9), (corrente(r, .25, 50, 2300), .4), (respingo(r), .25)]
@e("zahrak/zahrak_roda_quebra", -14)
def _(r): return [(metal(r, 520, .5, .9), .7), (lamina(r, .3, 3000, .2), .4), (corrente(r, .2, 60, 2600), .4)]

# ASTER: ponta de lâmina no mapa, anéis de latão que estalam e o ar passando depressa.
def _estala(r, n, passo, f=2300): return soma(*[(tapa(r, f * (1 + .05 * i), .012), 1 - .4 * i / n, i * passo) for i in range(n)])
@e("aster/aster_rota", -17)
def _(r): return [(raspa(r, .34, 1500, 4200, 2.2), .7), (lamina(r, .4, 4300, .3), .25), (_estala(r, 6, .055), .4)]          # a ponta risca o ar e os anéis correm junto
@e("aster/aster_rota_passa", -13)
def _(r): return [(vento(r, .3, 500, 4400, 900, 1.3, .35, .14, .7), 1), (lamina(r, .5, 3700, .35), .4, .03), (raspa(r, .2, 3800, 1200, 1.6), .4), (tilinta(r, .5, 1396.9), .2, .16)]
@e("aster/aster_rota_acerta", -12)
def _(r): return [(soco(r, .75, .9), .9), (lamina(r, .55, 3000, .4), .55), (lamina(r, .35, 4600, .2), .3, .03), (boom(r, 2, .7), .4)]
@e("aster/aster_ponto", -18)
def _(r): return [(lamina(r, .3, 3600, .2), .4), (vento(r, .3, 400, 1900, 600, 1, .3), .6)]
@e("aster/aster_ponto_abre", -14.5)
def _(r): return [(metal(r, 460, .7, .5), .5), (pedra(r, .3, .4, .4), .5), (_estala(r, 5, .04, 1700), .5, .05), (nota(r, 69, 76, instr=11, d=1.0), .5, .18)]      # finca, o ponteiro acha o norte e trava
@e("aster/aster_ponto_volta", -13.5)
def _(r): return [(inverte(nota(r, 69, 76, instr=11, d=.35)), .5), (vento(r, .3, 700, 4600, 800, 1.4, .3, .12, .7), 1), (_estala(r, 5, .03, 2600), .35)]
@e("aster/aster_ponto_corta", -14)
def _(r): return [(lamina(r, .5, 3300, .35), .55), (lamina(r, .4, 4400, .25), .35, .05), (vento(r, .3, 500, 2600, 700, 1.1, .3, .16, .7), .8), (metal(r, 460, .5, .4), .25, .02)]
@e("aster/aster_ponto_acerta", -12.5)
def _(r): return [(soco(r, .7, .85), .9), (lamina(r, .45, 3200, .3), .5), (tilinta(r, .4, 1396.9), .25)]
@e("aster/aster_ponto_fim", -20)
def _(r): return [(_estala(r, 4, .09, 1500), .5), (sombra(r, .35, .2, 900), .35)]

# TILDE: pincel molhado, tinta que pinga, papel esticado. O corte é seco: um risco de tinta que virou lâmina.
@e("tilde/tilde_traco", -18)
def _(r): return [(norma(grav("kit:foley/foley-fabric-slide", -1)), .5), (gota(r, 700), .4, .05), (vento(r, .3, 400, 1500, 600, 1, .4), .4)]
@e("tilde/tilde_traco_solta", -14)
def _(r): return [(pincel(r, .4, 1600), 1), (respingo(r, .5, .4, 1500), .35, .05), (soma(*[(gota(r, r.uniform(600, 1300)), .5 - .1 * i, .34 + i * .13) for i in range(4)]), .4)]      # a pincelada, e a tinta que fica pingando
@e("tilde/tilde_traco_corta", -11.5)
def _(r): return [(lamina(r, .6, 2600, .4), .6), (vento(r, .28, 700, 5200, 900, 1.5, .2, .1, .8), 1), (pincel(r, .22, 3200), .5), (baque(r, 140, 55, .14, .25), .5), (respingo(r, .6, .7, 1700), .45, .06)]
@e("tilde/tilde_traco_acerta", -12)
def _(r): return [(soco(r, .8, .8), .9), (lamina(r, .4, 2900, .3), .5), (respingo(r, .5, .7), .4, .02)]
@e("tilde/tilde_traco_borra", -17.5)
def _(r): return [(respingo(r, .6, .5, 1100), .8), (soma(*[(gota(r, 900 * .8 ** i), .6 - .1 * i, .05 + i * .06) for i in range(4)]), .5)]      # a forma se desmancha e escorre
@e("tilde/tilde_marca", -18)
def _(r): return [(norma(grav("kit:foley/foley-fabric-slide", 1)), .5), (vento(r, .24, 500, 2200, 800, 1, .4), .5)]
@e("tilde/tilde_marca_acerta", -13.5)
def _(r): return [(soco(r, .35, .7), .7), (pincel(r, .12, 2100), .7), (pincel(r, .11, 2500), .7, .11), (pincel(r, .2, 1800), .85, .22), (gota(r, 1000), .3, .42)]      # três riscos, como quem assina depressa
@e("tilde/tilde_marca_aprende", -17)
def _(r): return [(pincel(r, .16, 2400), .8), (nota(r, 81, 86, instr=106, d=.4), .35, .03)]      # a marca muda de desenho
@e("tilde/tilde_marca_seca", -16)
def _(r): return [(inverte(pincel(r, .24, 2000)), .8), (inverte(nota(r, 74, 81, instr=106, d=.24)), .5)]
@e("tilde/tilde_marca_repete", -12)
def _(r): return [(pincel(r, .3, 2200), .9), (vento(r, .3, 500, 4200, 800, 1.3, .3, .12, .8), .9), (nota(r, 62, 74, instr=106, d=.6), .35, .02), (respingo(r, .6, .7, 1500), .45, .05), (baque(r, 120, 48, .16, .25), .5, .02)]

# CAMBARA: leque grande de pétala grossa. Estala ao abrir, abafa ao fechar, e a pétala solta zune em curva.
@e("cambara/plana", -19)
def _(r): return [(leque(r, .12, 5, 900), .6), (vento(r, .75, 240, 760, 300, .8, .3, .4, .7), .9, .06), (norma(grav("kit:foley/foley-fabric-slide", -7)), .4, .08)]      # abre e o ar enche
@e("cambara/cambara_petalas", -18)
def _(r): return [(leque(r, .22, 5, 1200), .6), (folhas(r, .35), .4), (vento(r, .3, 300, 1500, 600, .9, .5), .5)]
@e("cambara/cambara_petalas_solta", -14.5)
def _(r): return [(leque(r, .05, 2, 1700), .5), (raspa(r, .42, 900, 2600, 1.6), .7), (vento(r, .4, 500, 2700, 900, 1.3, .3, .15, .5), .8), (nota(r, 76, 81, instr=75, d=.4), .2, .02)]
@e("cambara/cambara_petalas_volta", -15.5)          # o zunido sobe de novo: avisa que ela vem pelas costas
def _(r): return [(raspa(r, .45, 2400, 900, 1.6), .5), (vento(r, .5, 420, 2300, 700, 1.3, .62, .18, .5), .9), (nota(r, 81, 76, instr=75, d=.4), .22, .05)]
@e("cambara/cambara_petalas_acerta", -13)
def _(r): return [(soco(r, .4, .6), .8), (leque(r, .04, 2, 1400), .6), (folhas(r, .3), .4, .02), (raspa(r, .14, 3200, 1400, 1.5), .4)]
@e("cambara/cambara_petalas_pousa", -20)
def _(r): return [(tapa(r, 1100, .03), .5), (folhas(r, .22), .5)]
@e("cambara/cambara_petalas_murcha", -19)
def _(r): return [(folhas(r, .5), .8), (vento(r, .5, 900, 700, 240, .8, .2, .3), .3)]
@e("cambara/cambara_botao_fecha", -15.5)
def _(r): return [(leque(r, .2, 5, 1000, True), .7), (norma(grav("kit:foley/foley-fabric-slide", -6)), .6), (baque(r, 150, 70, .12, .2), .5, .17)]
@e("cambara/cambara_botao_segura", -12.5)          # a batida morre na pétala grossa: abafada, sem estalo
def _(r): return [(baque(r, 170, 62, .22, .35, 2), 1), (norma(grav("kit:foley/foley-fabric-touch", -8)), .7), (folhas(r, .3), .4, .04), (nota(r, 57, 64, instr=12, d=.5), .3, .02)]
@e("cambara/cambara_botao_corta", -11.5)
def _(r): return [(leque(r, .1, 5, 1100), 1), (vento(r, .4, 300, 3000, 500, .9, .3, .14, .9), 1), (raspa(r, .3, 3400, 1000, 1.4), .5), (baque(r, 120, 48, .2, .3), .6, .05), (_acorde((57, 64, 69, 76), 75, .7, 100, .03), .28, .06)]
@e("cambara/cambara_botao_acerta", -12)
def _(r): return [(soco(r, .85, .7), .9), (leque(r, .06, 3, 900), .6), (folhas(r, .45), .45, .03), (boom(r, 1, .6), .35)]

# SOLENNAR: o rei no trono de cristal. Órgão e estilhaço.
@e("solennar/pilar", -15)
def _(r): return [(_acorde((26, 38, 45, 50, 53), 19, 1.1, 112).mean(1), .8), (sobe(r, .53, -4), .45), (gelo(r, .5, .6), .3)]
@e("solennar/pilar_solta", -11.5)
def _(r): return [(vidro(r, .9, 1), .7), (pedra(r, .9, .9, 1), .7), (_acorde((38, 50, 57, 62, 65), 19, 1.2, 118).mean(1), .5), (boom(r, -3, 1.1), .7), (cristal(r, 74, 81, 86), .3)]
@e("solennar/pilar_acerta", -12)
def _(r): return [(soco(r, 1, .8), .9), (vidro(r, .8, 1), .7), (metal(r, 220, .5), .3)]
@e("solennar/pilar_acaba", -18)
def _(r): return [(vidro(r, .7, .6), .8), (gelo(r, .5, .5), .4)]

# ---------------------------------------------------------------- catálogo
def _monta(alvo, eco, f):
    def g(r):
        L = [tuple(c) if isinstance(c, tuple) else (c,) for c in f(r)]; return bordas(sala(soma(*L), eco[0], eco[1], .6), .001, .04)
    return g

# VIGIA OCO: gaveta de madeira correndo no trilho e papel. Nada de magia: é um arquivo que se mexe.
@e("vigia/vigia_gavetas", -18)
def _(r): return [(gaveta(r, .5, 200), .8), (sombra(r, .5, .6, 420), .25)]
@e("vigia/vigia_gavetas_solta", -15)
def _(r): return [(voa(r, -3, .45), .7), (madeira(r, 230, .3), .55), (pagina(r, .4), .4, .05)]
@e("vigia/vigia_gavetas_volta", -14)          # o trilho corre antes de ela voltar: dá para ouvir que vem pelas costas
def _(r): return [(gaveta(r, .3, 260), .7), (vento(r, .45, 300, 1900, 420, 1, .55, .2, .6), .8, .06), (pagina(r, .4), .3, .1)]
@e("vigia/vigia_gavetas_acerta", -12.5)
def _(r): return [(soco(r, .8, .7), .8), (madeira(r, 190, 1), .7), (folhas(r, .4), .35, .04)]
@e("vigia/vigia_gavetas_fecha", -18)
def _(r): return [(gaveta(r, .32, 170), .9), (baque(r, 110, 48, .12, .2), .4, .2)]
@e("vigia/vigia_gavetas_quebra", -14)
def _(r): return [(madeira(r, 210, 1), .9), (madeira(r, 330, 1), .5, .05), (folhas(r, .7), .5, .06)]
@e("vigia/vigia_apaga", -18)
def _(r): return [(norma(sussurro(r, .8, .85)), .5), (pagina(r, .5), .5, .1)]
@e("vigia/vigia_apaga_solta", -14.5)          # 0,62 s de folhas chegando, cada vez mais perto: é o tempo de sair
def _(r): return [(soma(*[(pagina(r, .2), .35 + i * .1, i * .075) for i in range(7)]), .9), (puxa(r, .6, -4), .5), (areia(r, .62, .5, .2, 3800), .3)]
@e("vigia/vigia_apaga_fecha", -11.5)
def _(r): return [(baque(r, 130, 42, .28, .4, 2), .9), (madeira(r, 150, .3), .5), (pagina(r, .25), .8), (folhas(r, .7), .5, .1)]
@e("vigia/vigia_apaga_acerta", -13)
def _(r): return [(soco(r, .9, .6), .8), (folhas(r, .4), .4)]
@e("vigia/vigia_apaga_some", -15)             # o nome sai da página: cochicho ao contrário que é cortado
def _(r): return [(inverte(norma(sussurro(r, .7, 1.0))), .8), (tilinta(r, .8, 1500), .2, .55), (inverte(pagina(r, .5)), .5, .1)]

# COLOSSO DE FERRO: chapa grossa, rádio velho e artilharia de longe.
def _radio(r, d): return banda(ruido(d, r), 900, 3000) * curva(d, (0, 0), (.02, .7), (d * .7, .5), (d, 0)) * (.55 + .45 * np.sign(np.sin(2 * np.pi * 11 * T(d))))
@e("colosso/colosso_cai", -11.5)              # os rebites estouram e a couraça se solta
def _(r): return [(metal(r, 88, 1.1), .8), (baque(r, 130, 40, .25, .4, 2), .7), (vapor(r, .7), .5, .05), (metal(r, 210, .5), .4, .09), (metal(r, 160, .6), .4, .17)]
@e("colosso/colosso_chao", -17)               # chapa batendo no chão do hangar
def _(r): return [(metal(r, 150, .4), .8), (metal(r, 233, .25), .4, .06), (baque(r, 120, 55, .1, .16), .5)]
@e("colosso/colosso_fogo", -17)               # pede apoio pela antena
def _(r): return [(_radio(r, .55), .5), (sonar(r, .8, 620), .35, .1), (servo(r, .4, 80, 170), .4)]
@e("colosso/colosso_fogo_mira", -18)          # a mira acende e o tiro já vem: assobio que desce em 0,62 s
def _(r):
    d = .74; f = curva(d, (0, 1500), (d, 420)); return [(np.sin(fase(f)) * curva(d, (0, 0), (.08, .25), (d * .8, .7), (d, .9)), .32), (vento(r, d, 1700, 900, 400, 2, .8, .3, .4), .6), (tique(r, .8), .5), (tique(r, .8), .5, .16)]
@e("colosso/colosso_fogo_estoura", -10.5)
def _(r): return [(baque(r, 105, 30, .4, .6, 2.4), 1), (trovao(r, 1.1, .8), .5), (pedra(r, .7, .8), .4, .06), (fogo(r, .6, .05), .3, .04)]
@e("colosso/colosso_fogo_acerta", -13)
def _(r): return [(soco(r, 1, .5), .8), (metal(r, 120, .4), .35)]
@e("colosso/colosso_placas", -15)             # os punhos fincam e o ímã liga
def _(r): return [(baque(r, 100, 38, .25, .35, 2), .8), (zumbido(r, .9, 31, .7), .6, .1), (metal(r, 110, .5), .4)]
@e("colosso/colosso_placas_solta", -18.5)     # a sucata treme no chão antes de subir: é o aviso
def _(r): return [(soma(*[(metal(r, 210 + 34 * (i % 3), .09), .35 + i * .08, i * .045) for i in range(8)]), .9), (zumbido(r, .45, 36, .5), .35)]
@e("colosso/colosso_placas_voa", -15)
def _(r): return [(voa(r, -6, .5), .9), (corrente(r, .4, 26, 1300), .25), (zumbido(r, .5, 38, .5), .3)]
@e("colosso/colosso_placas_acerta", -12)
def _(r): return [(soco(r, .9, .6), .8), (metal(r, 140, .6), .6)]
@e("colosso/colosso_placas_quebra", -15)
def _(r): return [(metal(r, 190, .4), .8), (metal(r, 270, .3), .5, .05), (metal(r, 160, .3), .45, .12)]
@e("colosso/colosso_placas_encaixa", -12)     # bate no lugar e trava: três ferrolhos
def _(r): return [(metal(r, 98, .7), .8), (trava(r, 190), .7, .05), (trava(r, 215), .6, .14), (trava(r, 240), .6, .22), (vapor(r, .4), .35, .24)]

# PEREGRINO IMÓVEL: neve seca, relógio parado e areia de vidro. Quase tudo começa ou acaba num corte: ele não chega, ele já está.
def _parou(r, d=.3): return norma(soma((tique(r, .8), 1), (inverte(neve(r, d)), .55)))
@e("peregrino/peregrino_estala", -23)          # cada salto do andar: gelo fino que quebra, sem passo nenhum
def _(r): return [(gelo(r, .12, .35), .8), (tique(r, 1.0 + .12 * r.random()), .45)]
@e("peregrino/peregrino_passo", -17)           # a ampulheta vira
def _(r): return [(madeira(r, 330, .25), .5), (areia(r, .35, .5, .15, 4600), .5), (tique(r, .8), .6), (tique(r, .8), .7, .16)]
@e("peregrino/peregrino_passo_neve", -16)      # 0,46 s de neve se juntando, cada vez mais perto: é o tempo de sair
def _(r): return [(soma(*[(neve(r, .12), .3 + i * .13, i * .072) for i in range(6)]), .9), (puxa(r, .46, 2), .45), (tilinta(r, .4, 1900), .16)]
@e("peregrino/peregrino_passo_chega", -13.5)
def _(r): return [(gelo(r, .4, 1), .7), (neve(r, .35), .6), (madeira(r, 250, .4), .6), (tique(r, .7), .5)]
@e("peregrino/peregrino_passo_acerta", -12.5)
def _(r): return [(soco(r, .7, .7), .8), (madeira(r, 300, .5), .55), (vidro(r, .3, .25), .25)]
@e("peregrino/peregrino_passos", -16)          # o cajado bate no gelo
def _(r): return [(madeira(r, 210, .5), .7, .24), (gelo(r, .5, .7), .5, .24), (baque(r, 110, 48, .16, .25), .5, .24), (vento(r, .3, 400, 1500, 700), .3)]
@e("peregrino/peregrino_passos_solta", -19)
def _(r): return [(gelo(r, .4, .8), .7), (tilinta(r, .4, 1500), .2)]
@e("peregrino/peregrino_passos_pisa", -15.5)   # bota pesada na neve funda, com o gelo por baixo
def _(r): return [(neve(r, .22), .9), (baque(r, 120, 58, .08, .14), .6), (gelo(r, .16, .4), .35, .02)]
@e("peregrino/peregrino_passos_acerta", -13)
def _(r): return [(soco(r, .8, .5), .8), (gelo(r, .4, .8), .5), (neve(r, .3), .4)]
@e("peregrino/peregrino_volta", -11.5)         # tudo o que acabou de acontecer, de trás para a frente, até o relógio dar um tique só
def _(r):
    x = soma((soco(r, .8, .6), .7), (neve(r, .25), .6, .2), (madeira(r, 260, .4), .6, .34), (soco(r, .6, .7), .6, .5), (neve(r, .25), .5, .66), (arpejo(r, (86, 81, 77, 74, 69), .09, 9, .9), .5))
    return [(norma(inverte(x)), .9), (areia(r, .8, .3, .5, 4200), .35), (tique(r, .6), .9, .84)]
@e("peregrino/peregrino_volta_fim", -14)
def _(r): return [(gelo(r, .45, 1), .6), (tique(r, .7), .8), (nota(r, 62, 69, instr=14, d=1.0), .35), (neve(r, .3), .4)]

# PORTEIRO CELESTE: fechadura grande, porta de mármore correndo e o ar de um lugar muito aberto do outro lado.
def _volta_da_chave(r, s=0.0): return norma(soma((trava(r, 210), .8), (metal(r, 640, .1, .5), .4, .03), (trava(r, 170), .9, .11), (baque(r, 120, 60, .07, .12), .6, .12)))
def _porta(r, d=.5): return norma(soma((baixa(ruido(d, r), 420) * curva(d, (0, 0), (.05, .8), (d * .8, .6), (d, 0)), .9), (pedra(r, .3, .5, d), .4)))
def _ceu(r, d=.5, s=0): return norma(soma((vento(r, d, 500, 1500, 900, .8, .5, .3, .2), .7), (nota(r, 74 + s, 81 + s, 86 + s, instr=89, d=d), .5)))
@e("porteiro/porteiro_chave", -16)            # o arco pequeno se abre
def _(r): return [(_porta(r, .3), .6), (_ceu(r, .5), .4, .08), (metal(r, 520, .25, .4), .2)]
@e("porteiro/porteiro_chave_solta", -16.5)    # o outro arco, ao lado do rival: o mesmo som um pouco mais agudo, para dar tempo de sair
def _(r): return [(_porta(r, .26), .5), (_ceu(r, .55, 5), .6, .05), (puxa(r, .4, 4), .35)]
@e("porteiro/porteiro_chave_fura", -12.5)     # a chave entra aqui, sai lá e dá a volta
def _(r): return [(lamina(r, .3, 2300, .25), .5), (metal(r, 330, .3, .7), .5), (_volta_da_chave(r), .9, .12)]
@e("porteiro/porteiro_chave_acerta", -12.5)
def _(r): return [(soco(r, .8, .7), .8), (metal(r, 290, .4, .8), .5), (trava(r, 180), .4, .05)]
@e("porteiro/porteiro_arcos", -16)            # a volta no alto
def _(r): return [(_volta_da_chave(r), .7, .18), (vento(r, .5, 260, 1300, 420, 1, .5, .3, .4), .4)]
@e("porteiro/porteiro_arcos_solta", -11.5)    # três batidas, uma por arco; duas sobem do chão
def _(r): return [(baque(r, 130, 44, .22, .35, 2), .9), (metal(r, 210, .5, .7), .4), (_porta(r, .5), .7, .05), (sino(r, 50, 1.6, .5), .35, .12), (sino(r, 57, 1.6, .5), .3, .24)]
@e("porteiro/porteiro_arcos_passa", -15)      # entra por uma orelha e sai pela outra
def _(r): x = _ceu(r, .3, 3); return [(norma(inverte(x)), .7), (x, .7, .26), (tilinta(r, .3, 1600), .15, .26)]
@e("porteiro/porteiro_arcos_quebra", -13)
def _(r): return [(pedra(r, .8, .9, .9), .8), (trinca(r, .4), .4), (vidro(r, .6, .3), .25, .05), (metal(r, 250, .5, .6), .25, .1)]
@e("porteiro/porteiro_volta_solta", -14)
def _(r): return [(norma(inverte(_ceu(r, .16, 7))), .5), (voa(r, 2, .4), .7, .1), (tilinta(r, .3, 1800), .15, .12)]
@e("porteiro/porteiro_volta_acerta", -13)
def _(r): return [(soco(r, .7, .7), .8), (sino(r, 69, .6, .4), .3), (tilinta(r, .3, 1500), .2)]

# SERPENTE DO SAL: crosta de sal que racha e, por baixo, o mar que não existe mais: água presa, longe, que só se ouve por um instante.
def _sal(r, d=.4, g=.7): return norma(soma((trinca(r, d * .8), .7), (areia(r, d, .25, .16, 5200), .55), (pedra(r, .3, g, d), .4)))
def _mar(r, d=.9): return norma(soma((baixa(agua(r, d), 1500), .7), (baixa(ruido(d, r), 380) * sino_env(d, d * .45, d * .24), .8)))
@e("serpente/serpente_costura", -15.5)          # ergue a cabeça e o sal estala por baixo dela
def _(r): return [(vento(r, .5, 260, 1200, 500, 1, .6, .25, .4), .45), (_sal(r, .3, .5), .5, .2), (_sal(r, .45, .9), .9, .34), (_mar(r, .7), .6, .38)]
@e("serpente/serpente_costura_salta", -13)      # um arco: rompe a crosta, o corpo corre raspando placa em placa, e entra de novo
def _(r): return [(_sal(r, .3, .9), .9), (baque(r, 120, 46, .16, .25), .7), (respingo(r, .5, .6), .5, .04), (soma(*[(tapa(r, 700 + 60 * i, .02), .5, i * .045) for i in range(9)]), .35, .08), (_mar(r, .6), .35, .1)]
@e("serpente/serpente_costura_sai", -14)
def _(r): return [(_sal(r, .5, 1), .9), (respingo(r, .6, .7), .45, .03), (vento(r, .4, 400, 1500, 600), .3)]
@e("serpente/serpente_costura_acerta", -12.5)
def _(r): return [(soco(r, .9, .6), .8), (_sal(r, .4, .8), .6), (respingo(r, .4, .5), .3, .02)]
@e("serpente/serpente_onda", -17)               # recua, igual à maré antes da onda
def _(r): return [(norma(inverte(_mar(r, .55))), .8), (areia(r, .5, .3, .2, 3800), .35)]
@e("serpente/serpente_onda_solta", -11.5)       # o peito bate no chão e o mar volta por um segundo
def _(r): return [(baque(r, 105, 36, .26, .45, 1.8), 1), (_sal(r, .5, 1), .6), (_mar(r, 1.3), .9, .04), (respingo(r, .9, .8), .4, .12)]
@e("serpente/serpente_onda_pedra", -14.5)       # a água para no meio da queda: tudo racha e cala
def _(r): return [(gelo(r, .4, .9), .5), (trinca(r, .4), .7, .03), (pedra(r, .5, .3, .4), .6, .16)]
@e("serpente/serpente_onda_quebra", -14.5)
def _(r): return [(_sal(r, .7, 1), .9), (pedra(r, .6, 1, .7), .5), (_mar(r, .6), .25, .1)]
@e("serpente/serpente_onda_acerta", -12.5)
def _(r): return [(soco(r, .8, .5), .8), (respingo(r, .6, .8), .6), (baque(r, 95, 42, .18, .3), .5)]

# MÃE DAS MIL FACES: madeira viva. A flor fecha rangendo e abre num estalo; as raízes correm por baixo da terra.
def _terra(r, d=.4, g=.7): return norma(soma((areia(r, d, .3, .2, 1300), .7), (pedra(r, d, g, d), .4), (baixa(ruido(d, r), 300) * curva(d, (0, 0), (d * .3, 1), (d, 0)), .7)))
def _coro(r, d=.5): return norma(baixa(soma(*[(esforco(r, "voz_1", f, c, .8, .2), v, a) for f, c, v, a in ((120, .95, .5, 0), (180, 1.1, .45, .03), (252, 1.22, .35, .06))]), 2400))
@e("mae/mae_troca", -17)                 # seis raízes se fecham em volta da cabeça, uma depois da outra
def _(r): return [(rangido(r, .42, 64, 1), .7), (soma(*[(madeira(r, 330 + 45 * i, .25), .55, .04 + i * .055) for i in range(6)]), .8), (folhas(r, .45), .5), (puxa(r, .4, -3), .3)]
@e("mae/mae_troca_abre", -12.5)          # estala, abre e outra voz responde
def _(r): return [(trinca(r, .5, -2), .7), (madeira(r, 230, 1), .8), (voa(r, 1, .4), .5), (folhas(r, .8), .6, .03), (_coro(r), .5, .05), (tilinta(r, .3, 1500), .12, .04)]
@e("mae/mae_troca_acerta", -12.5)
def _(r): return [(soco(r, .9, .7), .85), (madeira(r, 260, 1), .7), (folhas(r, .4), .3)]
@e("mae/mae_raizes", -17.5)
def _(r): return [(folhas(r, .4), .5), (rangido(r, .4, 75, 1), .6), (vento(r, .4, 260, 1100, 500, 1, .5, .2, .4), .3)]
@e("mae/mae_raizes_crava", -13)          # os seis braços entram na terra e seguem por baixo dela
def _(r): return [(baque(r, 115, 42, .2, .32), .9), (_terra(r, .6), .7, .01), (madeira(r, 210, .7), .5), (norma(inverte(_terra(r, .45))), .4, .14)]
@e("mae/mae_raizes_brota", -13.5)
def _(r): return [(_terra(r, .4, .9), .8), (madeira(r, 270, .8), .7, .02), (rangido(r, .35, 90, 1.1), .45, .03), (folhas(r, .4), .45, .04), (baque(r, 125, 52, .12, .2), .5)]
@e("mae/mae_raizes_acerta", -12.5)
def _(r): return [(soco(r, .8, .6), .8), (madeira(r, 330, .9), .8), (_terra(r, .3), .35)]

for _n, (_a, _s, _o, _f) in E.items(): junta("lutadores/" + _n, _a, _monta(_a, _s, _f), **_o)
