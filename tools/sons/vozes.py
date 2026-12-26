"""A voz de cada lutador que é gente. Nada aqui é sintetizado: são gravações livres de pessoas (pasta gravacoes, autores em
AUTORES.md). Cada lutador tem as suas; só Cassio e Thallow dividem gravações na fala, e alguns gemidos de dor se repetem com outro tom.
A receita só corta, afina um pouco (como fita) e põe numa sala pequena.
  voz_N   grito curto dos golpes          dor_N   levou golpe
  grito_N grito dos especiais             ko      nocaute
Quantos N quiser: o jogo sorteia e não repete o último."""
from icones import *

# ---------------------------------------------------------------- o que se faz com uma gravação
def fala(arq, a=0.0, b=None, semis=0.0, some=.05):
    """um pedaço da gravação, sem o silêncio da frente. semis = mais grave ou mais agudo"""
    x = corta(grav("real:" + arq), a, b); x = tom(x, semis) if semis else x
    return norma(bordas(no_ataque(alta(x, 70), .05, .012), .004, some))
def firme(x, k=.5):
    """nivela: o começo e o fim do grito ficam quase tão fortes quanto o meio"""
    e = np.sqrt(np.maximum(baixa(x ** 2, 12), 1e-7)); return norma(x / (e + .06) ** k)
def sopra(x, v=.3, f=(1800, 7500)):
    """ar por cima da voz: deixa seca e rouca"""
    e = np.sqrt(np.maximum(baixa(x ** 2, 30), 0)); n = banda(np.random.default_rng(len(x)).standard_normal(len(x)), *f); return norma(x + norma(n * e) * v)
def rasga(x, v=.35, hz_=70):
    """garganta arranhada: a voz treme depressa"""
    r = np.random.default_rng(len(x)); m = .5 + .5 * np.sin(fase(hz_ * (1 + .2 * lento(len(x) / SR + .01, r, 18, -1, 1)[:len(x)]))); return norma(x * (1 - v * m[:len(x)]))
def peito(x, v=.3, semis=-7):
    """corpo grande: a mesma voz mais grave, escondida embaixo"""
    y = estica(tom(x, semis), 2 ** (semis / 12)); return norma(soma((x, 1), (baixa(norma(y), 700), v)))
def cochicho(x, v=.4, q=170):
    """vira cochicho: a boca continua falando, a garganta quase para (o formato de cada instante preenchido com sopro; q = finura do molde da boca)"""
    n, h = 1536, 384; w = np.hanning(n); r = np.random.default_rng(len(x)); s = r.standard_normal(len(x) + 2 * n); z = np.pad(x, n); y = np.zeros(len(z)); j = np.zeros(n); j[:q] = .5 + .5 * np.cos(np.pi * np.arange(q) / q); j[-q + 1:] = j[1:q][::-1]
    for i in range(0, len(z) - n, h):
        c = np.fft.irfft(np.log(np.abs(np.fft.rfft(z[i:i + n] * w)) + 1e-5)) * j; R = np.fft.rfft(s[i:i + n] * w); y[i:i + n] += np.fft.irfft(R / np.abs(R).mean() * np.exp(np.fft.rfft(c).real), n) * w
    return norma(soma((norma(alta(y[n:-n], 250)), 1), (baixa(x, 1800), v)))
def mascara(x, corte=2000, f=(420, 1150)):
    """respira por dentro de um elmo fechado: abafado, com o oco do metal em volta"""
    y = baixa(x, corte, 2); return norma(soma((y, 1), (ressoa(y, f[0], 3), .7), (ressoa(y, f[1], 4), .5)))

