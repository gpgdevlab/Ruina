extends Node2D
## Abertura dos palcos com "chegada": {"tipo": "salto", ...} no layout.json (O Cânion da Frota): o céu começa vazio e
## as naves da frota chegam uma a uma de um salto — um risco de luz muito esticado no sentido do movimento aparece e
## se encolhe até virar a nave, com um clarão branco-azulado em degraus de pixel no ponto de chegada, um tremor e um
## estrondo grave. Depois as naves ficam ali pairando a luta toda. A câmera começa olhando um pouco para o céu e desce
## até a luta. Dura ~3 s; qualquer golpe ou Start/Esc pula. main.gd cria este nó como filho do cenário (no lugar de
## chegada.gd quando o tipo é "salto") e espera fim_chegada().
## Cada nave em "naves": {tex: [PNGs que ela esconde/mostra], nariz: [x, y] na camada, comp, alt, f, fy, z, t, forca}

const T_FIM := 3.1
const SUBIDA := 46.0             # quanto a câmera começa acima da posição da luta
const T_DESCE := 2.2             # quando a câmera começa a descer
const DUR_RISCO := 0.22          # o risco esticado leva isso pra encolher até a nave
const DUR_CLARAO := 0.5
const ESTICA := 640.0            # comprimento extra do risco no começo (sai da tela pela direita)
const COR := [Color8(255, 255, 255), Color8(218, 248, 255), Color8(150, 222, 244), Color8(88, 170, 222), Color8(50, 104, 182), Color8(28, 56, 120)]
const BOTOES := ["p1_jab", "p1_direto", "p1_chute", "p1_chute_alto", "p2_jab", "p2_direto", "p2_chute", "p2_chute_alto", "pausa", "ui_accept"]

var main: Node
var cen: Node2D
var dados := {}
var t := 0.0
var _acabou := false
var _naves: Array = []       # {d, estado (0 esperando, 1 risco, 2 chegou), no}
var _rnd := RandomNumberGenerator.new()
var _rastros: Array = []     # [x, y, comprimento, vida, vida0] linhas que ficam pra trás da nave (tela)
var _faiscas: Array = []     # [x, y, vx, vy, vida] (tela)
var _flash: ColorRect
var _camada_flash: CanvasLayer
var _tremor := 0.0           # força do tremor (cai sozinha)
var _pular_teste := 0.0

func iniciar(main_: Node, cen_: Node2D) -> void:
	main = main_; cen = cen_
	dados = cen.dados_chegada()
	_rnd.seed = 2012
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--chegada-pular="): _pular_teste = float(a.split("=")[1])
	z_index = 0
	process_priority = 50                       # antes do cenário (100): ele lê a câmera que este nó põe
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	for nd in dados.get("naves", []):            # um nó de desenho por nave, logo acima da camada dela (z relativo ao cenário)
		var no := Node2D.new(); no.z_index = int(nd.get("z", -90)) + 1; no.z_as_relative = true
		no.draw.connect(_desenhar_nave.bind(_naves.size())); add_child(no)
		var linhas := []   # riscos paralelos (o casco esticado): [dy relativo à altura, quanto do esticão, cor]
		for k in int(4 + float(nd.get("alt", 10)) / 5.0):
			linhas.append([_rnd.randf_range(-0.5, 0.5), _rnd.randf_range(0.35, 1.0), _rnd.randi_range(1, 3)])
		_naves.append({"d": nd, "estado": 0, "no": no, "linhas": linhas})
	_camada_flash = CanvasLayer.new(); _camada_flash.layer = 6; add_child(_camada_flash)
	_flash = ColorRect.new(); _flash.size = Vector2(480, 270); _flash.color = Color(0.86, 0.96, 1.0, 0.0)
	_flash.mouse_filter = Control.MOUSE_FILTER_IGNORE; _camada_flash.add_child(_flash)
	cen.esconder_chegada(true)
	_hud_visivel(false)
	_por_camera()

func _hud_visivel(v: bool) -> void:
	var no: Node = main.painel
	while no and not (no is CanvasLayer): no = no.get_parent()
	if no is CanvasLayer: (no as CanvasLayer).visible = v

## a câmera começa um pouco acima (olhando o céu) e desce suave até a luta
func _desloc() -> float:
	var k := clampf((t - T_DESCE) / (T_FIM - 0.2 - T_DESCE), 0.0, 1.0)
	return -SUBIDA * (1.0 - k * k * (3.0 - 2.0 * k))

func _por_camera() -> void:
	main.camera.position = Vector2(0, roundf(main.CAM_Y + _desloc()))
	var f := int(ceil(_tremor))
	main.camera.offset = Vector2(_rnd.randi_range(-f, f), _rnd.randi_range(-f, f)) if f > 0 else Vector2.ZERO

