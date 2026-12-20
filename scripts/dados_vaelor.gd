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
		# vai pelo alto e volta por baixo: acerta nos dois caminhos. Ele fica de mãos vazias até ela voltar
		{"nome": "Lâmina Arremessada", "descricao": "VAI E VOLTA: ACERTA DUAS VEZES", "comando": "qcf", "botao": "P",
			"tipo": "vaelor_lamina", "altura": "medio", "dano": 66.0, "dano_volta": 54.0, "alcance": 205.0, "alcance_fraco": 115.0,
			"t_ida": 0.46, "t_ida_fraco": 0.34, "atordoa": 0.42, "defesa": 0.28, "empurra": 110.0, "chip": 7.0, "hitstop": 0.1, "vel_anim": 1.0},
		# antiaéreo: sobe girando a lâmina. No vento ou na defesa cai devagar (punível)
		{"nome": "Ascensão Rubra", "descricao": "SOBE GIRANDO: DERRUBA QUEM PULA", "comando": "qcb", "botao": "P",
			"tipo": "vaelor_ascensao", "altura": "medio", "dano": 112.0, "atordoa": 0.6, "defesa": 0.3, "empurra": 120.0,
			"chip": 12.0, "hitstop": 0.18, "derruba": true, "parado": 0.2},
	],
	# estilo agressivo: anda e bate depressa; o pulo é curto (pouca mobilidade no ar)
	"golpes": {
		"jab": {"vel": 1.65, "recup": 0.11, "dano": 42.0, "empurra": 130.0},
		"direto": {"vel": 1.5, "recup": 0.2, "dano": 88.0, "empurra": 190.0},
		"chute": {"vel": 1.55, "recup": 0.15, "dano": 70.0, "empurra": 160.0},
		"chute_alto": {"vel": 1.4, "recup": 0.27, "dano": 106.0, "empurra": 200.0},
		"soco_baixo": {"vel": 1.6, "recup": 0.12, "dano": 40.0},
		"rasteira": {"vel": 1.4, "recup": 0.36},
	},
}
