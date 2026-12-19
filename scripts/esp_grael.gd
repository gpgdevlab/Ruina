extends RefCounted
class_name EspGrael
## (18/12, correção) Os dois especiais do Grael, tirados do plano (docs/especiais_reimaginados.txt) e dos GIFs
## de conceito (lado "NOVO (PROTÓTIPO)"), medidos na câmera do jogo a 480x270 (o Grael tem ~115 px).
##
##  Badalada do Silêncio: ele ergue o braço e bate no próprio sino (pose: quadros 2-11 da "victory", até a
##    animação nova chegar). A cúpula é OVAL (rx 76, ry ~61, cobre o corpo com folga), com aro dourado contornado,
##    anel ciano por dentro, malha pontilhada, arcos de som, coroa de sino no alto e elipse dourada no chão.
##    Protege 0,5 s (igual ao documento) e depois some em 0,6 s, desbotando de cima para baixo.
##  Sino Emborcado: o sino (~92 px, 0,8x o Grael) cai do alto e cobre o corpo no ar; bate no chão com ele dentro,
##    fica plantado durante os 0,5 s vulneráveis e só então sobe e desbota (antes sumia no quadro da aterrissagem).
##
## Tudo desenhado por código (draw_rect), um nó por efeito, reaproveitado e apagado no fim. Nada de partículas
## por nó: as faíscas e lascas são desenhadas no mesmo nó (menos de 40 peças por especial).

const FPS := 15.0
# Badalada: quadros da "victory" (braço sobe, mão bate no alto do sino, segura, desce)
const VIC_INI := 2.0      # braço já subindo
const VIC_BATE := 4.5     # mão no sino = momento do dobre (sai a cúpula)
const VIC_SEGURA := 7.5   # mão ainda no sino enquanto a cúpula protege
const VIC_FIM := 10.5     # braço de volta
const CUP_ECO := 0.6      # a cúpula some (sem proteger) depois dos 0,5 s
# Sino: alturas (px) em relação aos pés
const SINO_ALTO := 92.0
const SINO_AR := -16.0    # boca do sino no ar: o corpo do pulo vai de -110 a -20 px
const SINO_SOBE := 0.4    # tempo para subir e desbotar no fim

static func iniciar(l: Lutador, t: String, _vel: float) -> void:
	if t == "cupula": _iniciar_cupula(l)
	else: _iniciar_sino(l)

static func _t_q(q: float) -> float:
	return q / FPS + 0.001

# ================================================================= Badalada do Silêncio
static func _iniciar_cupula(l: Lutador) -> void:
	var saida := maxf(0.04, float(l.esp.get("saida_s", 0.1)))
	Especiais._anim(l, "victory", 1.0)
	l.boneco.t = _t_q(VIC_INI)
	l.boneco.vel = (VIC_BATE - VIC_INI) / FPS / saida
	l.ef["fase"] = "ergue"
	l.ef["t_bate"] = saida

static func cupula(l: Lutador, _dt: float) -> int:
	var ef := l.ef
	var dur := float(l.esp.get("duracao", 0.5))
	if not l.lancado and l.tempo_estado >= float(ef.get("t_bate", 0.1)):
		l.lancado = true
		var e: Dictionary = l.esp.duplicate()
		var obj = l.main_ref.criar_objeto(l, e, Vector2(l.position.x, 0)) if l.main_ref else null
		if obj:
			obj.p["cabeca"] = (l.posicao_osso("head") - Vector2(l.position.x, 0)) * Vector2(l.olhando, 1)
		ef["obj"] = obj
		l.invencivel = true
		ef["t_inv"] = l.tempo_estado + dur
		ef["fase"] = "segura"
		l.boneco.t = _t_q(VIC_BATE)
		l.boneco.vel = (VIC_SEGURA - VIC_BATE) / FPS / dur
		l.boneco.t_max = _t_q(VIC_SEGURA)
		Som.tocar("golpe_forte_metal", -4.0, 0.0)
		Som.tocar("queda", -6.0, 0.0)
	if ef.get("fase", "") == "segura" and l.tempo_estado >= float(ef.get("t_inv", 0.0)):
		l.invencivel = false
		l.sem_especial_t = maxf(l.sem_especial_t, float(l.esp.get("sem_especial_dono", 1.0)))
		ef["fase"] = "desce"
		l.boneco.t_max = _t_q(VIC_FIM)
		l.boneco.vel = 2.0
		ef["t_desce"] = l.tempo_estado + (VIC_FIM - VIC_SEGURA) / FPS / 2.0
	if ef.get("fase", "") == "desce" and l.tempo_estado >= float(ef.get("t_desce", 0.0)):
		Especiais._fim(l, float(l.esp.get("recup_extra", 0.0)))
	return 0

