extends RefCounted
## ILVAR: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_ilvar.gd.
## Precisão: alcance médio e golpes que tiram pouco. O que rende é preparar: a flecha que fica no ar e o eco que repete.
const DADOS := {
	"nome": "ILVAR",
	"titulo": "O Que Já Esteve Aqui",
	"sprites": "res://assets/ilvar/pixel/ilvar.json",
	"fx": "",
	"cor": Color(0.55, 0.96, 0.82),         # a aurora das fitas
	"cor_escura": Color(0.24, 0.07, 0.16),  # túnica
	"tom_alt": Color(0.86, 0.94, 1.1),
	"vida": 960.0,
	"vel_andar": 1.06,
	# cada roupa tem modelo próprio (remodelagem/ilvar_skins.py); aqui, a cor da luz, o título e o nome dos especiais
	"skins": {
		"verao": {"cor": Color(1.0, 0.82, 0.36), "titulo": "O Que Espera na Sombra", "especiais": {"ilvar_flecha": "Espinho de Ontem", "ilvar_eco": "Eco do Meio-Dia"}},
		"amanha": {"cor": Color(0.66, 0.82, 1.0), "titulo": "O Que Ainda Vai Chegar", "especiais": {"ilvar_flecha": "Flecha de Amanhã", "ilvar_eco": "Eco Antigo"}},
	},
	"especiais": [
		# a flecha sai, para no ar e só depois voa até o rival, de onde quer que ele esteja. Apanhou antes disso: ela se desfaz
		{"nome": "Flecha de Ontem", "descricao": "PARA NO AR E VOA DEPOIS", "comando": "qcf", "botao": "P",
			"tipo": "ilvar_flecha", "slot": "projetil", "altura": "medio", "dano": 88.0, "alcance": 230.0,
			"para_fraco": 64.0, "para_forte": 150.0, "espera_fraco": 0.7, "espera_forte": 1.25, "vel": 420.0, "caixa": [-15, -5, 28, 10],
			"atordoa": 0.55, "defesa": 0.3, "empurra": 110.0, "chip": 10.0, "hitstop": 0.12, "vel_anim": 1.35, "osso_lancar": "hand_r"},
		# fraco: o eco dá só o último golpe, na hora. Forte: refaz o último segundo inteiro, no lugar onde aconteceu
		{"nome": "Eco", "descricao": "SEU PASSADO REPETE O GOLPE", "comando": "qcb", "botao": "P",
			"tipo": "ilvar_eco", "anim": "ilvar_eco", "altura": "medio", "dano": 60.0, "alcance": 120.0, "espera_uso": 3.0, "parte": 0.68,
			"atordoa": 0.5, "defesa": 0.26, "empurra": 90.0, "chip": 6.0, "hitstop": 0.09},
	],
	"golpes": {
		# as lâminas do arco é que cortam ("arma" = ponta de cima, "arma_b" = ponta de baixo)
		"jab": {"ossos": ["arma"], "dano": 35.0},
		"direto": {"ossos": ["arma"], "dano": 70.0},
		"soco_baixo": {"ossos": ["arma"], "dano": 34.0},
		"rasteira": {"ossos": ["arma"], "dano": 66.0},
		"gancho": {"ossos": ["arma"], "raio": 0.12},
		"soco_ar": {"ossos": ["arma"]},
	},
}
