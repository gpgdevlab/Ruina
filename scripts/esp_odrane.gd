extends RefCounted
## (18/12, correção dos especiais) Odrane: Mergulho no Abismo e Âncora de Ecos (docs/especiais_reimaginados.txt).
## Tudo do Odrane fica aqui; especiais.gd, objeto_especial.gd e fx_especiais.gd só chamam estas funções.
##
## Mergulho: afunda aos poucos numa poça verde-água (o sprite é recortado na linha do chão e tingido), viaja por
## baixo com uma trilha de luz e bolhas, as mãos das vozes do abismo saem EMBAIXO DO OPONENTE (acerto baixo que
## lança alto) e só depois ele emerge, uns 48 px antes do oponente. Vulnerável 0,5 s só se o oponente pulou.
## Âncora: âncora de ferro cinza com argola (~40 px), corrente de elos ovais, ecos verde-água correndo a corrente
## e bolhas quando fisga; a âncora fica presa no oponente durante o puxão; o chute final derruba.
## Desenho: quadros prontos de efeitos.png (mãos, água, âncora e elos modelados em 3D) e só bolhas e anéis são desenhados aqui.

## a cor da água acompanha a roupa (mesma ordem de Skins.LISTA)
const CORES := [
	[Color8(7, 40, 47), Color8(18, 86, 96), Color8(42, 138, 140), Color8(106, 216, 198), Color8(210, 255, 244)],
	[Color8(10, 28, 64), Color8(20, 64, 124), Color8(36, 116, 192), Color8(100, 192, 244), Color8(220, 246, 255)],
	[Color8(28, 16, 48), Color8(58, 32, 96), Color8(100, 58, 156), Color8(168, 120, 228), Color8(236, 216, 255)]]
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
	ef["poca"] = Especiais._seguir(l, "od_poca", l, "", 3.0, {"k": 0.0}.merged(da_roupa(l)))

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
				ef["trilha"] = Especiais._seguir(l, "od_trilha", l, "", 3.0, {"x0": float(ef["x0"])}.merged(da_roupa(l)))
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
				ef["maos"] = Especiais._seguir(l, "od_maos", l, "", 0.85, da_roupa(l), Vector2(hx - l.position.x, 0.0))
				if ef["maos"]: ef["maos"].seguir = null; ef["maos"].position = Vector2(hx, 0.0).round()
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
						Especiais._fx(l, "od_impacto", op.posicao_osso("pelvis") + Vector2(0, -6), 0.36, da_roupa(l), int(lado))
			if tm >= MAOS_SAI:
				ef["fase"] = "emerge"; ef["t_e"] = l.tempo_estado
				Especiais._aparecer(l)
				l.invencivel = true; l.sombra.visible = false
				Especiais._virar(l)
				Especiais._segura(l, "crouch", 0.15)
				l.boneco.modulate = TINTA_ABISMO
				_cortar(l, 1.0)
				ef["poca"] = Especiais._seguir(l, "od_poca", l, "", 3.0, {"k": 1.0}.merged(da_roupa(l)))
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
	o.p["skin"] = da_roupa(o.dono)["skin"]
	var pai: Node = o.dono.camada_fx if o.dono.camada_fx else o.dono.get_parent()
	FxEsp.tocar(pai, "od_respingo", o.dono.posicao_osso("hand_l") + Vector2(o.dir * 4.0, -1.0), o.dir, 0.28, da_roupa(o.dono))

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
		var n := int(dist / 5.5)
		var ang := snappedf((de - ate).angle() + PI, PI / 16.0)
		if absf(wrapf(ang, -PI, PI)) < 0.12: ang = 0.0
		var cede := 0.0 if eco >= 0.0 or o.fase == "voo" else minf(6.0, dist * 0.05)   # volta frouxa: corrente cede
		for i in n + 1:
			var u := float(i) / maxf(1.0, n)
			var q := ate.lerp(de, u)
			q.y += sin(PI * u) * cede
			q = q.round()
			var aceso := eco >= 0.0 and eco < 0.9 and (eco < 0.35 or (i + int(eco * 40.0)) % 7 < 3)   # os ecos correm do gancho para a mão e a corrente apaga
			_quadro(o, ("elo" if i % 2 == 0 else "elo_lado") + ("_aceso" if aceso else ""), 0, q, o.p, 1.0, 0.0, ang)
			if aceso and (i + int(eco * 20.0)) % 5 == 0: o.draw_rect(Rect2(q.x, q.y - 6, 1, 1), _cor(o.p)[4])
		if eco >= 0.0 and eco < 1.1:   # bolhas soltas da corrente
			for i in 7:
				var ph := fposmod(eco * 1.6 + FxEsp.h(i + 3), 1.0)
				if eco < 0.12 * FxEsp.h(i): continue
				var q2 := ate.lerp(de, 0.1 + 0.8 * FxEsp.h(i)) + Vector2(sin(ph * 9.0 + i) * 2.0, -4.0 - ph * 18.0)
				_bolha(o, q2.round(), 1.0 - ph, i % 3 == 0, _cor(o.p))
	o.draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
	_ancora(o, o.tempo, o.p)
	o.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ DESENHOS (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float) -> void:
	match nome:
		"od_poca": _poca(ci, t, p)
		"od_trilha": _trilha(ci, t, p)
		"od_maos": _maos(ci, t, p)
		"od_impacto": _impacto(ci, k, p)
		"od_respingo": _respingo(ci, k, p)
		"od_ancora": _ancora(ci, t, p)

