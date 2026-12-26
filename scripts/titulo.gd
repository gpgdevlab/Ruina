extends Node2D
## Tela de título, escolha de lutador, escolha de palco e tela VS (base 480x270, coordenadas inteiras), com o céu e as
## ruínas do Santuário: as peças do desenho (cores, céus, faixas, letras) vêm de scripts/cartaz.gd.
## Grade de 10 colunas x 3 linhas, com os golpes de cada lado dela; a última casa é "?" (sorteia na hora de confirmar). P1: A/D/W/S escolhem, Enter (ou J/Espaço) confirma.
## P2 entra apertando ←/→ (ou Num 1 / Num Enter), escolhe com as setas e confirma com Num Enter ou Num 1.
## Nome, título e especial vêm de Personagens; retrato e sprites têm substitutos se ainda não existirem. Se só o P1 escolher, ele também escolhe o adversário da CPU (modo 1 jogador × CPU).
## Controle (joypad): o 1º é do P1 e o 2º do P2 — direcional ou analógico escolhem, A/Start confirma, B volta.
## Esc volta. Argumentos: --capturas/--demo pulam direto para a luta;
## --titulo-captura=arquivo.png salva a tela de título (e arquivo_escolha.png da escolha), ampliadas 3x.

const HUD := preload("res://scripts/hud.gd")
const ModoHistoria := preload("res://scripts/modo_historia.gd")
const MapaPalcos := preload("res://scripts/mapa_palcos.gd")
const ORDEM := Personagens.ORDEM
const VS_CURTO := 2.1     # segundos do VS sem conversa
const W := 480
const H := 270
const COLUNAS := 10
const CEL := Vector2i(32, 32)     # casa da grade: 30 do retrato de 32 + 1 de borda de cada lado
const PASSO := Vector2i(32, 32)
const GRADE := Vector2i(80, 163)  # no meio da tela: sobram 80 px de cada lado para os golpes
const COL_GOLPES := 72            # largura do texto dos golpes ao lado da grade
const BASE := 184                 # até onde vai a parte colorida da escolha
const FITA := 138                 # topo da fita de tinta com nome e golpes (os pés pisam nela)
const CORTE := [268, 212]         # diagonal entre os lados: x no topo e x em y = BASE
const PES := 143                  # chão dos lutadores na escolha
const MEIO_X := [138, 350]        # meio de cada lutador na escolha

var estado := "titulo"      # titulo, escolha, saindo, palco (escolha do palco), vs (tela VS antes da luta)
var opcao := 0              # menu do título: 0 = VERSUS, 1 = HISTÓRIA, 2 = OPÇÕES, 3 = SAIR (A/D ou setas)
const MENU := ["VERSUS", "TREINO", "HISTÓRIA", "OPÇÕES", "SAIR"]
const CZ := preload("res://scripts/cartaz.gd")
const CTRL := preload("res://scripts/controles.gd")
# palco vivo ao fundo de todas as telas (CenarioPixel numa camada própria, com a "câmera" passeando)
var camada_palco: CanvasLayer
var mod_palco: CanvasModulate
var palco_fundo: Node2D
var palco_id := ""
var mapa: MapaPalcos           # escolha do palco: planetas e, dentro deles, os palcos
var historia := false       # escolha do modo história: só o 1P escolhe, a CPU é sorteada
var cursor := [0, 1]
var skin := [0, 0]           # roupa escolhida de cada lado (índice em Skins.opcoes)
var confirmado := [false, false]
var p2_entrou := false
var t := 0.0
var t_estado := 0.0
var t_conf := [0.0, 0.0]
var captura := ""
var mundo_captura := 4
var falas: Array = []       # o que os dois se dizem no VS: [{"lado", "texto", "em"}], vazio se não são rivais
var vs_dura := VS_CURTO     # segundos de VS até a luta
var vs_captura: PackedStringArray = []

var ui: Control
var suportes := [null, null]   # Node2D no ponto do chão de cada lutador da escolha
var bonecos := [null, null]    # Sprites.Boneco (folha pixel)
var tex_logo: Texture2D = preload("res://assets/ui/logo.png")
var _retratos := {}            # cache: a textura precisa continuar viva até o desenho ir para a tela
var fundo: Node2D              # o cartaz atrás dos lutadores (título e escolha)
var _cmd: Node2D               # golpes especiais da escolha (por cima da ui)
var _chave_cmd := []
var _tela: CanvasItem          # onde _r()/_txt() desenham (a ui ou a camada de comandos)

func _ret(id: String, n: int, roupa := 0) -> Texture2D:
	var k := "%s_%d_%d" % [id, n, roupa]
	if not _retratos.has(k): _retratos[k] = HUD.carregar_retrato(id, n, Skins.opcoes(id)[roupa][0])
	return _retratos[k]

func _ready() -> void:
	_ajustar_janela()
	Som.parar_ambiente()
	var args := OS.get_cmdline_user_args()
	ModoHistoria.ativo = false
	Personagens.treino = false
	for a in args:
		if a == "--titulo-historia": opcao = MENU.find("HISTÓRIA")
		if a == "--titulo-treino": opcao = MENU.find("TREINO")   # teste: captura com HISTÓRIA marcada
		if a.begins_with("--capturas=") or a == "--demo":
			get_tree().change_scene_to_file.call_deferred("res://scenes/main.tscn"); return
		if a.begins_with("--titulo-captura="): captura = a.split("=")[1]
		if a.begins_with("--titulo-vs="): vs_captura = a.split("=")[1].split(",")   # teste: fotografa a tela VS de cada par (A,B,C,D: A x B e C x D; A:1 = com a roupa 1)
		if a.begins_with("--titulo-mundo="): mundo_captura = int(a.split("=")[1])
		if a == "--titulo-opcoes": opcao = MENU.find("OPÇÕES")
		if a.begins_with("--escolha="):   # teste: cursores iniciais, ex.: --escolha=CALYX,ODRANE
			var l := a.split("=")[1].split(",")
			Personagens.p1 = l[0]; Personagens.p2 = l[1] if l.size() > 1 else l[0]
			_sortear_teste = l[0] == "?"
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	cursor = [ORDEM.find(Personagens.p1), ORDEM.find(Personagens.p2)]
	for i in 2: cursor[i] = maxi(0, cursor[i])
	if _sortear_teste: cursor[0] = ORDEM.size()
	_cena()
	var cl := CanvasLayer.new(); add_child(cl)
	mapa = MapaPalcos.new(); mapa.visible = false; cl.add_child(mapa)
	ui = Control.new(); ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE; ui.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ui.draw.connect(_desenhar)
	cl.add_child(ui)
	# os golpes só mudam com o lutador marcado ou com a entrada do P2: camada filha, redesenhada só nessas horas
	_cmd = Node2D.new(); _cmd.name = "Comandos"; ui.add_child(_cmd)
	_cmd.draw.connect(_desenhar_comandos)
	_mudar_estado("titulo")
	# tecla/botão que já vinha segurado da cena anterior (ex.: socando no fim da luta) não conta como aperto novo
	for k in _TODAS: _seguradas[k] = _pressionado(k)

