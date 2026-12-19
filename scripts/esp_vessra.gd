extends RefCounted
## (18/12) Vessra: Chamado da Duna e Nado na Areia, como no plano (docs/especiais_reimaginados.txt) e nos GIFs.
## Tudo da Vessra fica aqui para não mexer no código dos outros lutadores. Quem chama:
##   especiais.gd       batidas() no lançador da "duna"; nado_entra/nado_afunda/nado_sai/nado_ar no _subterraneo
##   objeto_especial.gd duna_carrega() na fase "sobe" do Devorador
##   fx_especiais.gd    duna_onda(), devorador() e leque_frente() (os desenhos que já tinham nome lá)
## Os desenhos são pixel art feitos com retângulos e polígonos (contorno escuro, poucos tons), um nó por efeito.
## Grãos de areia soltos por especial: ~35 no pior quadro (o limite pedido é 40).

const H_VERME := 150.0      # altura do Devorador em px de tela (a Vessra tem ~96 px)
const GULA := [Color8(122, 54, 46), Color8(84, 30, 34), Color8(44, 12, 22), Color8(16, 4, 12)]
const DENTE := [Color8(240, 226, 186), Color8(200, 176, 132), Color8(128, 104, 78)]

static func _a() -> Array: return FxEsp.PAL["areia"]
static func _cr() -> Array: return FxEsp.PAL["cristal"]

# ================================================================ efeito próprio (nó que se apaga sozinho)
class FxV extends Node2D:
	var nome := ""
	var t := 0.0
	var vida := 0.4
	var p := {}
	var S: Script           # este arquivo (a classe interna não enxerga as funções estáticas de fora)
	func _process(dt: float) -> void:
		t += dt
		if t >= vida:
			queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var k := clampf(t / vida, 0.0, 1.0)
		match nome:
			"batida": S.desenha_batida(self, t, k, p)
			"mergulho": S.desenha_mergulho(self, t, k)
			"jatos": S.desenha_jatos(self, t, k)

static func _fxv(l: Lutador, nome: String, pos: Vector2, vida: float, p: Dictionary = {}, z := 21) -> Node2D:
	var pai: Node = l.camada_fx if l.camada_fx else l.get_parent()
	if pai == null: return null
	var n := FxV.new()
	n.nome = nome; n.vida = vida; n.p = p
	n.S = load("res://scripts/esp_vessra.gd")
	n.position = pos.round(); n.z_index = z
	n.scale.x = 1.0 if l.olhando >= 0 else -1.0
	n.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pai.add_child(n)
	return n

# ================================================================ CHAMADO DA DUNA: três batidas
## Usa o "special" que já existe: o quadro 6 é a adaga cravada no chão e o 5 é o braço meio erguido. A 1ª batida
## vem da adaga erguida (quadros 0-6); a 2ª e a 3ª voltam ao quadro 5 e descem de novo. Só depois da 3ª o lançador
## solta a onda (devolve false). Saída ~0,63 s, quase igual aos 0,62 s de antes.
static func batidas(l: Lutador, dt: float) -> bool:
	# (v3) o special novo já tem as 3 batidas da adaga (quadros 2, 4 e 6): só marca cada uma ao passar
	var ef := l.ef
	var b := int(ef.get("vb", -1))
	if b >= 3: return false
	var bt := l.boneco
	if b < 0:
		ef["vb"] = 0; ef["va0"] = bt.vel
		bt.vel = 0.8
		b = 0
	var marcas := [2.05, 4.05, 6.05]
	if bt.t >= float(marcas[b]) / bt.fps:
		b += 1; ef["vb"] = b
		_batida(l, b)
		if b >= 3:
			bt.vel = float(ef["va0"])
			return false
	return true

static func _batida(l: Lutador, n: int) -> void:
	_fxv(l, "batida", Vector2(l.position.x + l.olhando * 29.0, 0.0), 0.32, {"forte": n == 3})
	Som.tocar("queda", -15.0 + n * 3.0, 0.0)
	var m = l.main_ref
	if m: m.tremor = maxf(m.tremor, 0.05 + n * 0.03); m.tremor_forca = maxi(m.tremor_forca, 1)

