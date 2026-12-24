extends Node
## Controles do jogo, montados por código e salvos em user://controles.cfg (editáveis em OPÇÕES).
## Teclado: P1 A/D/W/S + J K L U I O; P2 setas + Num 1 2 3 4 5 6 (padrão; tudo pode ser trocado).
## Controle físico (Xbox, PlayStation e genéricos): direcional e analógico esquerdo andam; os 4 golpes vão nos
## botões de face (padrão X/Y/A/B no Xbox = quadrado/triângulo/cruz/bola no PlayStation), o agarrão no RB/R1 e o gancho no
## RT/R2; todos podem ser trocados.
## Cada jogador tem o seu controle: o 1º conectado é do P1, o 2º do P2. Desconectar e reconectar no meio do
## jogo (hot-plug) devolve o controle ao mesmo jogador, sem trocar os lados.
## Segurar "para trás" defende; agachado + trás defende baixo. Especial: ↓ ↘ → + soco.

const ACOES := ["cima", "baixo", "esq", "dir", "jab", "direto", "chute", "chute_alto", "agarrao", "gancho"]
const GOLPES := ["jab", "direto", "chute", "chute_alto", "agarrao", "gancho"]
const NOME_ACAO := {"cima": "PULAR", "baixo": "AGACHAR", "esq": "ESQUERDA", "dir": "DIREITA",
	"jab": "SOCO FRACO", "direto": "SOCO FORTE", "chute": "CHUTE FRACO", "chute_alto": "CHUTE FORTE",
	"agarrao": "AGARRÃO", "gancho": "GANCHO"}
const TECLAS_PADRAO := {
	1: {"cima": KEY_W, "baixo": KEY_S, "esq": KEY_A, "dir": KEY_D, "jab": KEY_J, "direto": KEY_K, "chute": KEY_U, "chute_alto": KEY_I, "agarrao": KEY_L, "gancho": KEY_O},
	2: {"cima": KEY_UP, "baixo": KEY_DOWN, "esq": KEY_LEFT, "dir": KEY_RIGHT, "jab": KEY_KP_1, "direto": KEY_KP_2, "chute": KEY_KP_4, "chute_alto": KEY_KP_5, "agarrao": KEY_KP_3, "gancho": KEY_KP_6},
}
# botão do controle: inteiro >= 0 = JoyButton; -1 = gatilho esquerdo; -2 = gatilho direito (são eixos no Godot)
const BOTOES_PADRAO := {"jab": JOY_BUTTON_X, "direto": JOY_BUTTON_Y, "chute": JOY_BUTTON_A, "chute_alto": JOY_BUTTON_B,
	"agarrao": JOY_BUTTON_RIGHT_SHOULDER, "gancho": -2}
const GATILHO_E := -1
const GATILHO_D := -2
const ZONA_MORTA := 0.45
const ARQUIVO := "user://controles.cfg"

static var teclas := {1: {}, 2: {}}
static var botoes := {1: {}, 2: {}}
static var dispositivo := {1: -1, 2: -1}   # joypad de cada jogador (-1 = nenhum)
static var vez := 0                         # muda a cada troca (telas que desenham os nomes redesenham)
static var fingir := {}                     # só para capturas de teste: --fingir-controle=xbox,ps

signal mudou

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_trazer_ajustes_antigos()
	_padrao()
	_carregar()
	for dev in Input.get_connected_joypads(): _conectou(dev)
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--fingir-controle="):
			var l := a.split("=")[1].split(",")
			for i in mini(2, l.size()):
				fingir[i + 1] = l[i]; dispositivo[i + 1] = 6 + i
	Input.joy_connection_changed.connect(_ao_mudar_conexao)
	for a in ["pausa", "reiniciar"]:
		if not InputMap.has_action(a): InputMap.add_action(a)
	var f5 := InputEventKey.new(); f5.physical_keycode = KEY_F5; InputMap.action_add_event("reiniciar", f5)
	aplicar()

static func _padrao() -> void:
	for j in [1, 2]:
		teclas[j] = TECLAS_PADRAO[j].duplicate()
		botoes[j] = BOTOES_PADRAO.duplicate()

## volta tudo ao padrão (tela de opções)
func restaurar() -> void:
	_padrao(); aplicar(); salvar()

