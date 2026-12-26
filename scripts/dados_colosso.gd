extends RefCounted
## COLOSSO DE FERRO: dados de jogo. Lido por personagens.gd (tem de ser const). Placas e especiais em scripts/esp_colosso.gd.
## Chefe secundário (ModoHistoria): lento e quase impossível de parar enquanto está inteiro; cada placa que cai o deixa mais rápido e mais frágil.
const DADOS := {
	"nome": "COLOSSO",
	"titulo": "O Que Ainda Espera Ordem",
	"jogavel": false,                       # para liberar: true aqui e o id em Personagens.ORDEM
	"chefe_em": "hangar",                   # o palco em que ele espera na história
	"vida": 1080.0,
	"sobe_rival": 1.1,
	"entrada": true,                        # começa desligado e acende antes do round
	"sprites": "res://assets/colosso/pixel/colosso.json",
	"fx": "",
	"cor": Color(1.0, 0.72, 0.30),          # a lanterna
	"cor_escura": Color(0.16, 0.12, 0.08),
	"tom_alt": Color(1.1, 0.95, 0.85),
	"vel_andar": 0.6,
	# o que cada etapa muda (0 = inteiro). resiste: 2 = golpe fraco não o para; 1 = só enquanto ele prepara um golpe; 0 = para sempre.
	# pele: quanto do dano entra; andar e golpe: velocidade. A placa cai quando a vida passa de cada marca (fração do total)
	"etapas": [
		{"resiste": 2, "pele": 0.88, "andar": 0.6, "golpe": 1.0},
		{"resiste": 1, "pele": 1.0, "andar": 0.85, "golpe": 1.1},
		{"resiste": 0, "pele": 1.15, "andar": 1.12, "golpe": 1.22},
	],
	"placa_cai": [0.68, 0.36],
	"especiais": [
		# três tiros da frota, um depois do outro. Fraco: caminham para a frente dele. Forte: cada um cai onde o rival está na hora da mira
		{"nome": "Fogo de Cobertura", "descricao": "CHAMA TRÊS TIROS DA FROTA", "comando": "qcf", "botao": "P",
			"tipo": "colosso_fogo", "slot": "projetil", "altura": "medio", "dano": 52.0, "mira": 0.62, "entre": 0.36, "perto": 74.0, "passo": 48.0,
			"caixa": [-12, -70, 24, 70], "espera_uso": 3.2, "atordoa": 0.45, "defesa": 0.3, "empurra": 90.0, "chip": 8.0, "hitstop": 0.09},
		# o chão ferroso devolve o que caiu: a sucata vem por trás do rival. Se uma placa chegar, ela volta para o lugar (uma vez por round)
		{"nome": "Recolher Placas", "descricao": "A SUCATA VEM PELAS COSTAS", "comando": "qcb", "botao": "P",
			"tipo": "colosso_placas", "anim": "colosso_placas", "slot": "armadilha", "altura": "medio", "dano": 66.0, "espera_uso": 4.4, "atras": 78.0, "vel": 250.0,
			"caixa": [-15, -12, 30, 24], "atordoa": 0.5, "defesa": 0.3, "empurra": 40.0, "chip": 8.0, "hitstop": 0.1},
	],
	"golpes": {
		"jab": {"ossos": ["hand_l"], "dano": 42.0},
		"soco_baixo": {"ossos": ["hand_l"], "dano": 38.0},
		"chute": {"ossos": ["foot_l"], "dano": 70.0},
		"direto": {"ossos": ["arma"], "dano": 94.0, "raio": 0.13, "quadros": [6, 8], "prep_max": 18, "so_em_pe": false},
		"chute_alto": {"ossos": ["hand_l", "hand_r"], "dano": 100.0, "raio": 0.14, "quadros": [6, 9], "prep_max": 20},
		"rasteira": {"ossos": ["arma"], "dano": 78.0, "raio": 0.12, "quadros": [4, 6], "prep_max": 15},
		"gancho": {"ossos": ["arma"], "raio": 0.13, "quadros": [3, 5]},
		"soco_ar": {"ossos": ["arma"], "dano": 68.0, "raio": 0.13},
	},
}