## A janela padrão é 1440x810 (3x a tela base). Numa tela menor (notebook 1366x768, por exemplo) ela passaria
## da borda e cortaria a HUD: aqui ela encolhe para o maior múltiplo inteiro de 480x270 que cabe na área útil
## (pixels continuam iguais e nítidos). Só encolhe, nunca aumenta; tela cheia não é mexida.
static var _janela_ajustada := false
func _ajustar_janela() -> void:
	if _janela_ajustada or DisplayServer.get_name() == "headless": return
	_janela_ajustada = true
	var jan := get_window()
	if jan.mode != Window.MODE_WINDOWED: return
	var tela := DisplayServer.screen_get_usable_rect(jan.current_screen)
	if tela.size.x <= 0 or tela.size.y <= 0: return
	var borda := DisplayServer.window_get_size_with_decorations() - jan.size   # barra de título e bordas
	var cabe := tela.size - borda
	if jan.size.x <= cabe.x and jan.size.y <= cabe.y: return
	var k := maxi(1, mini(cabe.x / W, cabe.y / H))
	var novo := Vector2i(W * k, H * k)
	jan.size = novo   # pela Window (e não direto no DisplayServer) para o estiramento da tela acompanhar
	jan.position = tela.position + (tela.size - novo - borda) / 2

# ---------------------------------------------------------------- cena
func _cena() -> void:
	camada_palco = CanvasLayer.new(); camada_palco.layer = -5; add_child(camada_palco)
	mod_palco = CanvasModulate.new(); camada_palco.add_child(mod_palco)
	var ids := Cenarios.ids()
	_trocar_palco(ids[randi() % ids.size()] if not ids.is_empty() else "santuario")
	fundo = Node2D.new(); add_child(fundo)
	fundo.draw.connect(_desenhar_fundo)
	for i in 2:
		var s := Node2D.new(); add_child(s); suportes[i] = s

## troca o palco do fundo (o mesmo CenarioPixel da luta, só que guiado por centro_fixo)
func _trocar_palco(id: String) -> void:
	if id == palco_id and palco_fundo: return
	if palco_fundo: palco_fundo.queue_free()
	palco_id = id
	palco_fundo = CenarioPixel.new(); palco_fundo.usar(id)
	camada_palco.add_child(palco_fundo)
	_mover_palco()

## passeio lento da câmera pelo palco (centro x entre -200 e 200)
func _mover_palco() -> void:
	if palco_fundo == null: return
	var c := Vector2(roundf(sin(t * 0.06) * 200.0), -110.0)
	if estado == "palco": c.x = palco_fundo.vitrine(c.x)   # a janela do mapa é estreita: fica no que o palco tem de seu
	palco_fundo.centro_fixo = c
	# no mapa, o palco aparece por uma janela: o centro da câmera vai para o meio dela
	var meio := mapa.centro_palco() if mapa and mapa.visible else Vector2(240.0, 135.0)
	camada_palco.offset = meio - c

## o que aparece em cada estado: no título e na escolha o cartaz cobre tudo; no mapa e no VS o palco fica vivo atrás
func _aplicar_visual() -> void:
	mod_palco.color = Color.WHITE
	if mapa: mapa.visible = estado in ["palco", "vs"]
	var escolha := estado in ["escolha", "saindo"]
	fundo.visible = escolha or estado == "titulo"
	for i in 2: suportes[i].visible = escolha and not (historia and i == 1)

## id do lutador marcado no lado ("" = a casa "?")
func _id(lado: int) -> String:
	return ORDEM[cursor[lado]] if cursor[lado] < ORDEM.size() else ""

## folha pixel do personagem (ou a do substituto, se a dele ainda não existir)
static func folha_pixel(id: String) -> String:
	return Personagens.folha(id)["caminho"]

func _trocar_modelo(lado: int) -> void:
	var id := _id(lado)
	if id == "":
		_tirar_boneco(lado); return
	_por_boneco(lado, id, skin[lado], MEIO_X[lado], PES)
	if lado == 1 and cursor[0] == cursor[1] and skin[0] == skin[1]:
		bonecos[1].sprite.modulate *= Personagens.dados(id).get("tom_alt", Color(0.85, 0.85, 0.85))

func _tirar_boneco(lado: int) -> void:
	bonecos[lado] = null
	for c in suportes[lado].get_children(): c.queue_free()

## põe o lutador parado no lado, com a borda de papel em volta; x = meio do desenho dele, y = chão
func _por_boneco(lado: int, id: String, roupa: int, x: int, y: int) -> void:
	_tirar_boneco(lado)
	var fo := Personagens.folha(id)
	var m := Sprites.Boneco.new(fo["caminho"] if fo["substituto"] else Skins.caminho(fo["caminho"], id, roupa))
	m.sprite.modulate = fo["tom"]
	m.sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	LuzPropria.vestir(m, Personagens.dados(id), roupa)   # mesmo acabamento e mesma luz da luta
	var esc := 63.0 / m.ppm
	m.scale = Vector2(esc, esc)
	m.olhando = 1 if lado == 0 else -1   # um de frente para o outro
	suportes[lado].add_child(CZ.Recorte.new(m)); suportes[lado].add_child(m); bonecos[lado] = m
	m.tocar("idle")
	suportes[lado].position = Vector2(x - _meio(m, esc) * m.olhando, y)
	m.t = 0.37 * lado

## onde fica o meio do desenho do lutador parado, a partir do eixo do corpo (armas e caudas contam)
func _meio(m: Node2D, esc: float) -> int:
	var frente := 0.0
	var costas := 0.0
	for q in m.folha["anims"]["idle"]["quadros"]:
		frente = maxf(frente, (q["tex"].get_width() - q["origem"].x) * esc)
		costas = maxf(costas, q["origem"].x * esc)
	return int((frente - costas) / 2.0)

func _golpe_de_confirmacao(lado: int) -> void:
	Som.tela("ok"); Som.apresenta(_id(lado), Skins.id_de(lado + 1, _id(lado)), lado)
	t_conf[lado] = t
	if bonecos[lado]: bonecos[lado].tocar("cross", 1.0, true, "idle")

func _mudar_estado(e: String) -> void:
	estado = e; t_estado = 0.0
	Som.musica("titulo" if e == "titulo" else "selecao")
	_aplicar_visual()
	if e == "titulo":
		Som.tela("logo")
		_tirar_boneco(0); _tirar_boneco(1)
	if e == "escolha":
		confirmado = [false, false]; p2_entrou = false
		for i in 2: skin[i] = Skins.de(i + 1, _id(i)) if _id(i) != "" else 0
		Skins.p1 = skin[0]; Skins.p2 = skin[1]
		_trocar_modelo(0); _trocar_modelo(1)

# ---------------------------------------------------------------- entrada
## Teclas são KEY_*; botões do controle são textos "j<aparelho>_<comando>" (ex.: "j0_ok", "j1_esq").
const _TECLAS := [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, KEY_A, KEY_D, KEY_W, KEY_S, KEY_LEFT, KEY_RIGHT, KEY_UP, KEY_DOWN, KEY_KP_1, KEY_ESCAPE]
const _CMD_JOY := ["esq", "dir", "cima", "baixo", "ok", "volta"]
const _LIMIAR_EIXO := 0.5
static var _TODAS: Array = _todas()
static func _todas() -> Array:
	var r: Array = _TECLAS.duplicate()
	for dev in 2:
		for c in _CMD_JOY: r.append("j%d_%s" % [dev, c])
	# ações dos jogadores (seguem as teclas e botões escolhidos em OPÇÕES)
	for j in [1, 2]:
		for a in ["esq", "dir", "cima", "baixo", "jab", "direto"]: r.append("p%d_%s" % [j, a])
	return r