## objeto da cúpula (ObjEsp): fase "ativa" (protege, empurra) e depois "eco" (só o desenho sumindo)
static func obj_cupula(o: ObjEsp, _dt: float) -> void:
	var dur := float(o.esp.get("duracao", 0.5))
	var rr := float(o.p.get("raio", 76.0))
	o.p["ry"] = roundf(rr * 0.8)
	o.p["dur"] = dur
	o.p["k"] = clampf(o.t_fase / dur, 0.0, 1.0)
	if o.fase == "ativa":
		var a := o._alvo()
		if not o.acertou_ja and a and o.t_fase >= 0.03 and _dentro_cupula(o, a, rr, float(o.p["ry"])):
			o.acertou_ja = true
			o._bater(o.golpe, a.posicao_osso("spine_03"), o.position.x)
		if o.t_fase >= dur:
			o.fase = "eco"
	elif o.t_fase >= dur + CUP_ECO:
		o.vivo = false; o.queue_free()

## o corpo do alvo encosta na cúpula (elipse rx x ry com o centro a ry acima do chão)?
static func _dentro_cupula(o: ObjEsp, a: Lutador, rx: float, ry: float) -> bool:
	for osso in ["spine_03", "pelvis", "head"]:
		var c: Vector2 = a.posicao_osso(osso) - o.position
		var dx := c.x / (rx + 10.0); var dy := (c.y + ry) / (ry + 10.0)
		if dx * dx + dy * dy <= 1.0: return true
	return false

static func ret_cupula(o: ObjEsp) -> Rect2:
	var rr := float(o.p.get("raio", 76.0)); var ry := float(o.p.get("ry", roundf(rr * 0.8)))
	return Rect2(o.position.x - rr, o.position.y - ry * 2.0, rr * 2.0, ry * 2.0)

# ================================================================= Sino Emborcado
static func _iniciar_sino(l: Lutador) -> void:
	Especiais._anim(l, "jump", 1.2)
	l.vel = Vector2(0.0, -300.0)
	l.ef["fase"] = "sobe"
	var s := FxEsp.tocar(Especiais._pai(l), "sino", Vector2(l.posicao_osso("pelvis").x, l.position.y - 190.0), l.olhando, 4.0,
		{"a": 0.0}, 22)
	l.ef["sino"] = s

static func sino(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var s = ef.get("sino")
	var ok: bool = s != null and is_instance_valid(s)
	if ef["fase"] in ["sobe", "cai"]:
		if l.vel.y > 0.0 and ef["fase"] == "sobe":
			ef["fase"] = "cai"; l.invencivel = true
			l.boneco.t_max = l.boneco.t
		var tocou := Especiais._fisica_ar(l, dt, 1.25)
		if ok:
			# o sino cai do alto mais rápido que o pulo e engole o corpo perto do ápice
			var k := smoothstep(0.0, 0.12, l.tempo_estado)
			var ofs := lerpf(-130.0, SINO_AR, k)
			s.position = Vector2(l.posicao_osso("pelvis").x, l.position.y + ofs).round()
			s.p["a"] = clampf(l.tempo_estado / 0.06, 0.0, 1.0)
			s.vida = s.t + 4.0
			# coberto pelo sino: o corpo fica escondido dentro dele (volta no limpar, quando o sino sobe)
			if k >= 0.98: l.boneco.visible = false
		if tocou:
			l.invencivel = false
			ef["fase"] = "onda"
			var e: Dictionary = l.esp.duplicate(); e["tipo"] = "sino_onda"
			if l.main_ref:
				l.main_ref.criar_objeto(l, e, Vector2(l.position.x, 0))
				l.main_ref.tremor = maxf(l.main_ref.tremor, 0.18); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 2)
			Som.tocar("queda", 0.0, 0.0)
			Som.tocar("golpe_forte_metal", -3.0, 0.0)
			if ok:   # fica plantado no chão com ele dentro (sobe só no limpar, depois dos 0,5 s vulneráveis)
				s.position = Vector2(s.position.x, 0.0).round()
				s.p["a"] = 1.0; s.p["imp"] = s.t
				s.vida = s.t + 3.0
			Especiais._segura(l, "crouch", 0.2)
			Especiais._fim(l, float(l.esp.get("vulneravel", 0.5)))
	return 0

