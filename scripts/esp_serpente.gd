extends RefCounted
class_name EspSerpente
## A SERPENTE DO SAL (chefe): o que sobrou do mar de Ossara, e ainda age como onda.
##   Costura do Mar (serpente_costura): ↓ ↘ → + soco. Mergulha no sal e atravessa em arcos, a cabeça entrando no buraco de onde o próximo arco sai.
##     Fraco: um arco e volta na frente do rival. Forte: tantos arcos quantos precisar para sair do outro lado dele.
##   Onda de Pedra (serpente_onda): ↓ ↙ ← + soco. Joga o peito no chão; a onda anda, quebra e vira pedra. A pedra segura um tiro e desfaz quando alguém encosta.

const SAL := [Color8(84, 70, 100), Color8(176, 158, 166), Color8(228, 218, 212), Color8(254, 250, 240)]
const FUNDO := [Color8(12, 26, 44), Color8(24, 50, 70), Color8(40, 84, 102), Color8(66, 126, 136), Color8(120, 178, 176)]
const AGUA := [Color8(60, 190, 214), Color8(140, 240, 244), Color8(226, 255, 252)]
const BRONZE := Color8(188, 124, 66)
const FURO := 63.0           # px do nó até o buraco em que ela mergulha (serpente_poses.py)
const PASSO := 88.0          # de um arco ao outro: o buraco de entrada de um é o de saída do seguinte
const BOCA := [-45.0, 42.0]  # os dois buracos de um arco, a partir do meio dele
const RITMO := 1.35
const TROCA := 5.6           # quadros até a cabeça entrar no chão: é quando o arco seguinte começa

static func cor(l: Lutador) -> Color: return Skins.cor(l, AGUA[1])

# ================================================================ um arco do corpo para fora do chão
class Arco extends Node2D:
	const OSSOS := ["arma", "head", "neck_01", "spine_03", "spine_01", "pelvis", "thigh_r", "calf_r", "foot_r", "thigh_l", "calf_l"]
	var l: Lutador
	var b: Sprites.Boneco
	static func de(l_: Lutador, x: float, dir: int) -> Arco:
		var a := Arco.new(); a.l = l_; a.add_to_group("arco_da_serpente"); a.position = Vector2(roundf(x), 0.0); a.z_index = l_.z_index
		a.b = Sprites.Boneco.new(Personagens.folha(l_.personagem)["caminho"]); a.b.sprite.modulate = l_.boneco.sprite.modulate; a.b.olhando = dir; a.add_child(a.b); LuzPropria.vestir(a.b, l_.dados)
		Especiais._pai(l_).add_child(a); a.b.tocar("serpente_arco", EspSerpente.RITMO, true); return a
	func _physics_process(dt: float) -> void:
		if not is_instance_valid(l): queue_free(); return
		if l.congelado > 0.0: return
		b.avancar(dt)
		if not b.tocando(): queue_free(); return
		if l.estado != "especial" or l.ja_acertou or not l.controle: return
		var c := []
		for o in OSSOS:
			var p := b.osso_global(o)
			if p.y < -6.0: c.append([p, 13.0])
		if c.is_empty(): return
		l._acertar_com(Especiais._g(l), c)

