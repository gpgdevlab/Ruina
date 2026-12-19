extends Node2D
## OPÇÕES > CONTROLES: troca as teclas do teclado e os botões do controle dos dois jogadores (pixel art 480x270).
## Navega com setas/WASD ou o direcional de qualquer controle; Enter/Espaço/A escolhe; Esc/B volta ao título.
## Escolher uma célula espera a nova tecla (ou botão/gatilho do controle daquele jogador); Esc cancela.
## O direcional e o analógico do controle andam e não são trocados (sempre funcionam).
## Tudo fica salvo em user://controles.cfg (Controles). Argumento de teste: --opcoes-captura=arquivo.png

const HUD := preload("res://scripts/hud.gd")
const CTRL := preload("res://scripts/controles.gd")
const W := 480
const H := 270
const TINTA := Color8(14, 6, 24)
const CREME := Color8(255, 240, 206)
const OURO := Color8(242, 196, 92)
const OURO_ESC := Color8(146, 88, 42)
const LILAS := Color8(186, 160, 220)
const COR_J := [Color8(255, 206, 90), Color8(120, 220, 255)]
const COL_X := [114, 200, 290, 376]     # P1 teclado, P1 controle, P2 teclado, P2 controle
const COL_W := 84
const LIN_Y := 78
const LIN_H := 13
const N_LIN := 13                        # 8 ações + MÚSICA + EFEITOS + TELA + PADRÃO + VOLTAR

var ui: Control
var f8: Font
var fs: Font
var linha := 4
var coluna := 0
var esperando := false
var t := 0.0
var t_espera := 0.0
var aviso := ""
var t_aviso := 0.0
var captura := ""
var _passo_cap := 0
var palco: CenarioPixel
var camada: CanvasLayer

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--opcoes-captura="): captura = a.split("=")[1]
		if a.begins_with("--opcoes-linha="): linha = int(a.split("=")[1])
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	f8 = HUD.fonte("res://assets/fontes/press-start-2p-400.woff2")
	fs = HUD.fonte("res://assets/fontes/silkscreen-400.woff2")
	# fundo: um palco da luta, escurecido, parado
	camada = CanvasLayer.new(); camada.layer = -5; add_child(camada)
	var mod := CanvasModulate.new(); mod.color = Color(0.34, 0.28, 0.46); camada.add_child(mod)
	var ids := Cenarios.ids()
	palco = CenarioPixel.new(); palco.usar(ids[randi() % ids.size()] if not ids.is_empty() else "santuario")
	camada.add_child(palco)
	palco.centro_fixo = Vector2(0, -110)
	camada.offset = Vector2(240.0, 245.0)
	var cl := CanvasLayer.new(); add_child(cl)
	ui = Control.new(); ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE; ui.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ui.draw.connect(_desenhar)
	cl.add_child(ui)
	Controles.mudou.connect(ui.queue_redraw)
	Tela.mudou.connect(ui.queue_redraw)

func _process(dt: float) -> void:
	t += dt
	if esperando:
		t_espera += dt
		if t_espera > 6.0: esperando = false; _avisar("TEMPO ESGOTADO: NADA MUDOU")
	if t_aviso > 0.0: t_aviso -= dt
	ui.queue_redraw()
	_capturar()

func _avisar(s: String) -> void:
	aviso = s; t_aviso = 2.2

## ação da linha (ou "" nas linhas PADRÃO / VOLTAR)
func _acao() -> String:
	return CTRL.ACOES[linha] if linha < CTRL.ACOES.size() else ""

func _jogador() -> int: return 1 if coluna < 2 else 2
func _e_controle() -> bool: return coluna % 2 == 1

# ---------------------------------------------------------------- entrada
func _input(ev: InputEvent) -> void:
	if ev.is_echo(): return
	if esperando:
		_capturar_entrada(ev); return
	var nav := _navegacao(ev)
	if nav == "": return
	get_viewport().set_input_as_handled()
	match nav:
		"cima": linha = posmod(linha - 1, N_LIN); Som.tocar("menu_mover", 0.0, 0.0)
		"baixo": linha = posmod(linha + 1, N_LIN); Som.tocar("menu_mover", 0.0, 0.0)
		"esq":
			if linha < 8: coluna = posmod(coluna - 1, 4); Som.tocar("menu_mover", 0.0, 0.0)
			elif linha < 10: _volume(-0.1)
			elif linha == 10: _tela(-1)
		"dir":
			if linha < 8: coluna = posmod(coluna + 1, 4); Som.tocar("menu_mover", 0.0, 0.0)
			elif linha < 10: _volume(0.1)
			elif linha == 10: _tela(1)
		"volta": Som.tocar("menu_voltar", 0.0, 0.0); _sair()
		"ok": _escolher()

