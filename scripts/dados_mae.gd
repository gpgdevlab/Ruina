extends RefCounted
## A MÃE DAS MIL FACES: dados de jogo. Lido por personagens.gd (tem de ser const). Máscaras e especiais em scripts/esp_mae.gd.
## Chefe secundário (ModoHistoria): o estilo de luta dela é o da máscara que está no rosto, e ela troca no meio da luta.
const DADOS := {
	"nome": "MÃE",
	"arquivo": "mae",                       # o nome tem acento, os arquivos não
	"titulo": "Quem Guarda Todo Mundo",
	"jogavel": false,                       # para liberar: true aqui e o id em Personagens.ORDEM
	"chefe_em": "bosque",                   # o palco em que ela espera na história
	"vida": 1040.0,
	"entrada": true,                        # começa fechada feito flor e abre as máscaras
	"sprites": "res://assets/mae/pixel/mae.json",
	"fx": "",
	"cor": Color(1.0, 0.84, 0.43),          # a seiva acesa
	"cor_escura": Color(0.08, 0.18, 0.14),
	"tom_alt": Color(1.06, 0.94, 0.86),
	"vel_andar": 0.95,
	# cada máscara: a folha, o estilo e os golpes de quem ela já engoliu ("de": de quem vêm os tempos dos golpes).
	# abre: o golpe com que a flor se abre. osso: onde bate; quadros: quando; px: quanto anda; pulo: velocidade para cima
	"faces": [
		{"folha": "", "estilo": "karate", "de": "SAEL", "cor": Color(0.98, 0.92, 0.80),
			"golpes": {"jab": {"dano": 38.0, "empurra": 190.0, "recup": 0.13}, "direto": {"dano": 78.0, "empurra": 280.0, "recup": 0.24}, "chute": {"dano": 66.0, "empurra": 300.0, "recup": 0.17}, "chute_alto": {"dano": 94.0, "recup": 0.3}, "soco_baixo": {"dano": 34.0}},
			"abre": {"ossos": ["hand_l", "hand_r"], "raio": 13.0, "quadros": [4, 6], "px": 62.0, "g": {"dano": 104.0, "empurra": 330.0, "derruba": true}}},
		{"folha": "vermelha", "estilo": "capoeira", "de": "CALYX", "cor": Color(0.96, 0.62, 0.46),
			"golpes": {},
			"abre": {"ossos": ["foot_l", "foot_r"], "raio": 15.0, "quadros": [5, 7], "px": 40.0, "g": {"dano": 96.0, "empurra": 160.0, "derruba": true}}},
		{"folha": "verde", "estilo": "muay_thai", "de": "LIMIAR", "cor": Color(0.70, 0.90, 0.66),
			"golpes": {"jab": {"dano": 46.0, "recup": 0.2}, "direto": {"dano": 86.0, "recup": 0.32}, "chute": {"dano": 72.0, "recup": 0.26, "raio": 0.13}, "chute_alto": {"dano": 106.0, "recup": 0.38}, "soco_baixo": {"dano": 42.0}, "rasteira": {"dano": 84.0, "recup": 0.44}},
			"abre": {"ossos": ["calf_l", "calf_r"], "raio": 17.0, "quadros": [4, 8], "px": 0.0, "pulo": 235.0, "vai": 175.0, "g": {"dano": 98.0, "empurra": 220.0, "derruba": true, "defesa": 0.42}}},
	],
	"especiais": [
		# as raízes fecham por cima da cabeça e a flor abre com outro rosto, já batendo. Fechada, golpe fraco não a para
		{"nome": "Troca de Rosto", "descricao": "MUDA DE ESTILO E JÁ ABRE BATENDO", "comando": "qcf", "botao": "P",
			"tipo": "mae_troca", "anim": "mae_fecha", "altura": "medio", "dano": 98.0, "espera_uso": 3.8, "atordoa": 0.5, "defesa": 0.34,
			"empurra": 220.0, "chip": 10.0, "hitstop": 0.14},
		# crava os seis braços no chão e eles saem do outro lado. Fraco: um, onde o rival está. Forte: três em fila, andando até ele
		{"nome": "Mil Raízes", "descricao": "MÁSCARAS BROTAM DO CHÃO", "comando": "qcb", "botao": "P",
			"tipo": "mae_raizes", "slot": "projetil", "altura": "medio", "dano": 52.0, "dano_um": 88.0, "espera_uso": 3.6, "aviso": 0.42, "entre": 0.17,
			"caixa": [-12, -60, 30, 60], "atordoa": 0.5, "defesa": 0.32, "empurra": 110.0, "chip": 8.0, "hitstop": 0.11},
	],
	"golpes": {},
}
