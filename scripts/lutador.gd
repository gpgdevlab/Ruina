extends Node2D
class_name Lutador
## Um lutador de fliperama em pixel art. A posição do nó é o ponto do chão sob a bacia, em pixels do mundo
## (chão em y = 0, pulo vai para y negativo). Estados: parado, andando, agachado, pulo, pouso, golpe, especial,
## atordoado, defendendo, queda (atingido no ar), caido, levantando, nocaute, vitoria.
## Os golpes acertam pela posição do punho/pé que vem do JSON dos sprites (metros × px_por_metro), contra os
## ossos-alvo (ALVOS) do oponente. As janelas de acerto são medidas no próprio JSON (Sprites.medir_golpe), então
## acompanham os sprites novos quando chegam.

signal acertou(atacante: Lutador, defensor: Lutador, dano: float, ponto: Vector2, defendeu: bool)
signal nocauteado(quem: Lutador)
signal pousou(quem: Lutador)
signal caiu_no_chao(quem: Lutador)
signal lancou(quem: Lutador, tipo: String, pos: Vector2)
signal arrancou(quem: Lutador, dir: int)
signal aviso_luta(quem: Lutador, texto: String)   # "GUARDA QUEBRADA", "AGARRÃO", "ESCAPOU" (a HUD mostra pequeno)

const CONTROLES := preload("res://scripts/controles.gd")

# Golpes. dano em pontos de vida (1000), atordoa/defesa em segundos, empurra em px/s, vel = velocidade da
# animação, recup = segundos depois da janela ativa até poder agir, raio do punho/pé em metros.
# altura: "alto" (precisa defender em pé), "medio" (em pé ou agachado), "baixo" (precisa defender agachado).
const CHAVES_GOLPE := ["prep_max", "ativo_max", "pega_agachado", "so_em_pe", "derruba", "desce", "chip", "hitstop", "lanca", "prende", "puxa", "vant", "prep_min", "quadros", "sobe", "anti_ar"]
# vel 1.333 = cada desenho (15 por segundo) fica 3 quadros certos na tela de 60 Hz, sem trepidar.
const GOLPES := {
	"jab":        {"anim": "jab", "ossos": ["hand_l", "hand_r"], "dano": 45.0, "atordoa": 0.30, "defesa": 0.18,
				   "empurra": 170.0, "vel": 1.333, "recup": 0.14, "altura": "medio", "forca": "fraco", "raio": 0.075,
				   "pega_agachado": true, "prep_max": 5},
	"direto":     {"anim": "cross", "ossos": ["hand_r", "hand_l"], "dano": 80.0, "atordoa": 0.45, "defesa": 0.24,
				   "empurra": 235.0, "vel": 1.333, "recup": 0.26, "altura": "medio", "forca": "forte", "raio": 0.075,
				   "pega_agachado": true, "prep_max": 12},
	"chute":      {"anim": "kick_front", "ossos": ["foot_r", "foot_l"], "dano": 70.0, "atordoa": 0.38, "defesa": 0.22,
				   "empurra": 190.0, "vel": 1.333, "recup": 0.2, "altura": "medio", "forca": "fraco", "raio": 0.085, "prep_max": 10},
	"chute_alto": {"anim": "kick_round", "ossos": ["foot_r", "foot_l"], "dano": 110.0, "atordoa": 0.5, "defesa": 0.3,
				   "empurra": 245.0, "vel": 1.333, "recup": 0.3, "altura": "medio", "forca": "forte", "raio": 0.085,
				   "so_em_pe": true, "prep_max": 15},   # chute alto: agachar desvia (vale para todos)
	"soco_baixo": {"anim": "crouch_punch", "ossos": ["hand_l", "hand_r"], "dano": 40.0, "atordoa": 0.28, "defesa": 0.16,
				   "empurra": 165.0, "vel": 1.333, "recup": 0.14, "altura": "medio", "forca": "fraco", "raio": 0.075,
				   "agachado": true, "prep_max": 5},
	"rasteira":   {"anim": "crouch_kick", "ossos": ["foot_r", "foot_l"], "dano": 85.0, "atordoa": 0.5, "defesa": 0.3,
				   "empurra": 200.0, "vel": 1.333, "recup": 0.4, "altura": "baixo", "forca": "forte", "raio": 0.085,
				   "agachado": true, "derruba": true, "prep_max": 12},
	# (23/12) baixo + soco forte: sobe batendo. Enquanto sobe, golpe que vem de cima não o acerta (antiaéreo); defendido ou no vazio, fica aberto.
	# Acerta com o mesmo osso do direto (mão ou arma)
	"gancho":     {"anim": "gancho", "ossos": ["hand_r", "hand_l"], "dano": 90.0, "atordoa": 0.5, "defesa": 0.3,
				   "empurra": 200.0, "vel": 1.333, "recup": 0.36, "altura": "medio", "forca": "forte", "raio": 0.1,
				   "sobe": true, "anti_ar": true, "quadros": [2, 4], "prep_max": 9},
	"soco_ar":    {"anim": "jump_punch", "ossos": ["hand_l", "hand_r"], "dano": 65.0, "atordoa": 0.42, "defesa": 0.24,
				   "empurra": 170.0, "vel": 1.333, "recup": 0.0, "altura": "alto", "forca": "fraco", "raio": 0.08, "ar": true},
	# golpe alto no chão (→ + chute forte): um pulinho curto que desce chutando. Só se defende em pé e passa por
	# cima de rasteira. Resposta para quem só defende agachado.
	"salto_alto": {"anim": "jump_kick", "ossos": ["foot_r", "foot_l"], "dano": 60.0, "atordoa": 0.4, "defesa": 0.2,
				   "empurra": 180.0, "vel": 1.0, "recup": 0.0, "altura": "alto", "forca": "forte", "raio": 0.09, "ar": true,
				   "salto": true},
	"chute_ar":   {"anim": "jump_kick", "ossos": ["foot_r", "foot_l"], "dano": 90.0, "atordoa": 0.48, "defesa": 0.28,
				   "empurra": 200.0, "vel": 1.333, "recup": 0.0, "altura": "alto", "forca": "forte", "raio": 0.09, "ar": true},
}
# Repelir (→ + soco forte enquanto defende): o soco forte do lutador, mais curto, que afasta o rival e quase não tira vida.
# Custa guarda e deixa aberto depois: quem esperar o repelir e defender (ou recuar) castiga.
const REPELIR := {"dano": 25.0, "atordoa": 0.45, "defesa": 0.2, "empurra": 350.0, "recup": 0.4, "raio": 0.1, "forca": "forte",
	"altura": "medio", "pega_agachado": true, "desce": 0.35, "vantagem": [2, -16]}
const REPELIR_CUSTO := 40.0      # da guarda (GUARDA_MAX = 100)
const REPELIR_PREP := 8.0        # quadros até acertar
const REPELIR_PASSO := 64.0      # px que ele avança, se o rival estiver longe do alcance
const REPELIR_ENTRA := 48.0      # px para dentro do alcance: o golpe tem que encostar, não raspar
const PREP_NORMAL := {"jab": 5, "soco_baixo": 5, "chute": 9, "direto": 12, "chute_alto": 15, "rasteira": 12}   # quadros até acertar
const ALCANCE_LIVRE := 95.0
const PX_POR_QUADRO := 7.0

# (23/12) Quadros que sobram para quem bateu: [acertando, defendido]. O tempo que o rival fica preso sai daqui
# (_preparar_golpes), somado ao que o golpe ainda demora para recolher; assim um golpe lento não perde a vez por
# engano. Fraco defendido é quase neutro (dá para pressionar), forte defendido dá a vez, rasteira defendida é punida.
const VANTAGEM := {"jab": [4, -1], "soco_baixo": [3, -2], "chute": [4, -3], "direto": [6, -6], "chute_alto": [8, -8], "rasteira": [0, -12], "gancho": [0, -14]}
# Contra a repetição sem fim (tools/teste_pressao.gd mede): cada sequência que começa antes de o rival ter tido RESPIRO segundos
# livres é uma repetição. Um soco fraco emendado no outro deixava 1 quadro livre: não dava para sair e nem contava como sequência.
# A 1ª repetição quase não muda (dá para ligar uma sequência na outra de propósito). A 2ª é a última: o golpe que acerta derruba
# e o defendido não emenda mais, tira a vez de quem bate e joga os dois para longe.
const RESPIRO := 0.35
const REPETE_MAX := 2
const REPETE_TIRA := [0.0, 1.0, 11.0]      # quadros de vantagem que o golpe perde na repetição 0, 1 e 2
const REPETE_AFASTA := [1.0, 1.15, 2.8]    # quanto a mais ele empurra
# (18/12) hitstop mais longo, 6/9/12 quadros a 60 fps: é a pausa que vende o peso do golpe
const HITSTOP := {"fraco": 0.1, "forte": 0.15, "especial": 0.2}
# A área que acerta ("hitbox") é uma cápsula no membro inteiro: do cotovelo (ou joelho) até além da mão (ou do
# pé). "alem" (m) = quanto o desenho do punho, da arma ou do pé passa do osso, medido nos sprites por
# tools/alcance_px.gd e guardado em data/alcance_golpes.json. Mede sempre a partir do osso que acerta ("ossos").
const PAI_GOLPE := {"hand_l": "lowerarm_l", "hand_r": "lowerarm_r", "foot_l": "calf_l", "foot_r": "calf_r", "arma": "hand_r", "arma_b": "hand_r", "arma_l": "hand_l"}   # arma: cabeça do martelo, ponta do cajado...; arma_b: a outra ponta; arma_l: a arma da mão esquerda
const RAIZ_GOLPE := {"hand_l": "upperarm_l", "hand_r": "upperarm_r", "foot_l": "thigh_l", "foot_r": "thigh_r", "arma": "upperarm_r", "arma_b": "upperarm_r", "arma_l": "upperarm_l"}
const ALEM_PADRAO := {"hand": 0.09, "foot": 0.1}
static var _alcances := {}
# Partes do corpo que podem ser atingidas: osso -> raio (metros). A área de acerto ("hurtbox") é feita de cápsulas
# entre esses ossos (CAPSULAS), então cobre o corpo inteiro em qualquer pose (agachado, deitado, no ar).
const ALVOS := {"head": 0.12, "neck_01": 0.09, "spine_03": 0.17, "spine_01": 0.16, "pelvis": 0.16,
				"thigh_l": 0.09, "thigh_r": 0.09, "calf_l": 0.08, "calf_r": 0.08, "foot_l": 0.07, "foot_r": 0.07,
				"upperarm_l": 0.07, "upperarm_r": 0.07, "lowerarm_l": 0.06, "lowerarm_r": 0.06,
				"hand_l": 0.06, "hand_r": 0.06}
const CAPSULAS := [["head", "neck_01", 0.12], ["neck_01", "spine_03", 0.13], ["spine_03", "spine_01", 0.17],
	["spine_01", "pelvis", 0.16], ["thigh_l", "calf_l", 0.09], ["thigh_r", "calf_r", 0.09],
	["calf_l", "foot_l", 0.075], ["calf_r", "foot_r", 0.075], ["upperarm_l", "lowerarm_l", 0.07],
	["upperarm_r", "lowerarm_r", 0.07],
	["lowerarm_l", "hand_l", 0.065], ["lowerarm_r", "hand_r", 0.065]]   # antebraço e mão: a guarda também apanha

# Movimento (pixels e segundos)
const VEL_FRENTE := 88.0
const VEL_TRAS := 70.0
const PULO_ALTURA := 84.0
const PULO_TEMPO := 0.76
const GRAVIDADE := 8.0 * PULO_ALTURA / (PULO_TEMPO * PULO_TEMPO)
const VEL_PULO := 4.0 * PULO_ALTURA / PULO_TEMPO
const VX_PULO := 118.0
const VX_PULO_TRAS := 100.0
const BUFFER_BOTAO := 0.12
# Agarrão (botão próprio, ou colado + → ou ← + soco forte): não se defende; dá pra escapar apertando o agarrão ou o soco forte logo no começo.
# O botão agarra sempre que é apertado: de longe, o braço passa no vazio e quem errou fica aberto.
const AGARRAO := {"nome": "agarrao", "dano": 120.0, "atordoa": 0.0, "defesa": 0.0, "empurra": 150.0, "altura": "agarrao",
	"forca": "forte", "derruba": true, "hitstop": 0.12}
const AGARRAO_DIST := 64.0       # px entre os nós (50 = colados)
const AGARRAO_FUGA := 0.2        # s em que quem foi agarrado ainda escapa
# Guarda (estilo guard crush do KOF): defender gasta; zerou, a guarda quebra e o lutador fica aberto
const GUARDA_MAX := 100.0
const GUARDA_CUSTO := {"fraco": 12.0, "forte": 20.0, "especial": 26.0}
const GUARDA_QUEBRA := 0.85      # s indefeso
const SALTO_ALTURA := 30.0       # px do pulinho do golpe alto
const AGACHADO_Y := 0.62       # encolhe os ossos quando o sprite agachado ainda não existe (substituto)
# Rolar para trás ao levantar (segurar "trás" caído). Para tirar do jogo, basta pôr ROLAR = false.
const ROLAR := true
const ROLAR_PX := 104.0          # quanto o nó anda (o corpo anda uns 25 px a menos: ele cai atrás do nó)
const ROLAR_VEL := 1.25          # ritmo da animação
const ROLAR_INVENCIVEL := 7.0    # quadros da animação; daí até ficar em pé dá para ser castigado
const ATRITO := 900.0          # desaceleração do empurrão no chão (px/s²)
const TIPOS_CORPO := ["investida", "teleporte"]   # especiais sem projétil (o próprio lutador golpeia)
const OSSOS_EXTREMOS := ["pelvis", "head", "foot_l", "foot_r"]   # pontas do corpo (_manter_corpo_na_arena)
const EXTREMOS_ALVO := ["head", "foot_l", "foot_r", "pelvis"]    # ossos testados também como círculo (contato)

static var debug_caixas := false
# teste: -- --soak liga um vigia que imprime "[soak]" quando o lutador fica preso num estado, invencível fora
# de hora, fora da arena ou sobreposto ao outro (não muda nada no jogo; só lê e imprime).
static var soak := "--soak" in OS.get_cmdline_user_args()
var _soak_t := 0.0
var _soak_estado := ""
var _soak_quadro := 0
var _soak_junto := 0      # quadros seguidos com um dentro do outro
var _soak_avisos := {}

@export var jogador := 1
@export var personagem := "YSOLDE"   # chave em Personagens.DADOS
@export var tom_alt := false          # tinge o sprite (quando os dois escolhem o mesmo)

var oponente: Lutador
var vida := 1000.0
var vida_max := 1000.0
## estados possíveis: um nome errado (de qualquer script) avisa na hora em vez de virar um estado novo
const ESTADOS := ["parado", "andando", "agachado", "arranque", "pouso", "pulo", "golpe", "especial", "agarrao", "agarrado", "atordoado",
	"defendendo", "preso", "queda", "caido", "levantando", "rolando", "nocaute", "vitoria"]
var _gancho_ar: GDScript = null
var estado := "parado":
	set(v):
		if not v in ESTADOS: push_error("Lutador: estado desconhecido '%s'" % v)
		estado = v