static func _pressionado(k) -> bool:
	if k is int: return Input.is_physical_key_pressed(k)
	if String(k).begins_with("p"): return Input.is_action_pressed(k)
	# "jN_..." = controle do jogador N+1 (o 1º conectado é do P1, o 2º do P2; segue o hot-plug)
	var dev: int = CTRL.dispositivo[int(String(k)[1]) + 1]
	if dev < 0: return false
	match String(k).substr(3):
		"esq": return Input.is_joy_button_pressed(dev, JOY_BUTTON_DPAD_LEFT) or Input.get_joy_axis(dev, JOY_AXIS_LEFT_X) < -_LIMIAR_EIXO
		"dir": return Input.is_joy_button_pressed(dev, JOY_BUTTON_DPAD_RIGHT) or Input.get_joy_axis(dev, JOY_AXIS_LEFT_X) > _LIMIAR_EIXO
		"cima": return Input.is_joy_button_pressed(dev, JOY_BUTTON_DPAD_UP) or Input.get_joy_axis(dev, JOY_AXIS_LEFT_Y) < -_LIMIAR_EIXO
		"baixo": return Input.is_joy_button_pressed(dev, JOY_BUTTON_DPAD_DOWN) or Input.get_joy_axis(dev, JOY_AXIS_LEFT_Y) > _LIMIAR_EIXO
		"ok": return Input.is_joy_button_pressed(dev, JOY_BUTTON_A) or Input.is_joy_button_pressed(dev, JOY_BUTTON_START)
		"volta": return Input.is_joy_button_pressed(dev, JOY_BUTTON_B) or Input.is_joy_button_pressed(dev, JOY_BUTTON_BACK)
	return false

var _sortear_teste := false
var _seguradas := {}
func _apertou(teclas: Array) -> bool:
	for k in teclas:
		if _pressionado(k) and not _seguradas.get(k, false):
			return true
	return false

func _process(dt: float) -> void:
	t += dt; t_estado += dt
	for bo in bonecos:
		if bo and is_instance_valid(bo) and bo.is_inside_tree(): bo.avancar(dt)
	match estado:
		"titulo":
			if _apertou([KEY_A, KEY_LEFT, KEY_W, KEY_UP, "j0_esq", "j1_esq", "p1_esq", "j0_cima", "j1_cima", "p1_cima"]): opcao = posmod(opcao - 1, MENU.size()); Som.tela("mover")
			if _apertou([KEY_D, KEY_RIGHT, KEY_S, KEY_DOWN, "j0_dir", "j1_dir", "p1_dir", "j0_baixo", "j1_baixo", "p1_baixo"]): opcao = posmod(opcao + 1, MENU.size()); Som.tela("mover")
			if _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "j1_ok", "p1_jab"]):
				var item: String = MENU[opcao]
				Som.tela("ok" if item != "SAIR" else "voltar")
				if item == "SAIR":
					Memoria.fechar(get_tree()); return
				if item == "OPÇÕES":
					get_tree().change_scene_to_file("res://scenes/opcoes.tscn"); return
				historia = item == "HISTÓRIA"
				Personagens.treino = item == "TREINO"
				if Personagens.treino: p2_entrou = false
				_mudar_estado("escolha")
		"escolha":
			_escolha()
		"palco":
			_escolha_palco()
		"vs":
			# a janela do mapa cresce até o palco tomar a tela; as faixas do VS batem por cima
			if mapa.abre >= 1.0: mapa.visible = false
			for f in falas:
				if not f.has("tocou") and t_estado >= f["em"]: f["tocou"] = true; Som.tela("pagina")
			var pulou := not falas.is_empty() and t_estado > 0.6 and _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "j1_ok"])
			if (t_estado > vs_dura or pulou) and not _indo:
				_indo = true
				get_tree().change_scene_to_file("res://scenes/main.tscn")
	_mover_palco()
	camada_palco.visible = estado == "vs" or estado == "palco" and mapa.mostra_palco()
	for k in _TODAS:
		_seguradas[k] = _pressionado(k)
	ui.queue_redraw()
	if fundo.visible: fundo.queue_redraw()
	_pre_carregar()
	_capturar()
	_cmd.visible = estado in ["escolha", "saindo"]
	var chave := [cursor[0], cursor[1], p2_entrou, CTRL.vez]
	if _cmd.visible and chave != _chave_cmd:
		_chave_cmd = chave; _cmd.queue_redraw()

## Lê em segundo plano as folhas de quem está perto de cada cursor e a biblioteca de FX, depois que o logotipo já entrou:
## andar pela grade não engasga ao chegar num lutador novo. Passou de GUARDA folhas (cada roupa conta), esquece quem ficou longe.
const GUARDA := 16
var _fx_lido := false
func _pre_carregar() -> void:
	if t < 0.6: return
	if not _fx_lido: _fx_lido = true; FX.biblioteca(); return
	if Engine.get_process_frames() % 6 != 0: return
	var perto := []
	for lado in 2:
		for d in [0, 1, -1, 2, -2, COLUNAS, -COLUNAS]:
			var k: int = posmod(cursor[lado] + d, ORDEM.size() + 1)
			if k < ORDEM.size() and ORDEM[k] not in perto: perto.append(ORDEM[k])
	if Memoria.guardadas() > GUARDA: Memoria.manter_so(perto, [_id(0), _id(1)])
	for id in perto:
		if not Memoria.adiantar(id, folha_pixel(id)): return   # um de cada vez

func _mover(lado: int, d: int) -> void:
	var igual_antes: bool = cursor[0] == cursor[1]
	cursor[lado] = posmod(cursor[lado] + d, ORDEM.size() + 1)
	_trocou(lado, igual_antes)

## troca de linha na grade (mesma coluna): d = -1 sobe, 1 desce; nas pontas dá a volta
func _mover_linha(lado: int, d: int) -> void:
	var igual_antes: bool = cursor[0] == cursor[1]
	var n := ORDEM.size() + 1   # + a casa "?"
	var linhas := (n + COLUNAS - 1) / COLUNAS
	var lin := posmod(cursor[lado] / COLUNAS + d, linhas)
	# a última linha pode ser mais curta e centralizada: anda pela posição na tela, não pela coluna
	var mx: int = (cursor[lado] % COLUNAS) * 2 + _recuo(cursor[lado])
	var ini: int = lin * COLUNAS
	var fim := mini(ini + COLUNAS, n) - 1
	cursor[lado] = clampi(ini + (mx - _recuo(ini)) / 2, ini, fim)
	_trocou(lado, igual_antes)

func _trocou(lado: int, igual_antes: bool) -> void:
	Som.tela("mover", -2.0)
	skin[lado] = 0; Skins.p1 = skin[0]; Skins.p2 = skin[1]
	_trocar_modelo(lado)
	# o P2 ganha outro tom quando os dois escolhem o mesmo: refaz o boneco dele se isso mudou
	if lado == 0 and igual_antes != (cursor[0] == cursor[1]): _trocar_modelo(1)

