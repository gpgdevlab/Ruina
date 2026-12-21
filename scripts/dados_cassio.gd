extends RefCounted
## CÁSSIO VERDAN: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "CASSIO",
	"titulo": "O Detetive de Fora",
	"sprites": "res://assets/cassio/pixel/cassio.json",
	"fx": "",
	"cor": Color(0.98, 0.36, 0.62),
	"cor_escura": Color(0.05, 0.18, 0.20),
	"tom_alt": Color(1.1, 0.95, 0.85),
	# quem fica atrás dele a luta inteira (só visual): scripts/parceiro_ollo.gd
	"parceiro": "res://scripts/parceiro_ollo.gd",
	"especiais": [
		# o tiro em si machuca pouco; o dano maior é a queda. Defendeu, não teleporta
		{"nome": "Fora do Lugar", "descricao": "TELEPORTA O RIVAL PARA O ALTO", "comando": "qcf", "botao": "P",
			"tipo": "cassio_tiro", "slot": "projetil", "altura": "medio", "dano": 26.0, "dano_queda": 74.0, "vel_fraco": 270.0, "vel_forte": 370.0,
			"prende": 2.0, "prende_pose": "teleporte", "atordoa": 0.4, "defesa": 0.26, "empurra": 90.0, "chip": 6.0, "hitstop": 0.09,
			"caixa": [-12, -9, 24, 24], "vel_anim": 1.3, "espera_uso": 1.6},
		{"nome": "Interrogatório", "descricao": "CINCO SOCOS E UM GANCHO QUE LEVANTA", "comando": "qcf", "botao": "K",
			"tipo": "cassio_inter", "altura": "medio", "danos": [15.0, 16.0, 18.0, 20.0, 46.0], "dano": 46.0, "atordoa": 0.46, "defesa": 0.26,
			"empurra": 8.0, "chip": 2.0, "hitstop": 0.05, "vel_anim": 1.3},
	],
	# boxe: os dois botões de chute também são socos; só a rasteira usa a perna
	"golpes": {
		"jab": {"vel": 2.0, "recup": 0.1, "dano": 43.0},
		"direto": {"vel": 1.333, "dano": 82.0, "recup": 0.22},
		"chute": {"ossos": ["hand_r", "hand_l"], "vel": 1.333, "dano": 70.0, "raio": 0.085},
		"chute_alto": {"ossos": ["hand_r", "hand_l"], "vel": 1.333, "dano": 108.0, "raio": 0.09},
		"soco_baixo": {"vel": 2.0, "dano": 38.0},
		"salto_alto": {"ossos": ["hand_r", "hand_l"]},
		"chute_ar": {"ossos": ["hand_r", "hand_l"]},
	},
}