# ---------------------------------------------------------------- controles conectados (hot-plug)
func _ao_mudar_conexao(dev: int, conectado: bool) -> void:
	if conectado: _conectou(dev)
	else:
		for j in [1, 2]:
			if dispositivo[j] == dev: dispositivo[j] = -1
	aplicar()

func _conectou(dev: int) -> void:
	for j in [1, 2]:
		if dispositivo[j] == dev: return
	# reconexão: o Godot costuma devolver o mesmo número; senão vai pro 1º jogador sem controle
	for j in [1, 2]:
		if dispositivo[j] == -1:
			dispositivo[j] = dev; return

## tipo do controle de um jogador, pros nomes e ícones na tela: "xbox", "ps", "nintendo", "generico" ou "" (nenhum)
static func tipo(j: int) -> String:
	var dev: int = dispositivo[j]
	if dev < 0: return ""
	if fingir.has(j): return fingir[j]
	var n := Input.get_joy_name(dev).to_lower()
	for k in ["ps5", "ps4", "ps3", "dualsense", "dualshock", "playstation", "sony", "wireless controller"]:
		if k in n: return "ps"
	for k in ["xbox", "xinput", "microsoft", "x-box"]:
		if k in n: return "xbox"
	for k in ["nintendo", "switch", "pro controller", "joy-con"]:
		if k in n: return "nintendo"
	return "generico"

static func nome_controle(j: int) -> String:
	match tipo(j):
		"ps": return "PLAYSTATION"
		"xbox": return "XBOX"
		"nintendo": return "NINTENDO"
		"generico": return "CONTROLE"
	return ""

# ---------------------------------------------------------------- InputMap
## refaz as ações dos dois jogadores a partir das teclas, dos botões e dos controles conectados
func aplicar() -> void:
	for j in [1, 2]:
		for a in ACOES:
			var nome := "p%d_%s" % [j, a]
			if not InputMap.has_action(nome): InputMap.add_action(nome, ZONA_MORTA)
			InputMap.action_erase_events(nome)
			InputMap.action_set_deadzone(nome, ZONA_MORTA)
			var ev := InputEventKey.new(); ev.physical_keycode = int(teclas[j][a])
			InputMap.action_add_event(nome, ev)
			var dev: int = dispositivo[j]
			if dev < 0: continue
			match a:
				"esq": _botao(nome, JOY_BUTTON_DPAD_LEFT, dev); _eixo(nome, JOY_AXIS_LEFT_X, -1.0, dev)
				"dir": _botao(nome, JOY_BUTTON_DPAD_RIGHT, dev); _eixo(nome, JOY_AXIS_LEFT_X, 1.0, dev)
				"cima": _botao(nome, JOY_BUTTON_DPAD_UP, dev); _eixo(nome, JOY_AXIS_LEFT_Y, -1.0, dev)
				"baixo": _botao(nome, JOY_BUTTON_DPAD_DOWN, dev); _eixo(nome, JOY_AXIS_LEFT_Y, 1.0, dev)
				_:
					var b: int = int(botoes[j][a])
					if b == GATILHO_E: _eixo(nome, JOY_AXIS_TRIGGER_LEFT, 1.0, dev)
					elif b == GATILHO_D: _eixo(nome, JOY_AXIS_TRIGGER_RIGHT, 1.0, dev)
					else: _botao(nome, b, dev)
	# pausa: Esc e o Start de cada controle conectado
	InputMap.action_erase_events("pausa")
	var esc := InputEventKey.new(); esc.physical_keycode = KEY_ESCAPE; InputMap.action_add_event("pausa", esc)
	for j in [1, 2]:
		if dispositivo[j] >= 0: _botao("pausa", JOY_BUTTON_START, dispositivo[j])
	vez += 1
	mudou.emit()

func _botao(acao: String, b: int, dev: int) -> void:
	var ev := InputEventJoypadButton.new(); ev.button_index = b as JoyButton; ev.device = dev
	InputMap.action_add_event(acao, ev)

func _eixo(acao: String, eixo: JoyAxis, valor: float, dev: int) -> void:
	var ev := InputEventJoypadMotion.new(); ev.axis = eixo; ev.axis_value = valor; ev.device = dev
	InputMap.action_add_event(acao, ev)

