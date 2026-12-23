extends RefCounted
class_name EspVespera
## (18/12) Os dois especiais da Vespera, refeitos pelo plano (docs/especiais_reimaginados.txt) e pelos GIFs de conceito.
##   Voo para a Chama: sobe de asas abertas, dá uma volta no ar (espiral de pó), mergulha com a perna esticada
##     deixando silhuetas fantasmas e acerta um "eclipse" (disco escuro com raios rosa) no peito do oponente.
##     Acertou: ricocheteia para trás e cai de pé com as asas abertas. Defendido: não ricocheteia, cai perto (punível).
##   Luz Falsa: gaiola de fitas rosa e brancas com nove mariposas índigo de borda prata; termina num anel que cresce e
##     estoura numa estrela.
## Julgado a 480x270 (a Vespera tem ~110 px de altura): eclipse ~1/3 do corpo, gaiola ~1/4, mariposas de ~11 px.
## Leve: um nó por efeito, só draw_rect/linha/polígono; os fantasmas são no máximo 6 Sprite2D que somem sozinhos.

const T := Color8(16, 8, 24)
# [tinta, escuro, base, claro, brilho]
const ROSA := [Color8(40, 10, 44), Color8(128, 46, 122), Color8(232, 124, 210), Color8(255, 192, 240), Color8(255, 250, 255)]
# disco do eclipse: [miolo, escuro, anel, claro]
const ECL := [Color8(8, 4, 20), Color8(22, 14, 50), Color8(48, 36, 104), Color8(96, 80, 176)]
const FANTASMA := preload("res://shaders/esp_vespera_fantasma.gdshader")
const MAX_FANTASMAS := 6

# ================================================================ efeito desenhado (um nó, some sozinho)
class Efeito extends Node2D:
	var nome := ""
	var t := 0.0
	var vida := 0.5
	var p := {}
	var seguir: Node2D = null
	var osso := ""
	var desl := Vector2.ZERO
	func _process(dt: float) -> void:
		t += dt
		if vida > 0.0 and t >= vida:
			queue_free(); return
		if seguir != null:
			if not is_instance_valid(seguir): queue_free(); return
			position = ((seguir.posicao_osso(osso) if osso != "" else seguir.position) + desl).round()
		queue_redraw()
	func _draw() -> void:
		EspVespera.desenhar(self, nome, t, p, vida)

static func tocar(pai: Node, nome: String, pos: Vector2, olhando := 1, vida := 0.5, p: Dictionary = {}, z := 21) -> Efeito:
	if pai == null: return null
	var e := Efeito.new()
	e.nome = nome; e.vida = vida; e.p = p
	e.position = pos.round(); e.z_index = z
	e.scale.x = 1.0 if olhando >= 0 else -1.0
	e.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pai.add_child(e)
	return e

static func seguir_osso(pai: Node, nome: String, quem: Node2D, osso: String, vida: float, p: Dictionary = {}, desl := Vector2.ZERO) -> Efeito:
	var e := tocar(pai, nome, quem.posicao_osso(osso) + desl, quem.olhando, vida, p)
	if e: e.seguir = quem; e.osso = osso; e.desl = desl
	return e

static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, vida: float) -> void:
	var k := clampf(t / maxf(vida, 0.01), 0.0, 1.0)
	match nome:
		"eclipse": _eclipse(ci, t, k)
		"espiral": _espiral(ci, t, k)
		"fim_lanterna": _fim_lanterna(ci, t, k, int(p.get("restam", 0)))
		"po_rosa": _po_rosa(ci, k, p)

# primitivas (as do FxEsp, para o desenho ficar igual ao dos outros especiais)
static func _r(ci: CanvasItem, x: float, y: float, w: float, h: float, c: Color) -> void:
	FxEsp.r(ci, x, y, w, h, c)

static func _px(ci: CanvasItem, x: float, y: float, c: Color) -> void:
	FxEsp.px(ci, x, y, c)

static func _lin(ci: CanvasItem, a: Vector2, b: Vector2, c: Color, larg := 1) -> void:
	FxEsp.lin(ci, a, b, c, larg)

## elipse de pixels (contorno), n lados
static func _elipse(ci: CanvasItem, c: Vector2, rx: float, ry: float, cor: Color, larg := 1, n := 18) -> void:
	FxEsp.anel(ci, c, rx, ry, n, cor, 0.0, larg)

