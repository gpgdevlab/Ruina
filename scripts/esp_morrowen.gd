extends RefCounted
class_name EspMorrowen
## (18/12, correção) Os dois especiais do Morrowen, refeitos para bater com o plano (docs/especiais_reimaginados.txt)
## e com os GIFs de conceito, julgados na tela real (480x270, câmera lateral):
##   Semente de Costura  (↓↓+soco): montinho com broto e halo; ao brotar, raízes de casca sobem em espiral pelas
##                       pernas, com espinhos, folhas e pontos de fibra verde, e um anel verde no chão.
##   Muralha de Raízes   (→↓↘+soco): cinco raízes grossas e curvas em leque; a caixa de acerto É o desenho
##                       (amostras ao longo de cada raiz); ao pegar, as raízes envolvem o corpo com uma rede verde,
##                       acompanham a queda e ficam enroladas sobre quem caiu; recuperação longa se errar.
## Tudo desenhado por código (sem partículas em nó, sem shader). Um nó por efeito, apagado sozinho.

const Q_AJOELHADO := 10.5   # quadro da animação "special" com as mãos no chão (9..13 ajoelhado)
const Q_INICIO_MURALHA := 3.0   # a Muralha pula os braços parados no alto (q0..q2) para a subida não virar borrão

# ------------------------------------------------------------------ paletas
static func _s() -> Array: return FxEsp.PAL["seiva"]
static func _b() -> Array: return FxEsp.PAL["casca"]
const FOLHA_SECA := [Color8(48, 34, 10), Color8(150, 120, 40), Color8(206, 176, 70), Color8(236, 214, 120)]

# ================================================================== SEMENTE: lutador
## segura a pose ajoelhada (plantando) um pouco depois de soltar a semente: a recuperação longa aparece na tela
static func semente(l: Lutador, dt: float) -> int:
	var ef := l.ef
	if l.lancado and not ef.has("s_hold"):
		ef["s_hold"] = l.tempo_estado + float(l.esp.get("planta_s", 0.28))
		l.boneco.t_max = Q_AJOELHADO / l.boneco.fps
	elif ef.has("s_hold") and not ef.has("s_solto") and l.tempo_estado >= float(ef["s_hold"]):
		ef["s_solto"] = true
		l.boneco.t_max = -1.0
	return Especiais._lancador(l, dt)

# ================================================================== SEMENTE: objeto no chão
## substitui ObjEsp._semente (devolve true). Raio de brotar e puxão de "um passo" vêm de ESP_MORROWEN.
static func semente_obj(o: ObjEsp, dt: float) -> bool:
	var a := o._alvo()
	o.p["fase"] = o.fase
	match o.fase:
		"plantada":
			o.p["armada"] = o.t_fase > 0.2
			o.p["fim"] = clampf((o.t_fase - (float(o.esp.get("espera", 3.0)) - 0.6)) / 0.6, 0.0, 1.0)
			if o.t_fase >= float(o.esp.get("espera", 3.0)):
				o.explodir(); return true
			if a == null: return true
			# um golpe baixo do oponente perto destrói a semente
			if a.estado == "golpe" and a.golpe.get("altura", "") == "baixo" and a.golpe.has("ativo"):
				var gt: float = a.boneco.t
				if gt >= a.golpe["ativo"][0] and gt <= a.golpe["ativo"][1] + 0.05:
					var ponta: Vector2 = a._ponto_golpe()
					if absf(ponta.x - o.position.x) < 16.0 and ponta.y > -26.0:
						o.explodir(); return true
			if o.p["armada"] and a.position.y > -6.0 and absf(a.position.x - o.position.x) < float(o.esp.get("raio_brota", 28.0)):
				o.fase = "brota"; o.t_fase = 0.0
		"brota":
			o.p["brota"] = clampf(o.t_fase / 0.08, 0.0, 1.0)
			if o.t_fase >= 0.08:
				var pe := Vector2(a.position.x, -8.0) if a else o.position
				if a and a.position.y > -10.0 and o._bater(o.golpe, pe):
					if a.estado == "preso":
						var pr := float(o.esp.get("prende", 0.6))
						FxEsp.seguir(o.get_parent(), "costura", a, "", pr + 0.22, {"vida": pr + 0.22, "prende": pr})
						# puxa "um passo" para a semente
						var d := o.position.x - a.position.x
						if absf(d) > 2.0: a.empurrao = signf(d) * sqrt(2.0 * Lutador.ATRITO * minf(absf(d), float(o.esp.get("puxa", 30.0))))
				murchar(o.get_parent(), o.position, false)
				o.vivo = false; o.queue_free()
	return true