var olhando := 1          # 1 = olhando pra direita (+X)
var agachado := false
var golpe := {}
var golpe_nome := ""
var ja_acertou := false
var contato_golpe := ""      # o golpe atual encostou? "" (não), "acertou", "defendeu" (ver _emendar)
var corrente := 0            # quantos golpes já foram emendados nesta sequência
var jabs := 0                # jabs seguidos
# (23/12) cada golpe diferente que o rival leva sem conseguir agir tira menos e segura menos. Conta pelo rival, não por
# quem bate: antes, ligar golpes soltos (sem emendar) recomeçava do dano cheio e repetir o mesmo golpe no canto rendia 390.
const ESCALA := [1.0, 0.85, 0.7, 0.55, 0.42, 0.32, 0.25]
const ESCALA_ESPECIAL := 0.55   # especial no fim da sequência nunca tira menos que isto
var _golpes_levados := 0       # golpes diferentes nesta sequência (os acertos de um especial de vários golpes contam um só)
var _ult_levado := ""
var _n_golpe := 0              # quantos golpes / especiais já comecei (identifica cada um para o rival)
var _n_especial := 0
const EMENDA_JANELA := 0.12  # s depois do golpe esticado em que ainda dá para emendar
const JABS_SEGUIDOS := 3
const SEQUENCIA_MAX := 4     # golpes emendados depois do primeiro
var estilo := {}             # Estilos.de(personagem)
var gordo := 1.0             # dados "gordo": engrossa a área em que apanha (corpo mais grosso que o de gente)
var _usados := []            # golpes que já saíram nesta sequência
var resiste := 0             # 2 = golpe fraco nunca o para; 1 = só enquanto prepara um golpe (as placas do Colosso, esp_colosso.gd)
var pele_extra := 1.0        # quanto do dano entra, além da pele do lutador
var _aguentou := false       # a couraça já segurou um golpe neste ataque
var _levantou := false       # o golpe atual jogou o rival para o alto (dá para pular atrás)
var bateu_parede := false     # o último golpe forte me jogou contra a parede
var sofridos := 0            # golpes seguidos que estou levando sem conseguir agir
var _dano_sofrido := 0.0
# arranque: → → avança, ← ← recua
const ARRANQUE := {1: [88.0, 0.24], -1: [50.0, 0.26]}   # [px, s]. O da frente é longo porque demora a voltar (ARRANQUE_ESPERA)
const ARRANQUE_PASSO := {1: [58.0, 0.15], -1: [50.0, 0.195]}   # emendado num golpe: o rival já está perto
# Contra o abuso do arranque para a frente (tools/teste_arranque.gd mede): sem espera, arranque + golpe prendia o rival na
# defesa até 95% do tempo, com 2 ou 3 quadros livres entre um golpe e outro.
const ARRANQUE_ESPERA := {1: 1.4, -1: 0.55}   # s entre um arranque e o próximo para o mesmo lado, contados do começo
const DUPLO_TOQUE := 0.24
var _buf_baixo := false      # o botão guardado foi apertado com "baixo" (soltar o direcional no congelamento não troca o golpe)
var _pede_arranque := 0
var _sobe_t := -9.0          # último toque para cima (vale como buffer para pular atrás de quem foi levantado)
var _pede_t := -9.0
var _arr_dir := 1
var _arr_dist := 0.0          # px do arranque atual
var _livre_t := 9.0          # s desde que pude agir de novo (ver RESPIRO)
var _repete := -1            # quantas sequências seguidas levei sem respirar, menos uma
var _arr_ant := 0.0
var _arr_espera := {1: 0.0, -1: 0.0}
# defesa perfeita: começar a defender no instante do golpe (quem já segurava "trás" só defende normal)
const PERFEITA := 0.1
var _tras_desde := -9.0
var _tras_fim := -9.0
var foi_perfeita := false    # a última defesa foi perfeita (som e efeito próprios no main)
var defesas := 0             # golpes defendidos no round (a CPU decide uma vez por golpe se repele)
var _rolou := 0.0            # quanto da rolada já andou (0 a 1)
var cpu_perfeita := false    # a CPU sorteia uma vez por ameaça (ela reage no quadro exato; sem isto apararia tudo)
var tempo_estado := 0.0
var duracao_estado := 0.0
var vel := Vector2.ZERO   # px/s (no ar)
var empurrao := 0.0       # px/s no chão (recuo ao apanhar/bater)
var veio_especial := false
var congelado := 0.0      # "hitstop"
var _tremor := 0.0        # px de tremida de quem apanha durante o hitstop (só visual)
var invencivel := false
var controle := true      # false: fica parado (intro, fim de round)
var limite_x := 464.0
var distancia_max := 400.0
var ataque_ar_usado := false
var guarda := GUARDA_MAX
var _t_sem_defender := 0.0
var _agarrao_t := 0.0
var _agarrou := false
var agarrado_por: Lutador = null
var projetil: Node2D = null
var lancado := false
var t_lancar := 0.3
var foi_contra := false
var camada_fx: Node2D = null  # onde tocar os efeitos (o main passa o nó "Efeitos")
var esp := {}                 # dados do especial (Personagens)
var golpe_esp := {}           # dano do especial de corpo (investida/teleporte)
var oculto := false           # teleporte: sumiu na sombra
var t_reaparece := 0.5
var janela_esp := [0.0, 0.0]  # teleporte: janela de acerto (tempo da animação) depois de reaparecer
var osso_lancar := "hand_r"
var _inv_p := 0.0             # investida: progresso do avanço (0..1)
var _inv_t_fim := 0.6
var _inv_ativa := false
var _rastro: Node2D = null
var _seguindo := []           # [FxSprite, osso]: efeitos que acompanham um osso durante o especial
var ameaca_projetil := false  # o main avisa quando um projétil do outro vem na minha direção
var ultima := {"x": 0.0, "y": 0.0}
# (18/12) dois especiais por lutador (Personagens "especiais"); esp = o que está em andamento
var especiais: Array = []
var esp_i := 0
var _prep: Array = []          # tempos medidos de cada especial (_medir_especial)
var forca_esp := "forte"       # "fraco" | "forte" | "ambos" (os dois socos juntos)
var armadilha: Node2D = null   # objeto do especial que fica no mundo (grade, semente, lanterna...): um por vez
var main_ref: Node = null      # main.gd (cria os objetos dos especiais)
var sem_especial_t := 0.0      # Grael: cúpula do silêncio (dele e de quem estava dentro)
var espera_uso := {}           # índice do especial -> s até poder usar de novo
## recarga leve, contada desde o começo do especial e separada por golpe: repetir o mesmo não vale, alternar os dois vale.
## Especial com "espera_uso" próprio maior que isto usa o dele
const RECARGA := 2.0
var _negado := {}              # índice -> quando pediu e ainda recarregava (o placar pisca)
var lento_t := 0.0             # Joia de Inverno defendida: anda mais devagar
var frascos := 0               # Calyx: amostras (0..3)
var bonus_roubo := false       # Thallow: brilho roubado (+30% no próximo golpe)
var preso_tipo := ""           # estado "preso": "gelo", "gelo_pes", "raiz", "raiz_ar", "ajoelhado"
var preso_por: Lutador = null
var ef := {}                   # rascunho do especial em andamento (scripts/especiais.gd)
var _t_aperto := {}            # momento do último aperto de cada botão (dois socos juntos)
var _cpu_forca := ""
static var contagem_esp := {}
static var conta_esp: bool = " ".join(OS.get_cmdline_user_args()).contains("--soak")  # --soak: usos/acertos/defesas por especial

var boneco: Sprites.Boneco
var sombra: Sombra
var caixas: Node2D
var _aura: FxEsp.EfeitoCod = null
var mat_flash: ShaderMaterial   # shaders/lutador.gdshader: contorno, recorte de luz e clarão de acerto
var _flash_ant := -1.0
var _espelho: Node2D            # reflexo no chão polido (só em alguns palcos; ligar_reflexo)
var _reflexo: Sprite2D
var flash := 0.0
var ppm := 63.0
var dados := {}
var golpes := {}
var queda := {}
var queda_espelhada := false   # a queda do JSON cai de cara para a frente (ver _preparar_golpes)
var ia: Node

var _relogio := 0.0
var _hist := []          # [[tempo, direção numpad relativa]]
var _buf := ""
var _buf_t := -9.0
var _deitou := false
var _t_deitado_real := 0.0
var _quer_comemorar := false
var _quadro := -1        # último quadro de física em que este lutador rodou
var _pendente := []      # golpe que me pegou neste quadro antes de eu rodar: [atacante, golpe, ponto, de_x, fx]
# cache dos pontos do corpo (ver _pontos_corpo)
var _pts := {}
var _amostras := []
var _c_t := -1.0
var _c_nome := ""
var _c_ped := ""
var _c_pos := Vector2.INF
var _c_ol := 0
var _c_ag := false
var _c_bx := 0.0
static var _dbg_acerto := OS.has_environment("DEBUG_ACERTO")
static var _dbg_esp := OS.has_environment("DEBUG_ESPECIAL")

func _ready() -> void:
	dados = Personagens.dados(personagem)
	vida_max = float(dados.get("vida", vida_max)); vida = vida_max   # chefe pode ter mais vida (padrão 1000)
	especiais = []
	for e0 in Personagens.lista_especiais(personagem):
		var e1: Dictionary = (e0 as Dictionary).duplicate(true)
		e1["esp_id"] = "%s:%s" % [personagem, e1.get("nome", "?")]
		if e1.has("catalisador"): e1["catalisador"]["esp_id"] = "%s:%s" % [personagem, e1["catalisador"].get("nome", "?")]
		especiais.append(e1)
	esp = especiais[0] if not especiais.is_empty() else {}
	var nv := Especiais.novo(esp.get("tipo", ""))
	if nv and nv.has_method("preparar"): nv.preparar(self)      # especial que precisa acompanhar o lutador a luta toda
	sombra = Sombra.new(); add_child(sombra)
	var fo := Personagens.folha(personagem)
	boneco = Sprites.Boneco.new(fo["caminho"])
	Passinho.anexar(boneco.folha, fo["caminho"])   # easter egg de Recife (folha extra opcional)
	for extra in ["gancho", "rola"]: Passinho.anexar(boneco.folha, fo["caminho"], extra)
	ppm = boneco.ppm
	add_child(boneco)
	var tom: Color = fo["tom"]
	if tom_alt: tom *= dados.get("tom_alt", Color(0.85, 0.85, 0.85))
	boneco.sprite.modulate = tom
	Skins.vestir(boneco, personagem, jogador, fo)   # roupa escolhida na seleção (skins.gd)
	mat_flash = LuzPropria.vestir(boneco, dados, Skins.de(jogador, personagem))   # contorno, recorte, clarão de acerto e luz própria (scripts/luz_propria.gd)
	set_process(dados.has("aura"))
	if dados.has("aura"): _criar_aura()
	if dados.has("gancho_ar"): _gancho_ar = load(dados["gancho_ar"])
	_preparar_golpes()
	ArmaSolta.preparar(boneco)      # quem arremessa a arma já traz a folha de mãos vazias carregada
	caixas = Node2D.new(); caixas.z_index = 40; add_child(caixas)
	caixas.draw.connect(_desenhar_caixas)
	tocar("idle")
	if dados.has("parceiro"): _chamar_parceiro.call_deferred()

## quem acompanha o lutador (só visual; ex.: o Ollo do Cássio): fica ao lado dele na cena, atrás dos dois lutadores
func _chamar_parceiro() -> void:
	if not is_inside_tree(): return
	var p: Node2D = load(dados["parceiro"]).new()
	p.dono = self
	get_parent().add_child(p)

## Mede no JSON as janelas de acerto de cada golpe (anima substituta incluída) e os tempos da queda.
func _preparar_golpes() -> void:
	estilo = Estilos.de(personagem); gordo = float(dados.get("gordo", 1.0))
	golpes = _montar_golpes(dados.get("golpes", {}), _alcance_de(personagem))
	_preparar_especial()
	var fps := boneco.fps
	queda = Sprites.medir_queda(boneco.anim_de("knockdown"), fps)
	# Morrowen e Grael: no "knockdown" do JSON o corpo dá um mortal e deita de bruços com a cabeça PARA A FRENTE
	# (+0,44 m), ou seja, cai por cima de quem bateu. Os outros deitam com a cabeça para trás. Sem refazer o
	# sprite: nesses dois a queda e o levantar são desenhados espelhados (cabeça para longe do golpe); quando
	# termina de levantar ele vira para o oponente, como em qualquer troca de lado.
	var kd := boneco.anim_de("knockdown")
	if kd.get("nome", "") == "knockdown":
		var ult: Dictionary = kd["quadros"][-1]["ossos"]
		queda_espelhada = (ult.get("head", Vector2.ZERO) as Vector2).x > (ult.get("pelvis", Vector2.ZERO) as Vector2).x + 0.1

## a tabela de golpes na folha que o boneco está usando. proprios: o que muda na tabela GOLPES; passa: quanto o desenho passa do osso (m)
func _montar_golpes(proprios: Dictionary, passa: Dictionary) -> Dictionary:
	var golpes := {}
	var fps := boneco.fps
	for g in GOLPES:
		var d: Dictionary = GOLPES[g].duplicate(true)
		var proprio: Dictionary = proprios.get(g, {})
		for k in proprio:   # chave escrita errado não passa calada
			if not (d.has(k) or k in CHAVES_GOLPE): push_error("%s: chave desconhecida '%s' no golpe %s" % [personagem, k, g])
		var do_estilo: Dictionary = estilo.get("golpes", {}).get(g, {}) if boneco.tem(estilo.get("golpes", {}).get(g, {}).get("anim", "")) else {}
		d.merge(do_estilo, true)
		d.merge(proprio, true)
		if g == "gancho" and not proprio.has("ossos"): d["ossos"] = [golpes["direto"]["osso"]]; d["raio"] = maxf(d["raio"], golpes["direto"]["raio"])
		if estilo.get("levanta", {}).get("golpe", "") == g: d["levanta_min"] = int(estilo["levanta"]["min"])
		if do_estilo.is_empty(): d.merge(_tempos_de(personagem).get(g, {}), true)   # tempos fixos (não mudam se a animação ganhar desenhos)
		d["nome"] = g
		var a := boneco.anim_de(d["anim"])
		var m := Sprites.medir_golpe(a, d["ossos"]) if not a.is_empty() else {}
		if m.is_empty(): m = {"osso": d["ossos"][0], "i0": 3, "i1": 5, "pico": 4}
		if d.has("quadros"): m["i0"] = d["quadros"][0]; m["i1"] = d["quadros"][1]   # golpe que sobe: "mais esticado para a frente" não serve
		d["osso"] = m["osso"]
		d["base"] = PAI_GOLPE.get(d["osso"], d["osso"])
		var alem := float(ALEM_PADRAO["hand" if d["osso"].begins_with("hand") else "foot"])
		alem = maxf(float(passa.get(g, alem)), 0.05)
		d["alem"] = minf(alem, 1.1)
		d["alcance"] = _alcance_px(a, m, d)
		# (18/12) ativo só nos desenhos esticados: do primeiro ao último quadro medido, sem o meio quadro antes
		d["ativo"] = [m["i0"] / fps, (m["i1"] + 1.0) / fps]
		if d.has("ativo_max"): d["ativo"][1] = minf(d["ativo"][1], d["ativo"][0] + float(d["ativo_max"]) / 60.0 * float(d["vel"]))
		# preparação longa demais (ex.: jab que só acerta no quadro 9): acelera só o começo da animação
		d["acel"] = 1.0
		if d.has("prep_max"):
			var prep: float = d["ativo"][0] / d["vel"] * 60.0
			d["acel"] = maxf(1.0, prep / float(d["prep_max"]))
		# alcance custa tempo: cada 7 px além de 95 atrasa a saída do golpe em 1 quadro (a espada do Vaelor e a glaive da Crysse
		# saíam tão depressa quanto um soco e batiam do dobro da distância, então ninguém chegava perto)
		var tarda := float(d.get("prep_min", 0.0))
		if PREP_NORMAL.has(g) and d["alcance"] > ALCANCE_LIVRE:
			var custo := (float(d["alcance"]) - ALCANCE_LIVRE) / PX_POR_QUADRO
			tarda = maxf(tarda, float(PREP_NORMAL[g]) + custo)
			d["recup"] += custo / 60.0   # e quem erra de longe demora a recolher a arma: dá para entrar
		if tarda > 0.0: d["acel"] = minf(d["acel"], d["ativo"][0] / d["vel"] * 60.0 / tarda)
		d["segura"] = (m["i1"] + 0.5) / fps                   # golpe no ar: segura este quadro até o chão
		# volta à guarda: antes o jogo cortava o golpe no meio da volta e pulava para a guarda. Agora os desenhos que
		# restam tocam mais depressa e cabem no mesmo tempo de recuperação
		d["volta"] = 1.0
		d["fim"] = a.get("duracao", 1.0)
		var cabe: float = d["recup"] * d["vel"]
		if cabe > 0.0: d["volta"] = maxf(1.0, (float(d["fim"]) - float(d["ativo"][1])) / cabe)
		d["hitstop"] = HITSTOP.get(d["forca"], 0.08)
		if VANTAGEM.has(g):
			d["vantagem"] = d.get("vant", estilo.get("vant", {}).get(g, VANTAGEM[g]))
		golpes[g] = d
	# repelir: a mesma arma (ou o mesmo punho) do soco forte de cada um, que sai mais depressa
	var rp: Dictionary = golpes["direto"].duplicate(true)
	rp.merge(REPELIR, true); rp["nome"] = "repelir"
	rp["acel"] = maxf(1.0, float(rp["ativo"][0]) / float(rp["vel"]) * 60.0 / REPELIR_PREP)
	rp["volta"] = maxf(1.0, (float(rp["fim"]) - float(rp["ativo"][1])) / (float(rp["recup"]) * float(rp["vel"])))
	rp["hitstop"] = HITSTOP["forte"]
	golpes["repelir"] = rp
	return golpes

## data/tempos_golpes.json: {ID: {golpe: {prep_max, ativo_max (quadros de 60 fps), recup (s)}}}, medido por
## tools/medir_acerto.gd antes de as animações ganharem desenhos de passagem
static var _tempos := {}
static func _tempos_de(id: String) -> Dictionary:
	if _tempos.is_empty() and FileAccess.file_exists("res://data/tempos_golpes.json"):
		var lido = JSON.parse_string(FileAccess.get_file_as_string("res://data/tempos_golpes.json"))
		if lido is Dictionary: _tempos = lido
	return _tempos.get(id, {})

var _recuo_pe := {}   # ação de andar -> metros que o pé de apoio recua por quadro do desenho

