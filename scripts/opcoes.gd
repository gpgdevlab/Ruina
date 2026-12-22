extends Node2D
## OPÇÕES > CONTROLES: troca as teclas do teclado e os botões do controle dos dois jogadores (pixel art 480x270).
## Navega com setas/WASD ou o direcional de qualquer controle; Enter/Espaço/A escolhe; Esc/B volta ao título.
## Escolher uma célula espera a nova tecla (ou botão/gatilho do controle daquele jogador); Esc cancela.
## O direcional e o analógico do controle andam e não são trocados (sempre funcionam).
## Tudo fica salvo em user://controles.cfg (Controles). Argumento de teste: --opcoes-captura=arquivo.png

const CZ := preload("res://scripts/cartaz.gd")
const CTRL := preload("res://scripts/controles.gd")
const W := 480
const H := 270
const COL_X := [114, 200, 290, 376]     # P1 teclado, P1 controle, P2 teclado, P2 controle
const COL_W := 84
const LIN_Y := 78
const LIN_H := 13
const N_LIN := 13                        # 8 ações + MÚSICA + EFEITOS + TELA + PADRÃO + VOLTAR

var ui: Control
var linha := 4
var coluna := 0
var esperando := false
var t := 0.0
var t_espera := 0.0
var aviso := ""
var t_aviso := 0.0
var captura := ""
var _passo_cap := 0

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--opcoes-captura="): captura = a.split("=")[1]
		if a.begins_with("--opcoes-linha="): linha = int(a.split("=")[1])
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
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

func _txt(x: int, y: int, s: String, cor: Color, lado := -1) -> void:
	CZ.txt(ui, CZ.P, x, y, s, cor, lado)

const APAGADO := Color8(104, 86, 136)  
const CLARO := Color8(33, 19, 54)      # papel um tom abaixo: linhas alternadas e fundo do que está desligado

