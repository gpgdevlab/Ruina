extends RefCounted
## A SERPENTE DO SAL: dados de jogo. Lido por personagens.gd (tem de ser const). Os especiais em scripts/esp_serpente.gd.
## Chefe secundário (ModoHistoria): de perto bate com a cabeça (soco), de longe com o rabo (chute).
const DADOS := {
	"nome": "SERPENTE",
	"titulo": "A Última Onda",
	"jogavel": false,                       # para liberar: true aqui e o id em Personagens.ORDEM
	"chefe_em": "marpedra",                 # o palco em que ela espera na história
	"vida": 860.0,
	"gordo": 1.7,                           # o corpo dela fica atrás da cabeça: sem isto o golpe do rival passava 24 px antes do que passa em gente
	"entrada": true,
	"sprites": "res://assets/serpente/pixel/serpente.json",
	"fx": "",
	"cor": Color(0.55, 0.95, 0.97),         # a luz da água
	"cor_escura": Color(0.10, 0.16, 0.24),
	"tom_alt": Color(0.86, 0.96, 1.08),
	"vel_andar": 0.92,
	"especiais": [
		# mergulha no sal e atravessa a arena em arcos, como agulha. Quem fica entre dois arcos ou pula por cima não leva
		{"nome": "Costura do Mar", "descricao": "MERGULHA E SAI DO OUTRO LADO", "comando": "qcf", "botao": "P",
			"tipo": "serpente_costura", "altura": "medio", "dano": 90.0, "espera_uso": 4.4, "arcos": 4, "atordoa": 0.5, "defesa": 0.34,
			"empurra": 130.0, "chip": 12.0, "hitstop": 0.15, "derruba": true},
		# joga o peito no chão: a onda anda, quebra e vira pedra. A pedra segura tiros até alguém encostar nela
		{"nome": "Onda de Pedra", "descricao": "QUEBRA E VIRA MURO CONTRA TIRO", "comando": "qcb", "botao": "P",
			"tipo": "serpente_onda", "anim": "serpente_onda", "slot": "projetil", "altura": "medio", "dano": 76.0, "espera_uso": 3.6,
			"vel_fraco": 210.0, "vel_forte": 170.0, "alcance_fraco": 74.0, "alcance_forte": 190.0, "pedra": 2.6,
			"caixa": [-16, -40, 40, 40], "atordoa": 0.5, "defesa": 0.34, "empurra": 170.0, "chip": 10.0, "hitstop": 0.12},
	],
	"golpes": {
		"jab": {"ossos": ["arma"], "dano": 34.0, "raio": 0.12, "quadros": [2, 3]},
		"soco_baixo": {"ossos": ["arma"], "dano": 36.0, "raio": 0.12, "quadros": [2, 3]},
		"direto": {"ossos": ["arma"], "dano": 80.0, "raio": 0.15, "quadros": [5, 7], "prep_max": 17},
		"gancho": {"ossos": ["arma"], "raio": 0.15, "quadros": [2, 4]},
		"soco_ar": {"ossos": ["arma"], "dano": 66.0, "raio": 0.14, "quadros": [3, 7]},
		"chute": {"ossos": ["foot_l"], "dano": 62.0, "raio": 0.10, "quadros": [3, 5]},
		"chute_alto": {"ossos": ["foot_l"], "dano": 94.0, "raio": 0.12, "quadros": [5, 7], "prep_max": 18},
		"rasteira": {"ossos": ["foot_l"], "dano": 76.0, "raio": 0.10, "quadros": [4, 6], "prep_max": 14},
		"salto_alto": {"ossos": ["foot_l"], "raio": 0.11},
		"chute_ar": {"ossos": ["foot_l"], "raio": 0.11},
	},
}