## a casa "?" vira um lutador de verdade na hora de confirmar
func _confirmar_lado(lado: int) -> void:
	if _id(lado) == "":
		cursor[lado] = randi() % ORDEM.size(); skin[lado] = 0
		_trocar_modelo(lado)
		if lado == 0 and cursor[0] == cursor[1]: _trocar_modelo(1)
	confirmado[lado] = true; _golpe_de_confirmacao(lado)

## modo história: só o 1P escolhe (A D W S, setas ou controle) e confirma; o modo sorteia os rivais
func _escolha_historia() -> void:
	if _apertou([KEY_ESCAPE, "j0_volta"]):
		Som.tela("voltar")
		_mudar_estado("titulo"); return
	if confirmado[0]: return
	if _apertou([KEY_A, KEY_LEFT, "j0_esq", "p1_esq"]): _mover(0, -1)
	if _apertou([KEY_D, KEY_RIGHT, "j0_dir", "p1_dir"]): _mover(0, 1)
	if _apertou([KEY_W, KEY_UP, "j0_cima", "p1_cima"]): _mover_linha(0, -1)
	if _apertou([KEY_S, KEY_DOWN, "j0_baixo", "p1_baixo"]): _mover_linha(0, 1)
	if _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "p1_jab"]):
		_confirmar_lado(0)
		ModoHistoria.iniciar(ORDEM[cursor[0]])
		estado = "saindo"
		await get_tree().create_timer(1.1).timeout
		get_tree().change_scene_to_file(ModoHistoria.CENA)

func _escolha() -> void:
	if historia:
		_escolha_historia(); return
	if _apertou([KEY_ESCAPE, "j0_volta", "j1_volta"]):
		Som.tela("voltar")
		if confirmado[1]: confirmado[1] = false
		elif confirmado[0]: confirmado[0] = false
		else: _mudar_estado("titulo")
		return
	# P2 entra na luta ao mexer nas setas ou apertar Num 1 / Num Enter
	if not p2_entrou and not confirmado[1] and not Personagens.treino and _apertou([KEY_LEFT, KEY_RIGHT, KEY_KP_1, KEY_KP_ENTER, "j1_esq", "j1_dir", "j1_ok", "p2_esq", "p2_dir", "p2_jab"]):
		p2_entrou = true; Som.tela("entra")
		return
	# lado que o P1 controla: o dele, ou o da CPU depois de confirmar (se o P2 não entrou)
	var lado_p1 := 0 if not confirmado[0] else (1 if not p2_entrou and not confirmado[1] else -1)
	if lado_p1 >= 0:
		if _apertou([KEY_A, "j0_esq", "p1_esq"]): _mover(lado_p1, -1)
		if _apertou([KEY_D, "j0_dir", "p1_dir"]): _mover(lado_p1, 1)
		if _apertou([KEY_W, "j0_cima", "p1_cima"]): _mover_linha(lado_p1, -1)
		if _apertou([KEY_S, "j0_baixo", "p1_baixo"]): _mover_linha(lado_p1, 1)
		if _apertou([KEY_ENTER, KEY_SPACE, KEY_J, "j0_ok", "p1_jab"]):
			_confirmar_lado(lado_p1)
	if p2_entrou and not confirmado[1]:
		if _apertou([KEY_LEFT, "j1_esq", "p2_esq"]): _mover(1, -1)
		if _apertou([KEY_RIGHT, "j1_dir", "p2_dir"]): _mover(1, 1)
		if _apertou([KEY_UP, "j1_cima", "p2_cima"]): _mover_linha(1, -1)
		if _apertou([KEY_DOWN, "j1_baixo", "p2_baixo"]): _mover_linha(1, 1)
		if _apertou([KEY_KP_ENTER, KEY_KP_1, "j1_ok", "p2_jab"]):
			_confirmar_lado(1)
	if confirmado[0] and confirmado[1] and t_estado > 0.0:
		Personagens.p1 = ORDEM[cursor[0]]; Personagens.p2 = ORDEM[cursor[1]]
		Personagens.p1_humano = true; Personagens.p2_humano = p2_entrou
		estado = "saindo"
		# carrega já (durante a animação de confirmação) a biblioteca de FX, que senão é lida no 1º acerto/pouso
		# da luta e trava um quadro (~10 ms medidos)
		FX.biblioteca()
		await get_tree().create_timer(0.7).timeout
		if estado != "saindo": return
		estado = "palco"; t_estado = 0.0
		Som.tela("mapa_sai")
		mapa.reiniciar()
		_aplicar_visual()

var _indo := false
## a dificuldade só existe contra a CPU (com 2P não há CPU; no treino o boneco tem os próprios modos)
func _tem_dificuldade() -> bool:
	return not p2_entrou and not Personagens.treino and not historia

## escolha do palco (versus), no mapa dos planetas (mapa_palcos.gd): ◄ ► anda, ▲ ▼ muda a dificuldade da CPU, confirma
## entra no planeta e depois vai para a tela VS; ESC sai do planeta e depois volta para a escolha do adversário
func _escolha_palco() -> void:
	var lado := int(_apertou([KEY_D, KEY_RIGHT, "j0_dir", "j1_dir"])) - int(_apertou([KEY_A, KEY_LEFT, "j0_esq", "j1_esq"]))
	if lado != 0:
		mapa.andar(lado); _ver_palco(); Som.tela("mover")
		if mapa.nivel == "sistema": Som.tela("mundo_" + mapa.mundo_marcado())
	if _tem_dificuldade():
		var d := int(_apertou([KEY_W, KEY_UP, "j0_cima"])) - int(_apertou([KEY_S, KEY_DOWN, "j0_baixo"]))
		if d != 0 and Dificuldade.mudar(d): Som.tela("mover")
	if _apertou([KEY_ESCAPE, "j0_volta", "j1_volta"]):
		if mapa.voltar(): Som.tela("mapa_sai"); Som.parar_ambiente(); return
		Som.tela("voltar")
		confirmado[1] = false
		estado = "escolha"; t_estado = 0.0
		_aplicar_visual(); return
	if _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "j1_ok"]): _confirmar_palco()

func _confirmar_palco() -> void:
	var id: String = mapa.confirmar()
	if id == "":   # entrou no planeta
		Som.tela("ok"); Som.tela("mapa_entra"); _ver_palco(); return
	Cenarios.escolhido = id
	Som.tela("comeca"); Som.parar_musica(1.6); Som.ambiente(id)
	for i in 2: Som.apresenta(_id(i), Skins.id_de(i + 1, _id(i)), i, -2.0, 0.62 + 0.5 * i)
	_trocar_palco(id)
	_abrir_vs()
	_aplicar_visual()

## Rivais trocam uma frase cada no VS, que então dura o tempo de ler as duas (confirmar pula). No treino não: é entrar e bater.
func _abrir_vs() -> void:
	estado = "vs"; t_estado = 0.0; vs_dura = VS_CURTO
	falas = [] if Personagens.treino else ModoHistoria.rivalidade(_id(0), _id(1))
	var em := 0.75
	for f in falas:
		f["em"] = em; em += 0.8 + 0.032 * String(f["texto"]).length()
	if not falas.is_empty(): vs_dura = em + 0.4