## teclas e botões fixos de navegação (não dependem do que foi trocado, para nunca ficar preso no menu)
func _navegacao(ev: InputEvent) -> String:
	if ev is InputEventKey and ev.pressed:
		match ev.physical_keycode:
			KEY_UP, KEY_W: return "cima"
			KEY_DOWN, KEY_S: return "baixo"
			KEY_LEFT, KEY_A: return "esq"
			KEY_RIGHT, KEY_D: return "dir"
			KEY_ENTER, KEY_KP_ENTER, KEY_SPACE: return "ok"
			KEY_ESCAPE, KEY_BACKSPACE: return "volta"
	elif ev is InputEventJoypadButton and ev.pressed:
		match ev.button_index:
			JOY_BUTTON_DPAD_UP: return "cima"
			JOY_BUTTON_DPAD_DOWN: return "baixo"
			JOY_BUTTON_DPAD_LEFT: return "esq"
			JOY_BUTTON_DPAD_RIGHT: return "dir"
			JOY_BUTTON_A, JOY_BUTTON_START: return "ok"
			JOY_BUTTON_B, JOY_BUTTON_BACK: return "volta"
	return ""

## MÚSICA (linha 8) e EFEITOS (linha 9): esquerda/direita mudam de 10 em 10%
func _volume(d: float) -> void:
	if linha == 8:
		Som.definir_volume("musica", Som.vol_musica + d)
	else:
		Som.definir_volume("efeitos", Som.vol_efeitos + d)
	Som.tocar("golpe_fraco_carne" if linha == 9 else "menu_mover", 0.0, 0.0)

## TELA (linha 10): janela, janela cheia (sem borda) ou tela cheia; vale na hora e fica salvo
func _tela(d: int) -> void:
	Tela.definir(Tela.modo + d)
	Som.tocar("menu_mover", 0.0, 0.0)

func _escolher() -> void:
	if linha == 8 or linha == 9:
		Som.tocar("menu_nao", 0.0, 0.0); _avisar("USE ESQUERDA E DIREITA PARA O VOLUME"); return
	if linha == 10:
		_tela(1); return
	Som.tocar("menu_ok", 0.0, 0.0)
	if linha == 11:
		Controles.restaurar(); _avisar("TUDO VOLTOU AO PADRÃO"); return
	if linha == 12:
		_sair(); return
	if _e_controle():
		if linha < 4:
			_avisar("DIRECIONAL E ANALÓGICO SÃO FIXOS"); return
		if CTRL.dispositivo[_jogador()] < 0:
			_avisar("CONECTE UM CONTROLE PARA O JOGADOR %d" % _jogador()); return
	esperando = true; t_espera = 0.0

func _capturar_entrada(ev: InputEvent) -> void:
	var j := _jogador()
	if ev is InputEventKey and ev.pressed:
		get_viewport().set_input_as_handled()
		if ev.physical_keycode == KEY_ESCAPE:
			esperando = false; return
		if _e_controle(): return
		if ev.physical_keycode in [KEY_F11, KEY_F5, KEY_ENTER, KEY_KP_ENTER]:
			_avisar("ESSA TECLA É RESERVADA"); return
		Controles.definir_tecla(j, _acao(), ev.physical_keycode)
		esperando = false
		_avisar("%s DO JOGADOR %d: %s" % [CTRL.NOME_ACAO[_acao()], j, CTRL.nome_tecla(ev.physical_keycode)])
		return
	if not _e_controle() or ev.device != CTRL.dispositivo[j]: return
	var b := 999
	if ev is InputEventJoypadButton and ev.pressed:
		if ev.button_index in [JOY_BUTTON_BACK, JOY_BUTTON_GUIDE]:
			esperando = false; get_viewport().set_input_as_handled(); return
		if ev.button_index in [JOY_BUTTON_START, JOY_BUTTON_DPAD_UP, JOY_BUTTON_DPAD_DOWN, JOY_BUTTON_DPAD_LEFT, JOY_BUTTON_DPAD_RIGHT]:
			return
		b = ev.button_index
	elif ev is InputEventJoypadMotion and ev.axis_value > 0.6:
		if ev.axis == JOY_AXIS_TRIGGER_LEFT: b = CTRL.GATILHO_E
		elif ev.axis == JOY_AXIS_TRIGGER_RIGHT: b = CTRL.GATILHO_D
	if b == 999: return
	get_viewport().set_input_as_handled()
	Controles.definir_botao(j, _acao(), b)
	esperando = false
	_avisar("%s DO JOGADOR %d: %s" % [CTRL.NOME_ACAO[_acao()], j, CTRL.nome_botao(j, b)])

func _sair() -> void:
	set_process_input(false)
	get_tree().change_scene_to_file("res://scenes/titulo.tscn")