## ritmo da animação de andar para o pé de apoio recuar na mesma velocidade em que o corpo avança (o pé não patina)
func _vel_passo(acao: String, px_s: float) -> float:
	if not _recuo_pe.has(acao):
		var soma := 0.0
		var a := boneco.anim_de(acao)
		var qs: Array = a.get("quadros", [])
		for i in qs.size():
			var o: Dictionary = qs[i]["ossos"]
			var o2: Dictionary = qs[(i + 1) % qs.size()]["ossos"]
			if not o.has("foot_l") or not o2.has("foot_r"): soma = 0.0; break
			var pe := "foot_l" if o["foot_l"].y + o2["foot_l"].y < o["foot_r"].y + o2["foot_r"].y else "foot_r"
			soma += absf(o2[pe].x - o[pe].x)
		_recuo_pe[acao] = soma / maxf(1.0, qs.size())
	if _recuo_pe[acao] < 0.01: return 1.2
	return clampf(px_s / ppm / (_recuo_pe[acao] * boneco.fps), 0.7, 2.0)

## até onde (px à frente do nó) a ponta do golpe chega no desenho mais esticado: a CPU usa isto + a frente do
## corpo do oponente para saber se o golpe pega, em vez de distâncias fixas
func _alcance_px(a: Dictionary, m: Dictionary, d: Dictionary) -> float:
	if a.is_empty(): return 60.0
	var melhor := 0.0
	for i in range(int(m["i0"]), int(m["i1"]) + 1):
		var os: Dictionary = a["quadros"][clampi(i, 0, a["quadros"].size() - 1)]["ossos"]
		var o: Vector2 = os.get(d["osso"], Vector2.ZERO)
		var b: Vector2 = os.get(d["base"], o)
		var dirv := o - b
		var ponta := o + (dirv.normalized() * float(d["alem"]) if dirv.length() > 0.01 else Vector2(float(d["alem"]), 0.0))
		melhor = maxf(melhor, ponta.x + float(d["raio"]))
	return melhor * ppm

## quanto o corpo (cápsulas) avança à frente do nó na pose atual, em px (para a CPU medir distâncias reais)
func frente_corpo() -> float:
	var mx := 0.0
	for c in CAPSULAS:
		for k in 2:
			var o := boneco.osso_local(c[k])
			mx = maxf(mx, o.x * olhando + float(c[2]) * gordo)
	return mx * ppm

## o golpe g alcança o oponente agora? (distância entre os nós vs ponta do golpe + frente do corpo dele)
func golpe_alcanca(g: String, folga := 0.0) -> bool:
	if not golpes.has(g) or not oponente: return false
	return absf(oponente.position.x - position.x) <= float(golpes[g]["alcance"]) + oponente.frente_corpo() - folga

static func _alcance_de(id: String) -> Dictionary:
	if _alcances.is_empty():
		var txt := FileAccess.get_file_as_string("res://data/alcance_golpes.json")
		var j = JSON.parse_string(txt) if txt != "" else null
		_alcances = j if j is Dictionary else {"_": {}}
	return _alcances.get(id, {})

## efeito permanente preso a um osso (dados "aura" e "aura_osso"); some junto com o corpo
func _criar_aura() -> void:
	var f := FxEsp.EfeitoCod.new()
	f.nome = dados["aura"]; f.vida = 0.0; f.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_aura = f; add_child(f)

## sons da entrada (dados "sons_entrada": {animação: [[quadro, som, volume], ...]}), tocados quando ela passa por cada quadro
var _q_entrada := -1
var _anim_entrada := ""
func _sons_entrada() -> void:
	var lista: Array = dados["sons_entrada"].get(boneco.nome, [])
	var q := int(boneco.t * boneco.fps)
	if boneco.nome != _anim_entrada or q < _q_entrada:   # começou agora (talvez do meio: o que ficou para trás não toca)
		_anim_entrada = boneco.nome; _q_entrada = q
	for s in lista:
		if s[0] > _q_entrada and s[0] <= q: Som.esp(self, s[1], s[2], 0.0)
	_q_entrada = q

func _process(_dt: float) -> void:
	if _aura == null: return
	if dados.has("sons_entrada"): _sons_entrada()
	_aura.visible = boneco.visible
	_aura.scale.x = olhando
	_aura.position = (posicao_osso(dados.get("aura_osso", "head")) - position).round()

## Tempos de cada especial lidos dos eventos da animação ("lancar", "reaparece", "fim_investida"), o osso de
## onde o efeito sai e, para investida/teleporte/passo, a janela de acerto. Guardado em _prep[i].
func _preparar_especial() -> void:
	_prep = []
	for e in especiais:
		var m := _medir_especial(e)
		if e.has("catalisador"): m["catalisador"] = _medir_especial(e["catalisador"])
		_prep.append(m)
	if not _prep.is_empty(): _aplicar_prep(_prep[0])

func _medir_especial(e: Dictionary) -> Dictionary:
	var fps := boneco.fps
	var nome_a: String = e.get("anim", "special")
	var a := boneco.anim_de(nome_a)
	var n: int = a.get("quadros", []).size()
	var ev: Dictionary = a.get("evento", {}) if a.get("nome", "") == nome_a else {}
	var dur: float = a.get("duracao", 0.8)
	var i_lancar := int(ev.get("lancar", int(n * 0.4)))
	var r := {}
	r["t_lancar"] = (float(i_lancar) + 0.5) / fps if ev.has("lancar") else dur * 0.4
	var tipo: String = e.get("tipo", "reto")
	# osso de saída: "auto" = a mão mais à frente no quadro do lançamento
	var ol: String = e.get("osso_lancar", "auto")
	if ol == "auto":
		ol = "hand_r"
		if n > 0:
			var q: Dictionary = a["quadros"][clampi(i_lancar, 0, n - 1)]["ossos"]
			if (q.get("hand_l", Vector2.ZERO) as Vector2).x > (q.get("hand_r", Vector2.ZERO) as Vector2).x: ol = "hand_l"
	r["osso"] = ol
	var g := Projetil.golpe_de(e, false)
	g["raio"] = float(e.get("raio_golpe", e.get("raio", 0.2) if tipo == "investida" else 0.2))
	g["hitstop"] = float(e.get("hitstop", HITSTOP["especial"]))
	# velocidade da animação: "saida_s" = segundos até o golpe sair
	var va := float(e.get("vel_anim", 1.2))
	if e.has("saida_s"): va = clampf(float(r["t_lancar"]) / maxf(0.03, float(e["saida_s"])), 0.5, 4.0)
	r["vel"] = va
	r["inv_fim"] = 0.6
	r["t_reap"] = float(r["t_lancar"]) + 0.25
	r["janela"] = [0.0, 0.0]
	if tipo == "investida":
		var jan := float(e.get("janela", 0.32))
		if ev.has("fim_investida"): jan = maxf(0.05, (float(ev["fim_investida"]) + 0.5) / fps - float(r["t_lancar"]))
		r["inv_fim"] = float(r["t_lancar"]) + jan
	elif tipo in ["teleporte", "passo"]:
		var i_reap := int(ev.get("reaparece", i_lancar + 4))
		i_reap = clampi(i_reap, mini(i_lancar + 1, n - 1), maxi(n - 1, 0))
		r["t_reap"] = (float(i_reap) + 0.5) / fps if n > 0 else float(r["t_lancar"]) + 0.25
		# janela do golpe: mede só nos quadros depois de reaparecer
		r["janela"] = [r["t_reap"], float(r["t_reap"]) + 0.25]
		if n - i_reap >= 2:
			var resto := {"quadros": (a["quadros"] as Array).slice(i_reap)}
			var cand: Array = e.get("ossos", ["hand_l", "hand_r", "foot_r", "foot_l"])
			var m := Sprites.medir_golpe(resto, cand)
			if not m.is_empty():
				g["osso"] = m["osso"]
				r["janela"] = [(i_reap + m["i0"]) / fps, (i_reap + m["i1"] + 1.0) / fps]
		if not g.has("osso"): g["osso"] = "hand_r"
	r["golpe"] = g
	return r

func _aplicar_prep(r: Dictionary) -> void:
	t_lancar = r["t_lancar"]; osso_lancar = r["osso"]; golpe_esp = r["golpe"]
	_inv_t_fim = r["inv_fim"]; t_reaparece = r["t_reap"]; janela_esp = r["janela"]

func tocar(nome: String, velocidade := 1.0, reiniciar := false, depois := "") -> void:
	boneco.tocar(nome, velocidade, reiniciar, depois)

func no_ar() -> bool:
	return estado in ["pulo", "queda"]

func atacando() -> bool:
	return estado in ["golpe", "especial"] or (estado == "pulo" and not golpe.is_empty())

## altura do golpe em andamento (para a CPU escolher a defesa)
func altura_golpe() -> String:
	if estado == "especial": return esp.get("altura", "medio")
	return golpe.get("altura", "medio")

# ---------------- entrada ----------------
func _entrada() -> Dictionary:
	var e: Dictionary
	if ia: e = ia.decidir(self)
	else: e = CONTROLES.ler(jogador)
	if not controle or estado in ["nocaute", "vitoria"]:
		e = {"x": 0.0, "y": 0.0}
	ultima = e
	return e

## direção em notação numpad relativa a quem estou olhando (6 = frente, 4 = trás, 2 = baixo, 8 = cima)
func _direcao(e: Dictionary) -> int:
	var fx: float = e.get("x", 0.0) * olhando
	var y: float = e.get("y", 0.0)
	var col := 1 if fx < -0.4 else (3 if fx > 0.4 else 2)
	var lin := 0 if y > 0.4 else (6 if y < -0.4 else 3)
	return lin + col

func _registrar(e: Dictionary) -> void:
	var d := _direcao(e)
	if _hist.is_empty() or _hist[-1][1] != d:
		_hist.append([_relogio, d])
		if _hist.size() > 24: _hist.pop_front()
		var n := _hist.size()
		if d in [4, 6] and n >= 3 and _hist[n - 2][1] == 5 and _hist[n - 3][1] == d and _relogio - float(_hist[n - 3][0]) <= DUPLO_TOQUE:
			_pede_arranque = 1 if d == 6 else -1; _pede_t = _relogio
		if d >= 7: _sobe_t = _relogio
		if d in [1, 4]:
			if n < 2 or _hist[n - 2][1] not in [1, 4]: _tras_desde = _relogio
		elif n >= 2 and _hist[n - 2][1] in [1, 4]: _tras_fim = _relogio
	if e.has("arranque"): _pede_arranque = int(e["arranque"]); _pede_t = _relogio
	for g in ["gancho", "agarrao", "chute_alto", "chute", "direto", "jab"]:
		if e.get(g, false):
			_buf = g; _buf_t = _relogio; _buf_baixo = float(e.get("y", 0.0)) > 0.5
			_t_aperto[g] = _relogio
			if not _hist.is_empty() and _hist[-1].size() < 3: _hist[-1].append(true)   # esta direção já serviu para um golpe
	if e.get("especial", false):
		_buf = "esp1"; _buf_t = _relogio
	if e.get("especial2", false):
		_buf = "esp2"; _buf_t = _relogio
	if e.has("forca"): _cpu_forca = e["forca"]

## (18/12) Comandos dos especiais, em notação numpad relativa (6 = frente). Cada um é lido de trás para a frente
## no histórico de direções, pulando entradas que não casam (tolerante a passar por outras direções), com limite
## de tempo: cada entrada visitada precisa ter acabado há no máximo "janela" s. Ordem de prioridade quando dois
## casam com o mesmo botão: meia-volta > shoryuken > meia-lua > baixo-baixo.
const COMANDOS := {
	"hcf": {"seq": [[6], [2, 1, 3], [4]], "janela": 0.7, "prio": 4},     # ← ↙ ↓ ↘ → (as diagonais são opcionais)
	"dp":  {"seq": [[3], [2, 1], [6]], "janela": 0.4, "prio": 3},         # → ↓ ↘
	"qcf": {"seq": [[6], [3], [2]], "janela": 0.4, "prio": 2},            # ↓ ↘ →
	"qcb": {"seq": [[4], [1], [2]], "janela": 0.4, "prio": 2},            # ↓ ↙ ←
	"qcb_seco": {"seq": [[4], [2]], "janela": 0.2, "prio": 2},            # ↓ ← sem passar pela diagonal (só quem tem "sem_diagonal")
	"dd":  {"seq": [[2], [4, 5, 6, 7, 8, 9], [1, 2, 3]], "janela": 0.34, "prio": 1},   # ↓ (solta) ↓
}

func _comando(nome: String) -> bool:
	var c: Dictionary = COMANDOS.get(nome, {})
	if c.is_empty(): return false
	var procura: Array = c["seq"]
	var etapa := 0
	var fim_entrada := _relogio
	var visitadas := 0
	for i in range(_hist.size() - 1, -1, -1):
		var h: Array = _hist[i]
		if _relogio - fim_entrada > float(c["janela"]): break
		# ↓+soco e depois ↓+soco forte são dois golpes, não um "↓↓": o ↓ do primeiro não conta de novo
		var gasto := nome == "dd" and etapa == 2 and h.size() > 2
		if h[1] in procura[etapa] and not gasto:
			etapa += 1
			if etapa == procura.size(): return true
		elif etapa == 0 and visitadas >= 1:
			return false   # a última direção do comando tem que ser a atual ou a anterior (soltou o direcional)
		visitadas += 1
		fim_entrada = h[0]
	return false

## qual especial o botão pede agora (índice em especiais) ou -1. "esp1"/"esp2" = botão direto (CPU)
func _especial_pedido(b: String, no_ar_ := false) -> int:
	if b == "": return -1
	if b.begins_with("esp"):
		var k := int(b.substr(3)) - 1
		if k < 0 or k >= especiais.size(): return -1
		forca_esp = _cpu_forca if _cpu_forca != "" else "forte"
		return k
	var tipo_b := "P" if b in ["jab", "direto"] else ("K" if b in ["chute", "chute_alto"] else "")
	if tipo_b == "": return -1
	var melhor := -1; var prio := -1
	for k in especiais.size():
		var e: Dictionary = especiais[k]
		if e.get("botao", "P") != tipo_b: continue
		if no_ar_ and not e.get("no_ar", false) and not EspAster.pode_voltar(self, k): continue
		var cm: String = e.get("comando", "qcf")
		var pr := int(COMANDOS.get(cm, {}).get("prio", 0))
		if pr > prio and (_comando(cm) or (e.get("sem_diagonal", false) and _comando(cm + "_seco"))): melhor = k; prio = pr
		# comando antigo do agarrão (← ↙ ↓ ↘ →): só vale perto. De longe ele roubava a meia-lua para a frente de quem vinha recuando
		elif e.has("comando_perto") and prio < 4 and oponente and absf(oponente.position.x - position.x) <= float(e["alcance"]) + float(e.get("passo", 0.0)) \
				and _comando(e["comando_perto"]): melhor = k; prio = 4
	if melhor >= 0:
		if float(espera_uso.get(melhor, 0.0)) > 0.0: _negado[melhor] = _relogio
		forca_esp = "fraco" if b in ["jab", "chute"] else "forte"
		var outro := "direto" if b == "jab" else ("jab" if b == "direto" else "")
		if outro != "" and _relogio - float(_t_aperto.get(outro, -9.0)) <= 0.07: forca_esp = "ambos"
	return melhor

## especiais que não fecham sequência: armadilha, contra-ataque, armadura e agarrão de comando
const NAO_LIGA := ["semente", "grade", "espelho", "lanterna", "forja", "armadura", "bolso", "thor_queda", "kobar_dobra", "ilvar_flecha", "ilvar_eco", "zahrak_poco", "aster_ponto", "orlo_jarro", "vigia_gavetas", "vigia_apaga", "colosso_fogo", "colosso_placas", "peregrino_passo", "peregrino_passos", "porteiro_chave", "porteiro_arcos", "serpente_costura", "serpente_onda", "mae_troca", "mae_raizes"]

## o especial k, emendado neste golpe, chega antes de o rival sair do atordoamento? (é assim que a CPU fecha a sequência)
func especial_liga(k: int) -> bool:
	if not oponente or oponente.estado != "atordoado" or contato_golpe != "acertou" or not pode_especial(k): return false
	if golpe.get("forca", "") != "fraco" and golpe_nome not in estilo.get("cancela", []): return false
	var e: Dictionary = especiais[k]
	if e.get("tipo", "") in NAO_LIGA or absf(oponente.position.x - position.x) > maxf(70.0, float(e.get("alcance", 0.0))): return false
	var resta := oponente.duracao_estado - oponente.tempo_estado + oponente.congelado - congelado
	return float(_prep[k]["t_lancar"]) / float(_prep[k]["vel"]) / PRESSA + 0.04 <= resta

