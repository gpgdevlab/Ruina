extends RefCounted
class_name EspTilde
## TILDE, a calígrafa. A tinta que sai do braço dela não volta, e leva junto uma lembrança. Nenhum dos dois especiais machuca na hora.
##   Traço (tilde_traco): ↓ ↘ → + soco. A pincelada fica parada no ar, inofensiva. Um fio claro corre por ela e, quando chega à ponta, ela corta.
##     Fraco: vírgula em pé, perto, seca logo. Forte: um til deitado, longe, demora. Acertar a Tilde antes disso borra o traço.
##   Assinatura (tilde_marca): ↓ ↙ ← + soco. Marca o rival. O desenho da marca muda para o último golpe que ela acertou nele (alto, baixo ou
##     de baixo para cima) e, quando os três riscos secam, a marca dá esse golpe de novo. O desenho avisa como defender. Defendida, não marca.

const TINTA := Color8(18, 18, 50)      # o corpo da pincelada
const MEIO := Color8(46, 48, 112)      # onde a cerda deixou passar
const N := 64

static func cor(l: Lutador) -> Color: return Skins.cor(l, Color(0.60, 0.66, 1.0))
static func marca(l: Lutador) -> Marca:
	var m = l.get_meta("tilde_marca") if l.has_meta("tilde_marca") else null
	return m if is_instance_valid(m) and m.fase in ["pega", "fica"] else null

# ================================================================ a pincelada
static func curva(p: PackedVector2Array, n := N) -> PackedVector2Array:
	var r := PackedVector2Array(); var m := p.size() - 1
	for i in n + 1: var u := float(i) / n * m; var k := mini(int(u), m - 1); r.append(p[k].cubic_interpolate(p[k + 1], p[maxi(k - 1, 0)], p[mini(k + 2, m)], u - k))
	return r
static func normal(c: PackedVector2Array, i: int) -> Vector2: return (c[mini(i + 1, c.size() - 1)] - c[maxi(i - 1, 0)]).orthogonal().normalized()

## Pincel chato e inclinado (NIB): cada cerda é a mesma curva, deslocada ao longo da ponta. Por isso o traço engrossa quando desce, afina
## quando sobe e já começa e acaba em ponta. Do meio para o fim a tinta falta: as cerdas pulam e param uma antes da outra.
## ate 0..1 = quanto já foi pintado; larg = meia largura; seca 0..1 = onde está o fio claro (-1 = sem fio); abre = px entre as duas metades
const NIB := Vector2(0.62, -0.78)
static func traco(ci: CanvasItem, c: PackedVector2Array, larg: float, ate: float, cr: Color, seca := -1.0, abre := 0.0, some := 0.0) -> void:
	var n := c.size() - 1; var m := int(ate * n); var borda := cr.lerp(TINTA, 0.30); var cerdas := maxi(5, int(larg * 1.1)); var lado := 1.0 if c[n].x >= c[0].x else -1.0; var nib := Vector2(NIB.x * lado, NIB.y); var g := maxi(2, ceili(2.0 * larg / cerdas) + 1)
	for contorno in [true, false]:     # contorno claro primeiro: sem ele a tinta some em palco escuro
		for z in cerdas:
			var v := -1.0 + 2.0 * (z + 0.5) / cerdas; var ini := 0.05 * FxEsp.h(z + 11); var fim := 1.0 - 0.34 * FxEsp.h(z * 3 + 1)
			for i in m:
				var u := float(i) / n
				if u > fim or u < ini or (u > 0.40 and FxEsp.h(z * 13 + i / 6 * 5) < (u - 0.40) * 0.85): continue
				if some > 0.0 and FxEsp.h(i / 3 * 7 + z * 5) < some: continue
				var w := larg * minf(1.0, 0.35 + u * 7.0) * (1.0 - 0.45 * u * u); var d := normal(c, i) * signf(v) * abre
				var a := c[i] + nib * v * w + d; var b := c[i + 1] + nib * v * w + d
				if contorno: FxEsp.lin(ci, a, b, borda, g + 2)
				else: FxEsp.lin(ci, a, b, MEIO if z % 4 == 1 and i % 11 < 8 else TINTA, g)
	if seca >= 0.0:                    # o fio que corre pelo meio: é o relógio do golpe
		var k := int(clampf(seca, 0.0, 1.0) * n * 0.96)
		for i in range(0, k): FxEsp.lin(ci, c[i], c[i + 1], cr if i < k - 9 else Color.WHITE, 2)
		var p := c[k]; FxEsp.r(ci, p.x - 2.0, p.y - 2.0, 5.0, 5.0, Color.WHITE); FxEsp.r(ci, p.x - 5.0, p.y, 11.0, 1.0, cr); FxEsp.r(ci, p.x, p.y - 5.0, 1.0, 11.0, cr)

