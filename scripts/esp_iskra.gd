extends RefCounted
class_name EspIskra
## (18/12) Os dois especiais da Iskra, refeitos pelo plano (docs/especiais_reimaginados.txt) e pelos GIFs
## de conceito, julgados na câmera lateral do jogo (480x270, lutador com ~100 px):
##   Palavra das Gerações: ondas de runas em arco, da altura do corpo, abrindo em leque; o alvo se ajoelha com
##     dois ancestrais de pó dourado do tamanho de gente segurando os ombros e dois anéis de runas no corpo.
##   Passo das Gerações: os ancestrais entram nela, os olhos acendem, avança deixando dois ecos inteiros e emenda
##     soco, chute baixo, soco e chute giratório, cada golpe com o eco dourado logo atrás.
## Desenho por código (como fx_especiais.gd): contorno escuro + poucos tons do pó dourado, nada de círculo liso.
## Leve: um nó por efeito, pontilhado feito com uma textura de xadrez (uma chamada por linha), ecos são Sprite2D
## que somem em 0,3 s.

const ECO_SHADER := preload("res://shaders/eco_iskra.gdshader")
static var _xadrez: ImageTexture = null
static var _mat_eco: ShaderMaterial = null

# ---------------------------------------------------------------- primitivas
## textura 128x2 de xadrez: linha 0 acende x par, linha 1 acende x ímpar
static func _tex() -> ImageTexture:
	if _xadrez == null:
		var img := Image.create(130, 2, false, Image.FORMAT_RGBA8)
		for y in 2:
			for x in 130:
				img.set_pixel(x, y, Color(1, 1, 1, 1) if (x + y) % 2 == 0 else Color(0, 0, 0, 0))
		_xadrez = ImageTexture.create_from_image(img)
	return _xadrez

## linha horizontal pontilhada (xadrez preso à tela, x0..x1 inclusive)
static func _pont(ci: CanvasItem, x0: int, x1: int, y: int, c: Color, fase := 0) -> void:
	var w := x1 - x0 + 1
	if w <= 0: return
	var sy := posmod(y + fase, 2)
	var sx := posmod(x0, 2)
	while w > 0:
		var n := mini(w, 128)
		ci.draw_texture_rect_region(_tex(), Rect2(x0, y, n, 1), Rect2(sx, sy, n, 1), c)
		x0 += n; w -= n

static func _r(ci: CanvasItem, x: float, y: float, w: float, h: float, c: Color) -> void:
	ci.draw_rect(Rect2(roundf(x), roundf(y), roundf(w), roundf(h)), c)

static func _runa(ci: CanvasItem, x: float, y: float, k: int, c: Color, a: float) -> void:
	FxEsp.runa(ci, x + 1, y + 1, k, Color(FxEsp.T, a * 0.8))
	FxEsp.runa(ci, x, y, k, Color(c, a))

## meia largura da silhueta de um ancestral (manto, sem pernas) na altura relativa f (0 = topo, 1 = chão)
static func _perfil(f: float, larg: float) -> float:
	if f < 0.15:   # cabeça (oval, capuz)
		var u := (f - 0.075) / 0.075
		return larg * 0.19 * sqrt(maxf(0.0, 1.0 - u * u)) + 0.5
	if f < 0.18: return larg * 0.1                        # pescoço
	if f < 0.26:                                          # ombros arredondados
		var v := (f - 0.18) / 0.08
		return lerpf(larg * 0.2, larg * 0.5, sqrt(v))
	if f < 0.47: return lerpf(larg * 0.5, larg * 0.31, (f - 0.26) / 0.21)  # peito até a cintura
	if f < 0.58: return lerpf(larg * 0.31, larg * 0.38, (f - 0.47) / 0.11) # quadril
	return lerpf(larg * 0.38, larg * 0.52, (f - 0.58) / 0.42)              # manto abrindo até o chão

## um ancestral de pó dourado: cx/base = pé do manto; alt = altura; revela (0..1) sobe do chão; some (0..1)
## desfaz em pó; mao = onde a mão de dentro segura (ou Vector2.INF sem braço)
static func pessoa(ci: CanvasItem, cx: float, base: float, alt: float, larg: float, a: float, t: float,
		revela := 1.0, some := 0.0, mao := Vector2.INF, lado := 1) -> void:
	if a <= 0.01: return
	var o: Array = FxEsp.PAL["po_ouro"]
	var topo := base - alt
	var n := int(alt)
	var fase := int(t * 12.0) % 2
	var lim := int(alt * (1.0 - revela))
	for i in n:
		if i < lim: continue
		var f := float(i) / alt
		# desfazendo: as linhas viram pó de cima para baixo, aos saltos
		if some > 0.0 and FxEsp.h(i * 7 + int(t * 20.0)) < some * 1.3 - f * 0.3: continue
		var hw := _perfil(f, larg)
		var y := int(topo) + i
		var x0 := int(roundf(cx - hw)); var x1 := int(roundf(cx + hw))
		# miolo: xadrez cheio em cima, ralo embaixo (o manto vira pó perto do chão)
		var cor: Color = o[2] if f < 0.3 else Color8(206, 144, 48)
		if f < 0.85 or i % 2 == 0:
			_pont(ci, x0, x1, y, Color(cor, a * (0.9 if f < 0.6 else 0.65)), fase)
			_pont(ci, x0 + 1, x1 - 1, y, Color(Color8(150, 92, 26), a * (0.45 if f < 0.6 else 0.25)), fase + 1)
		# braço de fora caído ao lado do corpo, separado por um vão escuro
		if f > 0.26 and f < 0.6:
			var xb := x0 + 3 if lado > 0 else x1 - 3
			ci.draw_rect(Rect2(xb, y, 1, 1), Color(FxEsp.T, a * 0.45))
		# borda: tinta por fora (lê sobre o cenário escuro e sobre o branco da Iskra) e ouro claro por dentro
		ci.draw_rect(Rect2(x0 - 1, y, 1, 1), Color(FxEsp.T, a * 0.55))
		ci.draw_rect(Rect2(x1 + 1, y, 1, 1), Color(FxEsp.T, a * 0.55))
		ci.draw_rect(Rect2(x0, y, 1, 1), Color(o[3], a))
		ci.draw_rect(Rect2(x1, y, 1, 1), Color(o[4] if lado > 0 else o[3], a))
	if lim > int(alt * 0.1): return
	var hc := alt * 0.15
	# topo da cabeça e linha dos ombros cheios (os degraus do perfil ficam fechados)
	_r(ci, cx - 2, topo, 5, 1, Color(o[3], a))
	_r(ci, cx - larg * 0.5, topo + alt * 0.225, larg + 1, 1, Color(o[3], a * 0.9))
	# rosto: dois olhos acesos e o capuz; manto: cinto e duas dobras
	_r(ci, cx - 3, topo + hc * 0.45, 2, 1, Color(o[4], a))
	_r(ci, cx + 2, topo + hc * 0.45, 2, 1, Color(o[4], a))
	_r(ci, cx - larg * 0.38, topo + alt * 0.5, larg * 0.76, 1, Color(o[3], a * 0.9))
	for dx in [-0.18, 0.2]:
		var xx: float = cx + larg * dx
		for yy in range(int(topo + alt * 0.56), int(base) - 1, 2):
			ci.draw_rect(Rect2(roundf(xx + (yy % 6) / 3), yy, 1, 1), Color(o[3], a * 0.8))
	if mao != Vector2.INF and some < 0.6:
		var ombro := Vector2(cx + lado * larg * 0.42, topo + alt * 0.26)
		var cot := ombro.lerp(mao, 0.5) + Vector2(0, 4)
		for seg in [[ombro, cot], [cot, mao]]:
			FxEsp.lin(ci, seg[0] + Vector2(0, 1), seg[1] + Vector2(0, 1), Color(FxEsp.T, a * 0.6), 3)
			FxEsp.lin(ci, seg[0], seg[1], Color(o[3], a), 2)
		_r(ci, mao.x - 2, mao.y - 1, 4, 3, Color(o[4], a))
		_r(ci, mao.x - 2, mao.y + 2, 4, 1, Color(FxEsp.T, a * 0.6))

## anel de runas em volta do corpo (frente forte, costas apagadas), rx x ry, girando
static func anel_runas(ci: CanvasItem, c: Vector2, rx: float, ry: float, a: float, giro: float, k0: int) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var n := 22
	for i in n:
		var a0 := TAU * i / n; var a1 := TAU * (i + 1) / n
		var p0 := c + Vector2(cos(a0) * rx, sin(a0) * ry); var p1 := c + Vector2(cos(a1) * rx, sin(a1) * ry)
		var frente := sin((a0 + a1) * 0.5) > 0.0
		if frente:
			FxEsp.lin(ci, p0 + Vector2(0, 1), p1 + Vector2(0, 1), Color(FxEsp.T, a * 0.7))
			FxEsp.lin(ci, p0, p1, Color(o[3], a))
		elif i % 2 == 0:
			FxEsp.lin(ci, p0, p1, Color(o[1], a * 0.7))
	for j in 4:
		var ang := giro + TAU * j / 4.0
		if sin(ang) <= 0.1: continue
		var q := c + Vector2(cos(ang) * rx, sin(ang) * ry)
		_runa(ci, q.x - 1, q.y - 3, k0 + j, o[4], a)