## a semente se desfaz (tempo acabou, golpe baixo ou outra semente): terra e folhas secas, nada de lascas de lava
static func murchar(pai: Node, pos: Vector2, seca := true) -> void:
	if pai == null: return
	var e := EfeitoM.new()
	e.nome = "murcha"; e.vida = 0.35; e.p = {"seca": seca}
	e.position = pos.round(); e.z_index = 21
	pai.add_child(e)

# ================================================================== MURALHA: lutador
## substitui Especiais._muralha. Ajoelha com as mãos no chão enquanto as raízes trabalham.
static func muralha(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var fps := l.boneco.fps
	if not ef.has("m0"):
		ef["m0"] = true
		var t0 := Q_INICIO_MURALHA / fps
		if l.boneco.t < t0 and l.t_lancar > t0:
			l.boneco.t = t0
			l.boneco.vel = clampf((l.t_lancar - t0) / maxf(0.05, float(l.esp.get("saida_s", 0.14))), 0.5, 4.0)
	if not l.lancado and l.boneco.t >= l.t_lancar:
		l.lancado = true
		var e: Dictionary = l.esp.duplicate(); e["tipo"] = "raizes"
		ef["obj"] = l.main_ref.criar_objeto(l, e, Vector2(l.position.x, 0)) if l.main_ref else null
		ef["t_l"] = l.tempo_estado
		l.boneco.t_max = Q_AJOELHADO / fps
		Som.esp(l, "muralha_sobe", 0.0, 0.0)
		if l.main_ref: l.main_ref.tremor = maxf(l.main_ref.tremor, 0.12); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 1)
	if not l.lancado: return 0
	if not ef.has("solto"):
		var tl := l.tempo_estado - float(ef.get("t_l", 0.0))
		var o = ef.get("obj")
		var ok: bool = o != null and is_instance_valid(o) and o.vivo
		var pegou: bool = ok and o.pegou
		var resolv: bool = ok and o.resolvido
		var soltar := false
		var rec := float(l.esp.get("recup_falha", 0.22))
		if pegou:
			soltar = String(o.p.get("mf", "")) in ["enrola", "solta", "some"] or tl > 1.3
			rec = float(l.esp.get("recup_extra", 0.05))
		elif resolv:
			soltar = tl >= 0.3
			rec = 0.12
		else:
			soltar = tl >= 0.42 or not ok
		if soltar:
			ef["solto"] = true; ef["rec"] = rec
			l.boneco.t_max = -1.0
			l.boneco.vel = 1.7
		return 0
	if Especiais._anim_acabou(l):
		Especiais._fim(l, float(ef.get("rec", 0.1)))
	return 0

# ================================================================== MURALHA: objeto (raízes)
# as raízes nascem logo à frente das mãos dele no chão (mãos a ~43..54 px no quadro ajoelhado), como no GIF
const RZ_BASE := [40.0, 54.0, 68.0, 82.0, 96.0]
const RZ_ALT := [66.0, 88.0, 106.0, 116.0, 98.0]
const RZ_LEAN := [20.0, 16.0, 10.0, 4.0, -2.0]   # leque que fecha para a frente e para cima, com vão entre as raízes
const RZ_ARCO := [-5.0, 4.0, -4.0, 3.0, -3.0]   # barriga da curva (S leve), cada raiz de um jeito
const RZ_LARG := [7.0, 8.0, 9.0, 9.0, 8.0]
const RZ_PESO_PEGA := [0.0, 0.3, 0.85, 1.0, 0.75]   # quanto cada raiz se dobra para agarrar (as de trás ficam no leque)
const RZ_PEGA := [Vector2(-4, 16), Vector2(-2, 6), Vector2(2, -6), Vector2(6, -18), Vector2(8, 4)]   # onde cada raiz agarra (relativo à bacia)

static func _ease(x: float) -> float:
	x = clampf(x, 0.0, 1.0)
	return 1.0 - (1.0 - x) * (1.0 - x)

## crescimento de cada raiz (0..1), em leque: as de trás saem um pouquinho antes
static func _kk(p: Dictionary, i: int) -> float:
	return _ease((float(p.get("t", 0.0)) - 0.015 * i) / 0.17) * float(p.get("recolhe", 1.0))

static func _bez(a: Vector2, c: Vector2, b: Vector2, s: float) -> Vector2:
	return a.lerp(c, s).lerp(c.lerp(b, s), s)

