extends RefCounted
## LIMIAR: dados de jogo. Lido por personagens.gd (tem de ser const).
## Estilo pesado e solene: prepara mais, acerta mais forte e demora mais para voltar; anda devagar ("vel_andar").
const DADOS := {
	"nome": "LIMIAR",
	"titulo": "A Porta Dourada",
	"sprites": "res://assets/limiar/pixel/limiar.json",
	"fx": "",
	"cor": Color(1.0, 0.82, 0.36),
	"cor_escura": Color(0.06, 0.1, 0.24),
	"tom_alt": Color(0.85, 0.95, 1.1),
	"vel_andar": 0.72,   # fração da velocidade normal (lutador.gd, _neutro): os passos da tira foram feitos para esta
	"especiais": [
		# fraco: a porta abre na frente do adversário (colado, abre em cima dele); forte: pelas costas; os dois socos: por cima
		{"nome": "Golpe Distante", "descricao": "O PUNHO SAI POR OUTRA PORTA", "comando": "qcf", "botao": "P",
		 "tipo": "limiar_distante", "altura": "medio", "dano": 100.0, "atordoa": 0.55, "derruba": true, "empurra": 200.0, "chip": 12.0, "hitstop": 0.16,
		 "alcance_fraco": 215.0, "alcance": 300.0, "aviso_fraco": 0.34, "aviso": 0.42},
		# fraco: segue pouco e cai perto; forte: segue o adversário até longe. "trava" = s com a mira parada antes do raio
		{"nome": "Queda do Salto", "descricao": "TELEPORTE: A LUZ CAI DO CÉU", "comando": "qcb", "botao": "K",
		 "tipo": "limiar_queda", "altura": "medio", "dano": 115.0, "atordoa": 0.5, "empurra": 130.0, "chip": 16.0, "hitstop": 0.14, "derruba": true,
		 "alcance_fraco": 130.0, "alcance": 340.0, "mira_fraco": 0.2, "mira": 0.32, "trava": 0.34},
	],
	"golpes": {
		"jab": {"dano": 55.0, "recup": 0.2, "prep_max": 7, "empurra": 190.0},
		"direto": {"dano": 100.0, "atordoa": 0.5, "defesa": 0.28, "empurra": 270.0, "recup": 0.34, "prep_max": 18},
		"chute": {"dano": 80.0, "recup": 0.27, "prep_max": 12, "raio": 0.13},   # joelhada: a canela e a coxa batem
		"chute_alto": {"dano": 125.0, "atordoa": 0.55, "empurra": 300.0, "recup": 0.38, "prep_max": 21},
		"soco_baixo": {"dano": 48.0, "recup": 0.18, "prep_max": 7},
		"rasteira": {"dano": 95.0, "recup": 0.46, "prep_max": 15},
		"soco_ar": {"dano": 72.0},
		"chute_ar": {"dano": 100.0},
	},
}
