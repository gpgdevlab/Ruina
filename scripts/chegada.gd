class_name Chegada
extends Node2D
## Abertura dos palcos que têm "chegada" no layout.json (O Feixe Caído): a câmera desce do espaço, através das
## nuvens de poeira, seguindo uma luz que cai do céu; a luz bate na planície, vira a coluna, o chão treme e os
## lutadores aparecem no clarão. Dura ~3 s e qualquer golpe ou Start/Esc pula.
## main.gd cria este nó como filho do cenário (z relativo às camadas) e espera fim_chegada().

const T_IMPACTO := 2.05
const T_FIM := 3.05
const SUBIDA := 340.0            # quanto a câmera começa acima da posição da luta
const COR := [Color8(255, 251, 232), Color8(255, 231, 160), Color8(255, 190, 88), Color8(236, 138, 44), Color8(200, 90, 28), Color8(154, 58, 20)]
const BOTOES := ["p1_jab", "p1_direto", "p1_chute", "p1_chute_alto", "p2_jab", "p2_direto", "p2_chute", "p2_chute_alto", "pausa", "ui_accept"]

var main: Node
var cen: Node2D
var dados := {}
var t := 0.0
var _bateu := false
var _acabou := false
var _rnd := RandomNumberGenerator.new()
var _faiscas: Array = []     # [x, y, vx, vy, vida] na tela
var _poeira: Array = []      # [x, y, vx, vy, vida] na tela (frente de onda no chão)
var _flash: ColorRect
var _camada_flash: CanvasLayer
var _chao: Node2D            # onda de choque que corre pelo chão (desenhada acima do chão, abaixo dos lutadores)
var _pular_teste := 0.0

func iniciar(main_: Node, cen_: Node2D) -> void:
	main = main_; cen = cen_
	dados = cen.dados_chegada()
	_rnd.seed = 1912
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--chegada-pular="): _pular_teste = float(a.split("=")[1])
	z_index = -70
	process_priority = 50                       # antes do cenário (100): ele lê a câmera que este nó põe
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_chao = Node2D.new(); _chao.z_index = -35 - z_index; _chao.z_as_relative = true
	_chao.draw.connect(_desenhar_chao); add_child(_chao)
	_camada_flash = CanvasLayer.new(); _camada_flash.layer = 6; add_child(_camada_flash)
	_flash = ColorRect.new(); _flash.size = Vector2(480, 270); _flash.color = Color(1.0, 0.96, 0.86, 0.0)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE; _camada_flash.add_child(_flash)
	cen.esconder_chegada(true)
	for p in [main.p1, main.p2]: p.visible = false
	_hud_visivel(false)
	_por_camera()
	Som.tocar("golpes/chegada_queda", -2.0, 0.0)

func _hud_visivel(v: bool) -> void:
	var no: Node = main.painel
	while no and not (no is CanvasLayer): no = no.get_parent()
	if no is CanvasLayer: (no as CanvasLayer).visible = v

## deslocamento da câmera: desce rápido do espaço e freia chegando no chão (sem passar do ponto)
func _desloc() -> float:
	var k := clampf(t / (T_IMPACTO - 0.1), 0.0, 1.0)
	var e := k * k * k * (k * (k * 6.0 - 15.0) + 10.0)   # parado no espaço, desce rápido, freia no chão
	return -SUBIDA * (1.0 - e)

func _tremor() -> Vector2:
	var dt := t - T_IMPACTO
	if dt < 0.0 or dt > 0.55: return Vector2.ZERO
	var f := int(ceil(4.0 * (1.0 - dt / 0.55)))
	return Vector2(_rnd.randi_range(-f, f), _rnd.randi_range(-f, f))

func _por_camera() -> void:
	main.camera.position = Vector2(0, roundf(main.CAM_Y + _desloc()))
	main.camera.offset = _tremor()

func _process(dt: float) -> void:
	if _acabou: return
	t += dt
	if _pular_teste > 0.0 and t >= _pular_teste: _pular(); return   # teste: -- --chegada-pular=1.0
	if t > 0.25:
		for b in BOTOES:
			if InputMap.has_action(b) and Input.is_action_just_pressed(b):
				_pular(); return
	if not _bateu and t >= T_IMPACTO: _impacto()
	_por_camera()
	_atualizar_particulas(dt)
	if _bateu:
		var s := t - T_IMPACTO   # clarão em degraus (sem degradê liso: combina com o pixel)
		_flash.color.a = 1.0 if s < 0.07 else (0.72 if s < 0.13 else (0.46 if s < 0.21 else (0.26 if s < 0.31 else (0.12 if s < 0.43 else 0.0))))
	if t >= T_FIM: _terminar()
	queue_redraw(); _chao.queue_redraw()

