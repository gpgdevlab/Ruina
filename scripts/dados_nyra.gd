extends RefCounted
## NYRA VARENNE: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "NYRA",
	"titulo": "A Condutora",
	"sprites": "res://assets/nyra/pixel/nyra.json",
	"fx": "",
	"cor": Color(0.98, 0.90, 0.32),
	"cor_escura": Color(0.06, 0.16, 0.20),
	"tom_alt": Color(0.9, 1.05, 1.1),
	"vel_andar": 1.12,
	"especiais": [
		# se pegar, prende o adversário por um instante: dá tempo de emendar um golpe
		{"nome": "Descarga", "descricao": "SOCO DE CHOQUE QUE PARALISA", "comando": "qcf", "botao": "P",
			"tipo": "nyra_choque", "altura": "medio", "dano": 76.0, "prende": 0.85, "prende_fraco": 0.6, "prende_pose": "choque",
			"atordoa": 0.45, "defesa": 0.26, "empurra": 60.0, "chip": 7.0, "hitstop": 0.13, "vel_anim": 1.2, "espera_uso": 1.3},
		# passa pela defesa. Pulo escapa, e no vento ela fica no chão
		{"nome": "Chave de Perna", "descricao": "PRENDE E DERRUBA QUEM DEFENDE", "comando": "qcf", "botao": "K",
			"tipo": "nyra_chave", "altura": "agarrao", "dano": 116.0, "alcance": 66.0, "atordoa": 0.5, "defesa": 0.3, "empurra": 90.0,
			"chip": 0.0, "hitstop": 0.05, "vel_anim": 1.15},
	],
	# estilo ágil: tudo sai e volta depressa, cada golpe tira pouco
	# quem acerta é a ponta do bastão: "arma" = mão direita, "arma_l" = mão esquerda (ossos que saem do modelo 3D)
	"golpes": {
		"jab": {"ossos": ["arma_l"], "raio": 0.06, "vel": 2.0, "recup": 0.09, "dano": 40.0, "empurra": 110.0, "vant": [5, 0]},
		"direto": {"ossos": ["arma"], "raio": 0.06, "vel": 2.0, "recup": 0.17, "dano": 77.0, "empurra": 160.0, "vant": [6, -4]},
		"chute": {"vel": 2.0, "recup": 0.13, "dano": 66.0, "empurra": 150.0},
		"chute_alto": {"vel": 1.333, "recup": 0.24, "dano": 97.0},
		"soco_baixo": {"ossos": ["arma"], "raio": 0.06, "vel": 2.0, "recup": 0.1, "dano": 34.0},
		"soco_ar": {"ossos": ["arma_l", "arma"], "raio": 0.06},
		"rasteira": {"vel": 1.333, "recup": 0.32, "dano": 74.0},
	},
}