# ================================================================ a onda
class Onda extends Projetil:
	const QUEBRA := 0.16
	const DESFAZ := 0.45
	var c: Color
	var alto := 14.0
	var pegou := false
	var t0 := 0.0
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspSerpente.cor(dono_ as Lutador); fase = "anda"; z_index = 9
		var fraco: bool = esp.get("_forca", "forte") == "fraco"; vel = float(esp["vel_fraco" if fraco else "vel_forte"]); alcance = float(esp["alcance_fraco" if fraco else "alcance_forte"]); caixa = Rect2()
	func ativo() -> bool: return vivo and fase in ["anda", "quebra"] and not pegou and t0 > 0.05 and _round_valendo()
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return fase in ["anda", "quebra"]
	func e_barreira() -> bool: return fase == "pedra"
	func origem_x(alvo: Node2D) -> float: return alvo.position.x - dir * 20.0
	func apos_acerto(_alvo: Node2D) -> void:
		pegou = true
		if fase == "anda": _muda("quebra")
	func absorver(pr: Projetil) -> void:
		pr.explodir(); _desfaz()
	func explodir(_fx := true) -> void: _desfaz()
	func _muda(f: String) -> void: fase = f; t_fase = 0.0
	func _desfaz() -> void:
		if fase == "desfaz": return
		if fase == "pedra": Som.esp(dono, "serpente_onda_quebra", 0.0, 0.04, position.x)
		_muda("desfaz")
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		t_fase += dt; t0 += dt; tempo = 0.0
		var l := dono as Lutador
		match fase:
			"anda":
				var k := clampf(absf(position.x - x0) / alcance, 0.0, 1.0); alto = lerpf(26.0, 60.0, sqrt(clampf(k * 1.5 + 0.1, 0.0, 1.0))); position.x += dir * vel * dt * (1.0 - 0.45 * k)
				caixa = Rect2(-15.0, -alto * 0.86, 18.0 + alto * 0.42, alto * 0.86)
				if not _round_valendo(): _desfaz()
				elif k >= 1.0 or absf(position.x) > l.limite_x + 6.0: _muda("quebra")
			"quebra":
				alto = move_toward(alto, 60.0, 120.0 * dt); caixa = Rect2(-13.0, -alto * 0.8, 20.0 + alto * 0.5, alto * 0.8)
				if t_fase >= QUEBRA: _muda("pedra"); caixa = Rect2(-16.0, -alto, 34.0, alto); Som.esp(dono, "serpente_onda_pedra", 0.0, 0.03, position.x)
			"pedra":
				if t_fase >= float(esp["pedra"]) or not _round_valendo(): _desfaz()
				elif t_fase > 0.3:
					for q in [l, l.oponente]:
						if q and is_instance_valid(q) and not q.oculto and q.position.y > -alto * 0.7 and absf(q.position.x - position.x) < 24.0 and q.estado != "caido": _desfaz(); break
			"desfaz":
				if t_fase >= DESFAZ: vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
		if fase == "desfaz": EspSerpente.cacos(self, alto, t_fase, t_fase / DESFAZ); return
		var pedra := 0.0 if fase != "pedra" else clampf(t_fase / 0.22, 0.0, 1.0); var enrola := 0.35 + 0.25 * sin(t0 * 9.0) * 0.4 if fase == "anda" else lerpf(0.4, 1.0, clampf(t_fase / QUEBRA, 0.0, 1.0)) if fase == "quebra" else 1.0
		var treme := fase == "pedra" and t_fase > float(esp["pedra"]) - 0.5 and int(t_fase * 20.0) % 2 == 0; EspSerpente.onda(self, alto, enrola, pedra, t0, c, 1.0 if treme else 0.0)