## o especial k pode sair agora? (Grael calou, espera entre usos, um projétil por lado)
func pode_especial(k: int) -> bool:
	if k < 0 or k >= especiais.size(): return false
	if sem_especial_t > 0.0 or float(espera_uso.get(k, 0.0)) > 0.0: return false
	var e: Dictionary = especiais[k]
	if e.has("catalisador") and frascos >= 3: e = e["catalisador"]
	var slot: String = e.get("slot", "")
	if slot == "" and e.get("tipo", "reto") in ["reto", "rasteiro", "arco", "onda", "nuvem", "quique", "fisga", "pilar"]:
		slot = "projetil"   # especial antigo (chefe)
	if slot == "projetil" and projetil != null and is_instance_valid(projetil): return false
	return true

func tempo_recarga(k: int) -> float: return maxf(RECARGA, float(especiais[k].get("espera_uso", 0.0)))

## para o placar: de 0 (acabou de usar) a 1 (pronto) em cada especial, e se o jogador acabou de pedir antes da hora
func recargas() -> Array:
	var r := []
	for k in especiais.size():
		r.append([1.0 - clampf(float(espera_uso.get(k, 0.0)) / tempo_recarga(k), 0.0, 1.0), _relogio - float(_negado.get(k, -9.0)) < 0.3])
	return r

func _botao() -> String:
	if _buf != "" and _relogio - _buf_t <= BUFFER_BOTAO:
		return _buf
	return ""

func _consumir() -> void:
	_buf = ""; _buf_baixo = false

# ---------------- lógica ----------------
func _physics_process(dt: float) -> void:
	_quadro = Engine.get_physics_frames()
	# acerto que chegou antes de eu rodar: se não estou golpeando, apanho já (como sempre foi); se estou, meu
	# golpe ainda tem este quadro para encostar também (troca) e o acerto entra no fim do passo
	if not _pendente.is_empty() and not atacando(): _aplicar_pendente()
	_passo(dt)
	_aplicar_pendente()

func _passo(dt: float) -> void:
	if soak: _vigiar(dt)
	if congelado > 0.0:
		congelado -= dt
		_registrar(_entrada())   # apertos durante o hitstop ficam no buffer
		_atualizar_visual()
		return
	_relogio += dt
	var dt_mundo := dt
	if estado == "especial" and _pressa > 1.0:
		if lancado or ja_acertou or tempo_estado > 0.8: _pressa = 1.0
		else: dt *= _pressa
	tempo_estado += dt
	if sem_especial_t > 0.0: sem_especial_t -= dt
	if lento_t > 0.0: lento_t -= dt
	if estado in ["atordoado", "defendendo", "preso", "agarrado", "queda"]: _livre_t = 0.0
	elif estado in ["caido", "levantando", "rolando"]: _livre_t = 9.0
	else: _livre_t += dt
	for d: int in _arr_espera: _arr_espera[d] = maxf(0.0, _arr_espera[d] - dt)
	for k in espera_uso: espera_uso[k] = maxf(0.0, float(espera_uso[k]) - dt)
	if estado == "defendendo": _t_sem_defender = 0.0
	else:
		_t_sem_defender += dt
		if _t_sem_defender > 1.2: guarda = minf(GUARDA_MAX, guarda + dt * 25.0)
	flash = maxf(0.0, flash - dt * 10.0)
	boneco.avancar(dt)
	var dt_esp := dt
	dt = dt_mundo
	var e := _entrada()
	_registrar(e)
	if _quer_comemorar and estado in ["parado", "andando", "agachado", "pouso"]:
		_quer_comemorar = false
		estado = "vitoria"; agachado = false
		tocar("victory", 1.0, true)
		_fx(dados.get("fx_vitoria", ""), Vector2(position.x, 0.0), 21, 3.5)
		Passinho.observar(self)   # easter egg: ← → ← → + chute em até 5 s faz o passinho
	match estado:
		"parado", "andando", "agachado":
			_neutro(e, dt)
		"pouso":
			_virar_pro_oponente()
			if tempo_estado >= duracao_estado: _neutro(e, dt)
		"arranque":
			_arranque(e, dt)
		"pulo":
			_no_ar(e, dt)
		"golpe":
			if boneco.t > golpe["ativo"][1]: boneco.vel = float(golpe["vel"]) * float(golpe["volta"])
			elif boneco.t >= golpe["ativo"][0]: boneco.vel = golpe["vel"]
			_checar_acerto()
			if golpe_nome == "repelir": _repelindo(dt)
			if not _emendar() and boneco.t >= golpe["fim"]:
				_neutro(e, dt, true)
		"especial":
			if Especiais.proprio(esp):
				var r := Especiais.passo(self, dt_esp)
				if ef.get("fase", "") != _fase_som: _fase_som = ef.get("fase", ""); Som.fase(self, esp.get("tipo", ""), _fase_som)
				if r == 1 and estado == "especial":
					_limpar_especial()
					_neutro(e, dt, true)
			else:
				_especial(dt_esp)
				if estado == "especial" and (boneco.t >= boneco.duracao() or not boneco.tocando()):
					_limpar_especial()
					_neutro(e, dt, true)
		"preso":
			if preso_tipo == "raiz_ar":
				vel = Vector2.ZERO   # seguro no ar pelas raízes
			if tempo_estado >= duracao_estado:
				_soltar_preso(e, dt)
		"agarrao":
			_agarrao(e)
		"agarrado":   # quem agarrou conduz (ver _agarrao); trava de segurança se ele sumir do agarrão
			if not is_instance_valid(agarrado_por) or agarrado_por.estado not in ["agarrao", "especial"] \
					or tempo_estado > (1.7 if agarrado_por.estado == "especial" else 0.8):
				agarrado_por = null; boneco.t_max = -1.0
				_neutro(e, dt, true)
		"atordoado", "defendendo":
			if estado == "defendendo" and _pede_repelir(e): _repelir()
			elif tempo_estado >= duracao_estado:
				_neutro(e, dt, true)
		"queda":
			vel.y += GRAVIDADE * dt
			position += vel * dt
			if position.y >= 0.0 and vel.y > 0.0:
				position.y = 0.0; vel = Vector2.ZERO
				boneco.t_max = -1.0
				empurrao = signf(empurrao) * 50.0
				estado = "nocaute" if vida <= 0.0 else "caido"
				invencivel = true
				tempo_estado = 0.0
				boneco.t = maxf(boneco.t, queda["t_deitado"] - 0.14)
		"caido", "nocaute":
			if not _deitou and boneco.t >= queda["t_deitado"] - 0.07:
				_deitou = true; _t_deitado_real = tempo_estado
				caiu_no_chao.emit(self)
			# levantar rápido: segurar cima ou apertar um botão ao tocar o chão
			var pressa: bool = float(e.get("y", 0.0)) < -0.5 or e.get("rapido", false) or _botao() != "" or _pede_rolar(e)
			if estado == "caido" and _deitou and tempo_estado - _t_deitado_real > (0.14 if pressa else 0.42):
				_consumir()
				if _pede_rolar(e): _rolar()
				else: _levantar()
		"rolando":
			_rolando(e, dt)
		"levantando":
			if boneco.t >= boneco.duracao() or tempo_estado >= duracao_estado:
				invencivel = false
				# a queda e o levantar de alguns personagens arrastam o corpo para trás (grael -1,31 m, morrowen
				# -1,23 m, odrane -0,68 m: o "desloc_final" do JSON). Passa esse deslocamento para o nó, senão o
				# corpo "teletransporta" de volta para a posição antiga quando a pose em pé começa.
				var antes := boneco.position.x + boneco.osso_local("pelvis").x * ppm
				boneco.olhando = olhando   # desfaz o espelho da queda (queda_espelhada)
				_neutro(e, dt, true)
				boneco.position.x = 0.0
				var x0 := position.x
				var desloc := antes - boneco.osso_local("pelvis").x * ppm
				# levantar indo na direção do oponente (queda espelhada): para a 50 px dele, nunca passa para o outro lado
				if oponente:
					var lado := signf(oponente.position.x - position.x)
					if desloc * lado > 0.0:
						desloc = lado * minf(absf(desloc), maxf(0.0, absf(oponente.position.x - position.x) - 50.0))
				position.x += desloc
				_limitar()
				if soak: print("[soak] f=%d %s(%s) levantou: no %.1f -> %.1f, bacia %.1f -> %.1f" % [Engine.get_physics_frames(), personagem, name, x0, position.x, x0 + antes, posicao_osso("pelvis").x])
	# deslize no chão (recuo de quem apanha e de quem bate)
	if not no_ar() and empurrao != 0.0:
		position.x += empurrao * dt
		empurrao = move_toward(empurrao, 0.0, dt * ATRITO)
	_limitar()
	_manter_corpo_na_arena()
	_atualizar_visual()

## Deitado/caindo/levantando o corpo pode ficar longe do nó (ver "levantando"); encostado na parede ele seria
## desenhado fora da arena. Desloca só o desenho (boneco) para dentro; em pé o desenho volta ao nó.
func _manter_corpo_na_arena() -> void:
	if estado not in ["queda", "caido", "nocaute", "levantando", "rolando"]:
		if boneco.position.x != 0.0: boneco.position.x = 0.0
		return
	var mn := INF; var mx := -INF
	for o in OSSOS_EXTREMOS:
		var x := boneco.osso_local(o).x * ppm
		mn = minf(mn, x); mx = maxf(mx, x)
	var c := 0.0
	# queda espelhada: o levantar engatinha na direção do oponente; a bacia para a 50 px dele (não entra no corpo
	# do outro nem passa para o outro lado; o resto do caminho vira levantar no lugar)
	if estado == "levantando" and queda_espelhada and oponente:
		var lado := signf(oponente.position.x - position.x)
		var pel := position.x + boneco.osso_local("pelvis").x * ppm
		var passou := (pel - (oponente.position.x - lado * 50.0)) * lado
		if lado != 0.0 and passou > 0.0: c = -lado * passou
	var lim := limite_x + 14.0
	if position.x + c + mx > lim: c = lim - (position.x + mx)
	elif position.x + c + mn < -lim: c = -lim - (position.x + mn)
	boneco.position.x = roundf(c)

## vigia do --soak (só leitura): estado preso, invencibilidade fora de hora, fora da arena, sobreposição
func _vigiar(dt: float) -> void:
	_soak_quadro += 1
	if estado != _soak_estado:
		_soak_estado = estado; _soak_t = 0.0
	_soak_t += dt
	var lim := {"agarrao": 1.5, "agarrado": 1.5, "pulo": 2.0, "arranque": 0.6, "queda": 3.0, "golpe": 2.0, "especial": 3.0, "atordoado": 2.0, "defendendo": 2.0,
		"caido": 4.0, "levantando": 3.0, "rolando": 1.5, "pouso": 1.0, "preso": 1.5}
	if lim.has(estado) and _soak_t > lim[estado]: _aviso("preso em '%s' %.1fs (congelado=%.2f t=%.2f anim=%s)" % [estado, _soak_t, congelado, boneco.t, boneco.nome])
	if invencivel and estado in ["parado", "andando", "agachado", "golpe", "pulo", "pouso", "atordoado", "defendendo"] and golpe_nome != "repelir":
		_aviso("invencivel em '%s'" % estado)
	if oculto and estado != "especial": _aviso("oculto em '%s'" % estado)
	if not boneco.visible and estado != "especial": _aviso("invisivel em '%s'" % estado)
	var pel := posicao_osso("pelvis").x
	if absf(position.x) > limite_x + 0.5: _aviso("no fora do limite x=%.1f" % position.x)
	if absf(pel) > 480.0: _aviso("corpo fora da arena pelvis_x=%.1f no=%.1f estado=%s anim=%s t=%.2f" % [pel, position.x, estado, boneco.nome, boneco.t])
	if oponente and jogador == 1 and not oculto and not oponente.oculto and absf(position.y - oponente.position.y) < 30.0:
		var d := absf(position.x - oponente.position.x)
		_soak_junto = _soak_junto + 1 if d < 30.0 else 0
		if _soak_junto > 6: _aviso("sobrepostos d=%.1f (%s x %s)" % [d, estado, oponente.estado])

func _aviso(txt: String) -> void:
	var chave := txt.substr(0, 18) + estado
	var ult: int = _soak_avisos.get(chave, -999999)
	if _soak_quadro - ult < 120: return   # no máximo um aviso igual a cada 2 s
	_soak_avisos[chave] = _soak_quadro
	print("[soak] f=%d %s(%s) %s" % [Engine.get_physics_frames(), personagem, name, txt])

func _limitar() -> void:
	position.x = clampf(position.x, -limite_x, limite_x)
	if oponente:
		position.x = clampf(position.x, oponente.position.x - distancia_max, oponente.position.x + distancia_max)

func _virar_pro_oponente() -> void:
	if not oponente or no_ar(): return
	var dx := oponente.position.x - position.x
	if absf(dx) < 2.0: return
	var novo := 1 if dx > 0 else -1
	if novo != olhando:
		olhando = novo
		boneco.olhando = olhando

## em pé/andando/agachado (ou voltando para lá): decide o que fazer com a entrada
func _neutro(e: Dictionary, dt: float, voltando := false) -> void:
	corrente = 0; jabs = 0; _usados = []; _levantou = false; sofridos = 0
	if voltando:
		golpe = {}; golpe_nome = ""; tempo_estado = 0.0
		if estado != "agachado": estado = "parado"
	_virar_pro_oponente()
	var fx: float = e.get("x", 0.0) * olhando
	var baixo: bool = e.get("y", 0.0) > 0.5
	var cima: bool = e.get("y", 0.0) < -0.5
	var b := _botao()
	var si := _especial_pedido(b)
	if si >= 0:
		_consumir()
		if pode_especial(si):
			_comecar_especial(si); return
		if b.begins_with("esp"): b = ""
	elif b.begins_with("esp"): _consumir(); b = ""
	if b == "agarrao" or (b == "direto" and not baixo and not _buf_baixo and absf(fx) > 0.3 and _pode_agarrar()):
		_consumir(); _comecar_agarrao(); return
	if b == "chute_alto" and not baixo and fx > 0.3:
		_consumir(); _salto_alto(); return
	if b != "" and b != "especial":
		var era_baixo := _buf_baixo
		_consumir()
		if baixo or era_baixo or b == "gancho": _comecar_golpe(_agachado(b))
		else: _comecar_golpe(b)
		return
	if _pede_arranque != 0:
		var ad := _pede_arranque; _pede_arranque = 0
		if _relogio - _pede_t < 0.1 and not baixo and not cima and _arr_espera[ad] <= 0.0 and lento_t <= 0.0:
			_arrancar(ad); return
	if cima:
		_pular(0 if absf(fx) < 0.3 else int(signf(fx)))
		return
	var defende := fx < -0.3 and _ameacado()
	if baixo:
		if estado != "agachado" or voltando:
			var desceu := estado == "agachado" or agachado
			estado = "agachado"; agachado = true; tempo_estado = 0.0
			if not desceu and boneco.tem("crouch_down"): tocar("crouch_down", 1.5, true, "crouch")
		if defende: tocar("crouch_block")
		elif boneco.pedido != "crouch_down" or not boneco.tocando(): tocar("crouch")
		return
	if agachado and boneco.tem("crouch_up"): tocar("crouch_up", 1.5, true)   # estica as pernas antes da guarda (só o desenho: já pode agir)
	agachado = false
	if defende:
		estado = "parado"; tocar("block")
		return
	var subindo := boneco.nome == "crouch_up" and boneco.tocando()
	if absf(fx) > 0.3:
		estado = "andando"
		var frente := fx > 0.0
		var px_s := (VEL_FRENTE if frente else VEL_TRAS) * float(dados.get("vel_andar", 1.0)) * (0.5 if lento_t > 0.0 else 1.0)
		position.x += olhando * (1.0 if frente else -1.0) * px_s * dt
		var acao := "walk_fwd" if frente else "walk_back"
		if not subindo: tocar(acao, _vel_passo(acao, px_s))
	else:
		estado = "parado"
		# "entrada" nos dados: deixa a "intro" tocar até o fim antes do round (sem isto a guarda entra por cima no 1º quadro)
		if not controle and boneco.nome == "intro" and dados.get("entrada", false): return
		if not subindo: tocar("idle")

## qual golpe sai com "baixo" + botão
func _agachado(b: String) -> String:
	if b in ["direto", "gancho"] and boneco.tem("gancho"): return "gancho"
	return "soco_baixo" if b in ["jab", "direto", "gancho"] else "rasteira"

## o oponente está golpeando por perto (ou um projétil dele vem aí): segurar "trás" já mostra a defesa
func _ameacado() -> bool:
	if ameaca_projetil: return true
	if not oponente: return false
	return oponente.atacando() and absf(oponente.position.x - position.x) < 150.0

func _arrancar(dir: int, emendado := false) -> void:
	estado = "arranque"; agachado = false; tempo_estado = 0.0
	golpe = {}; golpe_nome = ""
	_arr_dir = dir; _arr_ant = 0.0
	var a: Array = (ARRANQUE_PASSO if emendado else ARRANQUE)[dir]
	_arr_dist = float(a[0]) * float(estilo.get("arranque", 1.0)); duracao_estado = a[1]
	_arr_espera[dir] = ARRANQUE_ESPERA[dir]
	invencivel = dir < 0 and float(estilo.get("esquiva", 0.0)) > 0.0
	var acao := "dash_fwd" if dir > 0 else "dash_back"
	tocar(acao, boneco.anim_de(acao).get("duracao", 0.3) / duracao_estado if boneco.tem(acao) else 2.2, true)
	Som.tocar("golpes/arranque", 0.0, 0.1, position.x)
	arrancou.emit(self, dir)

