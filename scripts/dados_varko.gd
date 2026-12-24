extends RefCounted
## VARKO: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "VARKO",
	"titulo": "O Lobo de Sucata",
	"sprites": "res://assets/varko/pixel/varko.json",
	"fx": "",
	"cor": Color(1.0, 0.42, 0.16),
	"cor_escura": Color(0.16, 0.18, 0.09),
	"tom_alt": Color(0.85, 0.95, 1.1),
	"especiais": [
		# soco fraco morde perto, soco forte morde longe. A mordida é um golpe só; antes dela a boca abre (aviso)
		{"nome": "Bocarra de Sucata", "descricao": "FERA DE SUCATA MORDE À FRENTE",
			"comando": "qcf", "botao": "P", "tipo": "varko_bocarra", "altura": "medio",
			"dano": 110.0, "atordoa": 0.6, "defesa": 0.28, "empurra": 130.0, "derruba": true, "hitstop": 0.2, "chip": 14.0, "alcance": 150.0,
			"dist_fraco": 14.0, "dist_forte": 44.0},
		# cinco golpes; só continua enquanto acertar. Defendido ou no vento: volta à forma humana devagar (punível)
		{"nome": "Matilha de Um", "descricao": "VIRA FERA: CINCO GOLPES",
			"comando": "qcb", "botao": "K", "tipo": "varko_matilha", "altura": "medio",
			"dano": 130.0, "danos": [24.0, 20.0, 30.0, 18.0, 38.0], "chip": 8.0, "alcance": 190.0,
			"dist_fraco": 60.0, "dist_forte": 85.0},
	],
	# cada skin é outro animal: troca só os textos (Skins.titulo / Skins.nome_especial); golpe e dano são os de cima
	"skins": {
		"futurista": {"titulo": "O Rinoceronte de Sucata", "especiais": {"varko_matilha": "Manada de Um"}},
		"propria": {"titulo": "O Crocodilo de Sucata", "especiais": {"varko_matilha": "Bando de Um"}},
	},
	# estilo rápido: sai e volta antes dos outros, com um pouco menos de dano
	"golpes": {
		"jab": {"vel": 2.0, "recup": 0.11, "dano": 42.0, "empurra": 150.0},
		"direto": {"vel": 1.333, "recup": 0.2, "dano": 72.0, "empurra": 190.0},
		"chute": {"ossos": ["hand_l"], "vel": 1.333, "recup": 0.16, "dano": 64.0, "empurra": 170.0, "pega_agachado": true},   # é um soco: alcança quem agacha, como os outros
		"chute_alto": {"ossos": ["hand_r", "hand_l"], "vel": 1.333, "recup": 0.24, "dano": 98.0},
		"soco_baixo": {"vel": 2.0, "recup": 0.11, "dano": 38.0},
		"rasteira": {"vel": 1.333, "recup": 0.32, "dano": 78.0},
	},
}
