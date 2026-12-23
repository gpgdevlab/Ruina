extends Node2D
## OLLO, o dragão-azul: parceiro do Cássio. Só visual, não luta nem é atingido. Voa atrás do ombro dele,
## se encolhe quando o Cássio apanha e comemora no ar na vitória. No Interrogatório, mergulha até o pescoço
## do rival, dá uma ferroada azul (o rival treme com faíscas) e volta para o ombro enquanto
## o Cássio entra com os socos. Só efeito: o dano do especial não muda. Criado por lutador.gd (dados "parceiro").

const FOLHA := "res://assets/cassio/pixel/extra/ollo.json"
const ATRAS := 30.0         # px atrás do Cássio
const ALTURA := -84.0       # voa mais ou menos na altura do ombro
const VEL := 170.0
const APANHA := ["atordoado", "preso", "agarrado", "queda", "caido", "nocaute"]
const IDA := 0.16           # mergulho até o pescoço do rival (s)
const PICA := 0.22          # quanto tempo fica dando o bote
const VOLTA := 0.30
const FAISCA := 0.75        # quanto tempo o rival treme com as faíscas
const AZ := [Color8(30, 70, 190), Color8(90, 170, 255), Color8(214, 240, 255)]

var dono: Lutador
var boneco: Sprites.Boneco
var sombra: Lutador.Sombra
var acao := "idle"
var t := 0.0
var fase := ""              # "" normal; "vai", "pica", "volta" = Interrogatório
var t_fase := 0.0
var de := Vector2.ZERO
var ja_foi := false        # uma ida por Interrogatório
var faisca := 0.0          # tempo restante das faíscas no rival

func _ready() -> void:
	z_index = 8
	sombra = Lutador.Sombra.new(); add_child(sombra); sombra.definir(18, 0.25)
	boneco = Sprites.Boneco.new(FOLHA); add_child(boneco)
	boneco.tocar("idle")
	position = _casa()

## onde ele fica voando quando não está no especial
func _casa() -> Vector2:
	var x := clampf(dono.position.x - dono.olhando * ATRAS, -dono.limite_x - 6.0, dono.limite_x + 6.0)
	# ginga: flutua desenhando um 8 no ar, sem pressa
	return Vector2(x + 8.0 * sin(t * 1.25), dono.position.y + ALTURA + 5.0 * sin(t * 2.5))

## ponto do pescoço do rival, do lado de quem vem o bote
func _pescoco() -> Vector2:
	var op: Lutador = dono.oponente
	if op == null or not is_instance_valid(op): return _casa()
	# pica de cima, já do lado do rival, para não ficar escondido atrás da cabeça do Cássio
	return get_parent().to_local(op.posicao_osso("neck_01")) + Vector2(dono.olhando * 3.0, -12.0)

func _tocar(a: String, vel := 1.0) -> void:
	if acao == a: return
	acao = a; boneco.tocar(a, vel, true)

func _no_interrogatorio() -> bool:
	return dono.estado == "especial" and str(dono.esp.get("tipo", "")) == "cassio_inter"

func _fase(f: String) -> void:
	fase = f; t_fase = 0.0; de = position

func _physics_process(dt: float) -> void:
	if not is_instance_valid(dono): queue_free(); return
	t += dt; t_fase += dt
	boneco.avancar(dt)
	# a sombra fica no chão, menor quanto mais alto ele voa
	sombra.position = Vector2(0.0, dono.position.y - position.y)
	sombra.visible = fase != "pica"
	if _interrogatorio(dt): return
	var alvo := _casa()
	if position.distance_to(alvo) > 220.0: position = alvo     # round novo
	if dono.estado in APANHA:
		_tocar("susto", 1.6); position = position.move_toward(alvo + Vector2(0, 14), VEL * dt); return
	if acao == "susto": _tocar("volta", 1.2)
	if acao == "volta" and boneco.tocando(): return
	if dono.estado == "vitoria":
		_tocar("festeja"); position = position.move_toward(alvo + Vector2(0, -10), VEL * dt); return
	var d := alvo - position
	if absf(d.x) > (6.0 if acao == "anda" else 22.0):
		position = position.move_toward(alvo, VEL * dt)
		boneco.olhando = 1 if d.x > 0.0 else -1
		_tocar("anda", 1.4)
	else:
		position = position.lerp(alvo, 1.0 - exp(-5.0 * dt))
		_tocar("idle"); boneco.olhando = dono.olhando

## Interrogatório: mergulha até o pescoço do rival, dá a ferroada e volta para o ombro. Devolve true enquanto cuida disso.
func _interrogatorio(dt: float) -> bool:
	var no_esp := _no_interrogatorio()
	if not no_esp: ja_foi = false
	if faisca > 0.0: faisca -= dt
	queue_redraw()
	if fase == "" and no_esp and not ja_foi and dono.oponente != null:
		ja_foi = true; _fase("vai"); z_index = 30; boneco.olhando = dono.olhando; _tocar("salta", 1.8)
	if fase == "": return false
	match fase:
		"vai":
			var k := minf(1.0, t_fase / IDA)
			position = de.lerp(_pescoco(), k * k) + Vector2(0.0, -34.0 * sin(k * PI))   # arco por cima do Cássio
			if k >= 1.0:
				_fase("pica"); _tocar("ferroa", 1.6); faisca = FAISCA
				Som.tocar("golpes/ollo", 0.0, 0.08, position.x)
		"pica":
			position = _pescoco()
			if t_fase >= PICA: _fase("volta"); _tocar("anda", 1.8); boneco.olhando = -dono.olhando
		"volta":
			var k := minf(1.0, t_fase / VOLTA)
			position = de.lerp(_casa(), k * k * (3.0 - 2.0 * k)) + Vector2(0.0, -12.0 * sin(k * PI))
			if k >= 1.0: fase = ""; z_index = 8; boneco.olhando = dono.olhando; _tocar("idle")
	return true

## faíscas azuis em volta do rival enquanto ele treme da ferroada
func _draw() -> void:
	if faisca <= 0.0: return
	var op: Lutador = dono.oponente if is_instance_valid(dono) else null
	if op == null or not is_instance_valid(op): return
	var q := int(t * 20.0); var k := faisca / FAISCA
	var pico := to_local(op.posicao_osso("neck_01")); var c := pico + Vector2(0.0, 20.0)   # peito: logo abaixo do pescoço
	if k > 0.7:      # clarão no ponto da picada
		var r := 3.0 + 9.0 * (1.0 - k) / 0.3
		draw_circle(pico.round(), r + 2.0, Color(AZ[1], 0.45)); draw_circle(pico.round(), r * 0.6, AZ[2])
	for i in 9:      # raios em zigue-zague subindo pelo corpo do rival
		var a := TAU * (float(i) / 9.0 + float((q * 3 + i * 7) % 13) / 40.0)
		var p := c + Vector2(cos(a) * 12.0, sin(a) * 18.0)
		var cor: Color = AZ[1 + (i + q) % 2]; cor.a = clampf(k * 1.8, 0.0, 1.0)
		var dir := Vector2(cos(a + 1.6), sin(a + 1.6)); var pts := PackedVector2Array([p.round()])
		for j in 3: pts.append((pts[j] + dir.rotated(0.9 if j % 2 else -0.9) * 5.0).round())
		draw_polyline(pts, Color(AZ[0], cor.a * 0.8), 3.0); draw_polyline(pts, cor, 1.0)