func _impacto() -> void:
	_bateu = true
	cen.esconder_chegada(false)
	cen.pulso_extra = 0.7
	if cen.has_method("pulsar_runas"): cen.pulsar_runas(1.7)
	cen.agitar_vida(1.6)
	for p in [main.p1, main.p2]: p.visible = true
	Som.tocar("golpes/chegada_impacto", 0.0, 0.0)
	var c := _ponto_impacto()
	for i in 46:   # faíscas espirrando do impacto
		var a := _rnd.randf_range(PI * 1.05, PI * 1.95)
		var v := _rnd.randf_range(40, 190)
		_faiscas.append([c.x, c.y - 2, cos(a) * v * 1.4, sin(a) * v, _rnd.randf_range(0.5, 1.2)])

func _pular() -> void:
	t = T_FIM
	if not _bateu:
		_bateu = true
		cen.esconder_chegada(false)
		for p in [main.p1, main.p2]: p.visible = true
	_terminar()

func _terminar() -> void:
	if _acabou: return
	_acabou = true
	main.camera.offset = Vector2.ZERO
	_hud_visivel(true)
	main.fim_chegada()
	queue_free()

# ---------------------------------------------------------------- posições (tela 480x270)
func _ponto_impacto() -> Vector2:
	return cen.ponto_na_tela(Vector2(float(dados.get("x", 0)), float(dados.get("y", -94))), float(dados.get("f", 0.3)), float(dados.get("fy", 0.85)))

## a luz que cai: sai do alto e acelera até o ponto do impacto (que sobe na tela junto com a câmera)
func _cometa() -> Vector2:
	var alvo := _ponto_impacto()
	var k := clampf((t - 0.12) / (T_IMPACTO - 0.12), 0.0, 1.0)
	# entra pelo alto e fica no terço de cima enquanto a câmera desce atrás dela; no fim mergulha no chão
	var y := lerpf(-10.0, 70.0, minf(k / 0.35, 1.0)) if k < 0.7 else lerpf(70.0, alvo.y - 6.0, pow((k - 0.7) / 0.3, 1.6))
	return Vector2(alvo.x, minf(y, alvo.y - 6.0))

func _origem() -> Vector2:
	return cen._centro() - Vector2(240, 135)

func _atualizar_particulas(dt: float) -> void:
	if not _bateu and t > 0.12:   # o rastro solta faíscas
		var c := _cometa()
		for i in 2:
			_faiscas.append([c.x + _rnd.randf_range(-2, 2), c.y - _rnd.randf_range(4, 16), _rnd.randf_range(-24, 24), _rnd.randf_range(-40, 10), _rnd.randf_range(0.25, 0.5)])
	var i := _faiscas.size() - 1
	while i >= 0:
		var f: Array = _faiscas[i]
		f[3] += 210.0 * dt; f[0] += f[2] * dt; f[1] += f[3] * dt; f[4] -= dt
		if f[4] <= 0.0: _faiscas.remove_at(i)
		i -= 1
	if _bateu and t - T_IMPACTO < 0.6:   # poeira levantada pela frente da onda no chão
		var raio := _raio_chao()
		for k in 3:
			var a := _rnd.randf_range(0.05, PI - 0.05)
			var p := _ponto_impacto()
			var hz := Vector2(p.x, _horizonte())
			_poeira.append([hz.x + cos(a) * raio * 1.6, hz.y + sin(a) * raio, _rnd.randf_range(-6, 6), _rnd.randf_range(-22, -8), _rnd.randf_range(0.3, 0.6)])
	i = _poeira.size() - 1
	while i >= 0:
		var q: Array = _poeira[i]
		q[0] += q[2] * dt; q[1] += q[3] * dt; q[3] += 30.0 * dt; q[4] -= dt
		if q[4] <= 0.0: _poeira.remove_at(i)
		i -= 1

func _horizonte() -> float:   # linha da tela onde o chão encontra a planície
	return -76.0 - (cen._centro().y - 135.0)

func _raio_chao() -> float:
	var s := clampf((t - T_IMPACTO) / 0.6, 0.0, 1.0)
	return 150.0 * (1.0 - pow(1.0 - s, 2.0))

# ---------------------------------------------------------------- desenho
func _px(p: Vector2, c: Color, tam := 1) -> void:
	draw_rect(Rect2((_origem() + p).round(), Vector2(tam, tam)), c)