## anel pontilhado (xadrez) entre r0 e r1: brilho/halo de pixel art, sem alfa liso
static func _halo(ci: CanvasItem, c: Vector2, r0: float, r1: float, cor: Color, fase := 0, ry := 1.0) -> void:
	for y in range(-int(r1 * ry), int(r1 * ry) + 1):
		var yy := float(y) / ry
		var x1 := sqrt(maxf(0.0, r1 * r1 - yy * yy))
		var x0 := sqrt(maxf(0.0, r0 * r0 - yy * yy)) if absf(yy) < r0 else 0.0
		for x in range(-int(x1), int(x1) + 1):
			if absf(x) < x0: continue
			if (x + y + fase) % 2 == 0: ci.draw_rect(Rect2(c.x + x, c.y + y, 1, 1), cor)

# ================================================================ VOO PARA A CHAMA
## pose: só quadros que já existem (a animação nova vem depois, com o vídeo de referência)
##   subida: jump q2 (asas abertas, corpo esticado); volta: jump q6 (encolhida) girando o desenho em 4 passos;
##   mergulho: jump_kick q4 (perna esticada em diagonal, asas abertas); ricochete: jump q2; pouso: jump q14 (de pé)
const T_SUBIDA := 0.14       # jump q2
const T_ENCOLHE := 0.41      # jump q6
const T_MERGULHO := 0.27     # jump_kick q4
const T_POUSO := 0.94        # jump q14
const DUR_VOLTA := 0.16

static func voo_iniciar(l: Lutador) -> void:
	l.ef["n_fant"] = 0
	if l.ef.get("no_ar", false) or l.position.y < -12.0:
		_voo_mergulhar(l, false)
	else:
		Especiais._segura(l, "jump", T_SUBIDA)
		l.ef["fase"] = "sobe"
		l.vel = Vector2(l.olhando * 120.0, -380.0)

static func _voo_mergulhar(l: Lutador, mira: bool) -> void:
	var ef := l.ef
	ef["fase"] = "mergulho"; ef["t_mer"] = l.tempo_estado; ef["t_fant"] = -1.0
	_girar(l, 0.0)
	Especiais._segura(l, "jump_kick", T_MERGULHO)
	var vm: Vector2 = l.esp.get("vel_mergulho", Vector2(250, 245))
	var vx := vm.x
	if mira and l.oponente:
		# mira: a diagonal termina no oponente (dentro de um limite de inclinação)
		var dx := (l.oponente.position.x - l.position.x) * l.olhando
		var tq := maxf(0.08, -l.position.y / vm.y)
		vx = clampf(dx / tq, 140.0, 340.0)
	l.vel = Vector2(l.olhando * vx, vm.y)

