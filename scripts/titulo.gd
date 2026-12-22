extends Node2D
## Tela de título e escolha de personagem em PIXEL ART (tela base 480x270, coordenadas inteiras).
## Grade de 22 lutadores (4 colunas; se a última linha ficar curta, ela é centralizada). P1: A/D (e W/S para trocar de linha) escolhem, Enter (ou J/Espaço) confirma.
## P2 entra apertando ←/→ (ou Num 1 / Num Enter), escolhe com as setas e confirma com Num Enter ou Num 1.
## Nome, título e especial vêm de Personagens; retrato e sprites têm substitutos se ainda não existirem. Se só o P1 escolher, ele também escolhe o adversário da CPU (modo 1 jogador × CPU).
## Controle (joypad): o 1º é do P1 e o 2º do P2 — direcional ou analógico escolhem, A/Start confirma, B volta.
## Esc volta. Argumentos: --capturas/--demo pulam direto para a luta;
## --titulo-captura=arquivo.png salva a tela de título (e arquivo_escolha.png da escolha), ampliadas 3x.

const HUD := preload("res://scripts/hud.gd")
const ModoHistoria := preload("res://scripts/modo_historia.gd")
const MapaPalcos := preload("res://scripts/mapa_palcos.gd")
const ORDEM := Personagens.ORDEM
const W := 480
const H := 270
const TINTA := Color8(14, 6, 24)
const CREME := Color8(255, 240, 206)
const OURO := Color8(242, 196, 92)
const OURO_ESC := Color8(146, 88, 42)
const LILAS := Color8(186, 160, 220)
const COR_P1 := Color8(255, 206, 90)
const COR_P2 := Color8(120, 220, 255)
const COR_CPU := Color8(220, 120, 255)
const COLUNAS := 4            # grade de escolha: 4 colunas x 4 linhas (estreita: deixa um corredor livre para cada lutador)
const CEL := 26               # célula (retrato + moldura de 1 px)
const PASSO := 26
const GRADE_Y := 38
const BONECO_X := [146, 334]  # onde ficam os lutadores da escolha: no meio do corredor entre o retrato e a grade
const FRENTE_MAX := 31        # quanto o corpo pode ocupar para o lado da grade...
const COSTAS_MAX := 26        # ...e para o lado do retrato (onde passa o título) a partir de BONECO_X

var estado := "titulo"      # titulo, escolha, saindo, palco (escolha do palco), vs (tela VS antes da luta)
var opcao := 0              # menu do título: 0 = VERSUS, 1 = HISTÓRIA, 2 = OPÇÕES, 3 = SAIR (W/S ou setas)
const MENU := ["VERSUS", "TREINO", "HISTÓRIA", "OPÇÕES", "SAIR"]
const CTRL := preload("res://scripts/controles.gd")
# palco vivo ao fundo de todas as telas (CenarioPixel numa camada própria, com a "câmera" passeando)
var camada_palco: CanvasLayer
var mod_palco: CanvasModulate
var palco_fundo: Node2D
var palco_id := ""
var mapa: MapaPalcos           # escolha do palco: planetas e, dentro deles, os palcos
var campeoes := ["YSOLDE", "MORROWEN"]   # bustos do título (sorteados a cada volta ao título)
var historia := false       # escolha do modo história: só o 1P escolhe, a CPU é sorteada
var cursor := [0, 1]
var skin := [0, 0]           # roupa escolhida de cada lado (índice em Skins.opcoes)
var confirmado := [false, false]
var p2_entrou := false
var t := 0.0
var t_estado := 0.0
var t_conf := [0.0, 0.0]
var captura := ""

var ceu: Sprite2D
var nuvens := []
var ilhas: Sprite2D
var ui: Control
var suportes := [null, null]   # Node2D no ponto do chão de cada lutador da escolha
var bonecos := [null, null]    # Sprites.Boneco (folha pixel)
var tex_logo: Texture2D = preload("res://assets/ui/logo.png")
var tex_grande: Texture2D = preload("res://assets/ui/moldura_grande.png")
var tex_mini: Texture2D = preload("res://assets/ui/moldura_mini.png")
var f8: Font
var fs: Font
var brilhos := []              # cintilações no logotipo: [x, y, t0]
var _retratos := {}            # cache: a textura precisa continuar viva até o desenho ir para a tela
var fundo_escolha: Node2D      # feixes de luz e círculos de runas (atrás dos lutadores)
var _cmd: Node2D               # camada dos painéis de comandos (por cima da ui; nada da ui fica sob ela)
var _chave_cmd := []
var _tela: CanvasItem          # onde _r()/_txt() desenham (a ui ou a camada de comandos)

func _ret(id: String, n: int) -> Texture2D:
	var k := "%s_%d" % [id, n]
	if not _retratos.has(k): _retratos[k] = HUD.carregar_retrato(id, n)
	return _retratos[k]

func _ready() -> void:
	_ajustar_janela()
	Som.musica("mus_menu"); Som.parar_ambiente()
	var args := OS.get_cmdline_user_args()
	ModoHistoria.ativo = false
	Personagens.treino = false
	for a in args:
		if a == "--titulo-historia": opcao = MENU.find("HISTÓRIA")
		if a == "--titulo-treino": opcao = MENU.find("TREINO")   # teste: captura com HISTÓRIA marcada
		if a.begins_with("--capturas=") or a == "--demo":
			get_tree().change_scene_to_file.call_deferred("res://scenes/main.tscn"); return
		if a.begins_with("--titulo-captura="): captura = a.split("=")[1]
		if a == "--titulo-opcoes": opcao = MENU.find("OPÇÕES")
		if a.begins_with("--escolha="):   # teste: cursores iniciais, ex.: --escolha=CALYX,ODRANE
			var l := a.split("=")[1].split(",")
			Personagens.p1 = l[0]; Personagens.p2 = l[1] if l.size() > 1 else l[0]
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	f8 = HUD.fonte("res://assets/fontes/press-start-2p-400.woff2")
	fs = HUD.fonte("res://assets/fontes/silkscreen-400.woff2")
	cursor = [ORDEM.find(Personagens.p1), ORDEM.find(Personagens.p2)]
	for i in 2: cursor[i] = maxi(0, cursor[i])
	_cena()
	var cl := CanvasLayer.new(); add_child(cl)
	mapa = MapaPalcos.new(); mapa.visible = false; cl.add_child(mapa)
	ui = Control.new(); ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE; ui.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ui.draw.connect(_desenhar)
	cl.add_child(ui)
	# painéis de comandos da escolha: ~150 draw_string (texto com contorno) que só mudam com o lutador marcado ou
	# com a entrada do P2; ficam numa camada filha redesenhada só nessas horas (antes: todo quadro, ~45% do desenho)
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
	ceu = _spr("res://assets/ui/titulo_ceu.png", Vector2.ZERO)
	for i in 2: nuvens.append(_spr("res://assets/ui/titulo_nuvens.png", Vector2(i * W, 150)))
	ilhas = _spr("res://assets/ui/titulo_ilhas.png", Vector2(0, 120))
	fundo_escolha = Node2D.new(); add_child(fundo_escolha)
	fundo_escolha.draw.connect(_desenhar_fundo_escolha)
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
	palco_fundo.centro_fixo = c
	# no mapa, o palco aparece por uma janela: o centro da câmera vai para o meio dela
	var meio := mapa.centro_palco() if mapa and mapa.visible else Vector2(240.0, 135.0)
	camada_palco.offset = meio - c