## avança (ou recua) rápido e freando; para a frente já dá para sair golpeando ou agarrando na metade do caminho
func _arranque(e: Dictionary, dt: float) -> void:
	var k := clampf(tempo_estado / duracao_estado, 0.0, 1.0)
	var anda := 1.0 - (1.0 - k) * (1.0 - k)
	position.x += olhando * _arr_dir * (anda - _arr_ant) * _arr_dist
	_arr_ant = anda
	if invencivel and tempo_estado >= float(estilo.get("esquiva", 0.0)): invencivel = false
	if k >= 1.0 or (_arr_dir > 0 and tempo_estado > 0.09 and _botao() != ""):
		invencivel = false
		_neutro(e, dt, true)

func _pular(dir: int) -> void:
	var do_chao := agachado and boneco.tem("jump_baixo")   # as pernas esticam já subindo
	estado = "pulo"; agachado = false; tempo_estado = 0.0
	golpe = {}; golpe_nome = ""; ataque_ar_usado = false
	Som.tocar("golpes/pulo", 0.0, 0.08, position.x)
	var vx := 0.0
	if dir > 0: vx = VX_PULO * olhando
	elif dir < 0: vx = -VX_PULO_TRAS * olhando
	vel = Vector2(vx, -VEL_PULO)
	var a := boneco.anim_de("jump")
	var v := 1.0
	if a.get("nome", "") == "jump": v = a["duracao"] / PULO_TEMPO
	tocar("jump_baixo" if do_chao else "jump", v, true)

func _no_ar(e: Dictionary, dt: float) -> void:
	if _gancho_ar: _gancho_ar.no_ar(self, e, dt)   # (20/12) ex.: planar (esp_tisne.gd: func no_ar(l, e, dt))
	vel.y += GRAVIDADE * dt
	position += vel * dt
	if golpe.is_empty() and not ataque_ar_usado:
		var b := _botao()
		var si := _especial_pedido(b, true)
		if si >= 0 and pode_especial(si) and (especiais[si].get("no_ar", false) or EspAster.pode_voltar(self, si)) and position.y < -12.0:
			_consumir(); _comecar_especial(si); return
		if b.begins_with("esp"): _consumir(); b = ""
		if b in ["jab", "direto", "chute", "chute_alto"]:
			_consumir()
			_comecar_golpe("soco_ar" if b in ["jab", "direto"] else "chute_ar")
	elif not golpe.is_empty():
		if boneco.t >= golpe["ativo"][0] and not golpe.get("salto", false): boneco.vel = golpe["vel"]
		_checar_acerto()
	if position.y >= 0.0 and vel.y > 0.0:
		position.y = 0.0; vel = Vector2.ZERO
		var bateu := not golpe.is_empty()
		var salto: bool = golpe.get("salto", false)
		golpe = {}; golpe_nome = ""
		estado = "pouso"; tempo_estado = 0.0
		duracao_estado = 0.1 if bateu else 0.05
		if salto: duracao_estado = 0.12 if ja_acertou else 0.22
		if boneco.tem("crouch_up"):   # os joelhos amortecem a chegada (mais fundo depois de um golpe)
			tocar("crouch_up", 1.4, true)
			if not bateu: boneco.ir(1.0 / boneco.fps)
		else: tocar("idle", 1.0, true)
		pousou.emit(self)
		_virar_pro_oponente()

## golpes em que o atual pode emendar agora (cadeias do estilo). A CPU também lê daqui.
func emendas() -> Array:
	if contato_golpe == "" or golpe.is_empty() or corrente >= SEQUENCIA_MAX: return []
	if contato_golpe == "defendeu" and oponente and oponente._repete >= REPETE_MAX: return []   # repetição defendida: acabou a vez
	if boneco.t > float(golpe["ativo"][1]) + EMENDA_JANELA * float(golpe["vel"]): return []
	var fraco: bool = golpe.get("forca", "") == "fraco"
	if contato_golpe != "acertou" and not (fraco and estilo.get("na_defesa", false)): return []
	var r := []
	for g in estilo.get("cadeias", {}).get(golpe_nome, []):
		if contato_golpe != "acertou" and golpes[g].get("forca", "") != "fraco": continue
		if g == "jab" and jabs < JABS_SEGUIDOS: r.append(g)
		elif g != "jab" and g not in _usados: r.append(g)
	return r

## emenda: golpe que encostou vira outro (cadeias do estilo) ou, se for fraco, um especial (acertou ou foi defendido).
## Só enquanto o golpe está esticado e um instante depois. Se levantou o rival, segurar cima pula atrás dele.
func _emendar() -> bool:
	if contato_golpe == "" or not controle: return false
	if boneco.t > float(golpe["ativo"][1]) + EMENDA_JANELA * float(golpe["vel"]): return false
	if _levantou and (float(ultima.get("y", 0.0)) < -0.5 or _relogio - _sobe_t <= BUFFER_BOTAO):
		_levantou = false; corrente += 1
		_virar_pro_oponente()
		_pular(1)
		if oponente:   # sobe atrás dele: mira chegar à distância do soco no alto do pulo
			var quando := 0.34
			var alvo := oponente.position.x + oponente.vel.x * quando - olhando * 26.0
			vel.x = olhando * clampf((alvo - position.x) * olhando / quando, 20.0, 240.0)
		return true
	# passo do estilo: golpe que encostou continua num arranque (para dentro: Kali, Lança; para fora: Esgrima).
	# Para dentro, se o rival defendeu ou já é repetição (RESPIRO), só com a espera do arranque zerada: senão ele nunca saía da defesa
	if _pede_arranque != 0 and _pede_arranque == int(estilo.get("passo", 0)) and _relogio - _pede_t < 0.14 and corrente < SEQUENCIA_MAX \
			and (_pede_arranque < 0 or (contato_golpe == "acertou" and oponente and oponente._repete < 1) or _arr_espera[1] <= 0.0):
		var ad := _pede_arranque; _pede_arranque = 0
		corrente += 1
		_arrancar(ad, true)
		return true
	# pulo do estilo (Kung Fu): golpe fraco que encostou vira pulo para a frente
	if estilo.get("pula", false) and golpe.get("forca", "") == "fraco" and _relogio - _sobe_t <= BUFFER_BOTAO:
		_sobe_t = -9.0; _pular(1); return true
	var b := _botao()
	if b == "": return false
	var si := _especial_pedido(b)
	if si >= 0 and pode_especial(si) and (golpe.get("forca", "") == "fraco" or golpe_nome in estilo.get("cancela", []) or EspAster.pode_voltar(self, si)):
		_consumir()
		var pegou_e := contato_golpe == "acertou"
		golpe = {}; golpe_nome = ""; corrente += 1
		_virar_pro_oponente()
		_comecar_especial(si)
		if pegou_e: _pressa = PRESSA
		return true
	if b.begins_with("esp"): return false
	if b == "gancho" or ((float(ultima.get("y", 0.0)) > 0.5 or _buf_baixo) and b != "agarrao"): b = _agachado(b)
	if b not in emendas(): return false
	_consumir()
	corrente += 1
	_virar_pro_oponente()
	var pegou := contato_golpe == "acertou"
	_comecar_golpe(b)
	# emendado, o golpe sai com menos preparação: chega antes de o rival se recuperar (até 1,9x; o impacto não muda)
	if pegou and oponente and oponente.estado == "atordoado":
		var resta := oponente.duracao_estado - oponente.tempo_estado + oponente.congelado - congelado - 0.05
		var leva := float(golpe["ativo"][0]) / boneco.vel
		if leva > resta: boneco.vel *= clampf(leva / maxf(resta, 0.02), 1.0, 1.9)
	# o recuo do golpe anterior afasta os dois: dá um passo para o próximo alcançar (até 80 px)
	if oponente:
		var falta := absf(oponente.position.x - position.x) + oponente.empurrao * oponente.empurrao / (2.0 * ATRITO) \
			- (float(golpe["alcance"]) + oponente.frente_corpo() - 46.0)
		if falta > 0.0:   # o passo tem de caber na preparação, senão o golpe estica antes de chegar
			falta = minf(falta, 80.0)
			var chega := float(golpe["ativo"][0]) / boneco.vel
			empurrao = olhando * minf(maxf(sqrt(2.0 * ATRITO * falta), falta / maxf(chega, 0.05) + 0.5 * ATRITO * chega), 560.0)
	return true

# sons (som.gd): cada fase do especial toca a sua, o golpe corta o ar com a arma dele e às vezes com a voz
var som_golpe := ""   # tipo do último especial que me acertou
var _fase_som := ""
func _som_golpe(forte: bool) -> void:
	if golpe_nome in Som.PES or ArmaSolta.de_punho(self): Som.tocar("golpes/ar_chute_forte" if forte else "golpes/ar_chute", 0.0, 0.08, position.x)
	else: Som.esp(self, "ar_forte" if forte else "ar_fraco", 0.0, 0.06)
	Som.voz(self, "voz", 0.45 if forte else 0.12)

func _som_especial() -> void:
	_fase_som = ""
	if not Som.esp(self, String(esp.get("tipo", "")), 0.0, 0.0): Som.tocar("golpes/especial", -3.0, 0.0, position.x)
	Som.voz(self, "grito", 0.8)

func _comecar_golpe(nome: String) -> void:
	golpe = golpes[nome]; golpe_nome = nome; _n_golpe += 1; _aguentou = false
	ja_acertou = false
	contato_golpe = ""
	jabs = jabs + 1 if nome == "jab" else 0
	_usados.append(nome); _levantou = false
	_som_golpe(float(golpe.get("dano", 0.0)) >= 70.0)
	if golpe.get("ar", false):
		ataque_ar_usado = true
		tocar(golpe["anim"], golpe["vel"] * float(golpe.get("acel", 1.0)), true)
		boneco.t_max = golpe["segura"]
		return
	estado = "golpe"; tempo_estado = 0.0
	agachado = golpe.get("agachado", false)
	tocar(golpe["anim"], golpe["vel"] * float(golpe.get("acel", 1.0)), true)

## pulinho do golpe alto: sobe pouco, para a frente, e já sai chutando para acertar na descida
func _salto_alto() -> void:
	estado = "pulo"; agachado = false; tempo_estado = 0.0
	ataque_ar_usado = true; ja_acertou = false; contato_golpe = ""; _aguentou = false; _n_golpe += 1
	golpe = golpes["salto_alto"]; golpe_nome = "salto_alto"
	var v0 := sqrt(2.0 * GRAVIDADE * SALTO_ALTURA)
	vel = Vector2(olhando * 75.0, -v0)
	var no_ar_t := 2.0 * v0 / GRAVIDADE
	# o chute fica ativo a partir de ~55% do pulinho (descendo)
	var va: float = maxf(0.5, golpe["ativo"][0] / (no_ar_t * 0.55))
	tocar(golpe["anim"], va, true)
	boneco.t_max = golpe["segura"]
	Som.tocar("golpes/pulo", -3.0, 0.1, position.x); _som_golpe(true)

# ---------------- agarrão ----------------
func _pode_agarrar() -> bool:
	if not oponente or oponente.invencivel or oponente.no_ar() or oponente.position.y < -2.0: return false
	if oponente.estado not in ["parado", "andando", "agachado", "arranque", "golpe", "pouso", "especial"]: return false
	if oponente.estado == "especial" and oponente.oculto: return false
	return absf(oponente.position.x - position.x) <= AGARRAO_DIST + float(estilo.get("agarra", {}).get("dist", 0.0))

func _comecar_agarrao() -> void:
	estado = "agarrao"; tempo_estado = 0.0; agachado = false
	golpe = {}; golpe_nome = "agarrao"; _agarrou = false; ja_acertou = false
	var g: Dictionary = golpes["jab"]
	tocar(g["anim"], 1.6, true)
	boneco.t_max = g["ativo"][1] - 0.01   # mão esticada segurando
	Som.tocar("golpes/agarra", 0.0, 0.05, position.x)

func _agarrao(_e: Dictionary) -> void:
	if not _agarrou:
		if tempo_estado >= 0.1:
			if _pode_agarrar() and controle and oponente.estado != "nocaute":
				_agarrou = true; _agarrao_t = 0.0
				oponente._ser_agarrado(self)
				aviso_luta.emit(self, "AGARRÃO")
			elif tempo_estado >= 0.42:   # errou: braço esticado no vento, aberto para punição
				boneco.t_max = -1.0
				_neutro(_e, 0.0, true)
		return
	_agarrao_t += get_physics_process_delta_time()
	if not is_instance_valid(oponente) or oponente.estado != "agarrado":
		boneco.t_max = -1.0; _neutro(_e, 0.0, true); return
	# segura colado por um instante; quem foi agarrado escapa com o mesmo comando no começo
	if _agarrao_t < AGARRAO_FUGA and oponente._quer_escapar():
		_escapou(); return
	if _agarrao_t >= 0.32 and not ja_acertou:
		ja_acertou = true
		boneco.t_max = -1.0
		tocar("cross", 1.5, true)
		var ponto := oponente.posicao_osso("spine_03")
		oponente.estado = "parado"   # volta a poder receber (receber decide a queda)
		oponente.agarrado_por = null
		var ag := AGARRAO.duplicate(); ag["dano"] = float(ag["dano"]) * float(estilo.get("agarra", {}).get("dano", 1.0))
		oponente.receber(self, ag, ponto, position.x)
		Som.tocar("golpes/arremesso", 0.0, 0.03, position.x)
	if ja_acertou and boneco.t >= boneco.duracao() * 0.8:
		_neutro(_e, 0.0, true)

func _ser_agarrado(por: Lutador) -> void:
	if estado == "especial": _limpar_especial()
	if estado == "preso": _fim_preso_visual()
	estado = "agarrado"; tempo_estado = 0.0; agachado = false
	golpe = {}; golpe_nome = ""; agarrado_por = por
	empurrao = 0.0
	position.x = por.position.x + por.olhando * 52.0
	_limitar()
	tocar("hit_high", 1.0, true); boneco.t_max = 0.08
	flash = 0.6

## quem foi agarrado repetiu o comando do agarrão (→/← + soco forte) logo no começo
func _quer_escapar() -> bool:
	return _buf in ["agarrao", "direto"] and _relogio - _buf_t <= AGARRAO_FUGA + 0.05

func _escapou() -> void:
	var lado := signf(oponente.position.x - position.x)
	oponente.agarrado_por = null
	oponente.boneco.t_max = -1.0; boneco.t_max = -1.0
	oponente._consumir()
	for l in [self, oponente]:
		l.estado = "atordoado"; l.tempo_estado = 0.0; l.duracao_estado = 0.22
		l.tocar("hit_low", 1.0, true)
	empurrao = -lado * 220.0; oponente.empurrao = lado * 220.0
	aviso_luta.emit(oponente, "ESCAPOU")
	Som.tocar("golpes/escapou", 0.0, 0.03, position.x)
	_fx("faisca_defesa", (posicao_osso("hand_r") + oponente.posicao_osso("spine_03")) * 0.5, 22)

## especial emendado num golpe que acertou: a preparação corre mais depressa (até soltar ou encostar), senão quase
## nenhum chegava antes de o rival se recuperar. Solto, ele continua no tempo normal, que dá para ver vindo.
const PRESSA := 2.1
var _pressa := 1.0
func _comecar_especial(k := 0) -> void:
	_pressa = 1.0; _n_especial += 1
	esp_i = clampi(k, 0, maxi(0, especiais.size() - 1))
	esp = especiais[esp_i] if not especiais.is_empty() else {}
	var pr: Dictionary = _prep[esp_i] if esp_i < _prep.size() else {}
	if esp.has("catalisador") and frascos >= 3:   # Calyx: três amostras viram o Catalisador
		esp = esp["catalisador"]; pr = pr.get("catalisador", pr)
	if not pr.is_empty(): _aplicar_prep(pr)
	var no_alto := position.y < -2.0
	estado = "especial"; tempo_estado = 0.0; agachado = false
	golpe = {}; golpe_nome = "especial"; lancado = false; ja_acertou = false
	_inv_p = 0.0; _inv_ativa = false
	ef = {"no_ar": no_alto}
	espera_uso[esp_i] = tempo_recarga(esp_i)
	if conta_esp:
		var c: Dictionary = contagem_esp.get_or_add(esp.get("esp_id", "?"), {"usos": 0, "acertos": 0, "defendidos": 0})
		c["usos"] += 1
	if Especiais.proprio(esp):
		_som_especial()
		Especiais.iniciar(self, float(pr.get("vel", 1.2)))
		if _dbg_esp: print("[especial] %s %s (%s)" % [personagem, esp.get("nome", "?"), forca_esp])
		return
	tocar("special", float(pr.get("vel", esp.get("vel_anim", 1.2))), true)
	_som_especial()
	if esp.get("fx_lancar_quando", "lancar") == "inicio": _fx_lancar()
	if _dbg_esp:
		print("[especial] %s %s dist=%.0f op=%s" % [personagem, esp.get("tipo", "?"), absf(oponente.position.x - position.x) if oponente else 0.0, oponente.estado if oponente else ""])