func _desenhar() -> void:
	CZ.ceu(ui, PackedVector2Array([Vector2.ZERO, Vector2(W, 0), Vector2(W, H), Vector2(0, H)]), 0, Color.WHITE, 80.0)
	CZ.letras(ui, 12, 10, "OPÇÕES", CZ.TINTA, Color(0, 0, 0, 0))
	CZ.painel(ui, 8, 42, W - 16, 215)
	# cabeçalhos: jogador e tipo de entrada
	for jj in 2:
		var x0: int = COL_X[jj * 2]
		var larg: int = COL_X[jj * 2 + 1] + COL_W - x0
		CZ.faixa(ui, x0, 44, larg - 5, 15, CZ.LADO[jj], 5)
		CZ.txt(ui, CZ.M, x0 + larg / 2, 56, "JOGADOR %d" % (jj + 1), CZ.LADO_LETRA[jj], 0)
		_txt(COL_X[jj * 2] + COL_W / 2, 70, "TECLADO", CZ.CINZA, 0)
		var nc: String = CTRL.nome_controle(jj + 1)
		_txt(COL_X[jj * 2 + 1] + COL_W / 2, 70, nc if nc != "" else "SEM CONTROLE", CZ.OSSO if nc != "" else APAGADO, 0)
	# linhas das ações
	for i in CTRL.ACOES.size():
		var a: String = CTRL.ACOES[i]
		var y := LIN_Y + i * LIN_H
		if i % 2 == 0: _r(12, y - 2, W - 24, LIN_H, CLARO)
		if i == linha: _r(12, y - 2, 98, LIN_H, CZ.AMA)
		_txt(17, y + 7, CTRL.NOME_ACAO[a], CZ.TINTA if i == linha else CZ.OSSO)
		for c in 4:
			var j := 1 if c < 2 else 2
			var x: int = COL_X[c]
			var sel := i == linha and c == coluna
			if sel: _r(x, y - 2, COL_W, LIN_H, CZ.LADO[j - 1] if not esperando or fmod(t, 0.5) < 0.3 else CZ.TINTA)
			var cx := x + COL_W / 2
			var cor: Color = CZ.LADO_LETRA[j - 1] if sel else CZ.OSSO
			if sel and esperando:
				_txt(cx, y + 7, "APERTE..." if fmod(t, 0.6) < 0.4 else "", CZ.AMA, 0)
				continue
			if c % 2 == 0:
				_txt(cx, y + 7, CTRL.nome_tecla(int(CTRL.teclas[j][a])), cor, 0)
			elif i < 4:
				_txt(cx, y + 7, ["CIMA (FIXO)", "BAIXO (FIXO)", "ESQ. (FIXO)", "DIR. (FIXO)"][i], cor if sel else APAGADO, 0)
			elif CTRL.dispositivo[j] < 0:
				_txt(cx, y + 7, "-", cor if sel else APAGADO, 0)
			else:
				var b := int(CTRL.botoes[j][a])
				var nome := CTRL.nome_botao(j, b)
				var iw := 11
				if not b in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y]: iw = CZ.larg(CZ.P, nome) + 6
				var tw := iw + 4 + (CZ.larg(CZ.P, nome) if iw == 11 else 0)
				var ix := cx - tw / 2
				CTRL.desenhar_botao(ui, CZ._f(CZ.P), ix, y - 1, j, b)
				if iw == 11: _txt(ix + 15, y + 7, nome, cor)
	# volume (barra de 10 gomos) e modo de tela
	_r(12, LIN_Y + 8 * LIN_H, W - 24, 1, CZ.TINTA2)
	for k in 3:
		var y := LIN_Y + 8 * LIN_H + 4 + k * 12
		var sel := linha == 8 + k
		if sel: CZ.faixa(ui, 138, y - 1, 226, 12, CZ.AMA, 4)
		var cor := CZ.TINTA if sel else CZ.OSSO
		_txt(150, y + 7, ["MÚSICA", "EFEITOS", "TELA"][k], cor)
		var fim := 90
		if k < 2:
			var v: float = Som.vol_musica if k == 0 else Som.vol_efeitos
			for g in 10:
				var aceso := g < int(round(v * 10.0))
				CZ.faixa(ui, 230 + g * 9, y + 1, 6, 7, (CZ.TINTA if sel else CZ.AMA) if aceso else (Color8(214, 152, 104) if sel else CZ.TINTA2), 2)
			_txt(358, y + 7, "%d%%" % int(round(v * 100.0)), cor, 1)
		else:
			_txt(230, y + 7, Tela.NOMES[Tela.modo], CZ.TINTA if sel else CZ.AMA); fim = CZ.larg(CZ.P, Tela.NOMES[Tela.modo]) + 2
		if sel and fmod(t, 0.8) < 0.55: CZ.seta(ui, 221, y + 5, -1, CZ.TINTA); CZ.seta(ui, 230 + fim + 7, y + 5, 1, CZ.TINTA)
	# PADRÃO e VOLTAR
	for k in 2:
		var s: String = ["RESTAURAR O PADRÃO", "VOLTAR"][k]
		var y := LIN_Y + 8 * LIN_H + 41 + k * 15
		var sel := linha == 11 + k
		if sel: CZ.faixa(ui, W / 2 - CZ.larg(CZ.M, s) / 2 - 20, y, CZ.larg(CZ.M, s) + 34, 15, CZ.AMA, 6)
		CZ.txt(ui, CZ.M, W / 2, y + 12, s, CZ.TINTA if sel else CZ.OSSO, 0)
	# dica / aviso
	var dica := "SETAS  ESCOLHEM    ENTER  TROCA    ESC  VOLTA"
	if linha == 10: dica = "ESQUERDA E DIREITA  MUDAM A TELA    F11  TELA CHEIA    ESC  VOLTA"
	elif linha in [8, 9]: dica = "ESQUERDA E DIREITA  MUDAM O VOLUME    ESC  VOLTA"
	if esperando: dica = "APERTE UM BOTÃO OU GATILHO DO CONTROLE    ESC  CANCELA" if _e_controle() else "APERTE A NOVA TECLA    ESC  CANCELA"
	CZ.dica(ui, aviso if t_aviso > 0.0 else dica, CZ.AMA if t_aviso > 0.0 else CZ.OSSO)

# ---------------------------------------------------------------- captura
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
