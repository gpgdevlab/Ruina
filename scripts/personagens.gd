extends RefCounted
class_name Personagens
## Dados de cada personagem jogável. Para adicionar um novo, basta uma entrada aqui, uma folha de sprites pixel
## no formato do contrato (assets/<id>/pixel/<id>.json + páginas <id>_N.png), o FX próprio do especial
## (assets/<id>/pixel/fx_<id>.json + fx_<id>_N.png) e os retratos (assets/retratos/<id>_24/32/64/96.png).
## Se a folha ainda não existir, o jogo usa a de outro personagem tingida com a cor dele (e avisa no log);
## se o FX não existir, o FX desenha substitutos por código; se o retrato não existir, a HUD recorta um do sprite.
##
## ESPECIAL (meia-lua para frente + soco). Todas as chaves são opcionais, menos "tipo":
##   comuns: nome, tipo, dano (pontos de 1000), altura ("alto"|"medio"|"baixo"), atordoa (s), defesa (s),
##     empurra (px/s), chip (dano na defesa), hitstop (s), derruba (bool), vel_anim (velocidade da animação, 1.2),
##     descricao (linha curta na tela de escolha),
##     osso_lancar ("auto" = a mão mais à frente no quadro "lancar"; ou "hand_l", "hand_r", "spine_03", "head"...),
##     saida ([dx, dy] px somados ao ponto do osso; dx para a frente, dy para baixo), y (se existir, altura fixa do
##     projétil em px, negativa para cima, em vez da altura do osso),
##     fx_lancar (nome do FX), fx_lancar_em ("mao"|"chao"|"saida"|"corpo"), fx_lancar_quando ("lancar"|"inicio"),
##     fx_lancar_segue (bool: o FX acompanha o osso enquanto o especial durar),
##     fx_voo (FX do projétil, ancorado na posição dele), fx_fim (FX ao acertar/sumir),
##     caixa ([x, y, w, h] px relativa à posição do projétil, olhando para a direita), anula (bool, padrão true:
##     some ao bater noutro projétil), alcance (px até sumir), duracao (s até sumir), so_em_pe (bool: não acerta
##     quem está agachado).
##   por tipo:
##     reto      vel. Posição = centro do projétil.
##     rasteiro  vel. Posição = ponto do chão (y = 0).
##     arco      vel (px/s para a frente), vy (px/s para cima no lançamento), gravidade (px/s²), raio_estouro (px:
##               área que acerta quando estoura no chão), giro (bool: gira o visual na direção do voo).
##     onda      vel, alcance, cresce (fração inicial da caixa, cresce até 1.0), escala_visual ([ini, fim]).
##     nuvem     vel, alcance/duracao, y (altura da cabeça, ~-92), so_em_pe (padrão true), altura "alto".
##     investida distancia (px que o lutador avança), janela (s de animação do avanço; ou evento "fim_investida"),
##               raio (m, punho), raio_corpo (m, tronco), fx_rastro (FX em loop preso atrás dele),
##               fx_rastro_pos ([dx, dy] px; dx negativo = atrás), osso (osso que bate; padrão "auto").
##     pilar     dist (px à frente de quem lança), atraso (s até surgir), duracao (s ativo), caixa (origem no chão),
##               segura_visual (bool, padrão true: fx_voo sem loop fica no último quadro).
##     quique    vel, vy (px/s inicial, negativo = para cima), gravidade, quique (px/s para cima a cada quique),
##               raio (px do centro ao chão), quiques (máximo de quiques), alcance.
##     teleporte atras (px atrás do oponente), fx_surge, fx_rastro (fiapos no caminho), ossos (candidatos que
##               golpeiam depois de reaparecer). Eventos da animação: "lancar" (some) e "reaparece".
##     fisga     vel, alcance, puxar_ate (px: distância final entre os dois depois do puxão), corrente (bool),
##               fx_corrente (FX de um elo, ladrilhado entre o lançador e o arpão; sem ele, elos de pixel),
##               corrente_de (px atrás da posição do arpão onde a corrente começa: o fx_voo já traz um trecho),
##               cor_corrente ([Color, Color]), vel_volta (px/s do arpão voltando).
##   fora do especial: "fx_vitoria" (no nível do personagem) toca no chão sob ele quando comemora.