## ponto da raiz i no parâmetro s (0 = chão, 1 = ponta), já com a curva para agarrar (p.pk) se pegou alguém
static func _rz_pt(p: Dictionary, i: int, s: float) -> Vector2:
	var b: float = RZ_BASE[i]
	var livre := Vector2(b + RZ_LEAN[i] * pow(s, 1.5) + RZ_ARCO[i] * sin(s * PI) + sin(s * 7.0 + i * 1.7) * 1.0, -RZ_ALT[i] * s)
	var pk := float(p.get("pk", 0.0))
	if pk <= 0.0 or not p.has("alvo"): return livre
	var al: Vector2 = p["alvo"] + RZ_PEGA[i]
	var curva := _bez(Vector2(b, 0), Vector2(b + RZ_LEAN[i] * 0.6, al.y * 0.55), al, s)
	return livre.lerp(curva, pk * RZ_PESO_PEGA[i])

static func _rz_larg(i: int, s: float) -> float:
	return lerpf(RZ_LARG[i], 3.0, pow(s, 1.2))

## a raiz encosta no corpo do alvo? (a caixa de acerto é o próprio desenho)
static func _toca(o: ObjEsp, a: Lutador) -> bool:
	var p := o.p
	var corpo := []
	for am in a.amostras_corpo():
		corpo.append([((am[0] as Vector2) - o.position) * Vector2(o.dir, 1), float(am[1])])
	for i in 5:
		var kk := _kk(p, i)
		if kk <= 0.02: continue
		var n := int(RZ_ALT[i] * kk / 6.0) + 1
		for j in n + 1:
			var s := kk * float(j) / maxf(1.0, n)
			var q := _rz_pt(p, i, s)
			var rr := _rz_larg(i, s) * 0.5 + 1.0
			for c in corpo:
				if (c[0] as Vector2).distance_to(q) < rr + float(c[1]): return true
	return false

## substitui ObjEsp._raizes (devolve true)
static func raizes(o: ObjEsp, dt: float) -> bool:
	var p := o.p
	var t := o.t_fase
	p["t"] = t; p["dir"] = o.dir
	if not p.has("mf"): p["mf"] = "cresce"
	var a := o._alvo()
	var dn = o.dono
	# anel verde nas mãos enquanto o Morrowen está ajoelhado
	p["anel"] = false
	if is_instance_valid(dn) and dn.estado == "especial" and String(dn.esp.get("tipo", "")) == "muralha":
		var qd: int = dn.boneco.quadro()
		if dn.boneco.nome == "special" and qd >= 9 and qd <= 13:
			p["anel"] = true
			p["maos"] = Vector2(((dn.posicao_osso("hand_r").x + dn.posicao_osso("hand_l").x) * 0.5 - o.position.x) * o.dir, 0.0)
	# acerto: só enquanto as raízes sobem (0,03..0,30 s)
	if not o.resolvido and a and t >= 0.03 and t <= 0.3 and _toca(o, a):
		o.resolvido = true
		var no_alto: bool = a.no_ar() or a.position.y < -8.0
		if no_alto:
			var g := o._golpe({"dano": float(o.esp.get("dano", 90.0)), "prende": float(o.esp.get("prende", 0.4)), "prende_pose": "raiz_ar"})
			if o._bater(g, a.posicao_osso("pelvis")):
				o.pegou = true
				a.vel = Vector2.ZERO
				p["t_pega"] = t; p["mf"] = "segura"
				Som.esp(o.dono, "muralha_prende", 0.0, 0.0, a.position.x)
		elif absf(a.position.x - o.position.x) < 100.0:
			var g2 := o._golpe({"dano": float(o.esp.get("dano_chao", 40.0)), "empurra": 260.0, "atordoa": 0.75, "prende": 0.0})
			o._bater(g2, a.posicao_osso("spine_01"))
	var mf: String = p["mf"]
	if o.pegou and a:
		p["alvo"] = (a.posicao_osso("pelvis") - o.position) * Vector2(o.dir, 1)
		p["pk"] = clampf((t - float(p.get("t_pega", t))) / 0.07, 0.0, 1.0)
		match mf:
			"segura":
				if a.estado != "preso": p["mf"] = "puxa"; p["t_mf"] = t
			"puxa":
				if a.estado in ["caido", "nocaute"] or (a.position.y >= -1.0 and a.estado != "queda"):
					p["mf"] = "enrola" if a.estado in ["caido", "nocaute"] else "some"; p["t_mf"] = t
				elif t - float(p["t_mf"]) > 0.8:
					p["mf"] = "some"; p["t_mf"] = t
			"enrola":
				p["cabeca"] = (a.posicao_osso("head") - o.position) * Vector2(o.dir, 1)
				p["pes"] = (a.posicao_osso("foot_l").lerp(a.posicao_osso("foot_r"), 0.5) - o.position) * Vector2(o.dir, 1)
				p["k_enrola"] = clampf((t - float(p["t_mf"])) / 0.45, 0.0, 1.0)
				if t - float(p["t_mf"]) >= 0.45: p["mf"] = "solta"; p["t_mf"] = t
			"solta":
				p["k_solta"] = clampf((t - float(p["t_mf"])) / 0.22, 0.0, 1.0)
				if t - float(p["t_mf"]) >= 0.22: o.vivo = false; o.queue_free(); return true
			"some":
				p["recolhe"] = 1.0 - clampf((t - float(p["t_mf"])) / 0.17, 0.0, 1.0)
				if t - float(p["t_mf"]) >= 0.17: o.vivo = false; o.queue_free(); return true
	else:
		if mf == "cresce" and t >= (0.32 if o.resolvido else 0.45):
			p["mf"] = "some"; p["t_mf"] = t; mf = "some"
		if mf in ["segura", "puxa", "enrola", "solta"]:   # o alvo sumiu
			p["mf"] = "some"; p["t_mf"] = t; mf = "some"
		if mf == "some":
			p["recolhe"] = 1.0 - clampf((t - float(p["t_mf"])) / 0.17, 0.0, 1.0)
			if t - float(p["t_mf"]) >= 0.17: o.vivo = false; o.queue_free(); return true
	if t > 2.6: o.vivo = false; o.queue_free()
	return true

