extends RefCounted
## HEXAGOR: dados de jogo. Lido por personagens.gd (tem de ser const). Especiais e visual em scripts/esp_hexagor.gd.
## Gigante de armadura: anda um pouco mais devagar e alcança longe com a espada, mas os golpes fortes demoram a sair.
const DADOS := {
	"nome": "HEXAGOR",
	"titulo": "A União das Seis Feras",
	"sprites": "res://assets/hexagor/pixel/hexagor.json",
	"fx": "",
	"cor": Color(0.72, 0.47, 1.0),          # energia da espada
	"cor_escura": Color(0.16, 0.10, 0.24),
	"tom_alt": Color(0.9, 1.0, 1.08),
	"vel_andar": 0.86,
	"entrada": true,                        # toca a "intro" inteira antes do round
	"aura": "hexagor_montagem", "aura_osso": "spine_03",     # faíscas do encaixe das peças na entrada
	# som de cada peça encaixando: animação -> [quadro, som, volume]. "transforma" = abertura da partida (chegada_hexagor.gd)
	"sons_entrada": {"transforma": [[1, "ar_forte", -4.0], [9, "ar_fraco", -4.0], [20, "golpe_fraco_magia", -5.0], [27, "golpe_forte_metal", -2.0],
		[32, "golpe_forte_metal", -5.0], [35, "golpe_forte_metal", -5.0], [38, "golpe_forte_metal", -5.0], [42, "golpe_forte_metal", -2.0],
		[45, "golpe_fraco_magia", -5.0], [47, "especial", -4.0], [49, "chegada_impacto", -5.0], [50, "golpe_forte_cristal", -3.0]],
		"intro": [[4, "golpe_fraco_metal", -5.0], [6, "golpe_fraco_metal", -5.0], [8, "golpe_forte_metal", -6.0],
		[10, "golpe_forte_metal", -5.0], [12, "golpe_fraco_magia", -6.0], [18, "golpe_forte_magia", -3.0]]},
	# o que muda com a roupa: cor da energia (Skins.cor), título e nome do punho (Skins.titulo / Skins.nome_especial)
	"skins": {
		"furtivo": {"cor": Color(0.31, 0.91, 0.55)},
		"fossil": {"cor": Color(1.0, 0.69, 0.19), "titulo": "As Seis Feras Sem Carne", "especiais": {"hexagor_punho": "Punho Ossada"}},
		"enxame": {"cor": Color(1.0, 0.35, 0.33), "titulo": "O Enxame de Seis Cascos", "especiais": {"hexagor_punho": "Punho Lucano"}},
		"mare": {"cor": Color(0.44, 0.91, 0.97), "titulo": "As Seis Feras do Fundo", "especiais": {"hexagor_punho": "Punho Pinça"}},
		"hidra": {"cor": Color(1.0, 0.58, 0.16), "titulo": "A Fera de Seis Cabeças", "especiais": {"hexagor_punho": "Punho Dragão"}},
	},
	"especiais": [
		# o punho só volta quando termina o voo: errar de longe deixa ele aberto e sem um braço
		{"nome": "Punho Aurilo", "descricao": "O PUNHO VOA MORDENDO O QUE ACHAR", "comando": "qcf", "botao": "P",
			"tipo": "hexagor_punho", "slot": "projetil", "altura": "medio", "dano": 84.0,
			"vel_fraco": 270.0, "vel_forte": 340.0, "alcance_fraco": 110.0, "alcance_forte": 200.0,
			"atordoa": 0.45, "defesa": 0.28, "empurra": 170.0, "chip": 8.0, "hitstop": 0.13, "caixa": [-12, -10, 26, 20], "vel_anim": 1.25},
		# golpe final: lento e enorme. Dá para ver chegando: pular por cima ou bater antes
		{"nome": "Lâmina dos Seis", "descricao": "AS SEIS FERAS VIRAM UMA ESPADA SÓ", "comando": "qcb", "botao": "P",
			"tipo": "hexagor_lamina", "altura": "medio", "dano": 150.0, "dano_fraco": 118.0, "atordoa": 0.6, "defesa": 0.4,
			"empurra": 200.0, "chip": 18.0, "hitstop": 0.2, "derruba": true, "vel_fraco": 1.55, "vel_forte": 1.2},
	],
	# colosso: alcança mais longe que todo mundo e paga em tempo. Todo golpe demora mais para sair e para voltar que os do
	# elenco, então errar custa caro e quem entra na guarda dele leva vantagem ("vel" menor = animação mais lenta)
	"golpes": {
		"jab": {"ossos": ["hand_l"], "dano": 42.0, "vel": 1.0, "prep_max": 9, "recup": 0.24},
		"gancho": {"ossos": ["arma"], "raio": 0.12, "quadros": [1, 4], "prep_min": 8, "dano": 80.0},      # a ponta varre do chão até o céu
		"direto": {"ossos": ["arma"], "dano": 78.0, "vel": 0.9, "prep_max": 24, "ativo_max": 4, "recup": 0.52,
			"empurra": 140.0, "atordoa": 0.38},   # empurra pouco: quem defende fica perto e consegue revidar,
		"chute": {"ossos": ["foot_r"], "dano": 66.0, "vel": 1.0, "prep_max": 14, "recup": 0.32},                      # mordida do Abissal
		"chute_alto": {"ossos": ["foot_l"], "dano": 100.0, "vel": 1.0, "prep_max": 19, "recup": 0.42},   # Coice de Brasa
		"soco_baixo": {"ossos": ["hand_l"], "dano": 38.0, "vel": 1.0, "prep_max": 9, "recup": 0.24},
		"rasteira": {"ossos": ["foot_r"], "dano": 78.0, "vel": 1.0, "prep_max": 16, "recup": 0.5},
		"soco_ar": {"ossos": ["arma"], "dano": 58.0, "vel": 1.0, "prep_max": 18},
		"chute_ar": {"ossos": ["foot_l"], "vel": 1.0},
	},
}