static func pingos(ci: CanvasItem, c: PackedVector2Array, t: float, cr: Color, n := 6) -> void:
	for i in n:
		var u := fmod(t * (0.7 + 0.5 * FxEsp.h(i)) + FxEsp.h(i + 4), 1.0); var p := c[int(FxEsp.h(i * 3 + 2) * (c.size() - 1))]; var y := p.y + 5.0 + 34.0 * u * u
		if y > -1.0: continue
		FxEsp.r(ci, p.x - 1.0, y - 1.0, 3.0, 4.0, cr.lerp(TINTA, 0.35)); FxEsp.r(ci, p.x, y, 1.0, 2.0, TINTA)

# ================================================================ Traço: parado, secando, corta
class Traco extends Projetil:
	var c: PackedVector2Array
	var cr: Color
	var larg := 11.0
	var seca := 1.0
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); golpe["som"] = "tilde_traco"; cr = EspTilde.cor(dono_ as Lutador); z_index = 12; fase = "pinta"; var forte: bool = esp.get("_forca", "forte") != "fraco"
		var p: Array = [[-40, -72], [-22, -92], [2, -84], [26, -40], [48, -26], [82, -62], [112, -80], [134, -64]] if forte else [[-24, -92], [-8, -106], [16, -94], [26, -62], [14, -34], [-6, -18]]
		seca = float(esp["seca_forte" if forte else "seca_fraco"]); larg = 13.0 if forte else 14.0; var q := PackedVector2Array()
		for v: Array in p: q.append(Vector2(v[0] * dir, v[1]))
		c = EspTilde.curva(q); var r := Rect2(c[0], Vector2.ZERO)
		for v in c: r = r.expand(v)
		r = r.grow(larg); caixa = r
		if dir < 0: caixa.position.x = -r.end.x      # retangulo() espelha a caixa: aqui ela já está no lugar
	func voador() -> bool: return false
	func pode_anular() -> bool: return false
	func ameaca() -> bool: return fase == "corta" or (fase == "seca" and t_fase > seca - 0.22)
	func ativo() -> bool: return vivo and fase == "corta" and t_fase < 0.10 and _round_valendo()
	func nao_acerta(alvo: Node2D) -> bool:
		for i in range(0, N, 8):
			if (alvo as Lutador).contato_seg(position + c[i], position + c[i + 8], larg * 0.75)["folga"] < 0.0: return false
		return true
	func origem_x(_alvo: Node2D) -> float: return dono.position.x      # quem defende olha para ela, não para a tinta
	func apos_acerto(_alvo: Node2D) -> void: t_fase = maxf(t_fase, 0.10)
	func explodir(_fx := true) -> void:
		if fase in ["pinta", "seca"]: fase = "borra"; t_fase = 0.0; Som.esp(dono, "tilde_traco_borra", 0.0, 0.03, position.x)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		t_fase += dt; tempo += dt; queue_redraw()
		if fase in ["pinta", "seca"] and (not _round_valendo() or _dono_golpeado()): explodir(); return
		match fase:
			"pinta":
				if t_fase >= 0.13: fase = "seca"; t_fase = 0.0
			"seca":
				if t_fase >= seca:
					fase = "corta"; t_fase = 0.0; Som.esp(dono, "tilde_traco_corta", 0.0, 0.03, position.x + c[N / 2].x)
					if dono.main_ref: dono.main_ref.tremor = maxf(dono.main_ref.tremor, 0.10); dono.main_ref.tremor_forca = maxi(dono.main_ref.tremor_forca, 1)
			"corta":
				if t_fase > 0.34: vivo = false; queue_free()
			"borra":
				if t_fase > 0.30: vivo = false; queue_free()
	func _draw() -> void:
		match fase:
			"pinta": EspTilde.traco(self, c, larg, clampf(t_fase / 0.13, 0.05, 1.0), cr)
			"seca":
				var k := t_fase / seca; var treme := 1.0 if k > 0.8 and int(t_fase * 40.0) % 2 == 0 else 0.0
				EspTilde.traco(self, c, larg + treme, 1.0, cr, k); EspTilde.pingos(self, c, t_fase, cr)
			"corta": EspTilde.corte(self, c, larg, t_fase / 0.34, cr)
			"borra":      # a tinta perde a forma e escorre
				var k := t_fase / 0.30; var e := PackedVector2Array()
				for i in c.size(): e.append(c[i] + Vector2(0, 46.0 * k * k * (0.4 + FxEsp.h(i / 6))))
				EspTilde.traco(self, e, larg * (1.0 - 0.6 * k), 1.0, cr, -1.0, 0.0, k)

