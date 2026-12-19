class_name Particulas
extends Node2D
## Partículas de luta em pixel (faíscas, lascas, brasas, poeira). Um nó só, desenhado com draw_rect:
## sem nós por partícula e com teto fixo, pra não pesar na GPU integrada nem no tempo de quadro.

const MAX := 240
const CHAO := 0.0
const PALETAS := {
	"quente": [Color8(255, 255, 255), Color8(255, 236, 140), Color8(252, 160, 40), Color8(226, 72, 34), Color8(130, 26, 40)],
	"frio": [Color8(255, 255, 255), Color8(200, 242, 255), Color8(120, 196, 248), Color8(64, 120, 214), Color8(36, 48, 130)],
	"ouro": [Color8(255, 255, 255), Color8(255, 240, 190), Color8(255, 208, 100), Color8(196, 120, 190), Color8(100, 52, 140)],
	"poeira": [Color8(214, 196, 170), Color8(176, 156, 132), Color8(132, 114, 104), Color8(92, 78, 84), Color8(60, 50, 64)],
}
# tipo: 0 faísca (risco com rastro), 1 lasca (quica no chão), 2 brasa (sobe piscando), 3 poeira (rola no chão)
var _p: Array = []   # cada uma: [pos, vel, vida, vida0, tipo, paleta, tam]
var _rnd := RandomNumberGenerator.new()

func _ready() -> void:
	z_index = 22
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST

static var desligado := OS.has_environment("SEM_FX2")   # só pra medir antes/depois

func _add(pos: Vector2, vel: Vector2, vida: float, tipo: int, pal: String, tam := 1) -> void:
	if desligado: return
	if _p.size() >= MAX: _p.pop_front()
	pico = maxi(pico, _p.size() + 1)
	_p.append([pos, vel, vida, vida, tipo, PALETAS[pal] if PALETAS.has(pal) else _extras.get(pal, PALETAS["quente"]), tam])

var _extras := {}
static var pico := 0   # --soak: maior número de partículas vivas ao mesmo tempo
## registra a paleta de um lutador (mesma rampa dos efeitos, do claro pro escuro) e devolve o nome dela
func paleta(cor: Color, luz: Color) -> String:
	var k := "c" + cor.to_html() + luz.to_html()
	if not _extras.has(k):
		var r: Array = FX.rampa(cor, luz)
		_extras[k] = [r[4], r[3], r[2], r[1], r[0].lerp(r[1], 0.5)]
	return k

## golpe que conectou: faíscas pro lado do golpe (dir = +1/-1) e lascas; forca 0..1
func impacto(pos: Vector2, dir: int, forca: float, pal := "quente") -> void:
	var n := int(lerpf(6.0, 16.0, forca))
	for i in n:
		var a := _rnd.randf_range(-0.9, 0.9) + (0.0 if dir > 0 else PI)
		var v := _rnd.randf_range(90.0, 230.0) * (0.8 + forca * 0.6)
		_add(pos, Vector2(cos(a), sin(a) - 0.35) * v, _rnd.randf_range(0.16, 0.34), 0, pal)
	for i in int(lerpf(2.0, 7.0, forca)):
		_add(pos, Vector2(float(dir) * _rnd.randf_range(-30.0, 130.0), _rnd.randf_range(-170.0, -60.0)),
			_rnd.randf_range(0.45, 0.75), 1, pal, 2 if forca > 0.5 else 1)

## defesa: faíscas frias pra trás e poeira nos pés de quem defendeu
func defesa(pos: Vector2, pe: Vector2, dir: int) -> void:
	for i in 7:
		var a := _rnd.randf_range(-1.2, 1.2) + (PI if dir > 0 else 0.0)
		_add(pos, Vector2(cos(a), sin(a) - 0.2) * _rnd.randf_range(80.0, 170.0), _rnd.randf_range(0.12, 0.24), 0, "frio")
	poeira(pe, 4, dir)