## fim do especial (acabou ou levou golpe): o sino não some na hora; sobe e desbota
static func limpar(ef: Dictionary) -> void:
	var s = ef.get("sino")
	if s != null and is_instance_valid(s):
		if not s.p.has("sobe"):
			s.p["sobe"] = s.t
			s.vida = s.t + (SINO_SOBE if s.p.has("imp") else 0.2)
	ef.erase("sino")

## objeto da onda: acerta até 0,26 s (raio até 86 + corpo); o desenho continua a esfriar até 0,6 s
static func obj_sino_onda(o: ObjEsp, _dt: float) -> void:
	var mx := float(o.p.get("max", 86.0))
	o.p["raio"] = lerpf(10.0, mx, clampf(o.t_fase / 0.24, 0.0, 1.0))
	o.p["t"] = o.t_fase
	var a := o._alvo()
	if not o.acertou_ja and a and o.t_fase <= 0.26:
		if a.position.y > -6.0 and absf(a.position.x - o.position.x) <= float(o.p["raio"]) + 12.0:
			o.acertou_ja = true
			o._bater(o.golpe, Vector2(a.position.x, -10.0), o.position.x)
	if o.t_fase >= 0.6:
		o.vivo = false; o.queue_free()

# ================================================================= desenho
const OURO := [Color8(30, 18, 8), Color8(84, 50, 20), Color8(150, 98, 40), Color8(212, 156, 74), Color8(255, 228, 156)]
const AZUL := [Color8(14, 26, 48), Color8(30, 70, 110), Color8(96, 156, 210), Color8(150, 210, 255), Color8(236, 248, 255)]

static func _c(c: Color, a: float) -> Color:
	return Color(c, c.a * a)

