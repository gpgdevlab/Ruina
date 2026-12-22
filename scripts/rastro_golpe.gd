class_name RastroGolpe extends Node2D
## Rastro do golpe forte: a faixa que a mão, o pé ou a arma varreu nos últimos quadros, sumindo. Só visual.
## Fica no mesmo pai do lutador (coordenadas do mundo), logo atrás dele.

const DURA := 0.11
var dono: Lutador
var cor := Color.WHITE
var _pts := []     # [[base, ponta, idade], ...]

func _physics_process(dt: float) -> void:
	if not is_instance_valid(dono): queue_free(); return
	if dono.congelado > 0.0: return      # no congelamento do impacto o rastro para junto
	for p in _pts: p[2] += dt
	while not _pts.is_empty() and _pts[0][2] > DURA: _pts.pop_front()
	var g := dono.golpe
	if not g.is_empty() and g.has("ativo") and g.get("forca", "") == "forte" and dono.estado in ["golpe", "pulo"]:
		var t := dono.boneco.t
		if t >= float(g["ativo"][0]) - 0.13 and t <= float(g["ativo"][1]) + 0.02:
			var s := dono._segmento_golpe()
			_pts.append([to_local(s[0]), to_local(s[1]), 0.0])
	visible = not _pts.is_empty() and dono.boneco.visible
	if visible: queue_redraw()

func _draw() -> void:
	for i in range(1, _pts.size()):
		var a: Array = _pts[i - 1]; var b: Array = _pts[i]
		var k := 1.0 - float(b[2]) / DURA
		if k <= 0.0 or (a[1] as Vector2).distance_to(b[1]) < 1.5: continue
		var a0: Vector2 = (a[0] as Vector2).lerp(a[1], 0.45); var b0: Vector2 = (b[0] as Vector2).lerp(b[1], 0.45)
		_quad(a0, a[1], b[1], b0, Color(cor, 0.30 * k))
		_quad((a[0] as Vector2).lerp(a[1], 0.82), a[1], b[1], (b[0] as Vector2).lerp(b[1], 0.82), Color(cor.lightened(0.55), 0.55 * k))

## dois triângulos (a faixa pode se cruzar; um polígono só daria erro de triangulação)
func _quad(p: Vector2, q: Vector2, r: Vector2, s: Vector2, c: Color) -> void:
	for tri in [[p, q, r], [p, r, s]]:
		if absf((tri[1] - tri[0]).cross(tri[2] - tri[0])) > 0.5:
			draw_primitive(PackedVector2Array(tri), PackedColorArray([c, c, c]), PackedVector2Array())