## poeira rolando no chão (dir 0 = pros dois lados)
func poeira(pe: Vector2, n: int, dir := 0) -> void:
	for i in n:
		var lado := float(dir) if dir != 0 else (1.0 if i % 2 == 0 else -1.0)
		_add(Vector2(pe.x + _rnd.randf_range(-6, 6), CHAO - _rnd.randf_range(0, 3)),
			Vector2(lado * _rnd.randf_range(30.0, 90.0), _rnd.randf_range(-22.0, -6.0)), _rnd.randf_range(0.35, 0.6), 3, "poeira", 2)

## queda pesada: poeira + pedrinhas do chão
func queda(pe: Vector2) -> void:
	poeira(pe, 10)
	for i in 5:
		_add(Vector2(pe.x + _rnd.randf_range(-10, 10), CHAO - 1), Vector2(_rnd.randf_range(-80, 80), _rnd.randf_range(-150, -70)),
			_rnd.randf_range(0.5, 0.8), 1, "poeira", 2)

## brasas subindo (nocaute, início de especial)
func brasas(pos: Vector2, n: int, pal := "ouro", raio := 14.0) -> void:
	for i in n:
		var a := _rnd.randf() * TAU
		_add(pos + Vector2(cos(a), sin(a)) * _rnd.randf_range(0.0, raio), Vector2(_rnd.randf_range(-25, 25), _rnd.randf_range(-70, -25)),
			_rnd.randf_range(0.5, 1.0), 2, pal)

## nocaute: estouro grande pra todos os lados + brasas
func estouro(pos: Vector2, pal := "ouro") -> void:
	for i in 26:
		var a := float(i) / 26.0 * TAU + _rnd.randf_range(-0.1, 0.1)
		_add(pos, Vector2(cos(a), sin(a)) * _rnd.randf_range(150.0, 280.0), _rnd.randf_range(0.25, 0.5), 0, pal)
	brasas(pos, 14, pal, 20.0)

func limpar() -> void:
	_p.clear(); queue_redraw()

func _process(dt: float) -> void:
	if _p.is_empty(): return
	var i := _p.size() - 1
	while i >= 0:
		var q: Array = _p[i]
		q[2] -= dt
		if q[2] <= 0.0:
			_p.remove_at(i); i -= 1; continue
		var v: Vector2 = q[1]
		match q[4]:
			0: v.y += 420.0 * dt; v *= 1.0 - 3.0 * dt
			1:
				v.y += 620.0 * dt
				var pos: Vector2 = q[0]
				if pos.y + v.y * dt > CHAO and v.y > 0.0:   # quica uma vez e perde força
					v = Vector2(v.x * 0.5, -v.y * 0.3)
			2: v.x += sin(q[2] * 13.0 + float(i)) * 40.0 * dt; v *= 1.0 - 1.2 * dt
			3: v *= 1.0 - 4.0 * dt
		q[1] = v
		q[0] = (q[0] as Vector2) + v * dt
		i -= 1
	queue_redraw()

func _draw() -> void:
	for q in _p:
		var pos: Vector2 = (q[0] as Vector2).round()
		var k := 1.0 - float(q[2]) / float(q[3])   # 0 no começo, 1 no fim
		var pal: Array = q[5]
		var c: Color = pal[mini(4, int(k * 4.6))]
		match int(q[4]):
			0:   # risco: cabeça clara + rastro de 2..4 px na direção oposta ao movimento
				var v: Vector2 = q[1]
				var cauda := (-v.normalized() * clampf(v.length() / 50.0, 1.0, 4.0)).round()
				draw_line(pos, pos + cauda, pal[mini(4, 1 + int(k * 3.5))], 1.0)
				draw_rect(Rect2(pos, Vector2.ONE), c)
			1:
				var t := float(q[6])
				draw_rect(Rect2(pos - Vector2(0, t - 1), Vector2(t, t)), pal[mini(4, 2 + int(k * 2.5))])
				draw_rect(Rect2(pos - Vector2(0, t - 1), Vector2.ONE), pal[mini(4, 1 + int(k * 2.5))])
			2:   # brasa pisca
				if int(q[2] * 20.0) % 3 != 0: draw_rect(Rect2(pos, Vector2.ONE), c)
			3:
				var t2 := 2 if k < 0.6 else 1
				draw_rect(Rect2(pos, Vector2(t2, t2 - (1 if k > 0.3 else 0) + 1)), pal[mini(4, 1 + int(k * 3.5))])