## a onda, virada para a direita: costas compridas, crista que se enrola para a frente. pedra 0..1: o sal sobe da base e a água para
static func onda(ci: CanvasItem, h: float, enrola: float, pedra: float, t: float, c: Color, dx := 0.0) -> void:
	var p := func(x: float, y: float) -> Vector2: return Vector2(roundf(x * h + dx), roundf(y * h))
	var bico := Vector2(lerpf(0.30, 0.62, enrola), lerpf(-0.98, -0.60, enrola))
	var fora := PackedVector2Array([p.call(-1.05, 0.0), p.call(-0.74, -0.10), p.call(-0.48, -0.32), p.call(-0.28, -0.64), p.call(-0.06, -0.92), p.call(0.16, -1.02), p.call(0.38, -0.98 + 0.06 * enrola), p.call(lerpf(0.42, 0.58, enrola), lerpf(-0.94, -0.80, enrola)), p.call(bico.x, bico.y),
		p.call(0.40, -0.72), p.call(0.22, -0.74), p.call(0.10, -0.56), p.call(0.08, -0.34), p.call(0.18, -0.14), p.call(0.40, 0.0)])
	var dura := pedra >= 0.5; var passo := snappedf(pedra, 0.25)      # a cor da água vira a do sal em quatro passos
	var tom := func(a: Color, b: Color) -> Color: return a.lerp(b, passo)
	FxEsp.poli(ci, fora, tom.call(FUNDO[2], SAL[1]), tom.call(FUNDO[0], Color8(52, 42, 70)))
	# as costas, mais claras, e a barriga funda da onda
	FxEsp.poli(ci, PackedVector2Array([p.call(-0.66, -0.10), p.call(-0.40, -0.36), p.call(-0.20, -0.68), p.call(0.02, -0.92), p.call(0.14, -0.92), p.call(-0.02, -0.62), p.call(-0.10, -0.30), p.call(-0.16, 0.0), p.call(-0.60, 0.0)]), tom.call(FUNDO[3], SAL[2]))
	for i in 4:      # linhas de água que sobem pelas costas; na pedra, viram veios
		var u := fmod(t * 1.9 + i * 0.25, 1.0) if not dura else (i + 0.5) * 0.25; var a := Vector2(lerpf(-0.80, 0.02, u), lerpf(-0.06, -0.88, pow(u, 1.25)))
		FxEsp.lin(ci, p.call(a.x, a.y), p.call(a.x + 0.16, a.y + 0.30 * (1.0 - u) + 0.05), (BRONZE if i % 2 else SAL[0]) if dura else (AGUA[0] if i % 2 else FUNDO[4]), 1)
	if pedra <= 0.0:   # a luz da água por dentro da curva
		FxEsp.poli(ci, PackedVector2Array([p.call(0.12, -0.70), p.call(0.22, -0.72), p.call(0.14, -0.50), p.call(0.14, -0.30), p.call(0.24, -0.08), p.call(0.12, -0.10), p.call(0.05, -0.34), p.call(0.06, -0.56)]), c)
	# a crista: espuma que, dura, é sal
	for i in 9:
		var u := i / 8.0; var q := Vector2(lerpf(-0.10, bico.x, u), lerpf(-0.94, bico.y, pow(u, 2.6)) - 0.05 * sin(u * PI)); var s := 3.0 + 2.0 * FxEsp.h(i * 7 + (0 if pedra > 0.0 else int(t * 12.0))); FxEsp.r(ci, roundf(q.x * h - s * 0.5 + dx), roundf(q.y * h - s * 0.5), s, s, SAL[3] if i % 3 else SAL[2])
	if pedra <= 0.0:
		for i in 6: var u := fmod(t * 2.6 + FxEsp.h(i), 1.0); FxEsp.r(ci, roundf((bico.x + 0.3 * u) * h), roundf((bico.y - 0.12 + 0.9 * u * u) * h), 2 if i % 3 == 0 else 1, 2, AGUA[2])
		for i in 8: FxEsp.r(ci, roundf(lerpf(-1.1, 0.55, FxEsp.h(i + int(t * 14.0) * 3)) * h), -2.0 - 2.0 * FxEsp.h(i), 3, 2, SAL[3])

## a pedra se desfaz em lascas de sal e a luz da água escapa
static func cacos(ci: CanvasItem, h: float, t: float, k: float) -> void:
	for i in 20:
		var o := Vector2(lerpf(-0.8, 0.5, FxEsp.h(i)) * h, -h * 0.9 * FxEsp.h(i + 31)) + Vector2((FxEsp.h(i + 7) - 0.4) * 130.0 * t, -60.0 * FxEsp.h(i + 13) * t + 420.0 * t * t); o.y = minf(o.y, -1.0)
		if k > 0.65 and i % 2: continue
		var s := 4.5 * (1.0 - 0.6 * k) * (0.6 + 0.6 * FxEsp.h(i + 3)); FxEsp.poli(ci, PackedVector2Array([(o + Vector2(-s, 0).rotated(i)).round(), (o + Vector2(0, -s * 0.8).rotated(i)).round(), (o + Vector2(s, s * 0.4).rotated(i)).round()]), SAL[1 + i % 3])
	for i in 6: FxEsp.r(ci, roundf(lerpf(-0.6, 0.4, FxEsp.h(i + 50)) * h), roundf(-h * (0.2 + 0.9 * k) * FxEsp.h(i + 60)), 1, 3, AGUA[1 + i % 2])