## o palco marcado no planeta é o que fica vivo atrás da janela do mapa
func _ver_palco() -> void:
	if mapa.nivel == "planeta": _trocar_palco(mapa.palco_marcado()); Som.ambiente(mapa.palco_marcado(), 5.0)

## Roupa (skins.gd), na escolha e antes de confirmar: P1 troca com K (o lado que ele controla, inclusive o da CPU),
## P2 com Num 2. Fica num _input próprio para não mexer no laço de teclas de _escolha().
func _input(ev: InputEvent) -> void:
	if estado != "escolha" or ev.is_echo(): return
	if ev.is_action_pressed("p1_direto"):
		var lado_p1 := 0 if not confirmado[0] else (1 if not p2_entrou and not confirmado[1] else -1)
		if lado_p1 >= 0: _trocar_skin(lado_p1)
	elif ev.is_action_pressed("p2_direto") and p2_entrou and not confirmado[1]:
		_trocar_skin(1)

## próxima roupa do lado (volta para a normal depois da última)
func _trocar_skin(lado: int) -> void:
	if _id(lado) == "": return
	var n := Skins.quantas(_id(lado))
	if n <= 1: return
	var igual_antes: bool = cursor[0] == cursor[1] and skin[0] == skin[1]
	skin[lado] = (skin[lado] + 1) % n
	Som.tela("roupa")
	Skins.p1 = skin[0]; Skins.p2 = skin[1]
	_trocar_modelo(lado)
	if lado == 0 and igual_antes != (cursor[0] == cursor[1] and skin[0] == skin[1]): _trocar_modelo(1)

# ---------------------------------------------------------------- desenho
func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	if w > 0 and h > 0: _tela.draw_rect(Rect2(x, y, w, h), c)

func _desenhar() -> void:
	_tela = ui
	if estado == "titulo": _desenhar_titulo()
	elif estado == "palco": _desenhar_palco()
	elif estado == "vs": _desenhar_vs()
	else: _desenhar_escolha()

func _desenhar_fundo() -> void:
	if estado == "titulo": _fundo_titulo()
	else: _fundo_escolha()

# ---- título
const GOLPE := 0.30          # quando o golpe parte o logotipo
# medidas do logotipo (ui_cartaz.py mostra quando gera): lugar na tela, altura do corte em x = 0, inclinação e até onde vai a luz
const LOGO_POS := Vector2(0, 4)
const LOGO_CORTE := 78.4
const LOGO_INCL := 0.115
const LOGO_X := [81, 400]

func _fundo_titulo() -> void:
	CZ.ceu(fundo, PackedVector2Array([Vector2.ZERO, Vector2(W, 0), Vector2(W, H), Vector2(0, H)]), 0)
	# as ruínas andam devagar atrás do nome
	CZ.ruinas(fundo, -150 + int(roundf(sin(t * 0.12) * 24.0)), 214, Color8(29, 15, 51))
	# o nome cai inteiro, leva o golpe e a metade de baixo escorrega (o corte e a posição final já vêm na imagem)
	var cai := maxi(0, int((0.16 - t_estado) * 900.0))
	var k := clampf((t_estado - GOLPE) / 0.10, 0.0, 1.0)
	var tam := Vector2(tex_logo.get_size())
	var ye := LOGO_CORTE; var yd := LOGO_CORTE - tam.x * LOGO_INCL
	for parte in [[Vector2(0, 0), Vector2(tam.x, 0), Vector2(tam.x, yd), Vector2(0, ye), Vector2(0, -cai)],
			[Vector2(0, ye), Vector2(tam.x, yd), Vector2(tam.x, tam.y), Vector2(0, tam.y), Vector2(-5, -4) * (1.0 - k) - Vector2(0, cai)]]:
		var pol := PackedVector2Array(); var uv := PackedVector2Array()
		for i in 4: pol.append(parte[i] + (parte[4] as Vector2).round()); uv.append(parte[i] / tam)
		pol = PackedVector2Array(Array(pol).map(func(v): return v + LOGO_POS))
		fundo.draw_colored_polygon(pol, Color.WHITE, uv, tex_logo)
	# o risco de luz corre junto com o golpe e fica aceso na fresta
	var g := clampf((t_estado - GOLPE + 0.05) / 0.12, 0.0, 1.0)
	if g > 0.0:
		var ultimo := int(lerpf(LOGO_X[0], LOGO_X[1], g))
		for x in range(LOGO_X[0], ultimo):
			fundo.draw_rect(Rect2(x, LOGO_POS.y + roundf(ye + 1.0 - x * LOGO_INCL), 1, 1 if g >= 1.0 else 2), CZ.LUZ)
	# chão: a mesma tinta das ruínas, com um fio de luz no horizonte
	CZ.chao(fundo, 212)

## menu deitado no chão: os espaços entre os itens são iguais
func _desenhar_titulo() -> void:
	var soma := 0
	for m in MENU: soma += CZ.larg(CZ.M, m)
	var vao := (W - 40 - soma) / MENU.size()
	var x := 20 + vao / 2
	for i in MENU.size():
		var w := CZ.larg(CZ.M, MENU[i])
		if i == opcao: CZ.faixa(ui, x - 15, 227, w + 23, 20, CZ.AMA, 7)
		CZ.txt(ui, CZ.M, x, 242, MENU[i], CZ.TINTA if i == opcao else CZ.OSSO)
		x += w + vao
	CZ.dica(ui, "A D  ESCOLHER    ENTER  CONFIRMA", CZ.CINZA)

# ---- mapa e VS
## por cima do mapa dos planetas: título, dificuldade, comandos e quem luta
func _desenhar_palco() -> void:
	var no_planeta: bool = mapa.nivel == "planeta"
	CZ.faixa(ui, 134, 0, 205, 22, CZ.TINTA, -8)
	CZ.txt(ui, CZ.M, W / 2, 16, "ESCOLHA O PALCO" if no_planeta else "ESCOLHA O MUNDO", CZ.OSSO, 0)
	var dica := "A D  %s    " % ("PALCO" if no_planeta else "MUNDO")
	if _tem_dificuldade():
		dica += "W S  DIFICULDADE    "; _desenhar_dificuldade()
	dica += "ENTER  %s    ESC  VOLTA" % ("LUTAR" if no_planeta or mapa.cursor == 0 else "ENTRAR")
	CZ.dica(ui, dica)
	# quem luta, nos cantos de cima
	for lado in 2:
		var x := 6 if lado == 0 else W - 40
		_r(x + 2, 8, 34, 34, CZ.TINTA); _r(x, 6, 34, 34, CZ.OSSO); _r(x + 1, 7, 32, 32, CZ.LADO[lado])
		var r := _ret(_id(lado), 32, skin[lado])
		if r: ui.draw_texture(r, Vector2(x + 1, 7))
		CZ.etiqueta(ui, CZ.P, x if lado == 0 else x + 34, 36, _quem(lado), CZ.OSSO, CZ.TINTA, -1 if lado == 0 else 1, 3)

