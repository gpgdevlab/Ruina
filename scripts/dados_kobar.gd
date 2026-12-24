extends RefCounted
## KOBAR: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_kobar.gd.
## Ágil: anda e arranca depressa, fura de longe e sai, mas cada golpe tira pouco e ele aguenta menos. O direto e o chute alto é que pesam.
const DADOS := {
	"nome": "KOBAR",
	"titulo": "O Que Dobra o Caminho",
	"sprites": "res://assets/kobar/pixel/kobar.json",
	"fx": "",
	"cor": Color(0.46, 0.94, 0.83),         # o vinco aberto no espaço
	"cor_escura": Color(0.09, 0.1, 0.2),    # traje
	"tom_alt": Color(0.86, 0.94, 1.1),
	"vida": 940.0,
	"vel_andar": 1.14,
	# cada roupa tem modelo próprio (remodelagem/kobar_skins.py); aqui, a cor do vinco, o título e o nome dos especiais
	"skins": {
		"futurista": {"cor": Color(0.38, 0.96, 0.59), "titulo": "O Que Encurta a Rota", "especiais": {"kobar_lanca": "Lança-Farol", "kobar_dobra": "Dobra de Rota"}},
		"pescador": {"titulo": "O Que Puxa a Maré", "especiais": {"kobar_lanca": "Arpão-Âncora", "kobar_dobra": "Puxão de Maré"}},
		"manto": {"titulo": "O Que Une os Reinos", "especiais": {"kobar_lanca": "Lança do Trono", "kobar_dobra": "Dobra do Reino"}},
		"gelo": {"cor": Color(0.62, 0.9, 1.0), "titulo": "O Que Abre a Neve", "especiais": {"kobar_lanca": "Estaca de Gelo", "kobar_dobra": "Dobra Branca"}},
	},
	"especiais": [
		# primeira vez: arremessa, e a lança fica cravada. Segunda vez: ele sai da dobra onde ela está, já arrancando
		{"nome": "Lança-Âncora", "descricao": "CRAVA A LANÇA. DE NOVO: SURGE NELA", "comando": "qcf", "botao": "P",
			"tipo": "kobar_lanca", "slot": "lanca", "altura": "medio", "dano": 55.0, "dano_chega": 85.0, "alcance": 250.0,
			"vel_fraco": 200.0, "vel_forte": 370.0, "fica": 5.0,
			"atordoa": 0.55, "defesa": 0.26, "empurra": 60.0, "chip": 6.0, "hitstop": 0.1, "vel_anim": 1.15},
		# o rival no chão é puxado até a ponta. Pular na hora em que ele crava o cabo escapa; defender a estocada também
		{"nome": "Dobra", "descricao": "PUXA O CHÃO ATÉ A PONTA DA LANÇA", "comando": "qcb", "botao": "P",
			"tipo": "kobar_dobra", "altura": "medio", "dano": 105.0, "alcance": 215.0, "alcance_fraco": 140.0,
			"atordoa": 0.6, "defesa": 0.3, "empurra": 210.0, "chip": 10.0, "hitstop": 0.15, "derruba": true},
	],
	"golpes": {
		# a ponta da lança é que acerta (osso "arma", sai do modelo 3D junto com os sprites)
		"jab": {"ossos": ["arma"], "dano": 36.0},
		"direto": {"ossos": ["arma"], "dano": 74.0},
		"chute_alto": {"dano": 104.0},
		"soco_baixo": {"ossos": ["arma"], "dano": 34.0},
		"rasteira": {"ossos": ["arma"], "dano": 66.0},
		"soco_ar": {"ossos": ["arma"]},
	},
	# enquanto a lança está cravada (scripts/arma_solta.gd): punho alcança menos, tira um pouco menos e recolhe mais depressa
	"golpes_sem": {
		"jab": {"dano": 32.0, "recup": 0.1},
		"direto": {"dano": 70.0, "recup": 0.22},
		"chute_alto": {"dano": 104.0},
		"soco_baixo": {"ossos": ["hand_r"], "dano": 32.0, "recup": 0.11},
		"rasteira": {"dano": 66.0},
		"soco_ar": {"ossos": ["hand_r"], "quadros": [3, 4]},
	},
}
