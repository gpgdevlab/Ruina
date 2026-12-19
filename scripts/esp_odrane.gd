extends RefCounted
## (18/12, correção dos especiais) Odrane: Mergulho no Abismo e Âncora de Ecos (docs/especiais_reimaginados.txt).
## Tudo do Odrane fica aqui; especiais.gd, objeto_especial.gd e fx_especiais.gd só chamam estas funções.
##
## Mergulho: afunda aos poucos numa poça verde-água (o sprite é recortado na linha do chão e tingido), viaja por
## baixo com uma trilha de luz e bolhas, as mãos das vozes do abismo saem EMBAIXO DO OPONENTE (acerto baixo que
## lança alto) e só depois ele emerge, uns 48 px antes do oponente. Vulnerável 0,5 s só se o oponente pulou.
## Âncora: âncora de ferro cinza com argola (~40 px), corrente de elos ovais, ecos verde-água correndo a corrente
## e bolhas quando fisga; a âncora fica presa no oponente durante o puxão; o chute final derruba.
## Leve: tudo é draw_rect/linha/polígono em um nó por efeito; nenhuma partícula por nó (bolhas e gotas <= ~20).

const T := Color8(16, 8, 24)
const AB := [Color8(2, 16, 20), Color8(14, 60, 70), Color8(40, 140, 140), Color8(110, 226, 206), Color8(216, 255, 248)]
const FERRO := [Color8(18, 20, 26), Color8(58, 64, 74), Color8(104, 112, 122), Color8(160, 168, 174), Color8(220, 226, 228)]
const TINTA_ABISMO := Color(0.62, 1.12, 1.08)   # silhueta tingida enquanto afunda/emerge

const AFUNDA_S := 0.3      # quanto leva para sumir no chão
const EMERGE_S := 0.3      # quanto leva para sair do chão
const MAOS_ACERTO := [0.12, 0.26]   # janela do agarrão das mãos (s depois de surgirem)
const MAOS_SAI := 0.34     # quando ele começa a emergir (depois das mãos)
const DIST_SAIDA := 48.0   # ele emerge esta distância antes do ponto das mãos
const LARG_MAOS := 24.0    # meia largura do agarrão (o desenho das duas mãos tem ~46 px)

# ================================================================ MERGULHO NO ABISMO
static func iniciar(l: Lutador) -> void:
	Especiais._segura(l, "crouch", 0.15)
	var ef := l.ef
	ef["fase"] = "afunda"
	ef["x0"] = l.position.x
	ef["lado"] = float(Especiais._lado_op(l))
	ef["poca"] = Especiais._seguir(l, "od_poca", l, "", 3.0, {"k": 0.0})
	Som.tocar("queda", -9.0, 0.06)