## embaixo do título: "CPU" e os três níveis, com o escolhido marcado
func _desenhar_dificuldade() -> void:
	var cores := [Color8(130, 214, 120), CZ.AMA, Color8(255, 104, 84)]
	CZ.faixa(ui, 145, 22, 191, 13, CZ.TINTA2, -5)
	CZ.txt(ui, CZ.P, 150, 31, "CPU", CZ.OSSO)
	for i in Dificuldade.NIVEIS.size():
		var sel := i == Dificuldade.nivel; var x := 196 + i * 50
		if sel: CZ.faixa(ui, x - 23, 24, 46, 9, cores[i], -3)
		CZ.txt(ui, CZ.P, x, 31, Dificuldade.NIVEIS[i]["nome"], CZ.TINTA if sel else CZ.CINZA, 0)

## tela VS antes da luta: as duas metades batem no meio, com os retratos dobrados; o palco segue vivo em cima e embaixo
func _desenhar_vs() -> void:
	var k := clampf((t_estado - 0.12) / 0.22, 0.0, 1.0); k = k * k
	var abre := int(6.0 * maxf(0.0, 1.0 - absf(t_estado - 0.40) / 0.06))   # recuo do choque
	const Y0 := 44; const Y1 := 204
	if k > 0.0:
		for lado in 2:
			var sinal := -1 if lado == 0 else 1
			var dx := int(sinal * (1.0 - k) * 300.0) + sinal * abre
			var id := _id(lado)
			var pol := PackedVector2Array([Vector2(-60, Y0), Vector2(264, Y0), Vector2(208, Y1), Vector2(-60, Y1)] if lado == 0 \
				else [Vector2(272, Y0), Vector2(540, Y0), Vector2(540, Y1), Vector2(216, Y1)])
			for i in 4: pol[i].x += dx
			# o mesmo céu da escolha, com um fio de luz em volta; as ruínas chegam junto com o lutador
			for f in [[3, CZ.TINTA], [1, CZ.LUZ]]:
				var n: float = f[0]; var meio := n * -sinal
				ui.draw_colored_polygon(PackedVector2Array([pol[0] + Vector2(meio if lado == 1 else 0.0, -n), pol[1] + Vector2(meio if lado == 0 else 0.0, -n),
					pol[2] + Vector2(meio if lado == 0 else 0.0, n), pol[3] + Vector2(meio if lado == 1 else 0.0, n)]), f[1])
			CZ.ceu(ui, pol, lado)
			var topo := float(Y1 - CZ.RUINAS.get_height()); var xt := lerpf(pol[1].x if lado == 0 else pol[0].x, pol[2].x if lado == 0 else pol[3].x, (topo - Y0) / (Y1 - Y0))
			CZ.ruinas(ui, -150 + dx, Y1, [Color8(122, 48, 88), Color8(42, 22, 80)][lado], PackedVector2Array([Vector2(pol[0].x if lado == 0 else xt, topo), Vector2(xt if lado == 0 else pol[1].x, topo), pol[2], pol[3]]))
			var des := CZ.desenho(id, ["sol", "noite"][lado], Skins.opcoes(id)[skin[lado]][0])
			if des == null: CZ.retrato(ui, _ret(id, 96, skin[lado]), (6 if lado == 0 else W - 198) + dx, Y0 + 6, Rect2(0, 2, 96, 77), 2, lado == 1, Color.WHITE, 2)
			else:   # a cabeça passa da moldura; o da direita é espelhado para encarar o outro
				ui.draw_set_transform(Vector2((-14 if lado == 0 else W + 14) + dx, Y1 - des.get_height()), 0.0, Vector2(-sinal, 1))
				ui.draw_texture(des, Vector2.ZERO)
				ui.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			# nome em cima da fita de tinta
			var w := CZ.larg(CZ.X, id) + 26
			CZ.faixa(ui, (-20 if lado == 0 else W + 14 - w) + dx, 172, w + 6, 40, CZ.TINTA, 12 if lado == 0 else -12)
			CZ.txt(ui, CZ.X, (8 if lado == 0 else W - 8) + dx, 200, id, CZ.OSSO, -1 if lado == 0 else 1)
			var quem := _quem(lado)
			if lado == 1 and _tem_dificuldade(): quem += "  " + Dificuldade.nome()
			CZ.txt(ui, CZ.P, (9 if lado == 0 else W - 9) + dx, 209, quem, CZ.AMA, -1 if lado == 0 else 1)
	if t_estado > 0.34:
		var tremor := 0 if t_estado > 0.55 else randi_range(-2, 2)
		CZ.letras(ui, W / 2 - CZ.larg_letras("VS") + tremor, 88, "VS", CZ.OSSO, CZ.TINTA, 1.0, PackedInt32Array(), 2)
	if t_estado > 0.36 and t_estado < 0.42: _r(0, 0, W, H, CZ.LUZ)
	if not falas.is_empty(): _desenhar_falas()
	elif t_estado > 0.6:
		var nome_palco := Cenarios.nome(palco_id); var mundo := Planetas.nome_do(palco_id)
		var w := maxi(CZ.larg(CZ.G, nome_palco), 80) + 40
		CZ.faixa(ui, W / 2 - w / 2 - 4, 224, w, 34, CZ.TINTA, 9)
		CZ.txt(ui, CZ.P, W / 2, 233, mundo if mundo != "" else "PALCO", CZ.AMA, 0)
		CZ.txt(ui, CZ.G, W / 2, 253, nome_palco, CZ.OSSO, 0)

## a conversa dos rivais, no pé da tela: cada fala embaixo de quem diz; o nome do palco sobe, pequeno, para o alto
func _desenhar_falas() -> void:
	if t_estado > 0.6:
		var onde := "%s  ·  %s" % [Planetas.nome_do(palco_id), Cenarios.nome(palco_id)]
		var w := CZ.larg(CZ.P, onde) + 24
		CZ.faixa(ui, W / 2 - w / 2, 6, w, 13, CZ.TINTA, 4)
		CZ.txt(ui, CZ.P, W / 2, 15, onde, CZ.AMA, 0)
	const LW := 226; const Y := 217
	for f in falas:
		var k := clampf((t_estado - f["em"]) / 0.12, 0.0, 1.0)
		if k <= 0.0: continue
		var lado: int = f["lado"]; var linhas := CZ.quebra(CZ.M, f["texto"], LW - 30)
		var h := 13 * linhas.size() + 10; var x := (6 if lado == 0 else W - 6 - LW) + int((k - 1.0) * (40 if lado == 0 else -40))
		var bico := x + (34 if lado == 0 else LW - 34)
		for passo in [[1, CZ.LADO[lado]], [0, CZ.TINTA]]:   # fio na cor do lado, e a tinta por dentro
			var n: int = passo[0]
			CZ.faixa(ui, x - n, Y - n, LW + 2 * n, h + 2 * n, passo[1], 6 if lado == 0 else -6)
			ui.draw_colored_polygon(PackedVector2Array([Vector2(bico - 6 - n, Y + 1), Vector2(bico + 6 + n, Y + 1), Vector2(bico + (-3 if lado == 0 else 3), Y - 6 - 2 * n)]), passo[1])
		for i in linhas.size(): CZ.txt(ui, CZ.M, x + 15, Y + 15 + 13 * i, linhas[i], CZ.OSSO)