# ---------------------------------------------------------------- trocar tecla/botão (tela de opções)
## põe a tecla na ação; se ela já era de outra ação (de qualquer jogador), as duas trocam de lugar
func definir_tecla(j: int, acao: String, tecla: int) -> void:
	var antiga: int = teclas[j][acao]
	for jj in [1, 2]:
		for a in ACOES:
			if teclas[jj][a] == tecla and not (jj == j and a == acao):
				teclas[jj][a] = antiga
	teclas[j][acao] = tecla
	aplicar(); salvar()

## mesmo esquema pros botões (só os golpes; cada jogador tem o seu controle, então troca dentro do jogador)
func definir_botao(j: int, acao: String, botao: int) -> void:
	var antigo: int = botoes[j][acao]
	for a in GOLPES:
		if botoes[j][a] == botao and a != acao: botoes[j][a] = antigo
	botoes[j][acao] = botao
	aplicar(); salvar()

func salvar() -> void:
	var cfg := ConfigFile.new()
	for j in [1, 2]:
		for a in ACOES: cfg.set_value("p%d_teclado" % j, a, teclas[j][a])
		for a in GOLPES: cfg.set_value("p%d_controle" % j, a, botoes[j][a])
	cfg.save(ARQUIVO)

## O jogo se chamava "Ruína Arcana", e a pasta user:// leva o nome do jogo: na primeira vez com o nome novo, copia de lá os
## ajustes salvos (controles, som, tela e dificuldade). Roda antes de todo mundo porque este é o primeiro autoload.
func _trazer_ajustes_antigos() -> void:
	var nova := OS.get_user_data_dir(); var antiga := nova.get_base_dir().path_join("Ruína Arcana")
	if antiga == nova or not DirAccess.dir_exists_absolute(antiga): return
	for arq in ["controles.cfg", "audio.cfg", "tela.cfg", "dificuldade.cfg"]:
		if FileAccess.file_exists(antiga.path_join(arq)) and not FileAccess.file_exists(nova.path_join(arq)):
			DirAccess.copy_absolute(antiga.path_join(arq), nova.path_join(arq))

func _carregar() -> void:
	var cfg := ConfigFile.new()
	if cfg.load(ARQUIVO) != OK: return
	for j in [1, 2]:
		for a in ACOES: teclas[j][a] = int(cfg.get_value("p%d_teclado" % j, a, teclas[j][a]))
		for a in GOLPES: botoes[j][a] = int(cfg.get_value("p%d_controle" % j, a, botoes[j][a]))
	# arquivo salvo antes de existirem o agarrão e o gancho: se a tecla padrão deles já está em uso, pega uma livre
	for j in [1, 2]:
		for a in ["agarrao", "gancho"]:
			if not cfg.has_section_key("p%d_teclado" % j, a): teclas[j][a] = _livre(teclas[j][a], [KEY_L, KEY_O, KEY_P, KEY_H, KEY_Y, KEY_N, KEY_M, KEY_B], _usadas(j, a))
			if not cfg.has_section_key("p%d_controle" % j, a):
				botoes[j][a] = _livre(botoes[j][a], [JOY_BUTTON_RIGHT_SHOULDER, GATILHO_D, JOY_BUTTON_LEFT_SHOULDER, GATILHO_E, JOY_BUTTON_X, JOY_BUTTON_Y, JOY_BUTTON_A, JOY_BUTTON_B],
						GOLPES.filter(func(o): return o != a).map(func(o): return botoes[j][o]))

## teclas ocupadas por outras ações dos dois jogadores
static func _usadas(j: int, acao: String) -> Array:
	var l := []
	for jj in [1, 2]:
		for a in ACOES: if not (jj == j and a == acao): l.append(teclas[jj][a])
	return l

static func _livre(quer: int, outras: Array, usadas: Array) -> int:
	for k in [quer] + outras: if k not in usadas: return k
	return quer