# ================================================================== desenho
## folha em pixels: lâmina pontuda com contorno, luz em cima e sombra embaixo
const FOLHA_G := [[1, 1, 1], [0, 0, 2], [-1, 1, 3], [-2, 2, 4], [-3, 4, 5]]   # [linha, x inicial, x final]: lâmina inclinada para cima
const FOLHA_P := [[0, 0, 1], [-1, 1, 2], [-2, 3, 3]]
static func _folha(ci: CanvasItem, q: Vector2, lado: float, c: Array, tam := 1.0) -> void:
	var T := FxEsp.T
	var m: Array = FOLHA_G if tam >= 1.0 else FOLHA_P
	var x0 := roundf(q.x); var y0 := roundf(q.y)
	for lin in m:
		for xx in range(int(lin[1]), int(lin[2]) + 1):
			FxEsp.r(ci, x0 + lado * xx - 1, y0 + lin[0] - 1, 3, 3, T)
	for lin in m:
		for xx in range(int(lin[1]), int(lin[2]) + 1):
			var cor: Color = c[1] if lin[0] > 0 else (c[3] if xx == int(lin[1]) else c[2])
			FxEsp.px(ci, x0 + lado * xx, y0 + lin[0], cor)
	var ult: Array = m[m.size() - 1]
	FxEsp.px(ci, x0 + lado * int(ult[2]), y0 + int(ult[0]), c[4] if c.size() > 4 else c[3])

static func _x(ci: CanvasItem, q: Vector2, c: Array, r := 2) -> void:
	FxEsp.lin(ci, q + Vector2(-r, -r), q + Vector2(r, r), c[3])
	FxEsp.lin(ci, q + Vector2(-r, r), q + Vector2(r, -r), c[2])
	FxEsp.px(ci, q.x, q.y, c[4])

## traço grosso de casca: contorno escuro, miolo, luz de um lado, sombra do outro, manchas sem padrão (nada de faixas)
static func _casca_traco(ci: CanvasItem, pts: Array, largs: Array, sem: int) -> void:
	var T := FxEsp.T; var b := _b()
	for j in pts.size():
		var q: Vector2 = pts[j]; var w: float = largs[j] + 2.0
		FxEsp.r(ci, q.x - w * 0.5, q.y - 2, w, 5, T)
	for j in pts.size():
		var q: Vector2 = pts[j]; var w: float = largs[j]
		FxEsp.r(ci, q.x - w * 0.5, q.y - 1, w, 3, b[2])
		if w >= 3.0:
			FxEsp.r(ci, q.x - w * 0.5, q.y - 1, 1, 3, b[3])
			FxEsp.r(ci, q.x + w * 0.5 - 1, q.y - 1, 1, 3, b[1])
		var hh := FxEsp.h(sem * 131 + j)
		if w >= 5.0:
			FxEsp.px(ci, q.x - w * 0.5 + 1, q.y, b[3])
			if hh < 0.35: FxEsp.r(ci, q.x - w * 0.5 + 2 + hh * (w - 4.0), q.y - 1, 1, 2, b[1])
			elif hh > 0.85: FxEsp.px(ci, q.x - w * 0.5 + 2, q.y, b[4])
		elif hh > 0.9: FxEsp.px(ci, q.x - w * 0.25, q.y, b[4])