## ---------------------------------------------------------------- DOIS ESPECIAIS POR LUTADOR (18/12)
## Desenho decidido em docs/especiais_reimaginados.txt. Cada lutador tem "especiais": [primeiro, segundo].
##   comando: "qcf" ↓↘→, "qcb" ↓↙←, "dd" ↓↓, "dp" →↓↘, "hcf" ←↙↓↘→; botao: "P" (soco) ou "K" (chute).
##   Soco/chute fraco ou forte = "forca" (algumas variam a distância ou a velocidade); os dois socos juntos = "ambos".
##   tipo: qual comportamento (scripts/especiais.gd para os do corpo, scripts/objeto_especial.gd para os que ficam
##   no mundo). saida_s = segundos até o golpe sair (acerta a velocidade da animação "anim"). Os demais números
##   são de cada tipo e estão comentados nos dois arquivos. Os que ficam na tela: "slot" "projetil" (um por lado)
##   ou "armadilha" (um por vez; o novo substitui o velho).
const ESP_YSOLDE := [
	{"nome": "Grade do Juramento", "descricao": "BARREIRA DE RUNAS", "comando": "qcb", "botao": "P",
	 "tipo": "grade", "slot": "armadilha", "altura": "medio", "dano": 80.0, "derruba_no_ar": true,
	 "dist_fraco": 70.0, "dist_forte": 118.0, "duracao": 1.2, "saida_s": 0.35, "anula": false, "defesa": 0.24},
	{"nome": "Selo do Portão", "descricao": "PROJÉTIL DE RUNAS", "comando": "qcf", "botao": "P",
	 "tipo": "selo", "slot": "projetil", "altura": "medio", "dano": 70.0, "vel_fraco": 150.0, "vel_forte": 255.0,
	 # nasce à frente da mão da frente (hand_l no quadro "lancar") e desce até a altura do peito (y_voo)
	 "caixa": [-15, -15, 30, 30], "osso_lancar": "hand_l", "saida": [22, 0], "y_voo": -76.0, "saida_s": 0.42, "recup_extra": 0.15, "defesa": 0.28},
]
const ESP_MORROWEN := [
	{"nome": "Semente de Costura", "descricao": "ARMADILHA NO CHÃO", "comando": "dd", "botao": "P",
	 "tipo": "semente", "slot": "armadilha", "altura": "baixo", "dano": 60.0, "prende": 0.6, "prende_pose": "raiz",
	 "dist_fraco": 48.0, "dist_ambos": 88.0, "dist_forte": 128.0, "espera": 3.0, "puxa": 30.0, "raio_brota": 28.0,
	 "saida_s": 0.32, "planta_s": 0.28, "recup_extra": 0.15, "anula": false},
	{"nome": "Muralha de Raízes", "descricao": "ANTIAÉREO", "comando": "dp", "botao": "P",
	 "tipo": "muralha", "altura": "medio", "dano": 90.0, "dano_chao": 40.0, "prende": 0.4,
	 "saida_s": 0.14, "recup_extra": 0.05, "recup_falha": 0.22, "anula": false},
]
const ESP_CALYX := [
	{"nome": "Amostra Viva", "descricao": "AGULHA QUE ENCHE FRASCOS", "comando": "qcf", "botao": "P",
	 "tipo": "agulha", "slot": "projetil", "altura": "medio", "dano": 55.0, "vel": 520.0, "y": -76.0,
	 "caixa": [-16, -4, 36, 8], "osso_lancar": "hand_r", "saida": [6, 0], "saida_s": 0.3, "anim": "jab", "recup_extra": 0.2, "defesa": 0.26,
	 "fx_lancar": "", "fx_lancar_em": "mao",
	 # com 3 frascos cheios o mesmo comando solta o Catalisador
	 "catalisador": {"nome": "Catalisador", "tipo": "catalisador", "slot": "projetil", "altura": "medio",
		"dano": 54.0, "acertos": 3, "vel": 190.0, "caixa": [-6, -8, 12, 15], "osso_lancar": "hand_r",
		"saida_s": 0.55, "fx_lancar": "", "fx_lancar_em": "mao"}},
	{"nome": "Espelho do Braço", "descricao": "CONTRA-ATAQUE DE VIDRO", "comando": "qcb", "botao": "K",
	 "tipo": "espelho", "altura": "medio", "dano": 100.0, "janela": 0.5, "parado": 0.4, "saida_s": 0.08},
]
const ESP_GRAEL := [
	{"nome": "Badalada do Silêncio", "descricao": "CÚPULA QUE CALA", "comando": "dp", "botao": "P",
	 "tipo": "cupula", "altura": "medio", "dano": 70.0, "raio": 76.0, "duracao": 0.5, "sem_especial": 0.8,
	 "sem_especial_dono": 1.0, "empurra": 260.0, "atordoa": 0.82, "saida_s": 0.1, "recup_extra": 0.3},
	{"nome": "Sino Emborcado", "descricao": "ONDA BAIXA EM VOLTA", "comando": "dd", "botao": "K",
	 "tipo": "sino", "altura": "baixo", "dano": 80.0, "derruba": true, "raio": 86.0, "vulneravel": 0.5},
]
const ESP_VESPERA := [
	{"nome": "Voo para a Chama", "descricao": "MERGULHO (TAMBÉM NO AR)", "comando": "qcf", "botao": "K", "no_ar": true,
	 "tipo": "voo", "altura": "alto", "dano": 90.0, "atordoa": 0.8, "vel_mergulho": Vector2(250.0, 245.0)},
	{"nome": "Luz Falsa", "descricao": "LANTERNA DE MARIPOSAS", "comando": "qcb", "botao": "P",
	 "tipo": "lanterna", "slot": "armadilha", "altura": "medio", "dano": 15.0, "acertos": 6, "duracao": 3.0,
	 "y": -74.0, "raio": 40.0, "saida_s": 0.4, "osso_lancar": "auto", "anula": true},
]
const ESP_OGRUM := [
	{"nome": "Três Golpes de Forja", "descricao": "AGARRÃO DE COMANDO", "comando": "qcb", "comando_perto": "hcf", "sem_diagonal": true, "botao": "P",
	 "tipo": "forja", "altura": "agarrao", "dano": 150.0, "alcance": 68.0, "passo": 22.0, "saida_s": 0.1, "parado": 0.6},
	{"nome": "Pele de Basalto", "descricao": "ARMADURA COM REVIDE", "comando": "qcb", "botao": "K",
	 "tipo": "armadura", "altura": "medio", "dano": 110.0, "janela": 1.0, "saida_s": 0.12},
]
const ESP_CRYSSE := [
	{"nome": "Joia de Inverno", "descricao": "FLOCO LENTO QUE CONGELA", "comando": "qcf", "botao": "P",
	 "tipo": "joia", "slot": "projetil", "altura": "medio", "dano": 60.0, "vel": 90.0, "y": -72.0,
	 "prende": 0.7, "prende_pose": "gelo", "lenta": 0.3, "caixa": [-12, -14, 24, 30], "osso_lancar": "auto",
	 "saida_s": 0.36, "fx_lancar": "geada_lancamento", "fx_lancar_em": "mao"},
	{"nome": "Inverno Sem Fim", "descricao": "GELO CORRE NO CHÃO", "comando": "dd", "botao": "K",
	 "tipo": "inverno", "slot": "armadilha", "altura": "baixo", "dano": 40.0, "dano_fim": 60.0, "prende": 0.7,
	 "prende_pose": "gelo_pes", "vel": 250.0, "alcance": 230.0, "saida_s": 0.4, "anula": false,
	 "fx_lancar": "geada_lancamento", "fx_lancar_em": "chao"},
]
const ESP_QUILLON := [
	{"nome": "Saudação, Reverência, Golpe", "descricao": "TRÊS TEMPOS: SOCO, SOCO", "comando": "qcb", "botao": "P",
	 "tipo": "duelo", "altura": "medio", "dano": 40.0, "dano_golpe": 90.0, "dano_completo": 120.0},
	{"nome": "Mola Real", "descricao": "SALTO QUE ACERTA POR CIMA", "comando": "dd", "botao": "P",
	 "tipo": "mola", "altura": "alto", "dano": 80.0, "dist_fraco": 70.0, "dist_forte": 135.0},
]
const ESP_THALLOW := [
	{"nome": "Passo do Ladrão", "descricao": "SURGE PELAS COSTAS", "comando": "qcf", "botao": "K",
	 "tipo": "passo", "altura": "medio", "dano": 90.0, "atordoa": 0.7, "atras": 46.0, "vel_sombra": 300.0,
	 "bonus": 1.3, "fx_lancar": "penumbra_some", "fx_surge": "penumbra_surge"},
	{"nome": "Bolso Sem Fundo", "descricao": "ROUBA E DEVOLVE PROJÉTEIS", "comando": "qcb", "botao": "P",
	 "tipo": "bolso", "altura": "medio", "janela": 0.5, "parado": 0.4, "mult": 1.2, "saida_s": 0.12},
]
const ESP_ODRANE := [
	{"nome": "Mergulho no Abismo", "descricao": "AVANÇO POR BAIXO DO CHÃO", "comando": "dd", "botao": "K",
	 "tipo": "mergulho", "altura": "baixo", "dano": 100.0, "alcance": 164.0, "vel": 280.0, "vulneravel": 0.5},
	{"nome": "Âncora de Ecos", "descricao": "PUXA DE LONGE", "comando": "qcf", "botao": "P",
	 "tipo": "ancora", "slot": "projetil", "altura": "medio", "dano": 30.0, "dano_chute": 40.0, "vel": 430.0,
	 "alcance": 176.0, "puxar_ate": 54.0, "vel_volta": 150.0, "atordoa": 0.75, "caixa": [-4, -12, 22, 24],
	 "osso_lancar": "hand_l", "saida": [20, -1], "saida_s": 0.3, "fx_lancar": "", "chute_derruba": true},
]
const ESP_VESSRA := [
	{"nome": "Chamado da Duna", "descricao": "DEVORADOR SAI DA AREIA", "comando": "dd", "botao": "P",
	 "tipo": "duna", "slot": "armadilha", "altura": "medio", "dano": 120.0, "alcance_fraco": 130.0,
	 "alcance_forte": 300.0, "vel": 300.0, "aviso": 0.28, "saida_s": 0.62, "anula": false, "lanca": true},
	{"nome": "Nado na Areia", "descricao": "AVANÇO POR BAIXO DA AREIA", "comando": "qcf", "botao": "K",
	 "tipo": "nado", "altura": "medio", "dano": 90.0, "alcance": 190.0, "vel": 270.0},
]
const ESP_ISKRA := [
	{"nome": "Palavra das Gerações", "descricao": "PRENDE DE LONGE", "comando": "qcb", "botao": "P",
	 "tipo": "palavra", "slot": "projetil", "altura": "medio", "dano": 0.0, "prende": 0.8, "prende_def": 0.3,
	 "prende_pose": "ajoelhado", "vel": 250.0, "alcance": 151.0, "espera_uso": 4.0, "y": -50.0,
	 "caixa": [-8, -46, 20, 86], "osso_lancar": "pelvis", "saida": [18, 0], "saida_s": 0.34,
	 "fx_lancar": "coro_lancamento", "fx_lancar_em": "corpo", "anula": true},
	{"nome": "Passo das Gerações", "descricao": "QUATRO GOLPES SEGUIDOS", "comando": "qcf", "botao": "K",
	 "tipo": "geracoes", "altura": "medio", "danos": [30.0, 25.0, 30.0, 45.0], "dist": 90.0},
]

