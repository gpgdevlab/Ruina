extends RefCounted
## O PEREGRINO IMÓVEL: dados de jogo. Lido por personagens.gd (tem de ser const). O passo aos saltos, a volta no tempo e os especiais em scripts/esp_peregrino.gd.
## Chefe secundário (ModoHistoria): nunca se vê ele se mexer. Cada golpe mostra a preparação parada; o perigo é olhar para o lado.
const DADOS := {
	"nome": "PEREGRINO",
	"titulo": "O Que Não Terminou o Passo",
	"jogavel": false,                       # para liberar: true aqui e o id em Personagens.ORDEM
	"chefe_em": "lago",                     # o palco em que ele espera na história
	"vida": 940.0,
	"entrada": true,
	"sprites": "res://assets/peregrino/pixel/peregrino.json",
	"fx": "",
	"cor": Color(0.72, 0.92, 1.0),          # a geada
	"cor_escura": Color(0.08, 0.10, 0.20),
	"tom_alt": Color(0.85, 0.95, 1.1),
	"vel_andar": 0.0,                       # quem anda é o nó Passo, aos saltos
	"passo": {"frente": 22.0, "tras": 17.0, "cada": 0.30},      # px por salto, s entre um e outro
	# a volta: uma vez por luta, quando a vida cai abaixo de "marca" (fração), ele volta "s" segundos: lugar e vida daquela hora, até "ganha" da vida cheia
	"volta": {"marca": 0.32, "s": 6.0, "ganha": 0.22},
	"especiais": [
		# vira a ampulheta e some. A silhueta de neve mostra onde ele vai estar; quando ela enche, ele está lá e o golpe já saiu
		{"nome": "Passo Adiante", "descricao": "SOME E CHEGA BATENDO", "comando": "qcf", "botao": "P",
			"tipo": "peregrino_passo", "altura": "medio", "dano": 104.0, "espera_uso": 3.4, "aviso_fraco": 0.46, "aviso_forte": 0.56, "longe": 60.0,
			"atordoa": 0.5, "defesa": 0.34, "empurra": 150.0, "chip": 12.0, "hitstop": 0.15},
		# as pegadas dos passos que ele nunca deu, uma a uma, até o rival
		{"nome": "Passos Que Faltam", "descricao": "PEGADAS ANDAM SOZINHAS", "comando": "qcb", "botao": "P",
			"tipo": "peregrino_passos", "anim": "peregrino_passos", "slot": "projetil", "altura": "medio", "dano": 72.0, "espera_uso": 2.8,
			"pulo": 19.0, "cada_fraco": 0.095, "cada_forte": 0.09, "alcance_fraco": 150.0, "alcance_forte": 290.0,
			"caixa": [-11, -18, 22, 18], "atordoa": 0.5, "defesa": 0.32, "empurra": 110.0, "chip": 8.0, "hitstop": 0.11},
	],
	"golpes": {
		"jab": {"ossos": ["arma"], "dano": 40.0, "raio": 0.11, "quadros": [2, 3]},
		"soco_baixo": {"ossos": ["arma"], "dano": 36.0, "raio": 0.11, "quadros": [2, 3]},
		"chute": {"ossos": ["foot_l"], "dano": 62.0, "quadros": [3, 5]},
		"chute_alto": {"ossos": ["foot_r"], "dano": 92.0, "quadros": [5, 7], "prep_max": 18},
		"direto": {"ossos": ["arma"], "dano": 90.0, "raio": 0.13, "quadros": [5, 7], "prep_max": 17},
		"rasteira": {"ossos": ["arma"], "dano": 76.0, "raio": 0.12, "quadros": [4, 6], "prep_max": 14},
		"gancho": {"ossos": ["arma"], "raio": 0.13, "quadros": [3, 5]},
		"soco_ar": {"ossos": ["arma"], "dano": 66.0, "raio": 0.13, "quadros": [3, 9]},
	},
}
