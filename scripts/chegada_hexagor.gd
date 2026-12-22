extends Node
## Abertura do HEXAGOR: no 1º round da partida as seis feras-máquina chegam inteiras, viram peças e se encaixam (animação
## "transforma", feita em fonte-blender/animacao/hexagor/transforma.py). Vem depois da abertura do palco, se ele tiver
## uma. Dura ~4,7 s; qualquer golpe ou Start/Esc pula. Nos outros rounds a entrada é a curta ("intro").
## main.gd cria este nó e espera fim_chegada(). As faíscas dos encaixes são de esp_hexagor.gd; os sons, de dados_hexagor.gd.

const BOTOES := ["p1_jab", "p1_direto", "p1_chute", "p1_chute_alto", "p2_jab", "p2_direto", "p2_chute", "p2_chute_alto", "pausa", "ui_accept"]
const QUADRO_INTRO := 12.0       # a transformação termina na pose deste quadro da "intro"; a entrada segue dali
const QUADRO_LETREIRO := 23.0    # ...até aqui (caiu em pé e ergueu a espada): só então entra o "ROUND 1"
const Q_BRILHO := 49             # montado: raios de luz saem de trás dele
## quadro da transformação -> força do tremor (as peças batendo; o último é a cabeça saindo)
const BATIDAS := {27: 2.0, 32: 1.0, 35: 1.0, 38: 1.0, 42: 2.0, 45: 1.0, 49: 3.0}

var main: Node
var lutadores: Array = []        # quem se transforma (os dois, se for HEXAGOR contra HEXAGOR)
var t := 0.0
var _q := -1
var _em_pe := false              # já montado, tocando o resto da "intro"
var _tremor := 0.0
var _pular_teste := 0.0

## quem tem transformação; vazio = não há o que mostrar
static func quem(p1: Node, p2: Node) -> Array:
	return [p1, p2].filter(func(l): return l.boneco.tem("transforma"))

func iniciar(main_: Node, quem_: Array) -> void:
	main = main_; lutadores = quem_
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--chegada-pular="): _pular_teste = float(a.split("=")[1])
	for l in lutadores:
		l.set_physics_process(false)      # o corpo ainda não existe: só a animação anda
		l.boneco.visible = true; l.sombra.visible = false
		l.tocar("transforma", 1.0, true)
	_hud_visivel(false)

func _hud_visivel(v: bool) -> void:
	var no: Node = main.painel
	while no and not (no is CanvasLayer): no = no.get_parent()
	if no is CanvasLayer: (no as CanvasLayer).visible = v

func _physics_process(dt: float) -> void:
	t += dt
	for l in lutadores: l.boneco.avancar(dt)
	var b: Sprites.Boneco = lutadores[0].boneco
	var q := int(b.t * b.fps)
	if _em_pe:
		if _q < 15 and q >= 15: _tremor = 3.0      # os pés batem no chão
		_q = q
	else: _montagem(q)
	_tremor = maxf(0.0, _tremor - dt * 9.0)
	var f := int(ceil(_tremor))
	main.camera.offset = Vector2(randi_range(-f, f), randi_range(-f, f))
	if _pular_teste > 0.0 and t >= _pular_teste: _terminar(); return
	if _em_pe and q >= QUADRO_LETREIRO: _terminar(); return
	if not _em_pe and b.t >= b.duracao(): _por_de_pe()
	if t < 0.25: return
	for bt in BOTOES:
		if InputMap.has_action(bt) and Input.is_action_just_pressed(bt): _terminar(); return

func _por_de_pe() -> void:
	_em_pe = true; _q = int(QUADRO_INTRO)
	for l in lutadores:
		l.tocar("intro", 1.0, true, "idle")
		l.boneco.t = QUADRO_INTRO / l.boneco.fps
		l.sombra.visible = true

func _montagem(q: int) -> void:
	for k in BATIDAS:
		if k > _q and k <= q: _tremor = maxf(_tremor, BATIDAS[k])
	if _q < Q_BRILHO and q >= Q_BRILHO:
		for l in lutadores:      # atrás do corpo; a faixa de luz na armadura já vem desenhada nos quadros
			FxEsp.tocar(main.efeitos, "hexagor_brilho", l.posicao_osso("spine_03"), l.olhando, 1.0, {"luz": EspHexagor.luz_de(l)}, 5)
	_q = q

func _terminar() -> void:
	set_physics_process(false)
	main.camera.offset = Vector2.ZERO
	_hud_visivel(true)
	if not _em_pe: _por_de_pe()       # pulou no meio: já aparece montado, caindo em pé
	for l in lutadores: l.set_physics_process(true)
	main.fim_chegada()
	queue_free()
