extends RefCounted
## THOR: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_thor.gd.
## Grappler: mais vida, anda devagar e bate forte, mas os golpes fortes demoram a sair (prep_max).
const DADOS := {
	"nome": "THOR",
	"titulo": "O Deus do Trovão",
	"sprites": "res://assets/thor/pixel/thor.json",
	"fx": "",
	"cor": Color(0.42, 0.72, 1.0),         # raio azul
	"cor_escura": Color(0.32, 0.1, 0.06),  # couro e barba
	"tom_alt": Color(0.86, 0.94, 1.1),
	"vida": 1050.0,
	"vel_andar": 0.85,
	"especiais": [
		# o martelo vai e volta: acerta uma vez, na ida ou na volta (pelas costas de quem pulou por cima)
		{"nome": "Mjolnir", "descricao": "O MARTELO VAI E VOLTA", "comando": "qcf", "botao": "P",
			"tipo": "thor_martelo", "slot": "projetil", "altura": "medio", "dano": 70.0,
			"vel_fraco": 210.0, "vel_forte": 270.0, "alcance_fraco": 120.0, "alcance_forte": 210.0, "vel_volta": 340.0,
			"atordoa": 0.58, "defesa": 0.26, "empurra": 160.0, "chip": 6.0, "hitstop": 0.12, "caixa": [-11, -11, 22, 22], "vel_anim": 0.83},
		# agarrão de comando: não se defende. Dá um passo à frente antes de pegar; se erra, volta devagar
		{"nome": "Queda do Trovão", "descricao": "AGARRA E CRAVA COM UM RAIO", "comando": "qcb", "comando_perto": "hcf", "sem_diagonal": true, "botao": "P",
			"tipo": "thor_queda", "altura": "agarrao", "dano": 170.0, "alcance": 72.0, "passo": 22.0, "parado": 0.45},
	],
	"golpes": {
		# o martelo é que acerta (osso "arma" = cabeça do martelo, sai do modelo 3D junto com os sprites)
		"direto": {"ossos": ["arma"], "raio": 0.11, "dano": 92.0, "prep_max": 16},
		"chute_alto": {"dano": 122.0, "prep_max": 18, "ossos": ["arma"], "raio": 0.11},   # Badalo: martelo de baixo para cima
		"rasteira": {"ossos": ["arma"], "raio": 0.11, "dano": 95.0},
		"soco_ar": {"ossos": ["arma"], "raio": 0.11, "vel": 1.0},
	},
}