## o corte: um clarão no comprimento todo, as duas metades se afastam e o fio branco fica um instante no meio
static func corte(ci: CanvasItem, c: PackedVector2Array, larg: float, k: float, cr: Color) -> void:
	var n := c.size() - 1; var claro := cr.lightened(0.55)
	traco(ci, c, larg * (1.0 - 0.75 * k), 1.0, cr, -1.0, 3.0 + 15.0 * sqrt(k), maxf(0.0, k * 1.3 - 0.3))
	if k < 0.62:
		for i in n:
			var u := float(i) / n; var w := sin(PI * clampf(u, 0.02, 0.98)) * larg * (1.15 if k < 0.2 else 0.8 * (1.0 - k / 0.62)); FxEsp.lin(ci, c[i] - normal(c, i) * w * 0.5, c[i] + normal(c, i) * w * 0.5, claro if k < 0.3 else cr, 3)
		for i in n: FxEsp.lin(ci, c[i], c[i + 1], Color.WHITE, 3 if k < 0.3 else 1)
	for i in 18:                       # respingos que saem para os dois lados
		var j := int(FxEsp.h(i) * n); var d := normal(c, j) * (1.0 if i % 2 else -1.0); var p := c[j] + d * (8.0 + (26.0 + 34.0 * FxEsp.h(i + 9)) * sqrt(k)) + Vector2(0, 40.0 * k * k); var s := 3.0 if FxEsp.h(i + 2) > 0.6 and k < 0.6 else 2.0
		if k > 0.6 + 0.4 * FxEsp.h(i + 5): continue
		FxEsp.r(ci, p.x - 1.0, p.y - 1.0, s + 2.0, s + 2.0, cr.lerp(TINTA, 0.35)); FxEsp.r(ci, p.x, p.y, s, s, TINTA)

