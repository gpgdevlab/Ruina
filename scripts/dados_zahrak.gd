extends RefCounted
## ZAHRAK: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_zahrak.gd.
## Duas distâncias: de perto a lâmina curta, rápida e fraca; de longe o balde na corrente, lento e pesado.
const DADOS := {
	"nome": "ZAHRAK",
	"titulo": "O Guardião do Poço",
	"sprites": "res://assets/zahrak/pixel/zahrak.json",
	"fx": "",
	"cor": Color(0.36, 0.80, 0.84),         # a água do poço
	"cor_escura": Color(0.20, 0.13, 0.08),
	"tom_alt": Color(0.9, 1.0, 1.1),
	"vida": 1010.0,
	"vel_andar": 0.94,
	"especiais": [
		# o balde bate no chão e um poço se abre; quem pisa nele leva a coluna de água. Apanhou: o poço seca
		{"nome": "Poço Aberto", "descricao": "ARMADILHA NO CHÃO", "comando": "qcf", "botao": "P",
			"tipo": "zahrak_poco", "slot": "armadilha", "altura": "medio", "dano": 96.0, "alcance": 170.0, "espera_uso": 2.6,
			"longe_fraco": 54.0, "longe_forte": 132.0, "dura": 4.6, "aviso": 0.24, "caixa": [-15, -100, 30, 100],
			"atordoa": 0.6, "defesa": 0.32, "empurra": 70.0, "chip": 10.0, "hitstop": 0.12, "derruba": true, "vel_anim": 1.35},
		# fraco: uma volta. Forte: duas. Cada volta acerta uma vez, dos dois lados, e quebra o projétil que encostar
		{"nome": "Roda da Corrente", "descricao": "ACERTA EM VOLTA, QUEBRA PROJÉTIL", "comando": "qcb", "botao": "P",
			"tipo": "zahrak_roda", "anim": "zahrak_roda", "altura": "medio", "dano": 52.0, "alcance": 78.0, "espera_uso": 1.8,
			"atordoa": 0.5, "defesa": 0.3, "empurra": 120.0, "chip": 7.0, "hitstop": 0.09},
	],
	# as duas têm modelo próprio (remodelagem/zahrak_skins.py); aqui, a cor da água (ou da areia), o título e o nome dos especiais
	"skins": {
		"cheia": {"cor": Color(0.42, 0.88, 1.0), "titulo": "O Guardião da Cheia", "especiais": {"zahrak_poco": "Olho da Cheia", "zahrak_roda": "Roda do Moinho"}},
		"seco": {"cor": Color(0.92, 0.72, 0.42), "titulo": "O Guardião de Nada", "especiais": {"zahrak_poco": "Poço Seco", "zahrak_roda": "Corrente Enferrujada"}},
	},
	"golpes": {
		# "arma" = o balde; "arma_l" = a ponta da lâmina
		"jab": {"ossos": ["arma_l"], "dano": 36.0},
		"soco_baixo": {"ossos": ["arma_l"], "dano": 34.0},
		"direto": {"ossos": ["arma"], "dano": 76.0, "raio": 0.12, "quadros": [5, 7]},
		"rasteira": {"ossos": ["arma"], "dano": 72.0, "raio": 0.11, "quadros": [4, 6]},
		"gancho": {"ossos": ["arma"], "raio": 0.12, "quadros": [2, 4]},
		"soco_ar": {"ossos": ["arma"], "dano": 62.0, "raio": 0.12},
	},
}
