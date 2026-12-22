extends RefCounted
## (18/12, correção) Os dois especiais da Ysolde, desenhados por código em pixel art (docs/especiais_reimaginados.txt e
## os GIFs de conceito). Tudo pensado na câmera lateral do jogo a 480x270, com a Ysolde de ~110 px de altura:
##   Grade do Juramento  portão rúnico de ~48x96 px (moldura, arco, orbe, barras e fileiras de contas), que desce de
##                       um anel de runas aceso no alto enquanto ela se prepara; ao sumir vira pó de runa que sobe.
##   Selo do Portão      ela traça anéis tracejados na frente da mão, o selo (disco escuro de ~40 px com anel de runas
##                       e o símbolo do portão) sai da mão da frente e deixa um rastro largo; no impacto, clarão branco
##                       e um anel de runas que se abre.
## Usado por fx_especiais.gd (desenhos), objeto_especial.gd (passo/acerto) e especiais.gd (preparação e lançamento).
## Sem nós extras: os efeitos são FxEsp.EfeitoCod (um nó cada, apagado no fim da vida) e no máximo ~40 "partículas"
## desenhadas por efeito.

const R_SELO := 20.0          # raio do selo na tela (40 px de diâmetro, ~0,36 da altura dela, como no GIF)
const GRADE_MEIA := 24.0      # meia largura do portão (48 px, ~0,44 da altura dela)
const GRADE_QUEDA := 28.0     # quanto o portão cai do anel até o chão (px)
const ANEL_ACIMA := 30.0      # o anel de runas fica isto acima do topo do portão

# ================================================================ ganchos de jogo
## começo do especial (o Lutador já tocou "special"): prepara o anel da Grade ou o traçado do Selo
static func iniciar(l: Lutador, vel: float) -> void:
	var espera := maxf(0.08, l.t_lancar / maxf(0.1, vel))   # segundos reais até o "lancar"
	var pai: Node = l.camada_fx if l.camada_fx else l.get_parent()
	var f: FxEsp.EfeitoCod = null
	match l.esp.get("tipo", ""):
		"grade":
			var x := l.ponto_saida().x
			f = FxEsp.tocar(pai, "grade_anel", Vector2(x, -96.0 - ANEL_ACIMA), l.olhando, espera + 0.05, {})
		"selo":
			# o selo nasce na mão da frente no quadro do lançamento: o traçado fica nesse ponto desde já
			var a := l.boneco.anim_de("special")
			var desl := Vector2(l.olhando * 40.0, -84.0)
			if not a.is_empty():
				var m := Sprites.osso(a, l.t_lancar, l.boneco.fps, l.osso_lancar)
				var s = l.esp.get("saida", [0, 0])
				var w: Vector2 = l.boneco.global_transform * Vector2(m.x * l.olhando * l.ppm, -m.y * l.ppm)
				desl = w + Vector2(l.olhando * float(s[0]), float(s[1])) - l.position
			f = FxEsp.seguir(pai, "selo_traco", l, "", espera + 0.03, {"quem": l, "osso": l.osso_lancar}, desl)
	if f:
		l.ef["ys_fx"] = f
		(l.ef.get_or_add("fx", []) as Array).append(f)   # Especiais.limpar apaga se ela apanhar antes

## no quadro "lancar": o anel/traçado passa a ser desenhado pelo próprio objeto
static func ao_lancar(l: Lutador) -> void:
	var f = l.ef.get("ys_fx")
	if f != null and is_instance_valid(f): f.queue_free()
	l.ef.erase("ys_fx")

## selo em voo: distância (para o rastro) e a descida suave da altura da mão para a do peito
static func passo_selo(o: ObjEsp, dt: float) -> void:
	o.p["dist"] = absf(o.position.x - o.x_ini)
	if o.esp.has("y_voo"):
		o.position.y = move_toward(o.position.y, float(o.esp["y_voo"]), 90.0 * dt)

