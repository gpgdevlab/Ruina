extends RefCounted
class_name EspPorteiro
## O PORTEIRO CELESTE, guardião dos três arcos (chefe). Dois ficam na arena; o terceiro é o rosto dele.
##   A Outra Porta (porteiro_chave): ↓ ↘ → + soco. Enfia a chave num arco pequeno e dá a volta; a ponta sai por outro arco ao lado do rival
##     (fraco: na frente; forte: nas costas). O arco abre antes e não se mexe mais: sair do lugar basta.
##   Ida e Volta (porteiro_arcos): ↓ ↙ ← + soco. Dois arcos de pé, um na frente dele e outro atrás do rival. Quem anda para dentro de um sai no outro;
##     tiro do rival entra num e sai no outro contra ele; golpe do rival também, e quebra os dois. Pular passa por cima. Bater no Porteiro desfaz tudo.

const OURO := [Color8(116, 66, 40), Color8(184, 118, 46), Color8(236, 180, 76), Color8(255, 236, 156)]
const MARFIM := [Color8(150, 128, 128), Color8(236, 222, 196), Color8(255, 250, 232)]
const CEU := [Color8(22, 30, 86), Color8(46, 96, 190), Color8(104, 190, 250), Color8(190, 238, 255)]
const ALTO := 112          # px do arco grande
const LARGO := 21          # meia largura

static func cor(l: Lutador) -> Color: return Skins.cor(l, CEU[2])

# ================================================================ o arco (textura feita uma vez por tamanho)
static var _feitos := {}
## três arcos, um dentro do outro (ouro, marfim, ouro claro), e o céu lá dentro. w = meia largura; a base fica em y = 0
static func textura(w: int, h: int) -> ImageTexture:
	var ch := Vector2i(w, h)
	if _feitos.has(ch): return _feitos[ch]
	var im := Image.create(w * 2 + 8, h + 1, false, Image.FORMAT_RGBA8); var g := maxi(1, roundi(w / 7.0)); var pe := maxi(2, roundi(h * 0.05))
	for y in h + 1:
		for x in w * 2 + 8:
			var c := Color(0, 0, 0, 0)
			for lado in 2:      # primeiro a espessura da pedra, um pouco para o lado; depois a face
				var X := x - w - 0.5 - (4.0 if lado == 0 else 1.0); var d := _fora(X, y, w, h)
				if d > 0.0: continue
				var f := -d
				if lado == 0: c = OURO[0] if f < 1.0 or int(y / 6.0) % 3 == 0 else MARFIM[0]; continue
				if f < 1.0: c = OURO[0]
				elif f < 1.0 + g: c = OURO[2] if X < 0.0 else OURO[1]
				elif f < 1.0 + 2 * g: c = MARFIM[2] if X < 0.0 else MARFIM[1]
				elif f < 2.0 + 2 * g: c = OURO[0]
				elif f < 2.0 + 3 * g: c = OURO[3] if X < 0.0 else OURO[2]
				else:
					var k := float(y) / h + (0.05 if (x + y) % 2 else -0.05) + 0.05 * sin(x * 0.7); c = CEU[0] if k < 0.3 else (CEU[1] if k < 0.56 else (CEU[2] if k < 0.84 else CEU[3]))
				if f < 2.0 + 3 * g and (absi(y - w) < 1 or y > h - pe): c = OURO[3] if y <= h - pe or (h - y) % 3 == 0 else OURO[1]      # capitel e base
			im.set_pixel(x, y, c)
	_feitos[ch] = ImageTexture.create_from_image(im); return _feitos[ch]
## distância até a borda (negativa = dentro)
static func _fora(x: float, y: float, w: int, h: int) -> float:
	if y > h: return 1.0
	return (Vector2(x, y - w).length() - w) if y < w else absf(x) - w