## tom do palco do fundo e o que aparece em cada estado
func _aplicar_visual() -> void:
	var tons := {"titulo": Color(0.80, 0.76, 0.88), "palco": Color.WHITE, "vs": Color(0.38, 0.32, 0.5)}
	mod_palco.color = tons.get(estado, Color(0.40, 0.34, 0.54))
	if mapa: mapa.visible = estado in ["palco", "vs"]
	ceu.visible = false; ilhas.visible = false
	for n in nuvens: n.visible = false
	var escolha := estado in ["escolha", "saindo"]
	for i in 2: suportes[i].visible = escolha and not (historia and i == 1)
	fundo_escolha.visible = escolha

func _spr(p: String, pos: Vector2) -> Sprite2D:
	var s := Sprite2D.new(); s.texture = load(p); s.centered = false; s.position = pos
	add_child(s); return s

## folha pixel do personagem (ou a do substituto, se a dele ainda não existir)
static func folha_pixel(id: String) -> String:
	return Personagens.folha(id)["caminho"]

func _trocar_modelo(lado: int) -> void:
	var id: String = ORDEM[cursor[lado]]
	if bonecos[lado]: bonecos[lado].queue_free()
	var fo := Personagens.folha(id)
	var m := Sprites.Boneco.new(fo["caminho"] if fo["substituto"] else Skins.caminho(fo["caminho"], id, skin[lado]))
	m.sprite.modulate = fo["tom"]
	m.sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var mat := ShaderMaterial.new(); mat.shader = preload("res://shaders/lutador.gdshader")   # mesmo acabamento da luta
	m.sprite.material = mat; m.usa_regiao = true
	var esc := 63.0 / m.ppm
	m.scale = Vector2(esc, esc)
	m.olhando = 1 if lado == 0 else -1   # um de frente para o outro
	suportes[lado].add_child(m); bonecos[lado] = m
	m.tocar("idle")
	suportes[lado].position.x = BONECO_X[lado] + _ajuste(m, esc) * m.olhando
	m.t = 0.37 * lado
	if lado == 1 and cursor[0] == cursor[1] and skin[0] == skin[1]:
		m.sprite.modulate = fo["tom"] * Personagens.dados(id).get("tom_alt", Color(0.85, 0.85, 0.85))

## desloca o lutador parado para caber no corredor: arma e braços fora da grade; sobrando espaço, costas fora do título
func _ajuste(m: Node2D, esc: float) -> int:
	var frente := 0.0
	var costas := 0.0
	for q in m.folha["anims"]["idle"]["quadros"]:
		var larg: float = q["tex"].get_width()
		frente = maxf(frente, (larg - q["origem"].x) * esc)
		costas = maxf(costas, q["origem"].x * esc)
	var folga := FRENTE_MAX - int(ceilf(frente))
	return folga if folga < 0 else mini(folga, maxi(0, int(ceilf(costas)) - COSTAS_MAX))

func _golpe_de_confirmacao(lado: int) -> void:
	Som.tocar("menu_ok", 0.0, 0.0)
	t_conf[lado] = t
	if bonecos[lado]: bonecos[lado].tocar("cross", 1.0, true, "idle")

func _mudar_estado(e: String) -> void:
	estado = e; t_estado = 0.0
	var escolha := e == "escolha"
	var tom := Color(0.5, 0.44, 0.66) if escolha else Color.WHITE
	ceu.modulate = tom; ilhas.modulate = tom
	for n in nuvens: n.modulate = tom
	_aplicar_visual()
	if e == "titulo":
		var pool: Array = ORDEM.duplicate(); pool.shuffle()
		campeoes = [pool[0], pool[1]]
	if escolha:
		confirmado = [false, false]; p2_entrou = false
		for i in 2: skin[i] = Skins.de(i + 1, ORDEM[cursor[i]])
		Skins.p1 = skin[0]; Skins.p2 = skin[1]
		suportes[0].position = Vector2(BONECO_X[0], 172); suportes[1].position = Vector2(BONECO_X[1], 172)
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
	# nuvens rolam devagar (posições inteiras); ilha flutua 1 px
	var off := int(t * 5.0) % W
	for i in 2: nuvens[i].position.x = i * W - off
	ilhas.position.y = 120 + (1 if fmod(t, 4.0) < 2.0 else 0)
	match estado:
		"titulo":
			if _apertou([KEY_W, KEY_UP, "j0_cima", "j1_cima", "p1_cima"]): opcao = posmod(opcao - 1, MENU.size()); Som.tocar("menu_mover", 0.0, 0.0)
			if _apertou([KEY_S, KEY_DOWN, "j0_baixo", "j1_baixo", "p1_baixo"]): opcao = posmod(opcao + 1, MENU.size()); Som.tocar("menu_mover", 0.0, 0.0)
			if _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "j1_ok", "p1_jab"]):
				var item: String = MENU[opcao]
				Som.tocar("menu_ok" if item != "SAIR" else "menu_voltar", 0.0, 0.0)
				if item == "SAIR":
					get_tree().quit(); return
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
			# a janela do mapa cresce até o palco tomar a tela; só então ele escurece atrás dos retratos
			mod_palco.color = Color.WHITE.lerp(Color(0.38, 0.32, 0.5), clampf((t_estado - 0.15) / 0.35, 0.0, 1.0))
			if mapa.abre >= 1.0: mapa.visible = false
			if t_estado > 2.1 and not _indo:
				_indo = true
				get_tree().change_scene_to_file("res://scenes/main.tscn")
	_mover_palco()
	camada_palco.visible = estado != "palco" or mapa.mostra_palco()
	for k in _TODAS:
		_seguradas[k] = _pressionado(k)
	# cintilações do logotipo
	if estado == "titulo" and (brilhos.is_empty() or t - brilhos[-1][2] > 0.45):
		brilhos.append([randi_range(80, 400), randi_range(36, 74), t])
		if brilhos.size() > 4: brilhos.pop_front()
	ui.queue_redraw()
	if fundo_escolha.visible: fundo_escolha.queue_redraw()
	_pre_carregar()
	_capturar()
	_cmd.visible = estado in ["escolha", "saindo"]
	var chave := [cursor[0], cursor[1], p2_entrou, CTRL.vez]
	if _cmd.visible and chave != _chave_cmd:
		_chave_cmd = chave; _cmd.queue_redraw()