static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var op := l.oponente
	var lado := float(ef.get("lado", l.olhando))
	match ef["fase"]:
		"afunda":
			var k := clampf(l.tempo_estado / AFUNDA_S, 0.0, 1.0)
			_poca_k(ef, minf(1.0, l.tempo_estado / 0.08))
			_cortar(l, k * k * (3.0 - 2.0 * k))
			l.boneco.modulate = Color.WHITE.lerp(TINTA_ABISMO, k)
			if l.tempo_estado >= 0.1:
				l.invencivel = true; l.sombra.visible = false   # já está com metade do corpo na poça
			if k >= 1.0:
				_descortar(l)
				Especiais._sumir(l)
				_matar(ef, "poca")
				ef["fase"] = "viaja"; ef["t_v"] = l.tempo_estado
				ef["hx"] = _ponto_maos(l, lado)
				ef["trilha"] = Especiais._seguir(l, "od_trilha", l, "", 3.0, {"x0": float(ef["x0"])})
		"viaja":
			# as mãos vão sair embaixo do oponente (até o alcance); segue o oponente enquanto ele está no chão
			if op and op.position.y > -30.0: ef["hx"] = _ponto_maos(l, lado)
			elif op: ef["pulou"] = true
			var x0 := float(ef["x0"])
			var hx := float(ef["hx"])
			var alvo := x0 + lado * maxf(0.0, (hx - x0) * lado - DIST_SAIDA)
			alvo = clampf(alvo, -l.limite_x, l.limite_x)
			var passo_x := float(l.esp.get("vel", 280.0)) * dt
			if absf(alvo - l.position.x) <= passo_x or l.tempo_estado - float(ef["t_v"]) > 1.0:
				l.position.x = alvo
				_matar(ef, "trilha")
				ef["fase"] = "maos"; ef["t_m"] = l.tempo_estado
				l.ja_acertou = false
				ef["maos"] = Especiais._seguir(l, "od_maos", l, "", 0.85, {}, Vector2(hx - l.position.x, 0.0))
				if ef["maos"]: ef["maos"].seguir = null; ef["maos"].position = Vector2(hx, 0.0).round()
				Som.tocar("queda", -5.0, 0.05)
			else:
				l.position.x += signf(alvo - l.position.x) * passo_x
		"maos":
			var tm := l.tempo_estado - float(ef["t_m"])
			var hx2 := float(ef["hx"])
			if tm >= MAOS_ACERTO[0] and tm <= MAOS_ACERTO[1] and not l.ja_acertou and op:
				if op.position.y <= -24.0:
					ef["pulou"] = true
				elif Especiais._op_ok(l) and absf(op.position.x - hx2) < LARG_MAOS:
					var g := Especiais._g(l, {"lanca": true, "hitstop": 0.15, "empurra": 120.0, "altura": "baixo"})
					l.ja_acertou = true
					var de_x := hx2 - lado * 30.0
					if op.receber(l, g, op.posicao_osso("pelvis"), de_x):
						var m = ef.get("maos")
						if op.estado == "queda":
							op.vel = Vector2(lado * 80.0, -430.0)   # o plano: as mãos jogam bem para o alto
							if m and is_instance_valid(m): m.p["agarrou"] = tm
						elif m and is_instance_valid(m):
							m.p["defendido"] = tm
						Especiais._fx(l, "od_impacto", op.posicao_osso("pelvis") + Vector2(0, -6), 0.3, {}, int(lado))
			if tm >= MAOS_SAI:
				ef["fase"] = "emerge"; ef["t_e"] = l.tempo_estado
				Especiais._aparecer(l)
				l.invencivel = true; l.sombra.visible = false
				Especiais._virar(l)
				Especiais._segura(l, "crouch", 0.15)
				l.boneco.modulate = TINTA_ABISMO
				_cortar(l, 1.0)
				ef["poca"] = Especiais._seguir(l, "od_poca", l, "", 3.0, {"k": 1.0})
		"emerge":
			var te := l.tempo_estado - float(ef["t_e"])
			var k2 := clampf(te / EMERGE_S, 0.0, 1.0)
			_cortar(l, 1.0 - k2 * k2 * (3.0 - 2.0 * k2))
			l.boneco.modulate = TINTA_ABISMO.lerp(Color.WHITE, k2)
			if te >= 0.12: l.sombra.visible = true
			if te >= 0.18: l.invencivel = false
			if k2 >= 1.0:
				_descortar(l)
				l.boneco.modulate = Color.WHITE
				var pc = ef.get("poca")
				if pc and is_instance_valid(pc):   # a poça fecha sozinha depois que ele saiu
					pc.seguir = null; pc.vida = pc.t + 0.2; pc.p["fecha"] = pc.t
				l.invencivel = false
				Especiais._fim(l, float(l.esp.get("vulneravel", 0.5)) if ef.get("pulou", false) else 0.22)
	return 0

## onde as mãos saem: embaixo do oponente, até o alcance máximo
static func _ponto_maos(l: Lutador, lado: float) -> float:
	var x0 := float(l.ef["x0"])
	var mx := float(l.esp.get("alcance", 164.0))
	var d := (l.oponente.position.x - x0) * lado if l.oponente else mx
	return clampf(x0 + lado * clampf(d, 24.0, mx), -l.limite_x - 10.0, l.limite_x + 10.0)

static func _poca_k(ef: Dictionary, k: float) -> void:
	var pc = ef.get("poca")
	if pc and is_instance_valid(pc): pc.p["k"] = k

static func _matar(ef: Dictionary, chave: String) -> void:
	var f = ef.get(chave)
	if f and is_instance_valid(f): f.queue_free()
	ef.erase(chave)