static func raizes_desenho(ci: CanvasItem, t: float, p: Dictionary) -> bool:
	var dir := float(p.get("dir", 1))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
	var c := _s(); var b := _b(); var T := FxEsp.T
	var mf: String = p.get("mf", "cresce")
	var tt := float(p.get("t", t))
	if mf in ["enrola", "solta"]:
		_enrolada(ci, tt, p)
		ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return true
	# chão rompido: placas tortas e torrões que saltam no começo
	for i in 6:
		var x := 6.0 + i * 10.0 + FxEsp.h(i) * 4.0
		var hh := 2.0 + FxEsp.h(i + 9) * 3.0
		FxEsp.poli(ci, PackedVector2Array([Vector2(x - 4, 1), Vector2(x - 1, -hh), Vector2(x + 2, -hh + 1), Vector2(x + 4, 1)]), b[1], T)
		FxEsp.px(ci, x - 1, -hh + 1, b[3])
	if tt < 0.3:
		for i in 8:
			var vx := (FxEsp.h(i + 20) - 0.3) * 60.0
			var vy := -90.0 - FxEsp.h(i + 40) * 70.0
			var q := Vector2(12.0 + i * 6.0 + vx * tt, vy * tt + 260.0 * tt * tt)
			if q.y < 0.0:
				FxEsp.r(ci, q.x - 1, q.y - 1, 3, 2, T); FxEsp.px(ci, q.x, q.y - 1, b[3] if i % 2 else b[2])
	# as cinco raízes (a de trás primeiro)
	for i in 5:
		var kk := _kk(p, i)
		if kk <= 0.01: continue
		var n := int(RZ_ALT[i] * kk / 2.0) + 1
		var pts := []; var ls := []
		for j in n + 1:
			var s := kk * float(j) / maxf(1.0, n)
			var ponta := clampf((s - (kk - 0.14)) / 0.14, 0.0, 1.0)   # ponta afinada também enquanto cresce
			pts.append(_rz_pt(p, i, s)); ls.append(lerpf(_rz_larg(i, s), 1.0, ponta * ponta))
		_casca_traco(ci, pts, ls, i)
		# ponta em gancho (só solta, sem presa)
		if kk > 0.6 and float(p.get("pk", 0.0)) < 0.5:
			var pt: Vector2 = pts[pts.size() - 1]
			FxEsp.lin(ci, pt, pt + Vector2(-3, -2), T, 3); FxEsp.lin(ci, pt, pt + Vector2(-3, -2), b[3], 1)
		# folhas grandes alternando os lados
		for fj in 4:
			var sf: float = [0.3, 0.48, 0.66, 0.84][fj]
			if sf > kk: break
			var lado := 1.0 if (fj + i) % 2 == 0 else -1.0
			var q := _rz_pt(p, i, sf) + Vector2(lado * _rz_larg(i, sf) * 0.5, 0)
			_folha(ci, q, lado, c, 1.2)
	# anel verde nas mãos (o chão "acorda")
	if p.get("anel", false):
		var m: Vector2 = p.get("maos", Vector2(14, 0))
		FxEsp.pontilhado(ci, int(m.x - 7), -3, 14, 3, c[1], int(tt * 12.0) % 2)
		FxEsp.anel(ci, m + Vector2(0, -1), 9.0, 2.5, 10, c[1])
		FxEsp.anel_tracejado(ci, m + Vector2(0, -1), 11.0, 3.0, 10, c[3], tt * 6.0)
		for i in 3: FxEsp.px(ci, m.x - 5 + i * 5, -4 - fposmod(tt * 30.0 + i * 4.0, 10.0), c[4])
	# presa: faixas de casca em volta do corpo e rede de seiva verde
	if float(p.get("pk", 0.0)) > 0.0 and p.has("alvo"):
		_rede(ci, tt, p["alvo"], float(p["pk"]))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	return true

