extends RefCounted
class_name FxForca
## (22/12) O reforço comum a todos os especiais, na cor de cada lutador:
##   carga    pontos de luz que correm para a mão e um clarão no chão: dá para ver que o golpe vem
##   luz      claridade no chão que acompanha o projétil: ele passa a fazer parte do cenário
##   impacto  riscos, lascas e onda no chão, do tamanho do dano; os mais fortes escurecem o fundo por um instante
## Só retângulos de pixel (nada liso), um nó por efeito, some sozinho.

static func tons(cor: Color) -> Array:
	return [cor.darkened(0.62), cor.darkened(0.28), cor, cor.lightened(0.5), cor.lightened(0.86)]

static func cor_de(l: Lutador) -> Color:
	return l.dados.get("cor", Color(1.0, 0.8, 0.4)) if l != null else Color(1.0, 0.8, 0.4)

# ================================================================ carga
class Carga extends Node2D:
	var quem: Lutador
	var c: Array
	var t := 0.0
	var vida := 0.3
	func _process(dt: float) -> void:
		t += dt
		if t >= vida or not is_instance_valid(quem) or quem.estado != "especial": queue_free(); return
		if quem.oculto: queue_free(); return
		position = quem.posicao_osso(quem.osso_lancar if quem.osso_lancar != "" else "hand_r").round()
		queue_redraw()
	func _draw() -> void:
		var k := t / vida
		for i in 12:
			var ini := FxEsp.h(i + 5) * 0.45
			var u := (k - ini) / 0.55
			if u <= 0.0 or u >= 1.0: continue
			var a := FxEsp.h(i) * TAU
			var d := (18.0 + FxEsp.h(i + 20) * 20.0) * (1.0 - u * u)
			var v := Vector2(cos(a), sin(a) * 0.8)
			FxEsp.lin(self, v * d, v * (d + 5.0 * (1.0 - u) + 1.0), c[2 if u < 0.5 else 3], 1)
			FxEsp.r(self, v.x * d, v.y * d, 2 if i % 3 == 0 else 1, 2 if i % 3 == 0 else 1, c[4])
		if k > 0.55: FxEsp.brilho(self, Vector2.ZERO, 3 + int((k - 0.55) * 9.0), c[3], c[4])
		# claridade no chão, embaixo da mão
		FxForca.poca(self, Vector2(0.0, -position.y), 12.0 + 16.0 * k, c[2], 0.32 * k)

static func carga(l: Lutador) -> void:
	var pai := Especiais._pai(l)
	if pai == null or Particulas.desligado: return
	var n := Carga.new(); n.quem = l; n.c = tons(cor_de(l)); n.z_index = 21
	n.position = l.posicao_osso(l.osso_lancar if l.osso_lancar != "" else "hand_r").round()
	pai.add_child(n)

## claridade achatada no chão, em faixas de pixel (o miolo cheio, a borda em linhas alternadas)
static func poca(ci: CanvasItem, c: Vector2, rx: float, cor: Color, forca: float) -> void:
	if forca <= 0.02: return
	var ry := maxf(2.0, rx * 0.2)
	var cheio := Color(cor, forca); var borda := Color(cor, forca * 0.6)
	for y in range(-int(ry), int(ry) + 1):
		var w := rx * sqrt(maxf(0.0, 1.0 - (y / ry) * (y / ry)))
		if w < 1.0: continue
		if y % 2 == 0: FxEsp.r(ci, c.x - w, c.y + y, w * 2.0, 1, borda)
		var w2 := w * 0.6
		if absf(y) < ry * 0.6: FxEsp.r(ci, c.x - w2, c.y + y, w2 * 2.0, 1, cheio)

# ================================================================ luz no chão embaixo do projétil
class Luz extends Node2D:
	var alvo: Node2D
	var c: Array
	var t := 0.0
	func _process(dt: float) -> void:
		if not is_instance_valid(alvo) or alvo.is_queued_for_deletion(): queue_free(); return
		t += dt
		position = Vector2(alvo.position.x, 0.0).round()
		queue_redraw()
	func _draw() -> void:
		if not is_instance_valid(alvo): return
		var alt := clampf(-alvo.position.y / 100.0, 0.0, 1.0)       # quanto mais alto, mais larga e mais fraca
		var pisca := 0.92 + 0.08 * sin(t * 34.0)
		FxForca.poca(self, Vector2(0, 2), (22.0 + 20.0 * alt) * pisca, c[2], (0.42 - 0.2 * alt) * minf(1.0, t * 10.0))

static func luz(pr: Node2D, quem: Lutador) -> void:
	if pr.get_parent() == null or Particulas.desligado: return
	var n := Luz.new(); n.alvo = pr; n.c = tons(cor_de(quem)); n.z_index = 1
	n.position = Vector2(pr.position.x, 0.0)
	pr.get_parent().add_child(n)

