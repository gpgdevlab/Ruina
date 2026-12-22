extends RefCounted
## ROMA: dados de jogo. Lido por personagens.gd (tem de ser const).
## Pesada: bate ~15% mais forte, mas cada golpe demora mais a sair (prep_max) e a voltar (recup).
const DADOS := {
	"nome": "ROMA",
	"titulo": "Legião de Uma Só",
	"sprites": "res://assets/roma/pixel/roma.json",
	"fx": "",
	"cor": Color(0.2, 0.9, 0.82),
	"cor_escura": Color(0.34, 0.06, 0.1),
	"tom_alt": Color(0.85, 0.95, 1.1),
	"especiais": [
		{"nome": "Punho da Legião", "descricao": "SOCO BLINDADO QUE ARREMESSA", "comando": "qcf", "botao": "P",
		 "tipo": "roma_punho", "altura": "medio", "dano": 125.0, "dano_fraco": 95.0, "alcance": 120.0, "carga_fraco": 0.16, "carga_forte": 0.4,
		 "avanco_fraco": 16.0, "avanco_forte": 40.0, "atordoa": 0.6, "defesa": 0.4, "empurra": 330.0, "chip": 16.0, "hitstop": 0.2},
		{"nome": "Via de Pistões", "descricao": "COLUNAS SOBEM EM FILA", "comando": "qcb", "botao": "K",
		 "tipo": "roma_via", "altura": "medio", "dano": 92.0, "alcance": 235.0, "perto_fraco": 62.0, "perto_forte": 124.0,
		 "empurra": 130.0, "defesa": 0.36, "chip": 14.0, "hitstop": 0.14},
	],
	"golpes": {
		"jab": {"dano": 52.0, "prep_max": 8, "recup": 0.17, "empurra": 190.0},
		"direto": {"dano": 98.0, "prep_max": 17, "recup": 0.34, "empurra": 280.0, "atordoa": 0.46},
		"chute": {"ossos": ["hand_r", "hand_l"], "dano": 82.0, "prep_max": 14, "recup": 0.26, "empurra": 250.0},
		"chute_alto": {"ossos": ["hand_r", "hand_l"], "dano": 128.0, "prep_max": 20, "recup": 0.38, "empurra": 280.0},
		"soco_baixo": {"dano": 48.0, "prep_max": 7, "recup": 0.18},
		"rasteira": {"dano": 96.0, "prep_max": 15, "recup": 0.46},
		"soco_ar": {"dano": 78.0}, "chute_ar": {"dano": 100.0},
	},
}