## grade: lê derruba_no_ar, clarão ao pousar, tempo da fase (para o anel e as runas do chão) e o pó ao sumir
static func passo_grade(o: ObjEsp, dt: float) -> void:
	var a: Lutador = o._alvo()
	if o.esp.get("derruba_no_ar", false):
		# a descida derruba só quem está no ar; quem está de pé fica atordoado e é empurrado
		o.golpe["derruba"] = a != null and (a.no_ar() or a.position.y < -2.0)
	if o.fase == "some" and not o.p.has("po"):
		o.p["po"] = true
		if o.get_parent(): FxEsp.tocar(o.get_parent(), "grade_po", o.position, o.dir, 0.55, {"alt": float(o.p.get("alt", 96.0))})
	o.p["tf"] = o.t_fase

## a descida acertou: o corte branco em arco do lado de quem levou
static func grade_acertou(o: ObjEsp, alvo: Node2D) -> void:
	if o.get_parent() == null: return
	var lado := 1 if alvo.position.x >= o.position.x else -1
	FxEsp.tocar(o.get_parent(), "grade_corte", Vector2(o.position.x + lado * 12.0, -36.0), lado, 0.24, {})

## deslocamento vertical do portão durante a descida (o mesmo no desenho e na caixa)
static func grade_oy(p: Dictionary) -> float:
	if p.get("fase", "pe") != "desce": return 0.0
	var k := float(p.get("k", 1.0))
	return -(1.0 - k * k) * GRADE_QUEDA

# ================================================================ desenho
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float) -> void:
	match nome:
		"selo": selo(ci, t, p)
		"grade": grade(ci, t, p)
		"selo_traco": _selo_traco(ci, t, p, k)
		"selo_impacto": _selo_impacto(ci, k)
		"grade_anel": _grade_anel(ci, t, k)
		"grade_corte": _grade_corte(ci, k)
		"grade_po": _grade_po(ci, p, k)

static func _a(c: Color, a: float) -> Color:
	return Color(c.r, c.g, c.b, c.a * a)

## disco "de pixel" (linhas horizontais inteiras)
static func _disco(ci: CanvasItem, cx: float, cy: float, rad: float, cor: Color) -> void:
	var ri := int(rad)
	for dy in range(-ri, ri + 1):
		var w := floorf(sqrt(maxf(0.0, rad * rad - dy * dy)) + 0.25)
		FxEsp.r(ci, cx - w, cy + dy, w * 2.0 + 1.0, 1, cor)

## arco tracejado de uma elipse, só a fração "prog" (o traçado), girando
static func _arco(ci: CanvasItem, c: Vector2, rx: float, ry: float, n: int, cor: Color, giro: float, prog := 1.0, sombra := Color(0, 0, 0, 0), larg := 1) -> void:
	var m := int(ceilf(n * clampf(prog, 0.0, 1.0)))
	for i in m:
		if i % 2 == 1: continue
		var a0 := giro + TAU * i / n; var a1 := giro + TAU * (i + 1) / n
		var p0 := c + Vector2(cos(a0) * rx, sin(a0) * ry); var p1 := c + Vector2(cos(a1) * rx, sin(a1) * ry)
		if sombra.a > 0.0: FxEsp.lin(ci, p0 + Vector2(0, larg), p1 + Vector2(0, larg), sombra, larg)
		FxEsp.lin(ci, p0, p1, cor, larg)

## o símbolo do portão (frontão em arco, quatro colunas e degrau), centrado em c; tam 1 = 13 px de largura
static func _simbolo(ci: CanvasItem, c: Vector2, cor: Color, sombra: Color) -> void:
	var x := c.x; var y := c.y
	FxEsp.r(ci, x - 3, y - 7, 7, 1, cor)
	FxEsp.r(ci, x - 5, y - 6, 11, 1, cor)
	FxEsp.r(ci, x - 6, y - 5, 13, 1, cor)
	FxEsp.r(ci, x - 7, y - 4, 15, 2, sombra)
	FxEsp.r(ci, x - 6, y - 4, 13, 1, cor)
	for cx in [-6, -2, 1, 5]:
		FxEsp.r(ci, x + cx, y - 2, 2, 7, cor)
		FxEsp.r(ci, x + cx + 1, y - 2, 1, 7, sombra)
	FxEsp.r(ci, x - 7, y + 5, 15, 1, cor)
	FxEsp.r(ci, x - 8, y + 6, 17, 1, sombra)
	FxEsp.px(ci, x, y - 6, Color(1, 1, 1))

