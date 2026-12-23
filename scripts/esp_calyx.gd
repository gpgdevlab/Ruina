extends RefCounted
## (18/12, correção) Especiais da Calyx: desenho e comportamento próprios, separados dos arquivos comuns.
## Os arquivos comuns só chamam estas funções (veja fx_especiais.gd, objeto_especial.gd e especiais.gd).
##   Amostra Viva     o braço de vidro estica (quadro do jab) e dispara a agulha-pipeta reta e rápida; o acerto
##                    suga uma gota roxa (a luz do oponente) que volta voando até o frasco do cinto.
##   Catalisador      com os 3 frascos cheios: três frascos (laranja, verde, roxo) vão em arco, um atrás do outro,
##                    e estouram em cadeia no oponente; o terceiro estouro derruba.
##   Espelho do Braço uma placa facetada quase do tamanho do corpo pende do braço de vidro, na frente dela. O golpe
##                    racha o vidro, ela chuta a placa e os cacos voam de volta (derrubam).
## Tudo desenhado olhando para a direita. Nos objetos (que não espelham o nó) o espelho vem de p["dir"].

const T := Color8(16, 8, 24)   # tinta do contorno (a mesma do FxEsp)
const CORES_FRASCO := ["ambar", "seiva", "cristal"]   # laranja, verde, roxo (a ordem da HUD)
const G_CATA := 520.0          # gravidade do arco do Catalisador (px/s²)
const ATRASO_CADEIA := 0.13    # s entre um estouro e o próximo

static func _pal(nome: String) -> Array:
	return FxEsp.PAL[nome]

## espelho para os objetos (o nó do ObjEsp não vira; o EfeitoCod vira sozinho e não manda "dir")
static func _virar(ci: CanvasItem, p: Dictionary) -> bool:
	var d := int(p.get("dir", 1))
	if d < 0:
		ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))
		return true
	return false

static func _desvirar(ci: CanvasItem, virou: bool) -> void:
	if virou: ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## preenche as linhas de um polígono convexo em xadrez (vidro meio transparente, à moda do pixel art)
static func _xadrez_poli(ci: CanvasItem, pts: PackedVector2Array, c: Color, fase := 0, passo := 2) -> void:
	var y0 := INF; var y1 := -INF
	for v in pts: y0 = minf(y0, v.y); y1 = maxf(y1, v.y)
	for y in range(int(ceilf(y0)), int(floorf(y1)) + 1):
		var xa := INF; var xb := -INF
		for i in pts.size():
			var a := pts[i]; var b := pts[(i + 1) % pts.size()]
			if (a.y <= y and b.y > y) or (b.y <= y and a.y > y):
				var x := a.x + (y - a.y) / (b.y - a.y) * (b.x - a.x)
				xa = minf(xa, x); xb = maxf(xb, x)
		if xa == INF: continue
		var xi := int(ceilf(xa))
		xi += posmod(xi + y + fase, passo)
		while xi <= int(floorf(xb)):
			ci.draw_rect(Rect2(xi, y, 1, 1), c)
			xi += passo