# ---------------------------------------------------------------- nomes pra tela
static func nome_tecla(tecla: int) -> String:
	match tecla:
		KEY_UP: return "CIMA"
		KEY_DOWN: return "BAIXO"
		KEY_LEFT: return "ESQ."
		KEY_RIGHT: return "DIR."
		KEY_SPACE: return "ESPAÇO"
		KEY_ENTER: return "ENTER"
		KEY_SHIFT: return "SHIFT"
		KEY_CTRL: return "CTRL"
		KEY_ALT: return "ALT"
		KEY_TAB: return "TAB"
		KEY_BACKSPACE: return "APAGAR"
	var s := OS.get_keycode_string(tecla).to_upper()
	s = s.replace("KP ", "NUM ")
	return s

## texto curto de um botão do controle
static func nome_botao(j: int, b: int) -> String:
	var t := tipo(j)
	if b == GATILHO_E: return "L2" if t == "ps" else ("ZL" if t == "nintendo" else "LT")
	if b == GATILHO_D: return "R2" if t == "ps" else ("ZR" if t == "nintendo" else "RT")
	match b:
		JOY_BUTTON_LEFT_SHOULDER: return "L1" if t == "ps" else ("L" if t == "nintendo" else "LB")
		JOY_BUTTON_RIGHT_SHOULDER: return "R1" if t == "ps" else ("R" if t == "nintendo" else "RB")
		JOY_BUTTON_LEFT_STICK: return "L3" if t == "ps" else "LS"
		JOY_BUTTON_RIGHT_STICK: return "R3" if t == "ps" else "RS"
	if t == "ps":
		return {JOY_BUTTON_A: "CRUZ", JOY_BUTTON_B: "BOLA", JOY_BUTTON_X: "QUADRADO", JOY_BUTTON_Y: "TRIÂNGULO"}.get(b, "B%d" % b)
	if t == "nintendo":   # no layout do Godot o botão de baixo é A; no Nintendo esse botão se chama B
		return {JOY_BUTTON_A: "B", JOY_BUTTON_B: "A", JOY_BUTTON_X: "Y", JOY_BUTTON_Y: "X"}.get(b, "B%d" % b)
	return {JOY_BUTTON_A: "A", JOY_BUTTON_B: "B", JOY_BUTTON_X: "X", JOY_BUTTON_Y: "Y"}.get(b, "B%d" % b)