# ================================================================ impacto
class Impacto extends Node2D:
	var c: Array
	var t := 0.0
	var f := 0.5            # 0..1 pela força do golpe
	var dir := 1
	var chao := 0.0         # y do chão em relação ao ponto
	var x_pe := 0.0
	var frente := false      # as lascas vão na frente; riscos e onda, atrás dos lutadores
	func _process(dt: float) -> void:
		t += dt
		if t >= 0.5: queue_free(); return
		queue_redraw()
	func _draw() -> void:
		# riscos em leque: saem de fora do corpo, compridos para o lado do golpe, e afinam
		var k := t / 0.2
		if k < 1.0 and not frente:
			var n := 7 + int(f * 7.0)
			for i in n:
				var a := TAU * (i + FxEsp.h(i) * 0.7) / n
				var v := Vector2(cos(a), sin(a) * 0.85)
				var longe := 1.0 + maxf(0.0, v.x * dir) * 0.9
				var r0 := (13.0 + 26.0 * k) * (0.8 + f * 0.5) * longe
				var comp := (10.0 + 16.0 * f + FxEsp.h(i + 40) * 8.0) * longe * (1.0 - k)
				if comp < 2.0: continue
				var w := 2 if k < 0.45 and f > 0.4 and i % 2 == 0 else 1
				FxEsp.lin(self, v * r0, v * (r0 + comp), c[2], w)
				FxEsp.lin(self, v * r0, v * (r0 + comp * 0.6), c[4] if k < 0.4 else c[3], w)
		# lascas que voam, caem e quicam uma vez
		var m := 6 + int(f * 12.0) if frente else 0
		for i in m:
			var a := -PI * (0.12 + 0.76 * FxEsp.h(i + 70))
			var v := Vector2(cos(a) * 60.0 + dir * 70.0 * FxEsp.h(i + 9), sin(a) * (90.0 + 90.0 * FxEsp.h(i + 31))) * (0.7 + f * 0.6)
			var p := v * t + Vector2(0.0, 300.0 * t * t)
			if p.y > chao: p.y = chao - absf(sin((p.y - chao) * 0.08)) * 5.0 * (1.0 - t * 2.0)
			var s := 3 if i % 4 == 0 and t < 0.25 else (2 if t < 0.35 else 1)
			if t > 0.36 and (i + int(t * 40.0)) % 2 == 0: continue
			FxEsp.r(self, p.x, p.y, s, s, c[4] if t < 0.12 else (c[3] if t < 0.26 else c[1]))
		# onda e claridade no chão, nos pés de quem levou
		var kc := t / 0.36
		if kc < 1.0 and not frente:
			FxForca.poca(self, Vector2(x_pe, chao + 1.0), 24.0 + 26.0 * f, c[2], 0.5 * (1.0 - kc) * (0.5 + f * 0.5))
			if f > 0.45:
				var rr := (14.0 + 62.0 * f * (1.0 - pow(1.0 - kc, 2.0)))
				FxEsp.anel(self, Vector2(x_pe, chao), rr, rr * 0.17, 18, c[3] if kc < 0.4 else c[1], 0.0, 2 if kc < 0.35 else 1)

## fundo escuro por três quadros: o golpe forte "acende" (fica atrás dos lutadores)
class Escuro extends Node2D:
	var t := 0.0
	func _process(dt: float) -> void:
		t += dt
		if t >= 0.14: queue_free(); return
		queue_redraw()
	func _draw() -> void:
		draw_rect(Rect2(-500, -400, 1000, 460), Color(0.04, 0.02, 0.09, 0.42 * (1.0 - t / 0.14)))

static func impacto(pai: Node, l: Lutador, alvo: Lutador, ponto: Vector2, dano: float, dir: int) -> void:
	if pai == null or Particulas.desligado or dano < 20.0: return
	for lado in [false, true]:
		var n := Impacto.new(); n.c = tons(cor_de(l)); n.dir = dir; n.f = clampf((dano - 25.0) / 105.0, 0.12, 1.0); n.frente = lado
		n.position = ponto.round(); n.chao = -n.position.y; n.x_pe = alvo.position.x - n.position.x; n.z_index = 22 if lado else 8
		pai.add_child(n)
	if dano >= 105.0:
		var e := Escuro.new(); e.position = Vector2(ponto.x, 0.0); e.z_index = -1
		pai.add_child(e)

# ================================================================ trilha de rachadura no chão (Morrowen)
class Trilha extends Node2D:
	var ate := 100.0
	var pal: Array
	var t := 0.0
	func _process(dt: float) -> void:
		t += dt
		if t >= 0.8: queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var lado := signf(ate); var comp := absf(ate); var foi := comp * minf(1.0, t / 0.16); var x := 0.0; var i := 0
		while x < foi:
			var ab := (x / comp); var some := clampf((t - 0.35 - ab * 0.25) / 0.2, 0.0, 1.0)
			var y := roundf((FxEsp.h(i) - 0.5) * 4.0)
			if some < 1.0:
				var h := (3.0 + FxEsp.h(i + 9) * 5.0) * (1.0 - some) * (1.4 if foi - x < 14.0 else 0.8)
				FxEsp.r(self, x * lado - 2, y - h - 1, 5, h + 3, FxEsp.T)
				FxEsp.r(self, x * lado - 1, y - h, 3, h + 1, pal[2] if i % 2 else pal[1])
				FxEsp.r(self, x * lado - 1, y - h, 1, h, pal[3])
				if i % 3 == 0: FxEsp.r(self, x * lado + 1, y - h - 2, 2, 2, FxEsp.PAL["seiva"][3])
			x += 5.0; i += 1

static func trilha(pai: Node, de_x: float, ate_x: float) -> void:
	if pai == null: return
	var n := Trilha.new(); n.position = Vector2(roundf(de_x), 1.0); n.ate = ate_x - de_x; n.pal = FxEsp.PAL["casca"]; n.z_index = 9
	if absf(n.ate) > 12.0: pai.add_child(n)