## Lê as folhas de sprite (15–38 ms cada na 1ª vez) e a biblioteca de FX aos poucos, uma por quadro, depois que o
## logotipo já entrou: assim andar pela grade não engasga ao chegar num lutador novo e a luta começa com tudo pronto.
var _pre := 0
func _pre_carregar() -> void:
	if t < 0.6 or _pre > ORDEM.size(): return
	if _pre < ORDEM.size(): Sprites.carregar(Personagens.folha(ORDEM[_pre])["caminho"])
	else: FX.biblioteca()
	_pre += 1

func _mover(lado: int, d: int) -> void:
	var igual_antes: bool = cursor[0] == cursor[1]
	cursor[lado] = posmod(cursor[lado] + d, ORDEM.size())
	_trocou(lado, igual_antes)

## troca de linha na grade (mesma coluna): d = -1 sobe, 1 desce; nas pontas dá a volta
func _mover_linha(lado: int, d: int) -> void:
	var igual_antes: bool = cursor[0] == cursor[1]
	var n := ORDEM.size()
	var linhas := (n + COLUNAS - 1) / COLUNAS
	var lin := posmod(cursor[lado] / COLUNAS + d, linhas)
	# a última linha pode ser mais curta e centralizada: anda pela posição na tela, não pela coluna
	var mx: int = (cursor[lado] % COLUNAS) * 2 + _recuo(cursor[lado])
	var ini: int = lin * COLUNAS
	var fim := mini(ini + COLUNAS, n) - 1
	cursor[lado] = clampi(ini + (mx - _recuo(ini)) / 2, ini, fim)
	_trocou(lado, igual_antes)

func _trocou(lado: int, igual_antes: bool) -> void:
	Som.tocar("menu_mover", -2.0, 0.0)
	skin[lado] = 0; Skins.p1 = skin[0]; Skins.p2 = skin[1]
	_trocar_modelo(lado)
	# o P2 ganha outro tom quando os dois escolhem o mesmo: refaz o boneco dele se isso mudou
	if lado == 0 and igual_antes != (cursor[0] == cursor[1]): _trocar_modelo(1)

## modo história: só o 1P escolhe (A D W S, setas ou controle) e confirma; o modo sorteia os rivais
func _escolha_historia() -> void:
	if _apertou([KEY_ESCAPE, "j0_volta"]):
		Som.tocar("menu_voltar", 0.0, 0.0)
		_mudar_estado("titulo"); return
	if confirmado[0]: return
	if _apertou([KEY_A, KEY_LEFT, "j0_esq", "p1_esq"]): _mover(0, -1)
	if _apertou([KEY_D, KEY_RIGHT, "j0_dir", "p1_dir"]): _mover(0, 1)
	if _apertou([KEY_W, KEY_UP, "j0_cima", "p1_cima"]): _mover_linha(0, -1)
	if _apertou([KEY_S, KEY_DOWN, "j0_baixo", "p1_baixo"]): _mover_linha(0, 1)
	if _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "p1_jab"]):
		confirmado[0] = true; _golpe_de_confirmacao(0)
		ModoHistoria.iniciar(ORDEM[cursor[0]])
		estado = "saindo"
		await get_tree().create_timer(1.1).timeout
		get_tree().change_scene_to_file(ModoHistoria.CENA)