## recorta o sprite na linha do chão: f = 0 inteiro, 1 todo enterrado (o quadro fica parado com t_max)
static func _cortar(l: Lutador, f: float) -> void:
	var b := l.boneco
	var a := b.anim()
	if a.is_empty(): return
	var q: Dictionary = a["quadros"][b.quadro()]
	var base: AtlasTexture = q["tex"]
	var oy := float(q["origem"].y)
	var fundo := roundf(clampf(f, 0.0, 1.0) * (oy + 2.0))
	var at: AtlasTexture = l.ef.get("_od_at")
	if at == null:
		at = AtlasTexture.new(); l.ef["_od_at"] = at
	at.atlas = base.atlas
	var rg := base.region
	rg.size.y = clampf(oy - fundo, 1.0, rg.size.y)
	at.region = rg
	b.sprite.texture = at
	b.sprite.position.y = fundo
	b.sprite.visible = fundo < oy
	var esp_n = l.get("_espelho")
	if esp_n != null and is_instance_valid(esp_n): esp_n.visible = false

static func _descortar(l: Lutador) -> void:
	var b := l.boneco
	b.sprite.position.y = 0.0
	b.sprite.visible = true
	b._quadro = -1
	b._mostrar()
	var esp_n = l.get("_espelho")
	if esp_n != null and is_instance_valid(esp_n): esp_n.visible = true

## interrompido (golpe, fim do round): desfaz recorte e tinta
static func limpar(l: Lutador) -> void:
	if l.ef.has("_od_at") or l.boneco.sprite.position.y != 0.0:
		_descortar(l)
	l.boneco.modulate = Color.WHITE

# ================================================================ ÂNCORA DE ECOS
## a âncora fica presa no oponente enquanto ele é puxado (até o chute)
static func ancora_fisgada(o) -> void:
	if not o.p.has("eco_t") or not is_instance_valid(o.dono): return
	var a: Lutador = o.dono.oponente
	var et := float(o.p["eco_t"])
	if a == null or o.dono.ef.get("chute", false) or et > 0.45 or a.estado == "defendendo": return
	o.position = (a.posicao_osso("spine_03") + Vector2(-o.dir * 8.0, 4.0)).round()

## a âncora nasce na mão (20 px à frente do antigo cano) e a caixa vai até a coroa: desconta isso do percurso
## para o alcance real continuar 2,8 m, como no documento
static func respingo_lancar(o) -> void:
	if not is_instance_valid(o.dono): return
	o.alcance = maxf(60.0, o.alcance - 24.0)
	var pai: Node = o.dono.camada_fx if o.dono.camada_fx else o.dono.get_parent()
	FxEsp.tocar(pai, "od_respingo", o.dono.posicao_osso("hand_l") + Vector2(o.dir * 4.0, -1.0), o.dir, 0.28, {})

