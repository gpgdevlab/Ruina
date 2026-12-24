class_name MarePalco
extends Node2D
## Ondas que sobem pela areia do palco (chave opcional "mare" no layout.json). De tempos em tempos uma onda mais forte passa pelos pés
## dos lutadores e recua, deixando a areia molhada. É só enfeite: não empurra ninguém nem muda golpe.
## Água do chão: shaders/mare.gdshader. Em volta dos pés: anel de espuma atrás e uma lâmina baixa na frente, mais gotas ao se mexer.

signal onda(forca: float)          # a onda começou a subir (0.5 = curta, 1.0 = chega na luta): o jogo toca o som

const TOPO := -92.0                # de onde a água é desenhada (o chão começa em -76; antes dele é a duna)
const FORA := -92.0                # atrás da beira do chão: nada aparece
const AGUA := Color(0.55, 0.80, 0.76, 0.5)
const ESPUMA := Color(0.97, 1.0, 0.98, 0.95)

var pes: Array = []                # quem está em cena (Node2D com position no chão em y = 0)
var frente := FORA
var _tinta: ShaderMaterial
var _chao: Node2D
var _na_frente: Node2D
var _cfg := {}
var _fase := 0                     # 0 espera, 1 sobe, 2 para, 3 recua
var _tf := 0.0
var _alvo := FORA
var _espera := 3.0
var _ate_forte := 1                # quantas curtas antes da próxima que chega na luta
var _molhado := FORA
var _seca := 1.0
var _t := 0.0
var _gotas: Array = []             # [x, y, vx, vy]
var _ant := {}                     # posição de cada um no quadro anterior
var _rnd := RandomNumberGenerator.new()

func preparar(cfg: Dictionary, z: int) -> void:
	_cfg = cfg; _rnd.randomize(); _espera = float(cfg.get("primeira", 3.0))
	_chao = Node2D.new(); _chao.z_index = z; add_child(_chao)
	_tinta = ShaderMaterial.new(); _tinta.shader = preload("res://shaders/mare.gdshader"); _chao.material = _tinta
	_chao.draw.connect(func(): _chao.draw_rect(Rect2(0, 0, 488, 134), Color.WHITE))
	_na_frente = Node2D.new(); _na_frente.z_index = 13; add_child(_na_frente); _na_frente.draw.connect(_desenha_frente)
	z_index = 0

func atualizar(dt: float, centro_x: float) -> void:
	_t += dt; _tf += dt
	match _fase:
		0:
			if _tf >= _espera:
				var forte := _ate_forte <= 0
				_ate_forte = _rnd.randi_range(1, 2) if forte else _ate_forte - 1
				var faixa: Array = _cfg.get("forte", [8, 20]) if forte else _cfg.get("curta", [-52, -34])
				_alvo = _rnd.randf_range(float(faixa[0]), float(faixa[1]))
				_vai(1); onda.emit(1.0 if forte else 0.5)
		1:
			var d := lerpf(1.5, 2.6, inverse_lerp(-60.0, 20.0, _alvo)); var k := clampf(_tf / d, 0.0, 1.0)
			frente = lerpf(FORA, _alvo, 1.0 - pow(1.0 - k, 2.2))
			if frente > _molhado or _seca > 0.4: _molhado = frente
			_seca = 0.0
			if k >= 1.0: _vai(2)
		2:
			frente = _alvo + sin(_tf * 5.0) * 0.8
			if _tf > 0.45: _alvo = frente; _molhado = maxf(_molhado, frente); _vai(3)
		3:
			var k := clampf(_tf / lerpf(2.4, 4.0, inverse_lerp(-60.0, 20.0, _alvo)), 0.0, 1.0)
			frente = lerpf(_alvo, FORA, k * k * (3.0 - 2.0 * k))
			if k >= 1.0: _espera = _rnd.randf_range(2.0, 4.5); _vai(0)
	if _fase == 0 or _fase == 3: _seca = minf(1.0, _seca + dt / 9.0)
	var ox := roundf(centro_x) - 244.0
	if _chao.position.x != ox or _chao.position.y != TOPO: _chao.position = Vector2(ox, TOPO)
	_chao.visible = frente > -84.0 or _seca < 1.0
	if _chao.visible:
		var passo := floorf(_t * 12.0) / 12.0       # 12 quadros por segundo, como o resto do palco
		_tinta.set_shader_parameter("origem_x", ox); _tinta.set_shader_parameter("off_x", centro_x)
		_tinta.set_shader_parameter("frente", roundf(frente)); _tinta.set_shader_parameter("molhado", roundf(_molhado))
		_tinta.set_shader_parameter("seca", _seca); _tinta.set_shader_parameter("volta", 1.0 if _fase == 3 else 0.0); _tinta.set_shader_parameter("t", passo)
	_molha_pes(dt)