func _escolha() -> void:
	if historia:
		_escolha_historia(); return
	if _apertou([KEY_ESCAPE, "j0_volta", "j1_volta"]):
		Som.tocar("menu_voltar", 0.0, 0.0)
		if confirmado[1]: confirmado[1] = false
		elif confirmado[0]: confirmado[0] = false
		else: _mudar_estado("titulo")
		return
	# P2 entra na luta ao mexer nas setas ou apertar Num 1 / Num Enter
	if not p2_entrou and not confirmado[1] and not Personagens.treino and _apertou([KEY_LEFT, KEY_RIGHT, KEY_KP_1, KEY_KP_ENTER, "j1_esq", "j1_dir", "j1_ok", "p2_esq", "p2_dir", "p2_jab"]):
		p2_entrou = true
		return
	# lado que o P1 controla: o dele, ou o da CPU depois de confirmar (se o P2 não entrou)
	var lado_p1 := 0 if not confirmado[0] else (1 if not p2_entrou and not confirmado[1] else -1)
	if lado_p1 >= 0:
		if _apertou([KEY_A, "j0_esq", "p1_esq"]): _mover(lado_p1, -1)
		if _apertou([KEY_D, "j0_dir", "p1_dir"]): _mover(lado_p1, 1)
		if _apertou([KEY_W, "j0_cima", "p1_cima"]): _mover_linha(lado_p1, -1)
		if _apertou([KEY_S, "j0_baixo", "p1_baixo"]): _mover_linha(lado_p1, 1)
		if _apertou([KEY_ENTER, KEY_SPACE, KEY_J, "j0_ok", "p1_jab"]):
			confirmado[lado_p1] = true; _golpe_de_confirmacao(lado_p1)
	if p2_entrou and not confirmado[1]:
		if _apertou([KEY_LEFT, "j1_esq", "p2_esq"]): _mover(1, -1)
		if _apertou([KEY_RIGHT, "j1_dir", "p2_dir"]): _mover(1, 1)
		if _apertou([KEY_UP, "j1_cima", "p2_cima"]): _mover_linha(1, -1)
		if _apertou([KEY_DOWN, "j1_baixo", "p2_baixo"]): _mover_linha(1, 1)
		if _apertou([KEY_KP_ENTER, KEY_KP_1, "j1_ok", "p2_jab"]):
			confirmado[1] = true; _golpe_de_confirmacao(1)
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
		mapa.andar(lado); _ver_palco(); Som.tocar("menu_mover", 0.0, 0.0)
	if _tem_dificuldade():
		var d := int(_apertou([KEY_W, KEY_UP, "j0_cima"])) - int(_apertou([KEY_S, KEY_DOWN, "j0_baixo"]))
		if d != 0 and Dificuldade.mudar(d): Som.tocar("menu_mover", 0.0, 0.0)
	if _apertou([KEY_ESCAPE, "j0_volta", "j1_volta"]):
		Som.tocar("menu_voltar", 0.0, 0.0)
		if mapa.voltar(): return
		confirmado[1] = false
		estado = "escolha"; t_estado = 0.0
		_aplicar_visual(); return
	if _apertou([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, KEY_J, "j0_ok", "j1_ok"]): _confirmar_palco()

func _confirmar_palco() -> void:
	var id: String = mapa.confirmar()
	if id == "":   # entrou no planeta
		Som.tocar("menu_ok", 0.0, 0.0); _ver_palco(); return
	Cenarios.escolhido = id
	Som.tocar("round", -4.0, 0.0); Som.parar_musica(1.6)
	_trocar_palco(id)
	estado = "vs"; t_estado = 0.0
	_aplicar_visual()

## o palco marcado no planeta é o que fica vivo atrás da janela do mapa
func _ver_palco() -> void:
	if mapa.nivel == "planeta": _trocar_palco(mapa.palco_marcado())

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
	var n := Skins.quantas(ORDEM[cursor[lado]])
	if n <= 1: return
	var igual_antes: bool = cursor[0] == cursor[1] and skin[0] == skin[1]
	skin[lado] = (skin[lado] + 1) % n
	Som.tocar("menu_mover", -2.0, 0.0)
	Skins.p1 = skin[0]; Skins.p2 = skin[1]
	_trocar_modelo(lado)
	if lado == 0 and igual_antes != (cursor[0] == cursor[1] and skin[0] == skin[1]): _trocar_modelo(1)

# ---------------------------------------------------------------- desenho
func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	if w > 0 and h > 0: _tela.draw_rect(Rect2(x, y, w, h), c)

func _txt(f: Font, x: int, y: int, s: String, cor: Color, contorno := TINTA, sombra := true) -> void:
	HUD.texto_px(_tela, f, Vector2(x, y), s, 8, cor, contorno, sombra)

func _largura(f: Font, s: String) -> int:
	return int(f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)

func _txt_centro(f: Font, cx: int, y: int, s: String, cor: Color, contorno := TINTA, sombra := true) -> void:
	_txt(f, cx - _largura(f, s) / 2, y, s, cor, contorno, sombra)

func _desenhar() -> void:
	_tela = ui
	if estado == "titulo": _desenhar_titulo()
	elif estado == "palco": _desenhar_palco()
	elif estado == "vs": _desenhar_vs()
	else: _desenhar_escolha()

func _desenhar_titulo() -> void:
	# bustos dos dois campeões nos cantos, um de frente para o outro
	# faixas escuras atrás do logotipo e do menu (o palco vivo do fundo é cheio de detalhe)
	_faixa(0, 22, 92, 0.62)
	_faixa(140, 248, 88, 0.55)
	var r1 := _ret(campeoes[0], 96); var r2 := _ret(campeoes[1], 96)
	if r1: ui.draw_texture(r1, Vector2(6, H - 96))
	if r2:
		ui.draw_set_transform(Vector2(W, 0), 0.0, Vector2(-1, 1))
		ui.draw_texture(r2, Vector2(6, H - 96))
		ui.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# logotipo (entra descendo nos primeiros quadros)
	var ly := 30 - maxi(0, int((0.5 - t) * 120.0))
	ui.draw_texture(tex_logo, Vector2(W / 2 - tex_logo.get_width() / 2, ly))
	for b in brilhos: _brilho(int(b[0]), int(b[1]) + ly - 30, t - b[2])
	_txt_centro(fs, W / 2, 98, "- O CRISTAL-MÃE CHAMA SEUS PORTADORES -", LILAS)
	# menu em letras-arte: VERSUS / HISTÓRIA / SAIR; a opção marcada fica em ouro com setas piscando
	for i in MENU.size():
		var s: String = MENU[i]
		# menu em texto de 16 px: o logotipo manda na hierarquia e as opções ficam limpas e alinhadas
		var sel := i == opcao
		var lw := int(fs.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 16).x)
		var y := 146 + i * 22
		if sel: _faixa_sel(W / 2 - lw / 2 - 22, y - 16, lw + 44, 22)
		HUD.texto_px(ui, fs, Vector2(W / 2 - lw / 2, y), s, 16, OURO if sel else Color8(196, 176, 226), TINTA, true)
		if sel and fmod(t, 0.8) < 0.55:
			_seta(W / 2 - lw / 2 - 12, y - 6, 1, OURO); _seta(W / 2 + lw / 2 + 10, y - 6, -1, OURO)
	_txt_centro(fs, W / 2, 264, "2026  RUÍNA ARCANA  ·  FEITO COM GODOT  ·  FONTES OFL", Color8(150, 120, 190))