## a adaga bate: anel de choque achatado no chão, rachadura e areia pulando
static func desenha_batida(ci: CanvasItem, t: float, k: float, p: Dictionary) -> void:
	var a := _a()
	var forte: bool = p.get("forte", false)
	var esc := 1.35 if forte else 1.0
	var al := 1.0 - k
	var rx := (5.0 + k * 20.0) * esc
	FxEsp.anel_tracejado(ci, Vector2(0, -1), rx, rx * 0.24, 14, Color(a[3], al), 0.2)
	FxEsp.anel_tracejado(ci, Vector2(0, -1), rx * 0.6, rx * 0.15, 10, Color(a[4], al), 0.0)
	for s in [-1, 1]:   # rachadura curta
		FxEsp.lin(ci, Vector2(0, 0), Vector2(s * 5.0 * esc, 1), FxEsp.T)
		FxEsp.px(ci, s * (6.0 * esc), 1, FxEsp.T)
	FxEsp.pontilhado(ci, int(-8 * esc), -5, int(16 * esc), 4, Color(a[2], al * 0.8), int(t * 30.0) % 2)
	var n := 9 if forte else 6
	for i in n:
		var vx := (-1.0 + 2.0 * FxEsp.h(i)) * 70.0 * esc
		var vy := (90.0 + FxEsp.h(i + 7) * 70.0) * esc
		var y := -vy * t + 360.0 * t * t
		if y > 0.0: continue
		FxEsp.r(ci, vx * t, y, 2, 2, FxEsp.T)
		FxEsp.px(ci, vx * t, y, a[4] if i % 2 else a[3])

# ================================================================ CHAMADO DA DUNA: o Devorador
## o objeto chama isto em toda a fase "sobe": guarda o tempo da fase (para a areia que espirra) e, se o
## Devorador abocanhou o oponente, leva ele na boca até o alto e o arremessa para longe da Vessra.
static func duna_carrega(o, a: Lutador) -> void:
	var p: Dictionary = o.p
	p["ts"] = float(o.t_fase)
	if not p.get("boca", false): return
	if a == null or not is_instance_valid(a) or a.estado != "queda":
		p["boca"] = false; return
	var dir := float(o.dir)
	if float(o.t_fase) < 0.3:
		var k := clampf(float(o.t_fase) / 0.24, 0.0, 1.0)
		var alt := H_VERME * sin(k * PI * 0.5)
		a.position = Vector2(o.position.x + dir * (_cx(1.0, float(o.tempo)) + 2.0), minf(-4.0, -alt + 36.0))
		a.vel = Vector2.ZERO
	else:
		p["boca"] = false; p["solta"] = float(o.tempo)
		a.vel = Vector2(dir * 120.0, -240.0)

## centro do corpo na altura f (0 = chão, 1 = cabeça): ondula pouco, como um corpo pesado
static func _cx(f: float, t: float) -> float:
	return f * 6.0 + sin(f * 3.4 + t * 3.2) * 4.0 * f