static func _r(ci: CanvasItem, x: float, y: float, w: float, h: float, c: Color) -> void:
	ci.draw_rect(Rect2(roundf(x), roundf(y), roundf(w), roundf(h)), c)

static func _bolha(ci: CanvasItem, c: Vector2, a: float, grande: bool, cor: Array) -> void:
	if a <= 0.05: return
	if grande:
		_r(ci, c.x - 1, c.y - 2, 3, 1, Color(cor[3], a)); _r(ci, c.x - 1, c.y + 2, 3, 1, Color(cor[2], a))
		_r(ci, c.x - 2, c.y - 1, 1, 3, Color(cor[3], a)); _r(ci, c.x + 2, c.y - 1, 1, 3, Color(cor[2], a))
		_r(ci, c.x - 1, c.y - 1, 1, 1, Color(cor[4], a))
	else:
		_r(ci, c.x - 1, c.y - 1, 3, 3, Color(cor[3], a)); _r(ci, c.x, c.y, 1, 1, Color(cor[0], a * 0.8))
		_r(ci, c.x - 1, c.y - 1, 1, 1, Color(cor[4], a))

# ---------------------------------------------------------------- folha dos efeitos (feita por fonte-blender/animacao/especiais/odrane.py)
const PASTA := "res://assets/odrane/pixel/"
static var _anims := {}
static var _folhas := {}
static func _roupa(p: Dictionary) -> int: return clampi(int(p.get("skin", 0)), 0, CORES.size() - 1)
static func _cor(p: Dictionary) -> Array: return CORES[_roupa(p)]
static func _folha(k: int) -> Texture2D:
	if not _folhas.has(k): _folhas[k] = load(PASTA + (("skins/%s/" % Skins.LISTA["ODRANE"][k][0]) if k > 0 else "") + "efeitos.png")
	return _folhas[k]
static func da_roupa(l: Lutador) -> Dictionary: return {"skin": Skins.de(l.jogador, l.personagem)}

## desenha um quadro com a origem em "onde". Laço dá a volta; o que não é laço some depois do último quadro.
## "corta" > 0: só os px da direita (a esteira cresce enquanto ele anda)
static func _quadro(ci: CanvasItem, nome: String, i: int, onde: Vector2, p: Dictionary, a := 1.0, corta := 0.0, giro := 0.0) -> void:
	if _anims.is_empty(): _anims = JSON.parse_string(FileAccess.get_file_as_string(PASTA + "efeitos.json"))
	var an: Dictionary = _anims[nome]; var qs: Array = an["quadros"]
	if i >= qs.size():
		if not an["loop"]: return
		i %= qs.size()
	var q: Array = qs[maxi(i, 0)]
	var de := Rect2(q[0], q[1], q[2], q[3]); var em := Vector2(-q[4], -q[5])
	if corta > 0.0 and corta < de.size.x:
		var fora := floorf(de.size.x - corta); de.position.x += fora; de.size.x -= fora; em.x += fora
	if giro != 0.0:   # só peças pequenas (elo, respingo): gira e volta para a transformação de antes
		ci.draw_set_transform(onde, giro, Vector2.ONE); ci.draw_texture_rect_region(_folha(_roupa(p)), Rect2(em, de.size), de, Color(1, 1, 1, a)); ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	else: ci.draw_texture_rect_region(_folha(_roupa(p)), Rect2(onde.round() + em, de.size), de, Color(1, 1, 1, a))

## água redonda no chão: "poca" (dele) ou "boca" (das mãos). k < 1 = abrindo ou fechando
static func _agua(ci: CanvasItem, nome: String, t: float, k: float, p: Dictionary) -> void:
	if k < 0.1: return
	if k < 0.9: _quadro(ci, nome + "_abre", int(k * 4.4), Vector2.ZERO, p)
	else: _quadro(ci, nome, int(t * 12.0), Vector2.ZERO, p)