## fundo da opção marcada no menu: barra escura com fio de ouro em cima e embaixo
func _faixa_sel(x: int, y: int, w: int, h: int) -> void:
	_r(x, y, w, h, Color(0.06, 0.02, 0.1, 0.72))
	_r(x + 4, y, w - 8, 1, OURO_ESC); _r(x + 4, y + h - 1, w - 8, 1, OURO_ESC)

## faixa horizontal escura que some nas bordas de cima e de baixo (meio-tom em linhas de 2 px)
func _faixa(y0: int, y1: int, larg: int, alfa: float) -> void:
	var meio := (y0 + y1) * 0.5; var raio := (y1 - y0) * 0.5
	for y in range(y0, y1, 2):
		var k := 1.0 - absf(y + 1 - meio) / raio
		ui.draw_rect(Rect2(0, y, W, 2), Color(TINTA, alfa * clampf(k * 2.2, 0.0, 1.0)))

## por cima do mapa dos planetas: título, dificuldade, comandos e quem luta
func _desenhar_palco() -> void:
	var no_planeta: bool = mapa.nivel == "planeta"
	var titulo := "ESCOLHA O PALCO" if no_planeta else "ESCOLHA O MUNDO"
	HUD.desenhar_arte(ui, W / 2 - HUD.largura_arte(titulo) / 2, -3, titulo, "ouro")
	var dica := "A D  %s    " % ("PALCO" if no_planeta else "MUNDO")
	if _tem_dificuldade():
		dica += "W S  DIFICULDADE    "; _desenhar_dificuldade()
	dica += "ENTER  %s    ESC  VOLTA" % ("LUTAR" if no_planeta or mapa.cursor == 0 else "ENTRAR")
	_txt_centro(fs, W / 2, 262, dica, Color8(190, 170, 220))
	# quem luta, nos cantos de cima
	for lado in 2:
		var r := _ret(ORDEM[cursor[lado]], 32)
		if r == null: continue
		var x := 6 if lado == 0 else W - 38
		_r(x - 1, 4, 34, 34, TINTA)
		ui.draw_texture(r, Vector2(x, 5))

## embaixo do título: "CPU" e os três níveis, com o escolhido na cor dele
func _desenhar_dificuldade() -> void:
	var cores := [Color8(130, 226, 150), OURO, Color8(255, 104, 96)]
	var x := W / 2 - 92
	_r(x - 6, 41, 196, 14, Color(0.06, 0.02, 0.1, 0.78))
	_r(x - 2, 41, 188, 1, OURO_ESC); _r(x - 2, 54, 188, 1, OURO_ESC)
	_txt(fs, x, 51, "CPU", COR_CPU)
	for i in Dificuldade.NIVEIS.size():
		var sel := i == Dificuldade.nivel
		_txt_centro(fs, x + 56 + i * 52, 51, Dificuldade.NIVEIS[i]["nome"], cores[i] if sel else Color8(112, 92, 142))
		if sel: _r(x + 34 + i * 52, 52, 44, 1, cores[i])

## tela VS antes da luta: retratos grandes entram pelos lados, VS no meio, nome do palco embaixo
func _desenhar_vs() -> void:
	var k := clampf(t_estado / 0.35, 0.0, 1.0)
	k = 1.0 - pow(1.0 - k, 3.0)
	_faixa(30, 240, 0, 0.6)
	for lado in 2:
		var id: String = ORDEM[cursor[lado]]
		var r := _ret(id, 96)
		var alvo_x := 52 if lado == 0 else W - 52 - 96
		var x := int(lerpf(-110.0 if lado == 0 else W + 14.0, alvo_x, k))
		var cor: Color = Personagens.dados(id)["cor"]
		_r(x - 3, 61, 102, 102, cor.darkened(0.55)); _r(x - 2, 62, 100, 100, cor)
		_r(x - 1, 63, 98, 98, TINTA)
		if r:
			if lado == 1:
				ui.draw_set_transform(Vector2(x * 2 + 96, 0), 0.0, Vector2(-1, 1))
				ui.draw_texture(r, Vector2(x, 64))
				ui.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
			else:
				ui.draw_texture(r, Vector2(x, 64))
		var nome: String = id
		_txt_centro(f8, x + 48, 176, nome, COR_P1 if lado == 0 else (COR_P2 if Personagens.p2_humano else COR_CPU))
		var quem := _quem(lado)
		if lado == 1 and _tem_dificuldade(): quem += " " + Dificuldade.nome()
		_txt_centro(fs, x + 48, 190, quem, CREME)
	if t_estado > 0.3:
		var esc := "sangue"
		var vw := HUD.largura_arte("VS", esc)
		var tremor := 0 if t_estado > 0.5 else randi_range(-2, 2)
		HUD.desenhar_arte(ui, W / 2 - vw / 2 + tremor, 96, "VS", esc)
	if t_estado > 0.6:
		var nome_palco := Cenarios.nome(palco_id); var mundo := Planetas.nome_do(palco_id)
		_txt_centro(fs, W / 2, 220, mundo if mundo != "" else "PALCO", Color8(170, 150, 200))
		HUD.texto_nome(ui, f8, Vector2(W / 2 - _largura(f8, nome_palco) / 2, 236), nome_palco, OURO, TINTA)

## cintilação de 4 pontas (4 quadros)
func _brilho(x: int, y: int, dt: float) -> void:
	var q := int(dt * 12.0)
	if q > 5: return
	var tam: int = [0, 1, 2, 3, 2, 1][q]
	var c := Color8(250, 240, 255)
	_r(x, y, 1, 1, c)
	if tam >= 1:
		_r(x - tam, y, tam * 2 + 1, 1, Color8(214, 176, 255)); _r(x, y - tam, 1, tam * 2 + 1, Color8(214, 176, 255))
		_r(x, y, 1, 1, c)
	if tam >= 3:
		_r(x - 1, y, 3, 1, c); _r(x, y - 1, 1, 3, c)