## onda que corre por baixo da areia até o oponente: crista com luz e contorno, sombra pontilhada, ondulações
## que ficam para trás e um brilho roxo de cristal (o que vem por baixo)
static func duna_onda(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a := _a()
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(float(p.get("dir", 1)), 1.0))
	var hh := 9.0 + sin(t * 22.0) * 1.0
	for s in 31:
		var f := float(s) / 30.0
		var c := sin(f / 0.62 * PI * 0.5) if f < 0.62 else cos((f - 0.62) / 0.38 * PI * 0.5)
		var x := -17.0 + s
		var y := -roundf(pow(maxf(c, 0.0), 0.8) * hh)
		FxEsp.px(ci, x, y - 1, FxEsp.T)
		FxEsp.r(ci, x, y, 1, -y + 1, a[2])
		FxEsp.px(ci, x, y, a[4] if f > 0.4 and f < 0.7 else a[3])
		if f < 0.5 and (s + int(t * 24.0)) % 2 == 0 and y < -3: FxEsp.px(ci, x, y + 2, a[1])
	FxEsp.r(ci, -18, 0, 37, 1, a[1])
	if int(t * 12.0) % 3 != 0: FxEsp.px(ci, 2, -hh + 2, _cr()[3])
	for j in 3:   # ondulações deixadas para trás
		var xr := -24.0 - j * 9.0 - fposmod(t * 30.0, 9.0)
		for i in 6 - j: FxEsp.px(ci, xr + i, -1 - (1 if i > 0 and i < 5 - j else 0), a[2] if j else a[3])
	for i in 5:   # areia que espirra na frente
		var u := fposmod(t * 3.5 + FxEsp.h(i), 1.0)
		FxEsp.px(ci, 13.0 + u * 14.0, -hh * 0.6 - sin(u * PI) * 10.0, a[4] if i % 2 else a[3])
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## p.fase "funil"|"sobe"|"desce", p.k (0..1 na fase), p.ts (tempo na fase sobe), p.dir
static func devorador(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a := _a()
	var fase: String = p.get("fase", "funil")
	var k := float(p.get("k", 0.0))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(float(p.get("dir", 1)), 1.0))
	if fase == "funil":
		_funil(ci, t, k)
		ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var alt := H_VERME * (sin(k * PI * 0.5) if fase == "sobe" else cos(k * PI * 0.5))
	var ts := float(p.get("ts", 0.0)) if fase == "sobe" else 0.5
	if fase == "sobe" or k < 0.75: _rajadas(ci, t, 1.0 if fase == "sobe" else 1.0 - k / 0.75)
	if alt >= 3.0:
		# anéis de baixo para cima (o de cima cobre a borda do de baixo, como placas sobrepostas)
		var n := int((alt - 28.0) / 9.0) + 2
		for ii in n:
			var i := n - 1 - ii
			var y := -alt + 32.0 + i * 9.0
			if y > 2.0 or y < -alt + 20.0: continue
			var fb := clampf(1.0 - i * 9.0 / H_VERME, 0.0, 1.0)
			_anel_corpo(ci, _cx(fb, t), y, 21.0 + minf(i, 8) * 0.85 + (FxEsp.h(i + 90) - 0.5) * 1.6, i)
		var abre := 1.0
		if fase == "sobe": abre = clampf(k * 1.6, 0.0, 1.0)
		else: abre = maxf(0.0, 1.0 - k * 3.0)
		if p.has("solta"): abre = minf(abre, 0.35 + clampf((t - float(p["solta"])) * 4.0, 0.0, 0.5))
		_cabeca(ci, Vector2(_cx(1.0, t), -alt + 14.0), abre, t)
		if fase == "sobe" or k < 0.4:   # areia escorrendo do corpo
			for i in 7:
				var yy := -alt + 28.0 + fposmod(t * 90.0 + i * 23.0, maxf(alt - 30.0, 1.0))
				FxEsp.px(ci, _cx(1.0, t) + (-18.0 + FxEsp.h(i) * 36.0), yy, a[3] if i % 2 else a[4])
	_colar(ci, t, 1.0 - (clampf((k - 0.7) / 0.3, 0.0, 1.0) if fase == "desce" else 0.0))
	if fase == "sobe" and ts < 0.42: _erupcao(ci, ts)
	if fase == "desce" and k > 0.55:   # cristais afundando por último (como no GIF)
		for i in 3:
			_cristal(ci, Vector2(6 + i * 7, -1 + (k - 0.55) * 14.0), Vector2(0.5, -1).normalized(), 9.0 - i * 2.0, 2.5, i)
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## o chão afunda num funil: anéis achatados girando para dentro e grãos escorregando para o centro
static func _funil(ci: CanvasItem, t: float, k: float) -> void:
	var a := _a()
	var rx := 30.0 * (0.55 + 0.45 * k)
	var ry := rx * 0.26
	FxEsp.poli(ci, _elipse(Vector2(0, 0), rx + 2, ry + 1), FxEsp.T)
	FxEsp.poli(ci, _elipse(Vector2(0, 0), rx, ry), a[1])
	FxEsp.poli(ci, _elipse(Vector2(0, 0.5), rx * 0.66, ry * 0.62), a[0])
	FxEsp.poli(ci, _elipse(Vector2(0, 1), rx * 0.3, ry * 0.3), FxEsp.T)
	FxEsp.anel_tracejado(ci, Vector2(0, 0), rx * 0.84, ry * 0.8, 16, a[3], t * 4.0)
	FxEsp.anel_tracejado(ci, Vector2(0, 0.5), rx * 0.55, ry * 0.5, 12, a[2], -t * 6.0)
	for i in 16:   # crista da borda (luz em cima, contorno embaixo)
		var an := PI + PI * i / 15.0
		FxEsp.px(ci, cos(an) * rx, sin(an) * ry - 1, a[4] if i % 3 else a[3])
	for i in 8:
		var an := TAU * FxEsp.h(i + 3)
		var u := fposmod(t * 2.2 + FxEsp.h(i), 1.0)
		FxEsp.px(ci, cos(an) * rx * (1.0 - u), sin(an) * ry * (1.0 - u) - 1, a[4])
	for i in 3:
		var x := -rx + 6 + i * rx * 0.8
		FxEsp.pontilhado(ci, int(x), int(-5 - FxEsp.h(i + int(t * 10.0)) * 4.0), 5, 3, a[3], i % 2)