# ================================================================ Assinatura: a marca no corpo do rival
class Marca extends Node2D:
	var dono: Lutador
	var alvo: Lutador
	var esp: Dictionary
	var cr: Color
	var fase := "pega"
	var t := 0.0
	var forma := "alto"        # alto, baixo ou sobe: que golpe ela aprendeu
	var g := {}                # o golpe que ela vai repetir
	var altura := -62.0        # de onde o golpe pegou
	var mudou := 0.0
	static func pos(d: Lutador, o: Lutador, e: Dictionary) -> void:
		var velha = d.get_meta("tilde_marca") if d.has_meta("tilde_marca") else null
		if is_instance_valid(velha): velha.queue_free()
		var m := Marca.new(); m.dono = d; m.alvo = o; m.esp = e; m.cr = EspTilde.cor(d); m.z_index = 23; d.set_meta("tilde_marca", m); Especiais._pai(d).add_child(m); m.position = o.position; o.acertou.connect(m._aprende)
	## cada golpe dela que entra ensina a marca. O que foi defendido não conta
	func _aprende(at: Lutador, _alvo: Lutador, dano: float, ponto: Vector2, defendeu: bool) -> void:
		if fase != "fica" or at != dono or defendeu or dano <= 0.0: return
		g = {}; altura = clampf(ponto.y - alvo.position.y, -92.0, -10.0); forma = "alto"
		if not at.golpe.is_empty() and at.estado in ["golpe", "pulo"]:
			for k in ["altura", "derruba", "sobe", "lanca", "atordoa", "defesa"]: if at.golpe.has(k): g[k] = at.golpe[k]
			g["dano"] = float(at.golpe["dano"]); forma = "sobe" if at.golpe_nome == "gancho" else ("baixo" if at.golpe.get("altura", "") == "baixo" else "alto")
		else: g["dano"] = 74.0
		mudou = 1.0; Som.esp(dono, "tilde_marca_aprende", 0.0, 0.03, position.x)
	func _physics_process(dt: float) -> void:
		if not is_instance_valid(dono) or not is_instance_valid(alvo): queue_free(); return
		t += dt; mudou = maxf(0.0, mudou - dt * 4.0); position = alvo.position.round(); visible = not alvo.oculto; queue_redraw()
		match fase:
			"pega":
				if t >= 0.16: fase = "fica"; t = 0.0
			"fica":
				if not dono.controle or dono.estado == "nocaute" or alvo.estado == "nocaute": _some(); return
				if t >= float(esp["fica"]): fase = "chama"; t = 0.0; Som.esp(dono, "tilde_marca_seca", 0.0, 0.03, position.x)
			"chama":      # a marca salta do corpo e avisa. Se ele está caído, espera um pouco; se não levanta, ela se perde
				if t >= 0.24 and not alvo.invencivel: _repete()
				elif t >= 1.1: _some()
			"some", "bate":
				if t > 0.3: queue_free()
	func _some() -> void:
		if fase not in ["some", "bate"]: fase = "some"; t = 0.0
	func _repete() -> void:
		fase = "bate"; t = 0.0
		if not dono.controle: return
		var x := {"nome": "especial", "forca": "especial", "projetil": true, "som": "tilde_traco", "hitstop": 0.13, "empurra": 90.0, "chip": 7.0, "atordoa": 0.5, "defesa": 0.3, "altura": "medio", "esp_id": esp.get("esp_id", "tilde_marca")}
		x.merge(g, true); x["dano"] = clampf(float(g.get("dano", 0.0)) * float(esp["repete"]), float(esp["repete_min"]), float(esp["repete_ate"]))
		var ponto := alvo.position + Vector2(0, altura); var lado := 1 if alvo.position.x >= dono.position.x else -1
		Som.esp(dono, "tilde_marca_repete", 0.0, 0.03, position.x); FxEsp.tocar(get_parent(), "tilde_repete", ponto, lado, 0.36, {"cor": cr, "forma": forma})
		alvo.receber(dono, x, ponto, dono.position.x)
		if dono.main_ref: dono.main_ref.tremor = maxf(dono.main_ref.tremor, 0.12); dono.main_ref.tremor_forca = maxi(dono.main_ref.tremor_forca, 1)
	func _draw() -> void:
		if not is_instance_valid(alvo): return
		var p := (alvo.posicao_osso("spine_03") - position).round(); var esc := cr.lightened(0.25)      # no peito, acompanha o corpo até deitado
		match fase:
			"pega": EspTilde.glifo(self, "alto", p, 1.3, esc, [TINTA, TINTA, TINTA], int(t / 0.05) + 1)      # os riscos entram um por um
			"fica":
				var k := t / float(esp["fica"]); var m := []
				for i in 3:                # secam um por um: os que ainda estão escuros são o tempo que resta
					var seco := k > (i + 1) / 3.0; var indo := k > (i + 0.7) / 3.0 and int(t * 16.0) % 2 == 0
					m.append(Color.WHITE if mudou > 0.4 else (cr if seco or indo else TINTA))
				EspTilde.glifo(self, forma, p, 1.0 + 0.6 * mudou, esc, m)
			"chama":
				var k := clampf(t / 0.24, 0.0, 1.0); var c := Color.WHITE if int(t * 30.0) % 2 == 0 else cr
				EspTilde.glifo(self, forma, p + Vector2(0, -10.0 * k), 1.0 + 0.9 * k, TINTA, [c, c, c])
			"some": EspTilde.glifo(self, forma, p + Vector2(0, 60.0 * t * t * 3.0), 1.0 - t * 2.5, esc, [TINTA, TINTA, TINTA])

## a assinatura dela: um til e dois riscos. alto: til deitado; baixo: dois pingos caindo sobre o til; sobe: o til vira seta para cima
const GLIFO := {"alto": [[[-12, -1], [-5, -7], [4, 0], [12, -6]], [[-6, 8], [1, 6], [8, 9]], [[-3, -15], [3, -13]]],
	"baixo": [[[-13, 9], [-5, 4], [4, 11], [13, 6]], [[-4, -13], [-3, -7], [-6, -2]], [[6, -11], [7, -5], [4, 0]]],
	"sobe": [[[-10, 10], [0, 9], [5, 1], [4, -12]], [[-4, -7], [4, -14], [11, -6]], [[-11, 0], [-6, -3]]]}
