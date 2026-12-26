extends RefCounted
## TILDE: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_tilde.gd.
## Ela não corre atrás: pinta onde o rival vai estar. Sozinhos os golpes tiram pouco; o que mata é a tinta que já ficou para trás.
const DADOS := {
	"nome": "TILDE",
	"titulo": "A Calígrafa",
	"sprites": "res://assets/tilde/pixel/tilde.json",
	"fx": "",
	"cor": Color(0.60, 0.66, 1.0),          # o brilho molhado da tinta
	"cor_escura": Color(0.08, 0.08, 0.22),  # a tinta
	"tom_alt": Color(0.94, 1.04, 1.12),
	"vida": 960.0,
	"vel_andar": 0.98,
	"especiais": [
		# a pincelada fica no ar e não faz nada. Um fio claro corre por ela: quando chega à ponta, ela corta quem estiver encostado
		{"nome": "Traço", "descricao": "A PINCELADA FICA NO AR E SÓ DEPOIS CORTA", "comando": "qcf", "botao": "P",
			"tipo": "tilde_traco", "slot": "armadilha", "altura": "medio", "dano": 84.0, "seca_fraco": 0.74, "seca_forte": 1.12, "espera_uso": 1.7,
			"atordoa": 0.55, "defesa": 0.34, "empurra": 80.0, "chip": 9.0, "hitstop": 0.13, "derruba": true, "vel_anim": 1.6, "anula": false},
		# marca o rival. A marca aprende o último golpe que ela acertou nele e, quando seca, dá esse golpe de novo
		{"nome": "Assinatura", "descricao": "MARCA O RIVAL. A MARCA REPETE SEU ÚLTIMO GOLPE", "comando": "qcb", "botao": "P",
			"tipo": "tilde_marca", "altura": "medio", "dano": 30.0, "fica": 2.1, "repete": 0.95, "repete_ate": 90.0, "repete_min": 40.0, "passo": 46.0, "espera_uso": 1.5, "espera_volta": 3.2,
			"atordoa": 0.42, "defesa": 0.26, "empurra": 40.0, "chip": 4.0, "hitstop": 0.09, "vel_anim": 1.45},
	],
	# as duas têm modelo próprio (remodelagem/tilde_skins.py); aqui, a cor do brilho da tinta, o título e o nome dos especiais
	"skins": {
		"neon": {"cor": Color(1.0, 0.42, 0.7), "titulo": "A Que Acende", "especiais": {"tilde_traco": "Tubo Quente", "tilde_marca": "Curto-Circuito"}},
		"jovem": {"cor": Color(1.0, 0.8, 0.46), "titulo": "A Aprendiz", "especiais": {"tilde_traco": "Rascunho", "tilde_marca": "Lição Repetida"}},
	},
	"golpes": {
		"jab": {"ossos": ["hand_l"], "dano": 40.0},
		"soco_baixo": {"ossos": ["hand_r"], "dano": 38.0},
		"direto": {"ossos": ["hand_r"], "dano": 80.0, "quadros": [5, 7]},
		"gancho": {"ossos": ["hand_r"], "quadros": [2, 4]},
		"soco_ar": {"ossos": ["hand_r"], "dano": 62.0},
	},
}