# ================================================================ desenho: Amostra Viva
## agulha-pipeta (~36 px): êmbolo petróleo, tubo de vidro com líquido âmbar e anéis de latão, agulha de aço.
## Caixa de acerto do especial: [-16, -4, 36, 8] (do êmbolo à ponta).
static func agulha(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a := _pal("ambar"); var v := _pal("vidro"); var l := _pal("latao")
	var vv := _virar(ci, p)
	# rastro pontilhado (as gotas que pingam da pipeta)
	for i in 9:
		var x := -22.0 - i * 5.0 - fposmod(t * 140.0, 5.0)
		var y := -1.0 if i % 3 != 1 else 0.0
		var c: Color = a[4] if i < 2 else (a[3] if i < 5 else Color(a[2], 0.75))
		FxEsp.r(ci, x, y, 2 if i < 4 else 1, 1, c)
	for i in 22:      # fita âmbar que afina, com brilho em cima
		var fx := -18.0 - i * 2.0; var fh := 3 if i < 6 else (2 if i < 13 else 1)
		FxEsp.r(ci, fx, -1 if fh > 1 else 0, 2, fh, a[3] if i < 6 else (a[2] if i < 15 else a[1]))
		if i < 9: FxEsp.px(ci, fx, -1, a[4])
	for i in 6:       # gotas que pingam e caem
		var u := fposmod(t * 3.0 + FxEsp.h(i + 4), 1.0)
		FxEsp.r(ci, -14.0 - u * 34.0, 3.0 + u * u * 26.0, 2, 3 if u < 0.6 else 2, a[3] if u < 0.4 else a[2])
	# êmbolo
	FxEsp.r(ci, -17, -4, 4, 8, T); FxEsp.r(ci, -16, -3, 2, 6, v[1]); FxEsp.r(ci, -16, -3, 1, 6, v[2])
	FxEsp.r(ci, -13, -1, 2, 2, T)
	# tubo
	FxEsp.r(ci, -12, -4, 21, 8, T)
	FxEsp.r(ci, -11, -3, 19, 6, v[1])
	FxEsp.r(ci, -11, -3, 19, 1, v[4])          # brilho de cima (lê sobre fundo escuro)
	FxEsp.r(ci, -9, -1, 15, 3, a[2])            # líquido âmbar
	FxEsp.r(ci, -9, -1, 15, 1, a[3])
	var bolha := int(fposmod(t * 30.0, 13.0))
	FxEsp.px(ci, -8 + bolha, 0, a[4])
	FxEsp.r(ci, -11, -3, 1, 6, l[3]); FxEsp.r(ci, 6, -3, 2, 6, l[2]); FxEsp.px(ci, 6, -3, l[4])   # anéis de latão
	# ponta cônica e agulha
	FxEsp.poli(ci, PackedVector2Array([Vector2(9, -3), Vector2(14, -1), Vector2(14, 1), Vector2(9, 3)]), v[2], T)
	FxEsp.r(ci, 14, -1, 6, 2, T); FxEsp.r(ci, 14, -1, 6, 1, v[4])
	FxEsp.px(ci, 20, 0, v[4])
	_desvirar(ci, vv)

## saída do disparo na mão: estrela de vidro, gotas âmbar em leque para a frente (sem fumaça). p.tipo "arremesso":
## três faíscas coloridas (os frascos saindo da mão por cima)
static func disparo(ci: CanvasItem, k: float, p: Dictionary) -> void:
	var a := _pal("ambar"); var v := _pal("vidro")
	if p.get("tipo", "") == "arremesso":
		for i in 3:
			var c := _pal(CORES_FRASCO[i])
			var ang := -1.9 + i * 0.55
			var d := 4.0 + k * 14.0
			var q := Vector2(cos(ang) * d, sin(ang) * d)
			FxEsp.brilho(ci, q, 3 if k < 0.5 else 2, c[3], c[4])
		return
	var tam := int(3.0 + minf(k * 3.0, 1.0) * 6.0)
	if k < 0.55:
		FxEsp.r(ci, -1, -tam, 3, tam * 2 + 1, T); FxEsp.r(ci, -tam, -1, tam * 2 + 1, 3, T)
		FxEsp.brilho(ci, Vector2.ZERO, tam, v[3], v[4])
		FxEsp.lin(ci, Vector2(-3, -3), Vector2(3, 3), v[2]); FxEsp.lin(ci, Vector2(-3, 3), Vector2(3, -3), v[2])
	for i in 5:   # gotas âmbar em leque
		var ang := -0.55 + i * 0.275
		var d := 6.0 + k * 20.0 * (0.8 + FxEsp.h(i) * 0.4)
		var q := Vector2(cos(ang) * d, sin(ang) * d + k * k * 6.0)
		FxEsp.r(ci, q.x - 1, q.y - 1, 3, 3, T)
		FxEsp.px(ci, q.x, q.y, a[4] if k < 0.5 else a[2])

## gota roxa de luz (8 px) que volta do oponente ao frasco do cinto; no fim acende o frasco (p.ate = destino local)
static func gota(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var c := _pal("cristal")
	var ate: Vector2 = p.get("ate", Vector2(-40, 10))
	var alto := 26.0
	if k < 0.82:
		var kk := k / 0.82
		for i in 4:   # rastro
			var k2 := maxf(0.0, kk - 0.07 * (i + 1))
			var q2 := ate * k2 + Vector2(0, -sin(k2 * PI) * alto)
			FxEsp.r(ci, q2.x - 1, q2.y - 1, 2 if i < 2 else 1, 2 if i < 2 else 1, c[3] if i == 0 else c[2])
		var q := (ate * kk + Vector2(0, -sin(kk * PI) * alto)).round()
		# gota: ponta para trás, barriga redonda
		FxEsp.poli(ci, PackedVector2Array([q + Vector2(0, -5), q + Vector2(3, -1), q + Vector2(3, 2), q + Vector2(1, 3),
			q + Vector2(-2, 3), q + Vector2(-3, 1), q + Vector2(-3, -1)]), c[2], T)
		FxEsp.r(ci, q.x - 1, q.y - 1, 2, 2, c[3]); FxEsp.px(ci, q.x - 1, q.y - 2, c[4])
	else:   # chegou: o frasco do cinto acende
		var kk := (k - 0.82) / 0.18
		var tam := int(2 + kk * 6)
		FxEsp.brilho(ci, ate, tam, c[3], c[4])
		FxEsp.anel(ci, ate, 3.0 + kk * 6.0, 3.0 + kk * 5.0, 6, Color(c[2], 1.0 - kk), kk)

# ================================================================ desenho: Catalisador
## frasco redondo (12 px) com rolha, gargalo e líquido colorido; rot em degraus de 90° (gira no ar)
static func frasco(ci: CanvasItem, c: Vector2, rot: int, cor: String, dir: int) -> void:
	var l := _pal(cor); var v := _pal("vidro")
	var m := Vector2(dir, 1)
	ci.draw_set_transform(c * m, float(dir) * rot * PI * 0.5, m)
	FxEsp.r(ci, -2, -7, 4, 3, T); FxEsp.r(ci, -1, -7, 2, 2, Color8(150, 104, 60))     # rolha
	FxEsp.r(ci, -2, -4, 4, 3, T); FxEsp.r(ci, -1, -4, 2, 3, v[3])                      # gargalo
	FxEsp.poli(ci, PackedVector2Array([Vector2(-2, -2), Vector2(2, -2), Vector2(5, 1), Vector2(5, 4), Vector2(3, 6),
		Vector2(-3, 6), Vector2(-5, 4), Vector2(-5, 1)]), l[2], T)
	FxEsp.r(ci, -4, 1, 8, 1, l[3])                     # superfície do líquido
	FxEsp.r(ci, -3, 4, 6, 1, l[1])
	FxEsp.r(ci, -3, -1, 1, 2, v[4]); FxEsp.px(ci, 2, 3, l[4])   # brilhos
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## os três frascos em fila no arco. p.v = velocidade local (x sempre >= 0), p.dir, p.fase ("voo"/"cadeia"),
## p.n (frascos já estourados), p.tc (tempo da cadeia), p.ofs (onde estavam os de trás na hora do acerto)
static func catalisador(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var dir := int(p.get("dir", 1))
	var giro := int(t * 12.0)
	if p.get("fase", "voo") == "cadeia":
		var n := int(p.get("n", 1)); var tc := float(p.get("tc", 0.0))
		var ofs: Array = p.get("ofs", [])
		for i in range(n, 3):
			var o: Vector2 = ofs[i] if i < ofs.size() else Vector2(-10.0 * i, 0)
			var kk := clampf(tc / (ATRASO_CADEIA * i), 0.0, 1.0)
			frasco(ci, o.lerp(Vector2(4, 0), kk * kk), (giro + i) % 4, CORES_FRASCO[i], dir)
		return
	var vel: Vector2 = p.get("v", Vector2(180, 0))
	for i in range(2, -1, -1):   # o primeiro (laranja) na frente
		var o := -vel * 0.075 * i
		frasco(ci, o, (giro + i * 3) % 4, CORES_FRASCO[i], dir)
		if i > 0:   # faíscas entre os frascos
			var m := o * 0.5 + Vector2(0, sin(t * 20.0 + i) * 2.0)
			FxEsp.px(ci, m.x * dir, m.y, _pal(CORES_FRASCO[i])[4])

## estouro grande (≈40 px) em estrela recortada, na cor do frasco (p.cor)
static func explosao(ci: CanvasItem, k: float, p: Dictionary) -> void:
	var c := _pal(p.get("cor", "ambar")); var v := _pal("vidro")
	var cresc := 1.0 - pow(1.0 - minf(k / 0.35, 1.0), 2.0)
	var R := 6.0 + cresc * float(p.get("raio", 15.0))
	var giro := float(p.get("giro", 0.0))
	if k < 0.62:
		var pts := PackedVector2Array(); var dentro := PackedVector2Array()
		for i in 16:
			var ang := giro + TAU * i / 16.0
			var rr := R * (1.0 if i % 2 == 0 else 0.5 + FxEsp.h(i + int(giro * 10.0)) * 0.12)
			pts.append(Vector2(cos(ang) * rr, sin(ang) * rr * 0.9))
			dentro.append(Vector2(cos(ang) * rr * 0.6, sin(ang) * rr * 0.55))
		FxEsp.poli(ci, pts, c[2], T)
		FxEsp.poli(ci, dentro, c[3])
		if k < 0.3:
			FxEsp.poli(ci, PackedVector2Array([Vector2(0, -R * 0.35), Vector2(R * 0.3, 0), Vector2(0, R * 0.35), Vector2(-R * 0.3, 0)]), c[4])
		else:
			FxEsp.pontilhado(ci, int(-R * 0.3), int(-R * 0.3), int(R * 0.6), int(R * 0.6), c[1], 0)
	else:   # a estrela se parte em pontas que se afastam e somem
		var kk := (k - 0.62) / 0.38
		for i in 8:
			var ang := giro + TAU * i / 8.0
			var d := R * (0.9 + kk * 0.7)
			var q := Vector2(cos(ang) * d, sin(ang) * d * 0.9 + kk * 6.0)
			var q2 := q - Vector2(cos(ang), sin(ang)) * (6.0 * (1.0 - kk) + 2.0)
			FxEsp.lin(ci, q2, q, T, 3)
			FxEsp.lin(ci, q2, q, c[2] if kk < 0.5 else c[1], 1)
	for i in 6:   # cacos de vidro do frasco
		var ang := TAU * i / 6.0 + 0.5 + giro
		var d := R * (0.8 + k * 0.9)
		var q := Vector2(cos(ang) * d, sin(ang) * d + k * k * 14.0)
		if k < 0.9: FxEsp.r(ci, q.x, q.y, 2, 1, v[4] if i % 2 == 0 else v[3])

# ================================================================ desenho: Espelho do Braço
## placa de vidro facetado pendurada na mão do braço de vidro (origem = a mão). p.k crescimento (0..1),
## p.racha_t0 (t do impacto) e p.some_t0 (t em que começa a sumir sem ter sido acertada)
static func vidro(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a := _pal("ambar"); var v := _pal("vidro")
	var k := float(p.get("k", 1.0))
	var some := 0.0
	if p.has("some_t0"): some = clampf((t - float(p["some_t0"])) / 0.15, 0.0, 1.0)
	var H := 84.0 * k
	var x0 := -6.0; var y0 := -7.0
	var pts := PackedVector2Array([Vector2(x0 + 12, y0), Vector2(x0 + 24, y0 + H * 0.18), Vector2(x0 + 27, y0 + H * 0.6),
		Vector2(x0 + 15, y0 + H), Vector2(x0 + 2, y0 + H * 0.8), Vector2(x0, y0 + H * 0.3)])
	if some > 0.0:   # some de baixo para cima, em xadrez
		_xadrez_poli(ci, pts, Color(v[3], 0.8 * (1.0 - some)), int(t * 30.0))
		return
	var meio := Vector2(x0 + 14, y0 + H * 0.5)
	FxEsp.poli(ci, pts, Color(v[2], 0.38))
	# faceta esquerda mais clara (xadrez) e a crista do meio
	_xadrez_poli(ci, PackedVector2Array([pts[0], meio, pts[4], pts[5]]), Color(v[3], 0.55), 0)
	FxEsp.lin(ci, pts[0], meio, v[3]); FxEsp.lin(ci, meio, pts[3], v[1])
	FxEsp.lin(ci, meio, pts[2], Color(v[3], 0.7)); FxEsp.lin(ci, meio, pts[5], Color(v[4], 0.6))
	# veios âmbar (a doença que vira escudo)
	if k > 0.4:
		var b := [Vector2(x0 + 9, y0 + H * 0.2), Vector2(x0 + 13, y0 + H * 0.34), Vector2(x0 + 10, y0 + H * 0.5),
			Vector2(x0 + 15, y0 + H * 0.66), Vector2(x0 + 12, y0 + H * 0.82)]
		for i in b.size() - 1: FxEsp.lin(ci, b[i], b[i + 1], a[3] if i % 2 == 0 else a[2])
		FxEsp.lin(ci, b[1], Vector2(x0 + 21, y0 + H * 0.3), a[2]); FxEsp.lin(ci, b[3], Vector2(x0 + 22, y0 + H * 0.58), a[2])
		FxEsp.px(ci, b[2].x, b[2].y, a[4])
	# contorno: tinta por fora + borda clara por dentro (lê sobre cenário escuro)
	for i in pts.size(): FxEsp.lin(ci, pts[i], pts[(i + 1) % pts.size()], T)
	FxEsp.lin(ci, pts[5] + Vector2(1, 0), pts[0] + Vector2(0, 1), v[4]); FxEsp.lin(ci, pts[4] + Vector2(1, -1), pts[5] + Vector2(1, 0), v[4])
	FxEsp.lin(ci, pts[1] + Vector2(-1, 1), pts[2] + Vector2(-1, 0), v[3])
	# reflexo que desce pela placa
	var ry := y0 + fposmod(t * 70.0, H + 20.0) - 10.0
	for i in 6:
		var q := Vector2(x0 + 4 + i * 4, ry + 6 - i * 3)
		if Geometry2D.is_point_in_polygon(q, pts): FxEsp.px(ci, q.x, q.y, v[4])
	# rachadura: linhas que correm do ponto do impacto e se ramificam
	if p.has("racha_t0"):
		var kr := clampf((t - float(p["racha_t0"])) / 0.12, 0.0, 1.0)
		var o := Vector2(x0 + 16, y0 + H * 0.42)
		for i in 7:
			var ang := TAU * i / 7.0 + 0.3
			var d := (5.0 + kr * 16.0) * (0.7 + FxEsp.h(i + 3) * 0.6)
			var fim := o + Vector2(cos(ang) * d * 0.7, sin(ang) * d * 1.3)
			FxEsp.lin(ci, o, fim, v[4])
			var dob := o.lerp(fim, 0.55)
			FxEsp.lin(ci, dob, dob + Vector2(cos(ang + 0.9), sin(ang + 0.9) * 1.4) * d * 0.35, v[3])
		FxEsp.brilho(ci, o, 2 + int(kr * 3.0), v[4], Color.WHITE)
	elif int(t * 10.0) % 7 == 0:
		FxEsp.px(ci, x0 + 20, y0 + H * 0.3, v[4])

## cacos: p.burst = a placa estoura com o chute (16 cacos para a frente, com gravidade); p.impacto = faísca do golpe
## batendo no vidro; sem nada = o projétil do revide (9 cacos girando juntos, caixa [-12, -10, 24, 20])
static func cacos(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var a := _pal("ambar"); var v := _pal("vidro")
	if p.get("impacto", false):
		var tam := int(3 + k * 7)
		FxEsp.r(ci, -1, -tam, 3, tam * 2 + 1, T); FxEsp.r(ci, -tam, -1, tam * 2 + 1, 3, T)
		FxEsp.brilho(ci, Vector2.ZERO, tam, v[4], Color.WHITE)
		for i in 4:
			var ang := -2.4 + i * 1.2
			var q := Vector2(cos(ang), sin(ang)) * (4.0 + k * 12.0)
			FxEsp.poli(ci, PackedVector2Array([q, q + Vector2(2, -2), q + Vector2(3, 1)]), v[3], T)
		return
	if p.get("burst", false):
		if t < 0.08:
			FxEsp.brilho(ci, Vector2(0, 0), 10, v[4], Color.WHITE)
			FxEsp.anel(ci, Vector2.ZERO, 8.0 + t * 120.0, 14.0 + t * 160.0, 8, v[3])
		for i in 16:
			var y0 := -36.0 + FxEsp.h(i + 7) * 72.0
			var vx := 110.0 + FxEsp.h(i) * 170.0
			var vy := -60.0 + FxEsp.h(i + 2) * 70.0
			var q := Vector2(-4.0 + vx * t, y0 + vy * t + 260.0 * t * t)
			var giro := t * (9.0 + i) + i
			var s := 2.5 + FxEsp.h(i + 3) * 3.0
			var tri := PackedVector2Array([q + Vector2(cos(giro), sin(giro)) * s, q + Vector2(cos(giro + 2.3), sin(giro + 2.3)) * s,
				q + Vector2(cos(giro + 4.1), sin(giro + 4.1)) * s * 0.6])
			FxEsp.poli(ci, tri, v[2] if i % 2 else v[3], T)
			if i % 4 == 0: FxEsp.px(ci, q.x, q.y, a[3])
		return
	var vv := _virar(ci, p)
	for i in 9:
		var c := Vector2(-9.0 + i * 2.6 + FxEsp.h(i) * 4.0, -8.0 + FxEsp.h(i + 11) * 16.0)
		var giro := t * (8.0 + i) + i
		var s := 3.0 + FxEsp.h(i + 3) * 2.5
		var tri := PackedVector2Array([c + Vector2(cos(giro), sin(giro)) * s, c + Vector2(cos(giro + 2.3), sin(giro + 2.3)) * s,
			c + Vector2(cos(giro + 4.1), sin(giro + 4.1)) * s * 0.7])
		FxEsp.poli(ci, tri, v[2] if i % 2 else v[3], T)
		FxEsp.px(ci, c.x, c.y, a[3] if i % 3 == 0 else v[4])
	for i in 4: FxEsp.r(ci, -16 - i * 6 - fposmod(t * 90.0, 6.0), -6 + i * 4, 4, 1, v[3] if i < 2 else v[1])
	_desvirar(ci, vv)

# ================================================================ comportamento
## objetos da Calyx nascendo (ObjEsp.iniciar)
static func obj_iniciar(o) -> void:
	o.p["dir"] = o.dir
	match o.tipo:
		"agulha":
			FxEsp.tocar(_pai_fx(o), "calyx_disparo", o.position + Vector2(-o.dir * 6, 0), o.dir, 0.2, {})
		"catalisador":
			if is_instance_valid(o.dono): o.dono.frascos = 0   # os três frascos saíram do cinto
			FxEsp.tocar(_pai_fx(o), "calyx_disparo", o.position, o.dir, 0.25, {"tipo": "arremesso"})
			var op = o.dono.oponente if is_instance_valid(o.dono) else null
			var d := 140.0
			var yt := -58.0
			if op != null:
				d = absf(op.position.x - o.position.x)
				yt = clampf(op.posicao_osso("spine_03").y, -84.0, -26.0)
			d = clampf(d, 50.0, 240.0)
			var tt := clampf(d / 190.0, 0.38, 0.95)
			var vy: float = (yt - o.position.y - 0.5 * G_CATA * tt * tt) / tt
			o.vel = d / tt
			o.p["v"] = Vector2(o.vel, vy)
			o.p["fase"] = "voo"

## o objeto ainda não tem pai quando iniciar() roda (main.criar_objeto faz o add_child depois): usa a camada do dono
static func _pai_fx(o) -> Node:
	if o.get_parent(): return o.get_parent()
	if not is_instance_valid(o.dono): return null
	return o.dono.camada_fx if o.dono.camada_fx else o.dono.get_parent()

## Catalisador: arco e cadeia (chamado no lugar do _voador comum)
static func catalisador_voo(o, dt: float) -> void:
	if o.fase == "cadeia":
		o.p["tc"] = float(o.p.get("tc", 0.0)) + dt
		var tc := float(o.p["tc"])
		if tc >= ATRASO_CADEIA * o.n_acertos:
			var i: int = o.n_acertos
			var pt: Vector2 = o.position
			var a = o._alvo()
			var ultimo := i >= int(o.esp.get("acertos", 3)) - 1
			if a and absf(a.position.x - o.position.x) < 70.0 and a.position.y > -150.0:
				var g: Dictionary = o._golpe({"dano": 53.0, "atordoa": 0.4})
				if ultimo: g.merge({"derruba": true, "empurra": 210.0, "hitstop": 0.16}, true)
				o._bater(g, a.posicao_osso("spine_03"))
			_estouro(o, pt + Vector2(o.dir * (3 + i * 3), -6 + i * 7), i)
			o.n_acertos += 1
			o.p["n"] = o.n_acertos
			if o.n_acertos >= int(o.esp.get("acertos", 3)): o.explodir(false)
		return
	var v: Vector2 = o.p.get("v", Vector2(o.vel, 0.0))
	v.y += G_CATA * dt
	o.p["v"] = v
	o.position.x += o.dir * v.x * dt
	o.position.y += v.y * dt
	if o.position.y >= -6.0:   # caiu no chão sem acertar: estouram os três ali mesmo, sem dano
		for i in 3: _estouro(o, Vector2(o.position.x - o.dir * i * 10, -10 - i * 4), i, 0.3)
		o.explodir(false)
	elif absf(o.position.x) > 620.0:
		o.explodir(false)

static func _estouro(o, pos: Vector2, i: int, vida := 0.36) -> void:
	var pai: Node = o.get_parent()
	if pai == null: return
	FxEsp.tocar(pai, "explosao_ambar", pos, o.dir, vida, {"cor": CORES_FRASCO[clampi(i, 0, 2)], "giro": 0.4 * i, "raio": 15.0 + i * 2.0})
	Som.esp(o.dono, "catalisador_estoura", -3.0 + i * 1.5, 0.05, pos.x)

## primeiro acerto do Catalisador: o laranja estoura e os outros dois vêm atrás
static func catalisador_acertou(o) -> void:
	if o.fase != "voo": return
	var v: Vector2 = o.p.get("v", Vector2(o.vel, 0.0))
	o.p["ofs"] = [Vector2.ZERO, -v * 0.075, -v * 0.15]
	o.fase = "cadeia"; o.t_fase = 0.0; o.n_acertos = 1
	o.p["fase"] = "cadeia"; o.p["n"] = 1; o.p["tc"] = 0.0
	_estouro(o, o.position, 0)

## gota que volta ao cinto depois do acerto da agulha
static func gota_volta(o, alvo) -> void:
	var dono = o.dono
	var de: Vector2 = alvo.posicao_osso("head").lerp(alvo.posicao_osso("spine_03"), 0.5)
	var ate: Vector2 = dono.posicao_osso("pelvis") + Vector2(dono.olhando * 6, -2)
	var e := FxEsp.tocar(o.get_parent(), "gota", de, 1, 0.46, {"ate": ate - de})
	if e: e.scale.x = 1.0

## Amostra Viva: segura o braço esticado um instante depois do disparo e recolhe rápido
static func agulha_pose(l) -> void:
	if not l.lancado: return
	var ef: Dictionary = l.ef
	if not ef.has("cx_seg"):
		ef["cx_seg"] = l.tempo_estado
		l.boneco.t_max = 0.30          # quadro 4 do jab: o braço de vidro todo esticado
	elif l.boneco.t_max >= 0.0 and l.tempo_estado - float(ef["cx_seg"]) >= 0.09:
		l.boneco.t_max = -1.0
		l.boneco.vel = 1.8             # recolhe o braço depressa (o especial dura o mesmo que antes)

# ---------------------------------------------------------------- Espelho do Braço
static func _placa(l):
	for f in l.ef.get("fx", []):
		if is_instance_valid(f) and f.nome == "vidro": return f
	return null

static func espelho_passo(l, dt: float) -> int:
	var ef: Dictionary = l.ef
	var jan := float(l.esp.get("janela", 0.5))
	match ef["fase"]:
		"janela":
			var f = _placa(l)
			if f: f.p["k"] = clampf(l.tempo_estado / 0.08, 0.0, 1.0)
			if ef.has("revide"):
				_revide(l)
			elif l.tempo_estado >= jan:
				if f:   # ninguém bateu: o vidro some em xadrez (0,15 s) enquanto ela fica parada
					f.p["some_t0"] = f.t; f.vida = f.t + 0.15
				Especiais._fim(l, float(l.esp.get("parado", 0.4)))
		"revide":
			var tr: float = l.tempo_estado - float(ef["t_rev"])
			if not ef.has("chutou") and tr >= 0.12:   # o pé chega na placa (quadro 3-4 do kick_front a 1,6x)
				ef["chutou"] = true
				_chute_na_placa(l)
			if tr >= 0.45: Especiais._fim(l, 0.1)
	return 0

static func _revide(l) -> void:
	var ef: Dictionary = l.ef
	ef["rev_at"] = ef["revide"]; ef.erase("revide")
	ef["fase"] = "revide"; ef["t_rev"] = l.tempo_estado
	var f = _placa(l)
	if f:
		f.seguir = null                # a placa fica no lugar: ela chuta a placa parada
		f.p["k"] = 1.0
		if not f.p.has("racha_t0"): f.p["racha_t0"] = f.t
		f.vida = f.t + 1.0
		ef["placa_pos"] = f.position + Vector2(l.olhando * 8.0, 34.0)
	else:
		ef["placa_pos"] = l.posicao_osso("spine_03") + Vector2(l.olhando * 22.0, 0.0)
	Especiais._solta(l)
	Especiais._anim(l, "kick_front", 1.6)

static func _chute_na_placa(l) -> void:
	var ef: Dictionary = l.ef
	var f = _placa(l)
	if f: f.queue_free()
	var de: Vector2 = ef.get("placa_pos", l.posicao_osso("spine_03"))
	var lado: int = Especiais._lado_op(l)
	FxEsp.tocar(Especiais._pai(l), "cacos", de, lado, 0.45, {"burst": true})
	var at = ef.get("rev_at")
	var dano := float(l.esp.get("dano", 100.0))
	var perto: bool = at != null and is_instance_valid(at) and absf(at.position.x - l.position.x) <= 90.0
	if not ef.get("rev_proj", false) and perto and Especiais._op_ok(l):
		var g := Especiais._g(l, {"dano": dano, "derruba": true, "empurra": 200.0, "hitstop": 0.18})
		at.levar(l, g, at.posicao_osso("spine_03"), l.position.x, "")
	else:   # de longe ou contra projétil: os cacos voam de volta
		var e := {"nome": l.esp.get("nome", ""), "tipo": "cacos", "slot": "", "altura": "medio", "dano": dano,
			"vel": 300.0, "anula": true, "caixa": [-12, -10, 24, 20], "esp_id": l.esp.get("esp_id", ""), "atordoa": 0.5,
			"empurra": 170.0, "derruba": true}
		if l.main_ref: l.main_ref.criar_objeto(l, e, de + Vector2(lado * 10, 0), lado)
	Som.esp(l, "espelho_quebra")