# ================================================================ entrada
static func preparar(_l: Lutador) -> void: pass

static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 120.0
	l.ef["fase"] = "abre"
	if l.esp["tipo"] == "serpente_onda":
		if l.ia: l.forca_esp = "fraco" if d < 140.0 else "forte"
		Especiais._anim(l, "serpente_onda", vel); return
	if l.ia: l.forca_esp = "fraco" if randf() < 0.4 else "forte"
	Especiais._anim(l, "special", 1.2)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.esp["tipo"] == "serpente_onda":
		if ef["fase"] == "abre" and q >= 7.8 and l.main_ref:
			ef["fase"] = "foi"; l.lancado = true; var e: Dictionary = l.esp.duplicate(); e["classe"] = Onda; e["_forca"] = l.forca_esp; var x := l.position.x + l.olhando * 78.0
			l.main_ref.criar_objeto(l, e, Vector2(x, 0.0)); Especiais._fx(l, "serpente_borrifo", Vector2(l.position.x + l.olhando * 66.0, 0), 0.4, {"cor": cor(l), "larga": 1.6})
		return 1 if Especiais._anim_acabou(l) else 0
	match ef["fase"]:
		"abre":
			if q >= 5.0: ef["fase"] = "entra"; l.lancado = true; l.invencivel = true; _buraco(l, l.position.x + l.olhando * FURO, 0.75); _rota(l)
		"entra":
			if q >= 7.0: _corre(l, dt)
			if Especiais._anim_acabou(l): Especiais._sumir(l); ef["fase"] = "baixo"
		"baixo": _corre(l, dt)
		"sai":
			if q >= 3.0: l.invencivel = false
			return 1 if Especiais._anim_acabou(l) else 0
	return 0

## por onde os arcos vão passar: [meio de cada um], decidido na hora do mergulho
static func _rota(l: Lutador) -> void:
	var o := l.oponente; var d := l.olhando; var lim := l.limite_x - 12.0; var x := l.position.x + d * (FURO - BOCA[0] + 6.0); var n := 1; var ate := x
	if o:
		if l.forca_esp == "fraco": x = l.position.x + d * clampf(absf(o.position.x - l.position.x), FURO - BOCA[0] + 6.0, 156.0)
		else: ate = o.position.x + d * 26.0; n = 2
	var xs := [clampf(x, -lim, lim)]
	while xs.size() < int(l.esp["arcos"]) and (xs.size() < n or (ate - float(xs[-1]) - d * BOCA[1]) * d > 0.0) and absf(float(xs[-1]) + d * PASSO) <= lim: xs.append(float(xs[-1]) + d * PASSO)
	var fim: float = float(xs[-1]) + d * 66.0
	if l.forca_esp == "fraco" or absf(fim) > l.limite_x:      # volta pela frente do rival
		fim = float(xs[-1]) - d * 74.0 if l.forca_esp == "fraco" else clampf(fim, -l.limite_x, l.limite_x)
	l.ef.merge({"xs": xs, "i": 0, "t": 0.0, "fim": clampf(fim, -l.limite_x, l.limite_x), "dir": d}, true); _incha(l, float(xs[0]) + d * BOCA[0])

static func _corre(l: Lutador, dt: float) -> void:
	var ef := l.ef; var xs: Array = ef["xs"]; var d: int = ef["dir"]; var cada := TROCA / (15.0 * RITMO); ef["t"] -= dt
	if ef["t"] > 0.0: return
	var i: int = ef["i"]
	if i < xs.size():
		var x: float = xs[i]; Arco.de(l, x, d); _buraco(l, x + d * BOCA[0], 0.62); Som.esp(l, "serpente_costura_salta", -1.5 * i, 0.05, x); ef["i"] = i + 1; ef["t"] = cada; ef["b"] = x + d * BOCA[1]
		if i + 1 < xs.size(): _incha(l, x + d * BOCA[1])
		else: ef["t"] = cada + 0.16; _incha(l, float(ef["fim"]))
		l.create_tween().tween_property(l, "position:x", x if i + 1 < xs.size() else float(ef["fim"]), cada); return      # a câmera acompanha por baixo do chão
	if not ef.has("saiu"):
		ef["saiu"] = true; ef["t"] = 0.1; _buraco(l, float(ef["b"]), 0.5); return
	if ef["fase"] == "entra": return
	l.position.x = float(ef["fim"]); Especiais._aparecer(l); l.invencivel = true; Especiais._virar(l); ef["fase"] = "sai"; l.ja_acertou = true; Especiais._anim(l, "serpente_irrompe", 1.1)
	_buraco(l, l.position.x, 0.5); Som.esp(l, "serpente_costura_sai", 0.0, 0.03, l.position.x)