## ponto de onde o projétil sai (pixels do mundo)
func ponto_saida() -> Vector2:
	var tipo: String = esp.get("tipo", "reto")
	if tipo == "pilar":
		var x := position.x + olhando * float(esp.get("dist", 100.0))
		return Vector2(clampf(x, -limite_x - 8.0, limite_x + 8.0), 0.0)
	if tipo in ["grade", "semente"]:   # (18/12) caem no chão a uma distância que depende do botão
		var dd := float(esp.get("dist_forte", 100.0))
		if forca_esp == "fraco": dd = float(esp.get("dist_fraco", dd))
		elif forca_esp == "ambos": dd = float(esp.get("dist_ambos", dd))
		return Vector2(clampf(position.x + olhando * dd, -limite_x - 8.0, limite_x + 8.0), 0.0)
	if tipo in ["inverno", "duna"]:
		return Vector2(position.x + olhando * 16.0, 0.0)
	var s = esp.get("saida", [6, 0])
	var p := posicao_osso(osso_lancar) + Vector2(olhando * float(s[0]), float(s[1]))
	if tipo == "rasteiro": p.y = 0.0
	elif esp.has("y"): p.y = float(esp["y"])
	return p

func _onde_fx(em: String) -> Vector2:
	match em:
		"chao": return Vector2(posicao_osso(osso_lancar).x, 0.0)
		"corpo": return posicao_osso("spine_03")
		"saida": return ponto_saida()
	return posicao_osso(osso_lancar)

func _fx(nome: String, pos: Vector2, z := 21, vida := -1.0) -> FX.FxSprite:
	if nome == "": return null
	var pai: Node = camada_fx if camada_fx else get_parent()
	return FX.tocar(pai, nome, pos, olhando, z, vida)

func _fx_lancar() -> void:
	var em: String = esp.get("fx_lancar_em", "mao")
	var f := _fx(esp.get("fx_lancar", ""), _onde_fx(em))
	if f and esp.get("fx_lancar_segue", false) and em in ["mao", "corpo"]:
		_seguindo.append([f, osso_lancar if em == "mao" else "spine_03"])

## andamento do especial (chamado a cada quadro de física no estado "especial")
func _especial(dt: float) -> void:
	var tipo: String = esp.get("tipo", "reto")
	if not lancado and boneco.t >= t_lancar:
		lancado = true
		if esp.get("fx_lancar_quando", "lancar") == "lancar" and tipo != "teleporte": _fx_lancar()
		match tipo:
			"investida": _iniciar_investida()
			"teleporte": _sumir()
			_: lancou.emit(self, tipo, ponto_saida())
	match tipo:
		"investida": if _inv_ativa: _investida()
		"teleporte":
			if oculto and boneco.t >= t_reaparece: _reaparecer()
			elif not oculto and lancado and not ja_acertou and boneco.t >= janela_esp[0] and boneco.t <= janela_esp[1]:
				var g: Dictionary = golpe_esp
				_acertar_com(g, [[_ponto_osso(g["osso"]), g["raio"] * ppm]])

# --- investida: o lutador avança "distancia" px durante a janela; o punho e o tronco são a caixa de acerto
func _iniciar_investida() -> void:
	_inv_ativa = true; _inv_p = 0.0
	var nome: String = esp.get("fx_rastro", "")
	if nome != "" and FX.tem(nome):
		_rastro = FX.criar(nome, olhando)
		var rp = esp.get("fx_rastro_pos", [-14, 0])
		_rastro.position = Vector2(olhando * float(rp[0]), float(rp[1]))
		_rastro.z_index = -1
		add_child(_rastro)

func _investida() -> void:
	var jan := maxf(0.01, _inv_t_fim - t_lancar)
	var p := clampf((boneco.t - t_lancar) / jan, 0.0, 1.0)
	if not ja_acertou:
		# avanço com saída rápida e chegada suave
		var ease_ := func(x: float) -> float: return 1.0 - pow(1.0 - x, 2.0)
		var dx: float = float(esp.get("distancia", 95.0)) * (ease_.call(p) - ease_.call(_inv_p))
		position.x += olhando * dx
		_limitar()
		var mao := "hand_l" if boneco.osso_local("hand_l").x * olhando > boneco.osso_local("hand_r").x * olhando else "hand_r"
		var osso: String = esp.get("osso", "auto")
		if osso != "auto": mao = osso
		var r_corpo := float(esp.get("raio_corpo", 0.22)) * ppm
		_acertar_com(golpe_esp, [[_ponto_osso(mao), golpe_esp["raio"] * ppm], [posicao_osso("spine_03"), r_corpo]])
	_inv_p = p
	if p >= 1.0 or ja_acertou:
		_inv_ativa = false
		_soltar_rastro()

func _soltar_rastro() -> void:
	if _rastro and is_instance_valid(_rastro): _rastro.queue_free()
	_rastro = null

# --- teleporte: some no quadro "lancar" e reaparece atrás do oponente no quadro "reaparece"
func _sumir() -> void:
	oculto = true; invencivel = true
	_fx(esp.get("fx_lancar", ""), Vector2(position.x, 0.0))
	boneco.visible = false; sombra.visible = false

func _reaparecer() -> void:
	oculto = false; invencivel = false
	boneco.visible = true; sombra.visible = true
	var de := position.x
	if oponente:
		var lado := signf(oponente.position.x - position.x)
		if lado == 0.0: lado = float(olhando)
		var atras := float(esp.get("atras", 46.0))
		var x := oponente.position.x + lado * atras
		if absf(x) > limite_x - 2.0: x = oponente.position.x - lado * atras   # encostado na parede: surge na frente
		position.x = x
		_limitar()
		var novo := 1 if oponente.position.x > position.x else -1
		olhando = novo; boneco.olhando = novo
	_fx(esp.get("fx_surge", ""), Vector2(position.x, 0.0))
	# fiapos de sombra pelo caminho
	var r: String = esp.get("fx_rastro", "")
	if r != "":
		for k in 3:
			_fx(r, Vector2(lerpf(de, position.x, (k + 1) / 4.0), 0.0), 9, 0.8)

## ponto de um osso para golpe (pixels do mundo)
func _ponto_osso(o: String) -> Vector2:
	var m := boneco.osso_local(o)
	return global_position + Vector2(m.x * ppm, -m.y * ppm)

## testa círculos [centro, raio px] contra o corpo do oponente; acerta uma vez por especial
func _acertar_com(g: Dictionary, circulos: Array) -> void:
	# sem controle = round decidido (NOCAUTE!/TEMPO!): investida/teleporte em curso não acerta mais (ver receber)
	if ja_acertou or not controle or not oponente or oponente.invencivel or oponente.estado == "nocaute": return
	for c in circulos:
		var ct := oponente.contato(c[0], c[1])
		if ct["folga"] < 0.0:
			ja_acertou = true
			var ponto: Vector2 = (c[0] + ct["ponto"]) * 0.5
			oponente.levar(self, g, ponto, position.x, esp.get("fx_fim", ""))
			return

## desfaz o que o especial deixou pendurado (rastro, sumiço, efeitos que seguem ossos)
func _limpar_especial() -> void:
	if Especiais.proprio(esp): Especiais.limpar(self)
	_soltar_rastro()
	_inv_ativa = false
	if oculto:
		oculto = false; invencivel = false
	boneco.visible = true; sombra.visible = true
	_seguindo.clear()

func _levantar() -> void:
	estado = "levantando"; tempo_estado = 0.0; invencivel = true
	tocar("getup", 1.2, true)
	duracao_estado = boneco.duracao() / 1.2 if boneco.nome == "getup" else 0.25

## caído e segurando "trás": sai rolando. Com "baixo" junto (↙) levanta no lugar, já pronto para defender embaixo.
## Só rola quem caiu com os pés para o rival; se ele pulou para o outro lado, a rolada iria para cima dele.
func _pede_rolar(e: Dictionary) -> bool:
	if not ROLAR or queda_espelhada or not boneco.tem("rola") or float(e.get("y", 0.0)) > 0.5: return false
	if oponente and (oponente.position.x - position.x) * boneco.olhando < 0.0: return false
	return float(e.get("x", 0.0)) * boneco.olhando < -0.3

func _rolar() -> void:
	estado = "rolando"; tempo_estado = 0.0; invencivel = true; _rolou = 0.0; empurrao = 0.0
	tocar("rola", ROLAR_VEL, true)
	duracao_estado = boneco.duracao() / ROLAR_VEL
	Som.tocar("golpes/arranque", -2.0, 0.1, position.x)
	arrancou.emit(self, -1)

## anda enquanto o corpo gira (freando no fim) e fica aberto nos últimos quadros, quando já está de pé
func _rolando(e: Dictionary, dt: float) -> void:
	var k := clampf(boneco.t * boneco.fps / (ROLAR_INVENCIVEL + 1.0), 0.0, 1.0)
	k = k * (2.0 - k)
	position.x -= boneco.olhando * (k - _rolou) * ROLAR_PX
	_rolou = k
	if invencivel and boneco.t * boneco.fps >= ROLAR_INVENCIVEL: invencivel = false
	if tempo_estado >= duracao_estado:
		invencivel = false
		_neutro(e, dt, true)

## defendendo: → + soco forte. Depois de uma defesa perfeita não sai: ali o golpe de verdade já entra
func _pede_repelir(e: Dictionary) -> bool:
	if guarda < REPELIR_CUSTO or foi_perfeita or not controle: return false
	return _botao() == "direto" and float(e.get("x", 0.0)) * olhando > 0.3

func _repelir() -> void:
	_consumir(); _virar_pro_oponente()
	guarda -= REPELIR_CUSTO; _t_sem_defender = 0.0
	empurrao = 0.0      # firma o pé: o empurrão do golpe defendido anulava o passo
	corrente = 0; _usados = []
	_comecar_golpe("repelir")
	invencivel = true
	aviso_luta.emit(self, "REPELIR")

## passo curto até o golpe encostar; invencível só até ele sair
func _repelindo(dt: float) -> void:
	var t0 := float(golpe["ativo"][0])
	if boneco.t <= float(golpe["ativo"][1]) and not ja_acertou and oponente:
		var falta := absf(oponente.position.x - position.x) - oponente.frente_corpo() - float(golpe["alcance"]) + REPELIR_ENTRA
		var colado := absf(oponente.position.x - position.x) - 52.0
		falta = colado if boneco.t >= t0 else minf(falta, colado)   # já com o braço esticado e ainda não encostou: segue entrando
		if falta > 0.0: position.x += olhando * minf(falta, REPELIR_PASSO * 60.0 / REPELIR_PREP * dt)
	if invencivel and (ja_acertou or boneco.t > float(golpe["ativo"][1])): invencivel = false

## posição do osso no mundo (pixels)
func posicao_osso(osso: String) -> Vector2:
	return boneco.osso_global(osso)

## ponto do osso para colisão: encolhe quando agachado com sprite substituto
func ponto_alvo(osso: String) -> Vector2:
	var m := boneco.osso_local(osso)
	if agachado and boneco.substituto():
		m.y *= AGACHADO_Y
	return global_position + Vector2(m.x * ppm + boneco.position.x, -m.y * ppm)

func _ponto_golpe() -> Vector2:
	return _segmento_golpe()[1]

## Cápsula do golpe em andamento (px do mundo): [cotovelo/joelho, ponta além da mão/pé]
func _segmento_golpe(g: Dictionary = {}) -> Array:
	if g.is_empty(): g = golpe
	var m := boneco.osso_local(g["osso"])
	var b := boneco.osso_local(g.get("base", g["osso"]))
	if g.get("agachado", false) and boneco.substituto():
		var dy := (0.16 - m.y) if g.get("altura", "") == "baixo" else m.y * (AGACHADO_Y - 1.0)
		m.y += dy; b.y += dy
	var dirv := (m - b)
	var ponta := m + (dirv.normalized() * float(g.get("alem", 0.0)) if dirv.length() > 0.01 else Vector2(olhando * float(g.get("alem", 0.0)), 0.0))
	return [global_position + Vector2(b.x * ppm, -b.y * ppm), global_position + Vector2(ponta.x * ppm, -ponta.y * ppm)]

func _checar_acerto() -> void:
	if ja_acertou or not controle or not oponente or oponente.invencivel or oponente.estado == "nocaute": return
	var t := boneco.t
	var janela: Array = golpe["ativo"]
	if t < janela[0]: return
	if not golpe.get("ar", false) and t > janela[1]: return
	if is_instance_valid(oponente.armadilha) and oponente.armadilha.has_method("desvia") and oponente.armadilha.desvia(self): return      # o arco do Porteiro engole o golpe antes do corpo
	var c := testar_golpe_em(oponente, golpe)
	var sg := _segmento_golpe()
	if _dbg_acerto:
		print("[%s %s] t=%.2f p=%s folga=%.1fpx op=%s ag=%s" % [name, golpe_nome, t, sg[1] - global_position, c["folga"], oponente.estado, oponente.agachado])
	if c["folga"] < (10.0 if golpe.get("ar", false) and oponente.estado == "queda" else 0.0):   # quem foi levantado: folga para acertar no ar
		ja_acertou = true
		_congela_no_impacto()
		oponente.levar(self, golpe, c["ponto_golpe"].lerp(c["ponto"], 0.5), position.x)

## o acerto usa os ossos entre dois desenhos; o congelamento mostra o desenho mais esticado, senão a mão para antes do corpo
func _congela_no_impacto() -> void:
	var q := boneco.t * boneco.fps
	if q - floorf(q) > 0.25 and (golpe.get("ar", false) or (floorf(q) + 1.0) / boneco.fps < float(golpe["ativo"][1]) - 0.001): boneco.adiantar(int(q) + 1)

## Testa a cápsula do golpe g contra o corpo de op. Regras de quem está agachado (decididas golpe a golpe):
## "so_em_pe" passa por cima de quem agacha; "pega_agachado" desce a área até 0,2 m quando op está agachado
## (o soco em pé de vários lutadores é desenhado alto e passava 10-20 cm por cima da cabeça abaixada).
func testar_golpe_em(op: Lutador, g: Dictionary) -> Dictionary:
	if g.get("so_em_pe", false) and op.agachado: return {"folga": 9999.0, "ponto": op.global_position, "ponto_golpe": op.global_position}
	var sg := _segmento_golpe(g)
	var r: float = float(g["raio"]) * ppm
	# golpe com arma: quem acerta é a ponta (cabeça do martelo, lâmina). O cabo só conta se o adversário estiver colado
	if str(g["osso"]).begins_with("arma"):
		var na_ponta := op.contato_seg((sg[0] as Vector2).lerp(sg[1], 0.6), sg[1], r)
		if na_ponta["folga"] < 0.0: return na_ponta
	var c := op.contato_seg(sg[0], sg[1], r)
	if c["folga"] >= 0.0 and op.agachado and g.get("pega_agachado", false):
		for k in [0.1, 0.2]:
			var d := Vector2(0, k * ppm)
			var c2 := op.contato_seg(sg[0] + d, sg[1] + d, r)
			if c2["folga"] < 0.0: return c2
	# (19/12) golpe em pé, colado: braço/coxa também valem (o antebraço comprido da Solennar já passou do corpo).
	# "desce": lutador muito alto alcança os baixos (metros)
	if c["folga"] >= 0.0 and not g.get("ar", false) and not g.get("agachado", false):
		var raiz := boneco.osso_global(RAIZ_GOLPE.get(g["osso"], g["osso"]))
		for k in [0.0, float(g.get("desce", 0.0))]:
			var d := Vector2(0, k * ppm)
			for s in [[sg[0], sg[1]], [raiz, sg[0]]]:
				var c3 := op.contato_seg(s[0] + d, s[1] + d, r)
				if c3["folga"] < 0.0: return c3
	return c

## folga (px) entre um círculo (centro p, raio r) e o corpo: negativa = encostou. "ponto" = ponto do corpo mais perto.
func contato(p: Vector2, r: float) -> Dictionary:
	var pts := _pontos_corpo()
	var folga := 99999.0
	var ponto := global_position
	for cap in CAPSULAS:
		var q := Geometry2D.get_closest_point_to_segment(p, pts[cap[0]], pts[cap[1]])
		var f := p.distance_to(q) - r - float(cap[2]) * gordo * ppm
		if f < folga: folga = f; ponto = q
	for o in EXTREMOS_ALVO:
		var f2 := p.distance_to(pts[o]) - r - float(ALVOS[o]) * gordo * ppm
		if f2 < folga: folga = f2; ponto = pts[o]
	return {"folga": folga, "ponto": ponto}

