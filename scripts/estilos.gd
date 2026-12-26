class_name Estilos
## Estilos de luta. Cada lutador tem um: ele decide as sequências (que golpe emenda em qual), o golpe que levanta o
## rival, a vantagem própria e, para quem já tem as animações, golpes desenhados só para o estilo.
##
##   nome, resumo   textos da tela de escolha
##   cadeias        golpe que encostou -> golpes em que ele emenda (cada um só uma vez por sequência; jab até 3)
##   na_defesa      a sequência continua mesmo se o rival defender (só entre golpes fracos)
##   levanta        {"golpe", "min"}: esse golpe joga o rival para o alto se for ao menos o min-ésimo emendado
##   contra         multiplicador do contra-golpe (acertar quem está golpeando); padrão 1.25
##   guarda         multiplicador do desgaste da guarda do rival
##   perfeita       janela da defesa perfeita, em segundos
##   arranque       multiplicador da distância do arranque
##   esquiva        s de invencibilidade no começo do arranque para trás
##   agarra         {"dist": px a mais, "dano": multiplicador}
##   ponta          bônus de dano de quem acerta com a ponta (longe)
##   cancela        golpes fortes que também emendam em especial (os fracos sempre emendam)
##   passo          1: golpe que encostou emenda num arranque para a frente (→ →); -1: num recuo (← ←)
##   pula           golpe fraco que encostou emenda num pulo para a frente (segurar cima)
##   couraca        golpes que, na preparação, aguentam um golpe fraco sem parar
##   vant           quadros de vantagem próprios do estilo em alguns golpes [acertando, defendido] (Lutador.VANTAGEM)
##   cpu            jeito de lutar da CPU: "pesos" dos golpes e multiplicadores de "agarra", "pulo", "recuo" e "defesa"
##   golpes         o que muda na tabela GOLPES do lutador.gd (vale antes dos números do personagem)