## corrente de elos ovais da mão até a argola, com ecos verde-água correndo e bolhas
static func corrente(o) -> void:
	if not is_instance_valid(o.dono): return
	var dono: Lutador = o.dono
	var dir: int = o.dir
	var de: Vector2 = (dono.posicao_osso("hand_l") + Vector2(dono.olhando * 3.0, -1.0) - o.position).round()
	var ate := Vector2(-dir * 20.0, 0.0)
	var eco := float(o.p.get("eco_t", -1.0))
	if (de - ate).x * dir < 0.0:
		var dist := de.distance_to(ate)
		var n := int(dist / 5.0)
		var cede := 0.0 if eco >= 0.0 or o.fase == "voo" else minf(6.0, dist * 0.05)   # volta frouxa: corrente cede
		for i in n + 1:
			var u := float(i) / maxf(1.0, n)
			var q := ate.lerp(de, u)
			q.y += sin(PI * u) * cede
			q = q.round()
			var c: Color = FERRO[3]
			var c2: Color = FERRO[2]
			if eco >= 0.0 and eco < 0.9:
				var aceso := 1.0 - clampf((eco - 0.6) / 0.3, 0.0, 1.0)   # a corrente toda fica verde-água e apaga
				c = FERRO[3].lerp(AB[3], aceso); c2 = FERRO[2].lerp(AB[2], aceso)
				if (i + int(eco * 20.0)) % 4 == 0: o.draw_rect(Rect2(q.x, q.y - 5, 1, 1), Color(AB[4], aceso))
				for j in 3:
					var uj := fposmod(eco * 2.4 + j / 3.0, 1.0)   # do gancho para a mão
					var dd := absf(u - uj)
					if dd < 0.05: c = AB[4]; c2 = AB[3]
					elif dd < 0.11: c = AB[3]; c2 = AB[2]
			if i % 2 == 0:   # elo oval de frente
				o.draw_rect(Rect2(q.x - 3, q.y - 3, 7, 6), T)
				o.draw_rect(Rect2(q.x - 2, q.y - 2, 5, 4), c)
				o.draw_rect(Rect2(q.x - 2, q.y + 1, 5, 1), c2)
				o.draw_rect(Rect2(q.x - 1, q.y - 1, 3, 2), T)
			else:            # elo de perfil
				o.draw_rect(Rect2(q.x - 3, q.y - 1, 7, 3), T)
				o.draw_rect(Rect2(q.x - 2, q.y, 5, 1), c)
		if eco >= 0.0 and eco < 1.1:   # bolhas soltas da corrente
			for i in 7:
				var ph := fposmod(eco * 1.6 + FxEsp.h(i + 3), 1.0)
				if eco < 0.12 * FxEsp.h(i): continue
				var q2 := ate.lerp(de, 0.1 + 0.8 * FxEsp.h(i)) + Vector2(sin(ph * 9.0 + i) * 2.0, -4.0 - ph * 18.0)
				_bolha(o, q2.round(), 1.0 - ph, i % 3 == 0)
	o.draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
	_ancora(o, o.tempo, o.p)
	o.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ DESENHOS (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float) -> void:
	match nome:
		"od_poca": _poca(ci, t, p)
		"od_trilha": _trilha(ci, t, p)
		"od_maos": _maos(ci, t, p)
		"od_impacto": _impacto(ci, k)
		"od_respingo": _respingo(ci, k)
		"od_ancora": _ancora(ci, t, p)

static func _r(ci: CanvasItem, x: float, y: float, w: float, h: float, c: Color) -> void:
	ci.draw_rect(Rect2(roundf(x), roundf(y), roundf(w), roundf(h)), c)

static func _bolha(ci: CanvasItem, c: Vector2, a: float, grande := false) -> void:
	if a <= 0.05: return
	if grande:
		_r(ci, c.x - 1, c.y - 2, 3, 1, Color(AB[3], a)); _r(ci, c.x - 1, c.y + 2, 3, 1, Color(AB[3], a))
		_r(ci, c.x - 2, c.y - 1, 1, 3, Color(AB[3], a)); _r(ci, c.x + 2, c.y - 1, 1, 3, Color(AB[3], a))
		_r(ci, c.x - 1, c.y - 1, 1, 1, Color(AB[4], a))
	else:
		_r(ci, c.x - 1, c.y - 1, 3, 3, Color(AB[3], a)); _r(ci, c.x, c.y, 1, 1, Color(AB[0], a * 0.8))
		_r(ci, c.x - 1, c.y - 1, 1, 1, Color(AB[4], a))

## preenche só polígono que dá para triangular (pontos arredondados podem ficar alinhados)
static func _encher(ci: CanvasItem, q: PackedVector2Array, c: Color) -> void:
	if q.size() >= 3 and not Geometry2D.triangulate_polygon(q).is_empty(): ci.draw_colored_polygon(q, c)

## elipse recortada (borda viva, nada de círculo liso)
static func _elipse(rx: float, ry: float, n: int, t: float, onda := 0.1) -> PackedVector2Array:
	var pts := PackedVector2Array()
	for i in n:
		var ang := TAU * i / n
		var f := 1.0 + onda * sin(ang * 3.0 + t * 7.0) + onda * 0.6 * sin(ang * 5.0 - t * 5.0)
		pts.append(Vector2(cos(ang) * rx * f, sin(ang) * ry * f).round())
	return pts

