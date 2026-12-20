extends RefCounted
## TISNE: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "TISNE",
	"titulo": "A Mancha do Sol",
	"sprites": "res://assets/tisne/pixel/tisne.json",
	"fx": "",
	"cor": Color(1.0, 0.72, 0.2),
	"cor_escura": Color(0.09, 0.06, 0.18),
	"tom_alt": Color(0.85, 0.95, 1.1),
	"contorno": Color(0.93, 0.55, 0.10), "contorno_forca": 0.7,   # coroa dourada (encaixe em Lutador: ver relatório)
	"gancho_ar": "res://scripts/esp_tisne.gd",   # planar: segurar para cima na descida do pulo
	"especiais": [
		{"nome": "Rajada de Manchas", "descricao": "JORRO DE MANCHAS DE LONGE", "comando": "qcf", "botao": "P",
			"tipo": "tisne_rajada", "slot": "projetil", "altura": "medio", "dano": 25.0, "dano_fim": 35.0, "alcance": 300.0, "alcance_fraco": 165.0,
			"vel_forte": 330.0, "vel_fraco": 225.0, "atordoa": 0.36, "defesa": 0.24, "empurra": 45.0, "chip": 4.0, "hitstop": 0.05, "vel_anim": 1.2},
		{"nome": "Eclipse", "descricao": "EXPLODE PARA OS DOIS LADOS", "comando": "qcb", "botao": "K",
			"tipo": "tisne_eclipse", "altura": "medio", "dano": 125.0, "alcance": 84.0, "raio_fraco": 64.0, "raio_forte": 84.0,
			"atordoa": 0.6, "defesa": 0.38, "empurra": 230.0, "chip": 14.0, "hitstop": 0.16, "derruba": true, "parado": 0.16},
	],
	"golpes": {
		"jab": {"prep_max": 4}, "direto": {"prep_max": 10},
	},
}