# (20/12) lutadores novos: cada um tem dados_<id>.gd e esp_<id>.gd
const _D_VAELOR := preload("res://scripts/dados_vaelor.gd")
const _D_KESSA := preload("res://scripts/dados_kessa.gd")
const _D_NYRA := preload("res://scripts/dados_nyra.gd")
const _D_SAEL := preload("res://scripts/dados_sael.gd")
const _D_CASSIO := preload("res://scripts/dados_cassio.gd")
const _D_THOR := preload("res://scripts/dados_thor.gd")
const _D_KOBAR := preload("res://scripts/dados_kobar.gd")
const _D_ILVAR := preload("res://scripts/dados_ilvar.gd")
const _D_ZAHRAK := preload("res://scripts/dados_zahrak.gd")
const _D_ASTER := preload("res://scripts/dados_aster.gd")
const _D_TILDE := preload("res://scripts/dados_tilde.gd")
const _D_CAMBARA := preload("res://scripts/dados_cambara.gd")
const _D_VIGIA := preload("res://scripts/dados_vigia.gd")
const _D_COLOSSO := preload("res://scripts/dados_colosso.gd")
const _D_PEREGRINO := preload("res://scripts/dados_peregrino.gd")
const _D_PORTEIRO := preload("res://scripts/dados_porteiro.gd")
const _D_SERPENTE := preload("res://scripts/dados_serpente.gd")
const _D_MAE := preload("res://scripts/dados_mae.gd")
const _D_HEXAGOR := preload("res://scripts/dados_hexagor.gd")
const _D_VARKO := preload("res://scripts/dados_varko.gd")
const _D_TISNE := preload("res://scripts/dados_tisne.gd")
const _D_ROMA := preload("res://scripts/dados_roma.gd")
const _D_LIMIAR := preload("res://scripts/dados_limiar.gd")