## um anel de quitina: cilindro com as bordas arredondadas, luz à esquerda, sombra pontilhada à direita, a borda
## de baixo curva (fazendo sombra no anel de baixo), poros e, nas costas (+x), cristais roxos e um espinho de quitina
static func _anel_corpo(ci: CanvasItem, x: float, y: float, w: float, i: int) -> void:
	var a := _a()
	var x0 := roundf(x - w); var ww := roundf(w * 2.0)
	# costas: espinho de quitina (anéis ímpares) e dois cristais (todos), atrás do anel
	if i % 2 == 1:
		FxEsp.poli(ci, PackedVector2Array([Vector2(x0 + ww - 2, y - 3), Vector2(x0 + ww + 8, y - 8), Vector2(x0 + ww, y + 1)]), a[3], FxEsp.T)
	var tam := 12.0 + FxEsp.h(i + 3) * 6.0 + (3.0 if i % 2 == 0 else 0.0)
	var ang := -0.66 if i % 2 == 0 else -0.4
	_cristal(ci, Vector2(x0 + ww - 1, y - 1), Vector2(cos(ang), sin(ang)), tam, 3.5, i)
	if i % 2 == 0: _cristal(ci, Vector2(x0 + ww - 3, y - 3), Vector2(cos(-1.05), sin(-1.05)), tam * 0.6, 2.2, i + 11)
	else: _cristal(ci, Vector2(x0 + ww - 2, y + 2), Vector2(cos(-0.12), sin(-0.12)), tam * 0.55, 2.2, i + 11)
	# contorno arredondado e o recheio
	FxEsp.r(ci, x0 - 1, y - 3, ww + 2, 6, FxEsp.T)
	FxEsp.r(ci, x0, y - 4, ww, 8, FxEsp.T)
	FxEsp.r(ci, x0 + 1, y - 5, ww - 2, 10, FxEsp.T)
	FxEsp.r(ci, x0, y - 3, ww, 6, a[2])
	FxEsp.r(ci, x0 + 1, y - 4, ww - 2, 7, a[2])
	FxEsp.r(ci, x0 + 2, y - 4, ww - 4, 1, a[3])                            # borda de cima pegando luz
	FxEsp.r(ci, x0 + roundf(ww * 0.18), y - 3, roundf(ww * 0.28), 4, a[3])  # brilho do cilindro
	FxEsp.r(ci, x0 + roundf(ww * 0.24), y - 4, 4, 3, a[4])
	FxEsp.r(ci, x0, y - 2, 1, 4, a[1]); FxEsp.r(ci, x0 + 1, y - 3, 1, 5, a[1])   # aro escuro na borda
	FxEsp.pontilhado(ci, int(x0 + ww * 0.62), int(y - 3), int(ww * 0.34), 5, a[1], i % 2)
	FxEsp.r(ci, x0 + ww - 2, y - 3, 1, 5, a[1]); FxEsp.r(ci, x0 + ww - 1, y - 2, 1, 4, a[0])
	FxEsp.r(ci, x0 + 2, y + 2, ww - 4, 2, a[1])                            # parte de baixo da placa, curva
	FxEsp.r(ci, x0 + roundf(ww * 0.22), y + 3, roundf(ww * 0.56), 1, a[0])
	for j in 2:   # poros e sulcos (os mesmos no mesmo anel: sobem junto com o corpo)
		var xp := x0 + 4.0 + FxEsp.h(i * 3 + j) * (ww - 10.0)
		FxEsp.px(ci, xp, y - 1 + j, a[1]); FxEsp.px(ci, xp + 1, y - 1 + j, a[0] if j else a[1])

## cristal do estilhaço: lasca facetada com uma face clara, contorno roxo escuro e brilho na ponta
static func _cristal(ci: CanvasItem, base: Vector2, d: Vector2, comp: float, larg: float, i: int) -> void:
	var cr := _cr()
	var nm := Vector2(-d.y, d.x)
	var tip := base + d * comp
	var m1 := base + d * comp * 0.62 - nm * larg * 0.9
	var m2 := base + d * comp * 0.62 + nm * larg * 0.9
	FxEsp.poli(ci, PackedVector2Array([base - nm * larg, m1, tip, m2, base + nm * larg]), cr[2], FxEsp.T)
	FxEsp.poli(ci, PackedVector2Array([base + nm * (larg - 1.0), m2 - nm, tip - d]), cr[1])
	FxEsp.poli(ci, PackedVector2Array([base - nm * (larg - 1.0), m1 + nm, tip - d]), cr[3])
	FxEsp.px(ci, (tip - d * 2.0).x, (tip - d * 2.0).y, cr[4])
	if i % 3 == 0: FxEsp.px(ci, (base + d * comp * 0.35).x, (base + d * comp * 0.35).y, cr[4])