const LISTA := {
	"boxe": {"nome": "BOXE", "resumo": "JABS RÁPIDOS E ESQUIVA",
		"cadeias": {"jab": ["jab", "direto", "soco_baixo"], "soco_baixo": ["direto", "jab", "gancho"], "direto": ["chute", "soco_baixo", "gancho"]},
		"na_defesa": true, "levanta": {"golpe": "chute", "min": 3}, "cancela": ["direto"], "esquiva": 0.1, "arranque": 1.0,
		"cpu": {"pesos": {"jab": 2.2, "soco_baixo": 1.3, "direto": 1.2, "chute": 0.7, "chute_alto": 0.4, "rasteira": 0.5, "gancho": 0.5}, "pulo": 0.5, "recuo": 1.0}},
	"muay_thai": {"nome": "MUAY THAI", "resumo": "QUEBRA A GUARDA DO RIVAL",
		"cadeias": {"jab": ["direto", "chute"], "chute": ["direto", "chute_alto"], "direto": ["chute_alto"], "soco_baixo": ["chute", "gancho"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "guarda": 1.35, "arranque": 0.95, "vant": {"chute": [4, -1], "chute_alto": [8, -5]},
		"cpu": {"pesos": {"jab": 0.9, "soco_baixo": 0.6, "direto": 1.0, "chute": 1.9, "chute_alto": 1.2, "rasteira": 0.7}, "agarra": 1.3, "pulo": 0.7}},
	"karate": {"nome": "KARATÊ", "resumo": "CONTRA-GOLPE E DEFESA PERFEITA",
		"cadeias": {"jab": ["direto"], "chute": ["direto"], "direto": ["chute_alto", "rasteira"], "soco_baixo": ["direto", "chute", "gancho"]},
		"levanta": {"golpe": "chute_alto", "min": 1}, "contra": 1.45, "perfeita": 0.14, "arranque": 1.05,
		"cpu": {"pesos": {"jab": 0.8, "soco_baixo": 0.8, "direto": 1.9, "chute": 1.1, "chute_alto": 0.7, "rasteira": 0.8}, "defesa": 1.5, "pulo": 0.7}},
	"agarrada": {"nome": "LUTA AGARRADA", "resumo": "AGARRÃO FORTE E DE LONGE",
		"cadeias": {"jab": ["direto", "chute"], "soco_baixo": ["direto", "gancho"], "chute": ["direto"]},
		"levanta": {"golpe": "direto", "min": 2}, "agarra": {"dist": 10.0, "dano": 1.25}, "arranque": 0.85,
		"cpu": {"pesos": {"jab": 1.2, "soco_baixo": 1.1, "direto": 1.0, "chute": 1.0, "chute_alto": 0.6, "rasteira": 0.7}, "agarra": 2.4, "pulo": 0.8}},
	"capoeira": {"nome": "CAPOEIRA", "resumo": "CHUTES EM SEQUÊNCIA E GINGA",
		"cadeias": {"jab": ["chute", "rasteira"], "chute": ["rasteira", "chute_alto"], "rasteira": [], "soco_baixo": ["rasteira", "chute", "gancho"], "direto": ["chute"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "arranque": 1.2, "esquiva": 0.06,
		"cpu": {"pesos": {"jab": 0.5, "soco_baixo": 0.5, "direto": 0.5, "chute": 2.0, "chute_alto": 1.3, "rasteira": 1.6}, "pulo": 1.5, "recuo": 1.4}},
	# (23/12) estilos novos: antes a mesma "ARMAS" juntava martelo, bastão, espada e quem nem arma tem
	"haste": {"nome": "BOJUTSU", "resumo": "CONTROLA DE LONGE COM A PONTA",
		"cadeias": {"jab": ["direto", "soco_baixo"], "soco_baixo": ["direto", "gancho"], "chute": ["direto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "ponta": 1.2, "arranque": 0.9, "vant": {"direto": [5, -8], "soco_baixo": [3, -1]},
		"cpu": {"pesos": {"jab": 0.9, "soco_baixo": 0.9, "direto": 1.9, "chute": 0.9, "chute_alto": 0.8, "rasteira": 1.0}, "agarra": 0.4, "pulo": 0.6, "recuo": 1.9}},
	"esgrima": {"nome": "ESGRIMA", "resumo": "ACERTA E SAI ANTES DO TROCO",
		"cadeias": {"jab": ["jab", "direto"], "soco_baixo": ["direto", "gancho"], "chute": ["direto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "passo": -1, "ponta": 1.1, "perfeita": 0.12, "arranque": 1.15,
		"cpu": {"pesos": {"jab": 1.5, "soco_baixo": 0.8, "direto": 1.7, "chute": 0.8, "chute_alto": 0.6, "rasteira": 0.7}, "agarra": 0.5, "defesa": 1.2, "recuo": 1.5}},
	"pesado": {"nome": "PESO-PESADO", "resumo": "GOLPE FORTE NÃO PARA COM O FRACO",
		"cadeias": {"jab": ["direto"], "soco_baixo": ["direto", "gancho"], "chute": ["direto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "couraca": ["direto", "chute_alto"], "guarda": 1.2, "arranque": 0.85, "vant": {"direto": [8, -5], "chute_alto": [10, -7]},
		"cpu": {"pesos": {"jab": 0.6, "soco_baixo": 0.7, "direto": 2.0, "chute": 0.8, "chute_alto": 1.5, "rasteira": 0.9}, "agarra": 1.2, "pulo": 0.4, "recuo": 0.6}},
	"lanca": {"nome": "LANÇA", "resumo": "FURA DE LONGE E JÁ CHEGA PERTO",
		"cadeias": {"jab": ["jab", "soco_baixo", "direto"], "soco_baixo": ["direto", "chute", "gancho"], "chute": ["direto", "rasteira"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "passo": 1, "arranque": 1.25, "cancela": ["direto"],
		"cpu": {"pesos": {"jab": 1.6, "soco_baixo": 1.1, "direto": 1.3, "chute": 1.0, "chute_alto": 0.6, "rasteira": 0.8}, "agarra": 0.5, "pulo": 0.9, "recuo": 1.6}},
	"arco": {"nome": "ARCO-LÂMINA", "resumo": "CORTA, RECUA E DEIXA ARMADO",
		"cadeias": {"jab": ["jab", "soco_baixo", "direto"], "soco_baixo": ["direto", "rasteira", "gancho"], "chute": ["direto", "chute_alto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "passo": -1, "ponta": 1.1, "cancela": ["direto", "chute_alto"], "arranque": 1.1, "esquiva": 0.06,
		"cpu": {"pesos": {"jab": 1.4, "soco_baixo": 1.1, "direto": 1.4, "chute": 1.2, "chute_alto": 0.8, "rasteira": 0.9}, "agarra": 0.4, "pulo": 0.9, "recuo": 1.8}},
	"corrente": {"nome": "CORRENTE E LÂMINA", "resumo": "CORTA DE PERTO, ESMAGA DE LONGE",
		"cadeias": {"jab": ["jab", "soco_baixo", "direto"], "soco_baixo": ["jab", "direto", "gancho"], "chute": ["direto", "rasteira"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "ponta": 1.15, "guarda": 1.15, "arranque": 0.95, "cancela": ["direto"],
		"cpu": {"pesos": {"jab": 1.3, "soco_baixo": 1.0, "direto": 1.8, "chute": 0.9, "chute_alto": 0.7, "rasteira": 1.1}, "agarra": 0.6, "pulo": 0.7, "recuo": 1.5}},
	"kali": {"nome": "KALI", "resumo": "CORTA, GRUDA E CONTINUA",
		"cadeias": {"jab": ["jab", "soco_baixo", "chute", "direto"], "soco_baixo": ["jab", "chute", "direto", "gancho"], "chute": ["direto"], "direto": ["rasteira"]},
		"na_defesa": true, "passo": 1, "arranque": 1.1,
		"cpu": {"pesos": {"jab": 2.0, "soco_baixo": 1.7, "direto": 0.9, "chute": 1.0, "chute_alto": 0.3, "rasteira": 0.9}, "pulo": 0.7, "recuo": 0.6}},
	"pincelada": {"nome": "PINCELADA", "resumo": "ARMA A TINTA E EMPURRA O RIVAL NELA",
		"cadeias": {"jab": ["jab", "chute", "direto"], "soco_baixo": ["direto", "gancho"], "chute": ["direto", "rasteira"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "passo": -1, "cancela": ["direto", "rasteira"], "arranque": 1.05, "esquiva": 0.06, "perfeita": 0.11,
		"cpu": {"pesos": {"jab": 1.8, "soco_baixo": 1.2, "direto": 2.0, "chute": 1.2, "chute_alto": 0.4, "rasteira": 1.1}, "agarra": 0.9, "defesa": 1.2, "pulo": 0.7, "recuo": 1.2}},
	"leque": {"nome": "LEQUE DE GUERRA", "resumo": "TRÊS TOQUES LEVES ABREM PARA O PESADO",
		"cadeias": {"jab": ["jab", "soco_baixo", "direto"], "soco_baixo": ["jab", "rasteira", "gancho"], "chute": ["direto", "chute_alto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 3}, "passo": -1, "cancela": ["direto"], "arranque": 1.1, "esquiva": 0.06,
		"cpu": {"pesos": {"jab": 1.7, "soco_baixo": 1.3, "direto": 1.4, "chute": 0.9, "chute_alto": 0.8, "rasteira": 1.1}, "agarra": 0.6, "pulo": 1.7, "recuo": 1.2}},
	"kung_fu": {"nome": "KUNG FU", "resumo": "GOLPE FRACO VIRA PULO",
		"cadeias": {"jab": ["jab", "chute"], "soco_baixo": ["chute", "gancho"], "chute": ["chute_alto", "direto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "pula": true, "arranque": 1.15, "esquiva": 0.06,
		"cpu": {"pesos": {"jab": 1.2, "soco_baixo": 0.8, "direto": 0.7, "chute": 1.7, "chute_alto": 0.9, "rasteira": 0.6}, "agarra": 0.6, "pulo": 2.2}},
}

const DE := {
	"YSOLDE": "muay_thai", "LIMIAR": "muay_thai", "SOLENNAR": "muay_thai", "VIGIA": "pesado", "COLOSSO": "pesado", "PEREGRINO": "haste", "PORTEIRO": "haste", "SERPENTE": "corrente", "MAE": "karate",
	"MORROWEN": "agarrada", "GRAEL": "agarrada", "ODRANE": "agarrada",
	"CASSIO": "boxe", "VARKO": "boxe", "ROMA": "boxe", "KESSA": "boxe",
	"CALYX": "capoeira", "TISNE": "capoeira",
	"SAEL": "karate",
	"CRYSSE": "haste", "ISKRA": "haste",
	"QUILLON": "esgrima", "VAELOR": "esgrima",
	"THOR": "pesado", "OGRUM": "pesado", "HEXAGOR": "pesado",
	"THALLOW": "kali", "VESSRA": "kali", "NYRA": "kali",
	"VESPERA": "kung_fu", "ASTER": "kung_fu",
	"KOBAR": "lanca",
	"ILVAR": "arco",
	"ZAHRAK": "corrente",
	"TILDE": "pincelada",
	"CAMBARA": "leque",
}

## as sequências ficaram maiores: menos dano por golpe mantém o round em uns 40 s
const DANO_GERAL := 0.95

## ajuste fino do equilíbrio (medido em torneio de todos contra todos com a CPU): [dano que causa, dano que recebe]
const AJUSTE := {
	"CALYX": [1.010, 0.990],
	"CASSIO": [1.014, 0.986],
	"CRYSSE": [0.825, 1.212],
	"GRAEL": [0.987, 1.014],
	"HEXAGOR": [1.017, 0.984],
	"ILVAR": [0.896, 1.116],
	"ISKRA": [1.056, 0.947],
	"KESSA": [1.098, 0.911],
	"KOBAR": [0.845, 1.185],
	"LIMIAR": [1.046, 0.956],
	"MORROWEN": [1.061, 0.943],
	"NYRA": [0.952, 1.051],
	"ODRANE": [1.102, 0.907],
	"OGRUM": [1.145, 0.873],
	"QUILLON": [1.018, 0.983],
	"ROMA": [1.123, 0.890],
	"SAEL": [0.931, 1.075],
	"THALLOW": [0.956, 1.046],
	"THOR": [0.916, 1.092],
	"TISNE": [0.923, 1.083],
	"VAELOR": [0.793, 1.261],
	"VARKO": [1.120, 0.893],
	"VESPERA": [0.942, 1.061],
	"VESSRA": [0.954, 1.049],
	"YSOLDE": [0.940, 1.064],
	"ZAHRAK": [0.860, 1.160],
	"ASTER": [0.970, 1.037],
	"TILDE": [1.070, 0.935],
	"CAMBARA": [0.970, 1.031],
}

static func forca(id: String) -> float: return float(AJUSTE[id][0]) if AJUSTE.has(id) else 1.0
static func pele(id: String) -> float: return DANO_GERAL * (float(AJUSTE[id][1]) if AJUSTE.has(id) else 1.0)

static func de(id: String) -> Dictionary:
	return LISTA.get(DE.get(id, "boxe"), {})