## k: 0 fechado, 1 aberto (sobe do chão ou da base); t: relógio das estrelas
static func arco(ci: CanvasItem, p: Vector2, w: int, h: int, k: float, t: float, c: Color, brilha := 0.0) -> void:
	if k <= 0.0: return
	var tx := textura(w, h); var n := roundi((h + 1) * minf(k, 1.0)); var o := Vector2(p.x - w - 1.0, p.y - n).round()
	ci.draw_texture_rect_region(tx, Rect2(o, Vector2(w * 2 + 8, n)), Rect2(0, 0, w * 2 + 8, n))
	var m := w - 2 - 3 * maxi(1, roundi(w / 7.0))
	for i in int(h / 9.0):          # estrelas que sobem lá dentro
		var y := fmod(FxEsp.h(i) * h + t * (9.0 + 14.0 * FxEsp.h(i + 7)), h - w * 0.6); var x := (FxEsp.h(i + 20) * 2.0 - 1.0) * (m - 2)
		if y < n - w * 0.6 - 2: FxEsp.r(ci, p.x + x, p.y - y - 2.0, 1, 2 if i % 3 == 0 else 1, Color.WHITE if (i + int(t * 6.0)) % 3 else c)
	if brilha > 0.0:
		for y in range(3, int(n - w * 0.5), 2): FxEsp.r(ci, p.x - m, p.y - y, m * 2, 1, Color(1, 1, 1, brilha))
	if k < 1.0:
		for i in 6: FxEsp.r(ci, p.x + (FxEsp.h(i + int(t * 20.0)) - 0.5) * w * 3.0, p.y - 1.0 - 9.0 * FxEsp.h(i + 3), 2, 2, MARFIM[1])

## o arco que se parte: lascas de mármore e ouro caindo
static func cacos(ci: CanvasItem, p: Vector2, w: int, h: int, k: float, t: float) -> void:
	for i in 30:
		var a := FxEsp.h(i) * (h * 2.0 + w * 2.0); var o := Vector2(-w, -a) if a < h else (Vector2(w, -(a - h)) if a < h * 2.0 else Vector2(a - h * 2.0 - w, -h + 4.0))
		var v := Vector2((FxEsp.h(i + 40) - 0.5) * 120.0, -70.0 * FxEsp.h(i + 60)); var q := p + o + v * t + Vector2(0, 330.0 * t * t)
		if q.y > p.y or (k > 0.6 and (i + int(t * 40.0)) % 2): continue
		var s := 2.0 + 3.0 * FxEsp.h(i + 80) * (1.0 - k); FxEsp.poli(ci, PackedVector2Array([q + Vector2(-s, 0).rotated(t * 7.0 + i), q + Vector2(0, -s).rotated(t * 7.0 + i), q + Vector2(s, s * 0.5).rotated(t * 7.0 + i)]), [MARFIM[1], OURO[2], MARFIM[2], OURO[1]][i % 4])

## a ponta da chave, saindo n px para a direita; gira = -1..1 (dentes para cima .. para baixo)
static func chave(ci: CanvasItem, p: Vector2, dir: int, n: float, gira: float) -> void:
	if n < 2.0: return
	var x0 := p.x if dir > 0 else p.x - n
	FxEsp.r(ci, x0, p.y - 2.0, n, 5, OURO[0]); FxEsp.r(ci, x0, p.y - 1.0, n, 3, OURO[2]); FxEsp.r(ci, x0, p.y - 1.0, n, 1, OURO[3])
	for i in 3:
		var a := n - 5.0 - i * 6.0
		if a < 2.0: continue
		var al := (11.0 if i != 1 else 7.0) * gira; var X := p.x + dir * a - 2.0; FxEsp.r(ci, X - 1.0, p.y + minf(0.0, al - 1.0), 6, absf(al) + 1.0, OURO[0]); FxEsp.r(ci, X, p.y + minf(0.0, al), 4, absf(al), OURO[2] if gira < 0.0 else OURO[1])
	FxEsp.r(ci, p.x + dir * n - (0.0 if dir > 0 else 3.0), p.y - 3.0, 3, 7, OURO[3])