func _desenhar_escolha() -> void:
	HUD.desenhar_arte(ui, W / 2 - HUD.largura_arte("ESCOLHA SEU CAMPEÃO") / 2, -3, "ESCOLHA SEU CAMPEÃO", "ouro")
	for lado in 2:
		if not (historia and lado == 1): _painel(lado)
	_roster()
	if historia: ModoHistoria.desenhar_escolha(ui, f8, fs, t)
	var dica := "A D W S  ESCOLHER    ENTER  CONFIRMA    ESC  VOLTA" + ("" if p2_entrou else "    SETAS: 2P ENTRA")
	if historia: dica = "A D W S  ESCOLHER    ENTER  COMEÇA A HISTÓRIA    ESC  VOLTA"
	if confirmado[0] and not p2_entrou and not confirmado[1]: dica = "A D W S  ESCOLHE O RIVAL DA CPU    ENTER  CONFIRMA"
	_txt_centro(fs, W / 2, 265, dica, Color8(170, 150, 200))

func _quem(lado: int) -> String:
	if lado == 0: return "1P"
	return "2P" if p2_entrou else "CPU"

func _cor_quem(lado: int) -> Color:
	if lado == 0: return COR_P1
	return COR_P2 if p2_entrou else COR_CPU

func _painel(lado: int) -> void:
	var id: String = ORDEM[cursor[lado]]
	var d := Personagens.dados(id)
	var c: Color = d["cor"]; var ce: Color = d["cor_escura"]
	var esp := lado == 1
	# moldura grande com o retrato (o do lado 2 olha para a esquerda)
	var fx := 8
	if esp: ui.draw_set_transform(Vector2(W, 0), 0.0, Vector2(-1, 1))
	_r(fx + 3, 39, 96, 96, ce.darkened(0.5))
	_r(fx + 3, 39 + 48, 96, 24, ce.darkened(0.25))
	_r(fx + 3, 39 + 72, 96, 24, ce.lerp(c, 0.3).darkened(0.1))
	for k in 6: _r(fx + 3 + k * 17 + int(t * 6.0) % 17, 39 + 70, 3, 1, c.lightened(0.3))
	var rt := _ret(id, 96)
	if rt: ui.draw_texture(rt, Vector2(fx + 3, 39), Color(1, 1, 1) if lado == 0 or cursor[0] != cursor[1] else d.get("tom_alt", Color.WHITE))
	ui.draw_texture(tex_grande, Vector2(fx, 36))
	ui.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	# etiqueta 1P / 2P / CPU no canto de cima da moldura
	var q := _quem(lado); var cq := _cor_quem(lado)
	var qx := fx + 6 if not esp else W - fx - 6 - _largura(f8, q)
	_txt(f8, qx, 48, q, cq)
	# nome e título
	var nome: String = d["nome"]; var titulo: String = String(d["titulo"]).to_upper()
	var nx := fx + 2 if not esp else W - fx - 2 - _largura(f8, nome)
	_txt(f8, nx, 152, nome, c.lightened(0.55))
	var tx := fx + 2 if not esp else W - fx - 2 - _largura(fs, titulo)
	_txt(fs, tx, 163, titulo, Color8(220, 200, 180))
	# estilo de luta, numa faixa dentro da moldura (some quando aparece o PRONTO)
	if not confirmado[lado]:
		var es: String = Estilos.de(id).get("nome", "")
		var le := _largura(fs, es)
		var ex := fx + 4 if not esp else W - fx - 98
		_r(ex - 1, 125, 96, 10, Color(0.05, 0.02, 0.1, 0.78)); _r(ex - 1, 125, 96, 1, c)
		_txt(fs, ex + 47 - le / 2, 133, es, Color8(255, 220, 140), TINTA, false)
	# roupa (skin): nome + tecla, com setinhas enquanto o lado ainda pode trocar
	if Skins.quantas(id) > 1:
		var rs := Skins.nome(id, skin[lado])
		# tecla de soco forte de quem troca (segue o que foi remapeado em CONTROLES E SOM)
		var tecla := CTRL.nome_tecla(int(CTRL.teclas[1 if lado == 0 or not p2_entrou else 2]["direto"]))
		var rx := fx + 2 if not esp else W - fx - 2 - _largura(fs, rs)
		_txt(fs, rx, 173, rs, c.lightened(0.25) if skin[lado] > 0 else Color8(170, 150, 200))
		var pode: bool = (lado == 0 and not confirmado[0]) or (lado == 1 and not confirmado[1] and (p2_entrou or confirmado[0]))
		if pode and fmod(t, 1.2) < 0.9:
			var kx := rx + _largura(fs, rs) + 4 if not esp else rx - 4 - _largura(fs, tecla)
			_txt(fs, kx, 173, tecla, cq, TINTA, false)
	# setas de troca piscando ou PRONTO
	var ativo: bool = (lado == 0 and not confirmado[0]) or (lado == 1 and not confirmado[1] and (p2_entrou or confirmado[0]))
	var cy := 87
	if ativo and fmod(t, 0.6) < 0.4:
		var xa := fx + 2 + (2 if fmod(t, 0.3) < 0.15 else 0)
		var xb := fx + 105 - (2 if fmod(t, 0.3) < 0.15 else 0)
		if esp:
			xa = W - fx - 108 + (2 if fmod(t, 0.3) < 0.15 else 0); xb = W - fx - 5 - (2 if fmod(t, 0.3) < 0.15 else 0)
		_seta(xa, cy, -1, cq); _seta(xb, cy, 1, cq)
	elif confirmado[lado]:
		var dtc: float = t - t_conf[lado]
		var s := "PRONTO!"
		var lw := _largura(f8, s)
		var px := fx + 51 - lw / 2 if not esp else W - fx - 51 - lw / 2
		if dtc < 0.15: _r(fx + 3 if not esp else W - fx - 99, 39, 96, 96, Color(1, 1, 1, 0.6))
		_r(px - 6, 120, lw + 12, 13, TINTA); _r(px - 5, 121, lw + 10, 11, cq.darkened(0.6))
		_txt(f8, px, 130, s, cq, TINTA, false)