func _process(dt: float) -> void:
	if _acabou: return
	t += dt
	if _pular_teste > 0.0 and t >= _pular_teste: _pular(); return   # teste: -- --chegada-pular=1.0
	if t > 0.25:
		for b in BOTOES:
			if InputMap.has_action(b) and Input.is_action_just_pressed(b):
				_pular(); return
	var fl := 0.0
	for i in _naves.size():
		var n: Dictionary = _naves[i]
		var d: Dictionary = n["d"]
		var t0 := float(d.get("t", 0.5))
		if n["estado"] == 0 and t >= t0:
			n["estado"] = 1
			Som.tocar("golpes/chegada_salto", lerpf(-9.0, 0.0, clampf(float(d.get("forca", 1.0)) / 1.6, 0.0, 1.0)), 0.06)
		if n["estado"] == 1 and t >= t0 + DUR_RISCO: _chegou(n)
		var s := t - t0 - DUR_RISCO          # clarão em degraus (sem degradê liso: combina com o pixel)
		if s >= 0.0 and s < 0.45:
			var k := float(d.get("forca", 1.0))
			fl = maxf(fl, (0.42 if s < 0.05 else (0.26 if s < 0.11 else (0.14 if s < 0.2 else (0.06 if s < 0.3 else 0.0)))) * clampf(k - 0.3, 0.0, 1.0))
		(n["no"] as Node2D).queue_redraw()
	_flash.color.a = fl
	_tremor = maxf(0.0, _tremor - dt * 7.0)
	_atualizar_particulas(dt)
	_por_camera()
	if t >= T_FIM: _terminar()
	queue_redraw()

func _chegou(n: Dictionary) -> void:
	n["estado"] = 2
	var d: Dictionary = n["d"]
	var k := float(d.get("forca", 1.0))
	for tx in d.get("tex", []):
		for no in cen._por_tex.get(tx, []): (no as Node2D).visible = true
	cen.pulso_extra = maxf(cen.pulso_extra, 0.5 + k * 0.3)
	_tremor = maxf(_tremor, 1.0 + k * 2.2)
	if k >= 1.0: cen.agitar_vida(k)
	var p := _nariz(d)
	var alt := float(d.get("alt", 10))
	for i in int(10 + k * 26):   # faíscas azuladas saindo do ponto de chegada
		var a := _rnd.randf_range(0.0, TAU)
		var v := _rnd.randf_range(30, 90 + k * 90)
		_faiscas.append([p.x, p.y, cos(a) * v * 1.6, sin(a) * v * 0.6, _rnd.randf_range(0.25, 0.6)])
	for i in int(3 + k * 4):     # riscos que ficam pra trás (o salto "freando")
		_rastros.append([p.x + float(d.get("comp", 100)) * _rnd.randf_range(0.2, 1.0), p.y + _rnd.randf_range(-alt * 0.5, alt * 0.5),
			_rnd.randf_range(30, 90) * (0.5 + k * 0.6), 0.0, _rnd.randf_range(0.22, 0.4)])

func _pular() -> void:
	t = T_FIM
	for n in _naves:
		if n["estado"] < 2:
			n["estado"] = 2
			for tx in (n["d"] as Dictionary).get("tex", []):
				for no in cen._por_tex.get(tx, []): (no as Node2D).visible = true
	_terminar()

func _terminar() -> void:
	if _acabou: return
	_acabou = true
	cen.esconder_chegada(false)
	main.camera.offset = Vector2.ZERO
	_hud_visivel(true)
	main.fim_chegada()
	queue_free()

# ---------------------------------------------------------------- posições (tela 480x270)
func _nariz(d: Dictionary) -> Vector2:
	var nz: Array = d.get("nariz", [0, -150])
	return cen.ponto_na_tela(Vector2(float(nz[0]), float(nz[1])), float(d.get("f", 0.1)), float(d.get("fy", 0.4)))

func _origem() -> Vector2:
	return cen._centro() - Vector2(240, 135)

func _atualizar_particulas(dt: float) -> void:
	var i := _faiscas.size() - 1
	while i >= 0:
		var f: Array = _faiscas[i]
		f[0] += f[2] * dt; f[1] += f[3] * dt; f[2] *= 0.9; f[3] *= 0.9; f[4] -= dt
		if f[4] <= 0.0: _faiscas.remove_at(i)
		i -= 1
	i = _rastros.size() - 1
	while i >= 0:
		var r: Array = _rastros[i]
		r[3] += dt
		if r[3] >= r[4]: _rastros.remove_at(i)
		i -= 1

# ---------------------------------------------------------------- desenho
func _px(no: CanvasItem, p: Vector2, tam: Vector2, c: Color) -> void:
	no.draw_rect(Rect2((_origem() + p).round(), tam), c)