## cúpula oval de silêncio. p.raio, p.ry, p.dur, p.cabeca (onde a mão bateu)
static func desenhar_cupula(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var rx0 := float(p.get("raio", 76.0)); var ry0 := float(p.get("ry", roundf(rx0 * 0.8)))
	var dur := float(p.get("dur", 0.5))
	var abre := smoothstep(0.0, 0.09, t)
	var rx := roundf(rx0 * lerpf(0.35, 1.0, abre)); var ry := roundf(ry0 * lerpf(0.35, 1.0, abre))
	var eco := clampf((t - dur) / CUP_ECO, 0.0, 1.0)      # 0 protegendo, 1 sumiu
	var A := 1.0 - eco * 0.6
	var flash := clampf(1.0 - t / 0.12, 0.0, 1.0)
	var cy := -ry
	var dis := eco     # no eco a cúpula se desfaz em pixels (pontilhado), sem virar "tigela"
	# malha pontilhada (rede de pontos a cada 3 px) dentro da elipse
	var fase := int(t * 8.0) % 3
	var y := -ry * 2 + 3
	var linha := 0
	while y < -2:
		var dy := (y - cy) / ry
		var w := rx * sqrt(maxf(0.0, 1.0 - dy * dy)) - 4.0
		var forte := linha % 3 == 0
		var x := -w + posmod(int(-w) + fase, 3)
		var j := 0
		while x < w:
			if dis <= 0.0 or FxEsp.h(j * 31 + linha * 7) > dis:
				ci.draw_rect(Rect2(roundf(x), y, 1, 1), _c(AZUL[3] if forte else AZUL[2], (0.7 if forte else 0.42) * A))
			x += 3.0; j += 1
		y += 3; linha += 1
	# arcos de som (curvos, saindo do sino dele): ciano e dourado alternados
	if eco < 1.0:
		for i in 8:
			var fr := fposmod(t * 1.6 + h_(i) * 0.6, 1.0)
			var rad := lerpf(0.34, 0.8, fr)
			var cor: Color = AZUL[4] if i % 2 == 0 else OURO[4]
			_arco(ci, Vector2(0, cy), rx * rad, ry * rad, _ang_arco(i), 0.36, _c(cor, (1.0 - fr * 0.5) * (1.0 - eco)))
	# anel ciano por dentro do aro
	_elipse(ci, Vector2(0, cy), rx - 3, ry - 3, _c(AZUL[3], 0.9 * A), 1, dis)
	# aro dourado: contorno escuro, ouro, brilho em cima
	_elipse(ci, Vector2(0, cy), rx, ry, _c(OURO[0], A), 4, dis)
	_elipse(ci, Vector2(0, cy), rx, ry, _c(OURO[3].lerp(Color.WHITE, flash), A), 2, dis)
	_elipse(ci, Vector2(0, cy), rx, ry, _c(OURO[4], A), 1, dis, true)
	# contas douradas no aro
	for i in 14:
		if FxEsp.h(i + 90) < dis: continue
		var a := TAU * i / 14.0 + 0.11
		var q := Vector2(cos(a) * rx, cy + sin(a) * ry).round()
		if q.y > -2: continue
		ci.draw_rect(Rect2(q.x - 2, q.y - 2, 4, 4), _c(OURO[0], A))
		ci.draw_rect(Rect2(q.x - 1, q.y - 1, 2, 2), _c(OURO[4] if i % 2 else AZUL[4], A))
	# coroa de sino no alto (alça em laço sobre uma base)
	if dis < 0.6:
		_coroa(ci, Vector2(0, -ry * 2.0 - 1.0), A * (1.0 - dis / 0.6))
	# elipse dourada no chão, com 3 marcos azuis
	var gr := rx + 4.0
	_elipse(ci, Vector2(0, 0), gr, 5, _c(OURO[0], A * 0.9), 3, dis)
	_elipse(ci, Vector2(0, 0), gr, 5, _c(OURO[3], A), 1, dis)
	for i in 3:
		var mx := (-0.62 + i * 0.62) * gr
		ci.draw_rect(Rect2(roundf(mx) - 1, 3, 3, 3), _c(OURO[0], A))
		ci.draw_rect(Rect2(roundf(mx), 2, 1, 3), _c(AZUL[4], A))
	# o dobre: lampejo e anéis curtos onde a mão bateu no sino (primeiros 0,25 s)
	if t < 0.25:
		var hp: Vector2 = p.get("cabeca", Vector2(0, -100))
		var k := t / 0.25
		FxEsp.anel(ci, hp, 5.0 + k * 16.0, 4.0 + k * 12.0, 10, _c(AZUL[4], 1.0 - k))
		FxEsp.anel(ci, hp, 2.0 + k * 9.0, 2.0 + k * 7.0, 8, _c(OURO[4], 1.0 - k))
		FxEsp.brilho(ci, hp + Vector2(0, -6), int(5.0 - k * 3.0), _c(AZUL[4], 1.0 - k), Color.WHITE)

static func h_(i: int) -> float:
	return FxEsp.h(i * 7 + 3)

static func _ang_arco(i: int) -> float:
	# 8 arcos em volta do corpo (como no GIF): dois de cada lado no alto, dois no meio, dois embaixo
	return [-2.45, -0.7, -2.95, -0.2, 2.85, 0.3, 2.35, 0.8][i]

## arco curto de elipse (2 px de espessura, contorno escuro embaixo para ler sobre cenário claro)
static func _arco(ci: CanvasItem, c: Vector2, rx: float, ry: float, a0: float, larg: float, cor: Color) -> void:
	var n := maxi(3, int(larg * maxf(rx, ry) / 1.5))
	for j in n + 1:
		var a := a0 - larg * 0.5 + larg * j / n
		var q := (c + Vector2(cos(a) * rx, sin(a) * ry)).round()
		if q.y > -2: continue
		ci.draw_rect(Rect2(q.x, q.y + 1, 2, 1), Color(OURO[0], cor.a * 0.6))
		ci.draw_rect(Rect2(q.x, q.y, 2, 1), cor)

## elipse de pixels (sem antisserrilhado). larg = espessura; dis = fração de pixels que já sumiu; so_cima = brilho
static func _elipse(ci: CanvasItem, c: Vector2, rx: float, ry: float, cor: Color, larg: int, dis: float, so_cima := false) -> void:
	var n := int(maxf(24.0, (rx + ry) * 1.6))
	var ant := Vector2(INF, INF)
	var o := float(larg - 1) * 0.5
	for i in n:
		var a := TAU * i / n
		if so_cima and sin(a) > -0.25: continue
		if dis > 0.0 and FxEsp.h(i / 3 + 200) < dis: continue
		var q := (c + Vector2(cos(a) * rx, sin(a) * ry)).round()
		if q == ant: continue
		ant = q
		ci.draw_rect(Rect2(q.x - o, q.y - o, larg, larg), cor)

## coroa de sino dourada: base e laço (alça) com contorno
static func _coroa(ci: CanvasItem, b: Vector2, A: float) -> void:
	var T := _c(OURO[0], A); var o := _c(OURO[3], A); var hi := _c(OURO[4], A)
	ci.draw_rect(Rect2(b.x - 6, b.y - 3, 13, 4), T); ci.draw_rect(Rect2(b.x - 5, b.y - 2, 11, 2), o)
	ci.draw_rect(Rect2(b.x - 4, b.y - 2, 3, 1), hi)
	# laço
	ci.draw_rect(Rect2(b.x - 5, b.y - 11, 11, 9), T)
	ci.draw_rect(Rect2(b.x - 4, b.y - 10, 9, 7), o)
	ci.draw_rect(Rect2(b.x - 2, b.y - 8, 5, 4), T)
	ci.draw_rect(Rect2(b.x - 4, b.y - 10, 3, 1), hi); ci.draw_rect(Rect2(b.x - 4, b.y - 9, 1, 3), hi)
	# pontas da coroa (laterais)
	ci.draw_rect(Rect2(b.x - 9, b.y - 7, 4, 4), T); ci.draw_rect(Rect2(b.x - 8, b.y - 6, 2, 2), o)
	ci.draw_rect(Rect2(b.x + 6, b.y - 7, 4, 4), T); ci.draw_rect(Rect2(b.x + 7, b.y - 6, 2, 2), o)
	ci.draw_rect(Rect2(b.x, b.y - 13, 1, 2), hi)

## meia-largura do sino (px) na altura y (0 = boca, negativo para cima); 0 fora do corpo
static func _largura_sino(y: float) -> float:
	const P := [[-88.0, 9.0], [-86.0, 15.0], [-83.0, 18.5], [-79.0, 20.5], [-74.0, 21.5], [-60.0, 22.0], [-44.0, 23.0],
		[-30.0, 24.5], [-20.0, 27.0], [-12.0, 30.5], [-6.0, 33.0], [-2.0, 34.0], [0.0, 34.0]]
	if y < P[0][0] or y > 0.0: return 0.0
	for i in P.size() - 1:
		if y <= P[i + 1][0]:
			var f: float = (y - P[i][0]) / (P[i + 1][0] - P[i][0])
			return lerpf(P[i][1], P[i + 1][1], f)
	return 34.0

## sino de bronze gigante (~92 px). Nó na boca do sino. p.a (aparece), p.imp (t do impacto), p.sobe (t da subida)
static func desenhar_sino(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var A := float(p.get("a", 1.0))
	var oy := 0.0
	var claro := 0.0
	if p.has("sobe"):
		var k := clampf((t - float(p["sobe"])) / SINO_SOBE, 0.0, 1.0)
		oy = -(1.0 - (1.0 - k) * (1.0 - k)) * 120.0
		A *= 1.0 - k
		claro = clampf(1.0 - k * 4.0, 0.0, 1.0) * 0.5     # lampejo claro quando começa a subir (como no GIF)
	var imp := float(p.get("imp", -1.0))
	var ti := t - imp if imp >= 0.0 else -1.0
	# achata 1 quadro no impacto
	var esm := 1.0
	if ti >= 0.0 and ti < 0.07: esm = 0.94
	if A <= 0.01: return
	var cor := func(c: Color) -> Color: return Color(c.lerp(Color(1, 1, 1), claro), A)
	var T: Color = cor.call(OURO[0])
	var brilho_az := 0.65 + 0.35 * sin(t * 9.0)
	# corpo, linha a linha
	for yy in range(-88, 1):
		var w := roundf(_largura_sino(float(yy)))
		if w <= 0.0: continue
		var y := roundf(yy * esm + oy)
		# halo azul pontilhado (brilho em volta do sino)
		var ph := (yy + int(t * 14.0)) & 1
		ci.draw_rect(Rect2(-w - 2, y, 1, 1), Color(AZUL[3], A * 0.55 * brilho_az))
		ci.draw_rect(Rect2(w + 1, y, 1, 1), Color(AZUL[3], A * 0.55 * brilho_az))
		ci.draw_rect(Rect2(-w - 3 - ph, y, 1, 1), Color(AZUL[3 + ph], A * brilho_az))
		ci.draw_rect(Rect2(w + 2 + ph, y, 1, 1), Color(AZUL[3 + ph], A * brilho_az))
		ci.draw_rect(Rect2(-w - 1, y, w * 2 + 2, 1), T)
		# faixas verticais: escuro, médio, brilho, base, médio, escuro
		var x0 := -w; var lw := w * 2.0
		ci.draw_rect(Rect2(x0, y, lw, 1), cor.call(OURO[3]))
		ci.draw_rect(Rect2(x0, y, roundf(lw * 0.08), 1), cor.call(OURO[1]))
		ci.draw_rect(Rect2(x0 + roundf(lw * 0.08), y, roundf(lw * 0.1), 1), cor.call(OURO[2]))
		ci.draw_rect(Rect2(x0 + roundf(lw * 0.24), y, maxf(2.0, roundf(lw * 0.08)), 1), cor.call(OURO[4]))
		ci.draw_rect(Rect2(x0 + roundf(lw * 0.66), y, roundf(lw * 0.18), 1), cor.call(OURO[2]))
		ci.draw_rect(Rect2(x0 + roundf(lw * 0.84), y, lw - roundf(lw * 0.84), 1), cor.call(OURO[1]))
		# pontilhado nas transições (pixel art, sem degradê liso)
		var xd := x0 + roundf(lw * 0.58) + (yy & 1)
		ci.draw_rect(Rect2(xd, y, 1, 1), cor.call(OURO[2])); ci.draw_rect(Rect2(xd + 2, y, 1, 1), cor.call(OURO[2]))
		var xb := x0 + roundf(lw * 0.34) + (yy & 1)
		ci.draw_rect(Rect2(xb, y, 1, 1), cor.call(OURO[4]))
	# topo arredondado
	ci.draw_rect(Rect2(-9, roundf(-89 * esm + oy), 18, 1), T)
	# anéis em relevo (linha escura + linha clara embaixo)
	for faixa in [[-74, 2], [-38, 3], [-15, 2], [-4, 2]]:
		var fy: float = faixa[0]
		var w2 := roundf(_largura_sino(fy))
		var y2 := roundf(fy * esm + oy)
		ci.draw_rect(Rect2(-w2, y2, w2 * 2, faixa[1]), cor.call(OURO[1]))
		ci.draw_rect(Rect2(-w2, y2 + faixa[1], w2 * 2, 1), cor.call(OURO[4]))
	# faixa de runas (claras, brilham em sequência)
	var yr := roundf(-62 * esm + oy)
	for i in 5:
		var on := (i + int(t * 6.0)) % 5 == 0
		FxEsp.runa(ci, -15 + i * 7, yr, i + 2, Color(AZUL[4] if on else Color8(244, 238, 222), A))
		if on: ci.draw_rect(Rect2(-16 + i * 7, yr - 1, 5, 7), Color(AZUL[3], A * 0.35))
	# boca: borda escura embaixo
	var yb := roundf(oy)
	ci.draw_rect(Rect2(-35, yb - 1, 70, 2), T)
	ci.draw_rect(Rect2(-32, yb - 2, 64, 1), cor.call(OURO[2]))
	# coroa (alça em laço)
	var yc := roundf(-89 * esm + oy)
	ci.draw_rect(Rect2(-6, yc - 8, 12, 8), T)
	ci.draw_rect(Rect2(-5, yc - 7, 10, 7), cor.call(OURO[3]))
	ci.draw_rect(Rect2(-2, yc - 5, 4, 3), T)
	ci.draw_rect(Rect2(-5, yc - 7, 3, 1), cor.call(OURO[4]))
	for xx in range(-9, 10, 2):   # halo no ombro e na alça
		ci.draw_rect(Rect2(xx + ((int(t * 14.0)) & 1), yc - 10, 1, 1), Color(AZUL[4], A * brilho_az))
		ci.draw_rect(Rect2(xx, yc - 2, 1, 1), Color(AZUL[3], A * brilho_az * 0.8))
	for xx in range(-36, 37, 3):  # brilho rente à boca
		ci.draw_rect(Rect2(xx, yb + 1, 1, 1), Color(AZUL[3], A * brilho_az * 0.8))
	# impacto: duas estrelas brancas e azuis na boca e lascas (0,25 s), anel azul no chão
	if ti >= 0.0 and ti < 0.3 and not p.has("sobe"):
		var k := ti / 0.3
		for lado in [-1, 1]:
			var c := Vector2(lado * 36, -2)
			var tam := int(10.0 - k * 7.0)
			FxEsp.brilho(ci, c, tam, Color(AZUL[3], 1.0 - k), Color.WHITE)
			ci.draw_rect(Rect2(c.x - 1, c.y - 1, 3, 3), Color(1, 1, 1, 1.0 - k))
			for j in 4:
				var vx: float = lado * (14.0 + 18.0 * FxEsp.h(j + 11))
				var vy := -40.0 - 50.0 * FxEsp.h(j + 23)
				var q := c + Vector2(vx * ti * 2.0, vy * ti + 160.0 * ti * ti)
				ci.draw_rect(Rect2(roundf(q.x), roundf(q.y), 2, 2), FxEsp.T)
				ci.draw_rect(Rect2(roundf(q.x), roundf(q.y), 1, 1), OURO[2] if j % 2 else Color8(132, 121, 125))
		FxEsp.anel_tracejado(ci, Vector2(0, 0), 36.0 + k * 20.0, 4.0 + k * 2.0, 20, Color(AZUL[3], 1.0 - k))

## ondas de choque rente ao chão para os dois lados: frente ciana com contorno, rastro tracejado e lascas de pedra
static func desenhar_onda(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var R := float(p.get("raio", 30.0))
	var mx := float(p.get("max", 86.0))
	var tt := float(p.get("t", 0.0))
	var esf := clampf((tt - 0.26) / 0.34, 0.0, 1.0)   # depois de acertar, só esfria
	var A := 1.0 - esf
	var f := clampf(R / mx, 0.0, 1.0)
	for lado in [-1, 1]:
		# rastro tracejado no chão (do sino até a frente)
		var x := 36.0
		while x < R:
			if int(x / 4.0) % 2 == 0:
				ci.draw_rect(Rect2(roundf(lado * x) - (1 if lado < 0 else 0), 0, 2, 1), Color(AZUL[3], A * 0.8))
			x += 2.0
		if esf >= 1.0: continue
		# frente da onda: dois arcos (crescentes) que correm rente ao chão, o da frente mais alto e claro
		for j in 2:
			var fx: float = lado * (R - j * 12.0)
			if absf(fx) < 36.0: continue
			var hh := (20.0 - j * 8.0) * (1.0 - f * 0.35) * A
			for i in 11:
				var xx: float = fx - lado * i * 2.0
				var yy := -hh * sin(float(i) / 10.0 * PI)
				ci.draw_rect(Rect2(roundf(xx) - 1, roundf(yy) - 1, 4, 4), Color(FxEsp.T, A))
			for i in 11:
				var xx: float = fx - lado * i * 2.0
				var yy := -hh * sin(float(i) / 10.0 * PI)
				ci.draw_rect(Rect2(roundf(xx), roundf(yy), 2, 2), Color(AZUL[4] if j == 0 else AZUL[3], A))
				if j == 0 and i > 2 and i < 8: ci.draw_rect(Rect2(roundf(xx), roundf(yy) + 2, 2, 2), Color(AZUL[2], A * 0.7))
		# lascas do chão (triangulinhos de pedra) jogadas pela frente da onda
		for i in 4:
			var xx: float = lado * (R - 16.0 - i * 6.0)
			if absf(xx) < 34.0: continue
			var yy := -3.0 - FxEsp.h(i + int(R / 6.0) * 5) * 12.0 * (1.0 - f * 0.5)
			var q := Vector2(roundf(xx), roundf(yy))
			FxEsp.poli(ci, PackedVector2Array([q + Vector2(-2, 1), q + Vector2(2, 1), q + Vector2(0, -2)]),
				Color8(132, 121, 125, int(255 * A)), Color(FxEsp.T, A))