func _desenhar_fundo_escolha() -> void:
	for lado in 2:
		if historia and lado == 1: continue
		var d := Personagens.dados(ORDEM[cursor[lado]])
		var c: Color = d["cor"]; var ce: Color = d["cor_escura"]
		var sx := int(suportes[lado].position.x); var sy := int(suportes[lado].position.y)
		# feixe de luz (pontilhado nas bordas): fixo, vira uma textura branca tingida (eram ~1000 draw_rect por quadro)
		var fe := _feixe(sx, sy)
		fundo_escolha.draw_texture(fe["tex"], fe["pos"], ce.lerp(c, 0.22).darkened(0.3))
		# brilho no topo do feixe
		for k in 5:
			var yy := 36 + ((k * 37 + int(t * 30.0)) % (sy - 40))
			fundo_escolha.draw_rect(Rect2(sx - 8 + (k * 7) % 17, yy, 1, 2), c.lightened(0.3))
		# círculo de runas no chão
		var rx := 26.0; var ry := 5.0
		for i in 72:
			var a := TAU * i / 72.0
			var x := sx + int(round(cos(a) * rx)); var y := sy + int(round(sin(a) * ry))
			var acesa := (i + int(t * 18.0)) % 9 < 2
			fundo_escolha.draw_rect(Rect2(x, y, 1, 1), c.lightened(0.6) if acesa else c.darkened(0.25))

var _feixes := {}
## forma do feixe (mesmos pixels que antes eram desenhados linha a linha), em branco: é desenhada com
## modulate = cor, que passa pelo mesmo caminho de cor do draw_rect (dá exatamente os mesmos bytes na tela)
func _feixe(sx: int, sy: int) -> Dictionary:
	var k := Vector2i(sx, sy)
	if _feixes.has(k): return _feixes[k]
	var lm := 12 + (sy - 36) / 7
	var x0 := sx - lm
	var img := Image.create(lm * 2 + 1, sy - 36 + 1, false, Image.FORMAT_RGBA8)
	for y in range(36, sy + 1):
		var larg := 12 + (y - 36) / 7
		for x in range(sx - larg + 4, sx + larg - 3): img.set_pixel(x - x0, y - 36, Color.WHITE)
		for x in range(sx - larg, sx - larg + 4):
			if (x + y) % 2 == 0: img.set_pixel(x - x0, y - 36, Color.WHITE)
		for x in range(sx + larg - 3, sx + larg + 1):
			if (x + y) % 2 == 0: img.set_pixel(x - x0, y - 36, Color.WHITE)
	var r := {"tex": ImageTexture.create_from_image(img), "pos": Vector2(x0, 36)}
	_feixes[k] = r
	return r

func _seta(x: int, y: int, s: int, c: Color) -> void:
	# triângulo 4x7 apontando para fora (s = -1 esquerda, 1 direita), com contorno
	for i in 4:
		var xx := x + i * s
		_r(xx - (1 if s < 0 else 0), y - (4 - i), 1, (4 - i) * 2 + 1, TINTA)
	for i in 3:
		var xx := x + i * s
		_r(xx, y - (3 - i), 1, (3 - i) * 2 + 1, c)

## quanto a linha do lutador k é empurrada para ficar no meio (em meias células): 0 nas linhas cheias
func _recuo(k: int) -> int:
	return COLUNAS - mini(COLUNAS, ORDEM.size() - (k / COLUNAS) * COLUNAS)

func _roster() -> void:
	var n := ORDEM.size()
	var largura := COLUNAS * PASSO - (PASSO - CEL)
	var x0 := W / 2 - largura / 2
	for k in n:
		var x := x0 + (k % COLUNAS) * PASSO + _recuo(k) * PASSO / 2
		var y := GRADE_Y + (k / COLUNAS) * PASSO
		var d := Personagens.dados(ORDEM[k])
		var c: Color = d["cor"]; var ce: Color = d["cor_escura"]
		var marcado: bool = cursor[0] == k or (cursor[1] == k and (p2_entrou or confirmado[0]) and not historia)
		# moldura: tinta, bronze com aresta clara em cima; fundo em faixas da cor do lutador
		_r(x, y, CEL, CEL, OURO if marcado else OURO_ESC)
		_r(x, y, CEL, 1, CREME if marcado else OURO)
		_r(x + 1, y + 1, 24, 24, ce.darkened(0.45))
		_r(x + 1, y + 13, 24, 6, ce.darkened(0.15))
		_r(x + 1, y + 19, 24, 6, ce.lerp(c, 0.3))
		var rt := _ret(ORDEM[k], 24)
		if rt: ui.draw_texture(rt, Vector2(x + 1, y + 1), Color.WHITE if marcado else Color(0.72, 0.68, 0.8))
		else: _txt_centro(f8, x + 14, y + 19, String(d["nome"]).substr(0, 1), c.lightened(0.4))
		for lado in 2:
			if cursor[lado] != k: continue
			if lado == 1 and (historia or not (p2_entrou or confirmado[0])): continue
			var cq := _cor_quem(lado)
			var pisca: bool = confirmado[lado] or fmod(t + lado * 0.2, 0.5) < 0.33
			if pisca:
				var o := 1 + lado * 2
				_quadro(x - o, y - o, CEL + o * 2, CEL + o * 2, cq)
				_quadro(x - o - 1, y - o - 1, CEL + o * 2 + 2, CEL + o * 2 + 2, TINTA)
	# modo de jogo
	var base_y := GRADE_Y + ((n + COLUNAS - 1) / COLUNAS) * PASSO
	var modo := "1P VS 2P" if p2_entrou else "1P VS CPU"
	var cheia := base_y + 18 > 200      # seis linhas: a grade encosta nas caixas de comandos, o modo vai para baixo delas
	if historia: modo = "7 LUTAS"
	elif Personagens.treino:
		modo = "TREINO"
		if cheia: modo = "TREINO: VOCÊ E O BONECO"
		else: _txt_centro(fs, W / 2, base_y + 29, "ESCOLHA VOCÊ E O BONECO", LILAS)
	_txt_centro(f8, W / 2, 252 if cheia else base_y + 18, modo, CREME)

func _quadro(x: int, y: int, w: int, h: int, c: Color) -> void:
	_r(x, y, w, 1, c); _r(x, y + h - 1, w, 1, c); _r(x, y, 1, h, c); _r(x + w - 1, y, 1, h, c)

func _desenhar_comandos() -> void:
	_tela = _cmd
	_comandos()
	_tela = ui