## ícone do botão em pixel: redondo e colorido com a letra (Xbox/genérico), símbolo (PlayStation) ou
## plaquinha com o nome (ombros e gatilhos). (x, y) = canto de cima-esquerda, 11 px de altura. Devolve a largura.
static func desenhar_botao(ci: CanvasItem, f: Font, x: int, y: int, j: int, b: int) -> int:
	var t := tipo(j)
	var tinta := Color8(14, 6, 24)
	if not b in [JOY_BUTTON_A, JOY_BUTTON_B, JOY_BUTTON_X, JOY_BUTTON_Y]:
		var s := nome_botao(j, b)
		var w := int(f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x) + 6
		ci.draw_rect(Rect2(x, y + 1, w, 9), tinta)
		ci.draw_rect(Rect2(x + 1, y + 2, w - 2, 7), Color8(70, 64, 84))
		ci.draw_rect(Rect2(x + 1, y + 2, w - 2, 1), Color8(130, 122, 150))
		ci.draw_string(f, Vector2(x + 3, y + 8), s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color8(240, 236, 250))
		return w
	var cor: Color
	if t == "ps": cor = Color8(40, 36, 52)
	else: cor = {JOY_BUTTON_A: Color8(84, 176, 60), JOY_BUTTON_B: Color8(214, 60, 52), JOY_BUTTON_X: Color8(56, 120, 220), JOY_BUTTON_Y: Color8(232, 186, 40)}[b]
	for r in [[3, 0, 5, 1], [1, 1, 9, 1], [1, 9, 9, 1], [3, 10, 5, 1], [0, 3, 1, 5], [10, 3, 1, 5], [1, 2, 1, 1], [9, 2, 1, 1], [1, 8, 1, 1], [9, 8, 1, 1]]:
		ci.draw_rect(Rect2(x + r[0], y + r[1], r[2], r[3]), tinta)
	ci.draw_rect(Rect2(x + 2, y + 2, 7, 7), cor); ci.draw_rect(Rect2(x + 1, y + 3, 9, 5), cor); ci.draw_rect(Rect2(x + 3, y + 1, 5, 9), cor)
	ci.draw_rect(Rect2(x + 3, y + 2, 3, 1), cor.lightened(0.45))
	if t == "ps":
		var c2: Color = {JOY_BUTTON_A: Color8(120, 170, 255), JOY_BUTTON_B: Color8(255, 100, 110), JOY_BUTTON_X: Color8(240, 130, 210), JOY_BUTTON_Y: Color8(90, 220, 170)}[b]
		match b:
			JOY_BUTTON_A:
				for k in 5:
					ci.draw_rect(Rect2(x + 3 + k, y + 3 + k, 1, 1), c2); ci.draw_rect(Rect2(x + 7 - k, y + 3 + k, 1, 1), c2)
			JOY_BUTTON_B:
				for r in [[4, 3, 3, 1], [4, 7, 3, 1], [3, 4, 1, 3], [7, 4, 1, 3]]: ci.draw_rect(Rect2(x + r[0], y + r[1], r[2], r[3]), c2)
			JOY_BUTTON_X:
				for r in [[3, 3, 5, 1], [3, 7, 5, 1], [3, 3, 1, 5], [7, 3, 1, 5]]: ci.draw_rect(Rect2(x + r[0], y + r[1], r[2], r[3]), c2)
			JOY_BUTTON_Y:
				for r in [[5, 3, 1, 1], [4, 4, 1, 2], [6, 4, 1, 2], [3, 6, 1, 1], [7, 6, 1, 1], [3, 7, 5, 1]]: ci.draw_rect(Rect2(x + r[0], y + r[1], r[2], r[3]), c2)
	else:
		var letra := nome_botao(j, b)
		var lw := int(f.get_string_size(letra, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
		ci.draw_string(f, Vector2(x + 6 - lw / 2, y + 8), letra, HORIZONTAL_ALIGNMENT_LEFT, -1, 8, Color8(255, 255, 255))
	return 11

## Lê o estado do jogador j: x (-1 esquerda .. 1 direita), y (-1 cima .. 1 baixo) e os botões apertados agora.
static func ler(j: int) -> Dictionary:
	var n: Array = _NOMES[j]   # nomes das ações já prontos (sem montar strings a cada quadro)
	var x := Input.get_action_strength(n[1]) - Input.get_action_strength(n[0])
	var y := Input.get_action_strength(n[3]) - Input.get_action_strength(n[2])
	# direcional de 8 posições: o analógico na diagonal dá ~0,47 em cada eixo depois da zona morta, abaixo dos
	# limites do lutador (0,5 para agachar/pular): ↙ não defendia baixo e ↗ não pulava. Passa o eixo para -1/0/1.
	x = signf(x) if absf(x) > 0.02 else 0.0
	y = signf(y) if absf(y) > 0.02 else 0.0
	return {"x": x, "y": y, "jab": Input.is_action_just_pressed(n[4]), "direto": Input.is_action_just_pressed(n[5]),
		"chute": Input.is_action_just_pressed(n[6]), "chute_alto": Input.is_action_just_pressed(n[7]),
		"agarrao": Input.is_action_just_pressed(n[8]), "gancho": Input.is_action_just_pressed(n[9])}

const _NOMES := {
	1: [&"p1_esq", &"p1_dir", &"p1_cima", &"p1_baixo", &"p1_jab", &"p1_direto", &"p1_chute", &"p1_chute_alto", &"p1_agarrao", &"p1_gancho"],
	2: [&"p2_esq", &"p2_dir", &"p2_cima", &"p2_baixo", &"p2_jab", &"p2_direto", &"p2_chute", &"p2_chute_alto", &"p2_agarrao", &"p2_gancho"],
}

## F11 alterna a tela cheia em qualquer tela do jogo. Exclusiva: no Windows evita a composição da área de trabalho
## (menos atraso e menos trabalho para a GPU integrada); a escala inteira do projeto dá 4x exatos em 1920x1080.
func _unhandled_input(ev: InputEvent) -> void:
	if ev is InputEventKey and ev.pressed and not ev.echo and ev.physical_keycode == KEY_F11:
		Tela.alternar()
		get_viewport().set_input_as_handled()
