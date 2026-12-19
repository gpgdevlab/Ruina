## Menu de pausa da luta (Esc ou Start). Pausa a árvore toda; só este nó continua rodando.
## Antes, Esc/Start no meio da luta voltava direto pro título e a partida se perdia num toque sem querer.
extends CanvasLayer

const HUD := preload("res://scripts/hud.gd")
const CTRL := preload("res://scripts/controles.gd")
const TINTA := Color8(14, 6, 24)
const CREME := Color8(255, 240, 206)
const OURO := Color8(255, 206, 92)
const OPCOES := ["CONTINUAR", "RECOMEÇAR A LUTA", "SAIR PARA O MENU"]

var tela := Control.new()
var f8: Font
var fs: Font
var cursor := 0
var t := 0.0
var _antes := {}          # estado da tecla/botão no quadro anterior (pra detectar o toque)
var _quadros := 0
var captura := ""

func _ready() -> void:
	layer = 60
	process_mode = Node.PROCESS_MODE_ALWAYS
	f8 = HUD.fonte("res://assets/fontes/press-start-2p-400.woff2")
	fs = HUD.fonte("res://assets/fontes/silkscreen-400.woff2")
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

func _largura(f: Font, s: String) -> int:
	return int(f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)

func _desenhar() -> void:
	var W := 480; var H := 270
	tela.draw_rect(Rect2(0, 0, W, H), Color(0.05, 0.02, 0.09, 0.62))
	var bw := 200; var bh := 96
	var bx := (W - bw) / 2; var by := (H - bh) / 2 + 6
	tela.draw_rect(Rect2(bx - 2, by - 2, bw + 4, bh + 4), TINTA)
	tela.draw_rect(Rect2(bx, by, bw, bh), Color8(40, 22, 58))
	tela.draw_rect(Rect2(bx, by, bw, bh), Color8(190, 140, 60), false, 1.0)
	tela.draw_rect(Rect2(bx + 2, by + 2, bw - 4, bh - 4), Color8(96, 60, 120), false, 1.0)
	var tw := HUD.largura_arte("PAUSA", "ouro")
	HUD.desenhar_arte(tela, W / 2 - tw / 2, by - 40, "PAUSA", "ouro")
	for i in OPCOES.size():
		var s: String = OPCOES[i]
		var y := by + 26 + i * 22
		var sel := i == cursor
		var cor := OURO if sel else Color8(190, 170, 220)
		var x := W / 2 - _largura(f8, s) / 2
		HUD.texto_px(tela, f8, Vector2(x, y), s, 8, cor, TINTA, true)
		if sel and fmod(t, 0.8) < 0.55:
			HUD.texto_px(tela, f8, Vector2(x - 14, y), ">", 8, OURO, TINTA, true)
	var dica := "W S ESCOLHER    ENTER CONFIRMA    ESC VOLTA À LUTA"
	HUD.texto_px(tela, fs, Vector2(W / 2 - _largura(fs, dica) / 2, by + bh + 16), dica, 8, Color8(170, 150, 200), TINTA, true)
