class_name CeuPalco
extends Node2D
## Céu do Jardim dos Astrolábios (chave opcional "ceu_gira" no layout.json): estrelas que giram devagar em volta de uma só, a que não sai
## do lugar. Golpe forte dá corda: o céu salta, cada estrela risca um arco e, quando para, uma constelação acende por um instante.
## É só enfeite. Uma linha por estrela e só redesenha quando alguma andou um pixel.

const CORES := [Color8(104, 140, 190), Color8(168, 200, 222), Color8(255, 244, 206), Color8(255, 214, 150)]
const LINHA := Color8(120, 168, 206)
const FREIO := 2.4                 # quanto o giro perde por segundo
const CALMO := 0.006               # rad/s com o céu quieto
const ACENDE := 2.2                # segundos que a constelação fica acesa

var _est: Array = []               # [raio, ângulo, cor, tamanho, fase do brilho]
var _figuras: Array = []           # listas de índices de _est, na ordem em que a linha passa
var _ang := 0.0
var _vel := 0.0
var _riscado := 0.0                # comprimento do rastro, em radianos
var _acesa := -1
var _luz := 0.0
var _piso := 0.0
var _t := 0.0
var _pintado := INF
var _rnd := RandomNumberGenerator.new()

func preparar(cfg: Dictionary) -> void:
	_rnd.seed = 26; _piso = float(cfg["piso"]) - float(cfg["centro"][1]); var raio := float(cfg["raio"])
	_est.append([0.0, 0.0, 2, 2, 0.0])                       # a do meio
	for i in int(cfg["qtd"]):
		var c := 0 if _rnd.randf() < 0.45 else (1 if _rnd.randf() < 0.6 else (2 if _rnd.randf() < 0.75 else 3))
		_est.append([9.0 + (raio - 9.0) * sqrt(_rnd.randf()), _rnd.randf() * TAU, c, 2 if _rnd.randf() < 0.07 else 1, _rnd.randf() * TAU])
	for i in 9:                                              # constelações: um passeio curto, cada estrela perto da anterior
		var r := _rnd.randf_range(34.0, 170.0); var a := TAU * i / 9.0 + _rnd.randf() * 0.4; var p := Vector2.from_angle(a) * r; var d := _rnd.randf() * TAU; var f: Array = []
		for k in _rnd.randi_range(4, 6):
			f.append(_est.size()); _est.append([p.length(), p.angle(), 2, 2 if k % 2 == 0 else 1, _rnd.randf() * TAU])
			d += _rnd.randf_range(-1.1, 1.1); p += Vector2.from_angle(d) * _rnd.randf_range(13.0, 24.0)
		_figuras.append(f)

func girar(k: float) -> void:
	_vel = maxf(_vel, 0.35 + 0.55 * k); _luz = 0.0; _acesa = -1

func atualizar(dt: float) -> void:
	_t += dt
	var correndo := _vel > 0.0
	if correndo:
		_vel = maxf(0.0, _vel - _vel * FREIO * dt - 0.02 * dt)
		if _vel < 0.03: _vel = 0.0; _acender()
	_ang = fposmod(_ang + (CALMO + _vel) * dt, TAU)
	_riscado = maxf(_vel * 0.34, _riscado - dt * 0.35) if correndo or _riscado > 0.0 else 0.0
	_luz = maxf(0.0, _luz - dt / ACENDE)
	if _riscado > 0.0 or _luz > 0.0 or absf(_ang - _pintado) > 0.004 or int(_t * 3.0) != int((_t - dt) * 3.0): _pintado = _ang; queue_redraw()

func _onde(i: int) -> Vector2: return Vector2.from_angle(float(_est[i][1]) + _ang) * float(_est[i][0])

## a figura que ficou mais inteira na tela, longe do placar
func _acender() -> void:
	var melhor := -1.0
	for n in _figuras.size():
		var s := 0.0
		for i in _figuras[n]:
			var p := _onde(i)
			if p.y > 18.0 and p.y < _piso and absf(p.x) < 200.0: s += 1.0
		s /= float(_figuras[n].size())
		if s > melhor: melhor = s; _acesa = n
	_luz = 1.0

func _draw() -> void:
	for i in _est.size():
		var e: Array = _est[i]; var p := _onde(i)
		if absf(p.x) > 300.0 or p.y < -70.0 or p.y > _piso: continue
		var cor: Color = CORES[int(e[2])]
		if _riscado > 0.02 and float(e[0]) > 8.0:
			var n := clampi(int(_riscado * float(e[0]) / 5.0), 1, 10); var L := PackedVector2Array()
			for k in n + 1: L.append(Vector2.from_angle(float(e[1]) + _ang - _riscado * k / float(n)) * float(e[0]))
			draw_polyline(L, Color(cor, 0.55), 1.0)
		var apaga := _riscado <= 0.0 and int(e[2]) < 2 and sin(_t * 2.0 + float(e[4])) > 0.86
		if not apaga: draw_rect(Rect2(p.round(), Vector2.ONE * float(e[3])), cor)
	if _acesa >= 0 and _luz > 0.0:
		var k := roundf(minf(1.0, _luz * 2.0) * 4.0) / 4.0; var f: Array = _figuras[_acesa]
		for j in f.size():
			var p := _onde(f[j]).round()
			if p.y > _piso: continue
			if j > 0: draw_line(_onde(f[j - 1]).round(), p, Color(LINHA, 0.8 * k), 1.0)
			draw_rect(Rect2(p - Vector2.ONE, Vector2(3, 3)), Color(CORES[2], k)); draw_rect(Rect2(p + Vector2(-3, 0), Vector2(7, 1)), Color(CORES[2], 0.6 * k)); draw_rect(Rect2(p + Vector2(0, -3), Vector2(1, 7)), Color(CORES[2], 0.6 * k))