static func voo(l: Lutador, dt: float) -> int:
	var ef := l.ef
	match ef["fase"]:
		"sobe":
			Especiais._fisica_ar(l, dt)
			if l.vel.y > -150.0 or l.position.y < -64.0:
				ef["fase"] = "volta"; ef["t_volta"] = l.tempo_estado
				Especiais._segura(l, "jump", T_ENCOLHE)
				l.vel.x *= 0.5
				var e := seguir_osso(Especiais._pai(l), "espiral", l, "spine_01", DUR_VOLTA + 0.14)
				if e: (ef.get_or_add("fx", []) as Array).append(e)
		"volta":
			# a volta no ar: o desenho gira em 4 passos de 90° (lê como cambalhota a 15 quadros/s)
			Especiais._fisica_ar(l, dt, 0.35)
			var k := clampf((l.tempo_estado - float(ef["t_volta"])) / DUR_VOLTA, 0.0, 1.0)
			_girar(l, floorf(k * 4.0) * PI * 0.5 if k < 1.0 else 0.0)
			if k >= 1.0:
				_voo_mergulhar(l, true)
		"mergulho":
			l.position += l.vel * dt
			l._limitar()
			_soltar_fantasma_a_cada(l, 0.05)
			if Especiais._op_ok(l) and Especiais._bater(l, Especiais._g(l, {"hitstop": 0.14, "empurra": 90.0}), ["foot_r", "foot_l", "pelvis"], 14.0):
				ef["fase"] = "acertou"; ef["t_hit"] = l.tempo_estado
				# o eclipse fica no peito do oponente (acompanha o recuo dele)
				ef["eclipse"] = seguir_osso(Especiais._pai(l), "eclipse", l.oponente, "spine_03", 0.5)
			elif l.position.y >= 0.0:
				l.position.y = 0.0; l.vel = Vector2.ZERO
				Especiais._segura(l, "crouch", 0.15)
				Especiais._fim(l, 0.35)
		"acertou":
			# espera o acerto valer (pode entrar no quadro do outro) e decide: ricochete ou queda perto
			if l.tempo_estado - float(ef["t_hit"]) >= 0.034:
				if Especiais._defendeu(l):
					# defendido: não ricocheteia; escorrega para baixo perto do oponente e fica punível
					l.vel = Vector2(-l.olhando * 25.0, -40.0)
					ef["fase"] = "cai_perto"
					var ecl = ef.get("eclipse")   # na defesa o eclipse não abre: some logo
					if ecl != null and is_instance_valid(ecl): ecl.vida = minf(ecl.vida, ecl.t + 0.05)
				else:
					l.vel = Vector2(-l.olhando * 130.0, -230.0)
					ef["fase"] = "volta_tras"; ef["t_fant"] = -1.0
					Especiais._segura(l, "jump", T_SUBIDA)
		"volta_tras":
			if l.tempo_estado - float(ef["t_hit"]) < 0.2: _soltar_fantasma_a_cada(l, 0.08)
			if Especiais._fisica_ar(l, dt):
				Especiais._segura(l, "jump", T_POUSO)   # pousa de pé, asas abrindo
				Especiais._fim(l, 0.12)
		"cai_perto":
			if Especiais._fisica_ar(l, dt):
				Especiais._segura(l, "crouch", 0.15)
				Especiais._fim(l, 0.35)
	return 0

## gira só o desenho em volta da bacia (os ossos e as caixas não mudam: na volta ela não acerta nem é diferente de apanhar)
static func _girar(l: Lutador, ang: float) -> void:
	var sp := l.boneco.sprite
	if ang == 0.0:
		sp.rotation = 0.0; sp.position = Vector2.ZERO
		return
	var o := l.boneco.osso_local("spine_01") * l.boneco.ppm
	var c := Vector2(o.x * l.olhando, -o.y)   # espaço do pivô (que já espelha com olhando)
	sp.rotation = ang
	sp.position = (c - c.rotated(ang)).round()

## limpeza (golpe recebido no meio, fim, round novo): desfaz o giro
static func limpar(l: Lutador) -> void:
	_girar(l, 0.0)

static func _soltar_fantasma_a_cada(l: Lutador, passo: float) -> void:
	var ef := l.ef
	if int(ef.get("n_fant", 0)) >= MAX_FANTASMAS: return
	if l.tempo_estado - float(ef.get("t_fant", -1.0)) < passo and float(ef.get("t_fant", -1.0)) >= 0.0: return
	ef["t_fant"] = l.tempo_estado
	ef["n_fant"] = int(ef.get("n_fant", 0)) + 1
	fantasma(l)

## silhueta fantasma: o quadro atual da Vespera em roxo pontilhado com contorno prata, que fica parada e some em 0,32 s
static func fantasma(l: Lutador) -> void:
	var sp := l.boneco.sprite
	var at := sp.texture as AtlasTexture
	if at == null or l.get_parent() == null: return
	var g := Sprite2D.new()
	g.texture = at; g.centered = sp.centered; g.offset = sp.offset
	g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	g.global_transform = sp.global_transform
	g.z_index = l.z_index - 1
	var m := ShaderMaterial.new(); m.shader = FANTASMA
	var tam := at.atlas.get_size()
	m.set_shader_parameter("regiao", Vector4(at.region.position.x / tam.x, at.region.position.y / tam.y,
		(at.region.end.x - 0.5) / tam.x, (at.region.end.y - 0.5) / tam.y))
	g.material = m
	l.get_parent().add_child(g); LuzEfeitos.acender(g)
	var tw := g.create_tween()
	tw.tween_method(func(v: float) -> void: m.set_shader_parameter("alfa", v), 1.0, 0.0, 0.32).set_delay(0.06)
	tw.tween_callback(g.queue_free)

