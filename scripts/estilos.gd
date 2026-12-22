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
##   golpes         o que muda na tabela GOLPES do lutador.gd (vale antes dos números do personagem)

const LISTA := {
	"boxe": {"nome": "BOXE", "resumo": "JABS RÁPIDOS E ESQUIVA",
		"cadeias": {"jab": ["jab", "direto", "soco_baixo"], "soco_baixo": ["direto", "jab"], "direto": ["chute"]},
		"na_defesa": true, "levanta": {"golpe": "chute", "min": 3}, "esquiva": 0.1, "arranque": 1.0},
	"muay_thai": {"nome": "MUAY THAI", "resumo": "QUEBRA A GUARDA DO RIVAL",
		"cadeias": {"jab": ["direto", "chute"], "chute": ["direto", "chute_alto"], "direto": ["chute_alto"], "soco_baixo": ["chute"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "guarda": 1.35, "arranque": 0.95},
	"karate": {"nome": "KARATÊ", "resumo": "CONTRA-GOLPE E DEFESA PERFEITA",
		"cadeias": {"jab": ["direto"], "chute": ["direto"], "direto": ["chute_alto", "rasteira"], "soco_baixo": ["direto", "chute"]},
		"levanta": {"golpe": "chute_alto", "min": 1}, "contra": 1.45, "perfeita": 0.14, "arranque": 1.05},
	"agarrada": {"nome": "LUTA AGARRADA", "resumo": "AGARRÃO FORTE E DE LONGE",
		"cadeias": {"jab": ["direto", "chute"], "soco_baixo": ["direto"], "chute": ["direto"]},
		"levanta": {"golpe": "direto", "min": 2}, "agarra": {"dist": 10.0, "dano": 1.25}, "arranque": 0.85},
	"capoeira": {"nome": "CAPOEIRA", "resumo": "CHUTES EM SEQUÊNCIA E GINGA",
		"cadeias": {"jab": ["chute", "rasteira"], "chute": ["rasteira", "chute_alto"], "rasteira": [], "soco_baixo": ["rasteira", "chute"], "direto": ["chute"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "arranque": 1.2, "esquiva": 0.06},
	"armas": {"nome": "ARMAS", "resumo": "MAIS DANO COM A PONTA DA ARMA",
		"cadeias": {"jab": ["direto", "soco_baixo"], "soco_baixo": ["direto"], "chute": ["direto"], "direto": ["chute_alto"]},
		"levanta": {"golpe": "chute_alto", "min": 2}, "ponta": 1.15, "arranque": 0.95},
}

const DE := {
	"YSOLDE": "muay_thai", "MORROWEN": "agarrada", "CALYX": "capoeira", "GRAEL": "agarrada", "VESPERA": "armas",
	"OGRUM": "agarrada", "CRYSSE": "armas", "QUILLON": "karate", "THALLOW": "agarrada", "ODRANE": "agarrada",
	"VESSRA": "karate", "ISKRA": "armas", "VAELOR": "armas", "KESSA": "boxe", "NYRA": "karate", "SAEL": "karate",
	"CASSIO": "boxe", "THOR": "armas", "VARKO": "boxe", "TISNE": "capoeira", "ROMA": "boxe", "LIMIAR": "muay_thai",
	"HEXAGOR": "armas", "SOLENNAR": "muay_thai",
}

## ajuste fino do equilíbrio (medido em torneio de todos contra todos com a CPU): [dano que causa, dano que recebe]
const AJUSTE := {
	"CALYX": [1.048, 0.955],
	"CASSIO": [0.957, 1.045],
	"CRYSSE": [0.815, 1.228],
	"GRAEL": [1.029, 0.972],
	"HEXAGOR": [0.910, 1.100],
	"ISKRA": [1.065, 0.939],
	"KESSA": [1.089, 0.919],
	"LIMIAR": [1.030, 0.971],
	"MORROWEN": [1.006, 0.994],
	"NYRA": [0.959, 1.043],
	"ODRANE": [1.052, 0.951],
	"OGRUM": [1.072, 0.933],
	"QUILLON": [1.037, 0.965],
	"ROMA": [1.214, 0.824],
	"SAEL": [0.966, 1.035],
	"THALLOW": [0.985, 1.015],
	"THOR": [0.938, 1.066],
	"TISNE": [0.911, 1.098],
	"VAELOR": [0.958, 1.044],
	"VARKO": [1.047, 0.955],
	"VESPERA": [0.952, 1.050],
	"VESSRA": [0.992, 1.008],
	"YSOLDE": [0.945, 1.058],
}

static func forca(id: String) -> float: return float(AJUSTE[id][0]) if AJUSTE.has(id) else 1.0
static func pele(id: String) -> float: return float(AJUSTE[id][1]) if AJUSTE.has(id) else 1.0

static func de(id: String) -> Dictionary:
	return LISTA.get(DE.get(id, "boxe"), {})
