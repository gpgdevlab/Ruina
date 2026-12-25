extends Node
## Modo de tela do jogo: JANELA, JANELA CHEIA (sem borda, cobre o monitor; troca de programa na hora) e
## TELA CHEIA (exclusiva; menos atraso). Escolhido em OPÇÕES, salvo em user://tela.cfg e aplicado ao abrir.
## Escala: múltiplo inteiro de 480x270 sempre que ele ocupa quase tudo (4x exatos em 1920x1080). Quando sobraria
## muita tarja preta (janela maximizada, 1366x768...), a imagem cresce até encostar na borda, na mesma proporção.
signal mudou

enum { JANELA, JANELA_CHEIA, TELA_CHEIA }
const NOMES := ["JANELA", "JANELA CHEIA", "TELA CHEIA"]
const ARQ := "user://tela.cfg"
const BASE := Vector2i(480, 270)
const OCUPA_MIN := 0.92     # abaixo disso a escala inteira deixa tarja demais

var modo := JANELA

## gravação de vídeo e testes sem janela não mexem na tela
func _livre() -> bool:
	return DisplayServer.get_name() != "headless" and Engine.get_write_movie_path() == ""

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	get_tree().auto_accept_quit = false      # o X da janela passa por Memoria.fechar, abaixo
	set_process(_livre())
	if not _livre(): return
	var c := ConfigFile.new()
	if c.load(ARQ) == OK: modo = clampi(int(c.get_value("tela", "modo", JANELA)), 0, 2)
	if modo != JANELA: _aplicar.call_deferred()
	_escala()

func _notification(o_que: int) -> void:
	if o_que == NOTIFICATION_WM_CLOSE_REQUEST: Memoria.fechar(get_tree())

func definir(m: int) -> void:
	modo = posmod(m, 3)
	if _livre(): _aplicar()
	var c := ConfigFile.new()
	c.set_value("tela", "modo", modo); c.save(ARQ)
	mudou.emit()

## F11: vai e volta entre a janela e a tela cheia
func alternar() -> void:
	definir(TELA_CHEIA if modo == JANELA else JANELA)

func _aplicar() -> void:
	var jan := get_window()
	match modo:
		JANELA_CHEIA: jan.mode = Window.MODE_FULLSCREEN
		TELA_CHEIA: jan.mode = Window.MODE_EXCLUSIVE_FULLSCREEN
		_:
			jan.mode = Window.MODE_WINDOWED
			# 3x a base, ou o maior múltiplo que cabe na área útil, no centro do monitor
			var area := DisplayServer.screen_get_usable_rect(jan.current_screen)
			var borda := DisplayServer.window_get_size_with_decorations() - DisplayServer.window_get_size()
			var cabe := area.size - borda
			var k := clampi(mini(cabe.x / BASE.x, cabe.y / BASE.y), 1, 3)
			jan.size = BASE * k
			jan.position = area.position + (area.size - jan.size - borda) / 2 + Vector2i(borda.x / 2, borda.y - borda.x / 2)
	_escala()

## o sinal size_changed não vem quando só a janela muda (a imagem base continua 480x270): compara o tamanho aqui
var _tam := Vector2i.ZERO
func _process(_dt: float) -> void:
	var s := get_window().size
	if s != _tam: _tam = s; _escala()

func _escala() -> void:
	var jan := get_window()
	var livre := minf(float(jan.size.x) / BASE.x, float(jan.size.y) / BASE.y)
	if livre <= 0.0: return
	var inteira := livre >= 1.0 and floorf(livre) / livre >= OCUPA_MIN
	var quer := Window.CONTENT_SCALE_STRETCH_INTEGER if inteira else Window.CONTENT_SCALE_STRETCH_FRACTIONAL
	if jan.content_scale_stretch != quer: jan.content_scale_stretch = quer