# ---------------------------------------------------------------- quem fala por quem
# cada tomada: (gravação, começo, fim, semitons)
V, C, D, P = "megaglest/valquiria/valkyrie_", "megaglest/clava/cudgel_", "megaglest/tecnica/technician_", "zeroad/persa/civ_female_"
G, W, M = "zeroad/grega/civ_female_", "zeroad/napata/civ_female_", "zeroad/morte/female_death_"
S, A, Q, B = "openclonk/steampunk/", "openclonk/aventureiro/", "openclonk/alquimista/", "megaglest/behemoth/behemoth_"
LM, LF = "zeroad/latim/", "zeroad/latim_f/"
NV, NM = "zeroad/napata_v/civ_female_", "zeroad/napata_v/female_death_"
PH, MH = "zeroad/persa_h/civ_male_", "zeroad/persa_h/male_death_"
N1, N2, AR = "megaglest/lanca/swordman_", "megaglest/machado/daemon_", "ccsounds/male_heavy_breathing_1.ogg"
K1, K2 = "ccsounds/female_mad_whisper_1.ogg", "ccsounds/female_mad_whisper_2.ogg"
def varias(molde, ns, semis=0.0): return [(molde % n, 0, None, semis) for n in ns]
ELENCO = {
    # a cavaleira: firme, voz cheia
    "ysolde": {"voz": [(V + "attack1.wav",), (V + "attack2.wav", .03, .58), (V + "attack2.wav", .82, 1.2), (V + "attack5.wav",)], "dor": [(V + "die3.wav", 1.0, 1.5), (V + "die2.wav", 0, .4), (V + "attack6.wav",)],
               "grito": [(V + "attack2.wav", .03, 1.24), (V + "attack4.wav", .1, 1.05)], "ko": [(V + "die1.wav", 0, 1.9)]},
    # a alquimista: leve, com ar
    "calyx": {"voz": varias("alba/fem3_attack_%d.wav", (1, 2, 4, 5), 1.5), "dor": varias("alba/fem3_hurt_%d.wav", (1, 3, 4), 1.5), "grito": [("alba/fem3_attack_3.wav", 0, None, 1.5), ("alba/fem3_cry_1.wav", 0, None, 1.5)], "ko": [("alba/fem3_ko_1.wav", 0, None, 1.5)]},
    # a legião de uma mulher só: grito de guerra
    "roma": {"voz": varias("volonda/fem2_attack_%d.wav", (4, 5, 1, 6)), "dor": varias("volonda/fem2_hurt_%d.wav", (2, 3, 4)), "grito": varias("volonda/fem2_cry_%d.wav", (1, 2)), "ko": [("volonda/fem2_ko_2.wav",)]},
    # a caçadora de runas: grave e debochada (no especial ela ri)
    "kessa": {"voz": [(C + "attack1.wav", .04, .43), (C + "attack2.wav", .02, .41), (C + "attack3.wav", .01, .4), (C + "attack5.wav", .03, .43)], "dor": [(D + "die3.wav", .1, .5, -2), (D + "die1.wav", .08, .5, -1)], "grito": [(C + "ack6.wav", 0, 1.45)], "ko": [(D + "die2.wav",)]},
    # a condutora de raios: moleca
    "nyra": {"voz": [(S + "Confirm3.wav", 0, .36), (S + "Confirm4.wav", .21, .62), (S + "Shock4.wav", .02, .4), (S + "Shock2.wav", 0, .3)], "dor": [(S + "Hurt4.wav", 0, .4), (S + "Hurt5.wav", 0, .36), (S + "Hurt2.wav", 0, .55)],
             "grito": [(S + "Laughter3.wav", .18, 1.05), (S + "Laughter1.wav", .36, .9)], "ko": [(S + "Die3.wav",)]},
    # a vigia da neve: contida, gasta pouco ar
    "sael": {"voz": varias("martian/fem_attack_%d.wav", (1, 2, 4, 5), -1), "dor": varias("auravoice/fem_hurt_%d.wav", (1, 3), -1) + [("martian/fem_attack_3.wav", 0, None, -1)], "ko": [("auravoice/fem_ko_2.wav", 0, None, -1)]},
    # a andarilha do deserto: fala persa, seca e rouca
    "vessra": {"voz": [(P + "attack_1.ogg", .03, .72, -1.5), (P + "forward_1.ogg", 0, .72, -1.5), (P + "yes_1.ogg", 0, None, -1.5)], "dor": [(M + "06.ogg", 0, .55, -2), (M + "11.ogg", .92, 1.28, -2), (M + "10.ogg", 0, None, -2)],
               "grito": [(P + "to_war_1.ogg", 0, .95, -1.5)], "ko": [(M + "05.ogg", .1, 1.35, -2)]},
    # a do gelo: ordens curtas em grego antigo, sem levantar a voz
    "crysse": {"voz": [(G + "go_out_against_1.ogg", 0, .76), (G + "march_1.ogg", 0, .7), (G + "repair_1.ogg", 0, .36), (G + "attack_1.ogg", .22, .76)], "dor": varias("auravoice/fem_hurt_%d.wav", (4, 2), -2.5), "grito": [(G + "retreat_2.ogg", 0, 1.05)], "ko": [("auravoice/fem_ko_1.wav", 0, None, -2.5)]},
    # a santa: três gerações gritando a mesma palavra (a avó, ela e a menina)
    "iskra": {"voz": [[(W + "attack_01.ogg", .1, .62, -4), (W + "attack_02.ogg", .04, .54), (W + "attack_03.ogg", .05, .54, 3.5)], [(W + "attack_03.ogg", .05, .54, -4), (W + "attack_01.ogg", .1, .62), (W + "attack_02.ogg", .04, .54, 3.5)], [(W + "march_01.ogg", 0, .6, -4), (W + "march_01.ogg", 0, .6), (W + "attack_01.ogg", .1, .62, 3)]],
              "dor": [[(M + "08.ogg", 0, .5, -3), (D + "die4.wav", .06, .5, 2)], [(M + "12.ogg", 0, .5), (D + "die1.wav", .89, 1.35, -4)]],
              "grito": [[(W + "attack_01.ogg", .1, None, -4), (W + "attack_02.ogg", .04, None), (W + "attack_03.ogg", .05, None, 3.5)]], "ko": [[(D + "die4.wav", .06, .95, -4), (M + "04.ogg", .1, 1.1), (M + "12.ogg", 0, .95, 3)]]},
    # a mariposa: só cochicha (cochicho de verdade, não voz com efeito)
    "vespera": {"voz": [(K1, .68, 1.24), (K1, 1.32, 2.03), (K2,)], "dor": [("ccsounds/female_anguish_heavy_breathing_1.ogg", .5, 1.1), ("ccsounds/female_anguish_heavy_breathing_2.ogg", 0, .55)], "grito": [(K1, 0, 2.03), (K1, 0, 1.24)], "ko": [("ccsounds/female_anguish_heavy_breathing_2.ogg", .5, None)]},
    # o detetive: grave, perto do ouvido, rindo de canto
    "cassio": {"voz": [(A + "Laughter1.wav", .1, 1.1, -2), (A + "Doubt1.wav", .28, .85, -2), (Q + "Confirm1.wav", 0, .7, -2), (A + "Confirm2.wav", 0, None, -2)], "dor": [(A + "Hurt2.wav", 0, .46, -2), (A + "Hurt5.wav", 0, .3, -2), (A + "Hurt7.wav", 0, .55, -2)],
               "grito": [(A + "Doubt4.wav", .03, .98, -2), (A + "Laughter2.wav", .14, .85, -2)], "ko": [(A + "Die2.wav", 0, .95, -2)]},
    # o do trovão: guerreiro viking, enorme
    "thor": {"voz": [(N2 + "select1.wav", 0, None, -1), (N1 + "ack2.wav", .3, .7, -1), (N1 + "ack1.wav", .33, .72, -1), (N2 + "ack1.wav", .1, .73, -1)], "dor": varias("fmaudio/male2_hurt_%d.wav", (2, 4, 1), -4),
             "grito": [(N2 + "select2.wav", .04, None), (N2 + "ack2.wav", .13, .86)], "ko": [("fmaudio/male2_ko_1.wav", 0, None, -4)]},
    # o que dobra o caminho: solta o ar curto, junto com a estocada
    "kobar": {"voz": varias("beyer/male4_attack_%d.wav", (1, 2, 3, 6), -1.5), "dor": varias("beyer/male4_hurt_%d.wav", (1, 2, 3), -1.5), "grito": varias("beyer/male4_cry_%d.wav", (1, 2), -2), "ko": [("beyer/male4_ko_1.wav", 0, None, -1.5)]},
    # o rastreador: sopro curto atrás da máscara de osso, sem gastar voz
    "ilvar": {"voz": varias("soundbiter/male3_attack_%d.wav", (3, 4, 5, 6), 1), "dor": varias("soundbiter/male3_hurt_%d.wav", (1, 2, 3), 1), "grito": varias("soundbiter/male3_cry_%d.wav", (1, 2), 1), "ko": [("soundbiter/male3_ko_2.wav", 0, None, 1)]},
    # o guardião do poço: fala persa como a Vessra, seca e contida, abafada pela máscara de bronze
    "zahrak": {"voz": [(PH + "attack_1.ogg", 0, None, -2.5), (PH + "forward_1.ogg", 0, None, -2.5), (PH + "yes_1.ogg", 0, None, -2.5), (PH + "repair_1.ogg", 0, .8, -2.5)], "dor": [(MH + "02.ogg", .1, .55, -2), (MH + "05.ogg", 0, .5, -4), (MH + "06.ogg", .1, .52, -4)],
               "grito": [(PH + "to_war_1.ogg", 0, None, -2.5)], "ko": [(MH + "12.ogg", .35, 1.15, 0)]},
    # o cartógrafo: ordens curtas em latim, a língua dos mapas velhos, saindo de trás da máscara lisa
    "aster": {"voz": [(LM + "civ_male_attack_1.ogg", .05, .62, .5), (LM + "civ_male_retreat_1.ogg", 0, .62, .5), (LM + "civ_male_walk_1.ogg", 0, .62, .5), (LM + "civ_male_march_1.ogg", 0, .62, .5)],
              "dor": [(LM + "male_death_07.ogg", .2, .62, 1), (LM + "male_death_01.ogg", .3, .72, 1), (LM + "male_death_08.ogg", .5, .98, 1)], "grito": [(LM + "civ_male_go_out_against_1.ogg", 0, None, .5), (LM + "civ_male_repair_1.ogg", 0, None, .5)], "ko": [(LM + "male_death_03.ogg", .75, 1.6, 0)]},
    # a calígrafa: velha, fala a mesma língua dos mapas do Aster, sem pressa. Rouca e um pouco trêmula, nunca frágil
    "tilde": {"voz": [(LF + "civ_female_walk_1.ogg", 0, None, -4), (LF + "civ_female_go_out_against_1.ogg", 0, None, -4), (LF + "civ_female_attack_1.ogg", .1, .62, -4), (LF + "civ_female_hunt_1.ogg", 0, .6, -3)], "dor": [(LF + "female_death_03.ogg", .1, .5, -4), (LF + "female_death_01.ogg", .1, .5, -2), (LF + "female_death_09.ogg", 0, .4, -2)],
              "grito": [(LF + "civ_female_repair_1.ogg", 0, None, -3.5), (LF + "civ_female_garrison_1.ogg", 0, None, -3.5)], "ko": [(LF + "female_death_01.ogg", 0, None, -4)]},
    # a que plana: chama curta, de quem se acostumou a gritar contra o vento, abafada pelo elmo
    "cambara": {"voz": [(NV + "hunt_03.ogg", 0, .5, 1.5), (NV + "hunt_01.ogg", .28, .82, 1.5), (NV + "gather_01.ogg", .1, .6, 1.5), (NV + "garrison_03.ogg", .02, .5, 1.5)], "dor": [(NM + "02.ogg", 0, .5, 1), (NM + "07.ogg", 0, .45, 1), (NM + "02.ogg", .12, .55, 2.5)],
                "grito": [(NV + "go_out_against_02.ogg", 0, .62, 1.5), (NV + "go_out_against_01.ogg", .2, .9, 1.5)], "ko": [(NM + "07.ogg", 0, 1.3, 1)]},
    # o ferreiro de basalto: gigante
    "ogrum": {"voz": [(B + "select1.wav", .1, .75, -3), (B + "select4.wav", .03, .97, -3), (B + "ack1.wav", 0, .8, -3)], "dor": [(B + "die1.wav", 0, .6, -3), (B + "die2.wav", 0, .5, -2)], "grito": [(B + "ack1.wav", 0, 1.45, -3), (B + "die2.wav", 0, 1.3, -2)], "ko": [(B + "die4.wav", .1, None, -3)]},
    # o ladrão de sombra: cada som é um gesto de boca diferente
    "thallow": {"voz": [(Q + "Confirm5.wav", .05, .56), (Q + "EvilConfirm3.wav", .06, .7), (A + "Laughter2.wav", .14, .85, 2)], "dor": [("jam/gasp_m_1.wav",), (Q + "Hurt2.wav", 0, .4)], "grito": [(Q + "EvilConfirm1.wav", .08, .95)], "ko": [(Q + "Die1.wav", .62, 1.45)]},
    # a pele de pedra: só a respiração, abafada dentro do elmo. Puxa e solta o ar: um sopro sozinho não se entende como gente
    "vaelor": {"voz": [[(AR, .05, .40, 3), (AR, 1.0, 1.5, 2)], [(AR, .05, .32, 5), (AR, 1.0, 1.62, -1)], [(AR, .05, .34, 4), (AR, 1.0, 1.55, 0)]], "dor": [[("jam/gasp_m_1.wav", 0, .34, -4), (AR, 1.0, 1.4, 3)], [("jam/gasp_m_2.wav", 0, None, -3), (AR, 1.0, 1.4, 1)]],
               "grito": [[("jam/gasp.wav", .05, .98, 3), (AR, 1.0, 1.62, 0)], [("jam/gasp.wav", .05, .98), (AR, 1.0, 1.62, -2)]], "ko": [[(AR, .05, .47), (AR, 1.0, 1.62, -2), (AR, .05, .47, -4), (AR, 1.0, 1.62, -7)]]},
}
# ---------------------------------------------------------------- o jeito de cada um: o acabamento por cima da gravação
def _thor(x, r, t): return sala(soma((pico(peito(firme(x, .5), .35, -5), 150, 1, 4), 1), (trovao(r, 1.2, .4), .1 if t in ("grito", "ko") else 0)), 1.3, .22)
def _ogrum(x, r, t): return sala(soma((pico(peito(firme(x, .35), .25, -5), 110, 1, 3), 1), (norma(pedra(r, .5, .8, len(x) / SR + .1)), .1)), .9, .18)
def _thallow(x, r, t):
    if t != "dor": x = norma(soma((x, .8), (cochicho(x, 0), .45)))      # a sombra cochicha junto
    return ecos(x, .085, .3, 2, 2600)