const DADOS := {
	"YSOLDE": {
		"nome": "YSOLDE",
		"titulo": "A Cavaleira das Runas",
		"sprites": "res://assets/ysolde/pixel/ysolde.json",
		"fx": "",
		"cor": Color(0.62, 0.36, 1.0),        # destaque da HUD (runas violeta)
		"cor_escura": Color(0.22, 0.08, 0.42),
		"tom_alt": Color(1.0, 0.78, 0.74),    # tom aplicado ao P2 quando os dois escolhem a mesma
		"especiais": ESP_YSOLDE,
		"golpes": {},                         # ajustes opcionais, ex.: {"jab": {"dano": 50.0}}
	},
	"MORROWEN": {
		"nome": "MORROWEN",
		"titulo": "O Guardião da Casca",
		"sprites": "res://assets/morrowen/pixel/morrowen.json",
		"fx": "",
		"cor": Color(0.45, 0.95, 0.35),       # seiva verde
		"cor_escura": Color(0.08, 0.3, 0.1),
		"tom_alt": Color(0.8, 0.85, 1.05),
		"especiais": ESP_MORROWEN,
		"golpes": {"chute_alto": {"ossos": ["hand_r", "hand_l"]}},
	},
	"CALYX": {
		"nome": "CALYX",
		"titulo": "A Alquimista de Vidro",
		"sprites": "res://assets/calyx/pixel/calyx.json",
		"fx": "res://assets/calyx/pixel/fx_calyx.json",
		"cor": Color(1.0, 0.66, 0.12),        # âmbar dos frascos
		"cor_escura": Color(0.05, 0.22, 0.22), # couro verde-petróleo
		"tom_alt": Color(0.78, 0.92, 1.08),
		"especiais": ESP_CALYX,
		"golpes": {},
	},
	"GRAEL": {
		"nome": "GRAEL",
		"titulo": "O Sentinela do Sino",
		"sprites": "res://assets/grael/pixel/grael.json",
		"fx": "res://assets/grael/pixel/fx_grael.json",
		"cor": Color(0.5, 0.78, 1.0),         # luz espectral azul-pálida
		"cor_escura": Color(0.1, 0.2, 0.26),  # bronze oxidado
		"tom_alt": Color(1.08, 0.9, 0.74),
		"especiais": ESP_GRAEL,
		"golpes": {"chute_alto": {"ossos": ["hand_r", "hand_l"]}},
	},
	"VESPERA": {
		"nome": "VESPERA",
		"titulo": "A Mariposa do Eclipse",
		"sprites": "res://assets/vespera/pixel/vespera.json",
		"fx": "res://assets/vespera/pixel/fx_vespera.json",
		"cor": Color(0.92, 0.68, 0.9),        # prata-lunar com rosa pálido
		"cor_escura": Color(0.16, 0.1, 0.36), # quitina índigo
		"tom_alt": Color(1.05, 0.9, 0.7),
		"especiais": ESP_VESPERA,
		"golpes": {},
	},
	"OGRUM": {
		"nome": "OGRUM",
		"titulo": "O Ferreiro de Basalto",
		"sprites": "res://assets/ogrum/pixel/ogrum.json",
		"fx": "res://assets/ogrum/pixel/fx_ogrum.json",
		"cor": Color(1.0, 0.44, 0.08),        # magma
		"cor_escura": Color(0.24, 0.07, 0.04),
		"tom_alt": Color(0.8, 0.9, 1.1),
		"especiais": ESP_OGRUM,
		"golpes": {   # mais pesado: sai mais devagar. Quem acerta é a face da bigorna do punho direito
			"direto": {"ossos": ["arma"], "raio": 0.08, "prep_max": 16}, "chute_alto": {"ossos": ["arma", "hand_l"], "raio": 0.08, "prep_max": 18},
			"soco_baixo": {"ossos": ["arma"], "raio": 0.08}, "soco_ar": {"ossos": ["arma"], "raio": 0.08}},
	},
	"CRYSSE": {
		"nome": "CRYSSE",
		"titulo": "A Senhora da Geada",
		"sprites": "res://assets/crysse/pixel/crysse.json",
		"fx": "res://assets/crysse/pixel/fx_crysse.json",
		"cor": Color(0.86, 0.97, 1.0),        # branco-gelo
		"cor_escura": Color(0.07, 0.12, 0.32), # azul-marinho
		"tom_alt": Color(1.08, 0.86, 0.86),
		"especiais": ESP_CRYSSE,
		# as duas têm modelo próprio (remodelagem/crysse_skins.py); aqui, a cor da luz, o título e o nome dos especiais
		"skins": {
			"degelo": {"cor": Color(0.74, 0.97, 0.86), "titulo": "A Senhora do Degelo", "especiais": {"joia": "Última Geada", "inverno": "Inverno que Passa"}},
			"antes": {"cor": Color(0.9, 0.95, 1.0), "titulo": "A Guardiã do Portão", "especiais": {"joia": "Primeiro Floco", "inverno": "A Noite do Cristal"}},
		},
		"fx_vitoria": "geada_nevasca",
		"golpes": {       # a lâmina da glaive é que corta: vai bem mais longe que a mão, então volta mais devagar. Na rasteira ela varre junto da mão
			"direto": {"ossos": ["arma"], "raio": 0.05, "dano": 68.0, "recup": 0.42, "prep_min": 17}, "chute_alto": {"ossos": ["arma"], "raio": 0.05, "dano": 90.0, "recup": 0.38, "prep_min": 14},
			"soco_baixo": {"ossos": ["arma"], "raio": 0.05, "recup": 0.29, "prep_min": 8}, "soco_ar": {"ossos": ["arma"], "raio": 0.05, "dano": 58.0},
			"rasteira": {"ossos": ["hand_r", "hand_l"]},
		},
	},
	"QUILLON": {
		"nome": "QUILLON",
		"titulo": "O Autômato de Corda",
		"sprites": "res://assets/quillon/pixel/quillon.json",
		"fx": "res://assets/quillon/pixel/fx_quillon.json",
		"cor": Color(0.96, 0.2, 0.3),         # rubi
		"cor_escura": Color(0.3, 0.04, 0.1),
		"tom_alt": Color(0.8, 0.95, 1.08),
		"especiais": ESP_QUILLON,
		"golpes": {},
	},
	"THALLOW": {
		"nome": "THALLOW",
		"titulo": "O Ladrão de Sombras",
		"sprites": "res://assets/thallow/pixel/thallow.json",
		"fx": "res://assets/thallow/pixel/fx_thallow.json",
		"cor": Color(1.0, 0.8, 0.36),         # brasa dourada dos olhos
		"cor_escura": Color(0.1, 0.09, 0.2),  # negro-azulado
		"tom_alt": Color(0.85, 0.95, 1.1),
		"especiais": ESP_THALLOW,
		"golpes": {       # são as duas adagas que cortam: alcançam mais que o punho, então voltam um pouco mais devagar
			"jab": {"ossos": ["arma"], "raio": 0.05, "recup": 0.16}, "direto": {"ossos": ["arma_l"], "raio": 0.05, "recup": 0.29},
			"chute_alto": {"ossos": ["arma_l"], "raio": 0.05, "recup": 0.33}, "soco_baixo": {"ossos": ["arma_l"], "raio": 0.05, "recup": 0.17},
			"soco_ar": {"ossos": ["arma_l"], "raio": 0.05},
		},
	},
	"ODRANE": {
		"nome": "ODRANE",
		"titulo": "O Mergulhador do Abismo",
		"sprites": "res://assets/odrane/pixel/odrane.json",
		"fx": "res://assets/odrane/pixel/fx_odrane.json",
		"cor": Color(0.3, 1.0, 0.86),         # bioluminescência verde-água
		"cor_escura": Color(0.03, 0.2, 0.24),
		"tom_alt": Color(1.08, 0.86, 0.8),
		"especiais": ESP_ODRANE,
		"golpes": {       # o arpão do braço esquerdo é o que fura: alcança mais que o punho, então volta um pouco mais devagar
			"jab": {"ossos": ["arma_l"], "raio": 0.05, "recup": 0.17}, "direto": {"ossos": ["arma_l"], "raio": 0.05, "recup": 0.30},
			"chute_alto": {"ossos": ["hand_r", "hand_l"]},
		},
	},
	"VESSRA": {
		"nome": "VESSRA",
		"titulo": "A Andarilha das Dunas",
		"sprites": "res://assets/vessra/pixel/vessra.json",
		"fx": "res://assets/vessra/pixel/fx_vessra.json",
		"cor": Color(0.95, 0.66, 0.32),       # ocre-cobre
		"cor_escura": Color(0.3, 0.16, 0.07),
		"tom_alt": Color(0.86, 0.96, 1.08),
		"especiais": ESP_VESSRA,
		"golpes": {       # a adaga é que corta: alcança mais que o punho, então volta um pouco mais devagar
			"jab": {"ossos": ["arma"], "raio": 0.05, "dano": 42.0, "recup": 0.15}, "soco_baixo": {"ossos": ["arma"], "raio": 0.05, "dano": 38.0, "recup": 0.15},
			"soco_ar": {"ossos": ["arma"], "raio": 0.05, "dano": 60.0},
		},
	},
	"ISKRA": {
		"nome": "ISKRA",
		"titulo": "A Voz das Gerações",
		"sprites": "res://assets/iskra/pixel/iskra.json",
		"fx": "res://assets/iskra/pixel/fx_iskra.json",
		"cor": Color(1.0, 0.8, 0.36),         # pó dourado
		"cor_escura": Color(0.28, 0.2, 0.1),
		"tom_alt": Color(0.9, 0.9, 1.1),
		"eco": Color(1.0, 0.78, 0.3),        # ancestrais de pó dourado repetem os golpes dela
		"especiais": ESP_ISKRA,
		"fx_vitoria": "coro_lancamento",
		"golpes": {   # (21/12) o cajado é que acerta: estocada, golpe de cima, gancho, estocada baixa, varrida e golpe no ar
			"jab": {"ossos": ["arma"]}, "direto": {"ossos": ["arma"]}, "chute_alto": {"ossos": ["arma"]},
			"soco_baixo": {"ossos": ["arma"]}, "rasteira": {"ossos": ["arma"]}, "soco_ar": {"ossos": ["arma"]},
		},
	},
	"VAELOR": _D_VAELOR.DADOS,
	"KESSA": _D_KESSA.DADOS,
	"NYRA": _D_NYRA.DADOS,
	"SAEL": _D_SAEL.DADOS,
	"CASSIO": _D_CASSIO.DADOS,
	"THOR": _D_THOR.DADOS,
	"HEXAGOR": _D_HEXAGOR.DADOS,
	"KOBAR": _D_KOBAR.DADOS,
	"ILVAR": _D_ILVAR.DADOS,
	"ZAHRAK": _D_ZAHRAK.DADOS,
	"ASTER": _D_ASTER.DADOS,
	"TILDE": _D_TILDE.DADOS,
	"CAMBARA": _D_CAMBARA.DADOS,
	"VARKO": _D_VARKO.DADOS,
	"TISNE": _D_TISNE.DADOS,
	"ROMA": _D_ROMA.DADOS,
	"LIMIAR": _D_LIMIAR.DADOS,
	# ---- CHEFES SECUNDÁRIOS: os seis adversários da história, um em cada planeta ("chefe_em" = o palco).
	# Fora de ORDEM, não aparecem na grade. Para liberar um: "jogavel": true nos dados dele e o id em ORDEM
	"VIGIA": _D_VIGIA.DADOS,
	"COLOSSO": _D_COLOSSO.DADOS,
	"PEREGRINO": _D_PEREGRINO.DADOS,
	"PORTEIRO": _D_PORTEIRO.DADOS,
	"SERPENTE": _D_SERPENTE.DADOS,
	"MAE": _D_MAE.DADOS,
	# ---- CHEFE (não jogável): só o último adversário do modo história. "jogavel": false e fora de ORDEM,
	# então não aparece na grade de escolha. "vida" só vale com o patch de lutador.gd (vida_max lido daqui).
	"SOLENNAR": {
		"nome": "SOLENNAR",
		"titulo": "O Rei Sem Coroa",
		"jogavel": false,
		"chefe": true,
		"vida": 1350.0,
		"sobe_rival": 1.1,   # muito mais alta: sem isto o soco no ar passava por cima de quem ela levantou
		"sprites": "res://assets/solennar/pixel/solennar.json",
		"fx": "res://assets/solennar/pixel/fx_solennar.json",
		"cor": Color(0.68, 0.40, 1.0),        # violeta do Cristal-Mãe
		"cor_escura": Color(0.05, 0.04, 0.12), # obsidiana negro-azulada
		"tom_alt": Color(1.1, 0.85, 0.8),
		# Especial "Trono de Estilhaços": crava a garra no chão e um trono de lâminas de obsidiana irrompe à frente.
		# Mais lento de sair que o da Crysse (atraso maior = dá para reagir), mais largo, mais alto e mais forte.
		"especial": {"nome": "Trono de Estilhaços", "tipo": "pilar", "altura": "medio", "descricao": "ESTILHAÇOS SOBEM DO CHÃO",
					 "dist": 110.0, "atraso": 0.24, "duracao": 0.55, "dano": 130.0, "atordoa": 0.6, "chip": 18.0,
					 "caixa": [-20, -96, 40, 96],
					 "fx_lancar": "estilhaco_lancamento", "fx_lancar_em": "chao",
					 "fx_voo": "estilhaco_pilar", "fx_fim": "estilhaco_fim"},
		"fx_vitoria": "ruina_vitoria",
		# ~+22% de dano em tudo; os dois golpes fortes em pé saem um pouco mais devagar (mais fáceis de ler)
		"golpes": {
			"jab": {"dano": 55.0, "desce": 0.1}, "direto": {"dano": 100.0, "vel": 1.333, "desce": 0.1}, "chute": {"dano": 85.0},
			"chute_alto": {"dano": 135.0, "vel": 1.0}, "soco_baixo": {"dano": 50.0}, "rasteira": {"dano": 105.0},
			"soco_ar": {"dano": 80.0}, "chute_ar": {"dano": 110.0},
		},
	},
}

