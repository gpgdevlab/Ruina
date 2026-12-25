extends RefCounted
## VIGIA OCO: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_vigia.gd.
## Chefe secundário: toma o lugar do rival na luta das ruínas (ModoHistoria). Alcance longo e saída lenta; o perigo é o que volta.
const DADOS := {
	"nome": "VIGIA OCO",
	"titulo": "O Que Guarda Sem Lembrar",
	"arquivo": "vigia",                     # nome dos retratos, quando não é o mesmo do letreiro
	"jogavel": false,                       # para liberar: true aqui e o id em Personagens.ORDEM
	"chefe_em": "arquivo",                  # o palco em que ele espera na história
	"vida": 1180.0,
	"sobe_rival": 1.1,
	"sprites": "res://assets/vigia/pixel/vigia.json",
	"fx": "",
	"cor": Color(0.68, 0.56, 1.0),          # as estrelas dentro do manto
	"cor_escura": Color(0.10, 0.07, 0.20),
	"tom_alt": Color(1.1, 0.95, 0.85),
	"vel_andar": 0.9,
	"apaga_nome": true,                     # golpe forte dele tira uma letra do nome de quem apanha
	"especiais": [
		# acerta na ida (no peito) e na volta (pelas costas e baixo). Fraco: uma gaveta. Forte: duas, a segunda por cima
		{"nome": "Gavetas Soltas", "descricao": "VAI E VOLTA PELAS COSTAS", "comando": "qcf", "botao": "P",
			"tipo": "vigia_gavetas", "slot": "projetil", "altura": "medio", "dano": 58.0, "dano_volta": 44.0, "alcance_fraco": 168.0, "alcance_forte": 233.0,
			"caixa": [-13, -11, 26, 22], "espera_uso": 2.4, "atordoa": 0.45, "defesa": 0.28, "empurra": 60.0, "chip": 7.0, "hitstop": 0.09},
		# as folhas saem do chão dos dois lados e se fecham onde o rival estava. Fraco: na frente dele
		{"nome": "Página em Branco", "descricao": "ESCONDE A VIDA DO RIVAL", "comando": "qcb", "botao": "P",
			"tipo": "vigia_apaga", "anim": "vigia_apaga", "slot": "armadilha", "altura": "medio", "dano": 118.0, "espera_uso": 4.2, "apaga": 5.0,
			"perto": 62.0, "junta": 0.62, "caixa": [-14, -100, 28, 100],
			"atordoa": 0.6, "defesa": 0.36, "empurra": 90.0, "chip": 16.0, "hitstop": 0.14, "derruba": true},
	],
	"golpes": {
		"jab": {"ossos": ["hand_l"], "dano": 40.0},
		"soco_baixo": {"ossos": ["hand_l"], "dano": 37.0},
		"chute": {"ossos": ["foot_l"], "dano": 66.0},
		"chute_alto": {"ossos": ["foot_r"], "dano": 96.0},
		"direto": {"ossos": ["arma"], "dano": 92.0, "raio": 0.13, "quadros": [5, 7], "prep_max": 15},
		"rasteira": {"ossos": ["foot_l"], "dano": 82.0, "raio": 0.10, "quadros": [4, 6], "prep_max": 13},
		"gancho": {"ossos": ["arma"], "raio": 0.13, "quadros": [2, 4]},
		"soco_ar": {"ossos": ["arma"], "dano": 66.0, "raio": 0.13},
	},
}
