extends RefCounted
## VAELOR: dados de jogo. Lido por personagens.gd (tem de ser const).
const DADOS := {
	"nome": "VAELOR",
	"titulo": "O Herdeiro da Fenda",
	"sprites": "res://assets/vaelor/pixel/vaelor.json",
	"fx": "",
	"cor": Color(1.0, 0.32, 0.14),
	"cor_escura": Color(0.13, 0.10, 0.13),
	"tom_alt": Color(0.85, 0.95, 1.1),
	"aura": "vaelor_fumaca", "aura_osso": "head",     # fumaça que sai da cratera do elmo (Lutador._ready)
	"especiais": [
		# o corte sai da espada e atravessa parte da tela. Alto: não dá para agachar por baixo, só pular ou defender
		{"nome": "Corte de Energia", "descricao": "O CORTE VOA E SOME NO CAMINHO", "comando": "qcf", "botao": "P",
			"tipo": "vaelor_corte", "slot": "projetil", "altura": "medio", "dano": 92.0, "alcance": 210.0, "alcance_fraco": 120.0,
			"vel_fraco": 215.0, "vel_forte": 310.0, "atordoa": 0.42, "defesa": 0.28, "empurra": 150.0, "chip": 9.0, "hitstop": 0.12,
			"caixa": [-14, -24, 24, 52], "vel_anim": 1.15},
		# antiaéreo: sobe girando a espada. No vento ou na defesa cai devagar (punível)
		{"nome": "Ascensão Rubra", "descricao": "SOBE GIRANDO: DERRUBA QUEM PULA", "comando": "qcb", "sem_diagonal": true, "botao": "P",
			"tipo": "vaelor_ascensao", "altura": "medio", "dano": 112.0, "atordoa": 0.6, "defesa": 0.3, "empurra": 120.0,
			"chip": 12.0, "hitstop": 0.18, "derruba": true, "parado": 0.2},
	],
	# estilo agressivo: anda e bate depressa; o pulo é curto (pouca mobilidade no ar)
	# a espada é que corta: alcança bem mais que o punho, por isso volta mais devagar (só o jab e o chute frontal são do corpo)
	"golpes": {
		"jab": {"vel": 2.0, "recup": 0.11, "dano": 42.0, "empurra": 130.0},
		"direto": {"ossos": ["arma"], "raio": 0.07, "vel": 1.333, "recup": 0.27, "dano": 88.0, "empurra": 190.0},
		"chute": {"vel": 1.333, "recup": 0.15, "dano": 70.0, "empurra": 160.0},
		"chute_alto": {"ossos": ["arma"], "raio": 0.07, "vel": 1.333, "recup": 0.33, "dano": 106.0, "empurra": 200.0},
		"soco_baixo": {"ossos": ["arma"], "raio": 0.07, "vel": 1.333, "recup": 0.2, "dano": 40.0},
		"rasteira": {"ossos": ["arma"], "raio": 0.07, "vel": 1.333, "recup": 0.42},
		"soco_ar": {"ossos": ["arma"], "raio": 0.07},
	},
}