func _vai(f: int) -> void:
	_fase = f; _tf = 0.0

## quem está com o pé n'água solta gotas ao andar, cair ou pousar
func _molha_pes(dt: float) -> void:
	var tinha := not _gotas.is_empty()
	for q in _gotas:
		q[0] += q[2] * dt; q[1] += q[3] * dt; q[3] += 420.0 * dt
	_gotas = _gotas.filter(func(q): return q[1] < 3.0)
	for l in pes:
		if not is_instance_valid(l): continue
		var p: Vector2 = l.position; var a: Vector2 = _ant.get(l, p); _ant[l] = p
		if not na_agua(p) or dt <= 0.0 or Particulas.desligado: continue
		var vx := (p.x - a.x) / dt
		if a.y < -4.0:                               # pousou: coroa de gotas
			for i in 12: _gotas.append([p.x + _rnd.randf_range(-16, 16), -1.0, _rnd.randf_range(-70, 70), _rnd.randf_range(-130, -60)])
		elif absf(vx) > 25.0 and _gotas.size() < 60 and _rnd.randf() < dt * 26.0:
			_gotas.append([p.x + _rnd.randf_range(-15, 15), -1.0, vx * 0.35 + _rnd.randf_range(-24, 24), _rnd.randf_range(-95, -40)])
	if tinha or frente > -6.0 or _na_frente.visible:
		_na_frente.visible = not _gotas.is_empty() or frente > 0.0
		_na_frente.queue_redraw()

func na_agua(p: Vector2) -> bool: return frente > 1.0 and p.y > -4.0

func _desenha_frente() -> void:
	for l in pes:
		if not is_instance_valid(l) or not na_agua(l.position): continue
		var cx := roundf(l.position.x); var lar := 27.0; var fundo := clampf(frente / 5.0, 1.0, 3.0)
		for i in range(-int(lar), int(lar) + 1):     # lâmina baixa por cima do pé, com a beira de espuma mexendo
			var s := sqrt(maxf(0.0, 1.0 - pow(i / lar, 2.0))); var o := sin(i * 0.5 + _t * 7.0) * 0.6
			var y1 := roundf(1.0 + 3.0 * s); var y0 := roundf(y1 - (fundo + 0.6) * s + o * 0.5)
			if y1 <= y0: continue
			_na_frente.draw_rect(Rect2(cx + i, y0, 1, y1 - y0), AGUA)
			if posmod(i + int(_t * 9.0), 7) < 4: _na_frente.draw_rect(Rect2(cx + i, y0 - 1.0, 1, 1), ESPUMA)
			if posmod(i * 3 + int(_t * 6.0), 11) < 4: _na_frente.draw_rect(Rect2(cx + i, y1, 1, 1), Color(ESPUMA, 0.6))
	for q in _gotas: _na_frente.draw_rect(Rect2(roundf(q[0]), roundf(q[1]), 1, 1 if q[3] < 40.0 else 2), ESPUMA)
