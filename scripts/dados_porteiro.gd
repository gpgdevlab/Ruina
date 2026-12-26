extends RefCounted
## O PORTEIRO CELESTE: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_porteiro.gd.
## Chefe secundário (ModoHistoria): dois arcos ficam na arena e o terceiro é o rosto dele. Quem ataca pela frente apanha pelas costas.
const DADOS := {
	"nome": "PORTEIRO",
	"titulo": "O Que Abre e Não Passa",
	"jogavel": false,                       # para liberar: true aqui e o id em Personagens.ORDEM
	"chefe_em": "olimpo",                   # o palco em que ele espera na história
	"vida": 980.0,
	"entrada": true,
	"sprites": "res://assets/porteiro/pixel/porteiro.json",
	"fx": "",
	"cor": Color(0.45, 0.78, 1.0),          # o céu dentro dos arcos
	"cor_escura": Color(0.10, 0.10, 0.26),
	"tom_alt": Color(1.1, 0.9, 0.95),
	"vel_andar": 0.86,
	"especiais": [
		# a chave entra num arco pequeno e sai por outro. Fraco: na frente do rival. Forte: pelas costas
		{"nome": "A Outra Porta", "descricao": "A CHAVE SAI POR OUTRO ARCO", "comando": "qcf", "botao": "P",
			"tipo": "porteiro_chave", "slot": "projetil", "altura": "medio", "dano": 98.0, "espera_uso": 2.8, "longe": 52.0,
			"caixa": [2, -90, 46, 42], "atordoa": 0.5, "defesa": 0.34, "empurra": 110.0, "chip": 12.0, "hitstop": 0.14},
		# dois arcos de pé: quem entra num sai no outro, e o que o rival joga ou bate num deles sai no outro contra ele
		{"nome": "Ida e Volta", "descricao": "O GOLPE VOLTA PARA O DONO", "comando": "qcb", "botao": "P",
			"tipo": "porteiro_arcos", "anim": "porteiro_arcos", "slot": "armadilha", "altura": "medio", "dano": 60.0, "espera_uso": 7.5, "dura": 4.8,
			"perto": 60.0, "atras": 62.0, "volta_tiro": 0.75, "volta_golpe": 0.6, "volta_vel": 250.0, "volta_vai": 190.0,
			"atordoa": 0.45, "defesa": 0.32, "empurra": 90.0, "chip": 8.0, "hitstop": 0.11},
	],
	"golpes": {
		"jab": {"ossos": ["arma"], "dano": 40.0, "raio": 0.12, "quadros": [2, 3]},
		"soco_baixo": {"ossos": ["arma"], "dano": 36.0, "raio": 0.12, "quadros": [2, 3]},
		"chute": {"ossos": ["foot_l"], "dano": 62.0, "quadros": [3, 4]},
		"chute_alto": {"ossos": ["foot_r"], "dano": 92.0, "quadros": [5, 7], "prep_max": 18},
		"direto": {"ossos": ["arma"], "dano": 92.0, "raio": 0.14, "quadros": [5, 7], "prep_max": 18},
		"rasteira": {"ossos": ["arma"], "dano": 76.0, "raio": 0.13, "quadros": [5, 7], "prep_max": 15},
		"gancho": {"ossos": ["arma"], "raio": 0.14, "quadros": [2, 4]},
		"soco_ar": {"ossos": ["arma"], "dano": 66.0, "raio": 0.13, "quadros": [3, 9]},
	},
}