static func _rede(ci: CanvasItem, t: float, al: Vector2, pk: float) -> void:
	var c := _s(); var b := _b(); var T := FxEsp.T
	# rede: diagonais de fibra verde com falhas, só onde as raízes chegaram
	var y0 := int(al.y - 30.0); var y1 := int(al.y + 16.0)
	var ymin := lerpf(float(y1), float(y0), pk)
	for yy in range(y0, y1):
		if yy < ymin: continue
		for xx in range(int(al.x - 11), int(al.x + 12)):
			var u := xx - int(al.x); var v := yy - int(al.y)
			var bordo := absf(u) > 8 or yy < y0 + 3 or yy > y1 - 3
			if posmod(u + v, 5) == 0 or posmod(u - v, 5) == 0:
				if bordo and posmod(u * 3 + v, 2) == 0: continue
				if FxEsp.h(u * 37 + v * 11) < 0.12: continue
				FxEsp.px(ci, xx, yy, c[3] if posmod(u + v, 10) == 0 else c[2])
	# três faixas de casca dando a volta (frente do corpo)
	for j in 3:
		var y := al.y - 20.0 + j * 13.0
		if y < ymin: continue
		var pts := []; var ls := []
		for s in 11:
			var f := float(s) / 10.0
			pts.append(Vector2(al.x - 10.0 + f * 20.0, y + sin(f * PI) * 3.0 - f * 2.0)); ls.append(3.0)
		_casca_traco(ci, pts, ls, 30 + j)
		_x(ci, Vector2(al.x - 3 + j * 3, y + 2), c)
		_folha(ci, Vector2(al.x + 10, y - 1), 1.0, c, 0.8)
	for i in 3: FxEsp.px(ci, al.x - 6 + i * 6, al.y - 26 - fposmod(t * 40.0 + i * 5, 12.0), c[4])