static func _poca_base(ci: CanvasItem, t: float, w: float, hh: float, a := 1.0) -> void:
	if w < 4.0 or hh < 2.0: return
	var fora := _elipse(w + 1.0, hh + 1.0, 16, t)
	_encher(ci, fora, Color(T, a))
	_encher(ci, _elipse(w, hh, 16, t), Color(AB[1], a))
	_encher(ci, _elipse(w * 0.7, hh * 0.6, 12, t + 1.0, 0.06), Color(AB[0], a))
	var borda := _elipse(w, hh, 16, t)
	for i in borda.size():   # borda acesa em cima (luz do abismo), mais escura na frente
		var p0 := borda[i]; var p1 := borda[(i + 1) % borda.size()]
		var cor: Color = AB[3] if p0.y <= 0.0 else AB[2]
		FxEsp.lin(ci, p0, p1, Color(cor, a))
	for i in 3:   # reflexos na água
		var xx := (FxEsp.h(i + 11) - 0.5) * w * 1.1
		if int(t * 8.0 + i) % 3 != 0: _r(ci, xx, -1 + i % 2, 3, 1, Color(AB[4], a * 0.8))

## poça onde ele afunda/emerge: abre, ondula, solta gotas e bolhas
static func _poca(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var k := float(p.get("k", 1.0))
	if p.has("fecha"): k *= 1.0 - clampf((t - float(p["fecha"])) / 0.2, 0.0, 1.0)
	var w := 22.0 * k; var hh := 4.0 * k
	_poca_base(ci, t, w, hh)
	if k < 0.2: return
	for j in 2:   # ondas que se abrem
		var kk := fposmod(t * 1.8 + j * 0.5, 1.0)
		FxEsp.anel_tracejado(ci, Vector2.ZERO, w * (0.5 + kk * 0.9), hh * (0.5 + kk * 0.9), 16, Color(AB[3], (1.0 - kk) * 0.9), t)
	if t < 0.4:   # respingo da entrada
		for i in 6:
			var s := t / 0.4
			var vx := (FxEsp.h(i) - 0.5) * 2.0 * w * 1.2
			var y := -sin(PI * s) * (8.0 + 10.0 * FxEsp.h(i + 5))
			_r(ci, vx * s, y, 2, 2, Color(AB[4] if i % 2 == 0 else AB[3], 1.0 - s * 0.5))
	for i in 5:   # bolhas
		var ph := fposmod(t * 1.5 + FxEsp.h(i + 2), 1.0)
		var bx := (FxEsp.h(i + 7) - 0.5) * w * 1.4 + sin(ph * 8.0 + i) * 1.5
		_bolha(ci, Vector2(bx, -3.0 - ph * 22.0).round(), (1.0 - ph) * k, i % 2 == 0)

## rastro por baixo do chão: tubo de luz tracejado que corre até ele, bolhas e o brilho que o denuncia
static func _trilha(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var nd := ci as Node2D
	var sx := signf(nd.scale.x) if nd else 1.0
	var ini := (float(p.get("x0", 0.0)) - (nd.position.x if nd else 0.0)) * sx
	ini = clampf(ini, -180.0, 0.0)
	var compr := -ini
	var desl := fposmod(t * 80.0, 8.0)
	var x := desl
	var i := 0
	while x < compr:   # traços de luz que correm para a frente (contorno escuro: lê sobre qualquer piso)
		var x1 := -x
		var a := clampf(1.1 - x / maxf(compr, 1.0), 0.3, 1.0)
		_r(ci, x1 - 6, -2, 7, 4, Color(T, a * 0.9))
		_r(ci, x1 - 5, -1, 5, 2, Color(AB[2], a))
		_r(ci, x1 - 5, -1, 5, 1, Color(AB[3], a))
		if i % 3 == 0: _r(ci, x1 - 2, -1, 1, 1, Color(AB[4], a))
		x += 8.0; i += 1
	for j in 6:   # bolhas que sobem da trilha
		var ph := fposmod(t * 1.7 + FxEsp.h(j + 21), 1.0)
		var bx := ini * (0.1 + 0.85 * FxEsp.h(j + 4))
		_bolha(ci, Vector2(bx + sin(ph * 7.0) * 1.5, -4.0 - ph * 20.0).round(), 1.0 - ph, j % 2 == 1)
	# cabeça: o chão estufa e brilha onde ele está
	for j in 2:
		var kk := fposmod(t * 2.6 + j * 0.5, 1.0)
		FxEsp.anel_tracejado(ci, Vector2(0, 0), 10.0 + kk * 14.0, 3.0 + kk * 3.0, 16, Color(AB[3], 1.0 - kk), t)
	_encher(ci, _elipse(13.0, 4.0, 12, t, 0.12), T)
	_encher(ci, _elipse(12.0, 3.0, 12, t, 0.12), AB[2])
	_r(ci, -8, -2, 16, 1, AB[3])
	_r(ci, -3, -2, 6, 1, AB[4])
	for j in 3:   # gotas que pulam da crista
		var ph2 := fposmod(t * 3.0 + j * 0.33, 1.0)
		_r(ci, -6 + j * 6, -3 - sin(PI * ph2) * 7.0, 1, 2, Color(AB[4] if j == 1 else AB[3], 1.0 - ph2 * 0.6))
	FxEsp.brilho(ci, Vector2(0, -6 - int(t * 9.0) % 2), 3 + int(t * 12.0) % 2, AB[3], AB[4])

## mãos das vozes do abismo: duas mãos grandes (antebraço, palma, quatro dedos e polegar) saem de uma poça,
## agarram, jogam para cima e afundam de novo
static func _maos(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var sobe := clampf((t - 0.03) / 0.13, 0.0, 1.0); sobe = sobe * sobe * (3.0 - 2.0 * sobe)
	var desce := clampf((t - 0.5) / 0.28, 0.0, 1.0); desce = desce * desce
	var a := 1.0 - clampf((t - 0.66) / 0.18, 0.0, 1.0)
	var abre := clampf(t / 0.07, 0.0, 1.0) * (1.0 - clampf((t - 0.7) / 0.14, 0.0, 1.0))
	_poca_base(ci, t, 27.0 * abre, 5.0 * abre)
	var fecha := clampf((t - 0.14) / 0.1, 0.0, 1.0)
	var joga := clampf((t - 0.2) / 0.12, 0.0, 1.0) * (1.0 - desce)
	var alt := 56.0 * sobe * (1.0 - desce) + 6.0 * joga
	if alt < 3.0: return
	for lado in [-1, 1]:
		var bx := float(lado) * 13.0
		var inclina := (4.0 - 7.0 * fecha) * float(lado)
		_mao(ci, bx, bx + inclina, alt, fecha, float(lado), a, t)
	if p.has("agarrou"):   # clarão do agarrão
		var kk := clampf((t - float(p["agarrou"])) / 0.2, 0.0, 1.0)
		if kk < 1.0:
			FxEsp.anel(ci, Vector2(0, -alt + 6), 8.0 + kk * 16.0, 5.0 + kk * 8.0, 12, Color(AB[4], 1.0 - kk), t, 2)
	for i in 4:   # gotas caindo das mãos quando afundam
		if desce <= 0.0: break
		var ph := fposmod(t * 3.0 + FxEsp.h(i), 1.0)
		_r(ci, (FxEsp.h(i + 9) - 0.5) * 34.0, -alt * (1.0 - ph) + 4, 1, 2, Color(AB[3], a))

static func _mao(ci: CanvasItem, bx: float, tx: float, alt: float, fecha: float, lado: float, a: float, t: float) -> void:
	var topo := -alt
	var pulso := topo + 21.0
	var dentro := -lado
	var meio := Vector2(lerpf(bx, tx, 0.5) - lado * 1.5, pulso * 0.5)   # antebraço levemente curvo, para fora
	# antebraço: largo na poça, afina no pulso
	var brc := PackedVector2Array([Vector2(bx - 6, 1), Vector2(bx + 6, 1), meio + Vector2(5, 0), Vector2(tx + 4, pulso),
		Vector2(tx - 4, pulso), meio + Vector2(-5, 0)])
	if pulso < -4.0: _poli(ci, brc, Color(AB[2], a), Color(T, a))
	FxEsp.lin(ci, Vector2(bx - 5, 0), meio + Vector2(-4, 0), Color(AB[3], a)); FxEsp.lin(ci, meio + Vector2(-4, 0), Vector2(tx - 3, pulso), Color(AB[3], a))
	FxEsp.pontilhado(ci, int(meio.x + 1), int(meio.y - 6), 3, 12, Color(AB[1], a), 0)
	for j in 3:   # veios de luz que sobem pelo braço (as vozes)
		var yy := fposmod(t * 60.0 + j * 9.0, maxf(4.0, -pulso))
		var xx := lerpf(bx, tx, yy / maxf(1.0, -pulso)) - lado
		if -yy > pulso: _r(ci, xx, -yy, 1, 2, Color(AB[4], a * 0.9))
	# palma (mais larga que o pulso)
	var pm := PackedVector2Array([Vector2(tx - 4, pulso), Vector2(tx + 4, pulso), Vector2(tx + 7, pulso - 4), Vector2(tx + 7, topo + 9),
		Vector2(tx - 7, topo + 9), Vector2(tx - 7, pulso - 4)])
	_poli(ci, pm, Color(AB[3], a), Color(T, a))
	_r(ci, tx - 5, topo + 14, 9, 2, Color(AB[2], a))
	_r(ci, tx - 6, topo + 10, 3, 1, Color(AB[4], a))
	# dedos em leque; fechando, a segunda falange vira garra para dentro do agarrão
	var abre_ang := [-0.42, -0.14, 0.14, 0.42]
	var comp := [10.0, 13.0, 12.0, 9.0]
	for f in 4:
		var base := Vector2(tx - 5.5 + f * 3.7, topo + 9)
		var a0: float = float(abre_ang[f]) * (1.0 - fecha * 0.7)
		var c: float = comp[f]
		var m := base + Vector2(sin(a0), -cos(a0)) * c * 0.55
		var a1 := a0 + fecha * 1.9 * dentro
		var ponta := m + Vector2(sin(a1), -cos(a1)) * c * 0.5
		FxEsp.lin(ci, base, m, Color(T, a), 5); FxEsp.lin(ci, m, ponta, Color(T, a), 4)
		FxEsp.lin(ci, base, m, Color(AB[3], a), 3); FxEsp.lin(ci, m, ponta, Color(AB[3], a), 2)
		FxEsp.lin(ci, base + Vector2(1, 0), m + Vector2(1, 0), Color(AB[2], a))
		_r(ci, ponta.x, ponta.y, 1, 1, Color(AB[4], a))   # unha que brilha
	# polegar, do lado de dentro, mais baixo
	var pb := Vector2(tx + dentro * 6.0, pulso - 5)
	var pp := pb + Vector2(dentro * (4.0 - 2.0 * fecha), -5.0 - 1.0 * fecha)
	FxEsp.lin(ci, pb, pp, Color(T, a), 5); FxEsp.lin(ci, pb, pp, Color(AB[3], a), 3)

static func _poli(ci: CanvasItem, pts: PackedVector2Array, c: Color, cont: Color) -> void:
	var q := PackedVector2Array()
	for v in pts: q.append(v.round())
	_encher(ci, q, c)
	for i in q.size(): FxEsp.lin(ci, q[i], q[(i + 1) % q.size()], cont)

## estouro verde-água do acerto (mãos e chute da âncora)
static func _impacto(ci: CanvasItem, k: float) -> void:
	for i in 8:
		var ang := TAU * i / 8.0 + 0.3
		var d0 := 3.0 + k * 6.0; var d1 := 6.0 + k * 14.0
		var a0 := Vector2(cos(ang), sin(ang) * 0.8) * d0; var a1 := Vector2(cos(ang), sin(ang) * 0.8) * d1
		FxEsp.lin(ci, a0, a1, Color(T, 1.0 - k), 3)
		FxEsp.lin(ci, a0, a1, Color(AB[4] if i % 2 == 0 else AB[3], 1.0 - k))
	FxEsp.anel(ci, Vector2.ZERO, 4.0 + k * 13.0, 3.0 + k * 10.0, 10, Color(AB[3], 1.0 - k), k * 2.0, 2)
	FxEsp.brilho(ci, Vector2.ZERO, int(5.0 * (1.0 - k)) + 1, AB[3], AB[4])

## respingo verde-água pequeno na mão quando a âncora sai (no lugar do jato de arpão antigo)
static func _respingo(ci: CanvasItem, k: float) -> void:
	FxEsp.anel(ci, Vector2(2, 0), 2.0 + k * 6.0, 4.0 + k * 6.0, 10, Color(AB[3], 1.0 - k), 0.0)
	for i in 6:
		var ang := -1.1 + 2.2 * i / 5.0
		var d := 3.0 + k * 13.0
		var q := Vector2(cos(ang) * d, sin(ang) * d * 0.8 + k * k * 6.0)
		_r(ci, q.x, q.y, 2 if i % 2 == 0 else 1, 2 if i % 2 == 0 else 1, Color(AB[4] if i % 2 == 0 else AB[3], 1.0 - k))

## âncora de ferro cinza (~40 px): argola, haste, cepo com pontas, coroa e dois braços curvos com unhas
static func _ancora(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var f := FERRO
	# haste
	_r(ci, -16, -2, 30, 5, T); _r(ci, -15, -1, 28, 3, f[2]); _r(ci, -15, -1, 28, 1, f[3])
	_r(ci, -6, 0, 18, 1, f[1])
	# argola (octógono grosso) atrás
	FxEsp.anel(ci, Vector2(-20, 0), 4.5, 4.5, 8, T, 0.39, 3)
	FxEsp.anel(ci, Vector2(-20, 0), 4.0, 4.0, 8, f[3], 0.39, 1)
	_r(ci, -23, -3, 2, 1, f[4])
	# cepo (barra de través) com bolas nas pontas
	_r(ci, -13, -11, 5, 23, T); _r(ci, -12, -10, 3, 21, f[2]); _r(ci, -12, -10, 1, 21, f[3])
	for s in [-1, 1]:
		_r(ci, -14, -13 if s < 0 else 10, 7, 4, T); _r(ci, -13, -12 if s < 0 else 11, 5, 2, f[3])
	# braços curvos: arco que volta da coroa para os lados, com unhas (patas) nas pontas
	for s in [-1, 1]:
		var prev := Vector2(13, 0)
		var pts := []
		for i in 7:
			var ang := deg_to_rad(8.0 + i * 13.0)
			var q := Vector2(2.0 + cos(ang) * 12.0, s * sin(ang) * 13.0)
			pts.append([prev, q]); prev = q
		for sg in pts: FxEsp.lin(ci, sg[0], sg[1], T, 5)
		for sg in pts: FxEsp.lin(ci, sg[0], sg[1], f[2], 3)
		for sg in pts: FxEsp.lin(ci, sg[0], sg[1], f[3] if s < 0 else f[1], 1)
		# unha em pá, apontando para trás e para fora
		var ponta: Vector2 = prev
		var pa := PackedVector2Array([ponta + Vector2(3, -s * 1), ponta + Vector2(-1, s * 5), ponta + Vector2(-7, s * 2), ponta + Vector2(-2, -s * 2)])
		_poli(ci, pa, f[3], T)
		_r(ci, ponta.x - 2, ponta.y + s * 1, 2, 1, f[4])
	# coroa (ponta da frente)
	_poli(ci, PackedVector2Array([Vector2(10, -4), Vector2(17, 0), Vector2(10, 4), Vector2(8, 0)]), f[3], T)
	# brilhos verde-água (o abismo grudado no ferro)
	if int(t * 8.0) % 3 != 2: _r(ci, -20, 4, 1, 1, AB[3])
	_r(ci, 1, -12 + int(t * 6.0) % 2, 1, 1, AB[3]); _r(ci, 1, 11, 1, 1, AB[2])
	var eco := float(p.get("eco_t", -1.0))
	if eco >= 0.0 and eco < 0.22:   # fisgou: clarão verde-água na âncora
		var kk := eco / 0.22
		FxEsp.anel(ci, Vector2(2, 0), 10.0 + kk * 12.0, 9.0 + kk * 10.0, 12, Color(AB[4], 1.0 - kk), kk, 2)
		FxEsp.brilho(ci, Vector2(4, 0), 6, AB[3], AB[4])
