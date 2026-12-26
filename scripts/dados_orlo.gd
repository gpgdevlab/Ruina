extends RefCounted
## ORLO: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_orlo.gd.
## Luta curvado e perto: entra baixo, empurra e dá cabeçada. O que o rival joga nele, ele guarda e devolve depois.
const DADOS := {
	"nome": "ORLO",
	"titulo": "O Bruxo de Barro",
	"sprites": "res://assets/orlo/pixel/orlo.json",
	"fx": "",
	"cor": Color(0.74, 1.0, 0.34),          # a luz de dentro do pote
	"cor_escura": Color(0.30, 0.10, 0.10),  # barro queimado
	"tom_alt": Color(0.92, 1.0, 1.12),
	"vida": 1040.0,
	"vel_andar": 0.94,
	"especiais": [
		# joga um pote por cima. Quebrou no rival (ou no chão, perto dele): os cacos se remontam em volta dele, com ele dentro, e estouram
		{"nome": "Pote Fechado", "descricao": "O POTE QUEBRA E SE REMONTA COM O RIVAL DENTRO", "comando": "qcf", "botao": "P",
			"tipo": "orlo_pote", "altura": "medio", "dano": 34.0, "dano_estouro": 62.0, "prende": 0.95, "prende_pose": "pote", "espera_uso": 2.2,
			"vel_fraco": 142.0, "vel_forte": 292.0, "vy": 128.0, "gravidade": 760.0, "raio_estouro": 17.0, "caixa": [-8, -9, 16, 18],
			"atordoa": 0.5, "defesa": 0.3, "empurra": 60.0, "chip": 9.0, "hitstop": 0.1, "vel_anim": 1.25},
		# ergue um jarro do chão. Ele engole o próximo golpe ou projétil do rival e fica cheio; de novo (ou quando não aguenta mais), solta tudo
		{"nome": "Jarro Guardador", "descricao": "ENGOLE UM GOLPE DO RIVAL. DE NOVO: DEVOLVE", "comando": "qcb", "botao": "P",
			"tipo": "orlo_jarro", "slot": "armadilha", "altura": "medio", "dano": 50.0, "dano_solta": 46.0, "guarda_ate": 80.0, "perto": 46.0, "longe": 112.0,
			"fica": 4.6, "aguenta": 2.2, "espera_volta": 2.4, "atordoa": 0.5, "defesa": 0.28, "empurra": 120.0, "chip": 7.0, "hitstop": 0.12, "derruba": true},
	],
	# as duas têm modelo próprio (remodelagem/orlo_skins.py); aqui, a cor da luz, o título e o nome dos especiais
	"skins": {
		"chaleira": {"cor": Color(1.0, 0.62, 0.22), "titulo": "O Que Ferve", "especiais": {"orlo_pote": "Panela de Pressão", "orlo_jarro": "Caldeira"}},
		"queda": {"cor": Color(0.55, 0.9, 1.0), "titulo": "O Remendado", "especiais": {"orlo_pote": "Cacos Dela", "orlo_jarro": "O Que Sobrou"}},
	},
	"golpes": {
		"jab": {"ossos": ["hand_l"], "empurra": 135.0},
		"soco_baixo": {"ossos": ["hand_l"], "empurra": 135.0},
		"chute": {"empurra": 150.0},
		"direto": {"ossos": ["testa"], "raio": 0.17, "dano": 88.0, "quadros": [5, 7]},      # cabeçada: quem bate é o pote
		"gancho": {"ossos": ["hand_l", "hand_r"], "quadros": [2, 4]},
		"soco_ar": {"ossos": ["hand_l", "hand_r"], "dano": 68.0},
	},
}