## cabeça: o corpo se alarga num sino de quitina e a boca fica no topo, virada para a câmera. É a boca de um bicho
## de verdade: placas de lábio grossas em volta, garganta que escurece para dentro e fileiras de dentes pequenos e
## curvos apontando para dentro (nada de dentes grandes de desenho animado), com as mandíbulas laterais em gancho.
## Fechada (abre ~0), as placas se juntam numa cúpula com as emendas marcadas.
static func _cabeca(ci: CanvasItem, hc: Vector2, abre: float, t: float) -> void:
	var a := _a()
	# mandíbulas atrás da cabeça: foice grossa que abre para os lados e fecha em gancho, com serrilha por dentro
	for s in [-1.0, 1.0]:
		var base := hc + Vector2(s * 21.0, 6.0)
		var pts := []
		for u in 7:
			var f := float(u) / 6.0
			pts.append(base + Vector2(s * (4.0 + 11.0 * abre) * sin(f * PI * 0.85) - s * 8.0 * f * f, -f * (22.0 + 6.0 * abre)))
		for u in 6: FxEsp.lin(ci, pts[u], pts[u + 1], FxEsp.T, 6 if u < 3 else (4 if u < 5 else 3))
		for u in 6: FxEsp.lin(ci, pts[u], pts[u + 1], a[2] if u < 4 else a[1], 4 if u < 3 else (2 if u < 5 else 1))
		for u in 4: FxEsp.lin(ci, pts[u] + Vector2(s, 0), pts[u + 1] + Vector2(s, 0), a[3])
		for u in [2, 3, 4]: FxEsp.px(ci, pts[u].x - s * 2.0, pts[u].y + 1, DENTE[1])   # serrilha
		FxEsp.r(ci, pts[2].x - 1, pts[2].y, 3, 1, a[0])                                   # junta
		FxEsp.px(ci, pts[6].x, pts[6].y, FxEsp.T)
	# sino: dois anéis que se alargam até a boca
	_anel_corpo(ci, hc.x, hc.y + 12.0, 23.0, 1)
	_anel_corpo(ci, hc.x, hc.y + 4.0, 25.0, 2)
	var m := hc + Vector2(0, -2)
	var rx := 20.0; var ry := 11.0
	if abre > 0.25:
		var g := lerpf(0.55, 1.0, abre)
		# placas do lábio de trás: blindagem grossa e baixa, do mesmo tom do corpo (atrás da boca)
		for j in 5:
			var an := PI + PI * (j + 0.5) / 5.0
			var b0 := m + Vector2(cos(an - 0.3) * rx, sin(an - 0.3) * ry)
			var b1 := m + Vector2(cos(an + 0.3) * rx, sin(an + 0.3) * ry)
			var c := (b0 + b1) * 0.5
			var out := Vector2(cos(an) * (2.0 + 2.0 * abre), -3.0 - 1.5 * abre)
			FxEsp.poli(ci, PackedVector2Array([b0 + Vector2(0, 2), b1 + Vector2(0, 2), b1 + out * 0.9, c + out, b0 + out * 0.9]), a[2], FxEsp.T)
			FxEsp.lin(ci, b0 + out * 0.9 + Vector2(1, 1), c + out + Vector2(0, 1), a[3])
		FxEsp.poli(ci, _elipse(m, rx + 1, ry + 1), FxEsp.T)
		FxEsp.poli(ci, _elipse(m, rx, ry), a[1])
		FxEsp.poli(ci, _elipse(m + Vector2(0, -0.5), rx * 0.88 * g, ry * 0.84 * g), GULA[0])
		FxEsp.poli(ci, _elipse(m + Vector2(0, -1), rx * 0.74 * g, ry * 0.68 * g), GULA[1])
		FxEsp.poli(ci, _elipse(m + Vector2(0, -1.5), rx * 0.58 * g, ry * 0.52 * g), GULA[2])
		FxEsp.poli(ci, _elipse(m + Vector2(0, -2), rx * 0.4 * g, ry * 0.34 * g), GULA[3])
		for j in 10:   # dobras da garganta descendo para o fundo
			var an := TAU * j / 10.0 + 0.3
			var q0 := m + Vector2(cos(an) * rx * 0.7 * g, sin(an) * ry * 0.64 * g)
			var q1 := m + Vector2(cos(an) * rx * 0.42 * g, -2.0 + sin(an) * ry * 0.36 * g)
			FxEsp.lin(ci, q0, q1, GULA[0] if sin(an) > 0.0 else GULA[1])
		_dentes(ci, m, rx * 0.88 * g, ry * 0.84 * g, 12, 3.0 + abre * 2.0, 0, t)
		_dentes(ci, m + Vector2(0, -1), rx * 0.6 * g, ry * 0.54 * g, 9, 2.2, 1, t)
		FxEsp.r(ci, m.x - rx + 3, m.y + ry - 1, rx * 2 - 6, 1, a[3])   # lábio da frente pegando luz
	else:   # fechada: cúpula de placas
		var top := m + Vector2(0, -11)
		var dome := PackedVector2Array([m + Vector2(-rx, 1), m + Vector2(-rx * 0.8, -5), m + Vector2(-rx * 0.4, -9), top,
			m + Vector2(rx * 0.4, -9), m + Vector2(rx * 0.8, -5), m + Vector2(rx, 1), m + Vector2(0, ry * 0.6)])
		FxEsp.poli(ci, dome, a[2], FxEsp.T)
		FxEsp.pontilhado(ci, int(m.x + 4), int(m.y - 7), int(rx * 0.8), 8, a[1], 0)
		for j in 5:
			var x := m.x - rx * 0.8 + j * rx * 0.4
			FxEsp.lin(ci, top + Vector2(0, 1), Vector2(x, m.y + 1), a[1])
		FxEsp.lin(ci, top + Vector2(-2, 2), m + Vector2(-rx * 0.6, -4), a[4])
		FxEsp.r(ci, m.x - 1, m.y - 3, 2, 4, GULA[3])