# ---- escolha de lutador
func _quem(lado: int) -> String:
	if lado == 0: return "1P"
	return "2P" if p2_entrou else "CPU"

func _ativo(lado: int) -> bool:
	return (lado == 0 and not confirmado[0]) or (lado == 1 and not confirmado[1] and (p2_entrou or confirmado[0]))

func _corte_x(y: float) -> float:
	return lerpf(CORTE[0], CORTE[1], y / BASE)

## um céu só, partido ao meio pelo golpe: pôr do sol de um lado, noite do outro, com as mesmas ruínas atravessando
func _fundo_escolha() -> void:
	for lado in 2:
		var rei := historia and lado == 1
		var pol := PackedVector2Array([Vector2(0, 0), Vector2(CORTE[0], 0), Vector2(CORTE[1], BASE), Vector2(0, BASE)] if lado == 0 \
			else [Vector2(CORTE[0], 0), Vector2(W, 0), Vector2(W, BASE), Vector2(CORTE[1], BASE)])
		CZ.ceu(fundo, pol, lado, Color(0.62, 0.5, 0.86) if rei else Color.WHITE)
		if confirmado[lado] and t - t_conf[lado] < 0.09: fundo.draw_colored_polygon(pol, CZ.LUZ)
	var xf := int(_corte_x(FITA)); var topo := float(FITA + 2 - CZ.RUINAS.get_height())
	var a := Vector2(_corte_x(topo), topo); var b := Vector2(_corte_x(FITA), FITA)   # o corte também parte as ruínas
	CZ.ruinas(fundo, -150, FITA + 2, Color8(122, 48, 88), PackedVector2Array([Vector2(0, topo), a, b, Vector2(0, FITA)]))
	CZ.ruinas(fundo, -150, FITA + 2, Color8(42, 22, 80), PackedVector2Array([a, Vector2(W, topo), Vector2(W, FITA), b]))
	for lado in 2:
		if _id(lado) == "" and not (historia and lado == 1): CZ.txt(fundo, CZ.XX, MEIO_X[lado], 116, "?", CZ.OSSO, 0, CZ.TINTA, 2)
	# chão: a tinta das silhuetas, onde ficam o nome, os golpes e a grade
	fundo.draw_rect(Rect2(0, FITA, W, H - FITA), CZ.TINTA)
	fundo.draw_rect(Rect2(0, FITA, xf, 1), CZ.AMA); fundo.draw_rect(Rect2(xf, FITA, W - xf, 1), CZ.CRISTAL)
	# o corte: um risco de luz
	for y in BASE: fundo.draw_rect(Rect2(int(_corte_x(y)), y, 1, 1), CZ.LUZ)

func _desenhar_escolha() -> void:
	# modo de jogo, no alto, em cima da diagonal
	var modo := "1P  VS  2P" if p2_entrou else "1P  VS  CPU"
	if historia: modo = "HISTÓRIA  ·  7 LUTAS"
	elif Personagens.treino: modo = "TREINO  ·  VOCÊ E O BONECO"
	CZ.etiqueta(ui, CZ.P, 264, 4, modo, CZ.OSSO, CZ.TINTA, 0, 8)
	for lado in 2:
		if not (historia and lado == 1): _painel(lado)
	if historia: ModoHistoria.desenhar_escolha(ui, t)
	else: CZ.letras(ui, 243 - CZ.larg_letras("VS") / 2, 60, "VS", CZ.OSSO, CZ.TINTA)
	_roster()
	var dica := "A D W S  ESCOLHER    ENTER  CONFIRMA    ESC  VOLTA" + ("" if p2_entrou or Personagens.treino else "    SETAS  2P ENTRA")
	if historia: dica = "A D W S  ESCOLHER    ENTER  COMEÇA A HISTÓRIA    ESC  VOLTA"
	if confirmado[0] and not p2_entrou and not confirmado[1]:
		dica = "A D W S  ESCOLHE O %s    ENTER  CONFIRMA    ESC  VOLTA" % ("BONECO" if Personagens.treino else "RIVAL DA CPU")
	CZ.dica(ui, dica)

func _painel(lado: int) -> void:
	var id := _id(lado)
	var esp := lado == 1; var anc := 1 if esp else -1
	var bx := W - 5 if esp else 5
	CZ.txt(ui, CZ.G, bx, 20, _quem(lado), CZ.OSSO, anc, CZ.TINTA, 1)
	var j := lado + 1
	if CTRL.dispositivo[j] >= 0 and not (lado == 1 and not p2_entrou):
		CZ.txt(ui, CZ.P, bx + 26 * -anc, 13, CTRL.nome_controle(j), CZ.OSSO, anc)
	if id == "":
		CZ.txt(ui, CZ.G, bx, 158, "ALEATÓRIO", CZ.OSSO, anc)
		CZ.txt(ui, CZ.P, bx, 170, "SORTEADO", CZ.AMA, anc)
		CZ.txt(ui, CZ.P, bx, 179, "AO CONFIRMAR", CZ.AMA, anc)
	else:
		var d := Personagens.dados(id)
		var nome: String = d["nome"]
		CZ.txt(ui, CZ.G, bx, 158, nome, CZ.OSSO, anc)
		CZ.txt(ui, CZ.P, bx + (CZ.larg(CZ.G, nome) + 7) * -anc, 158, Skins.titulo(id, Skins.opcoes(id)[skin[lado]][0]).to_upper(), CZ.AMA, anc)
		# de onde é, estilo de luta e roupa, na beirada
		var terra: Dictionary = ModoHistoria.terra_de(id, Skins.opcoes(id)[skin[lado]][0])
		if terra["nome"] != "": CZ.etiqueta(ui, CZ.P, bx, 100, terra["nome"], terra["cor"], CZ.TINTA, anc, 4)
		CZ.etiqueta(ui, CZ.P, bx, 112, Estilos.de(id).get("nome", ""), CZ.TINTA, CZ.OSSO, anc, 4)
		if Skins.quantas(id) > 1:
			# tecla de soco forte de quem troca (segue o que foi remapeado em OPÇÕES)
			var tecla := CTRL.nome_tecla(int(CTRL.teclas[1 if lado == 0 or not p2_entrou else 2]["direto"]))
			var w := CZ.etiqueta(ui, CZ.P, bx, 124, Skins.nome(id, skin[lado]), CZ.AMA if skin[lado] > 0 else CZ.OSSO, CZ.TINTA, anc, 4)
			if _ativo(lado) and fmod(t, 1.2) < 0.9:
				CZ.etiqueta(ui, CZ.P, bx + (w + 6) * -anc, 124, tecla, CZ.TINTA, CZ.AMA, anc, 3)
	if confirmado[lado]:   # carimbo
		var solta := maxf(0.0, 1.0 - (t - t_conf[lado]) / 0.12)
		var y := 84 - int(solta * 10.0)
		var w := CZ.larg(CZ.G, "PRONTO!") + 26
		CZ.faixa(ui, MEIO_X[lado] - w / 2 - 1, y + 3, w, 23, CZ.TINTA, 8); CZ.faixa(ui, MEIO_X[lado] - w / 2 - 4, y, w, 23, CZ.AMA, 8)
		CZ.txt(ui, CZ.G, MEIO_X[lado], y + 19, "PRONTO!", CZ.TINTA, 0)

