extends RefCounted
## CAMBARA: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais, planar e visual em scripts/esp_cambara.gd.
## Luta de leque de guerra: três pétalas leves fazem o golpe rápido, duas largas fazem o pesado. As mãos ficam na guarda e quase não batem.
const DADOS := {
	"nome": "CAMBARA",
	"titulo": "A que Plana",
	"sprites": "res://assets/cambara/pixel/cambara.json",
	"fx": "",
	"gancho_ar": "res://scripts/esp_cambara.gd",   # planar: segurar para cima na descida do pulo
	"cor": Color(1.0, 0.55, 0.44),         # o coral da pétala
	"cor_escura": Color(0.36, 0.10, 0.12),
	"tom_alt": Color(1.12, 1.0, 0.9),
	"vida": 950.0,
	"vel_andar": 1.04,
	"especiais": [
		# pétalas soltas vão por um lado da curva e voltam pelo outro: acertam na ida e na volta. Se ela apanhar, elas murcham e caem
		{"nome": "Pétalas que Voltam", "descricao": "VÃO EM CURVA E ACERTAM TAMBÉM NA VOLTA", "comando": "qcf", "botao": "P",
			"tipo": "cambara_petalas", "slot": "armadilha", "altura": "medio", "dano": 46.0, "alcance": 210.0, "longe_fraco": 118.0, "longe_forte": 196.0, "espera_uso": 1.5,
			"atordoa": 0.42, "defesa": 0.26, "empurra": 46.0, "chip": 5.0, "hitstop": 0.08, "vel_anim": 1.5, "anula": true},
		# fecha as cinco pétalas em volta do corpo. O que bater nela fechada não entra, e faz a flor abrir na hora, com mais força, para os dois lados
		{"nome": "Botão", "descricao": "FECHA, SEGURA UM GOLPE E ABRE CORTANDO EM VOLTA", "comando": "qcb", "botao": "P",
			"tipo": "cambara_botao", "altura": "medio", "dano": 78.0, "dano_segurou": 34.0, "fecha_fraco": 0.16, "fecha_forte": 0.52, "raio_fraco": 72.0, "raio_forte": 90.0, "espera_uso": 1.5,
			"atordoa": 0.55, "defesa": 0.32, "empurra": 190.0, "chip": 9.0, "hitstop": 0.15, "derruba": true},
	],
	# as duas têm modelo próprio (remodelagem/cambara_skins.py); aqui, a cor do brilho, o título e o nome dos especiais. O desenho da pétala solta muda em esp_cambara.gd
	"skins": {
		"noite": {"cor": Color(0.47, 0.94, 0.77), "titulo": "A que Abre no Escuro", "especiais": {"cambara_petalas": "Pontas Acesas", "cambara_botao": "Meia-noite"}},
		"chapa": {"cor": Color(1.0, 0.64, 0.30), "titulo": "A Soldada", "especiais": {"cambara_petalas": "Chapa Solta", "cambara_botao": "Rebite"}},
	},
	"golpes": {
		"jab": {"ossos": ["arma"], "dano": 38.0, "raio": 0.07},
		"soco_baixo": {"ossos": ["arma"], "dano": 36.0, "raio": 0.07},
		"direto": {"ossos": ["arma"], "dano": 82.0, "quadros": [5, 7], "raio": 0.11},
		"rasteira": {"ossos": ["arma"], "quadros": [4, 6], "raio": 0.09},
		"gancho": {"ossos": ["arma"], "quadros": [2, 4], "raio": 0.11},
		"chute_alto": {"ossos": ["arma", "arma_l"], "dano": 88.0, "quadros": [5, 8], "raio": 0.12},   # a roda: as cinco pétalas dão a volta
		"soco_ar": {"ossos": ["arma"], "dano": 62.0, "raio": 0.11},
	},
}
