extends RefCounted
## ASTER: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_aster.gd.
## Vive de trocar de lugar: anda depressa, bate dos dois lados e sai. Cada golpe tira pouco e ele aguenta menos que a média.
const DADOS := {
	"nome": "ASTER",
	"titulo": "O Cartógrafo",
	"sprites": "res://assets/aster/pixel/aster.json",
	"fx": "",
	"cor": Color(1.0, 0.56, 0.42),          # a tinta da rota: coral, a cor da barra da calça
	"cor_escura": Color(0.07, 0.16, 0.24),  # petróleo
	"tom_alt": Color(1.1, 0.96, 0.84),
	"vida": 970.0,
	"vel_andar": 1.12,
	"especiais": [
		# risca a rota no ar e passa por ela. Fraco: curta e baixa (dá para pular). Forte: longa, com o meio alto (dá para agachar)
		{"nome": "Rota Impossível", "descricao": "RISCA UMA LINHA E ATRAVESSA CORTANDO", "comando": "qcf", "botao": "P",
			"tipo": "aster_rota", "altura": "medio", "dano": 88.0, "alcance": 210.0, "alcance_fraco": 124.0, "espera_uso": 1.6,
			"atordoa": 0.55, "defesa": 0.3, "empurra": 90.0, "chip": 9.0, "hitstop": 0.14, "derruba": true, "vel_anim": 1.3},
		# primeira vez: marca o chão. Segunda: volta para a marca de onde estiver, até no meio de um golpe que encostou ou no ar
		{"nome": "Ponto de Retorno", "descricao": "MARCA O CHÃO. DE NOVO: VOLTA CORTANDO", "comando": "qcb", "botao": "P",
			"tipo": "aster_ponto", "slot": "armadilha", "altura": "medio", "dano": 66.0, "alcance": 120.0, "longe_forte": 84.0,
			"fica": 6.0, "espera_volta": 2.4, "atordoa": 0.5, "defesa": 0.28, "empurra": 110.0, "chip": 7.0, "hitstop": 0.12},
	],
	# as duas têm modelo próprio (remodelagem/aster_skins.py); aqui, a cor da linha, o título e o nome dos especiais
	"skins": {
		"papel": {"cor": Color(0.42, 0.76, 0.84), "titulo": "O Boneco da Margem", "especiais": {"aster_rota": "Vinco", "aster_ponto": "Página Marcada"}},
		"ceu": {"cor": Color(0.78, 0.8, 1.0), "titulo": "O Que Mede a Noite", "especiais": {"aster_rota": "Estrela Cadente", "aster_ponto": "Estrela Fixa"}},
	},
	"golpes": {
		# quem acerta é a ponta da meia-lua ("arma" = mão direita, "arma_l" = esquerda); nos chutes, o pé
		"jab": {"ossos": ["arma"], "dano": 36.0},
		"soco_baixo": {"ossos": ["arma_l"], "dano": 34.0},
		"direto": {"ossos": ["arma_l"], "dano": 74.0, "quadros": [5, 7]},
		"gancho": {"ossos": ["arma"], "quadros": [2, 4]},
		"soco_ar": {"ossos": ["arma", "arma_l"], "dano": 58.0},
	},
}