const ORDEM := ["YSOLDE", "MORROWEN", "CALYX", "GRAEL", "VESPERA", "OGRUM", "CRYSSE", "QUILLON", "THALLOW", "ODRANE", "VESSRA", "ISKRA", "VARKO", "TISNE", "ROMA", "LIMIAR", "VAELOR", "KESSA", "NYRA", "SAEL", "CASSIO", "THOR", "HEXAGOR", "KOBAR", "ILVAR", "ZAHRAK", "ASTER", "TILDE", "CAMBARA"]

static func dados(id: String) -> Dictionary:
	return DADOS.get(id, DADOS[ORDEM[0]])

static func especial(id: String) -> Dictionary:
	var l := lista_especiais(id)
	return l[0] if not l.is_empty() else {}

## os especiais do lutador (dois para os 12; o chefe tem só o "especial" antigo, por meia-lua + soco)
static func lista_especiais(id: String) -> Array:
	var d := dados(id)
	if d.has("especiais"): return d["especiais"]
	if d.has("especial"):
		var e: Dictionary = d["especial"].duplicate()
		e["comando"] = e.get("comando", "qcf"); e["botao"] = e.get("botao", "P")
		return [e]
	return []

## caminhos de FX próprios de todos os personagens, chefe incluído (o FX carrega cada um que existir)
static func caminhos_fx() -> Array:
	var r := []
	for id in DADOS:
		var p: String = DADOS[id].get("fx", "")
		if p != "": r.append(p)
	return r