## risco esticado + brilho do ponto de chegada + clarão em degraus, na profundidade da própria nave
func _desenhar_nave(i: int) -> void:
	var n: Dictionary = _naves[i]
	var d: Dictionary = n["d"]
	var no: Node2D = n["no"]
	var t0 := float(d.get("t", 0.5))
	var p := _nariz(d)
	var comp := float(d.get("comp", 100))
	var alt := float(d.get("alt", 10))
	var k := float(d.get("forca", 1.0))
	# 1) pré-brilho: uma estrelinha pisca onde a nave vai surgir
	var pre := t - (t0 - 0.12)
	if pre >= 0.0 and t < t0:
		var r := int(1 + pre / 0.12 * (2 + k * 2))
		for s in range(-r, r + 1):
			_px(no, p + Vector2(s, 0), Vector2.ONE, COR[1 if absi(s) < r else 3])
			_px(no, p + Vector2(0, s), Vector2.ONE, COR[1 if absi(s) < r else 3])
	# 2) o risco: começa muito esticado pra direita (de onde ela veio) e encolhe até o tamanho da nave
	if n["estado"] == 1:
		var s := clampf((t - t0) / DUR_RISCO, 0.0, 1.0)
		var e := 1.0 - pow(1.0 - s, 3.0)
		var x0 := p.x - 8.0 * (1.0 - e)
		var x1 := p.x + comp + ESTICA * (1.0 - e)
		var esp := maxf(1.0, alt * (0.18 + 0.32 * e))
		var passo := 2
		var x := x0
		while x < x1:
			var u := (x - x0) / maxf(x1 - x0, 1.0)           # 0 na frente, 1 na cauda
			var h := esp * (1.0 - u * 0.85)
			var hi := int(ceil(h))
			for yy in range(-hi, hi + 1):
				var a := absf(float(yy)) / maxf(h, 0.5)
				var ci := 0 if a < 0.25 else (1 if a < 0.5 else (2 if a < 0.75 else 3))
				if ci >= 3 and (int(x) + yy) % 2 == 0: continue          # borda pontilhada
				ci = mini(ci + int(u * 2.5), 5)
				_px(no, Vector2(x, p.y + yy), Vector2(passo, 1), COR[ci])
			x += passo
		for ln in n["linhas"]:                                         # riscos finos acima e abaixo (o casco esticado)
			var ly := p.y + float(ln[0]) * alt * (0.5 + 0.5 * e)
			var lx1 := p.x + comp * (0.3 + 0.7 * float(ln[1])) + ESTICA * float(ln[1]) * (1.0 - e)
			var lx0 := p.x + comp * 0.1 * float(ln[1])
			_px(no, Vector2(lx0, ly), Vector2(maxf(lx1 - lx0, 1.0), 1), COR[int(ln[2])])
		_px(no, Vector2(x0 - 2, p.y - 1), Vector2(4, 3), COR[0])            # a ponta incandescente
	# 3) chegou: clarão em losango que abre em degraus, raios em cruz e as linhas que ficam pra trás
	var c := t - t0 - DUR_RISCO
	if n["estado"] == 2 and c >= 0.0 and c < DUR_CLARAO:
		var q := c / DUR_CLARAO
		var raio := (alt * 0.6 + 10.0 + k * 10.0) * (1.0 - pow(1.0 - q, 2.0))
		var ci := clampi(int(q * 6.0), 0, 5)
		var nr := int(raio * 4.0) + 8
		for anel in 2:   # dois anéis em losango achatado (|dx| + |dy| = raio), o de dentro um degrau mais claro
			var ra := raio * (1.0 - 0.3 * anel)
			for j in nr:
				var a := TAU * float(j) / float(nr)
				var v := Vector2(cos(a), sin(a))
				var dd := absf(v.x) + absf(v.y) * 1.6
				if anel == 1 and j % 2 == 1: continue
				_px(no, p + Vector2(v.x / dd * ra * 1.3, v.y / dd * ra).round(), Vector2(1, 1), COR[maxi(ci - anel, 0)])
		var nucleo := int((alt * 0.25 + 3.0) * (1.0 - q * 3.0))
		for yy in range(-nucleo, nucleo + 1):   # losango cheio que encolhe em degraus no meio do clarão
			var w := (nucleo - absi(yy)) * 2
			if w > 0: _px(no, p + Vector2(-w, yy), Vector2(w * 2 + 1, 1), COR[mini(ci, 2)])
		if c < 0.16:   # núcleo e raios em cruz
			var rr := int(lerpf(3.0 + k * 3.0, 1.0, c / 0.16))
			no.draw_rect(Rect2((_origem() + p - Vector2(rr, rr)).round(), Vector2(rr * 2 + 1, rr * 2 + 1)), COR[0])
			var lr := int((30.0 + k * 50.0) * (1.0 - c / 0.16))
			_px(no, p + Vector2(-lr, 0), Vector2(lr * 2 + 1, 1), COR[1])
			var lv := int(lr / 3.0)
			_px(no, p + Vector2(0, -lv), Vector2(1, lv * 2 + 1), COR[2])
	if i == _naves.size() - 1:   # partículas soltas (no nó da última nave, a mais da frente)
		for r in _rastros:
			var vida := float(r[3]) / float(r[4])
			var ln := float(r[2]) * (1.0 - vida)
			_px(no, Vector2(float(r[0]) + float(r[2]) * vida * 0.6, r[1]), Vector2(maxf(ln, 1.0), 1), COR[mini(2 + int(vida * 4.0), 5)])
		for f in _faiscas:
			_px(no, Vector2(f[0], f[1]), Vector2.ONE, COR[1] if f[4] > 0.35 else (COR[3] if f[4] > 0.15 else COR[5]))