## fileira de dentes curvos que apontam para o centro da boca
static func _dentes(ci: CanvasItem, m: Vector2, rx: float, ry: float, n: int, comp: float, fila: int, t: float) -> void:
	for i in n:
		var an := TAU * i / n + fila * 0.22
		var q := m + Vector2(cos(an) * rx, sin(an) * ry)
		var dd := (m - q).normalized()
		var nm := Vector2(-dd.y, dd.x)
		var tip := q + dd * comp + nm * 0.8   # a ponta entorta para o lado: dente em gancho
		var c: Color = DENTE[fila] if sin(an) > -0.2 else DENTE[fila + 1]
		FxEsp.poli(ci, PackedVector2Array([q - nm * 1.8, q + nm * 1.8, tip]), c)
		FxEsp.px(ci, (q + nm * 1.2).x, (q + nm * 1.2).y, DENTE[2])
		FxEsp.px(ci, tip.x, tip.y, DENTE[2])

## colar de areia em volta do buraco (cobre a base do corpo); a = 1 cheio, 0 sumiu
static func _colar(ci: CanvasItem, t: float, al: float) -> void:
	if al <= 0.02: return
	var a := _a()
	var rx := 36.0 * (0.5 + 0.5 * al); var ry := 6.0 * (0.6 + 0.4 * al)
	FxEsp.poli(ci, _elipse(Vector2(0, 0), rx + 1, ry + 1), FxEsp.T)
	FxEsp.poli(ci, _elipse(Vector2(0, 0), rx, ry), a[2])
	FxEsp.poli(ci, _elipse(Vector2(0, 1.5), rx * 0.8, ry * 0.55), a[1])
	for i in 13:   # crista com torrões
		var an := PI + PI * i / 12.0
		var x := cos(an) * rx; var y := sin(an) * ry
		var bump := 1.0 + FxEsp.h(i + 20) * 2.0
		FxEsp.r(ci, x - 1, y - bump - 1, 3, 1, FxEsp.T)
		FxEsp.r(ci, x - 1, y - bump, 3, bump, a[3])
		FxEsp.px(ci, x, y - bump, a[4])
	FxEsp.pontilhado(ci, int(-rx), int(ry - 2), int(rx * 2), 2, a[1], int(t * 20.0) % 2)

## areia que estoura do chão quando ele sai (12 torrões em arco + poeira pontilhada)
static func _erupcao(ci: CanvasItem, ts: float) -> void:
	var a := _a()
	for i in 12:
		var vx := (-1.0 + 2.0 * FxEsp.h(i + 40)) * 140.0
		var vy := 150.0 + FxEsp.h(i + 50) * 170.0
		var x := vx * ts; var y := -vy * ts + 520.0 * ts * ts - 2.0
		if y > 0.0: continue
		var s := 3 if i % 3 == 0 else 2
		FxEsp.r(ci, x + 1, y + s, s, 1, FxEsp.T); FxEsp.r(ci, x + s, y + 1, 1, s - 1, FxEsp.T)
		FxEsp.r(ci, x, y, s, s, a[3] if i % 2 else a[2])
		FxEsp.px(ci, x, y, a[4])
		if s == 3: FxEsp.px(ci, x + 2, y, FxEsp.T)
	var al := clampf(1.0 - ts / 0.42, 0.0, 1.0)
	for s in [-1, 1]:
		FxEsp.pontilhado(ci, int(s * 22 - 12 + s * ts * 30.0), int(-14 - ts * 20.0), 24, 12, Color(a[3], al * 0.75), int(ts * 30.0) % 2)