# ================================================================ A Outra Porta: o arco de saída
class Saida extends Projetil:
	const FURA := 0.13
	const VOLTA := 0.34
	const Y := -78.0
	var pegou := false
	var c: Color
	var t0 := 0.0
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspPorteiro.cor(dono_ as Lutador); fase = "espera"; z_index = 15
	func ativo() -> bool: return vivo and fase == "fura" and not pegou and _round_valendo()
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return fase in ["espera", "fura"]
	func origem_x(_alvo: Node2D) -> float: return position.x
	func apos_acerto(_alvo: Node2D) -> void: pegou = true
	func explodir(_fx := true) -> void:
		if fase != "fecha": fase = "fecha"; t_fase = 0.0; pegou = true
	func fura() -> void:
		if fase != "espera": return
		fase = "fura"; t_fase = 0.0; Som.esp(dono, "porteiro_chave_fura", 0.0, 0.03, position.x)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		t_fase += dt; t0 += dt
		if fase == "espera" and (not _round_valendo() or _dono_golpeado() or t_fase > 1.6): explodir()      # bateram nele antes: a porta fecha
		elif fase == "fura" and t_fase >= FURA: fase = "volta"; t_fase = 0.0
		elif fase == "volta" and t_fase >= VOLTA: fase = "fecha"; t_fase = 0.0
		elif fase == "fecha" and t_fase >= 0.2: vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var p := Vector2(0, Y + 22.0); var k := minf(1.0, t0 / 0.2) if fase != "fecha" else 1.0 - t_fase / 0.2; EspPorteiro.arco(self, p, 13, 44, k, t0, c, 0.5 if fase == "fura" else 0.0)
		if fase == "espera":      # o aviso: a fresta de luz vira para onde a chave vai sair
			for i in 3: var a := fmod(t0 * 2.4 + i * 0.33, 1.0); FxEsp.r(self, dir * (14.0 + 26.0 * a), Y - 1.0, 5.0 * (1.0 - a) + 1.0, 2, EspPorteiro.OURO[3] if a < 0.5 else EspPorteiro.OURO[2])
		elif fase == "fura": EspPorteiro.chave(self, Vector2(dir * 2.0, Y), dir, 46.0 * minf(1.0, t_fase / 0.05), -1.0)
		elif fase == "volta": var q := t_fase / VOLTA; EspPorteiro.chave(self, Vector2(dir * 2.0, Y), dir, 46.0 * (1.0 if q < 0.6 else (1.0 - q) / 0.4), clampf(-1.0 + q * 4.0, -1.0, 1.0))

# ================================================================ Ida e Volta: os dois arcos
class Arcos extends Projetil:
	const SOBE := 0.24
	var xs := [0.0, 0.0]       # [perto dele, atrás do rival]
	var brilha := [0.0, 0.0]
	var t0 := 0.0
	var c: Color
	var ant := {}              # nó -> x do quadro anterior
	var passou := {}           # lutador -> até quando não passa de novo
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspPorteiro.cor(dono_ as Lutador); fase = "sobe"; z_index = 3; xs = esp["_xs"]
	func ativo() -> bool: return false
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return false
	func explodir(_fx := true) -> void: _quebra(false)
	func _quebra(som := true) -> void:
		if fase == "cai": return
		fase = "cai"; t_fase = 0.0
		if som: Som.esp(dono, "porteiro_arcos_quebra", 0.0, 0.03, position.x)
	func aberto() -> bool: return vivo and fase == "aberto"
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		t0 += dt; t_fase += dt; tempo = 0.0
		for i in 2: brilha[i] = maxf(0.0, brilha[i] - dt * 3.0)
		match fase:
			"sobe":
				if _dono_golpeado(): _quebra()
				elif t_fase >= SOBE: fase = "aberto"; t_fase = 0.0; ant = {}
			"aberto":
				if not _round_valendo() or t_fase >= float(esp["dura"]): _quebra(false)
				elif _dono_golpeado(): _quebra()
				else: _tiros(); _gente()
			"cai":
				if t_fase >= 0.5: vivo = false; queue_free(); return
		queue_redraw()
	## por qual arco passou quem estava em x0 e está em x1 (-1: nenhum)
	func _cruzou(x0_: float, x1: float) -> int:
		for i in 2:
			if (x0_ - xs[i]) * (x1 - xs[i]) <= 0.0 and x0_ != x1 and x0_ != xs[i]: return i
		return -1
	func _tiros() -> void:
		var m = (dono as Lutador).main_ref
		if m == null: return
		for pr in m.projeteis.duplicate():
			if not is_instance_valid(pr) or not pr.vivo or pr.dono == dono or not pr.voador() or not (pr.ativo() or pr.pode_anular()): continue
			var rt: Rect2 = pr.retangulo(); var x := rt.end.x if pr.dir > 0 else rt.position.x; var i := _cruzou(float(ant.get(pr, x - pr.dir * 0.5)), x); ant[pr] = x      # a ponta do tiro, que chega antes do meio
			if i < 0 or pr.position.y < -EspPorteiro.ALTO: continue
			var g: Dictionary = pr.golpe; pr.explodir(false); _devolve(i, float(g.get("dano", 80.0)) * float(esp["volta_tiro"]), clampf(pr.position.y, -84.0, -30.0))
	## Lutador._checar_acerto pergunta antes de acertar o Porteiro: o golpe atravessa um arco? Então sai no outro, e os dois quebram
	func desvia(o: Lutador) -> bool:
		if not aberto(): return false
		var p: Vector2 = o._segmento_golpe()[1]; var i := _cruzou(o.position.x, p.x)
		if i < 0 or p.y < -EspPorteiro.ALTO: return false
		o.ja_acertou = true; _devolve(i, float(o.golpe["dano"]) * float(esp["volta_golpe"]), clampf(p.y, -84.0, -24.0)); _quebra(); return true
	## o que entrou no arco i sai do outro, na direção do rival
	func _devolve(i: int, dano: float, y: float) -> void:
		var l := dono as Lutador; var j := 1 - i; brilha[i] = 0.8; brilha[j] = 0.8
		if l.main_ref == null or l.oponente == null: return
		var e := {"tipo": "porteiro_volta", "classe": Volta, "slot": "", "dano": dano, "vel": esp["volta_vel"], "alcance": esp["volta_vai"], "altura": "medio", "caixa": [-14, -11, 28, 22]}
		for k in ["atordoa", "defesa", "empurra", "chip", "hitstop"]: e[k] = esp[k]
		e["cor"] = Skins.cor(l.oponente, c); l.main_ref.criar_objeto.call_deferred(l, e, Vector2(xs[j], y), 1 if l.oponente.position.x >= xs[j] else -1)
	## quem anda (ou arranca) para dentro de um sai no outro, seguindo para o mesmo lado. No ar, passa por cima
	func _gente() -> void:
		var l := dono as Lutador
		for q in [l, l.oponente]:
			if q == null or not is_instance_valid(q): continue
			var x: float = q.position.x; var i := _cruzou(float(ant.get(q, x)), x); var d := signf(x - float(ant.get(q, x))); ant[q] = x
			if i < 0 or q.oculto or q.position.y < -8.0: continue
			if q != l and q.estado == "especial": _quebra(); return           # investida: arrebenta e segue
			if not q.estado in ["andando", "arranque"] or t0 < float(passou.get(q, 0.0)): continue
			brilha = [0.8, 0.8]; q.position.x = clampf(xs[1 - i] + d * 9.0, -q.limite_x, q.limite_x); passou[q] = t0 + 0.45; ant[q] = q.position.x; q._virar_pro_oponente(); q.flash = 0.6
			Som.esp(l, "porteiro_arcos_passa", 0.0, 0.05, q.position.x)
	func _draw() -> void:
		for i in 2:
			var p := Vector2(xs[i] - position.x, 0.0)
			if fase == "cai": EspPorteiro.cacos(self, p, EspPorteiro.LARGO, EspPorteiro.ALTO, t_fase / 0.5, t_fase); continue
			var acaba := fase == "aberto" and t_fase > float(esp["dura"]) - 0.7 and int(t_fase * 16.0) % 2 == 0      # avisa que vai fechar
			EspPorteiro.arco(self, p, EspPorteiro.LARGO, EspPorteiro.ALTO, t_fase / SOBE if fase == "sobe" else 1.0, t0 + i * 3.0, c, maxf(brilha[i], 0.25 if acaba else 0.0))