# ---------------------------------------------------------------- Selo do Portão
## o selo em voo: rastro largo de runas saindo para trás, disco escuro com anel de runas e o portão no meio
static func selo(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var T := FxEsp.T
	var R := R_SELO
	var rapido: bool = p.get("rapido", false)
	var dist := float(p.get("dist", 40.0))
	# rastro: até 30 traços que escorrem para trás, largos perto do selo e finos no fim (como o GIF)
	var comp := clampf(dist + 8.0, 10.0, 78.0 if rapido else 62.0)
	for i in 30:
		var u := fposmod(FxEsp.h(i) + t * (3.2 if rapido else 2.4), 1.0)     # 0 = colado no selo, 1 = fim do rastro
		var xx := -R + 3.0 - u * comp
		var meia := lerpf(R * 0.62, 2.0, u)
		var yy := (FxEsp.h(i + 31) * 2.0 - 1.0) * meia
		var cor: Color = c[3] if u < 0.25 else (c[2] if u < 0.6 else c[1])
		FxEsp.r(ci, xx, yy, 2.0 + FxEsp.h(i + 7) * 3.0, 1, cor)
	# miolo do rastro: faixa pontilhada que liga a mão ao selo (afina e escurece para trás)
	var fase_p := int(t * 30.0) % 2
	var xx2 := -R + 2.0
	while xx2 > -R - comp:
		var u3 := (-R + 2.0 - xx2) / comp
		var mm := int(lerpf(R * 0.42, 1.0, u3))
		var cc: Color = c[3] if u3 < 0.3 else (c[2] if u3 < 0.7 else c[1])
		for yy2 in range(-mm, mm + 1, 2):
			FxEsp.px(ci, xx2 + ((yy2 / 2 + fase_p) % 2), yy2, cc)
		xx2 -= 2.0
	for i in 8:   # faíscas brancas do estilhaço
		var u2 := fposmod(FxEsp.h(i + 60) + t * 2.0, 1.0)
		FxEsp.px(ci, -R - u2 * comp * 0.8, (FxEsp.h(i + 90) * 2.0 - 1.0) * lerpf(R * 0.5, 3.0, u2), c[4])
	# rápido: dois fantasmas do selo ficando para trás
	if rapido:
		for g in 2:
			var gx := -R * (0.9 + g * 0.75)
			_arco(ci, Vector2(gx, 0), R - 3 - g * 2, R - 3 - g * 2, 16, _a(c[2], 0.7 - g * 0.3), 0.3 * g)
	var giro := floorf(t * 14.0) * (TAU / 24.0)   # gira em degraus de pixel
	# disco: contorno escuro, aro lilás grosso, miolo escuro
	_disco(ci, 0, 0, R + 1.0, T)
	_disco(ci, 0, 0, R, c[2])
	_disco(ci, 0, 0, R - 2.0, Color8(40, 18, 78))
	_disco(ci, 0, 0, R - 9.0, Color8(26, 10, 52))
	# marcas do aro e runas girando no anel
	FxEsp.anel(ci, Vector2.ZERO, R - 3.0, R - 3.0, 24, c[4], giro, 1)
	for i in 8:   # marcas do juramento no anel: losangos e traços, girando
		var a2 := giro + TAU * i / 8.0
		var q := Vector2(cos(a2) * (R - 7.0), sin(a2) * (R - 7.0)).round()
		if i % 2 == 0:
			FxEsp.r(ci, q.x - 1, q.y - 2, 3, 5, c[1]); FxEsp.r(ci, q.x - 2, q.y - 1, 5, 3, c[1])
			FxEsp.r(ci, q.x, q.y - 1, 1, 3, c[4]); FxEsp.r(ci, q.x - 1, q.y, 3, 1, c[4])
		else:
			FxEsp.r(ci, q.x - 1, q.y - 1, 3, 3, c[3]); FxEsp.px(ci, q.x, q.y, Color(1, 1, 1))
	_arco(ci, Vector2.ZERO, R - 10.0, R - 10.0, 14, c[1], -giro)
	# o símbolo do portão, grande
	_simbolo(ci, Vector2(0, 0), c[4], c[1])
	# brilho de contorno (lê sobre os cenários escuros)
	_arco(ci, Vector2.ZERO, R + 2.0, R + 2.0, 20, _a(c[3], 0.8), giro * 0.5)
	# empurrão: clarão branco e onda no primeiro instante
	if t < 0.12:
		var q := t / 0.12
		for i in 10:      # estouro de runas saindo do aro (antes era um disco branco liso)
			var a3 := TAU * i / 10.0 + giro; var v3 := Vector2(cos(a3), sin(a3))
			FxEsp.lin(ci, v3 * (R + 1.0 + q * 6.0), v3 * (R + 9.0 * (1.0 - q) + q * 12.0), _a(c[4], 1.0 - q * 0.6), 2 if i % 2 else 1)
		_arco(ci, Vector2.ZERO, R - 4.0, R - 4.0, 24, c[4], -giro)
		FxEsp.anel(ci, Vector2.ZERO, R + 2.0 + q * 10.0, R + 2.0 + q * 10.0, 16, _a(c[4], 1.0 - q), 0.0, 1)

## a Ysolde traça o selo na frente da mão: três anéis tracejados que se fecham no selo
static func _selo_traco(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var T := FxEsp.T
	var R := R_SELO
	# brilho do estilhaço na mão
	var quem = p.get("quem")
	if quem != null and is_instance_valid(quem):
		var n2 := ci as Node2D
		var mao: Vector2 = (quem.posicao_osso(String(p.get("osso", "hand_l"))) - n2.position) * Vector2(n2.scale.x, 1.0)
		FxEsp.brilho(ci, mao.round(), 3 if int(t * 20.0) % 2 == 0 else 2, c[3], c[4])
		if k > 0.15:   # fio de runa ligando a mão ao traçado
			for i in 6:
				var q := fposmod(float(i) / 6.0 + t * 3.0, 1.0)
				FxEsp.px(ci, lerpf(mao.x, 0.0, q), lerpf(mao.y, 0.0, q) + sin(q * 9.0 + t * 20.0) * 2.0, c[3] if i % 2 else c[4])
	var fecha := clampf((k - 0.78) / 0.22, 0.0, 1.0)   # no fim os anéis se fecham no tamanho do selo
	var raios := [R + 10.0, R + 3.0, R - 5.0]
	for j in 3:
		var ini := 0.08 + j * 0.16
		var prog := clampf((k - ini) / 0.26, 0.0, 1.0)
		if prog <= 0.0: continue
		var rr: float = lerpf(raios[j], R - j * 3.0, fecha)
		var giro := (t * 3.0 if j % 2 == 0 else -t * 3.0) - PI * 0.5
		_arco(ci, Vector2.ZERO, rr, rr, 28 - j * 4, c[4] if j == 0 else c[3], giro, prog, T)
	if k > 0.5:
		var s := clampf((k - 0.5) / 0.25, 0.0, 1.0)
		if fecha > 0.0: _disco(ci, 0, 0, (R - 2.0) * fecha, _a(Color8(40, 18, 78), 0.85))
		if s > 0.4: _simbolo(ci, Vector2.ZERO, c[4] if s >= 1.0 else c[3], c[1])
		for i in 4:
			var a := t * 4.0 + TAU * i / 4.0
			FxEsp.runa(ci, cos(a) * (R - 6.0) - 1.0, sin(a) * (R - 6.0) - 2.0, i, _a(c[4], s))

## impacto: clarão branco com o portão dentro e um anel de runas que se abre e se apaga
static func _selo_impacto(ci: CanvasItem, k: float) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var T := FxEsp.T
	if k < 0.22:
		var q := k / 0.22
		var rr := lerpf(12.0, 18.0, q)
		_disco(ci, 0, 0, rr + 1.0, c[2])
		_disco(ci, 0, 0, rr, Color(1, 1, 1))
		_simbolo(ci, Vector2(0, 1), c[1], c[2])
		return
	var u := (k - 0.22) / 0.78
	var rr2 := lerpf(18.0, 36.0, 1.0 - pow(1.0 - u, 2.0))
	var cor: Color = Color(1, 1, 1) if u < 0.3 else (c[4] if u < 0.6 else c[3])
	var al := 1.0 - u * 0.85
	_arco(ci, Vector2.ZERO, rr2, rr2, 30, _a(cor, al), u * 1.5, 1.0, _a(T, al * 0.8))
	for i in 4:   # runas nos quatro cantos do anel
		var a := u * 1.5 + TAU * i / 4.0 + PI / 4.0
		FxEsp.runa(ci, cos(a) * rr2 - 1.0, sin(a) * rr2 - 2.0, i * 2 + 1, _a(c[4], al))
	for i in 14:  # runas soltas
		var a2 := TAU * i / 14.0 + FxEsp.h(i) * 0.6
		var d := 6.0 + u * (16.0 + FxEsp.h(i + 3) * 18.0)
		var cc: Color = c[4] if u < 0.4 else (c[3] if u < 0.75 else c[1])
		if i % 3 == 0: FxEsp.runa(ci, cos(a2) * d - 1.0, sin(a2) * d - 2.0 - u * 6.0, i, _a(cc, al))
		else: FxEsp.r(ci, cos(a2) * d, sin(a2) * d - u * 6.0, 2, 2 if i % 2 else 1, _a(cc, al))

# ---------------------------------------------------------------- Grade do Juramento
## anel de runas no alto (elipse vista quase de lado): k = 0..1 do traçado; acende e solta riscos para baixo
static func _anel_runas(ci: CanvasItem, cy: float, t: float, prog: float, al: float, riscos: float, desce_ate := 0.0) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var T := FxEsp.T
	var rx := GRADE_MEIA + 7.0; var ry := 6.0
	_arco(ci, Vector2(0, cy), rx - 5.0, ry - 2.0, 22, _a(c[2], al), PI * 0.5 - t * 2.0, prog, _a(T, al))
	_arco(ci, Vector2(0, cy), rx, ry, 30, _a(c[4], al), -PI * 0.5 + t * 1.5, prog, _a(T, al), 2)
	for i in 6:   # contas acesas e duas runas andando no anel
		var a := t * 1.5 + TAU * i / 6.0
		if fposmod(a + PI * 0.5 - t * 1.5, TAU) > TAU * prog: continue
		var q := Vector2(cos(a) * rx, cy + sin(a) * ry).round()
		if i % 3 == 0:
			FxEsp.r(ci, q.x - 2, q.y - 3, 5, 7, _a(T, al))
			FxEsp.runa(ci, q.x - 1, q.y - 2, i + 1, _a(c[4], al))
		else:
			FxEsp.r(ci, q.x - 2, q.y - 2, 5, 5, _a(T, al))
			FxEsp.brilho(ci, q, 2, _a(c[3], al), _a(Color(1, 1, 1), al))
	if riscos > 0.0:   # riscos tracejados caindo do anel
		var fim := desce_ate if desce_ate != 0.0 else cy + 24.0
		for i in 6:
			var x := -GRADE_MEIA + 4.0 + i * 8.0
			var y := cy + 3.0 + fposmod(t * 150.0 + i * 7.0, maxf(4.0, fim - cy - 3.0))
			FxEsp.r(ci, x, y, 1, 4, _a(c[4] if i % 2 else c[3], al * riscos))

## o anel aparece enquanto ela se prepara (o portão desce dele no quadro do lançamento)
static func _grade_anel(ci: CanvasItem, t: float, k: float) -> void:
	var prog := clampf(k / 0.55, 0.0, 1.0)
	_anel_runas(ci, 0.0, t, prog, 1.0, clampf((k - 0.55) / 0.3, 0.0, 1.0), ANEL_ACIMA - 4.0)
	if prog >= 1.0 and int(t * 12.0) % 3 == 0:
		FxEsp.brilho(ci, Vector2(-GRADE_MEIA - 6.0 + FxEsp.h(int(t * 12.0)) * 60.0, -1), 2, FxEsp.PAL["runa"][3], Color(1, 1, 1))

## o portão: grade de runas violeta de ~48x96 px. p: fase "desce"|"pe"|"some", k, alt, flash, tf
static func grade(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var alt := float(p.get("alt", 96.0))
	var fase: String = p.get("fase", "pe")
	var k := float(p.get("k", 1.0))
	var tf := float(p.get("tf", 0.0))
	var fl := float(p.get("flash", 0.0))
	var oy := grade_oy(p)
	var al := 1.0 - k if fase == "some" else 1.0
	var topo := oy - alt
	var anel_y := -alt - ANEL_ACIMA
	# anel no alto: aceso na descida, depois se fecha num risco branco e some
	if fase == "desce":
		_anel_runas(ci, anel_y, t, 1.0, 1.0, 1.0, topo)
	elif fase == "pe" and tf < 0.16:
		var q := tf / 0.16
		var c4: Color = c[4]
		FxEsp.r(ci, -(GRADE_MEIA + 7.0) * (1.0 - q), anel_y, (GRADE_MEIA + 7.0) * 2.0 * (1.0 - q) + 1.0, 1, _a(c4, 1.0 - q))
		_anel_runas(ci, anel_y, t, 1.0, 1.0 - q, 0.0)
	var pouso := 1.0 - clampf(tf / 0.16, 0.0, 1.0) if fase == "pe" else 0.0   # clarão ao bater no chão
	_portao(ci, oy, topo, t, maxf(fl, pouso * 0.75), al, fase)
	# pouso: runas correm pelo chão para os dois lados e uma linha acesa no pé do portão
	if fase == "pe" and tf < 0.3:
		var q2 := tf / 0.3
		FxEsp.r(ci, -GRADE_MEIA - 8.0 - q2 * 10.0, -1, (GRADE_MEIA + 8.0 + q2 * 10.0) * 2.0, 2, _a(c[3], 1.0 - q2))
		for i in 3:
			var d := GRADE_MEIA + 4.0 + q2 * (18.0 + i * 8.0)
			FxEsp.runa(ci, d - 1.0, -7.0 + i % 2, i, _a(c[4], 1.0 - q2))
			FxEsp.runa(ci, -d - 1.0, -7.0 + (i + 1) % 2, i + 3, _a(c[4], 1.0 - q2))
	# de pé: faíscas de runa subindo pelas barras e o orbe pulsando
	if fase == "pe":
		for i in 4:
			var bx := -15.0 + 6.0 * ((i * 2 + int(t * 7.0)) % 6)
			var by := oy - 4.0 - fposmod(t * 80.0 + i * 23.0, alt - 26.0)
			FxEsp.px(ci, bx, by, c[4])
		if int(t * 6.0) % 4 == 0: FxEsp.brilho(ci, Vector2(0, topo + 10), 6, _a(c[3], 0.9), Color(1, 1, 1))
	# segurou um projétil: o portão inteiro acende num contorno
	if fl > 0.0 and fase != "desce":
		FxEsp.anel(ci, Vector2(0, oy - alt * 0.5), GRADE_MEIA + 6.0 + fl * 6.0, alt * 0.56, 12, _a(c[4], fl))

static func _portao(ci: CanvasItem, oy: float, topo: float, t: float, fl: float, al: float, fase: String) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var T := _a(FxEsp.T, al)
	var W := GRADE_MEIA
	var claro: Color = _a(c[3].lerp(Color(1, 1, 1), fl), al)
	var brilho: Color = _a(c[4].lerp(Color(1, 1, 1), fl), al)
	var base: Color = _a(c[2].lerp(c[4], fl), al)
	var fundo: Color = _a(Color8(52, 22, 108).lerp(c[2], fl * 0.6), al * 0.95)
	var sombra: Color = _a(c[1], al)
	var y_lint := topo + 18.0          # verga (onde o arco apoia)
	var y_bx := oy - 3.0               # fim das barras (as pontas vão até o chão)
	# miolo escuro (quase sólido) e luneta do arco
	FxEsp.r(ci, -W + 5, y_lint, (W - 5) * 2.0, y_bx - y_lint, fundo)
	for xi in range(-int(W) + 3, int(W) - 2):
		var x := float(xi)
		var yo := topo + 14.0 - 14.0 * sqrt(maxf(0.0, 1.0 - pow(x / (W - 2.0), 2.0)))
		FxEsp.r(ci, x, yo + 3.0, 1, y_lint - yo - 3.0, fundo)
	# barras com fileiras de contas e runas
	var barras := [-15.0, -9.0, -3.0, 3.0, 9.0, 15.0]
	for bi in barras.size():
		var x: float = barras[bi]
		FxEsp.r(ci, x - 1, y_lint + 2, 3, y_bx - y_lint - 2, base.lerp(claro, 0.45))
		FxEsp.r(ci, x - 1, y_lint + 2, 1, y_bx - y_lint - 2, brilho)
		FxEsp.r(ci, x + 2, y_lint + 2, 1, y_bx - y_lint - 2, T)
		if fase != "some" or al > 0.4:   # pontas cravadas
			FxEsp.poli(ci, PackedVector2Array([Vector2(x - 2, y_bx), Vector2(x + 2, y_bx), Vector2(x, y_bx + 5)]), claro, T)
	for fy in [0.36, 0.68]:
		var yr: float = topo + (oy - topo) * float(fy)
		FxEsp.r(ci, -W + 5, yr - 1, (W - 5) * 2.0, 3, T)
		FxEsp.r(ci, -W + 5, yr, (W - 5) * 2.0, 1, base)
		for bi in barras.size():   # contas redondas nas barras
			var x2: float = barras[bi]
			FxEsp.r(ci, x2 - 2, yr - 3, 5, 7, T); FxEsp.r(ci, x2 - 3, yr - 2, 7, 5, T)
			FxEsp.r(ci, x2 - 1, yr - 2, 3, 5, brilho); FxEsp.r(ci, x2 - 2, yr - 1, 5, 3, brilho)
			FxEsp.px(ci, x2 + 1, yr + 1, claro); FxEsp.px(ci, x2, yr, _a(Color(1, 1, 1), al))
	# colunas (pilares) com capitel e base
	for lado in [-1.0, 1.0]:
		var x0: float = -W if lado < 0.0 else W - 6.0
		FxEsp.r(ci, x0, topo + 12.0, 6, oy - topo - 12.0, T)
		FxEsp.r(ci, x0 + 1, topo + 13.0, 4, oy - topo - 14.0, base.lerp(claro, 0.35))
		FxEsp.r(ci, x0 + 1, topo + 13.0, 1, oy - topo - 14.0, brilho)
		FxEsp.r(ci, x0 + 4, topo + 13.0, 1, oy - topo - 14.0, sombra)
		for j in 4:   # sulcos do pilar
			FxEsp.r(ci, x0 + 2, topo + 26.0 + j * 16.0, 2, 1, sombra)
		FxEsp.r(ci, x0 - 2, topo + 12.0, 10, 5, T)          # capitel
		FxEsp.r(ci, x0 - 1, topo + 13.0, 8, 3, claro)
		FxEsp.r(ci, x0 - 1, topo + 13.0, 8, 1, brilho)
		FxEsp.r(ci, x0 - 2, oy - 5.0, 10, 5, T)             # base
		FxEsp.r(ci, x0 - 1, oy - 4.0, 8, 3, claro)
	# arco (aduelas) por cima de tudo
	for xi2 in range(-int(W), int(W) + 1):
		var x3 := float(xi2)
		var yo2 := topo + 14.0 - 14.0 * sqrt(maxf(0.0, 1.0 - pow(x3 / W, 2.0)))
		FxEsp.r(ci, x3, yo2 - 1.0, 1, 6, T)
		FxEsp.r(ci, x3, yo2, 1, 4, claro)
		FxEsp.px(ci, x3, yo2, brilho)
		if xi2 % 6 == 0: FxEsp.px(ci, x3, yo2 + 3.0, T)    # juntas das aduelas
	# verga
	FxEsp.r(ci, -W + 4, y_lint - 1, (W - 4) * 2.0, 4, T)
	FxEsp.r(ci, -W + 5, y_lint, (W - 5) * 2.0, 2, claro)
	FxEsp.r(ci, -W + 5, y_lint, (W - 5) * 2.0, 1, brilho)
	# orbe branco na luneta
	_disco(ci, 0, topo + 9.0, 5.0, T)
	_disco(ci, 0, topo + 9.0, 4.0, claro)
	_disco(ci, -1, topo + 8.0, 3.0, _a(Color(1, 1, 1), al))
	FxEsp.px(ci, 2, topo + 11.0, base)

## o portão se desfaz: pó de runa subindo
static func _grade_po(ci: CanvasItem, p: Dictionary, k: float) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var alt := float(p.get("alt", 96.0))
	for i in 26:
		var x := -GRADE_MEIA + FxEsp.h(i) * GRADE_MEIA * 2.0
		var y := -FxEsp.h(i + 50) * alt - k * (20.0 + FxEsp.h(i + 9) * 30.0)
		var cor: Color = c[4] if FxEsp.h(i + 3) < 0.35 else (c[3] if FxEsp.h(i + 3) < 0.7 else c[2])
		var al := clampf(1.0 - k * (0.6 + FxEsp.h(i + 17) * 0.6), 0.0, 1.0)
		if i % 5 == 0: FxEsp.runa(ci, x - 1, y - 2, i, _a(cor, al))
		else: FxEsp.r(ci, x, y, 1, 1 if i % 2 else 2, _a(cor, al))

## corte em arco branco do lado de quem levou a grade
static func _grade_corte(ci: CanvasItem, k: float) -> void:
	var c: Array = FxEsp.PAL["runa"]
	var prog := clampf(k / 0.35, 0.0, 1.0)
	var al := 1.0 - clampf((k - 0.35) / 0.65, 0.0, 1.0)
	var n := 18
	for i in int(n * prog):
		var a := lerpf(-1.25, 1.25, float(i) / n)
		var a2 := lerpf(-1.25, 1.25, float(i + 1) / n)
		var p0 := Vector2(cos(a) * 12.0, sin(a) * 30.0); var p1 := Vector2(cos(a2) * 12.0, sin(a2) * 30.0)
		var larg := 1 + int(2.0 * cos(a) + 0.5)
		FxEsp.lin(ci, p0 + Vector2(-1, 0), p1 + Vector2(-1, 0), _a(c[3], al), larg + 1)
		FxEsp.lin(ci, p0, p1, _a(Color(1, 1, 1), al), larg)
	for i in 6:
		var a3 := lerpf(-1.0, 1.0, FxEsp.h(i + 40))
		var d := 16.0 + k * 22.0 * FxEsp.h(i + 2)
		FxEsp.px(ci, cos(a3) * d, sin(a3) * 30.0, _a(c[4], al))