# ---------------------------------------------------------------- desenho
func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	ui.draw_rect(Rect2(x, y, w, h), c)

func _txt(f: Font, x: int, y: int, s: String, cor: Color, contorno := TINTA, sombra := true) -> void:
	HUD.texto_px(ui, f, Vector2(x, y), s, 8, cor, contorno, sombra)

func _larg(f: Font, s: String) -> int:
	return int(f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)

func _txt_c(f: Font, cx: int, y: int, s: String, cor: Color, contorno := TINTA, sombra := true) -> void:
	_txt(f, cx - _larg(f, s) / 2, y, s, cor, contorno, sombra)

## painel de pedra com borda dourada (o mesmo jeito dos painéis da escolha)
func _painel(x: int, y: int, w: int, h: int) -> void:
	_r(x, y, w, h, TINTA)
	_r(x + 1, y + 1, w - 2, h - 2, Color8(26, 12, 40, 235))
	_r(x + 1, y + 1, w - 2, 1, OURO_ESC)
	_r(x + 1, y + h - 2, w - 2, 1, Color8(60, 28, 46))
	for c in [[x + 2, y + 2], [x + w - 4, y + 2], [x + 2, y + h - 4], [x + w - 4, y + h - 4]]:
		_r(c[0], c[1], 2, 2, OURO)

func _seta(x: int, y: int, s: int, c: Color) -> void:
	for i in 4:
		_r(x + i * s - (1 if s < 0 else 0), y - (4 - i), 1, (4 - i) * 2 + 1, TINTA)
	for i in 3:
		_r(x + i * s, y - (3 - i), 1, (3 - i) * 2 + 1, c)

