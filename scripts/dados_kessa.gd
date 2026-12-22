extends RefCounted
## KESSA DUROTH: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "KESSA",
	"titulo": "A Caçadora de Runas",
	"sprites": "res://assets/kessa/pixel/kessa.json",
	"fx": "",
	"cor": Color(0.32, 0.64, 1.0),
	"cor_escura": Color(0.12, 0.13, 0.20),
	"tom_alt": Color(1.1, 0.95, 0.85),
	"especiais": [
		# rápido, reto e seguro: pega em pé e agachado, pula-se por cima
		{"nome": "Dardo Rúnico", "descricao": "TIRO RETO, RÁPIDO E SEGURO", "comando": "qcf", "botao": "P",
			"tipo": "kessa_dardo", "slot": "projetil", "altura": "medio", "dano": 84.0, "vel_fraco": 300.0, "vel_forte": 420.0,
			"atordoa": 0.36, "defesa": 0.22, "empurra": 150.0, "chip": 7.0, "hitstop": 0.08, "caixa": [-14, -6, 26, 22], "vel_anim": 1.3},
		# a corrente dá pouco dano, mas traz o adversário para perto. No vento, ela demora a recolher
		{"nome": "Corrente de Captura", "descricao": "PUXA O ADVERSÁRIO PARA PERTO", "comando": "qcf", "botao": "K",
			"tipo": "kessa_corrente", "altura": "medio", "dano": 70.0, "alcance": 190.0, "alcance_fraco": 125.0, "vel": 430.0, "vel_volta": 520.0,
			"puxar_ate": 52.0, "atordoa": 0.72, "defesa": 0.3, "empurra": 0.0, "chip": 5.0, "hitstop": 0.12, "caixa": [-8, -7, 20, 24], "vel_anim": 1.15},
	],
	# estilo de distância: chutes longos que empurram; de perto bate fraco
	"golpes": {
		"jab": {"dano": 40.0, "empurra": 230.0, "recup": 0.14},
		"direto": {"dano": 78.0, "empurra": 330.0, "recup": 0.24},
		"chute": {"ossos": ["hand_r", "hand_l"], "dano": 72.0, "empurra": 320.0, "recup": 0.19},
		"chute_alto": {"dano": 100.0, "empurra": 300.0, "recup": 0.32},
		"soco_baixo": {"dano": 34.0, "empurra": 200.0},
	},
}
