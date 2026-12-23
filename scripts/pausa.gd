## Menu de pausa da luta (Esc ou Start). Pausa a árvore toda; só este nó continua rodando.
## Antes, Esc/Start no meio da luta voltava direto pro título e a partida se perdia num toque sem querer.
extends CanvasLayer

const CZ := preload("res://scripts/cartaz.gd")
const CTRL := preload("res://scripts/controles.gd")
const OPCOES := ["CONTINUAR", "RECOMEÇAR A LUTA", "SAIR PARA O MENU"]

var tela := Control.new()
var cursor := 0
var t := 0.0
var _antes := {}          # estado da tecla/botão no quadro anterior (pra detectar o toque)
var _quadros := 0
var captura := ""

func _ready() -> void:
	layer = 60
	process_mode = Node.PROCESS_MODE_ALWAYS
	tela.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	tela.mouse_filter = Control.MOUSE_FILTER_IGNORE
	tela.draw.connect(_desenhar)
	add_child(tela)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--pausa-captura="): captura = a.get_slice("=", 1)
	get_tree().paused = true
	Som.abafar_musica(true)
	Som.tocar("menu_ok", -4.0, 0.0)

func _sair(cena: String) -> void:
	get_tree().paused = false
	Engine.time_scale = 1.0
	if cena == "": Som.abafar_musica(false); queue_free()
	else: get_tree().change_scene_to_file(cena)

func _toque(chaves: Array) -> bool:
	var r := false
	for k in chaves:
		var agora := _apertado(k)
		if agora and not _antes.get(k, true): r = true
		_antes[k] = agora
	return r

func _apertado(k) -> bool:
	if k is int: return Input.is_physical_key_pressed(k)
	var s := String(k)
	if s.begins_with("j"):
		var dev: int = CTRL.dispositivo[int(s[1]) + 1]
		if dev < 0: return false
		match s.substr(3):
			"cima": return Input.is_joy_button_pressed(dev, JOY_BUTTON_DPAD_UP) or Input.get_joy_axis(dev, JOY_AXIS_LEFT_Y) < -0.5
			"baixo": return Input.is_joy_button_pressed(dev, JOY_BUTTON_DPAD_DOWN) or Input.get_joy_axis(dev, JOY_AXIS_LEFT_Y) > 0.5
			"ok": return Input.is_joy_button_pressed(dev, JOY_BUTTON_A)
			"volta": return Input.is_joy_button_pressed(dev, JOY_BUTTON_B)
			"start": return Input.is_joy_button_pressed(dev, JOY_BUTTON_START)
		return false
	return Input.is_action_pressed(s)

func _process(dt: float) -> void:
	t += dt; _quadros += 1
	tela.queue_redraw()
	if captura != "":
		if t > 0.4:
			get_viewport().get_texture().get_image().save_png(captura); get_tree().quit()
		return
	# todas as entradas passam por _toque todo quadro (mantém o "antes" em dia); o 1º quadro só registra
	var cima := _toque([KEY_W, KEY_UP, "p1_cima", "p2_cima", "j0_cima", "j1_cima"])
	var baixo := _toque([KEY_S, KEY_DOWN, "p1_baixo", "p2_baixo", "j0_baixo", "j1_baixo"])
	var ok := _toque([KEY_ENTER, KEY_KP_ENTER, KEY_SPACE, "p1_jab", "p2_jab", "j0_ok", "j1_ok"])
	var volta := _toque([KEY_ESCAPE, "j0_volta", "j1_volta", "j0_start", "j1_start"])
	if _quadros < 2: return
	if volta: _sair(""); return
	if cima: cursor = (cursor + OPCOES.size() - 1) % OPCOES.size(); Som.tocar("menu_mover", -4.0, 0.0)
	if baixo: cursor = (cursor + 1) % OPCOES.size(); Som.tocar("menu_mover", -4.0, 0.0)
	if ok:
		match cursor:
			0: Som.tocar("menu_voltar", -4.0, 0.0); _sair("")
			1: Som.tocar("menu_ok", -4.0, 0.0); _sair("res://scenes/main.tscn")
			2: Som.tocar("menu_voltar", -4.0, 0.0); _sair("res://scenes/titulo.tscn")

func _desenhar() -> void:
	var W := 480; var H := 270
	tela.draw_rect(Rect2(0, 0, W, H), Color(CZ.TINTA, 0.55))
	# o pôr do sol corta a luta na diagonal; embaixo dele, o chão do título com as opções
	var k := minf(1.0, t / 0.10); var x1 := W * k
	var dy := x1 * 0.05
	tela.draw_colored_polygon(PackedVector2Array([Vector2(0, 136), Vector2(x1, 136 - dy), Vector2(x1, 226 - dy), Vector2(0, 226)]), CZ.TINTA)
	CZ.tira(tela, 66, 42, 78, 0, Color.WHITE, 40.0, x1)
	if k < 1.0: return
	CZ.letras(tela, W / 2 - CZ.larg_letras("PAUSA"), 66, "PAUSA", CZ.TINTA, Color(0, 0, 0, 0), 1.0, PackedInt32Array(), 2)
	for i in OPCOES.size():
		var s: String = OPCOES[i]; var y := 146 + i * 19; var sel := i == cursor
		if sel: CZ.faixa(tela, W / 2 - CZ.larg(CZ.M, s) / 2 - 18, y, CZ.larg(CZ.M, s) + 28, 18, CZ.AMA, 7)
		CZ.txt(tela, CZ.M, W / 2, y + 14, s, CZ.TINTA if sel else CZ.OSSO, 0)
	CZ.dica(tela, "W S  ESCOLHER    ENTER  CONFIRMA    ESC  VOLTA À LUTA")