## eclipse: disco escuro (~1/3 da altura do corpo) com coroa branca, raios rosa e halo pontilhado
static func _eclipse(ci: CanvasItem, t: float, k: float) -> void:
	var cresce := minf(1.0, t / 0.06)
	var some := clampf((k - 0.72) / 0.28, 0.0, 1.0)
	var R := 15.0 * (0.5 + 0.5 * cresce) * (1.0 - 0.45 * some)
	var o := Vector2.ZERO
	var piscar := int(t * 20.0)
	# halo rosa pontilhado (some primeiro)
	if some < 0.6:
		_halo(ci, o, R + 3.0, R + 10.0 - some * 6.0, Color(ROSA[3], 0.75), piscar % 2)
	# raios rosa (12, comprimentos que piscam), mais grossos na base
	var giro := t * 1.2
	for i in 12:
		var ang := giro + TAU * i / 12.0 + (FxEsp.h(i) - 0.5) * 0.25
		var d := Vector2(cos(ang), sin(ang))
		var L := (6.0 + FxEsp.h(i * 7 + piscar) * 11.0) * (1.0 - some)
		if i % 3 == 0: L += 4.0 * (1.0 - some)
		if L < 1.0: continue
		var a0 := o + d * (R + 2.0)
		_lin(ci, a0, a0 + d * L * 0.5, ROSA[3], 2)
		_lin(ci, a0, a0 + d * L, ROSA[2])
		_px(ci, a0.x + d.x * L * 0.25, a0.y + d.y * L * 0.25, ROSA[4])
	# disco escuro: linhas cheias, anel interno pontilhado e duas estrelinhas
	var ri := int(R)
	for y in range(-ri, ri + 1):
		var w := roundf(sqrt(maxf(0.0, R * R - y * y)))
		_r(ci, -w, y, w * 2.0 + 1.0, 1, ECL[0])
	_halo(ci, o, R * 0.42, R * 0.72, ECL[2], 0)
	_halo(ci, o, R * 0.72, R * 0.86, ECL[1], 1)
	_px(ci, -R * 0.25, -R * 0.35, ROSA[4]); _px(ci, R * 0.1, R * 0.05, ECL[3])
	# coroa: tinta por dentro e borda branca/rosa por fora (lê sobre fundo claro e escuro)
	_elipse(ci, o, R, R, T, 1, 20)
	_elipse(ci, o, R + 1.0, R + 1.0, ROSA[4], 1, 20)
	if some < 0.5: _elipse(ci, o, R + 2.0, R + 2.0, ROSA[3], 1, 20)
	# clarão do impacto
	if t < 0.06:
		FxEsp.brilho(ci, Vector2(0, 0), int(R + 12.0), ROSA[4], ROSA[4])

## espiral de pó de mariposa em volta dela na volta no ar (prata e rosa)
static func _espiral(ci: CanvasItem, t: float, k: float) -> void:
	var pr: Array = FxEsp.PAL["prata"]
	var n := 16
	for i in n:
		var f := float(i) / n
		if f > 1.0 - k * 0.6 + 0.4: continue
		var ang := t * 16.0 + f * TAU * 1.6
		var rr := 6.0 + f * 22.0 * (0.55 + 0.45 * k)
		var q := Vector2(cos(ang) * rr, sin(ang) * rr * 0.6)
		var c: Color = pr[4] if i % 2 == 0 else ROSA[3]
		if i % 4 == 0:
			_r(ci, q.x - 1, q.y - 1, 2, 2, ROSA[2]); _px(ci, q.x, q.y - 1, pr[4])
		else:
			_px(ci, q.x, q.y, c)
	# duas mariposas pequenas na ponta da espiral
	for j in 2:
		var ang2 := t * 16.0 + PI * j + TAU * 1.6
		var rr2 := 6.0 + 22.0 * (0.55 + 0.45 * k)
		mariposa(ci, Vector2(cos(ang2) * rr2, sin(ang2) * rr2 * 0.6), int(t * 14.0 + j) % 2 == 0)