## poça onde ele afunda/emerge: abre, gira, solta ondas, respingo e bolhas
static func _poca(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var k := float(p.get("k", 1.0))
	if p.has("fecha"): k *= 1.0 - clampf((t - float(p["fecha"])) / 0.2, 0.0, 1.0)
	if k < 0.1: return
	var c := _cor(p)
	for j in 2:   # ondas que se abrem
		var kk := fposmod(t * 1.8 + j * 0.5, 1.0)
		FxEsp.anel_tracejado(ci, Vector2.ZERO, 22.0 * k * (0.7 + kk * 0.9), 5.0 * k * (0.7 + kk * 0.9), 16, Color(c[3], (1.0 - kk) * 0.9), t)
	_agua(ci, "poca", t, k, p)
	if t < 0.4: _quadro(ci, "respingo", int(t / 0.4 * 8.0), Vector2(0, 1), p)
	for i in 5:   # bolhas
		var ph := fposmod(t * 1.5 + FxEsp.h(i + 2), 1.0)
		var bx := (FxEsp.h(i + 7) - 0.5) * 30.0 * k + sin(ph * 8.0 + i) * 1.5
		_bolha(ci, Vector2(bx, -3.0 - ph * 22.0).round(), (1.0 - ph) * k, i % 2 == 0, c)

## por baixo do chão: o lombo de água que corre até o rival, com a esteira do tamanho do que ele já andou
static func _trilha(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var nd := ci as Node2D
	var sx := signf(nd.scale.x) if nd else 1.0
	var andou := clampf(-(float(p.get("x0", 0.0)) - (nd.position.x if nd else 0.0)) * sx, 0.0, 180.0)
	var c := _cor(p)
	for j in 2:
		var kk := fposmod(t * 2.6 + j * 0.5, 1.0)
		FxEsp.anel_tracejado(ci, Vector2.ZERO, 14.0 + kk * 16.0, 3.0 + kk * 3.0, 16, Color(c[3], 1.0 - kk), t)
	_quadro(ci, "onda", int(t * 14.0), Vector2(0, 2), p, 1.0, 22.0 + andou)
	for j in 7:   # bolhas que sobem da esteira
		var ph := fposmod(t * 1.7 + FxEsp.h(j + 21), 1.0)
		var bx := -andou * (0.1 + 0.85 * FxEsp.h(j + 4))
		_bolha(ci, Vector2(bx + sin(ph * 7.0) * 1.5, -4.0 - ph * 20.0).round(), 1.0 - ph, j % 2 == 1, c)

## mãos das vozes do abismo: saem da poça, fecham em garra, jogam para cima e afundam (os quadros seguem MAOS_ACERTO: odrane.py)
static func _maos(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var abre := clampf(t / 0.07, 0.0, 1.0) * (1.0 - clampf((t - 0.7) / 0.14, 0.0, 1.0))
	_agua(ci, "boca", t, abre, p)
	if t < 0.3: _quadro(ci, "respingo", int(t / 0.3 * 8.0), Vector2(0, 2), p)
	elif t > 0.6: _quadro(ci, "respingo_mao", int((t - 0.6) / 0.2 * 6.0), Vector2(0, 2), p)
	_quadro(ci, "maos", mini(int(t * 24.0), 19), Vector2(0, 2), p)
	if p.has("agarrou"):   # clarão do agarrão
		var kk := clampf((t - float(p["agarrou"])) / 0.2, 0.0, 1.0)
		if kk < 1.0: FxEsp.anel(ci, Vector2(0, -52), 8.0 + kk * 18.0, 5.0 + kk * 9.0, 14, Color(_cor(p)[4], 1.0 - kk), t, 2)

## água que explode no acerto (mãos e chute da âncora)
static func _impacto(ci: CanvasItem, k: float, p: Dictionary) -> void:
	_quadro(ci, "estouro", int(k * 8.0), Vector2.ZERO, p)
	if k < 0.4: FxEsp.brilho(ci, Vector2.ZERO, int(8.0 * (1.0 - k)) + 1, _cor(p)[3], _cor(p)[4])

## respingo na mão quando a âncora sai: a mesma água, deitada para a frente
static func _respingo(ci: CanvasItem, k: float, p: Dictionary) -> void:
	_quadro(ci, "respingo_mao", int(k * 6.0), Vector2(-2, 0), p, 1.0, 0.0, PI * 0.5)

static func _ancora(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var eco := float(p.get("eco_t", -1.0)); var c := _cor(p)
	if not p.has("preso_t") and eco < 0.0:   # no voo: água que escorre para trás
		for i in 6:
			var ph := fposmod(t * 3.2 + FxEsp.h(i + 3), 1.0)
			_r(ci, -8.0 - ph * 30.0, (FxEsp.h(i) - 0.5) * 24.0 + ph * ph * 5.0, 5.0 * (1.0 - ph) + 1.0, 1, Color(c[4] if i % 3 == 0 else c[3], 1.0 - ph * 0.7))
	_quadro(ci, "ancora_acesa" if eco >= 0.0 and eco < 0.12 else "ancora", int(t * 12.0) if eco < 0.0 else 0, Vector2.ZERO, p)
	if eco >= 0.0 and eco < 0.3:   # fisgou
		_quadro(ci, "estouro", int(eco / 0.3 * 8.0), Vector2(8, 0), p)