def _vespera(x, r, t): return sala(ecos(soma((firme(x, .35), 1), (norma(asas(r, len(x) / SR + .1, 12, 800)), .1)), .11, .22, 2, 3500), .9, .16, .8)
JEITO = {
    "ysolde": lambda x, r, t: sala(pico(firme(x, .35), 2900, 1, 2), .35, .14), "calyx": lambda x, r, t: sala(pico(sopra(x, .1), 4300, 1, 3), .3, .12, .8), "roma": lambda x, r, t: sala(firme(x, .35), .4, .13),
    "kessa": lambda x, r, t: sala(pico(firme(x, .3), 2500, 1, 2), .25, .12), "nyra": lambda x, r, t: sala(pico(firme(x, .3), 3600, 1, 3), .25, .12, .8), "sael": lambda x, r, t: sala(baixa(x, 7000), .3, .12),
    "vessra": lambda x, r, t: sala(sopra(rasga(firme(x, .3), .3, 52), .14, (1500, 5500)), .2, .06), "crysse": lambda x, r, t: sala(pico(sopra(firme(x, .3), .1, (4000, 9000)), 3300, 1, 3), .9, .18, .9), "iskra": lambda x, r, t: sala(firme(x, .35), .5, .14),
    "tilde": lambda x, r, t: sala(pico(sopra(rasga(firme(x, .3), .26, 11), .16, (1500, 6000)), 420, 1, 2), .3, .09),
    "cambara": lambda x, r, t: sala(ecos(soma((firme(x, .4), 1), (mascara(x, 3000, (620, 1600)), .55)), .06, .15, 1, 2800), .35, .11),
    "cassio": lambda x, r, t: sala(pico(firme(x, .2), 170, 1, 3), .2, .05), "kobar": lambda x, r, t: sala(pico(firme(x, .35), 190, 1, 2), .3, .1), "ilvar": lambda x, r, t: sala(ecos(baixa(soma((firme(x, .3), 1), (ressoa(x, 760, 4), .4)), 4200), .13, .16, 1, 2200), .5, .14), "zahrak": lambda x, r, t: sala(soma((firme(x, .35), 1), (mascara(x, 2600, (520, 1350)), .5)), .4, .12), "aster": lambda x, r, t: sala(ecos(soma((firme(x, .35), 1), (mascara(x, 3400, (700, 1900)), .4)), .07, .2, 1, 3000), .6, .13), "thor": _thor, "ogrum": _ogrum, "thallow": _thallow, "vaelor": lambda x, r, t: sala(mascara(x), .35, .15, .3), "vespera": _vespera,
}
def tomada(p): return fala(*p)
def _junto(id_, L):
    """várias tomadas num som só: a Iskra grita em gerações (juntas, mas cada boca no seu tempo, senão vira coro); o Vaelor puxa e solta o ar, uma depois da outra"""
    if id_ == "iskra": return norma(soma(*[(tomada(q), v, a) for q, v, a in zip(L, (.8, 1, .55), (0, .05, .09))]))
    x = np.zeros(0)
    for k, q in enumerate(L): y = tomada(q) * (.45 if k % 2 == 0 else 1) * .8 ** (k // 2); x = np.concatenate([x, y])
    return norma(x)
def _receita(id_, tipo, p): return lambda r: JEITO[id_](tomada(p) if isinstance(p, tuple) else _junto(id_, p), r, tipo)
VOLUME = {"voz": -19.5, "dor": -19.5, "grito": -17, "ko": -15.5}
for _id, _E in ELENCO.items():
    for _t, _L in _E.items():
        for _i, _p in enumerate(_L, 1): junta(f"lutadores/{_id}/{_t}" + (f"_{_i}" if _t != "ko" else ""), VOLUME[_t], _receita(_id, _t, _p))