## depois da queda: raízes deitadas e arcos de casca prendendo o corpo no chão, com folhas e pontos verdes
static func _enrolada(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var c := _s(); var b := _b(); var T := FxEsp.T
	var hd: Vector2 = p.get("cabeca", Vector2(30, -6)); var pe: Vector2 = p.get("pes", Vector2(80, -4))
	var ke := _ease(float(p.get("k_enrola", 1.0)) / 0.3)
	var ks := float(p.get("k_solta", 0.0))
	var x0 := minf(hd.x, pe.x) - 4.0; var x1 := maxf(hd.x, pe.x) + 4.0
	# raiz deitada ao longo do corpo
	var pts := []; var ls := []
	var n := int((x1 - x0) / 2.0)
	for j in n + 1:
		var f := float(j) / maxf(1.0, n)
		if f > ke: break
		pts.append(Vector2(lerpf(x0, x1, f), -2.0 - sin(f * 9.0) * 1.0 + ks * 2.0)); ls.append(5.0 - ks * 2.0)
	if ks < 0.9: _casca_traco(ci, pts, ls, 50)
	# arcos por cima do corpo
	for j in 4:
		var f := 0.14 + j * 0.24
		var x := lerpf(x0, x1, f)
		var alt := (12.0 + FxEsp.h(j + 60) * 5.0) * ke * (1.0 - ks)
		if alt < 1.0: continue
		var ap := []; var al := []
		for s in 9:
			var u := float(s) / 8.0
			ap.append(Vector2(x - 7.0 + u * 14.0, -sin(u * PI) * alt)); al.append(4.0)
		_casca_traco(ci, ap, al, 60 + j)
		_x(ci, Vector2(x, -alt - 1), c)
	# cama de folhas (secam e escorregam no fim)
	for i in 9:
		var x := lerpf(x0, x1, (i + 0.5) / 9.0)
		var cor: Array = c if ks < 0.4 else FOLHA_SECA
		_folha(ci, Vector2(x, -2.0 - FxEsp.h(i + 70) * 6.0 + ks * 4.0), 1.0 if i % 2 else -1.0, cor, 1.1)

# ---------------------------------------------------------------- semente plantada
static func semente_desenho(ci: CanvasItem, t: float, p: Dictionary) -> bool:
	var c := _s(); var b := _b(); var T := FxEsp.T
	var nasce := _ease(t / 0.12)
	var fim := float(p.get("fim", 0.0))
	var pisca := fim > 0.0 and int(t * (8.0 + fim * 10.0)) % 2 == 0
	var pulso := 1 if int(t * 4.0) % 2 == 0 else 0
	var br := float(p.get("brota", 0.0))
	# halo de seiva pontilhado (lê sobre cenário escuro), pulsando
	var hr := int(7 + pulso + br * 4)
	if not pisca:
		FxEsp.pontilhado(ci, -hr, -9 - hr, hr * 2 + 1, hr * 2, c[1], int(t * 6.0) % 2)
		FxEsp.anel(ci, Vector2(0, -8), hr + 1, hr, 8, c[2] if p.get("armada", true) else c[1], t * 1.5)
	# montinho de terra
	FxEsp.poli(ci, PackedVector2Array([Vector2(-7, 1), Vector2(-5, -2), Vector2(-2, -4) * nasce, Vector2(3, -4) * nasce, Vector2(6, -2), Vector2(7, 1)]), b[1], T)
	FxEsp.r(ci, -4, -3 * nasce, 6, 1, b[2]); FxEsp.px(ci, -5, -1, b[3]); FxEsp.px(ci, 4, -2, b[0])
	if nasce < 0.6: return true
	# semente: gota de casca com a costura de fibra brilhando
	var sy := -4.0 - br * 3.0
	FxEsp.poli(ci, PackedVector2Array([Vector2(0, sy - 8), Vector2(3, sy - 5), Vector2(3, sy - 1), Vector2(0, sy + 1), Vector2(-3, sy - 1), Vector2(-3, sy - 5)]), b[2], T)
	FxEsp.px(ci, -2, sy - 5, b[4]); FxEsp.px(ci, -2, sy - 4, b[3])
	FxEsp.r(ci, 0, sy - 7, 1, 7, c[3] if pulso else c[2])
	FxEsp.px(ci, -1, sy - 5, c[4] if pulso else c[3]); FxEsp.px(ci, 1, sy - 3, c[3])
	# broto de duas folhas
	var top := Vector2(0, sy - 8)
	FxEsp.r(ci, top.x, top.y - 3 - br * 3.0, 1, 3 + br * 3.0, c[2])
	var fy := top.y - 3 - br * 3.0
	FxEsp.poli(ci, PackedVector2Array([Vector2(0, fy), Vector2(-3, fy - 3), Vector2(-6, fy - 2), Vector2(-3, fy + 1)]), c[2], T)
	FxEsp.poli(ci, PackedVector2Array([Vector2(1, fy), Vector2(4, fy - 3), Vector2(7, fy - 3), Vector2(4, fy + 1)]), c[3], T)
	FxEsp.px(ci, -3, fy - 2, c[4]); FxEsp.px(ci, 4, fy - 2, c[4])
	if p.get("armada", true) and int(t * 10.0) % 4 == 0: FxEsp.px(ci, 0, fy - 4, c[4])
	for i in 2: FxEsp.px(ci, -4 + i * 8, -10 - fposmod(t * 14.0 + i * 6.0, 10.0), c[3])
	return true

# ---------------------------------------------------------------- raízes que costuram as pernas (segue o alvo)
static func costura_desenho(ci: CanvasItem, t: float, p: Dictionary) -> bool:
	var c := _s(); var b := _b(); var T := FxEsp.T
	var vida := float(p.get("vida", 0.8))
	var cresce := _ease(t / 0.12)
	var quebra := clampf((t - (vida - 0.24)) / 0.24, 0.0, 1.0)
	# anel verde no chão ao brotar
	var ka := clampf(t / 0.2, 0.0, 1.0)
	FxEsp.anel(ci, Vector2(0, -1), 14.0 + ka * 9.0, 2.5 + ka * 2.0, 14, c[2] if t > 0.25 else c[3], 0.0, 1)
	if quebra < 0.5: FxEsp.anel_tracejado(ci, Vector2(0, -1), 14.0 + ka * 9.0, 2.5 + ka * 2.0, 14, c[4] if t < 0.2 else c[3], t * 4.0)
	# torrões que saltam
	if t < 0.25:
		for i in 6:
			var vx := (FxEsp.h(i + 3) - 0.5) * 90.0
			var q := Vector2(vx * t, -110.0 * t + 300.0 * t * t)
			if q.y < 0.0: FxEsp.r(ci, q.x - 1, q.y - 1, 2, 2, b[1])
	if quebra < 1.0:
		# rede de fibra na base
		for yy in range(-12, 0):
			for xx in range(-15, 16):
				if (posmod(xx + yy, 4) == 0 or posmod(xx - yy, 4) == 0) and FxEsp.h(xx * 7 + yy * 13) < 0.75 * cresce * (1.0 - quebra):
					FxEsp.px(ci, xx, yy, c[2] if posmod(xx, 3) else c[3])
		# quatro raízes em espiral; atrás das pernas mais escuras e finas, na frente com contorno, espinhos e folhas
		var alt_max := 52.0 * cresce * (1.0 - quebra * 0.6)
		var frentes := []   # [a, b, larg] dos trechos da frente
		var enfeites := []  # [ponto, tipo, lado]
		for j in 4:
			var hj := alt_max * (0.85 + FxEsp.h(j + 1) * 0.2)
			var th0 := j * PI * 0.5 + 0.4
			var prev := Vector2.ZERO; var tem := false
			var y := 0.0
			while y <= hj:
				var ang := th0 + y * 0.1
				var rr := 15.0 - y * 0.1
				var q := Vector2(cos(ang) * rr, -y)
				var frente := sin(ang) > -0.15
				var w := 3 if y < 20.0 else (2 if y < 38.0 else 1)
				if tem:
					if frente: frentes.append([prev, q, w])
					else:
						FxEsp.lin(ci, prev, q, b[0], w + 1)
						FxEsp.lin(ci, prev, q, b[1], maxi(1, w - 1))
				if frente and int(y) % 8 == 4: enfeites.append([q, 0, signf(q.x) if absf(q.x) > 1.0 else 1.0])
				if frente and int(y) % 12 == 8: enfeites.append([q, 1, 1.0 if cos(ang) > 0.0 else -1.0])
				prev = q; tem = true
				y += 2.0
		for f in frentes: FxEsp.lin(ci, f[0], f[1], T, int(f[2]) + 2)
		for f in frentes:
			FxEsp.lin(ci, f[0], f[1], b[2], int(f[2]))
			if int(f[2]) >= 2: FxEsp.px(ci, (f[0] as Vector2).x, (f[0] as Vector2).y - 1, b[3])
		for e in enfeites:
			var q: Vector2 = e[0]
			if e[1] == 0:   # espinho
				FxEsp.px(ci, q.x + e[2] * 2, q.y - 1, T); FxEsp.px(ci, q.x + e[2] * 3, q.y - 2, b[4])
			else:
				_folha(ci, q + Vector2(e[2] * 2, 0), e[2], c, 1.0)
		# pontos de costura de fibra verde atravessando as pernas
		for i in 3:
			var yy := -8.0 - i * 13.0
			if -yy > alt_max: break
			for k in 7:
				FxEsp.r(ci, -13 + k * 4, yy, 2, 1, c[3] if k % 2 else c[2])
			_x(ci, Vector2(-4 + i * 4, yy - 3), c)
	# no fim as raízes se desfazem em folhas secas e lascas de casca
	if quebra > 0.0:
		for i in 12:
			var x0 := (FxEsp.h(i + 80) - 0.5) * 24.0
			var y0 := -FxEsp.h(i + 90) * 46.0
			var q := Vector2(x0 + (FxEsp.h(i + 99) - 0.5) * 20.0 * quebra, y0 + 140.0 * quebra * quebra)
			if q.y > 0.0: q.y = 0.0
			if i % 3 == 0: FxEsp.r(ci, q.x - 1, q.y - 1, 3, 2, b[2])
			else: _folha(ci, q, 1.0 if i % 2 else -1.0, FOLHA_SECA if i % 2 else c, 0.8)
	return true

# ---------------------------------------------------------------- efeito solto (semente murchando)
class EfeitoM extends Node2D:
	var nome := ""
	var t := 0.0
	var vida := 0.35
	var p := {}
	func _process(dt: float) -> void:
		t += dt
		if t >= vida: queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var k := t / vida
		var b: Array = FxEsp.PAL["casca"]; var c: Array = FxEsp.PAL["seiva"]
		for i in 7:
			var vx := (FxEsp.h(i + 5) - 0.5) * 50.0
			var q := Vector2(vx * t, -70.0 * t + 260.0 * t * t)
			if q.y > 0.0: q.y = 0.0
			if i % 2 == 0: FxEsp.r(self, q.x - 1, q.y - 1, 2, 2, b[1])
			else:
				var cor: Array = EspMorrowen.FOLHA_SECA if p.get("seca", true) else c
				EspMorrowen._folha(self, q, 1.0 if i % 4 == 1 else -1.0, cor, 0.7)
		FxEsp.r(self, -6, -1, 12 - int(k * 6.0), 2, b[1])