## o que saiu do outro lado: a luz do golpe do rival, na cor dele, com borda de ouro
class Volta extends Projetil:
	var c: Color
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void: super.iniciar(dono_, esp_, dir_); c = esp["cor"]
	func voador() -> bool: return true
	func explodir(fx := true) -> void:
		if not vivo: return
		if fx: FxEsp.tocar(get_parent(), "porteiro_estala", position, dir, 0.3, {"cor": c})
		vivo = false; queue_free()
	func apos_acerto(_alvo: Node2D) -> void: explodir()
	func _process(_dt: float) -> void: queue_redraw()
	func _draw() -> void:
		for i in 7:      # cauda
			var x := -dir * (8.0 + i * 5.0); var a := 7.0 - i; FxEsp.r(self, x - 3.0, -a * 0.5 + sin(tempo * 30.0 + i) * 1.6, 6, a, c if i % 2 else EspPorteiro.OURO[2 if i < 4 else 1])
		FxEsp.poli(self, PackedVector2Array([Vector2(dir * 15.0, 0), Vector2(dir * 3.0, -8), Vector2(-dir * 8.0, -5), Vector2(-dir * 4.0, 0), Vector2(-dir * 8.0, 5), Vector2(dir * 3.0, 8)]), c, EspPorteiro.OURO[3])
		FxEsp.poli(self, PackedVector2Array([Vector2(dir * 10.0, 0), Vector2(dir * 2.0, -4), Vector2(-dir * 3.0, 0), Vector2(dir * 2.0, 4)]), Color.WHITE)

# ================================================================ entrada
static func preparar(_l: Lutador) -> void: pass