## folga (px) entre uma cápsula de golpe (segmento a-b, raio r) e o corpo; "ponto_golpe" = ponto do golpe que encostou
func contato_seg(a: Vector2, b: Vector2, r: float) -> Dictionary:
	var pts := _pontos_corpo()
	var folga := 99999.0
	var ponto := global_position
	var pg := b
	for cap in CAPSULAS:
		var par := Geometry2D.get_closest_points_between_segments(a, b, pts[cap[0]], pts[cap[1]])
		var f := par[0].distance_to(par[1]) - r - float(cap[2]) * gordo * ppm
		if f < folga: folga = f; pg = par[0]; ponto = par[1]
	for o in EXTREMOS_ALVO:
		var q := Geometry2D.get_closest_point_to_segment(pts[o], a, b)
		var f2 := q.distance_to(pts[o]) - r - float(ALVOS[o]) * gordo * ppm
		if f2 < folga: folga = f2; pg = q; ponto = pts[o]
	return {"folga": folga, "ponto": ponto, "ponto_golpe": pg}

## pontos (centro, raio px) ao longo das cápsulas, para testar contra caixas (projéteis). Lista guardada até a
## pose mudar (o main chama isto para cada projétil em cada quadro): só leitura.
func amostras_corpo() -> Array:
	var pts := _pontos_corpo()
	if not _amostras.is_empty(): return _amostras
	for cap in CAPSULAS:
		for k in 4:
			_amostras.append([(pts[cap[0]] as Vector2).lerp(pts[cap[1]], k / 3.0), float(cap[2]) * gordo * ppm])
	return _amostras

## pontos dos ossos-alvo (px do mundo) da pose atual; recalcula só quando quadro/tempo/posição/lado mudam
## (contato() e amostras_corpo() são chamados várias vezes no mesmo quadro: golpes, especiais, projéteis).
func _pontos_corpo() -> Dictionary:
	var gp := global_position
	if _c_t != boneco.t or _c_nome != boneco.nome or _c_ped != boneco.pedido or _c_pos != gp \
			or _c_ol != boneco.olhando or _c_ag != agachado or _c_bx != boneco.position.x:
		_c_t = boneco.t; _c_nome = boneco.nome; _c_ped = boneco.pedido; _c_pos = gp
		_c_ol = boneco.olhando; _c_ag = agachado; _c_bx = boneco.position.x
		for o in ALVOS: _pts[o] = ponto_alvo(o)
		_amostras = []
	return _pts

func segurando_tras(de_x: float) -> bool:
	var lado := signf(de_x - position.x)
	if lado == 0.0: lado = float(olhando)
	return ultima.get("x", 0.0) * lado < -0.3

## pode defender este golpe (vindo de de_x)?
func _defende(g: Dictionary, de_x: float) -> bool:
	if g.get("altura", "") == "agarrao": return false
	if estado not in ["parado", "andando", "agachado", "defendendo", "pouso"]: return false
	if not segurando_tras(de_x): return false
	var abaixado: bool = agachado or ultima.get("y", 0.0) > 0.5
	match g.get("altura", "medio"):
		"alto": return not abaixado
		"baixo": return abaixado
	return true

## Golpe de corpo (soco, chute, investida, teleporte) que encostou em mim. Os dois lutadores rodam um depois do
## outro no mesmo quadro (P1 antes de P2); se o golpe chegasse na hora, P1 ganharia toda troca de golpes
## simultâneos (o golpe de P2 sumia antes de ele rodar). Se eu ainda não rodei neste quadro, o acerto fica
## guardado até o meu passo (ver _physics_process): se o meu golpe também encostar agora, os dois apanham (troca).
func levar(atacante: Lutador, g: Dictionary, ponto: Vector2, de_x: float, fx := "") -> void:
	if _quadro == Engine.get_physics_frames():
		_receber_corpo(atacante, g, ponto, de_x, fx)
	else:
		_pendente = [atacante, g, ponto, de_x, fx]

func _aplicar_pendente() -> void:
	if _pendente.is_empty(): return
	var p := _pendente; _pendente = []
	if is_instance_valid(p[0]): _receber_corpo(p[0], p[1], p[2], p[3], p[4])

func _receber_corpo(atacante: Lutador, g: Dictionary, ponto: Vector2, de_x: float, fx: String) -> void:
	if not receber(atacante, g, ponto, de_x): return
	if g.get("nome", "") == "especial":   # especial de corpo (investida/teleporte)
		if _dbg_esp: print("[especial] %s acertou (%s)" % [atacante.personagem, estado])
		if estado != "defendendo" and fx != "": atacante._fx(fx, ponto, 22)

## a ponta da arma comprida empurra menos: quem defende de longe ganha chão, em vez de voltar para onde a arma quer
func _empurra(atacante: Lutador, g: Dictionary) -> float:
	var longe := absf(position.x - atacante.position.x) - ALCANCE_LIVRE - 15.0
	if longe <= 0.0 or g.get("nome", "") != atacante.golpe.get("nome", "-") or atacante.estado != "golpe": return g["empurra"]
	return g["empurra"] * clampf(1.0 - longe / 50.0, 0.25, 1.0)

## recebe um golpe (de um lutador ou de um projétil). Devolve false se não pegou (invencível).
func receber(atacante: Lutador, g: Dictionary, ponto: Vector2, de_x: float) -> bool:
	if invencivel or estado == "nocaute": return false
	# round decidido (NOCAUTE!/TEMPO!: o main tira o controle dos dois): projétil que ainda voava não pode mais
	# derrubar nem nocautear o vencedor (ele ficava deitado durante a vitória e "X VENCE")
	# exceção: golpe do mesmo quadro do nocaute ainda vale (troca de golpes = KO duplo)
	if not controle and not (main_ref and main_ref.ko_neste_quadro()): return false
	var lado := signf(position.x - de_x)
	if lado == 0.0: lado = -float(olhando)
	if is_instance_valid(armadilha) and armadilha is EspOrlo.Jarro and not g.get("projetil", false) and armadilha.protege(self, atacante, g): return false      # ORLO: o jarro no caminho engole o golpe
	# (18/12) especial que segura o golpe: espelho, armadura, cúpula, reverência, bolso...
	if estado == "especial" and Especiais.proprio(esp):
		var r := Especiais.interceptar(self, atacante, g, ponto, de_x)
		if r == 1: return true     # golpe anulado/absorvido (o projétil some)
		if r == 2: return false    # passou por cima (esquiva)
	# gancho subindo: quem vem de cima não o acerta
	if estado == "golpe" and golpe.get("anti_ar", false) and g.get("ar", false) and boneco.t <= float(golpe["ativo"][1]): return false
	# couraça (Peso-Pesado): enquanto prepara um golpe forte aguenta um golpe fraco sem parar (leva o dano reduzido)
	var prepara: bool = estado == "golpe" and boneco.t < float(golpe["ativo"][0])
	var segura: bool = prepara and not _aguentou and (resiste > 0 or golpe_nome in estilo.get("couraca", []))
	if resiste > 1 and estado in ["parado", "andando", "agachado", "golpe", "especial"]: segura = true
	if segura and g.get("forca", "") == "fraco" and not g.get("projetil", false) and vida > 60.0:
		_aguentou = true
		var tira := minf(float(g["dano"]) * 0.6 * (Estilos.forca(atacante.personagem) if atacante else 1.0) * Estilos.pele(personagem) * pele_extra, vida - 1.0)
		vida -= tira; flash = 0.8; congelado = 0.06; _tremor = 1.0
		if atacante: atacante.congelado = 0.12; atacante.contato_golpe = ""
		aviso_luta.emit(self, "AGUENTOU")
		acertou.emit(atacante, self, tira, ponto, false)
		return true
	var defendeu := _defende(g, de_x)
	var perfeita := defendeu and _na_hora()
	foi_perfeita = perfeita
	if defendeu: defesas += 1
	# multiplicadores: brilho roubado do Thallow (+30%) e a joia de gelo da Crysse que estilhaça (+40%)
	var mult := 1.0
	var estilhaca := estado == "preso" and preso_tipo == "gelo" and atacante != null and atacante == preso_por
	if not defendeu:
		if atacante and atacante.bonus_roubo:
			mult *= float(atacante.especiais[0].get("bonus", 1.3)) if not atacante.especiais.is_empty() else 1.3
			atacante.bonus_roubo = false
		if estilhaca:
			mult *= 1.4
			FxEsp.tocar(camada_fx if camada_fx else get_parent(), "estilhaco_joia", posicao_osso("spine_03"), olhando, 0.6, {})
			g = g.duplicate(); g["derruba"] = true   # (18/12) o plano: a joia estilhaça e o oponente cai
	var estado_ant := estado
	if estado == "preso": _fim_preso_visual()
	if estado == "especial": _limpar_especial()
	var hs: float = g.get("hitstop", 0.08)
	congelado = hs
	veio_especial = g.get("nome", "") == "especial" or bool(g.get("projetil", false))   # main reforça o impacto
	som_golpe = g.get("som", "")
	if atacante and not g.get("projetil", false): atacante.congelado = hs; atacante._tremor = 0.0
	# quem apanha treme no congelamento (forte treme mais); quem bate fica parado, dá leitura de quem levou
	_tremor = 1.0 if (defendeu or g.get("forca", "") == "fraco") else 2.0
	bateu_parede = false
	foi_contra = not defendeu and (estado == "especial" or (estado == "golpe" and not golpe.is_empty() and boneco.t <= float(golpe["ativo"][1])) or (estado == "pulo" and not golpe.is_empty()))
	var do_golpe: bool = atacante != null and not atacante.golpe.is_empty() and g.get("nome", "") == atacante.golpe_nome
	if do_golpe: atacante.contato_golpe = "" if perfeita else ("defendeu" if defendeu else "acertou")
	var de_especial: bool = g.get("nome", "") == "especial" or g.get("projetil", false)
	if _livre_t >= RESPIRO: _repete = -1
	if do_golpe and atacante.corrente == 0: _repete += 1
	var afasta: float = REPETE_AFASTA[clampi(_repete, 0, REPETE_MAX)] if do_golpe else 1.0
	if not defendeu:
		var qual := "%s%d" % ["e" if de_especial else "g", 0 if atacante == null else (atacante._n_especial if de_especial else atacante._n_golpe)]
		if _livre_t >= RESPIRO: _golpes_levados = 0; _ult_levado = ""   # sem respirar, o dano continua caindo
		if qual != _ult_levado: _golpes_levados += 1; _ult_levado = qual
		var esc: float = ESCALA[mini(_golpes_levados, ESCALA.size()) - 1]
		mult *= maxf(esc, ESCALA_ESPECIAL) if de_especial else esc
	var dano: float
	tempo_estado = 0.0
	var agach: bool = agachado or (ultima.get("y", 0.0) > 0.5 and estado in ["parado", "andando", "agachado", "defendendo"])
	if defendeu:
		dano = minf(g.get("chip", 0.0), vida - 1.0)
		vida -= maxf(dano, 0.0)
		estado = "defendendo"; duracao_estado = _tempo_preso(atacante, g, true)
		agachado = agach
		empurrao = lado * _empurra(atacante, g) * 1.15 * afasta
		tocar("crouch_block" if agachado else "block", 1.0, true)
		if perfeita:   # sem dano, sem gastar guarda, e quem bateu fica preso no golpe mais um instante
			vida += maxf(dano, 0.0); dano = 0.0
			guarda = minf(GUARDA_MAX, guarda + 12.0)
			duracao_estado *= 0.5; empurrao *= 0.35; flash = 0.9
			congelado = hs * 0.7; _tremor = 0.0
			if atacante and not g.get("projetil", false) and atacante.estado in ["golpe", "pulo"]: atacante.congelado = hs + 0.13
			aviso_luta.emit(self, "DEFESA PERFEITA")
		else:
			var gasta := float(atacante.estilo.get("guarda", 1.0)) if do_golpe else 1.0
			guarda -= float(GUARDA_CUSTO.get(g.get("forca", "fraco"), 10.0)) * gasta * (1.25 if g.get("nome", "") == "especial" or g.get("projetil", false) else 1.0)
		if float(g.get("lenta", 0.0)) > 0.0: lento_t = maxf(lento_t, float(g["lenta"]))
		if guarda <= 0.0:   # guarda quebrada: fica aberto (atordoado, sem poder defender) por um instante
			guarda = GUARDA_MAX
			estado = "atordoado"; duracao_estado = GUARDA_QUEBRA
			tocar("hit_high", 0.6, true)
			flash = 1.0; congelado = maxf(congelado, 0.18)
			aviso_luta.emit(self, "GUARDA QUEBRADA")
	else:
		if do_golpe:
			mult *= _bonus_estilo(atacante, g)
		dano = g["dano"] * (float(atacante.estilo.get("contra", 1.25)) if foi_contra and do_golpe else (1.25 if foi_contra else 1.0)) * mult
		if atacante: dano *= Estilos.forca(atacante.personagem)
		dano *= Estilos.pele(personagem) * pele_extra
		var seguido := estado_ant in ["atordoado", "queda", "preso", "agarrado"]
		sofridos = sofridos + 1 if seguido else 1
		_dano_sofrido = _dano_sofrido + dano if seguido else dano
		if atacante:
			if sofridos >= 2: atacante.aviso_luta.emit(atacante, "%d GOLPES  %d" % [sofridos, roundi(_dano_sofrido)])
			elif foi_contra: atacante.aviso_luta.emit(atacante, "CONTRA-GOLPE")
		vida = maxf(0.0, vida - dano)
		flash = 1.0 if dano > 0.0 else 0.4
		golpe = {}; golpe_nome = ""
		if float(g.get("sem_especial", 0.0)) > 0.0: sem_especial_t = maxf(sem_especial_t, float(g["sem_especial"]))
		if vida <= 0.0:
			_cair(lado, true)
			nocauteado.emit(self)
		elif g.get("lanca", false):
			_lancar(lado)
		elif float(g.get("prende", 0.0)) > 0.0:
			_prender(float(g["prende"]), g.get("prende_pose", "gelo"), atacante)
		elif do_golpe and atacante.corrente >= int(g.get("levanta_min", 99)) and not no_ar():
			_subir(lado, float(atacante.dados.get("sobe_rival", 1.0))); atacante._levantou = true
		elif g.get("sobe", false):
			_subir(lado)
		elif no_ar() or position.y < -2.0:
			_cair(lado, false)
		elif do_golpe and _repete >= REPETE_MAX:
			_cair(lado, false); empurrao = lado * 330.0   # desliza ~60 px: a luta recomeça com espaço
		elif g.get("derruba", false):
			_cair(lado, false)
		else:
			estado = "atordoado"; duracao_estado = (_tempo_preso(atacante, g, false) + (0.08 if foi_contra else 0.0)) * maxf(0.5, 1.0 - 0.14 * maxi(0, _golpes_levados - 3))
			bateu_parede = do_golpe and g.get("forca", "") == "forte" and absf(position.x) >= limite_x - 6.0 and signf(position.x) == lado
			if bateu_parede and _golpes_levados <= 2: duracao_estado += 0.1   # bate as costas na parede: fica aberto um pouco mais
			agachado = agach
			empurrao = lado * _empurra(atacante, g) * afasta
			var alto: bool = (global_position.y - ponto.y) > 1.2 * ppm
			tocar(("crouch_hit" if boneco.tem("crouch_hit") else "crouch") if agachado else ("hit_high" if alto else "hit_low"), 1.0, true)
			if boneco.nome != "crouch":   # já congela torcido (o quadro 0 é a guarda) e volta à guarda junto com o fim do atordoamento
				boneco.ir((2.0 if g.get("forca", "") == "forte" else 1.0) / boneco.fps)
				boneco.vel = clampf((boneco.duracao() - boneco.t) / maxf(duracao_estado, 0.05), 0.6, 1.5)
	# encostado na parede (ou no limite de distância): quem bateu é que recua
	if atacante and not g.get("projetil", false) and not atacante.no_ar():
		var na_parede := absf(position.x) >= limite_x - 2.0
		if na_parede: atacante.empurrao = -lado * g["empurra"] * 0.9 * afasta
	if defendeu and float(g.get("prende_def", 0.0)) > 0.0 and estado == "defendendo":
		_prender(float(g["prende_def"]), g.get("prende_pose", "ajoelhado"), atacante)
	if g.has("esp_id") and conta_esp:
		var c: Dictionary = contagem_esp.get_or_add(g["esp_id"], {"usos": 0, "acertos": 0, "defendidos": 0})
		c["defendidos" if defendeu else "acertos"] += 1
	_atualizar_visual()
	if soak: print("[soak] f=%d acerto %s -> %s(%s) %s dano=%.0f %s" % [Engine.get_physics_frames(), atacante.name if atacante else "?", personagem, name, g.get("nome", "esp"), dano, "DEFENDEU" if defendeu else estado])
	acertou.emit(atacante, self, dano, ponto, defendeu)
	return true