## pó rosa e prata (rastro leve)
static func _po_rosa(ci: CanvasItem, k: float, _p: Dictionary) -> void:
	var pr: Array = FxEsp.PAL["prata"]
	for i in 8:
		var ang := TAU * i / 8.0 + FxEsp.h(i) + k * 2.0
		var d := 3.0 + k * (8.0 + FxEsp.h(i + 3) * 8.0)
		if FxEsp.h(i + 11) < k: continue
		_px(ci, cos(ang) * d, sin(ang) * d * 0.7 - k * 5.0, pr[4] if i % 2 else ROSA[3])

# ================================================================ LUZ FALSA
## mariposa índigo de borda prata (~11x8 px), com olhos rosa nas asas
static func mariposa(ci: CanvasItem, c: Vector2, aberta: bool) -> void:
	var ind: Array = FxEsp.PAL["indigo"]; var pr: Array = FxEsp.PAL["prata"]
	c = c.round()
	# corpo índigo escuro com contorno de tinta; só a borda de ataque da asa é prata (como no GIF)
	if aberta:
		for s in [-1.0, 1.0]:
			FxEsp.poli(ci, PackedVector2Array([c + Vector2(0, -1), c + Vector2(6 * s, -5), c + Vector2(6 * s, -1), c + Vector2(1 * s, 1)]), ind[2], T)
			FxEsp.poli(ci, PackedVector2Array([c + Vector2(0, 0), c + Vector2(4 * s, 4), c + Vector2(1 * s, 3)]), ind[1], T)
			_lin(ci, c + Vector2(1 * s, -2), c + Vector2(6 * s, -5), pr[3])
			_px(ci, c.x + 6 * s, c.y - 5, pr[4])
			_px(ci, c.x + 4 * s, c.y - 2, ROSA[3])
	else:
		for s in [-1.0, 1.0]:
			FxEsp.poli(ci, PackedVector2Array([c + Vector2(0, 0), c + Vector2(2 * s, -6), c + Vector2(4 * s, -5), c + Vector2(1 * s, 1)]), ind[2], T)
			_lin(ci, c + Vector2(1 * s, -1), c + Vector2(2 * s, -6), pr[3])
			_px(ci, c.x + 3 * s, c.y - 3, ROSA[3])
	_r(ci, c.x, c.y - 2, 1, 5, T)
	_px(ci, c.x, c.y - 3, pr[3])