static func iniciar(l: Lutador, _vel: float) -> void:
	l.ef["fase"] = "abre"
	if l.esp["tipo"] == "porteiro_arcos": Especiais._anim(l, "porteiro_arcos", 1.2); return
	if l.ia: l.forca_esp = "fraco" if randf() < 0.45 else "forte"
	Especiais._anim(l, "special", 0.95 if l.forca_esp == "fraco" else 0.82)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.main_ref == null: return 1 if Especiais._anim_acabou(l) else 0
	if l.esp["tipo"] == "porteiro_arcos":
		if ef["fase"] == "abre" and q >= 8.0: ef["fase"] = "foi"; l.lancado = true; _ergue(l)
	elif ef["fase"] == "abre" and q >= 1.0: ef["fase"] = "mira"; _porta(l)
	elif ef["fase"] == "mira" and q >= 6.0:
		ef["fase"] = "foi"; l.lancado = true
		if is_instance_valid(ef.get("saida")): ef["saida"].fura()
	return 1 if Especiais._anim_acabou(l) else 0

static func _porta(l: Lutador) -> void:
	var o := l.oponente; var lado := float(Especiais._lado_op(l)); var x := l.position.x + lado * 130.0; var d := int(lado)
	if o:
		d = int(lado) if l.forca_esp == "fraco" else -int(lado); x = o.position.x - d * float(l.esp["longe"])
		if absf(x) > l.limite_x + 6.0: d = -d; x = o.position.x - d * float(l.esp["longe"])      # rival na parede: não cabe nas costas dele
	var e: Dictionary = l.esp.duplicate(); e["classe"] = Saida; l.ef["saida"] = l.main_ref.criar_objeto(l, e, Vector2(x, 0.0), d)
	l.ef["fx"] = [FxEsp.tocar(Especiais._pai(l), "porteiro_entra", l.position + Vector2(l.olhando * 82.0, -72.0), l.olhando, 0.95, {"cor": cor(l)}, 22)]

static func _ergue(l: Lutador) -> void:
	var o := l.oponente; var lado := float(Especiais._lado_op(l)); var lim := l.limite_x - 14.0; var a := l.position.x + lado * float(l.esp["perto"]); var b := (o.position.x if o else a + lado * 40.0) + lado * float(l.esp["atras"])
	b = clampf(b, -lim, lim)
	if (b - a) * lado < 74.0: a = b - lado * 74.0      # rival na parede: o par recua junto
	var e: Dictionary = l.esp.duplicate(); e["classe"] = Arcos; e["_xs"] = [roundf(a), roundf(b)]; l.main_ref.criar_objeto(l, e, Vector2((a + b) * 0.5, 0.0)); FxEsp.tocar(Especiais._pai(l), "porteiro_bate", l.position + Vector2(l.olhando * 34.0, 0), l.olhando, 0.36, {"cor": cor(l)})
	if l.main_ref: l.main_ref.tremor = maxf(l.main_ref.tremor, 0.12); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 1)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0

static func limpar(l: Lutador) -> void:
	for f in l.ef.get("fx", []):
		if is_instance_valid(f): f.queue_free()

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", CEU[2])
	match nome:
		"porteiro_entra":      # o arco pequeno na frente dele: a ponta da chave some lá dentro
			arco(ci, Vector2.ZERO, 13, 44, minf(1.0, t / 0.18) if k < 0.85 else (1.0 - k) / 0.15, t, c, 0.5 * maxf(0.0, 1.0 - absf(k - 0.5) * 5.0))
		"porteiro_bate":       # o pé da chave no chão: três ondas, uma por arco
			for i in 3: var a := k * 1.5 - i * 0.22; if a > 0.0 and a < 1.0: FxEsp.anel(ci, Vector2.ZERO, 8.0 + 46.0 * a, 2.0 + 9.0 * a, 24, [OURO[3], MARFIM[1], c][i], 0.0, 1)
		"porteiro_estala":
			for i in 14: var d := Vector2.from_angle(TAU * FxEsp.h(i)); FxEsp.lin(ci, (d * 34.0 * k).round(), (d * (34.0 * k + 8.0 * (1.0 - k))).round(), OURO[3] if i % 3 else c, 1)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado == "nocaute" or reage != "": return 0.0
	if e.get("tipo", "") == "porteiro_arcos":
		if is_instance_valid(eu.armadilha): return 0.0
		return 0.26 if dist > 80.0 else 0.08
	if op.estado in ["caido", "queda", "levantando"]: return 0.12
	return 0.26 if dist > 100.0 else 0.07