## rajadas de areia cruzando a arena (riscos com cabeça clara e um rastro pontilhado)
static func _rajadas(ci: CanvasItem, t: float, al: float) -> void:
	var a := _a()
	for j in 7:
		var y := -14.0 - j * 15.0 - FxEsp.h(j + 60) * 6.0
		var x := -260.0 + fposmod(t * (380.0 + j * 25.0) + FxEsp.h(j) * 520.0, 520.0)
		var comp := 22.0 + FxEsp.h(j + 70) * 26.0
		FxEsp.r(ci, x - comp, y, comp, 1, Color(a[2], al * 0.8))
		FxEsp.r(ci, x - comp * 0.45, y, comp * 0.45, 1, Color(a[3], al))
		FxEsp.r(ci, x - 2, y - 1, 3, 1, Color(a[4], al))
		for i in 2: FxEsp.px(ci, x - comp - 4.0 - i * 5.0, y + (i % 2), Color(a[3], al * 0.6))

static func _elipse(c: Vector2, rx: float, ry: float, n := 16) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var an := TAU * i / n
		pts.append(c + Vector2(cos(an) * rx, sin(an) * ry))
	return pts

# ================================================================ NADO NA AREIA
## entra: agacha de vez (crouch_down) e, no meio, a areia espirra como água quando ela afunda
static func nado_entra(l: Lutador) -> void:
	l.boneco.t_max = -1.0
	l.tocar("crouch_down" if l.boneco.tem("crouch_down") else "crouch", 1.6, true)
	l.ef["v_splash"] = false

static func nado_afunda(l: Lutador) -> void:
	if not l.ef.get("v_splash", true) and l.tempo_estado >= 0.08:
		l.ef["v_splash"] = true
		_fxv(l, "mergulho", Vector2(l.position.x + l.olhando * 4.0, 0.0), 0.42)

## sai: chute que sobe (o joelho já armado, quadro ~2,6 do kick_front), um pulinho para fora da areia e o leque
## de jatos na frente dela, como no GIF (raios finos com vão entre eles, então ela continua visível)
static func nado_sai(l: Lutador) -> void:
	l.tocar("kick_front", 1.25, true)
	l.boneco.t = 2.6 / l.boneco.fps
	l.position.y = minf(l.position.y, -1.0)
	l.vel = Vector2(l.olhando * 30.0, -185.0)
	_fxv(l, "jatos", Vector2(l.position.x, 0.0), 0.5, {}, 21)

static func nado_ar(l: Lutador, dt: float) -> void:
	if l.position.y < 0.0 or l.vel.y < 0.0:
		Especiais._fisica_ar(l, dt)

## mergulho: poça de areia, coroa de espinhos de areia subindo e caindo, e a coluna pontilhada que a cobre
static func desenha_mergulho(ci: CanvasItem, t: float, k: float) -> void:
	var a := _a()
	var sobe := sin(clampf(k / 0.7, 0.0, 1.0) * PI)
	FxEsp.poli(ci, _elipse(Vector2(0, 0), 23, 5), FxEsp.T)
	FxEsp.poli(ci, _elipse(Vector2(0, 0), 22, 4), a[2])
	FxEsp.poli(ci, _elipse(Vector2(0, 0.5), 15, 2.5), a[1])
	if k < 0.45:   # coluna de areia que sobe e cobre o corpo enquanto ela some
		var al := 1.0 - k / 0.45
		var alt := 52.0 * minf(1.0, k * 6.0)
		var ab := alt * 0.5
		if k < 0.3:
			FxEsp.poli(ci, PackedVector2Array([Vector2(-11, 0), Vector2(-6, -ab), Vector2(6, -ab), Vector2(11, 0)]), a[2], FxEsp.T)
			FxEsp.r(ci, -5, -ab + 2, 3, ab - 3, a[3]); FxEsp.r(ci, -4, -ab + 1, 2, ab * 0.6, a[4])
			FxEsp.pontilhado(ci, 3, int(-ab + 2), 6, int(ab - 3), a[1], 0)
		FxEsp.pontilhado(ci, -8, int(-alt), 16, int(alt - ab + 1), Color(a[3], al), int(t * 30.0) % 2)
		FxEsp.pontilhado(ci, -5, int(-alt * 0.8), 10, int(alt * 0.8 - ab + 1), Color(a[2], al), (int(t * 30.0) + 1) % 2)
	for i in 9:
		var x := -20.0 + i * 5.0
		var hh := (16.0 + FxEsp.h(i) * 18.0) * sobe * (1.0 - absf(i - 4.0) * 0.07)
		if hh < 2.0: continue
		var lean := (x / 20.0) * 4.0
		FxEsp.poli(ci, PackedVector2Array([Vector2(x - 2, 0), Vector2(x + 2, 0), Vector2(x + lean, -hh)]), a[3], FxEsp.T)
		FxEsp.px(ci, x + lean * 0.5 - 1, -hh * 0.5, a[4])
		if k > 0.3:   # gota que se solta da ponta
			var u := (k - 0.3) / 0.7
			FxEsp.r(ci, x + lean * (1.0 + u), -hh - 6.0 * u + 30.0 * u * u, 2, 2, a[4] if i % 2 else a[3])