func _draw() -> void:
	var o := _origem()
	if not _bateu and t > 0.12:
		var c := _cometa()
		var k := clampf((t - 0.12) / (T_IMPACTO - 0.12), 0.0, 1.0)
		var rastro := 30.0 + 120.0 * k
		for j in int(rastro):   # rastro: fio claro no meio, borda alaranjada pontilhada que afina
			var u := float(j) / rastro
			var y := c.y - j
			var larg := int(round(lerpf(3.0, 0.0, u)))
			var ci := clampi(int(u * 4.0), 0, 3)
			draw_rect(Rect2((o + Vector2(c.x, y)).round(), Vector2(1, 1)), COR[ci])
			if larg >= 1 and u < 0.45 and (j % 2 == 0 or u < 0.15):
				for s in [-1, 1]: draw_rect(Rect2((o + Vector2(c.x + s * larg, y)).round(), Vector2(1, 1)), COR[mini(ci + 2, 5)])
		# cabeça: núcleo branco, coroa dourada pontilhada que pisca
		var r := 3.5 + 2.0 * k
		for yy in range(-int(r) - 3, int(r) + 4):
			for xx in range(-int(r) - 3, int(r) + 4):
				var d := Vector2(xx, yy * 0.85).length()
				if d < r * 0.55: _px(c + Vector2(xx, yy), COR[0])
				elif d < r: _px(c + Vector2(xx, yy), COR[1])
				elif d < r + 3.0 and (xx + yy + int(t * 30.0)) % 2 == 0: _px(c + Vector2(xx, yy), COR[3])
		# cruz de brilho
		for s in range(int(r) + 2, int(r) + 7):
			_px(c + Vector2(s, 0), COR[2]); _px(c + Vector2(-s, 0), COR[2])
	if _bateu:   # anel de choque na planície, atrás dos penhascos
		var s := t - T_IMPACTO
		if s < 0.75:
			var p := _ponto_impacto()
			var rx := 300.0 * (1.0 - pow(1.0 - s / 0.75, 2.2))
			var ry := rx * 0.09 + 2.0
			var ci := clampi(int(s / 0.75 * 5.0), 0, 5)
			_elipse(p + Vector2(0, -1), rx, ry, COR[ci], 0.0, PI * 2.0, 1)
			_elipse(p + Vector2(0, -1), rx * 0.82, ry * 0.82, COR[mini(ci + 1, 5)], 0.0, PI * 2.0, 2)
			if s < 0.35:   # coluna de clarão cobrindo a tela inteira no instante do toque
				var w := int(lerpf(30.0, 3.0, s / 0.35))
				draw_rect(Rect2((o + Vector2(p.x - w / 2.0, 0)).round(), Vector2(w, p.y + 4)), COR[1] if s < 0.18 else COR[2])
	for f in _faiscas:
		_px(Vector2(f[0], f[1]), COR[0] if f[4] > 0.6 else (COR[2] if f[4] > 0.3 else COR[4]))

## onda de choque que corre pelo chão em direção à câmera (metade de baixo de uma elipse achatada)
func _desenhar_chao() -> void:
	if not _bateu: return
	var s := t - T_IMPACTO
	var o := _origem()
	if s < 0.6:
		var p := _ponto_impacto()
		var c := Vector2(p.x, _horizonte())
		var raio := _raio_chao()
		var ci := clampi(int(s / 0.6 * 4.0), 0, 4) + 1
		var n := int(raio * 5.0) + 12
		for i in n:
			var a := PI * float(i) / float(n)
			var q := c + Vector2(cos(a) * raio * 1.6, sin(a) * raio)
			if q.y < c.y + 1.0: continue
			_chao.draw_rect(Rect2((o + q).round(), Vector2(2, 1)), COR[ci])
			if i % 3 == 0: _chao.draw_rect(Rect2((o + q + Vector2(0, -2)).round(), Vector2(1, 1)), COR[mini(ci + 1, 5)])
	for q in _poeira:
		_chao.draw_rect(Rect2((o + Vector2(q[0], q[1])).round(), Vector2(1, 1)), COR[3] if q[4] > 0.3 else COR[5])

func _elipse(c: Vector2, rx: float, ry: float, cor: Color, a0: float, a1: float, passo: int) -> void:
	var o := _origem()
	var n := int(maxf(rx, 4.0) * 3.0)
	for i in range(0, n, passo):
		var a := lerpf(a0, a1, float(i) / float(n))
		draw_rect(Rect2((o + c + Vector2(cos(a) * rx, sin(a) * ry)).round(), Vector2(1, 1)), cor)