## derrubado: no ar cai em arco; no chão a animação de queda começa já tombando (rasteira) ou inteira (nocaute)
func _cair(lado: float, ko: bool) -> void:
	agachado = false; invencivel = true; _deitou = false
	frascos = maxi(0, frascos - 1)   # Calyx: a queda quebra um frasco (antes perdia os três, e o Catalisador quase nunca saía)
	_fim_preso_visual()
	if queda_espelhada: boneco.olhando = -olhando
	var no_alto := no_ar() or position.y < -2.0
	var kd := boneco.anim_de("knockdown")
	var vk := 1.25
	if no_alto:
		estado = "queda"; tempo_estado = 0.0
		vel = Vector2(lado * 95.0, -170.0)
		tocar("knockdown", vk, true)
		boneco.ir(queda["t_cai"])
		boneco.t_max = maxf(queda["t_cai"], queda["t_deitado"] - 0.2)
	else:
		estado = "nocaute" if ko else "caido"; tempo_estado = 0.0
		empurrao = lado * (150.0 if ko else 90.0)
		tocar("knockdown", 1.0 if ko else vk, true)
		if not ko: boneco.ir(queda["t_cai"])
	if ko: invencivel = true
	if kd.is_empty(): _deitou = true
	if soak and ko: print("[soak] f=%d KO %s(%s)" % [Engine.get_physics_frames(), personagem, name])

## a defesa começou agora mesmo? (quem já vinha segurando, ou fica batendo "trás" sem parar, só defende normal)
func _na_hora() -> bool:
	if ia: return cpu_perfeita
	return _relogio - _tras_desde <= float(estilo.get("perfeita", PERFEITA)) and _tras_desde - _tras_fim > 0.2

## quanto tempo o golpe g do atacante me prende: o que falta para ele poder agir + a vantagem do golpe (VANTAGEM).
## Acertar no fim da janela ativa rende no máximo 3 quadros a mais. Golpe sem vantagem marcada (no ar) usa o tempo fixo dele.
func _tempo_preso(atacante: Lutador, g: Dictionary, defendeu: bool) -> float:
	var fixo := float(g["defesa" if defendeu else "atordoa"])
	if atacante == null or not g.has("vantagem") or g.get("nome", "") != atacante.golpe_nome: return fixo
	var v := float(g["vel"])
	var volta := (float(g["fim"]) - float(g["ativo"][1])) / (v * float(g["volta"]))
	var tudo := (float(g["ativo"][1]) - float(g["ativo"][0])) / v + volta
	var resta := maxf((float(g["ativo"][1]) - atacante.boneco.t) / v + volta, tudo - 3.0 / 60.0)
	var tira: float = REPETE_TIRA[clampi(_repete, 0, REPETE_MAX)]
	return maxf(0.1 if defendeu or tira > 0.0 else 0.2, resta + (float(g["vantagem"][1 if defendeu else 0]) - tira) / 60.0)

## vantagem do estilo em cada golpe comum
func _bonus_estilo(de: Lutador, g: Dictionary) -> float:
	var ponta := float(de.estilo.get("ponta", 1.0))
	if ponta > 1.0 and absf(position.x - de.position.x) > float(g.get("alcance", 60.0)) * 0.8 + frente_corpo(): return ponta
	return 1.0

## levantado por um golpe de sequência: sobe e ainda pode ser acertado uma vez no ar
func _subir(lado: float, forca := 1.0) -> void:
	position.y = minf(position.y, -4.0)
	_cair(lado, false)
	vel = Vector2(lado * 26.0, -505.0 * forca)
	invencivel = false

## (18/12) jogado para o alto (Mergulho no Abismo, Chamado da Duna, Nado na Areia): cai em arco e fica deitado
func _lancar(lado: float) -> void:
	position.y = minf(position.y, -4.0)
	_cair(lado, false)
	vel = Vector2(lado * 60.0, -330.0)

## preso no lugar por t s (joia de gelo, raízes, ajoelhado pela Palavra): não anda, não defende, não golpeia
func _prender(t: float, pose: String, por: Lutador) -> void:
	estado = "preso"; tempo_estado = 0.0; duracao_estado = t
	preso_tipo = pose; preso_por = por
	golpe = {}; golpe_nome = ""; empurrao = 0.0
	agachado = pose == "ajoelhado"
	match pose:
		"ajoelhado":   # (18/12) curvado com os braços na cabeça: último quadro do crouch_block (até ter animação própria)
			tocar("crouch_block", 1.0, true); boneco.ir(maxf(0.0, boneco.duracao() - 0.01)); boneco.t_max = boneco.t
		"gelo": tocar("hit_high", 1.0, true); boneco.t_max = 0.12
		"gelo_pes": tocar("hit_low", 1.0, true); boneco.t_max = 0.1   # (18/12) curvado, preso pelos pés (Inverno Sem Fim)
		"raiz_ar": tocar("hit_high", 1.0, true); boneco.t_max = 0.1; vel = Vector2.ZERO
		_: tocar("hit_low", 1.0, true); boneco.t_max = 0.1
	if pose.begins_with("gelo"): boneco.modulate = Color(0.72, 0.9, 1.25)
	elif pose == "ajoelhado": boneco.modulate = Color(1.06, 1.0, 0.86)

func _fim_preso_visual() -> void:
	boneco.modulate = Color.WHITE
	boneco.t_max = -1.0
	preso_tipo = ""

func _soltar_preso(e: Dictionary, dt: float) -> void:
	var era := preso_tipo
	_fim_preso_visual()
	preso_por = null
	if era == "raiz_ar" or position.y < -2.0:   # Muralha de Raízes: puxado de volta para o chão
		var lado := -float(olhando)
		_cair(lado, false)
		vel = Vector2(lado * 30.0, 380.0)
		return
	agachado = false
	_neutro(e, dt, true)

## dano sem mudar o estado (marteladas da forja, armadura do Ogrum): a HUD, o som e as faíscas veem o acerto
func dano_direto(atacante: Lutador, dano: float, ponto: Vector2, esp_id := "") -> void:
	if invencivel and estado != "agarrado": return
	# round decidido: marteladas de um agarrão em curso não tiram mais vida (mesma regra de receber)
	if not controle and not (main_ref and main_ref.ko_neste_quadro()): return
	vida = maxf(0.0, vida - dano)
	flash = 1.0; congelado = maxf(congelado, 0.06); _tremor = 1.5
	if esp_id != "" and conta_esp:
		var c: Dictionary = contagem_esp.get_or_add(esp_id, {"usos": 0, "acertos": 0, "defendidos": 0})
		c["acertos"] += 1
	if vida <= 0.0:
		if estado == "especial": _limpar_especial()
		agarrado_por = null; boneco.t_max = -1.0
		_cair(signf(position.x - (atacante.position.x if atacante else position.x - olhando)), true)
		nocauteado.emit(self)
	acertou.emit(atacante, self, dano, ponto, false)

## indicadores da HUD (frascos da Calyx, brilho do Thallow, selo "sem especial")
func marcas() -> Array:
	var m := []
	for e in especiais:
		if e.has("catalisador"):
			m.append({"tipo": "frascos", "n": frascos, "max": 3}); break
	if bonus_roubo: m.append({"tipo": "selo", "texto": "BRILHO", "cor": Color(1.0, 0.82, 0.3), "pisca": true})
	if sem_especial_t > 0.0: m.append({"tipo": "selo", "texto": "SEM ESPECIAL", "cor": Color(0.55, 0.8, 1.0), "pisca": sem_especial_t < 0.3})
	return m

## a CPU pergunta se o especial em andamento espera o próximo aperto (Saudação, Reverência, Golpe)
func quer_seguinte() -> bool:
	return estado == "especial" and bool(ef.get("pede", false))

func comemorar() -> void:
	_quer_comemorar = true

## volta ao estado inicial do round
func reiniciar(x: float) -> void:
	position = Vector2(x, 0.0)
	vida = vida_max; estado = "parado"; agachado = false; tempo_estado = 0.0
	vel = Vector2.ZERO; empurrao = 0.0; congelado = 0.0; invencivel = false
	golpe = {}; golpe_nome = ""; flash = 0.0; _quer_comemorar = false; _deitou = false
	projetil = null; foi_contra = false; _pendente = []
	sofridos = 0; corrente = 0; _usados = []; _levantou = false; _pede_arranque = 0; _arr_espera = {1: 0.0, -1: 0.0}; _livre_t = 9.0; _repete = -1; cpu_perfeita = false
	guarda = GUARDA_MAX; agarrado_por = null; foi_perfeita = false; defesas = 0
	boneco.position.x = 0.0
	_limpar_especial()
	if armadilha and is_instance_valid(armadilha): armadilha.queue_free()
	armadilha = null; sem_especial_t = 0.0; espera_uso = {}; _negado = {}; lento_t = 0.0; frascos = 0; bonus_roubo = false
	preso_por = null; ef = {}; esp = especiais[0] if not especiais.is_empty() else esp
	_fim_preso_visual()
	boneco.t_max = -1.0
	_virar_pro_oponente()
	boneco.olhando = olhando
	if boneco.tem("intro") and dados.get("entrada", false): tocar("intro", 1.0, true, "idle")   # pose de entrada antes do round (nos outros ela piscava por um quadro)
	else: tocar("idle", 1.0, true)

# ---------------- visual ----------------
func _atualizar_visual() -> void:
	if dados.has("eco") and estado in ["golpe", "especial"] and congelado <= 0.0 and boneco.visible:
		_eco_t += 1
		if _eco_t % 3 == 0: _soltar_eco()
	if congelado > 0.0 and _tremor > 0.0:
		boneco.pivo.position.x = _tremor * (1.0 if (Engine.get_physics_frames() / 2) % 2 == 0 else -1.0)
	else:
		_tremor = 0.0
		var px := roundf(_peso_golpe()) * float(olhando)
		if boneco.pivo.position.x != px: boneco.pivo.position.x = px
	if not _seguindo.is_empty():
		var vivos := []
		for f in _seguindo:
			if is_instance_valid(f[0]) and estado == "especial":
				f[0].position = posicao_osso(f[1]).round(); vivos.append(f)
		_seguindo = vivos
	var f_alvo := (0.3 if flash > 0.8 else 0.1) if flash > 0.01 else 0.0   # (18/12) clarão mais fraco: a reação de dano fica legível
	if f_alvo != _flash_ant:
		_flash_ant = f_alvo; mat_flash.set_shader_parameter("forca", f_alvo)
	# sombra no chão, larga conforme a abertura das pernas; encolhe quando sobe
	var fl := boneco.osso_local("foot_l"); var fr := boneco.osso_local("foot_r")
	var pel := boneco.osso_local("pelvis")
	var largura := maxf(0.5, absf(fl.x - fr.x) + 0.42)
	var cx := pel.x * 0.5 + (fl.x + fr.x) * 0.25
	if estado in ["caido", "nocaute", "levantando"]:
		var hd := boneco.osso_local("head")
		cx = (pel.x + hd.x) * 0.5; largura = maxf(largura, absf(hd.x - fl.x) + 0.3)
	var alto := clampf(-position.y / PULO_ALTURA, 0.0, 1.0)
	sombra.position = Vector2(roundf(cx * ppm) + boneco.position.x, -position.y)
	sombra.definir(roundi(largura * ppm * (1.15 - 0.5 * alto)), 0.55 * (1.0 - 0.55 * alto))
	if _reflexo:
		_espelho.position.y = -2.0 * position.y
		_espelho.visible = boneco.visible
		_reflexo.texture = boneco.sprite.texture
		_reflexo.offset = boneco.sprite.offset
		_reflexo.transform = boneco.transform * boneco.pivo.transform * boneco.sprite.transform
	if debug_caixas: caixas.queue_redraw()

var _eco_t := 0
## peso do golpe (só visual): recua um pouco na preparação, joga o corpo à frente no impacto e volta na recolhida
func _peso_golpe() -> float:
	if estado != "golpe" or golpe.is_empty() or not golpe.has("ativo") or no_ar(): return 0.0
	var a0: float = golpe["ativo"][0]; var a1: float = golpe["ativo"][1]
	var amp := 5.0 if golpe.get("forca", "") == "forte" else 3.0
	var t := boneco.t
	if t < a0: return -0.5 * amp * clampf(t / maxf(a0, 0.01), 0.0, 1.0) if t < a0 * 0.7 else lerpf(-0.5 * amp, amp, (t - a0 * 0.7) / maxf(a0 * 0.3, 0.01))
	if t <= a1 + 0.05: return amp
	return amp * clampf(1.0 - (t - a1 - 0.05) / 0.18, 0.0, 1.0)

## Iskra: uma silhueta de pó dourado repete o quadro do golpe um instante depois (só visual, some em 0,3 s)
func _soltar_eco() -> void:
	if personagem == "ISKRA":   # (18/12) um eco só, no impacto, atrás e sem ADD (scripts/esp_iskra.gd)
		EspIskra.eco_golpe(self); return
	var sp := boneco.sprite
	if sp.texture == null or get_parent() == null: return
	var g := Sprite2D.new()
	g.texture = sp.texture; g.centered = sp.centered; g.offset = sp.offset
	g.region_enabled = sp.region_enabled; g.region_rect = sp.region_rect
	g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	g.global_transform = sp.global_transform
	g.position += Vector2(-olhando * 7.0, 0.0)
	g.z_index = z_index - 1
	var c: Color = dados["eco"]
	g.modulate = Color(c.r * 1.4, c.g * 1.2, c.b * 0.7, 0.2)   # (18/12) eco mais leve: não lava a pose do golpe
	g.material = CanvasItemMaterial.new(); g.material.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
	get_parent().add_child(g)
	var tw := g.create_tween()
	tw.tween_property(g, "modulate:a", 0.0, 0.2).set_delay(0.03)
	tw.tween_callback(g.queue_free)

const REFLEXO := preload("res://shaders/reflexo.gdshader")
## reflexo do lutador no chão (palcos de piso polido ou molhado): uma cópia espelhada que some em pontilhado
func ligar_reflexo(forca: float, tom: Color) -> void:
	_espelho = Node2D.new(); _espelho.scale = Vector2(1, -1); _espelho.z_index = -2
	add_child(_espelho); move_child(_espelho, 0)
	_reflexo = Sprite2D.new(); _reflexo.centered = false; _reflexo.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var m := LuzPropria.copia(boneco, REFLEXO)
	m.set_shader_parameter("reflexo_forca", forca); m.set_shader_parameter("reflexo_tom", tom)
	_reflexo.material = m
	_espelho.add_child(_reflexo)

func _desenhar_caixas() -> void:
	if not debug_caixas: return
	for am in amostras_corpo():
		caixas.draw_circle(am[0] - global_position, am[1], Color(0.2, 0.6, 1.0, 0.25))
	if not golpe.is_empty() and golpe.has("osso"):
		var t := boneco.t
		var ativo: bool = t >= golpe["ativo"][0] and (golpe.get("ar", false) or t <= golpe["ativo"][1])
		var sg := _segmento_golpe()
		var cor := Color(1, 0.15, 0.1, 0.6) if ativo else Color(1, 1, 0.2, 0.25)
		var a: Vector2 = sg[0] - global_position; var b: Vector2 = sg[1] - global_position
		var r: float = golpe["raio"] * ppm
		caixas.draw_line(a, b, cor, r * 2.0)
		caixas.draw_circle(a, r, cor); caixas.draw_circle(b, r, cor)

static func textura_sombra() -> Texture2D:
	# compatibilidade com a tela de título antiga: elipse de borda dura
	var img := Image.create(64, 64, false, Image.FORMAT_RGBA8)
	for y in 64:
		for x in 64:
			if Vector2((x + 0.5 - 32) / 32.0, (y + 0.5 - 32) / 32.0).length() <= 1.0:
				img.set_pixel(x, y, Color(1, 1, 1, 1))
	return ImageTexture.create_from_image(img)


## Sombra no chão: elipse de pixels inteiros, meio transparente, sem borrão.
class Sombra extends Node2D:
	var largura := 40
	var alfa := 0.42
	func definir(l: int, a: float) -> void:
		l = maxi(8, l + (l % 2))
		if l != largura or absf(a - alfa) > 0.02:
			largura = l; alfa = a; queue_redraw()
	func _draw() -> void:
		var rx := largura / 2.0
		var ry := maxf(2.0, roundf(largura * 0.11))
		var cor := Color(0.06, 0.02, 0.1, alfa)
		var miolo := Color(0.03, 0.0, 0.06, alfa * 0.75)
		# linha por linha, para ficar com degraus de pixel; miolo mais escuro (contato do pé) e borda pontilhada
		for y in range(-int(ry), int(ry) + 1):
			var k := 1.0 - pow((y) / (ry + 0.5), 2.0)
			if k <= 0.0: continue
			var w := roundf(rx * sqrt(k))
			draw_rect(Rect2(-w + 1, y, w * 2.0 - 2, 1.0), cor)
			for bx in range(-int(w), int(w), 2):
				if absf(bx) > w - 3: draw_rect(Rect2(bx + (y & 1), y, 1, 1), cor)
			var wm := roundf(w * 0.6)
			if wm >= 2: draw_rect(Rect2(-wm, y, wm * 2.0, 1.0), miolo)