func _desenhar() -> void:
	var titulo := "OPÇÕES"
	var lw := HUD.largura_arte(titulo, "ouro")
	HUD.desenhar_arte(ui, W / 2 - lw / 2, -3, titulo, "ouro")
	_painel(6, 40, W - 12, 210)
	# cabeçalhos: jogador e tipo de entrada
	for jj in 2:
		var x0: int = COL_X[jj * 2]
		var larg: int = COL_X[jj * 2 + 1] + COL_W - x0
		_r(x0, 46, larg, 11, Color8(40, 20, 56))
		_r(x0, 56, larg, 1, COR_J[jj].darkened(0.4))
		_txt_c(f8, x0 + larg / 2, 55, "JOGADOR %d" % (jj + 1), COR_J[jj])
		_txt_c(fs, COL_X[jj * 2] + COL_W / 2, 70, "TECLADO", LILAS, TINTA, false)
		var nc: String = CTRL.nome_controle(jj + 1)
		var cor_c := Color8(140, 200, 255) if nc != "" else Color8(120, 100, 140)
		_txt_c(fs, COL_X[jj * 2 + 1] + COL_W / 2, 70, nc if nc != "" else "SEM CONTROLE", cor_c, TINTA, false)
	# linhas das ações
	for i in CTRL.ACOES.size():
		var a: String = CTRL.ACOES[i]
		var y := LIN_Y + i * LIN_H
		if i % 2 == 0: _r(12, y - 2, W - 24, LIN_H, Color8(255, 255, 255, 10))
		if i == 4: _r(12, y - 3, W - 24, 1, Color8(90, 60, 110))
		_txt(fs, 16, y + 8, CTRL.NOME_ACAO[a], CREME if i == linha else Color8(200, 186, 214), TINTA, false)
		for c in 4:
			var j := 1 if c < 2 else 2
			var x: int = COL_X[c]
			var sel := i == linha and c == coluna
			if sel:
				var cor_sel: Color = OURO if not esperando or fmod(t, 0.5) < 0.3 else CREME
				_r(x - 1, y - 2, COL_W + 2, LIN_H - 1, TINTA)
				_r(x, y - 1, COL_W, LIN_H - 3, Color8(70, 40, 24))
				_r(x, y - 1, COL_W, 1, cor_sel); _r(x, y + LIN_H - 5, COL_W, 1, cor_sel)
				_r(x, y - 1, 1, LIN_H - 3, cor_sel); _r(x + COL_W - 1, y - 1, 1, LIN_H - 3, cor_sel)
			var cx := x + COL_W / 2
			if sel and esperando:
				_txt_c(fs, cx, y + 8, "APERTE..." if fmod(t, 0.6) < 0.4 else "", OURO, TINTA, false)
				continue
			if c % 2 == 0:
				_txt_c(fs, cx, y + 8, CTRL.nome_tecla(int(CTRL.teclas[j][a])), CREME if sel else Color8(230, 220, 236), TINTA, false)
			elif i < 4:
				_txt_c(fs, cx, y + 8, ["CIMA (FIXO)", "BAIXO (FIXO)", "ESQ. (FIXO)", "DIR. (FIXO)"][i], Color8(120, 104, 140), TINTA, false)
			elif CTRL.dispositivo[j] < 0:
				_txt_c(fs, cx, y + 8, "-", Color8(120, 104, 140), TINTA, false)
			else:
				var b := int(CTRL.botoes[j][a])
				var nome := CTRL.nome_botao(j, b)
				var iw := 11
				if not b in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y]: iw = _larg(fs, nome) + 6
				var tw := iw + 4 + (_larg(fs, nome) if iw == 11 else 0)
				var ix := cx - tw / 2
				CTRL.desenhar_botao(ui, fs, ix, y - 1, j, b)
				if iw == 11: _txt(fs, ix + 15, y + 8, nome, CREME, TINTA, false)
	# volume: MÚSICA e EFEITOS (barra de 10 gomos)
	for k in 2:
		var i := 8 + k
		var y := LIN_Y + 8 * LIN_H + 5 + k * 12
		var v: float = Som.vol_musica if k == 0 else Som.vol_efeitos
		var sel := i == linha
		if k == 0: _r(12, y - 3, W - 24, 1, Color8(90, 60, 110))
		_txt(fs, 150, y + 8, ["MÚSICA", "EFEITOS"][k], CREME if sel else Color8(200, 186, 214), TINTA, false)
		var bx := 230
		if sel and fmod(t, 0.8) < 0.55: _seta(bx - 10, y + 3, 1, OURO); _seta(bx + 10 * 9 + 6, y + 3, -1, OURO)
		for g in 10:
			var aceso := g < int(round(v * 10.0))
			_r(bx + g * 9, y, 7, 8, TINTA)
			_r(bx + g * 9 + 1, y + 1, 5, 6, (OURO if sel else Color8(214, 170, 92)) if aceso else Color8(46, 26, 58))
			if aceso: _r(bx + g * 9 + 1, y + 1, 5, 1, CREME)
		_txt(fs, bx + 116, y + 8, "%d%%" % int(round(v * 100.0)), CREME if sel else Color8(170, 150, 200), TINTA, false)
	# TELA: janela, janela cheia ou tela cheia
	var yt := LIN_Y + 8 * LIN_H + 5 + 24
	var st := linha == 10
	_txt(fs, 150, yt + 8, "TELA", CREME if st else Color8(200, 186, 214), TINTA, false)
	_txt(fs, 230, yt + 8, Tela.NOMES[Tela.modo], OURO if st else Color8(214, 170, 92), TINTA, false)
	if st and fmod(t, 0.8) < 0.55: _seta(220, yt + 3, 1, OURO); _seta(230 + _larg(fs, Tela.NOMES[Tela.modo]) + 9, yt + 3, -1, OURO)
	# PADRÃO e VOLTAR
	for k in 2:
		var i := 11 + k
		var s: String = ["RESTAURAR O PADRÃO", "VOLTAR"][k]
		var y := LIN_Y + 8 * LIN_H + 42 + k * 13
		var cor := OURO if i == linha else Color8(200, 186, 214)
		_txt_c(f8, W / 2, y + 8, s, cor)
		if i == linha and fmod(t, 0.8) < 0.55:
			var lw2 := _larg(f8, s)
			_seta(W / 2 - lw2 / 2 - 10, y + 4, 1, OURO); _seta(W / 2 + lw2 / 2 + 8, y + 4, -1, OURO)
	# dica / aviso
	var dica := "ESC CANCELA" if esperando else "SETAS ESCOLHEM   ENTER TROCA   ESC VOLTA" if linha < 8 or linha > 10 else "ESQUERDA E DIREITA MUDAM A TELA   F11 TELA CHEIA   ESC VOLTA" if linha == 10 else "ESQUERDA E DIREITA MUDAM O VOLUME   ESC VOLTA"
	if esperando and _e_controle(): dica = "APERTE UM BOTÃO OU GATILHO DO CONTROLE   ESC CANCELA"
	elif esperando: dica = "APERTE A NOVA TECLA   ESC CANCELA"
	if t_aviso > 0.0: _txt_c(fs, W / 2, 262, aviso, OURO, TINTA, false)
	else: _txt_c(fs, W / 2, 262, dica, Color8(170, 150, 200), TINTA, false)

# ---------------------------------------------------------------- captura (teste)
func _salvar(p: String) -> void:
	var img := get_viewport().get_texture().get_image()
	img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(p)

func _capturar() -> void:
	if captura == "": return
	if _passo_cap == 0 and t > 1.2:
		_salvar(captura); _passo_cap = 1
		linha = 5; coluna = 2; esperando = true; t_espera = 0.0
	elif _passo_cap == 1 and t > 1.7:
		_salvar(captura.get_basename() + "_espera.png"); get_tree().quit()