static func glifo(ci: CanvasItem, forma: String, p: Vector2, s: float, borda: Color, miolo: Array, quantos := 3) -> void:
	if s <= 0.05: return
	for contorno in [true, false]:
		for i in mini(quantos, 3):
			var v := PackedVector2Array()
			for a: Array in GLIFO[forma][i]: v.append(p + Vector2(a[0], a[1]) * s)
			var c := curva(v, 8)
			for z in 2:                # a mesma ponta chata do traço, em miniatura
				for j in 8: FxEsp.lin(ci, c[j] + NIB * (z * 3.0 - 1.5) * s, c[j + 1] + NIB * (z * 3.0 - 1.5) * s, borda if contorno else miolo[i], 5 if contorno else 3)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 120.0
	if l.esp["tipo"] == "tilde_traco":
		if l.ia: l.forca_esp = "fraco" if d < 104.0 else "forte"
		l.ef["fase"] = "pinta"; Especiais._anim(l, "special", vel); return
	l.ef["fase"] = "marca"; Especiais._anim(l, "tilde_marca", vel)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var q: float = l.boneco.t * l.boneco.fps
	match l.ef["fase"]:
		"pinta":
			if q >= 5.0 and not l.lancado:
				l.lancado = true
				if l.main_ref: var e: Dictionary = l.esp.duplicate(); e["classe"] = Traco; l.main_ref.criar_objeto(l, e, Vector2(l.position.x + l.olhando * (58.0 if l.forca_esp == "fraco" else 78.0), 0.0))
				FxEsp.tocar(Especiais._pai(l), "tilde_sai", l.posicao_osso("hand_r"), l.olhando, 0.22, {"cor": cor(l)})
		"marca":
			if q < 4.0: Especiais.avanca(l, dt, 4.0 / l.boneco.fps / maxf(l.boneco.vel, 0.1))
			elif q < 6.5 and not l.ja_acertou:
				var g := Especiais._g(l); g["som"] = "tilde_marca"
				if Especiais._bater(l, g, ["hand_r"], 15.0): l.ef["olha"] = 0
			if l.ef.has("olha"):      # o acerto pode entrar no quadro seguinte: só marca depois de saber se ele defendeu
				l.ef["olha"] += 1
				if l.ef["olha"] == 3:
					if l.oponente and l.oponente.estado not in ["defendendo", "nocaute"]: Marca.pos(l, l.oponente, l.esp); l.espera_uso[l.esp_i] = float(l.esp["espera_volta"])
					l.ef.erase("olha")
	return 1 if Especiais._anim_acabou(l) else 0

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0
static func limpar(l: Lutador) -> void: l.boneco.t_max = -1.0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", Color(0.60, 0.66, 1.0))
	match nome:
		"tilde_sai":      # a tinta que descola do braço
			for i in 10: var a := -0.9 + 1.8 * FxEsp.h(i); var o := Vector2(cos(a), sin(a)) * (6.0 + 34.0 * FxEsp.h(i + 3)) * sqrt(k); var s := 3.0 if i % 3 == 0 and k < 0.5 else 2.0; FxEsp.r(ci, o.x - 1.0, o.y - 1.0, s + 2.0, s + 2.0, c.lerp(TINTA, 0.35)); FxEsp.r(ci, o.x, o.y, s, s, TINTA)
		"tilde_repete":   # a marca dá o golpe: uma pincelada do tamanho do corpo, no rumo do golpe que aprendeu
			var q: PackedVector2Array = {"alto": PackedVector2Array([Vector2(-52, 10), Vector2(-20, -10), Vector2(12, 4), Vector2(50, -12)]), "baixo": PackedVector2Array([Vector2(-50, -14), Vector2(-20, 8), Vector2(14, 6), Vector2(54, -4)]),
				"sobe": PackedVector2Array([Vector2(-24, 46), Vector2(10, 26), Vector2(14, -14), Vector2(-4, -58)])}[p.get("forma", "alto")]
			corte(ci, curva(q, 40), 12.0, k, c)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	var caido: bool = op.estado in ["caido", "levantando", "rolando", "queda"]
	if reage != "" or op.estado == "nocaute": return 0.0
	if e.get("tipo", "") == "tilde_marca": return 0.0 if caido or marca(eu) != null or dist > 92.0 else (0.15 if op.estado == "defendendo" else 0.75)
	if is_instance_valid(eu.armadilha): return 0.0
	return 0.7 if caido and dist < 190.0 else (0.45 if dist > 70.0 and dist < 210.0 else 0.0)