static func _existe(p: String) -> bool:
	return p != "" and (ResourceLoader.exists(p) or FileAccess.file_exists(p))

static var _avisados := {}

## Folha de sprites que o personagem usa de fato: {"caminho": String, "tom": Color, "substituto": bool}.
## Se a folha dele ainda não existe, usa a de outro personagem (pronto) tingida com a cor dele e avisa no log.
static func folha(id: String) -> Dictionary:
	var d := dados(id)
	var p: String = d.get("sprites", "")
	var pagina := p.get_base_dir() + "/" + p.get_file().get_basename() + "_0.png"
	var teste := Sprites._pasta_teste()
	var id_l := p.get_file().get_basename()
	if (_existe(p) and _existe(pagina)) or (teste != "" and FileAccess.file_exists("%s/%s/%s.json" % [teste, id_l, id_l])):
		return {"caminho": p, "tom": Color.WHITE, "substituto": false}
	var base: String = ["YSOLDE", "MORROWEN"][posmod(ORDEM.find(id), 2)]
	var alt: String = DADOS[base]["sprites"]
	if not _avisados.has(id):
		_avisados[id] = true
		push_warning("Personagens: sprites de %s não encontrados (%s); usando os de %s tingidos." % [id, p, base])
	var c: Color = d.get("cor", Color.WHITE)
	return {"caminho": alt, "tom": Color.WHITE.lerp(c, 0.55).lightened(0.1), "substituto": true}

## Escolha feita na tela de título (fica guardada entre as cenas).
static var p1 := "YSOLDE"
static var p2 := "MORROWEN"
static var p1_humano := true
static var p2_humano := false
static var treino := false     # modo treino (vida volta, caixas, números); o P2 é o boneco