## quanto a linha da casa k é empurrada para ficar no meio (em meias casas): 0 nas linhas cheias
func _recuo(k: int) -> int:
	return COLUNAS - mini(COLUNAS, ORDEM.size() + 1 - (k / COLUNAS) * COLUNAS)

func _roster() -> void:
	for k in ORDEM.size() + 1:
		var x := GRADE.x + (k % COLUNAS) * PASSO.x + _recuo(k) * PASSO.x / 2
		var y := GRADE.y + (k / COLUNAS) * PASSO.y
		var lados := []
		for lado in 2:
			if cursor[lado] == k and (lado == 0 or not historia and (p2_entrou or confirmado[0])): lados.append(lado)
		var mostra := lados.filter(func(l): return confirmado[l] or fmod(t + l * 0.2, 0.5) < 0.36)
		if not mostra.is_empty():   # marcada: a casa cresce na cor do lado (as duas, se os dois estão nela)
			for i in mostra.size():
				var w := (CEL.x + 4) / mostra.size()
				_r(x - 2 + i * w, y - 1, w, CEL.y + 2, CZ.LADO[mostra[i]])
		else:
			_r(x, y, CEL.x, CEL.y, CZ.TINTA)
		if mostra.size() < 1: _r(x + 1, y + 1, 30, 30, CZ.TINTA2)
		if k == ORDEM.size():
			CZ.txt(ui, CZ.X, x + 16, y + 27, "?", CZ.OSSO, 0)
		else:
			var rt := _ret(ORDEM[k], 32, skin[lados[0]] if not lados.is_empty() else 0)   # a casa marcada mostra a roupa escolhida
			if rt: ui.draw_texture_rect_region(rt, Rect2(x + 1, y + 1, 30, 30), Rect2(1, 0, 30, 30), Color.WHITE if not lados.is_empty() else Color(0.82, 0.80, 0.80))

func _desenhar_comandos() -> void:
	_tela = _cmd
	_comandos()
	_tela = ui

## os dois especiais, ao lado da grade: setas do comando + botão e, embaixo, o nome (o lado 2 olha para a esquerda)
func _comandos() -> void:
	for lado in 2:
		if historia and lado == 1 or _id(lado) == "": continue
		var lista := Personagens.lista_especiais(_id(lado))
		var frente := 1 if lado == 0 else -1
		for k in mini(2, lista.size()):
			var de: Dictionary = lista[k]
			var setas := _setas_comando(String(de.get("comando", "qcf")), frente)
			var bot := "+ CHUTE" if String(de.get("botao", "P")) == "K" else "+ SOCO"
			var esp := Skins.nome_especial(_id(lado), Skins.opcoes(_id(lado))[skin[lado]][0], de).to_upper()
			var y := 170 + k * 44
			var x := 5 if lado == 0 else W - 5 - (setas.size() * 10 + 3 + CZ.larg(CZ.P, bot))
			for dv in setas:
				_icone(x, y, dv); x += 10
			CZ.txt(_cmd, CZ.P, x + 3, y + 7, bot, CZ.CINZA)
			var linhas := CZ.quebra(CZ.P, esp, COL_GOLPES)
			for i in linhas.size(): CZ.txt(_cmd, CZ.P, 5 if lado == 0 else W - 5, y + 18 + i * 9, linhas[i], CZ.OSSO, -1 if lado == 0 else 1)

## setas de cada comando (frente = +1 olhando para a direita)
func _setas_comando(cmd: String, frente: int) -> Array:
	match cmd:
		"qcb": return [Vector2i(0, 1), Vector2i(-frente, 1), Vector2i(-frente, 0)]
		"dp": return [Vector2i(frente, 0), Vector2i(0, 1), Vector2i(frente, 1)]
		"dd": return [Vector2i(0, 1), Vector2i(0, 1)]
		"hcf": return [Vector2i(-frente, 0), Vector2i(-frente, 1), Vector2i(0, 1), Vector2i(frente, 1), Vector2i(frente, 0)]
	return [Vector2i(0, 1), Vector2i(frente, 1), Vector2i(frente, 0)]

## seta de tinta 9x9 num quadradinho de papel
func _icone(x: int, y: int, d: Vector2i) -> void:
	_r(x, y, 9, 9, CZ.OSSO)
	var c := Vector2i(x + 4, y + 4)
	for k in range(-3, 4): _r(c.x + d.x * k, c.y + d.y * k, 1, 1, CZ.TINTA)
	var p := c + d * 3
	if d.x != 0 and d.y != 0:
		for k in [1, 2, 3]: _r(p.x - d.x * k, p.y, 1, 1, CZ.TINTA); _r(p.x, p.y - d.y * k, 1, 1, CZ.TINTA)
	elif d.x != 0: _r(p.x - d.x, p.y - 1, 1, 3, CZ.TINTA); _r(p.x - d.x * 2, p.y - 2, 1, 5, CZ.TINTA)
	else: _r(p.x - 1, p.y - d.y, 3, 1, CZ.TINTA); _r(p.x - 2, p.y - d.y * 2, 5, 1, CZ.TINTA)

# ---------------------------------------------------------------- captura
func _salvar(p: String) -> void:
	var img := get_viewport().get_texture().get_image()
	img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(p)

func _capturar() -> void:
	if captura == "": return
	if not vs_captura.is_empty():
		if estado == "vs" and t_estado > (1.0 if falas.is_empty() else vs_dura - 0.3):
			_salvar("%s_%s_%s.png" % [captura.get_basename(), vs_captura[0].replace(":", ""), vs_captura[1].replace(":", "")]); vs_captura = vs_captura.slice(2); estado = "titulo"
			if vs_captura.is_empty(): Memoria.fechar(get_tree())
		elif estado == "titulo" and t > 0.5:
			for i in 2: var p := vs_captura[i].split(":"); cursor[i] = ORDEM.find(p[0]); skin[i] = int(p[1]) if p.size() > 1 else 0
			historia = false; Personagens.treino = false; confirmado = [true, true]; _abrir_vs(); _aplicar_visual()
		return
	if estado == "titulo" and t > 1.6:
		_salvar(captura)
		historia = MENU[opcao] == "HISTÓRIA"
		Personagens.treino = MENU[opcao] == "TREINO"
		_mudar_estado("escolha")
		confirmado[0] = not historia   # simula o P1 já confirmado, escolhendo o adversário da CPU
		t_conf[0] = t - 1.0
	elif estado == "escolha" and t_estado > 1.5:
		_salvar(captura.get_basename() + "_escolha.png")
		if historia: Memoria.fechar(get_tree()); return
		confirmado = [true, true]; estado = "palco"; t_estado = 0.0
		mapa.reiniciar(); mapa.cursor = mundo_captura; _aplicar_visual()
	elif estado == "palco" and mapa.nivel == "sistema" and t_estado > 1.2:
		_salvar(captura.get_basename() + "_mundos.png")
		_confirmar_palco()
	elif estado == "palco" and mapa.nivel == "planeta" and t_estado > 3.0:
		_salvar(captura.get_basename() + "_palco.png")
		_confirmar_palco()
	elif estado == "vs" and t_estado > 1.0:
		_salvar(captura.get_basename() + "_vs.png")
		Memoria.fechar(get_tree())