## o monte de sal em volta do buraco (tapa onde o corpo entra) e o borrifo
static func _buraco(l: Lutador, x: float, dura: float) -> void:
	FxEsp.tocar(Especiais._pai(l), "serpente_monte", Vector2(x, 0), l.olhando, dura, {"cor": cor(l)}, 22); FxEsp.tocar(Especiais._pai(l), "serpente_borrifo", Vector2(x, 0), l.olhando, 0.45, {"cor": cor(l), "larga": 1.0}, 22)

## o aviso: o sal incha onde ela vai sair
static func _incha(l: Lutador, x: float) -> void: FxEsp.tocar(Especiais._pai(l), "serpente_incha", Vector2(x, 0), l.olhando, 0.36, {"cor": cor(l)}, 8)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0

static func limpar(l: Lutador) -> void:
	if l.esp.get("tipo", "") == "serpente_costura":
		l.invencivel = false
		if l.oculto: Especiais._aparecer(l)

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", AGUA[1])
	match nome:
		"serpente_monte":      # placas de sal levantadas em volta do buraco; no fim, assentam
			var a := minf(1.0, k * 9.0) * (1.0 if k < 0.75 else (1.0 - k) / 0.25)
			for i in 9:
				var x := (i - 4) * 5.5 + 2.0 * FxEsp.h(i) - 1.0; var hh := (13.0 - absf(i - 4) * 2.3 + 3.0 * FxEsp.h(i + 5)) * a; var w := 5.0
				FxEsp.poli(ci, PackedVector2Array([Vector2(x - w, 1).round(), Vector2(x - 1.0 + (i - 4) * 0.9, -hh).round(), Vector2(x + w, 1).round()]), SAL[1 + (i * 2 + 1) % 3], SAL[0])
			if k < 0.7: FxEsp.r(ci, -12, 0, 24, 1, c)
		"serpente_borrifo":    # sal e água para cima
			var lg: float = p.get("larga", 1.0)
			for i in 22:
				var v := Vector2((FxEsp.h(i) - 0.5) * 150.0 * lg, -90.0 - 170.0 * FxEsp.h(i + 20)); var o := v * t + Vector2(0, 420.0 * t * t)
				if o.y > 0.0 or (k > 0.7 and i % 2): continue
				FxEsp.r(ci, roundf(o.x), roundf(o.y), 2 if i % 3 else 3, 2 if i % 3 else 3, SAL[2 + i % 2] if i % 4 else c)
		"serpente_incha":      # rachaduras claras e o sal subindo devagar
			for i in 7:
				var a := -PI + PI * i / 6.0; var d := Vector2(cos(a), sin(a) * 0.22); FxEsp.lin(ci, (d * 3.0).round(), (d * (6.0 + 20.0 * k)).round(), c if int(t * 22.0 + i) % 3 else SAL[3], 1)
			for i in 5: var x := (i - 2) * 6.0; var hh := (7.0 - absf(i - 2) * 1.8) * k; FxEsp.poli(ci, PackedVector2Array([Vector2(x - 4, 1), Vector2(x, -hh).round(), Vector2(x + 4, 1)]), SAL[2 if i % 2 else 1])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado == "nocaute" or reage != "": return 0.0
	if e.get("tipo", "") == "serpente_onda":
		if is_instance_valid(eu.projetil): return 0.0
		return 0.24 if dist > 95.0 else 0.05
	if op.estado in ["caido", "queda", "levantando"]: return 0.0
	return 0.24 if dist > 95.0 else 0.08