func _comandos() -> void:
	for lado in 2:
		if historia and lado == 1: continue
		var id: String = ORDEM[cursor[lado]]
		var d := Personagens.dados(id)
		var c: Color = d["cor"]
		var bx := 6 if lado == 0 else 244
		var by := 200
		var bw := 230; var bh := 40
		_r(bx, by, bw, bh, TINTA)
		_r(bx + 1, by + 1, bw - 2, bh - 2, Color8(26, 12, 40))
		_r(bx + 1, by + 1, bw - 2, 1, OURO_ESC)
		_r(bx + 1, by + bh - 2, bw - 2, 1, Color8(60, 28, 46))
		# os dois especiais: ícones do comando + botão + nome (o lado 2 olha para a esquerda)
		var frente := 1 if lado == 0 else -1
		var lista := Personagens.lista_especiais(id)
		for k in mini(2, lista.size()):
			var de: Dictionary = lista[k]
			var iy := by + 5 + k * 17
			var ix := bx + 6
			for dv in _setas_comando(String(de.get("comando", "qcf")), frente):
				_icone(ix, iy, dv); ix += 12
			var bot := "+CHUTE" if String(de.get("botao", "P")) == "K" else "+SOCO"
			_txt(fs, ix + 2, iy + 8, bot, CREME)
			ix += _largura(fs, bot) + 6
			var esp: String = String(de.get("nome", "especial")).to_upper()
			var nx := maxi(ix, bx + 112)
			if nx + _largura(fs, esp) > bx + bw - 5: nx = maxi(ix, bx + bw - 5 - _largura(fs, esp))
			_txt(fs, nx, iy + 8, esp, c.lightened(0.5))
		var j := lado + 1
		if CTRL.dispositivo[j] >= 0 and not (lado == 1 and not p2_entrou):
			_txt(fs, bx + bw - 6 - _largura(fs, CTRL.nome_controle(j)), by - 3, CTRL.nome_controle(j), Color8(140, 200, 255), TINTA, false)

## setas de cada comando (frente = +1 olhando para a direita)
func _setas_comando(cmd: String, frente: int) -> Array:
	match cmd:
		"qcb": return [Vector2i(0, 1), Vector2i(-frente, 1), Vector2i(-frente, 0)]
		"dp": return [Vector2i(frente, 0), Vector2i(0, 1), Vector2i(frente, 1)]
		"dd": return [Vector2i(0, 1), Vector2i(0, 1)]
		"hcf": return [Vector2i(-frente, 0), Vector2i(-frente, 1), Vector2i(0, 1), Vector2i(frente, 1), Vector2i(frente, 0)]
	return [Vector2i(0, 1), Vector2i(frente, 1), Vector2i(frente, 0)]

## seta direcional 9x9 numa tecla de pedra
func _icone(x: int, y: int, dirv: Vector2i) -> void:
	_r(x, y, 11, 11, TINTA)
	_r(x + 1, y + 1, 9, 9, Color8(92, 50, 28))
	_r(x + 1, y + 1, 9, 1, Color8(198, 138, 64))
	var cx := x + 5; var cy := y + 5
	var cor := CREME
	# haste + ponta
	for k in range(-3, 4):
		var px := cx + dirv.x * k if dirv.x != 0 else cx
		var py := cy + dirv.y * k if dirv.y != 0 else cy
		if dirv.x != 0 and dirv.y != 0: px = cx + dirv.x * k; py = cy + dirv.y * k
		_r(px, py, 1, 1, cor)
	var tip := Vector2i(cx, cy) + dirv * 3
	if dirv.x != 0 and dirv.y != 0:
		_r(tip.x - dirv.x, tip.y, 1, 1, cor); _r(tip.x - dirv.x * 2, tip.y, 1, 1, cor)
		_r(tip.x, tip.y - dirv.y, 1, 1, cor); _r(tip.x, tip.y - dirv.y * 2, 1, 1, cor)
	elif dirv.x != 0:
		_r(tip.x - dirv.x, tip.y - 1, 1, 3, cor); _r(tip.x - dirv.x * 2, tip.y - 2, 1, 5, cor)
	else:
		_r(tip.x - 1, tip.y - dirv.y, 3, 1, cor); _r(tip.x - 2, tip.y - dirv.y * 2, 5, 1, cor)

# ---------------------------------------------------------------- captura
func _salvar(p: String) -> void:
	var img := get_viewport().get_texture().get_image()
	img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(p)

func _capturar() -> void:
	if captura == "": return
	if estado == "titulo" and t > 1.6:
		_salvar(captura)
		historia = MENU[opcao] == "HISTÓRIA"
		Personagens.treino = MENU[opcao] == "TREINO"
		_mudar_estado("escolha")
		confirmado[0] = not historia   # simula o P1 já confirmado, escolhendo o adversário da CPU
		t_conf[0] = t - 1.0
	elif estado == "escolha" and t_estado > 1.5:
		_salvar(captura.get_basename() + "_escolha.png")
		if historia: get_tree().quit(); return
		confirmado = [true, true]; estado = "palco"; t_estado = 0.0
		mapa.reiniciar(); mapa.cursor = 4; _aplicar_visual()
	elif estado == "palco" and mapa.nivel == "sistema" and t_estado > 1.2:
		_salvar(captura.get_basename() + "_mundos.png")
		_confirmar_palco()
	elif estado == "palco" and mapa.nivel == "planeta" and t_estado > 3.0:
		_salvar(captura.get_basename() + "_palco.png")
		_confirmar_palco()
	elif estado == "vs" and t_estado > 1.0:
		_salvar(captura.get_basename() + "_vs.png")
		get_tree().quit()

## (compatibilidade) textura de ponto suave usada por scripts antigos
static func ponto_suave() -> Texture2D:
	var gt := GradientTexture2D.new(); gt.width = 32; gt.height = 32
	gt.fill = GradientTexture2D.FILL_RADIAL; gt.fill_from = Vector2(0.5, 0.5); gt.fill_to = Vector2(0.5, 0.0)
	var g := Gradient.new(); g.set_color(0, Color(1, 1, 1, 1)); g.set_color(1, Color(1, 1, 1, 0))
	g.add_point(0.3, Color(1, 1, 1, 0.6))
	gt.gradient = g
	return gt