# ================================================================ PALAVRA DAS GERAÇÕES
## a voz: arcos de runas da altura do corpo abrindo em leque (desenho no objeto; y 0 = altura da bacia, o chão
## fica ~50 px abaixo). p["dur"] = tempo de voo (some no fim do alcance).
static func onda(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var dur := float(p.get("dur", 0.6))
	var a := clampf(t / 0.05, 0.0, 1.0) * (1.0 - clampf((t - (dur - 0.12)) / 0.12, 0.0, 1.0))
	if a <= 0.01: return
	var cresce := clampf(0.45 + t * 4.0, 0.45, 1.0)
	var esp := 7.0 + minf(t, dur) * 30.0          # o leque abre enquanto voa
	var cima := 60.0; var baixo := 46.0             # do alto da cabeça até perto do chão
	for j in range(3, -1, -1):
		var aj: float = a * [1.0, 0.85, 0.65, 0.45][j]
		var xo := -j * esp
		var esc := cresce * (1.0 - j * 0.1)
		var y0 := int(-cima * esc); var y1 := int(baixo * esc)
		var curva := 14.0 - j * 1.5
		var ult := Vector2.INF
		for y in range(y0, y1 + 1):
			var f := float(y) / (cima * esc if y < 0 else baixo * esc)
			var x := roundf(xo + curva * (1.0 - f * f))
			if j == 0:
				ci.draw_rect(Rect2(x - 3, y, 1, 1), Color(FxEsp.T, aj * 0.8))
				ci.draw_rect(Rect2(x - 2, y, 1, 1), Color(o[1], aj))
				ci.draw_rect(Rect2(x - 1, y, 1, 1), Color(o[3], aj))
				ci.draw_rect(Rect2(x, y, 1, 1), Color(o[4] if (y + int(t * 30.0)) % 5 else o[3], aj))
			elif j == 1:
				ci.draw_rect(Rect2(x, y, 1, 1), Color(o[3], aj))
				if y % 2 == 0: ci.draw_rect(Rect2(x - 1, y, 1, 1), Color(FxEsp.T, aj * 0.6))
			elif (y + j) % 2 == 0 or (j == 2 and y % 3 == 0):
				ci.draw_rect(Rect2(x, y, 1, 1), Color(o[3], aj))
			ult = Vector2(x, y)
		# runas presas aos dois arcos da frente
		if j <= 1:
			for i in 5:
				var f2 := -0.78 + i * 0.36
				var yy := f2 * (cima * esc if f2 < 0.0 else baixo * esc)
				var xx := xo + curva * (1.0 - f2 * f2) - 5.0 - j * 2
				_runa(ci, xx, yy - 2, i * 3 + j + int(t * 9.0), o[4] if j == 0 else o[3], aj)
	# pó que sobra entre os arcos
	for i in 10:
		var hx := FxEsp.h(i + 3); var hy := FxEsp.h(i * 5 + 1)
		var x := -hx * esp * 3.2 - 4.0
		var y := (hy - 0.55) * 90.0 * cresce + sin(t * 9.0 + i) * 2.0
		ci.draw_rect(Rect2(roundf(x), roundf(y), 1, 1), Color(o[4] if i % 3 == 0 else o[3], a * 0.8))

## efeito do PRENDER, preso ao alvo (nó no chão, espelhado para o lado do alvo):
## p: hk = altura da cabeça ajoelhada (px), cx = centro do corpo, ox/oy = ombro (relativos ao nó)
static func ancestrais(ci: CanvasItem, t: float, p: Dictionary, k: float, vida: float) -> void:
	var hk := float(p.get("hk", 66.0))
	var cx := float(p.get("cx", 0.0))
	var oy := float(p.get("oy", -hk + 14.0))
	var ox := float(p.get("ox", cx))
	var alt := hk * 1.12 + 12.0
	var larg := clampf(alt * 0.34, 24.0, 34.0)
	var revela := clampf(t / 0.14, 0.0, 1.0)                     # sobem do chão em 0,14 s
	var some := clampf((t - (vida - 0.16)) / 0.16, 0.0, 1.0)     # viram pó no fim
	var a := 1.0 - some * 0.6
	var dx := larg * 0.5 + 9.0
	for s in [-1, 1]:
		var x: float = cx + s * dx
		var mao := Vector2(ox + s * 6.0, oy + 1.0)
		pessoa(ci, x, 0.0, alt, larg, a * 0.95, t + s, revela, some, mao if revela >= 1.0 else Vector2.INF, -s)
	# anéis de runas: apertam o corpo na entrada (raio encolhe) e giram
	var aperta := 1.0 + (1.0 - clampf((t - 0.06) / 0.12, 0.0, 1.0)) * 0.6
	var aa := clampf((t - 0.06) / 0.08, 0.0, 1.0) * (1.0 - some)
	anel_runas(ci, Vector2(cx, -hk * 0.2), 20.0 * aperta, 4.0, aa, t * 3.0, 0)
	anel_runas(ci, Vector2(cx, -hk * 0.55), 17.0 * aperta, 3.5, aa, -t * 3.4 + 1.0, 4)
	# pó caindo dos ancestrais
	var o: Array = FxEsp.PAL["po_ouro"]
	for i in 12:
		var s2 := -1.0 if i % 2 == 0 else 1.0
		var x2 := cx + s2 * (dx + (FxEsp.h(i) - 0.5) * larg)
		var y2 := -alt * FxEsp.h(i * 3 + 7) + fposmod(t * 40.0 + i * 9.0, 30.0)
		if y2 < -2.0: ci.draw_rect(Rect2(roundf(x2), roundf(y2), 1, 1), Color(o[4] if i % 3 == 0 else o[3], a * (0.5 + some * 0.5)))

## chamado pelo objeto da Palavra quando o alvo ficou preso: liga o efeito ao alvo pela duração do PRENDER
static func prender_fx(pai: Node, alvo: Lutador) -> void:
	if pai == null or alvo == null: return
	var ol := float(alvo.olhando)
	var base := alvo.position
	var cab := alvo.posicao_osso("head") - base
	var pel := alvo.posicao_osso("pelvis") - base
	var omb := alvo.posicao_osso("spine_03") - base
	var p := {"hk": maxf(40.0, -cab.y), "cx": pel.x * ol, "ox": omb.x * ol, "oy": omb.y}
	var v := variante()
	if v == "":
		FxEsp.seguir(pai, "isk_ancestrais", alvo, "", alvo.duracao_estado + 0.05, p)
		return
	_opcao_fx(pai, alvo, p, v)

# ================================================================ PASSO DAS GERAÇÕES
## entrada: dois ancestrais vêm de trás e entram no corpo dela; o pó sobe (nó nos pés da Iskra)
static func entrada(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var alt := float(p.get("alt", 92.0))
	var o: Array = FxEsp.PAL["po_ouro"]
	var e := 1.0 - pow(1.0 - k, 2.0)
	var a := minf(1.0, k * 5.0) * (1.0 - clampf((k - 0.75) / 0.25, 0.0, 1.0))
	pessoa(ci, lerpf(-34.0, -2.0, e), 0.0, alt * 0.98, 28.0, a * 0.85, t, 1.0, 0.0)
	pessoa(ci, lerpf(-20.0, 3.0, e), 0.0, alt * 0.94, 26.0, a * 0.65, t + 1.0, 1.0, 0.0)
	for i in 14:
		var x := (FxEsp.h(i) - 0.5) * 40.0
		var y := -fposmod(t * 120.0 + FxEsp.h(i * 7) * alt, alt)
		ci.draw_rect(Rect2(roundf(x), roundf(y), 1, 2), Color(o[4] if i % 3 == 0 else o[3], minf(1.0, k * 4.0) * (1.0 - k * 0.5)))

## olhos acesos (nó na cabeça dela, olhando para a direita): dois pontos de ouro com um risco que fica para trás
static func olhos(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a := clampf(t / 0.08, 0.0, 1.0)
	var pisca := 1.0 if int(t * 20.0) % 4 != 0 else 0.75
	var ex := float(p.get("x", 3.0)); var ey := float(p.get("y", -1.0))
	var quente := Color8(255, 196, 52); var brasa := Color8(232, 128, 24)
	# risco de luz que fica para trás (a cabeça se move rápido)
	for i in 6:
		ci.draw_rect(Rect2(roundf(ex - 2 - i), roundf(ey + int(i / 3)), 1, 1), Color(brasa, a * (0.9 - i * 0.14)))
	ci.draw_rect(Rect2(roundf(ex - 1), roundf(ey - 1), 6, 3), Color(FxEsp.T, a * 0.7))
	ci.draw_rect(Rect2(roundf(ex), roundf(ey), 2, 1), Color(quente, a * pisca))
	ci.draw_rect(Rect2(roundf(ex + 3), roundf(ey), 1, 1), Color(quente, a * pisca))
	ci.draw_rect(Rect2(roundf(ex), roundf(ey), 1, 1), Color8(255, 250, 222, int(255 * a)))

## acerto do Passo: estrela de quatro pontas com contorno e um leque de pó para a frente (nada de PRENDER)
static func acerto(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var forte: bool = p.get("forte", false)
	var tam := int(lerpf(9.0 if forte else 6.0, 2.0, k))
	var a := 1.0 - k
	for d in [Vector2(1, 0), Vector2(0, 1)]:
		var dv: Vector2 = d
		FxEsp.lin(ci, -dv * (tam + 1), dv * (tam + 1), Color(FxEsp.T, a * 0.8), 3)
		FxEsp.lin(ci, -dv * tam, dv * tam, Color(o[3], a))
	_r(ci, -1, -1, 3, 3, Color(o[4], a))
	var n := 16 if forte else 11
	for i in n:
		var ang := (FxEsp.h(i + 11) - 0.5) * 1.9
		var dist := (6.0 + FxEsp.h(i * 3) * (26.0 if forte else 18.0)) * (0.3 + k * 0.9)
		var q := Vector2(cos(ang), sin(ang)) * dist
		ci.draw_rect(Rect2(roundf(q.x), roundf(q.y), 1 + int(i % 4 == 0), 1), Color(o[4] if i % 3 == 0 else o[2], a))
	# meia-lua pontilhada do impacto
	if k < 0.6:
		var rr := 7.0 + k * 14.0
		for i in 9:
			if i % 2: continue
			var a0 := -1.0 + i * 0.25
			ci.draw_rect(Rect2(roundf(cos(a0) * rr), roundf(sin(a0) * rr * 1.3), 2, 1), Color(o[4], a))

## eco: uma cópia do quadro atual em pó dourado (borda cheia, miolo em xadrez), parada no mundo, atrás dela
static func eco(l: Lutador, desl_x: float, alfa: float, vida: float) -> void:
	var sp := l.boneco.sprite
	var pai := l.get_parent()
	if sp.texture == null or pai == null: return
	if _mat_eco == null:
		_mat_eco = ShaderMaterial.new(); _mat_eco.shader = ECO_SHADER
	var g := Sprite2D.new()
	g.texture = sp.texture; g.centered = sp.centered; g.offset = sp.offset
	g.region_enabled = sp.region_enabled; g.region_rect = sp.region_rect
	g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	g.material = _mat_eco
	pai.add_child(g)
	g.global_transform = sp.global_transform
	g.position += Vector2(roundf(-l.olhando * desl_x), 0.0)
	g.z_index = l.z_index - 1          # atrás dos dois lutadores: não clareia nem cobre o corpo
	g.modulate = Color(1, 1, 1, alfa)
	var tw := g.create_tween()
	tw.tween_property(g, "modulate:a", 0.0, vida).set_delay(vida * 0.25)
	tw.tween_callback(g.queue_free)

## golpes comuns da Iskra: um eco só, no quadro do impacto, atrás dela e sem somar luz (antes: um a cada 3 ticks
## em ADD por cima do corpo, que lavava o branco e mostrava perna dupla). No especial quem cuida é o Passo.
static func eco_golpe(l: Lutador) -> void:
	if l.estado != "golpe" or l.golpe.is_empty() or not l.golpe.has("ativo"): return
	if l.boneco.t < float(l.golpe["ativo"][0]): return
	var marca := "%s%d" % [l.golpe_nome, roundi((l._relogio - l.tempo_estado) * 60.0)]
	if l.get_meta("isk_eco", "") == marca: return
	l.set_meta("isk_eco", marca)
	eco(l, 11.0, 0.42, 0.14)

# ---------------------------------------------------------------- Passo das Gerações: andamento
## golpes da sequência (chaves de Lutador.GOLPES: janela de acerto, osso e alcance medidos no JSON).
## Documento: soco, chute baixo, soco, chute giratório que derruba.
const PASSO_GOLPES := ["jab", "rasteira", "direto", "chute_alto"]
const PASSO_ALTURA := ["medio", "baixo", "medio", "medio"]
const PASSO_VEL := 1.5           # mais rápido que os golpes comuns, mas sem pular desenhos
const PASSO_ENTRADA := 0.24      # véu erguido, ancestrais entrando nela
const PASSO_CORRE := 0.18        # avanço

static func passo_iniciar(l: Lutador) -> void:
	l.tocar("special", 2.2, true)   # chega rápido ao véu erguido (quadro 7-8 do special)
	l.ef["fase"] = "entra"; l.ef["x0"] = l.position.x; l.ef["i"] = -1
	var alt := maxf(70.0, -(l.posicao_osso("head") - l.position).y + 8.0)
	Especiais._seguir(l, "isk_entrada", l, "", PASSO_ENTRADA + 0.06, {"alt": alt})
	Especiais._seguir(l, "isk_olhos", l, "head", 3.0, {"x": 3.0, "y": -1.0})

static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef
	match ef["fase"]:
		"entra":
			if l.tempo_estado >= PASSO_ENTRADA:
				ef["fase"] = "corre"; ef["t_c"] = l.tempo_estado; ef["x0"] = l.position.x; ef["ecos"] = 0
				Especiais._segura(l, "walk_fwd", 0.13)
			return 0
		"corre":
			var k := clampf((l.tempo_estado - float(ef["t_c"])) / PASSO_CORRE, 0.0, 1.0)
			var antes := l.position.x
			l.position.x = float(ef["x0"]) + l.olhando * float(l.esp.get("dist", 90.0)) * (1.0 - pow(1.0 - k, 2.0))
			# não atravessa: para colado no oponente
			var perto := _dist_ideal(l, PASSO_GOLPES[0])
			if l.oponente and (l.oponente.position.x - l.position.x) * l.olhando < perto:
				l.position.x = l.oponente.position.x - l.olhando * perto
				if (l.position.x - antes) * l.olhando < 0.0: l.position.x = antes
				k = 1.0
			l._limitar()
			# dois ecos inteiros ficam para trás no caminho
			var n: int = ef["ecos"]
			if n < 2 and k >= 0.3 + n * 0.35:
				eco(l, 0.0, 0.75 - n * 0.15, 0.32)
				ef["ecos"] = n + 1
			if k >= 1.0: _passo_proximo(l)
			return 0
	var i: int = ef["i"]
	var gd: Dictionary = ef["gd"]
	# passo para dentro no começo de cada golpe (o empurrão do acerto anterior afasta o alvo)
	var falta: float = ef.get("passo_px", 0.0)
	if falta > 0.0:
		var dx := minf(falta, 420.0 * dt)
		ef["passo_px"] = falta - dx
		l.position.x += l.olhando * dx
		l._limitar()
	var a0: float = gd["ativo"][0]; var a1: float = gd["ativo"][1]
	var t := l.boneco.t
	if t >= a0 and not ef.get("eco_i", false):
		ef["eco_i"] = true
		eco(l, 12.0, 0.8, 0.22); eco(l, 24.0, 0.45, 0.26)
	if t >= a0 and t <= a1 + 0.5 / l.boneco.fps and Especiais._op_ok(l) and not l.ja_acertou:
		var danos: Array = l.esp.get("danos", [30, 25, 30, 45])
		var ultimo := i == 3
		var g := Especiais._g(l, {"dano": float(danos[i]), "atordoa": 0.5, "empurra": 30.0 if not ultimo else 210.0,
			"hitstop": 0.09 if not ultimo else 0.18, "derruba": ultimo, "chip": 4.0, "altura": PASSO_ALTURA[i],
			"som": "geracoes_%d" % (i + 1)})   # cada geração acerta uma nota acima da anterior
		var seg := l._segmento_golpe(gd)
		var raio: float = float(gd["raio"]) * l.ppm + 1.0
		var circ := []
		for j in 4: circ.append([(seg[0] as Vector2).lerp(seg[1], j / 3.0), raio])
		l._acertar_com(g, circ)
		if l.ja_acertou:
			l.ef["t_acerto"] = l.tempo_estado
			FxEsp.tocar(Especiais._pai(l), "isk_acerto", seg[1], l.olhando, 0.24, {"forte": ultimo})
	var fim_golpe: float = minf(l.boneco.duracao(), a1 + 1.5 / l.boneco.fps)
	if i == 3: fim_golpe = l.boneco.duracao() - 0.01
	if t >= fim_golpe or not l.boneco.tocando():
		var pegou: bool = l.ja_acertou and not Especiais._defendeu(l)
		if i >= 3 or not pegou: Especiais._fim(l, 0.22 if not pegou else 0.1)
		else: _passo_proximo(l)
	return 0

static func _passo_proximo(l: Lutador) -> void:
	var ef := l.ef
	var i: int = int(ef["i"]) + 1
	var chave: String = PASSO_GOLPES[i]
	var gd: Dictionary = l.golpes.get(chave, {})
	if gd.is_empty():
		Especiais._fim(l, 0.1); return
	ef["fase"] = "golpes"; ef["i"] = i; ef["gd"] = gd; ef["eco_i"] = false
	l.ja_acertou = false
	Especiais._solta(l)
	l.tocar(gd["anim"], PASSO_VEL, true)
	# emenda: começa um desenho antes do golpe esticar (pula a guarda), sem voltar ao quadro 0
	l.boneco.t = maxf(0.0, float(gd["ativo"][0]) - 2.0 / l.boneco.fps) if i > 0 else maxf(0.0, float(gd["ativo"][0]) - 3.0 / l.boneco.fps)
	# chega perto o bastante para o golpe pegar: anda nos primeiros quadros do golpe (até 36 px)
	ef["passo_px"] = 0.0
	if l.oponente:
		var d := (l.oponente.position.x - l.position.x) * l.olhando
		ef["passo_px"] = clampf(d - _dist_ideal(l, chave), 0.0, 36.0)

## distância entre os nós em que o golpe pega com folga (alcance medido no JSON + frente do corpo do alvo)
static func _dist_ideal(l: Lutador, chave: String) -> float:
	var gd: Dictionary = l.golpes.get(chave, {})
	var alc := float(gd.get("alcance", 50.0))
	var fr := l.oponente.frente_corpo() if l.oponente else 14.0
	return maxf(40.0, alc + fr - 8.0)

# ================================================================ (19/12) OPÇÕES DOS ANCESTRAIS DA PALAVRA
## O dono achou os dois ancestrais de hoje "bonecos genéricos segurando". Três opções, cada uma com forma própria:
##   "a" O Ancestral Maior: uma anciã gigante de véu e cajado se ergue atrás da Iskra e prende o alvo com a mão
##       (ideia de espírito guardião que surge atrás do lutador e age por ele).
##   "b" Mãos das Gerações: braços de pó dourado saem do chão: a mão velha de véu aperta o ombro, o braço de
##       guerreiro com bracelete puxa o braço para baixo e duas mãos de criança seguram o joelho.
##   "c" Coro das Três Gerações: anciã com cajado, guerreiro de elmo e escudo e uma criança de capuz giram em volta
##       do alvo e fecham: a anciã e o guerreiro seguram os ombros por trás, a criança puxa a mão.
## Chave: VARIANTE_PADRAO ("" = os ancestrais de hoje). Para testar sem mexer no código: -- --isk_ancestrais=a|b|c
## Só muda o desenho do PRENDER: dano, tempo (0,8 s / 0,3 s defendendo) e comando continuam os mesmos.
## Leve: polígonos e linhas, no máximo ~36 pontos de pó por efeito.
const VARIANTE_PADRAO := "c"
static var _variante := "?"
static var _xad2: ImageTexture = null
const VEU := [Color8(34, 22, 52), Color8(120, 112, 150), Color8(196, 192, 220), Color8(234, 232, 248), Color8(255, 255, 255)]
const BORDA := Color(0.0627, 0.0314, 0.0941, 0.85)

static func variante() -> String:
	if _variante == "?":
		_variante = VARIANTE_PADRAO
		for a in OS.get_cmdline_user_args():
			if a.begins_with("--isk_ancestrais="): _variante = a.split("=")[1]
	return _variante

## liga os dois nós da opção (fundo atrás dos lutadores, frente na frente), presos ao alvo
static func _opcao_fx(pai: Node, alvo: Lutador, p: Dictionary, v: String) -> void:
	var ol := float(alvo.olhando)
	var base := alvo.position
	var cab := alvo.posicao_osso("head") - base
	var mao := alvo.posicao_osso("hand_l") - base
	var pe := alvo.posicao_osso("foot_l") - base
	var joe := alvo.posicao_osso("calf_l") - base
	p["v"] = v
	p["hx"] = cab.x * ol
	p["mx"] = mao.x * ol; p["my"] = mao.y
	p["px"] = pe.x * ol; p["jx"] = joe.x * ol; p["jy"] = joe.y
	var isk := alvo.preso_por
	p["ix"] = 130.0; p["ih"] = 96.0
	if is_instance_valid(isk):
		p["ix"] = (isk.position.x - base.x) * ol
		p["ih"] = maxf(70.0, isk.position.y - isk.posicao_osso("head").y + 8.0)
	var vida := alvo.duracao_estado + 0.05
	if v == "a" and is_instance_valid(isk):
		_gigante(pai, isk, alvo, p, vida)
	for camada in ["isk_op_fundo", "isk_op_frente"]:
		var e := FxEsp.seguir(pai, camada, alvo, "", vida, p, Vector2.ZERO, 5 if camada == "isk_op_fundo" else 21)
		if e: e.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED

static func opcao(ci: CanvasItem, nome: String, t: float, p: Dictionary, vida: float) -> void:
	var frente := nome == "isk_op_frente"
	match String(p.get("v", "")):
		"a": _op_a(ci, t, p, vida, frente)
		"b": _op_b(ci, t, p, vida, frente)
		"c": _op_c(ci, t, p, vida, frente)

# ---------------------------------------------------------------- primitivas das opções
static func _tex2() -> ImageTexture:
	if _xad2 == null:
		var img := Image.create(2, 2, false, Image.FORMAT_RGBA8)
		img.fill(Color(0, 0, 0, 0))
		img.set_pixel(0, 0, Color.WHITE); img.set_pixel(1, 1, Color.WHITE)
		_xad2 = ImageTexture.create_from_image(img)
	return _xad2

## pontos de desenho (x para a frente da figura, y para cima negativo) para o nó: origem o, dir ±1, escala sx/sy,
## sh = inclinação para a frente que cresce com a altura (a figura se debruça)
static func _T(pts: Array, o: Vector2, dir: float, sx: float, sy: float, sh := 0.0) -> PackedVector2Array:
	var q := PackedVector2Array()
	for v in pts:
		var w: Vector2 = v
		q.append(Vector2(roundf(o.x + dir * (w.x + sh * w.y * w.y / 150.0) * sx), roundf(o.y + w.y * sy)))
	return q

static func _P(o: Vector2, dir: float, sx: float, sy: float, w: Vector2, sh := 0.0) -> Vector2:
	return Vector2(o.x + dir * (w.x + sh * w.y * w.y / 150.0) * sx, o.y + w.y * sy)

## passo 0: contorno de 1 px (4 cópias deslocadas); passo 1: miolo. Com luz (direção de onde vem a luz, em px):
## faixa de sombra do lado oposto (esc, 3 px) e fio de luz do lado da luz (clr, 1 px), recortados da própria forma
static func _parte(ci: CanvasItem, q: PackedVector2Array, cor: Color, passo: int, a: float,
		luz := Vector2.ZERO, esc := Color(0, 0, 0, 0), clr := Color(0, 0, 0, 0)) -> void:
	if q.size() < 3 or a <= 0.01: return
	if passo == 0:
		var c := Color(BORDA, BORDA.a * a)
		var ok := not Geometry2D.triangulate_polygon(q).is_empty()
		var fontes: Array = [q] if ok else Array(Geometry2D.offset_polygon(q, 0.01))
		for f in fontes:
			var qf: PackedVector2Array = f
			if qf.size() < 3 or (not ok and Geometry2D.triangulate_polygon(qf).is_empty()): continue
			for d in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
				var q2 := PackedVector2Array()
				for v in qf: q2.append(v + d)
				ci.draw_colored_polygon(q2, c)
		return
	if Geometry2D.triangulate_polygon(q).is_empty():
		# membro dobrado demais (polígono que se cruza): limpa com o Clipper e desenha as partes válidas
		for r in Geometry2D.offset_polygon(q, 0.01):
			if r.size() >= 3 and not Geometry2D.triangulate_polygon(r).is_empty():
				ci.draw_colored_polygon(r, Color(cor, cor.a * a))
		return
	ci.draw_colored_polygon(q, Color(cor, cor.a * a))
	if luz == Vector2.ZERO: return
	if esc.a > 0.0:
		var q3 := PackedVector2Array()
		for v in q: q3.append(v + (luz * 3.0).round())
		for r in Geometry2D.clip_polygons(q, q3):
			if r.size() < 3 or Geometry2D.is_polygon_clockwise(r) != Geometry2D.is_polygon_clockwise(q): continue
			ci.draw_colored_polygon(r, Color(esc, esc.a * a))
	if clr.a > 0.0:
		var q4 := PackedVector2Array()
		for v in q: q4.append(v - luz.round())
		for r in Geometry2D.clip_polygons(q, q4):
			if r.size() < 3 or Geometry2D.is_polygon_clockwise(r) != Geometry2D.is_polygon_clockwise(q): continue
			ci.draw_colored_polygon(r, Color(clr, clr.a * a))

## trama de xadrez por cima (pó, transparência de pixel art)
static func _trama(ci: CanvasItem, q: PackedVector2Array, cor: Color, a: float, fase := 0) -> void:
	if q.size() < 3 or a <= 0.01: return
	if Geometry2D.triangulate_polygon(q).is_empty(): return
	var uv := PackedVector2Array()
	for v in q: uv.append((v + Vector2(fase, 0)) * 0.5)
	ci.draw_colored_polygon(q, Color(cor, cor.a * a), uv, _tex2())

## membro afilado ao longo de uma linha de pontos (largura w0 -> w1)
static func _membro_pts(pts: Array, w0: float, w1: float) -> PackedVector2Array:
	var esq := PackedVector2Array(); var dir := PackedVector2Array()
	var n := pts.size()
	for i in n:
		var a: Vector2 = pts[maxi(0, i - 1)]; var b: Vector2 = pts[mini(n - 1, i + 1)]
		var tg := (b - a).normalized()
		var nr := Vector2(-tg.y, tg.x)
		var w := lerpf(w0, w1, float(i) / maxf(1.0, n - 1)) * 0.5
		var c: Vector2 = pts[i]
		esq.append((c + nr * w).round()); dir.append((c - nr * w).round())
	dir.reverse()
	esq.append_array(dir)
	return esq

static func _bez(a: Vector2, c: Vector2, b: Vector2, n: int, ate := 1.0) -> Array:
	var r := []
	for i in n + 1:
		var u := float(i) / n * ate
		r.append(a.lerp(c, u).lerp(c.lerp(b, u), u))
	return r

## mão: w = punho, ang = direção do antebraço, tam = comprimento da palma; fecha 0 (aberta) .. 1 (agarrando);
## curva = lado para onde os dedos fecham (+1/-1); dedos = 4 (adulto) ou 3 (criança); ossuda = dedos finos e longos
static func _mao(ci: CanvasItem, w: Vector2, ang: float, tam: float, fecha: float, curva: float, cor: Color,
		passo: int, a: float, dedos := 4, ossuda := false, luz := Vector2(0, -1)) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var esc := Color(o[1], 0.9); var clr := Color(o[4], 1.0)
	var u := Vector2(cos(ang), sin(ang)); var n := Vector2(-u.y, u.x)
	var lp := tam * 0.5
	var palma := PackedVector2Array([(w + n * lp * 0.8).round(), (w + u * tam * 0.75 + n * lp).round(),
		(w + u * tam * 0.75 - n * lp).round(), (w - n * lp * 0.8).round()])
	_parte(ci, palma, cor, passo, a, luz, esc, clr)
	var ld := tam * (0.62 if ossuda else 0.5)
	var wd := maxf(2.0, tam * (0.17 if ossuda else 0.23))
	if passo == 0: return          # dedos: cada um com o seu contorno, por cima do anterior (lê separado)
	# polegar
	var tb := w + u * tam * 0.25 + n * lp * 0.9 * -curva
	var ta := ang - curva * (0.9 - fecha * 0.5)
	var t1 := tb + Vector2(cos(ta), sin(ta)) * ld * 0.8
	var t2 := t1 + Vector2(cos(ta + curva * fecha * 0.8), sin(ta + curva * fecha * 0.8)) * ld * 0.4
	var dq := _membro_pts([tb, t1, t2], wd * 1.15, wd * 0.85)
	_parte(ci, dq, cor, 0, a); _parte(ci, dq, cor, 1, a, luz, Color(0, 0, 0, 0), clr)
	for i in dedos:
		var f := (float(i) / maxf(1.0, dedos - 1)) - 0.5
		var b0 := w + u * tam * 0.7 + n * (f * lp * 1.6)
		var abre := (1.0 - fecha) * f * 0.6
		var a1 := ang + abre + curva * fecha * 0.8
		var a2 := a1 + curva * fecha * 1.1
		var b1 := b0 + Vector2(cos(a1), sin(a1)) * ld * (1.0 - absf(f) * 0.3)
		var b2 := b1 + Vector2(cos(a2), sin(a2)) * ld * 0.7
		var fq := _membro_pts([b0, b1, b2], wd, wd * 0.8)
		_parte(ci, fq, cor, 0, a); _parte(ci, fq, cor, 1, a, luz, Color(0, 0, 0, 0), clr)
	if passo == 1 and a > 0.05:
		# nó dos dedos acesos
		var k0 := (w + u * tam * 0.7).round()
		ci.draw_rect(Rect2(k0.x, k0.y, 1, 1), Color(o[4], a))

## pó: n pontos subindo de uma área (cx, y0..y1), desenhados em 1 px
static func _po(ci: CanvasItem, cx: float, larg: float, y0: float, alt: float, n: int, t: float, a: float, sem: int) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	for i in n:
		var x := cx + (FxEsp.h(i * 3 + sem) - 0.5) * larg + sin(t * 6.0 + i) * 2.0
		var y := y0 - fposmod(t * (30.0 + FxEsp.h(i + sem) * 40.0) + FxEsp.h(i * 7 + sem) * alt, alt)
		ci.draw_rect(Rect2(roundf(x), roundf(y), 1, 1), Color(o[4] if i % 3 == 0 else o[3], a * (0.5 + FxEsp.h(i + 2) * 0.5)))

static func _sobe(x: float) -> float:   # ease out back
	var c := 1.6
	return 1.0 + (c + 1.0) * pow(x - 1.0, 3.0) + c * pow(x - 1.0, 2.0)

## anel de runas no chão em volta do alvo: metade de trás no fundo, metade da frente na frente
static func _anel_chao(ci: CanvasItem, cx: float, rx: float, ry: float, a: float, t: float, frente: bool) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var n := 24
	for i in n:
		var a0 := TAU * i / n; var a1 := TAU * (i + 1) / n
		var sf := sin((a0 + a1) * 0.5) > 0.0
		if sf != frente: continue
		var p0 := Vector2(cx + cos(a0) * rx, sin(a0) * ry); var p1 := Vector2(cx + cos(a1) * rx, sin(a1) * ry)
		if frente: FxEsp.lin(ci, p0 + Vector2(0, 1), p1 + Vector2(0, 1), Color(FxEsp.T, a * 0.6))
		FxEsp.lin(ci, p0, p1, Color(o[3] if frente else o[1], a * (1.0 if frente else 0.8)))
	for j in 5:
		var ang := t * 1.5 + TAU * j / 5.0
		if (sin(ang) > 0.0) != frente: continue
		_runa(ci, cx + cos(ang) * rx - 1, sin(ang) * ry - 6, j * 2 + 1, o[4], a)

const LUZ := Vector2(0.5, -1.0)   # luz de cima, um pouco do lado da Iskra (no nó do alvo, +x aponta para ela)

# ---------------------------------------------------------------- (a) O ANCESTRAL MAIOR
## uma ancestral gigante (2x) com a silhueta da própria Iskra no gesto da Palavra (quadro 7 do "special":
## cajado à frente e as fitas do véu abertas), em véu claro e pó dourado, se ergue atrás dela; a mão livre dela
## se estica por cima da arena e prende os ombros do alvo.
const A_QUADRO := 7
const A_ESC := 2.0
static var _mat_gig: ShaderMaterial = null
const ANCESTRAL_SHADER := preload("res://shaders/ancestral_iskra.gdshader")

static func _gigante(pai: Node, isk: Lutador, alvo: Lutador, p: Dictionary, vida: float) -> void:
	var an := isk.boneco.anim_de("special")
	if an.is_empty(): return
	var qs: Array = an["quadros"]
	var q: Dictionary = qs[mini(A_QUADRO, qs.size() - 1)]
	if _mat_gig == null:
		_mat_gig = ShaderMaterial.new(); _mat_gig.shader = ANCESTRAL_SHADER
	var g := Sprite2D.new()
	g.texture = q["tex"]; g.centered = false; g.offset = -Vector2(q["origem"])
	g.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	g.material = _mat_gig
	pai.add_child(g)
	var olh := float(isk.olhando)
	var pe := isk.position + Vector2(-olh * 20.0, 0.0)
	g.global_position = pe.round()
	g.z_index = 5                     # atrás dos dois lutadores
	g.modulate = Color(1, 1, 1, 0.92)
	g.scale = Vector2(olh * A_ESC * 1.25, 0.12)
	var ent := minf(0.2, vida * 0.4)
	var tw := g.create_tween()
	tw.tween_property(g, "scale", Vector2(olh * A_ESC, A_ESC), ent).set_trans(Tween.TRANS_BACK).set_ease(Tween.EASE_OUT)
	tw.tween_interval(maxf(0.0, vida - ent - 0.18))
	tw.tween_property(g, "modulate:a", 0.0, 0.18)
	tw.tween_callback(g.queue_free)
	# mão livre da gigante (hand_r do quadro) e cabeça, no espaço do nó do alvo
	var ppm := float(isk.boneco.ppm)
	var ol := float(alvo.olhando)
	var ossos: Dictionary = q["ossos"]
	var hr: Vector2 = ossos.get("hand_r", Vector2(0.35, 0.88))
	var ombro: Vector2 = ossos.get("upperarm_r", Vector2(0.1, 1.2))
	var mw := pe + Vector2(hr.x * ppm * A_ESC * olh, -hr.y * ppm * A_ESC)
	var sw := pe + Vector2(ombro.x * ppm * A_ESC * olh, -ombro.y * ppm * A_ESC)
	p["gmx"] = (mw.x - alvo.position.x) * ol; p["gmy"] = mw.y - alvo.position.y
	p["gsx"] = (sw.x - alvo.position.x) * ol; p["gsy"] = sw.y - alvo.position.y
	p["gbx"] = (pe.x - alvo.position.x) * ol

static func _op_a(ci: CanvasItem, t: float, p: Dictionary, vida: float, frente: bool) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var hk := float(p.get("hk", 66.0)); var hx := float(p.get("hx", 0.0))
	var ox := float(p.get("ox", 0.0)); var oy := float(p.get("oy", -44.0)); var cx := float(p.get("cx", 0.0))
	var gm := Vector2(float(p.get("gmx", 60.0)), float(p.get("gmy", -110.0)))
	var gb := float(p.get("gbx", 150.0))
	var ent := minf(0.2, vida * 0.4)
	var sai := clampf((t - (vida - 0.18)) / 0.18, 0.0, 1.0)
	var a := clampf((t - ent * 0.5) / 0.05, 0.0, 1.0) * (1.0 - sai)
	if not frente:
		# pó subindo do chão onde a gigante nasce
		var ap := clampf(t / 0.03, 0.0, 1.0) * (1.0 - sai)
		_po(ci, gb, 50.0, 0.0, 70.0, 18, t, ap, 3)
		var k := clampf(t / ent, 0.0, 1.0)
		for sgn in [-1.0, 1.0]:
			var x0: float = gb + float(sgn) * (10.0 + k * 34.0)
			FxEsp.lin(ci, Vector2(x0, -1), Vector2(x0 + float(sgn) * 10.0, -1), Color(o[3], ap * (1.0 - k)))
	if a <= 0.01: return
	# braço de luz: sai da mão livre da gigante, passa por cima e desce nos ombros do alvo
	var H := Vector2(lerpf(hx, ox, 0.45) + 2.0, lerpf(-hk, oy, 0.3) - 4.0)
	var alc := clampf((t - ent * 0.6) / (ent * 0.6), 0.0, 1.0)
	alc = 1.0 - pow(1.0 - alc, 3.0)
	var ctrl := Vector2(lerpf(gm.x, H.x, 0.45), minf(gm.y, H.y) - 26.0)
	var pts := _bez(gm, ctrl, H, 10, alc)
	var W: Vector2 = pts[pts.size() - 1]
	var ang := (W - (pts[pts.size() - 2] as Vector2)).angle()
	var fecha := clampf((t - ent * 1.2) / 0.07, 0.0, 1.0)
	var ouro := Color(o[2], 0.55); var ouro_c := Color(o[3], 0.95)
	var tam := 20.0
	if not frente:
		# o braço inteiro, em pó (miolo em xadrez, borda clara), atrás dos lutadores
		var q := _membro_pts(pts, 20.0, 12.0)
		_parte(ci, q, Color(o[1], 0.35), 0, a)
		_trama(ci, q, Color(o[3], 0.9), a, int(t * 12.0) % 2)
		for i in q.size(): FxEsp.lin(ci, q[i], q[(i + 1) % q.size()], Color(VEU[4], a * 0.9))
		# punho da manga de véu na saída da mão da gigante
		_parte(ci, _membro_pts([gm, gm.lerp(pts[2], 0.6)], 20.0, 15.0), Color(VEU[3], 0.8), 1, a, LUZ, Color(VEU[1], 0.8), Color(VEU[4], 1.0))
	else:
		# antebraço e mão na frente do alvo (a parte que toca nele)
		var n := pts.size()
		var fim := pts.slice(maxi(0, n - 4), n)
		var q2 := _membro_pts(fim, 13.0, 12.0)
		_parte(ci, q2, Color(o[1], 0.35), 0, a)
		_trama(ci, q2, Color(o[3], 0.9), a, int(t * 12.0) % 2)
		for passo in 2:
			_mao(ci, W, ang, tam, fecha, 1.0, ouro_c, passo, a, 4, true, LUZ)
		if fecha > 0.0:
			# o peso da mão: o alvo afunda (riscos de impacto no chão e anel de runas nos joelhos)
			var k2 := clampf((t - ent * 1.2) / 0.2, 0.0, 1.0)
			for sgn in [-1.0, 1.0]:
				var x0: float = cx + float(sgn) * (16.0 + k2 * 16.0)
				FxEsp.lin(ci, Vector2(x0, -1), Vector2(x0 + float(sgn) * 6.0, -1), Color(o[4], a * (1.0 - k2)))
			for j in 3:
				var rr := 4.0 + k2 * 10.0 + j * 3.0
				FxEsp.anel_tracejado(ci, W + Vector2(4, 2), rr, rr * 0.6, 10, Color(o[4], a * (1.0 - k2) * 0.8), t * 2.0)
		_po(ci, W.x, 20.0, W.y + 8.0, 16.0, 8, t, a * fecha, 11)

# ---------------------------------------------------------------- (b) MÃOS DAS GERAÇÕES
## três gerações de braços saem do chão: a anciã (fina, manga de véu, aperta o ombro por trás), o guerreiro
## (grosso, bracelete de bronze, segura o braço da frente) e a criança (duas mãos pequenas no joelho)
static func _op_b(ci: CanvasItem, t: float, p: Dictionary, vida: float, frente: bool) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var ox := float(p.get("ox", 0.0)); var oy := float(p.get("oy", -44.0)); var cx := float(p.get("cx", 0.0))
	var mx := float(p.get("mx", 10.0)); var my := float(p.get("my", -60.0))
	var jx := float(p.get("jx", 14.0)); var jy := float(p.get("jy", -12.0))
	var sai := clampf((t - (vida - 0.16)) / 0.16, 0.0, 1.0)
	var a := clampf(t / 0.03, 0.0, 1.0) * (1.0 - sai * 0.6)
	if a <= 0.01: return
	var vel := clampf(vida / 0.85, 0.45, 1.0)          # preso só 0,3 s (defendeu): tudo mais rápido
	var ouro := Color(o[2], 1.0); var ouro_c := Color(o[3], 1.0)
	var esc := Color(o[1], 1.0); var clr := Color(o[4], 1.0)
	var pulso := clampf(t / (0.1 * vel), 0.0, 1.0)
	_anel_chao(ci, cx, lerpf(10.0, 34.0, pulso), lerpf(2.0, 5.0, pulso), a, t, frente)
	# [raiz, controle, punho, larg0, larg1, palma, atraso, curva, tipo]
	var bracos := [
		[Vector2(cx - 26, 2), Vector2(cx - 32, oy + 10), Vector2(ox - 14, oy - 12), 9.0, 6.0, 15.0, 0.0, 1.0, "anciã"],
		[Vector2(cx + 38, 2), Vector2(cx + 40, my + 22), Vector2(mx + 14, my + 12), 14.0, 10.0, 15.0, 0.05, -1.0, "guerreiro"],
		[Vector2(jx + 20, 2), Vector2(jx + 22, jy + 6), Vector2(jx + 10, jy + 1), 7.0, 6.0, 9.0, 0.1, -1.0, "criança"],
		[Vector2(jx - 12, 2), Vector2(jx - 14, jy + 8), Vector2(jx - 6, jy + 3), 7.0, 6.0, 8.5, 0.13, 1.0, "criança"],
	]
	for b in bracos:
		var atr: float = float(b[6]) * vel
		var r := clampf((t - atr) / (0.12 * vel), 0.0, 1.0)
		r = 1.0 - pow(1.0 - r, 2.0)
		if sai > 0.0: r *= 1.0 - sai * 0.9            # afundam de volta no chão
		if r <= 0.02: continue
		var fecha := clampf((t - atr - 0.12 * vel) / (0.06 * vel), 0.0, 1.0) * (1.0 - sai)
		var tipo: String = b[8]
		var raiz: Vector2 = b[0]; var ctrl: Vector2 = b[1]; var alvo_p: Vector2 = b[2]
		var pts := _bez(raiz, ctrl, alvo_p, 8, r)
		var w: Vector2 = pts[pts.size() - 1]; var w0: Vector2 = pts[pts.size() - 2]
		var ang := (w - w0).angle()
		var braco_na_frente := tipo != "anciã"     # o da anciã sobe por trás do alvo; a mão vem por cima do ombro
		var tam: float = b[5]
		for passo in 2:
			if braco_na_frente == frente:
				if tipo == "anciã":
					var mg := pts.slice(0, maxi(2, int(pts.size() * 0.75)))
					_parte(ci, _membro_pts(mg, 17.0, 11.0), Color(VEU[3], 0.92), passo, a, LUZ, Color(VEU[1], 0.9), Color(VEU[4], 1.0))
				_parte(ci, _membro_pts(pts, float(b[3]), float(b[4])), ouro, passo, a, LUZ, esc, clr)
			if frente:
				_mao(ci, w, ang, tam, fecha, float(b[7]), ouro_c, passo, a, 3 if tipo == "criança" else 4, tipo == "anciã", LUZ)
		if frente == braco_na_frente:
			var n := pts.size()
			if tipo == "guerreiro" and n > 6:
				# bracelete de bronze com rebites
				for kk in [0.55, 0.68]:
					var i0 := mini(n - 2, int(n * kk))
					var q: Vector2 = pts[i0]; var q2: Vector2 = pts[i0 + 1]
					var nn := (q2 - q).normalized(); nn = Vector2(-nn.y, nn.x)
					FxEsp.lin(ci, (q + nn * 7.0).round(), (q - nn * 7.0).round(), Color(FxEsp.T, a * 0.8), 3)
					FxEsp.lin(ci, (q + nn * 6.0).round(), (q - nn * 6.0).round(), Color8(176, 112, 44, int(255 * a)), 2)
					FxEsp.px(ci, roundf(q.x), roundf(q.y), Color(o[4], a))
			elif tipo == "anciã" and n > 4:
				# fita de runas na manga
				for j in 3:
					var q: Vector2 = pts[mini(n - 1, 1 + j * 2)]
					_runa(ci, q.x - 1, q.y - 2, j + 5, o[2], a * 0.9)
			elif tipo == "criança" and n > 3:
				var q: Vector2 = pts[n - 2]
				FxEsp.r(ci, q.x - 2, q.y, 4, 1, Color(VEU[4], a))   # fitinha no pulso
		# pó onde o braço rompe o chão
		if frente and r < 1.0:
			for i in 5:
				FxEsp.px(ci, raiz.x + (i - 2) * 3.0, -1.0 - FxEsp.h(i + int(t * 30.0)) * 7.0 * (1.0 - r), Color(o[3], a))
	if frente:
		_po(ci, cx, 64.0, 0.0, 40.0, 12, t, a * 0.8, 5)

# ---------------------------------------------------------------- (c) CORO DAS TRÊS GERAÇÕES
const C_ANC_VESTE := [Vector2(-8, -66), Vector2(8, -68), Vector2(14, -60), Vector2(14, -46), Vector2(13, -34),
	Vector2(16, -20), Vector2(20, -6), Vector2(23, 0), Vector2(18, -2), Vector2(13, 0), Vector2(7, -2), Vector2(1, 0),
	Vector2(-5, -2), Vector2(-10, 0), Vector2(-16, 0), Vector2(-15, -14), Vector2(-15, -32), Vector2(-13, -50), Vector2(-11, -60)]
const C_ANC_VEU := [Vector2(-2, -88), Vector2(6, -91), Vector2(14, -89), Vector2(20, -84), Vector2(24, -76),
	Vector2(20, -73), Vector2(18, -66), Vector2(12, -62), Vector2(4, -60), Vector2(-4, -59), Vector2(-10, -56),
	Vector2(-12, -46), Vector2(-14, -34), Vector2(-16, -24), Vector2(-22, -18), Vector2(-21, -30), Vector2(-19, -42),
	Vector2(-16, -56), Vector2(-13, -68), Vector2(-10, -78), Vector2(-6, -85)]
const C_ANC_ROSTO := [Vector2(14, -82), Vector2(19, -81), Vector2(20, -78), Vector2(22, -76), Vector2(20, -74),
	Vector2(20, -71), Vector2(16, -69), Vector2(13, -74)]
const C_GUE_CAPA := [Vector2(-10, -86), Vector2(-20, -62), Vector2(-27, -26), Vector2(-22, -28), Vector2(-18, -20),
	Vector2(-14, -30), Vector2(-11, -60)]
const C_GUE_PERNA_T := [Vector2(-6, -48), Vector2(0, -46), Vector2(-4, -24), Vector2(-6, -4), Vector2(-12, 0),
	Vector2(-13, -3), Vector2(-10, -6), Vector2(-10, -24)]
const C_GUE_PERNA_F := [Vector2(2, -46), Vector2(8, -48), Vector2(14, -26), Vector2(16, -4), Vector2(21, -2),
	Vector2(21, 0), Vector2(10, 0), Vector2(9, -24)]
const C_GUE_TRONCO := [Vector2(-13, -86), Vector2(-4, -90), Vector2(7, -90), Vector2(14, -86), Vector2(16, -80),
	Vector2(13, -70), Vector2(9, -56), Vector2(10, -48), Vector2(-8, -48), Vector2(-9, -58), Vector2(-12, -70), Vector2(-15, -80)]
const C_GUE_SAIOTE := [Vector2(-9, -50), Vector2(11, -50), Vector2(13, -30), Vector2(7, -34), Vector2(2, -29),
	Vector2(-3, -34), Vector2(-9, -30)]
const C_GUE_ELMO := [Vector2(-6, -89), Vector2(-8, -97), Vector2(-5, -104), Vector2(2, -107), Vector2(8, -105),
	Vector2(12, -100), Vector2(15, -95), Vector2(11, -93), Vector2(10, -89), Vector2(4, -88)]
const C_GUE_CRISTA := [Vector2(-2, -106), Vector2(-2, -113), Vector2(-7, -110), Vector2(-9, -118), Vector2(-14, -112),
	Vector2(-18, -119), Vector2(-21, -112), Vector2(-28, -115), Vector2(-26, -108), Vector2(-16, -107), Vector2(-6, -104)]
const C_CRI_PERNA_T := [Vector2(-6, -20), Vector2(-1, -20), Vector2(-2, -4), Vector2(-1, 0), Vector2(-8, 0), Vector2(-7, -6)]
const C_CRI_PERNA_F := [Vector2(1, -20), Vector2(6, -20), Vector2(7, -5), Vector2(10, -2), Vector2(10, 0), Vector2(2, 0), Vector2(2, -6)]
const C_CRI_CORPO := [Vector2(-7, -44), Vector2(7, -44), Vector2(9, -34), Vector2(12, -20), Vector2(10, -17),
	Vector2(-10, -17), Vector2(-12, -20), Vector2(-9, -34)]
const C_CRI_CAPUZ := [Vector2(-8, -43), Vector2(-11, -50), Vector2(-10, -58), Vector2(-15, -65), Vector2(-7, -62),
	Vector2(-2, -65), Vector2(6, -64), Vector2(11, -59), Vector2(12, -51), Vector2(9, -44)]
const C_CRI_ROSTO := [Vector2(4, -59), Vector2(10, -56), Vector2(10, -49), Vector2(5, -47), Vector2(3, -53)]

# ---------------------------------------------------------------- (c) desenho com volume (19/12, v2)
## O dono escolheu a (c). Na v1 as três figuras se amontoavam em cima do alvo, eram chapadas e a anciã cobria o
## alvo. Na v2, julgada a 480x270 na câmera lateral:
##   - lugar fixo para cada uma, sem cobrir o alvo: a anciã flutua ATRÁS, do lado de lá do alvo (mão por cima do
##     ombro de trás); o guerreiro fica NA FRENTE, do lado da Iskra, a um passo do joelho (só o braço chega ao
##     ombro); a criança fica EMBAIXO, atrás das costas do alvo, puxando o cinto/capa;
##   - volume: cada peça tem base, sombra (3 px + faixa de trama), luz (2 px) e brilho (1 px), com contorno escuro
##     de 1 px; peças de trás num tom mais escuro; a parte de baixo de cada figura é pó (trama), não um pé chapado;
##   - véu/capa/crista/cachecol ondulam; rastro de pó enquanto giram; sobem do chão em espiral (revelando de baixo
##     para cima a partir de uma faixa de pó) e se desfazem em pó de cima para baixo no fim.
## Leve: polígonos (recorte Geometry2D só nas peças que cruzam a faixa), no máximo ~30 pontos de pó por quadro.
const CV_OURO := [Color8(250, 174, 62), Color8(152, 86, 24), Color8(255, 214, 124), Color8(255, 248, 214)]
const CV_OURO_E := [Color8(186, 114, 38), Color8(96, 54, 18), Color8(250, 174, 62), Color8(255, 206, 108)]
const CV_OURO_C := [Color8(255, 202, 100), Color8(196, 128, 44), Color8(255, 230, 158), Color8(255, 250, 222)]
const CV_VEU := [Color8(194, 190, 220), Color8(112, 104, 146), Color8(234, 232, 248), Color8(255, 255, 255)]
const CV_VEU_E := [Color8(144, 136, 176), Color8(78, 70, 108), Color8(194, 190, 220), Color8(226, 224, 242)]
const CV_BRONZE := [Color8(172, 110, 46), Color8(98, 56, 22), Color8(224, 162, 82), Color8(255, 226, 150)]
const CV_ROSTO := [Color8(52, 34, 60), Color8(30, 18, 40), Color8(80, 60, 90), Color8(120, 100, 130)]

# janela do sólido (y em px do nó): acima de _js0 e abaixo de _js1 não há corpo; entre _js1 e _jp1 é pó (trama);
# _jtopo > 0 = faixa de pó acima de _js0 (a figura se desfazendo)
static var _js0 := -9999.0
static var _js1 := 9999.0
static var _jp1 := 9999.0
static var _jtopo := 0.0
static var _jao := 9999.0     # abaixo daqui, sombra de baixo em trama (a figura escurece para os pés)
static var _jfase := 0        # fase da trama do pó (cintila)

static func _jan(y0: float, y1: float, p1: float, topo: float) -> void:
	_js0 = y0; _js1 = y1; _jp1 = p1; _jtopo = topo

static func _vis(y: float) -> bool:
	return y >= _js0 and y <= _js1

## recorta q na faixa y0..y1 (só chama o Clipper se a peça cruzar a faixa)
static func _faixa(q: PackedVector2Array, y0: float, y1: float) -> Array:
	if y1 <= y0: return []
	var ymin := INF; var ymax := -INF
	for v in q:
		ymin = minf(ymin, v.y); ymax = maxf(ymax, v.y)
	if ymin >= y0 and ymax <= y1: return [q]
	if ymax <= y0 or ymin >= y1: return []
	var R := PackedVector2Array([Vector2(-4000, y0), Vector2(4000, y0), Vector2(4000, y1), Vector2(-4000, y1)])
	return Geometry2D.intersect_polygons(q, R)

## borda irregular de quem se desfaz (px, por coluna de 2 px)
static func _serra(x: float) -> float:
	return FxEsp.h(int(floorf(x * 0.5)) + 11) * 7.0 - 3.5

## como _faixa, mas a borda de cima (y0) e, se y1s, a de baixo seguem _serra (o pó comendo a figura)
static func _faixa_serra(q: PackedVector2Array, y0: float, y1: float, y1s: bool) -> Array:
	var xmin := INF; var xmax := -INF; var ymin := INF; var ymax := -INF
	for v in q:
		xmin = minf(xmin, v.x); xmax = maxf(xmax, v.x); ymin = minf(ymin, v.y); ymax = maxf(ymax, v.y)
	if ymax <= y0 - 4.0 or ymin >= y1 + (4.0 if y1s else 0.0): return []
	var R := PackedVector2Array()
	var x := floorf(xmin * 0.5) * 2.0 - 2.0
	while x <= xmax + 2.0:
		R.append(Vector2(x, y0 + _serra(x))); R.append(Vector2(x + 2.0, y0 + _serra(x)))
		x += 2.0
	if y1s:
		var x2 := x
		while x2 >= floorf(xmin * 0.5) * 2.0 - 2.0:
			R.append(Vector2(x2, y1 + _serra(x2 - 2.0))); R.append(Vector2(x2 - 2.0, y1 + _serra(x2 - 2.0)))
			x2 -= 2.0
	else:
		R.append(Vector2(x, y1)); R.append(Vector2(floorf(xmin * 0.5) * 2.0 - 2.0, y1))
	return Geometry2D.intersect_polygons(q, R)

static func _poli(ci: CanvasItem, q: PackedVector2Array, c: Color) -> void:
	if q.size() < 3: return
	if not Geometry2D.triangulate_polygon(q).is_empty():
		ci.draw_colored_polygon(q, c); return
	for r in Geometry2D.offset_polygon(q, 0.01):
		if r.size() >= 3 and not Geometry2D.triangulate_polygon(r).is_empty():
			ci.draw_colored_polygon(r, c)

static func _recorte(ci: CanvasItem, q: PackedVector2Array, d: Vector2, c: Color, trama := false) -> void:
	var q2 := PackedVector2Array()
	for v in q: q2.append(v + d)
	var hor := Geometry2D.is_polygon_clockwise(q)
	for r in Geometry2D.clip_polygons(q, q2):
		if r.size() < 3 or Geometry2D.is_polygon_clockwise(r) != hor: continue
		if trama: _trama(ci, r, c, 1.0)
		else: _poli(ci, r, c)

## peça com volume. m = [base, sombra, luz, brilho]; lz = de onde vem a luz (px); passo 0 contorno, 1 miolo;
## sep = contorno próprio também no passo 1 (peça que precisa se separar da de baixo: cabeça, escudo, capuz)
static func _pv(ci: CanvasItem, q: PackedVector2Array, m: Array, passo: int, a: float, lz: Vector2, fase := 0, sep := false) -> void:
	if q.size() < 3 or a <= 0.01: return
	fase += _jfase
	if passo == 1 and sep: _pv(ci, q, m, 0, a, lz)
	if passo == 0:
		var c := Color(BORDA, BORDA.a * a)
		for d in [Vector2(1, 0), Vector2(-1, 0), Vector2(0, 1), Vector2(0, -1)]:
			var q2 := PackedVector2Array()
			for v in q: q2.append(v + d)
			for pc in (_faixa_serra(q2, _js0, _js1, false) if _jtopo > 0.0 else _faixa(q2, _js0, _js1)): _poli(ci, pc, c)
		return
	var d1 := (lz * 3.0).round(); var d2 := (lz * 7.0).round(); var dl := (lz * 2.0).round(); var db := lz.round()
	for pc in (_faixa_serra(q, _js0, _js1, false) if _jtopo > 0.0 else _faixa(q, _js0, _js1)):
		var qq: PackedVector2Array = pc
		if qq.size() < 3: continue
		_poli(ci, qq, Color(m[0], a))
		if Geometry2D.triangulate_polygon(qq).is_empty(): continue
		_recorte(ci, qq, d2, Color(m[1], a * 0.9), true)     # meia-sombra em trama
		_recorte(ci, qq, d1, Color(m[1], a))                 # sombra
		_recorte(ci, qq, -dl, Color(m[2], a))                # luz
		_recorte(ci, qq, -db, Color(m[3], a))                # brilho de 1 px
		for pa in _faixa(qq, _jao, _js1): _trama(ci, pa, Color(m[1], 0.9), a, fase)   # escurece para os pés
	for pc in _faixa(q, maxf(_js1, _js0 + 3.0), _jp1): _trama(ci, pc, Color(m[2], 0.95), a, fase)
	if _jtopo > 0.0:
		for pc in _faixa_serra(q, _js0 - _jtopo, _js0, true): _trama(ci, pc, Color(m[3], 0.9), a, fase + 1)

## ondulação de pano: pontos abaixo de y_raiz (local) vão para trás (-x) e ondulam; amp em px
static func _ond(pts: Array, t: float, amp: float, y_raiz: float, alcance: float, fase := 0.0) -> Array:
	var r := []
	for v in pts:
		var w: Vector2 = v
		var k := clampf((w.y - y_raiz) / alcance, 0.0, 1.4)
		w.x -= amp * k * (0.65 + 0.35 * sin(t * 11.0 + w.y * 0.18 + fase))
		w.y += amp * 0.25 * k * sin(t * 9.0 + w.x * 0.3 + fase)
		r.append(w)
	return r

# formas novas da v2 (x para a frente da figura, y para cima negativo)
const CV_ANC_CAJADO_TOPO := [Vector2(-19, -104), Vector2(-21, -110), Vector2(-19, -115), Vector2(-14, -117),
	Vector2(-10, -114), Vector2(-10, -110), Vector2(-13, -108), Vector2(-14, -111), Vector2(-16, -111), Vector2(-17, -108),
	Vector2(-16, -104)]
const CV_ANC_CAUDA := [Vector2(-15, -14), Vector2(-26, -10), Vector2(-36, -4), Vector2(-30, -2), Vector2(-20, -3),
	Vector2(-8, -1)]
const CV_GUE_ESCUDO_N := 12
const CV_GUE_ELMO := [Vector2(-7, -90), Vector2(-9, -97), Vector2(-6, -104), Vector2(1, -107), Vector2(8, -105),
	Vector2(13, -100), Vector2(15, -94), Vector2(15, -88), Vector2(12, -86), Vector2(8, -88), Vector2(-4, -88),
	Vector2(-10, -85), Vector2(-13, -88)]
const CV_GUE_VISEIRA := [Vector2(8, -99), Vector2(15, -99), Vector2(15, -91), Vector2(12, -89), Vector2(9, -92)]

## uma figura do coro (v2). B = pé (no nó), dir = para onde olha, s = escala, m = onde a mão segura, alc 0..1,
## fecha 0..1, vel = quanto está girando (0..1, ondula mais), camada "corpo" (corpo + braço até o cotovelo) ou
## "mao" (antebraço e mão, na frente do alvo)
static func _fig_v2(ci: CanvasItem, tipo: String, B: Vector2, dir: float, s: float, m: Vector2, alc: float,
		fecha: float, a: float, t: float, camada: String, vel: float) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var lz := Vector2(0.6 * dir, -1.0)          # luz de cima e de dentro do cerco (o anel de runas do alvo)
	var amp := 2.0 + vel * 6.0
	var S: Vector2; var L: float; var w0: float; var w1: float; var tam: float
	match tipo:
		"anciã": S = _P(B, dir, s, s, Vector2(10, -70)); L = 58.0 * s; w0 = 6.0 * s; w1 = 5.0 * s; tam = 10.0 * s
		"guerreiro": S = _P(B, dir, s, s, Vector2(8, -82)); L = 64.0 * s; w0 = 9.0 * s; w1 = 8.0 * s; tam = 11.0 * s
		_: S = _P(B, dir, s, s, Vector2(4, -38)); L = 40.0 * s; w0 = 5.0 * s; w1 = 4.0 * s; tam = 7.0 * s
	var repouso := S + Vector2(dir * L * 0.25, L * 0.55)
	var H := repouso.lerp(m, alc)
	var d := minf(S.distance_to(H), L * 0.98)
	if S.distance_to(H) > L * 0.98: H = S + (H - S).normalized() * L * 0.98
	var meio := S.lerp(H, 0.5)
	var nrm := (H - S).normalized(); nrm = Vector2(-nrm.y, nrm.x)
	if nrm.y < 0.0: nrm = -nrm
	var E := meio + nrm * sqrt(maxf(0.0, L * L * 0.25 - d * d * 0.25))
	var ang := (H - E).angle()
	if camada == "corpo":
		for passo in 2:
			match tipo:
				"anciã":
					# cajado (atrás de tudo), véu, manto, rosto, manga do braço de trás
					var c0 := _P(B, dir, s, s, Vector2(-16, -105)); var c1 := _P(B, dir, s, s, Vector2(-12, -6))
					_pv(ci, _membro_pts([c0, c0.lerp(c1, 0.5) + Vector2(dir, 0), c1], 3.0, 2.0), CV_OURO_E, passo, a, lz)
					_pv(ci, _T(CV_ANC_CAJADO_TOPO, B, dir, s, s), CV_OURO_C, passo, a, lz)
					_pv(ci, _T(_ond(C_ANC_VEU, t, amp, -70.0, 50.0), B, dir, s, s), CV_VEU_E, passo, a, lz, 1)
					_pv(ci, _T(_ond(CV_ANC_CAUDA, t, amp * 1.5, -16.0, 14.0, 2.0), B, dir, s, s), CV_OURO_E, passo, a, lz)
					_pv(ci, _T(_ond(C_ANC_VESTE, t, amp * 0.5, -30.0, 30.0), B, dir, s, s), CV_OURO, passo, a, lz)
					# capuz do véu por cima da cabeça (a parte da frente, mais clara)
					_pv(ci, _T([Vector2(-2, -88), Vector2(6, -91), Vector2(14, -89), Vector2(20, -84), Vector2(16, -80),
						Vector2(10, -84), Vector2(2, -80), Vector2(-4, -72), Vector2(-8, -76)], B, dir, s, s), CV_VEU, passo, a, lz)
					_pv(ci, _T(C_ANC_ROSTO, B, dir, s, s), CV_OURO_C, passo, a, lz, 0, true)
					var mt := _P(B, dir, s, s, Vector2(-14, -54))
					_pv(ci, _membro_pts([_P(B, dir, s, s, Vector2(-4, -66)), _P(B, dir, s, s, Vector2(-9, -59)), mt], 7.0 * s, 6.0 * s), CV_VEU_E, passo, a, lz)
					_pv(ci, _membro_pts([mt + Vector2(0, -3), mt + Vector2(0, 4)], 5.0 * s, 5.0 * s), CV_OURO_C, passo, a, lz)
				"guerreiro":
					_pv(ci, _T(_ond(C_GUE_CAPA, t, amp * 1.2, -80.0, 50.0), B, dir, s, s), CV_VEU_E, passo, a, lz, 1)
					_pv(ci, _T(C_GUE_PERNA_T, B, dir, s, s), CV_OURO_E, passo, a, lz)
					_pv(ci, _T(C_GUE_PERNA_F, B, dir, s, s), CV_OURO, passo, a, lz)
					_pv(ci, _T(C_GUE_TRONCO, B, dir, s, s), CV_OURO, passo, a, lz)
					_pv(ci, _T(_ond(C_GUE_SAIOTE, t, amp * 0.4, -46.0, 16.0), B, dir, s, s), CV_VEU, passo, a, lz)
					_pv(ci, _T(CV_GUE_ELMO, B, dir, s, s), CV_OURO_C, passo, a, lz, 0, true)
					if passo == 1:
						_pv(ci, _T(CV_GUE_VISEIRA, B, dir, s, s), CV_ROSTO, 1, a, lz)
						var ab := _T([Vector2(-8, -93), Vector2(14, -100), Vector2(14, -98), Vector2(-8, -91)], B, dir, s, s)
						_pv(ci, ab, CV_BRONZE, 1, a, lz)   # faixa de bronze do elmo
					_pv(ci, _T(_ond(C_GUE_CRISTA, t, amp * 0.8, -106.0, -14.0, 1.0), B, dir, s, s), CV_VEU, passo, a, lz)
					# escudo redondo no braço de trás, virado para a câmera: aro, miolo e bossa
					var ec := _P(B, dir, s, s, Vector2(-11, -62))
					var esc := PackedVector2Array(); var mio := PackedVector2Array()
					for i in CV_GUE_ESCUDO_N:
						var u := TAU * i / CV_GUE_ESCUDO_N
						esc.append((ec + Vector2(cos(u) * 11.0 * s, sin(u) * 14.0 * s)).round())
						mio.append((ec + Vector2(cos(u) * 8.0 * s, sin(u) * 11.0 * s)).round())
					_pv(ci, esc, CV_BRONZE, passo, a, lz, 0, true)
					if passo == 1: _pv(ci, mio, CV_OURO_E, 1, a, lz)
				_:
					_pv(ci, _T(C_CRI_PERNA_T, B, dir, s, s), CV_OURO_E, passo, a, lz)
					_pv(ci, _T(C_CRI_PERNA_F, B, dir, s, s), CV_OURO, passo, a, lz)
					var c0 := _P(B, dir, s, s, Vector2(-6, -44))
					var cc := []
					for i in 6: cc.append(c0 + Vector2(-dir * i * 4.0 * s, i * 1.2 + sin(t * 12.0 + i) * (1.0 + vel * 2.0)))
					_pv(ci, _membro_pts(cc, 4.0, 2.0), CV_VEU_E, passo, a, lz, 1)   # cachecol voando para trás
					_pv(ci, _T(C_CRI_CORPO, B, dir, s, s), CV_OURO, passo, a, lz)
					_pv(ci, _T(_ond(C_CRI_CAPUZ, t, amp * 0.6, -60.0, -8.0), B, dir, s, s), CV_VEU, passo, a, lz, 0, true)
					if passo == 1: _pv(ci, _T(C_CRI_ROSTO, B, dir, s, s), CV_ROSTO, 1, a, lz)
			# braço da frente até o cotovelo (manga de véu na anciã e na criança)
			var mb: Array = CV_OURO if tipo == "guerreiro" else CV_VEU_E
			_pv(ci, _membro_pts([S, S.lerp(E, 0.5), E], w0 + (1.0 if tipo == "guerreiro" else 4.0), w0 + (0.0 if tipo == "guerreiro" else 2.0)), mb, passo, a, lz)
		# detalhes (só onde o sólido aparece)
		match tipo:
			"anciã":
				var e0 := _P(B, dir, s, s, Vector2(17, -78)).round()
				if _vis(e0.y):
					_r(ci, e0.x, e0.y, 1, 1, Color(FxEsp.T, a))
					_r(ci, e0.x - dir, e0.y - 1, 2, 1, Color(o[1], a))
				var f0 := _P(B, dir, s, s, Vector2(-13, -46)); var f1 := _P(B, dir, s, s, Vector2(14, -46))
				if _vis(f0.y):
					FxEsp.lin(ci, f0, f1, Color(CV_BRONZE[1], a), 2)
					_runa(ci, lerpf(f0.x, f1.x, 0.55) - 1, f0.y - 2, 3, o[4], a)
				for j in 3:
					var q := _P(B, dir, s, s, Vector2(-6 + j * 7, -38 + j * 3))
					if _vis(q.y + 10): FxEsp.lin(ci, q, q + Vector2(dir * j, 12) * s, Color(CV_OURO[1], a * 0.8))
				# runa acesa no gancho do cajado, com brilho que pulsa
				var ct := _P(B, dir, s, s, Vector2(-15, -112))
				if _vis(ct.y):
					var pul := 0.6 + 0.4 * sin(t * 14.0)
					FxEsp.anel(ci, ct, 5.0 * s, 5.0 * s, 8, Color(o[4], a * 0.5 * pul), t * 3.0, 1)
					_runa(ci, ct.x - 1, ct.y - 2, 2, o[4], a)
					FxEsp.px(ci, ct.x + dir * 4, ct.y - 4, Color(o[4], a * pul))
			"guerreiro":
				var e0 := _P(B, dir, s, s, Vector2(12, -96)).round()
				if _vis(e0.y):
					_r(ci, e0.x, e0.y, 2, 1, Color(o[4], a))                              # olho aceso na viseira
					var na := _P(B, dir, s, s, Vector2(10, -99)).round()                 # nasal do elmo
					_r(ci, na.x, na.y, 1, 7, Color(CV_OURO_C[1], a))
				var ec := _P(B, dir, s, s, Vector2(-11, -62))
				if _vis(ec.y):
					_r(ci, ec.x - 2, ec.y - 2, 4, 4, Color(CV_BRONZE[1], a)); _r(ci, ec.x - 1, ec.y - 2, 2, 2, Color(CV_BRONZE[3], a))
					_runa(ci, ec.x - 1, ec.y + 3, 4, o[4], a)
					for i in 4:   # rebites no aro
						var u := TAU * (i + 0.5) / 4.0
						FxEsp.px(ci, ec.x + cos(u) * 9.0 * s, ec.y + sin(u) * 12.0 * s, Color(CV_BRONZE[3], a))
				var cinto := _P(B, dir, s, s, Vector2(-8, -50)); var cinto2 := _P(B, dir, s, s, Vector2(11, -50))
				if _vis(cinto.y): FxEsp.lin(ci, cinto, cinto2, Color(CV_BRONZE[1], a), 2)
				var omb := _P(B, dir, s, s, Vector2(8, -84))
				var omp := PackedVector2Array()
				for i in 7: omp.append((omb + Vector2(cos(PI + PI * i / 6.0) * 8.0 * s, sin(PI + PI * i / 6.0) * 6.0 * s)).round())
				_pv(ci, omp, CV_BRONZE, 1, a, lz, 0, true)
			_:
				var e0 := _P(B, dir, s, s, Vector2(6, -54)).round()
				if _vis(e0.y):
					_r(ci, e0.x - 1, e0.y, 1, 2, Color(o[4], a)); _r(ci, e0.x + dir * 2, e0.y, 1, 2, Color(o[4], a))
				var cf := _P(B, dir, s, s, Vector2(-1, -30))
				if _vis(cf.y): FxEsp.lin(ci, cf, cf + Vector2(dir * 8.0 * s, 0), Color(CV_VEU[2], a))   # faixa da túnica
	else:
		for passo in 2:
			_pv(ci, _membro_pts([E, E.lerp(H, 0.5), H], w0, w1), CV_OURO, passo, a, lz)
		if _vis(H.y):
			for passo in 2:
				_mao(ci, H, ang, tam, fecha, dir, CV_OURO_C[0], passo, a, 3 if tipo == "criança" else 4, tipo == "anciã", lz)
		if tipo == "guerreiro":
			var q := E.lerp(H, 0.65); var nn := (H - E).normalized(); nn = Vector2(-nn.y, nn.x)
			if _vis(q.y):
				FxEsp.lin(ci, (q + nn * 6.0).round(), (q - nn * 6.0).round(), Color(FxEsp.T, a * 0.8), 3)
				FxEsp.lin(ci, (q + nn * 5.0).round(), (q - nn * 5.0).round(), Color(CV_BRONZE[0], a), 2)
				FxEsp.px(ci, roundf(q.x), roundf(q.y), Color(CV_BRONZE[3], a))
		elif tipo == "anciã" and _vis(E.y):
			for j in 2:
				var q := E.lerp(H, 0.3 + j * 0.3)
				_runa(ci, q.x - 1, q.y - 2, j + 5, o[4], a * 0.8)

## altura (local, antes da escala) de cada figura, para a janela de pó
static func _alt_v2(tipo: String) -> float:
	match tipo:
		"anciã": return 117.0
		"guerreiro": return 119.0
	return 65.0

static func _op_c(ci: CanvasItem, t: float, p: Dictionary, vida: float, frente: bool) -> void:
	var o: Array = FxEsp.PAL["po_ouro"]
	var hk := float(p.get("hk", 66.0)); var hx := float(p.get("hx", 0.0))
	var ox := float(p.get("ox", 0.0)); var oy := float(p.get("oy", -44.0)); var cx := float(p.get("cx", 0.0))
	var ih := float(p.get("ih", 96.0))
	var ent := minf(0.26, vida * 0.4)
	var e := clampf(t / ent, 0.0, 1.0)
	var eg := 1.0 - pow(1.0 - e, 3.0)
	var tsai := minf(0.26, vida * 0.35)
	var sai := clampf((t - (vida - tsai)) / tsai, 0.0, 1.0)
	var a := clampf(t / 0.03, 0.0, 1.0) * (1.0 - sai * 0.25)
	if a <= 0.01: return
	var s := clampf(ih / 104.0, 0.8, 1.1)
	var alc := clampf((t - ent * 0.85) / 0.08, 0.0, 1.0)
	alc = 1.0 - pow(1.0 - alc, 2.0)
	var fecha := clampf((t - ent * 0.85 - 0.06) / 0.06, 0.0, 1.0) * (1.0 - sai)
	var vel := 1.0 - eg
	# [tipo, ângulo final, raio final, flutua (px), escala, alvo da mão]
	# anciã: atrás, do lado de lá (x < 0), flutuando; guerreiro: na frente, do lado da Iskra; criança: embaixo, atrás
	var coro := [
		["anciã", PI + 0.42, 51.0, 12.0, 0.95, Vector2(ox - 7, oy - 3)],
		["guerreiro", 0.42, 54.0, 0.0, 0.9, Vector2(lerpf(hx, ox, 0.4) + 5, lerpf(-hk, oy, 0.45))],
		["criança", PI - 0.62, 26.0, 0.0, 0.82, Vector2(cx - 9, -24)],
	]
	_anel_chao(ci, cx, lerpf(60.0, 40.0, eg), lerpf(8.0, 6.0, eg), a * eg * (1.0 - sai), t, frente)
	var n_po := 0
	for k in coro.size():
		var f: Array = coro[k]
		var tipo: String = f[0]
		var atr := k * 0.035                                   # sobem uma depois da outra
		var ek := clampf((t - atr) / maxf(0.05, ent - atr), 0.0, 1.0)
		var egk := 1.0 - pow(1.0 - ek, 3.0)
		var th: float = float(f[1]) - (1.0 - egk) * 4.6
		var rr: float = lerpf(70.0, float(f[2]), egk)
		var x := cx + cos(th) * rr
		var na_frente := sin(th) > 0.0
		var dir := -1.0 if x > cx else 1.0
		var sk: float = s * float(f[4])
		var Hf := _alt_v2(tipo) * sk
		var sobe := clampf(ek / 0.8, 0.0, 1.0)
		sobe = 1.0 - pow(1.0 - sobe, 2.0)
		var by := -float(f[3]) * egk + (1.0 - sobe) * Hf       # nasce afundada no chão
		var B := Vector2(roundf(x), roundf(by))
		# janela: sólido acima do pó dos pés; ao subir, o chão corta; ao sair, desfaz de cima para baixo
		var pe_po := (24.0 if tipo == "anciã" else 9.0) * sk
		var y_s1 := minf(by - pe_po, -3.0)
		var y_p1 := minf(by + 2.0, 0.0)
		var y_s0 := -9999.0; var topo := 0.0
		if sai > 0.0:
			y_s0 = lerpf(by - Hf - 2.0, by + 2.0, sai); topo = 12.0
		_jan(y_s0, y_s1, y_p1, topo)
		_jao = by - Hf * 0.3
		_jfase = int(t * 12.0) % 2
		var ff := a * (1.0 if na_frente or ek >= 1.0 else 0.85)
		if na_frente == frente:
			_fig_v2(ci, tipo, B, dir, sk, f[5], alc, fecha, ff, t, "corpo", vel)
			# rastro de pó enquanto gira (5 pontos para trás na espiral)
			if ek < 1.0:
				for i in 5:
					var th2 := th - 0.2 * (i + 1)
					var r2 := rr + 2.0 + i
					var y2 := by - Hf * (0.15 + 0.7 * FxEsp.h(i + k * 7))
					if y2 < -1.0:
						FxEsp.px(ci, cx + cos(th2) * r2, y2, Color(o[4] if i < 2 else o[3], ff * (1.0 - i * 0.17)))
						n_po += 1
		if frente and ek >= 1.0:
			_fig_v2(ci, tipo, B, dir, sk, f[5], alc, fecha, ff, t, "mao", vel)
		# pó que cai da barra do manto da anciã (flutuando) e pó que sobe de quem se desfaz
		if frente != (tipo == "anciã"):
			if tipo == "anciã" and sai <= 0.0 and ek >= 1.0:
				for i in 4:
					var yy := by + fposmod(t * 22.0 + i * 5.0, 14.0)
					if yy < -1.0: FxEsp.px(ci, B.x + dir * (-6.0 + i * 5.0) * sk, yy, Color(o[3], a * 0.8)); n_po += 1
			if sai > 0.0:
				for i in 7:
					var u := fposmod(sai * 1.6 + FxEsp.h(i + k * 5) * 0.6, 1.0)
					var px_ := B.x + (FxEsp.h(i * 3 + k) - 0.5) * 26.0 * sk - dir * u * 10.0
					var py_ := y_s0 - u * 22.0
					if py_ < -1.0: FxEsp.px(ci, px_, py_, Color(o[4] if i % 2 == 0 else o[3], a * (1.0 - u)))
					n_po += 1
	_jan(-9999.0, 9999.0, 9999.0, 0.0)
	_jao = 9999.0
	if frente:
		_po(ci, cx, 70.0, 0.0, 80.0, 8, t, a * 0.6 * (1.0 - sai), 9)