## gaiola de fitas de luz (~20x28 px) rosa e branca, girando, com nove mariposas em volta.
## p.mergulho = [[de, ate, k], ...] (posições locais), p.restam = mariposas ainda em órbita
static func lanterna(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var pr: Array = FxEsp.PAL["prata"]
	var bal := roundf(sin(t * 3.0) * 1.5)
	var c := Vector2(0, bal)
	var RX := 9.0; var RY := 13.0
	var restam := int(p.get("restam", 9))
	var orb := []
	for i in restam:
		var ang := t * 2.4 + TAU * i / 9.0
		orb.append([Vector2(cos(ang) * 24.0, sin(ang) * 11.0 + bal - 2.0), sin(ang), int(t * 14.0 + i) % 2 == 0])
	# mariposas de trás da gaiola
	for m in orb:
		if m[1] < 0.0: mariposa(ci, m[0], m[2])
	# halo pontilhado e miolo branco
	_halo(ci, c, 0.0, 8.0, Color(ROSA[3], 0.7), int(t * 8.0) % 2, 1.3)
	_r(ci, c.x - 2, c.y - 2, 5, 5, ROSA[3]); _r(ci, c.x - 1, c.y - 1, 3, 3, ROSA[4])
	_lin(ci, c + Vector2(-5, 0), c + Vector2(5, 0), ROSA[4]); _lin(ci, c + Vector2(0, -6), c + Vector2(0, 6), ROSA[4])
	# silhueta da gaiola: tinta grossa por baixo, fita rosa por cima (lê sobre fundo claro e escuro)
	_elipse(ci, c, RX, RY, ROSA[0], 3, 16)
	_elipse(ci, c, RX, RY, ROSA[2], 1, 16)
	# fitas que giram (meridianos: a largura segue o cosseno do giro)
	var giro := t * 2.2
	for i in 3:
		var rx := RX * absf(cos(giro + i * PI / 3.0))
		var cor: Color = ROSA[4] if i == 0 else ROSA[3]
		if rx >= 1.5: _elipse(ci, c, rx, RY, cor, 1, 14)
		else: _lin(ci, c + Vector2(0, -RY), c + Vector2(0, RY), cor)
	_lin(ci, c + Vector2(-RX + 1, 0), c + Vector2(RX - 1, 0), Color(ROSA[3], 0.7))   # cinta do meio
	# remate de cima (cruz) e ponta de baixo
	_lin(ci, c + Vector2(0, -RY - 6), c + Vector2(0, -RY), ROSA[0], 3)
	_lin(ci, c + Vector2(0, -RY - 6), c + Vector2(0, -RY), ROSA[3])
	_lin(ci, c + Vector2(-2, -RY - 4), c + Vector2(2, -RY - 4), ROSA[3])
	_px(ci, c.x, c.y - RY - 6, ROSA[4])
	_r(ci, c.x - 1, c.y + RY, 3, 2, ROSA[0]); _px(ci, c.x, c.y + RY, ROSA[3])
	# mariposas da frente
	for m in orb:
		if m[1] >= 0.0: mariposa(ci, m[0], m[2])
	# mariposas mergulhando no oponente, uma atrás da outra (risco prata atrás)
	for m in p.get("mergulho", []):
		var de: Vector2 = m[0]; var ate: Vector2 = m[1]; var kk: float = m[2]
		var q := de.lerp(ate, kk)
		_lin(ci, de.lerp(ate, maxf(0.0, kk - 0.3)), q, Color(pr[3], 0.7))
		mariposa(ci, q, int(kk * 8.0) % 2 == 0)
		if kk > 0.85: FxEsp.brilho(ci, ate.round(), 4, ROSA[3], ROSA[4])

## fim da lanterna: a gaiola vira um anel que cresce e estoura numa estrela de 8 pontas; sobra pó brilhando
static func _fim_lanterna(ci: CanvasItem, t: float, _k: float, restam := 0) -> void:
	# as mariposas que sobraram fogem para longe quando a luz estoura
	if t < 0.4:
		for j in restam:
			var ang := -PI * 0.5 + (float(j) - (restam - 1) * 0.5) * 1.1 + FxEsp.h(j) * 0.3
			var d := 22.0 + t * 90.0
			mariposa(ci, Vector2(cos(ang) * d, sin(ang) * d * 0.7), int(t * 16.0 + j) % 2 == 0)
	if t < 0.2:
		var g := t / 0.2
		var rx := 9.0 + g * 9.0; var ry := 13.0 + g * 9.0
		_elipse(ci, Vector2.ZERO, rx, ry, ROSA[0], 3, 20)
		_elipse(ci, Vector2.ZERO, rx, ry, ROSA[3], 1, 20)
		_elipse(ci, Vector2.ZERO, rx * 0.55, ry, ROSA[2], 1, 16)
		_lin(ci, Vector2(0, -ry - 4), Vector2(0, ry), ROSA[3])
		_halo(ci, Vector2.ZERO, 0.0, 5.0 + g * 5.0, ROSA[3], int(t * 30.0) % 2)
		_r(ci, -2, -2, 5, 5, ROSA[4])
	if t >= 0.16 and t < 0.36:
		var s := 1.0 - clampf((t - 0.26) / 0.1, 0.0, 1.0) * 0.5
		_halo(ci, Vector2.ZERO, 3.0, 12.0 * s, ROSA[2], int(t * 30.0) % 2)
		for i in 8:
			var ang := TAU * i / 8.0
			var d := Vector2(cos(ang), sin(ang))
			var L := (16.0 if i % 2 == 0 else 10.0) * s
			_lin(ci, d * 2.0, d * L, ROSA[0], 3)
			_lin(ci, d * 2.0, d * L, ROSA[3] if i % 2 else ROSA[4])
		_r(ci, -3, -3, 7, 7, ROSA[4])
	if t >= 0.3:
		var f := clampf((t - 0.3) / 0.35, 0.0, 1.0)
		var pr: Array = FxEsp.PAL["prata"]
		for i in 20:
			if FxEsp.h(i + 40) < f * 0.9: continue
			var ang := TAU * FxEsp.h(i)
			var d := 8.0 + f * (10.0 + FxEsp.h(i + 7) * 16.0)
			_px(ci, cos(ang) * d, sin(ang) * d * 0.8 - f * 6.0, pr[4] if i % 3 else ROSA[3])
