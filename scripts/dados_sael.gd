extends RefCounted
## SAEL VARENNE: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "SAEL",
	"titulo": "A Vigia da Neve",
	"sprites": "res://assets/sael/pixel/sael.json",
	"fx": "",
	"cor": Color(0.36, 0.92, 0.80),
	"cor_escura": Color(0.12, 0.18, 0.24),
	"tom_alt": Color(1.1, 0.96, 0.9),
	"especiais": [
		{"nome": "Tiro de Cristal", "descricao": "UM TIRO RETO E VELOZ", "comando": "qcf", "botao": "P",
			"tipo": "sael_tiro", "slot": "projetil", "altura": "medio", "dano": 70.0, "vel_fraco": 320.0, "vel_forte": 460.0,
			"atordoa": 0.36, "defesa": 0.22, "empurra": 140.0, "chip": 6.0, "hitstop": 0.08, "caixa": [-12, -7, 24, 24], "vel_anim": 1.25},
		# três tiros curtos em alturas diferentes; se errar, demora a se recompor
		{"nome": "Rajada", "descricao": "TRÊS TIROS SEGUIDOS", "comando": "qcf", "botao": "K",
			"tipo": "sael_rajada", "slot": "rajada", "altura": "medio", "dano": 31.0, "vel": 380.0, "alcance": 200.0,
			"atordoa": 0.34, "defesa": 0.24, "empurra": 45.0, "chip": 2.0, "hitstop": 0.05, "caixa": [-9, -8, 18, 24], "vel_anim": 1.2},
	],
	# estilo de tiro: de perto só abre espaço. A pistola só aparece no especial; no direto quem acerta é a faca (osso "arma")
	"golpes": {
		"jab": {"vel": 1.333, "dano": 38.0, "empurra": 190.0, "recup": 0.13},
		"direto": {"ossos": ["arma"], "raio": 0.05, "dano": 76.0, "empurra": 280.0, "recup": 0.23},
		"chute": {"dano": 66.0, "empurra": 310.0, "recup": 0.17},
		"chute_alto": {"dano": 96.0, "empurra": 270.0, "recup": 0.3},
		"soco_baixo": {"dano": 34.0, "empurra": 170.0},
	},
}