## leque de jatos: 11 raios da altura dela, que crescem rápido e depois viram areia caindo
static func desenha_jatos(ci: CanvasItem, t: float, k: float) -> void:
	var a := _a()
	var cresce := 1.0 - pow(1.0 - clampf(k / 0.1, 0.0, 1.0), 3.0)
	var desfaz := clampf((k - 0.5) / 0.5, 0.0, 1.0)
	for i in 11:
		var an := -PI * 0.5 + (i - 5) * 0.27 + (FxEsp.h(i + 5) - 0.5) * 0.08
		var d := Vector2(cos(an), sin(an))
		var nm := Vector2(-d.y, d.x)
		var comp := (46.0 + FxEsp.h(i) * 18.0 + (5 - absi(i - 5)) * 1.0) * cresce
		if comp < 3.0: continue
		var b := Vector2(0, 0) + d * 4.0
		if desfaz <= 0.0:
			var tip := b + d * comp
			var lg := 2.6 if i % 2 else 1.8
			FxEsp.poli(ci, PackedVector2Array([b - nm * lg, b + d * comp * 0.6 - nm * lg * 0.6, tip, b + d * comp * 0.6 + nm * lg * 0.6, b + nm * lg]), a[3], FxEsp.T)
			FxEsp.lin(ci, b + d * 3.0 - nm, b + d * comp * 0.7, a[4])
		else:   # o jato vira grãos que caem, de baixo para cima
			var ini := comp * desfaz * 0.8
			var j := ini
			while j < comp:
				var q := b + d * j + Vector2(0, desfaz * desfaz * 22.0 * (j / comp))
				FxEsp.px(ci, q.x, q.y, a[3] if int(j) % 4 < 2 else a[2])
				j += 2.0
	if k > 0.15:   # grãos que continuam voando das pontas
		var u := k - 0.15
		for i in 9:
			var an := -PI * 0.5 + (i - 4) * 0.34
			var v := 120.0 + FxEsp.h(i + 30) * 60.0
			var q := Vector2(cos(an) * (50.0 + v * u), sin(an) * (50.0 + v * u) + 260.0 * u * u)
			if q.y < 0.0: FxEsp.r(ci, q.x, q.y, 2, 2, a[4] if i % 2 else a[3])

## a explosão da frente (o "leque_areia" antigo): monte que estoura nos pés e torrões baixos em arco
static func leque_frente(ci: CanvasItem, k: float) -> void:
	var a := _a()
	var t := k * 0.45
	var esc := minf(1.0, k * 6.0) * (1.0 - clampf((k - 0.6) / 0.4, 0.0, 1.0))
	if esc > 0.02:
		FxEsp.poli(ci, _elipse(Vector2(0, -1), 18.0 * esc + 1.0, 5.0 * esc + 1.0), FxEsp.T)
		FxEsp.poli(ci, _elipse(Vector2(0, -1), 18.0 * esc, 5.0 * esc), a[2])
		FxEsp.poli(ci, _elipse(Vector2(0, -2), 12.0 * esc, 3.0 * esc), a[3])
		FxEsp.r(ci, -6.0 * esc, -5.0 * esc, 12.0 * esc, 1, a[4])
	for i in 10:
		var vx := (-1.0 + 2.0 * FxEsp.h(i + 80)) * 120.0
		var vy := 70.0 + FxEsp.h(i + 90) * 80.0
		var x := vx * t; var y := -vy * t + 500.0 * t * t - 2.0
		if y > 0.0: continue
		FxEsp.r(ci, x - 1, y - 1, 4, 4, FxEsp.T)
		FxEsp.r(ci, x, y, 2, 2, a[3] if i % 2 else a[4])
	FxEsp.pontilhado(ci, -20, -9, 40, 7, Color(a[3], 1.0 - k), int(t * 30.0) % 2)
