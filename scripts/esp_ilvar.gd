extends RefCounted
class_name EspIlvar
## ILVAR, o que já esteve aqui. Os dois especiais deixam no palco algo que age depois:
##   Flecha de Ontem (ilvar_flecha): ↓ ↘ → + soco puxa uma corda que não existia e solta a flecha. Ela para no ar (fraco: perto e
##     por pouco tempo; forte: longe e por mais) e só então voa, na direção em que o rival estiver. Bater nele antes a desfaz.
##   Eco (ilvar_eco): ↓ ↙ ← + soco. O fraco repete só o último golpe, na hora, meio passo à frente; o forte refaz o último segundo inteiro, no lugar
##     onde aconteceu. Cada golpe do eco acerta uma vez, com parte do dano. Bater nele também desfaz o eco.
## Quem guarda o que ele fez é a Lembranca, um nó filho do lutador; o desenho do eco passa por shaders/eco_ilvar.gdshader.

const COR := [Color8(24, 54, 74), Color8(78, 190, 164), Color8(140, 245, 209), Color8(232, 255, 246)]
const ARCO := "hand_r"
const JUNTA := 0.44        # da mão até a ponta da lâmina: onde a corda prende

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])

# ================================================================ o que ele fez há pouco
class Lembranca extends Node:
	const GUARDA := 2.0
	var l: Lutador
	var fila: Array = []       # [hora, textura, deslocamento, transformação, espelha, golpe {} ou {id, a, b, raio, g}]
	var _t := 0.0
	var _ant := [-1, -1.0]     # [número do golpe, tempo do desenho] do último registro

	func _physics_process(dt: float) -> void:
		if not l.controle: fila.clear(); return
		if l.estado == "especial": return
		if l.estado in ["atordoado", "queda", "caido", "nocaute", "agarrado", "preso"]: fila.clear(); return      # quem apanha perde o que ia repetir
		var b := l.boneco; var parado := l.congelado > 0.0
		if parado and _ant[0] == l._n_golpe and is_equal_approx(_ant[1], b.t): return      # a pausa do impacto não entra na lembrança
		_ant = [l._n_golpe, b.t]
		_t += dt
		var bate := {}
		var g := l.golpe
		if not g.is_empty() and g.has("ativo") and l.estado in ["golpe", "pulo"] and b.t >= float(g["ativo"][0]) and (g.get("ar", false) or b.t <= float(g["ativo"][1]) + 0.001):
			var s := l._segmento_golpe()
			bate = {"id": l._n_golpe, "a": s[0], "b": s[1], "raio": float(g["raio"]) * l.ppm, "g": g}
		fila.append([_t, b.sprite.texture, b.sprite.offset, l.transform * b.transform * b.pivo.transform * b.sprite.transform, l.olhando, bate, l._n_golpe if l.estado in ["golpe", "pulo"] else -1])
		while float(fila[0][0]) < _t - GUARDA: fila.pop_front()

	## o trecho que o eco repete: só o último golpe, ou o segundo que termina nele
	func trecho(so_golpe: bool) -> Array:
		var fim := -1
		for i in range(fila.size() - 1, -1, -1):
			if not (fila[i][5] as Dictionary).is_empty(): fim = i; break
		if fim < 0: return _corta(maxi(0, fila.size() - 1), 1.0)
		var id: int = fila[fim][5]["id"]; var ini := fim
		while ini > 0 and fila[ini - 1][6] == id: ini -= 1
		var ate := fim
		while ate < fila.size() - 1 and float(fila[ate][0]) - float(fila[fim][0]) < 0.2: ate += 1
		return fila.slice(ini, ate + 1) if so_golpe else _corta(ate, 1.0)

	func _corta(ate: int, s: float) -> Array:
		if fila.is_empty(): return []
		var ini := ate
		while ini > 0 and float(fila[ate][0]) - float(fila[ini - 1][0]) <= s: ini -= 1
		return fila.slice(ini, ate + 1)

static func preparar(l: Lutador) -> void:
	var m := Lembranca.new(); m.l = l; m.name = "Lembranca"; l.add_child(m)

static func memoria(l: Lutador) -> Lembranca: return l.get_node_or_null("Lembranca") as Lembranca

# ================================================================ o eco
class EcoVivo extends Projetil:
	const SOME := 0.22
	const PASSO := 26.0        # o fraco sai meio passo à frente: colado nele não daria para ver
	var trecho: Array = []
	var sp: Sprite2D
	var i := 0
	var bateu := {}            # golpes que já pegaram

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "ilvar_eco"; fase = "repete"; z_index = 8; position = Vector2.ZERO
		trecho = esp["_trecho"]
		if esp.get("_forca", "forte") == "fraco": _adianta(dir_ * PASSO)
		var m := ShaderMaterial.new(); m.shader = preload("res://shaders/eco_ilvar.gdshader")
		var c := EspIlvar.cor(dono_ as Lutador)
		m.set_shader_parameter("meio", c.darkened(0.22)); m.set_shader_parameter("claro", c.lightened(0.72)); m.set_shader_parameter("escuro", Color(0.07, 0.12, 0.22).lerp(c, 0.2))
		sp = Sprite2D.new(); sp.centered = false; sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; sp.material = m; add_child(sp)
		_mostra()

	func _adianta(px: float) -> void:
		var d := Vector2(px, 0.0); var novo := []
		for q0 in trecho:
			var q: Array = q0.duplicate(); q[3] = Transform2D(q[3].x, q[3].y, q[3].origin + d)
			if not (q[5] as Dictionary).is_empty(): q[5] = q[5].duplicate(); q[5]["a"] += d; q[5]["b"] += d
			novo.append(q)
		trecho = novo

	func ativo() -> bool: return false          # quem testa o acerto é ele mesmo, com a lâmina gravada
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return false

	func _mostra() -> void:
		if trecho.is_empty(): return
		var q: Array = trecho[i]
		sp.texture = q[1]; sp.offset = q[2]; sp.transform = q[3]

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		if fase == "repete" and (_dono_golpeado() or not _round_valendo()): fase = "some"; t_fase = 0.0
		tempo = 0.0; t_fase += dt
		var solido := clampf(t_fase / 0.1, 0.0, 1.0); var bate := 0.0
		if fase == "repete":
			_mostra()
			var g: Dictionary = trecho[i][5]
			if not g.is_empty(): bate = 1.0; _acerta(g)
			i += 1
			if i >= trecho.size(): i = trecho.size() - 1; fase = "some"; t_fase = 0.0
		else:
			solido = 1.0 - t_fase / SOME
			if solido <= 0.0: vivo = false; queue_free(); return
		sp.material.set_shader_parameter("solido", solido); sp.material.set_shader_parameter("bate", bate); sp.material.set_shader_parameter("t", floorf(Time.get_ticks_msec() / 60.0) * 0.06)

	func _acerta(m: Dictionary) -> void:
		var l := dono as Lutador; var op := l.oponente
		if op == null or bateu.has(m["id"]) or op.invencivel or op.estado == "nocaute": return
		var ct := op.contato_seg(m["a"], m["b"], m["raio"])
		if ct["folga"] >= 0.0: return
		bateu[m["id"]] = true
		var g0: Dictionary = m["g"]; var g := golpe.duplicate()
		g["dano"] = float(g0["dano"]) * float(esp.get("parte", 0.5)); g["altura"] = "medio" if g0.get("ar", false) else g0.get("altura", "medio"); g["derruba"] = bool(g0.get("derruba", false))
		var p: Vector2 = (ct["ponto_golpe"] as Vector2).lerp(ct["ponto"], 0.5)
		if op.receber(l, g, p, float(trecho[i][3].origin.x) if absf(op.position.x - float(trecho[i][3].origin.x)) > 6.0 else op.position.x - int(trecho[i][4]) * 20.0):
			congelado = float(g["hitstop"]); Som.esp(l, "ilvar_eco_acerta", 0.0, 0.03, p.x)

# ================================================================ a flecha
class Flecha extends Projetil:
	const VOLTA := 0.22        # antes de sair ela vira para o rival e acende: é o aviso
	var ate := 100.0
	var espera := 1.0
	var ang := 0.0             # radianos, já com o lado
	var ang0 := 0.0
	var rastro: Array = []

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"; alcance = 0.0
		var fraco: bool = esp.get("_forca", "forte") == "fraco"
		ate = float(esp["para_fraco" if fraco else "para_forte"]); espera = float(esp["espera_fraco" if fraco else "espera_forte"])
		ang = 0.0 if dir > 0 else PI

	func ativo() -> bool: return vivo and fase in ["voo", "volta"] and _round_valendo()
	func ameaca() -> bool: return fase != "parada" or t_fase > espera - 0.35

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		if not _round_valendo(): vivo = false; queue_free(); return
		t_fase += dt; tempo = 0.0
		match fase:
			"voo":             # sai depressa e vai perdendo a força até parar
				var falta := ate - absf(position.x - x0)
				if falta <= 1.5: _para()
				else: position.x += dir * maxf(26.0, minf(vel, falta * 9.0)) * dt
			"parada":
				if _dono_golpeado(): explodir(); return
				if t_fase >= espera - VOLTA:
					var k := smoothstep(0.0, 1.0, (t_fase - espera + VOLTA) / (VOLTA * 0.7)); var alvo := _mira()
					ang = ang0 + angle_difference(ang0, alvo) * k
				if t_fase >= espera: _parte()
			"volta":
				position += Vector2.from_angle(ang) * vel * dt
				if position.y > -3.0: explodir(); return
		if Engine.get_physics_frames() % 2 == 0:
			rastro.push_front(position)
			if rastro.size() > (3 if fase == "parada" else 9): rastro.pop_back()
		queue_redraw()

	func _para() -> void:
		fase = "parada"; t_fase = 0.0; ang0 = ang; Som.esp(dono, "ilvar_flecha_para", 0.0, 0.03, position.x)
		if get_parent(): FxEsp.tocar(get_parent(), "ilvar_aro", position, dir, 0.34, {"cor": EspIlvar.cor(dono as Lutador)})

	## para o peito do rival, sem mergulhar demais: quem está bem embaixo dela escapa
	func _mira() -> float:
		var op := (dono as Lutador).oponente
		if op == null: return ang0
		var d := op.posicao_osso("spine_03") - position; var lado := 1.0 if d.x >= 0.0 else -1.0
		return Vector2(lado * maxf(absf(d.x), 1.0), clampf(d.y, -absf(d.x) * 0.5, absf(d.x) * 0.5)).angle()

	func _parte() -> void:
		ang = _mira(); dir = 1 if cos(ang) >= 0.0 else -1; fase = "volta"; t_fase = 0.0; rastro.clear()
		Som.esp(dono, "ilvar_flecha_volta", 0.0, 0.03, position.x)
		if get_parent(): FxEsp.tocar(get_parent(), "ilvar_aro", position, dir, 0.24, {"cor": EspIlvar.cor(dono as Lutador)})

	func explodir(com_fx := true) -> void:
		if not vivo: return
		vivo = false; queue_free()
		if com_fx and get_parent():
			Som.esp(dono, "ilvar_flecha_fim", 0.0, 0.03, position.x)
			FxEsp.tocar(get_parent(), "ilvar_cacos", position, dir, 0.36, {"cor": EspIlvar.cor(dono as Lutador)})

	func _draw() -> void:
		var c := EspIlvar.cor(dono as Lutador) if is_instance_valid(dono) else EspIlvar.COR[2]; var u := Vector2.from_angle(ang)
		var aviso := fase == "parada" and t_fase > espera - VOLTA
		for j in rastro.size():
			if j == 0: continue
			var r: Vector2 = rastro[j] - position
			FxEsp.lin(self, r - u * 11.0, r + u * 4.0, c if j < 3 else (c.darkened(0.35) if j < 6 else c.darkened(0.6)), 1)
		if fase == "parada":   # o tempo que falta: traços em volta que se apagam um a um
			var n := 8; var resta := ceili(n * clampf(1.0 - t_fase / maxf(espera - VOLTA, 0.01), 0.0, 1.0))
			for j in resta:
				var d := Vector2.from_angle(-PI / 2 + TAU * j / n); FxEsp.lin(self, d * 17.0, d * 20.0, c, 1)
		EspIlvar.desenha_flecha(self, Vector2(0, roundf(sin(t_fase * 5.0) * 1.2) if fase == "parada" and not aviso else 0.0), u, c, 1.0 if aviso or fase == "volta" else 0.4)

## haste fina, ponta em folha e duas penas; "luz" acende o miolo
static func desenha_flecha(ci: CanvasItem, p: Vector2, u: Vector2, c: Color, luz: float) -> void:
	var n := u.orthogonal(); var esc := Color8(28, 22, 34); var claro := c.lightened(0.78)
	FxEsp.lin(ci, p - u * 17.0, p + u * 11.0, esc, 3)
	FxEsp.poli(ci, PackedVector2Array([p + u * 18.0, p + u * 10.0 + n * 4.0, p + u * 8.0, p + u * 10.0 - n * 4.0]), claro, esc)
	FxEsp.lin(ci, p - u * 16.0, p + u * 10.0, claro if luz > 0.7 else c, 1)
	for s in [-1.0, 1.0]:
		for k in 3: FxEsp.lin(ci, p - u * (11.0 + k * 2.0), p - u * (14.0 + k * 2.0) + n * s * 3.0, c if k else claro, 1)

# ================================================================ a corda: só existe enquanto ele atira
class Corda extends Node2D:
	var l: Lutador
	var solta := -1.0
	var t := 0.0
	func _ready() -> void: z_index = 12
	func _process(dt: float) -> void:
		t += dt
		if solta >= 0.0: solta += dt
		if solta > 0.2 or not is_instance_valid(l) or l.estado != "especial": queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var c := EspIlvar.cor(l); var claro := c.lightened(0.7); var h := l.posicao_osso(EspIlvar.ARCO)
		var a := h.lerp(l.posicao_osso("arma"), EspIlvar.JUNTA); var b := h.lerp(l.posicao_osso("arma_b"), EspIlvar.JUNTA)
		var k := clampf(t / 0.12, 0.0, 1.0); var meio := (a + b) * 0.5
		if solta < 0.0:
			var m := l.posicao_osso("hand_l"); if (m.x - meio.x) * l.olhando > -3.0: m = meio
			m.y = lerpf(m.y, h.y, 0.7)      # a flecha sai reta
			for ex in [a, b]: FxEsp.lin(self, ex, (ex as Vector2).lerp(m, k), claro, 1)
			if k >= 1.0: EspIlvar.desenha_flecha(self, m + (h - m).normalized() * 17.0 if m.distance_to(h) > 6.0 else m + Vector2(l.olhando * 17.0, 0), Vector2(l.olhando, 0) if m.distance_to(h) <= 6.0 else (h - m).normalized(), c, 1.0 if l.boneco.t > 0.33 else 0.4)
		elif int(solta * 60.0) % 3 != 2:
			var m2 := meio + Vector2(l.olhando * sin(solta * 90.0) * 5.0 * (1.0 - solta / 0.2), 0.0)
			for ex in [a, b]: FxEsp.lin(self, ex, m2, claro if solta < 0.1 else c, 1)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 150.0
	if l.esp["tipo"] == "ilvar_eco":
		if l.ia: l.forca_esp = "fraco" if d < 105.0 else "forte"
		var m := memoria(l); l.ef["trecho"] = m.trecho(l.forca_esp == "fraco") if m else []
		l.ef["fase"] = "chama"; Especiais._anim(l, "ilvar_eco", 1.5); return
	if l.ia: l.forca_esp = "fraco" if d < 140.0 else "forte"
	l.ef["fase"] = "puxa"; Especiais._anim(l, "special", vel)
	var c := Corda.new(); c.l = l; Especiais._pai(l).add_child(c); l.ef["corda"] = c

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.esp["tipo"] == "ilvar_eco":
		if ef["fase"] == "chama" and q >= 6.0:
			ef["fase"] = "saiu"; l.lancado = true
			FxEsp.tocar(Especiais._pai(l), "ilvar_aro", l.posicao_osso("spine_03"), l.olhando, 0.3, {"cor": cor(l)}, 9)
			if l.main_ref and not (ef["trecho"] as Array).is_empty():
				var e: Dictionary = l.esp.duplicate(); e["classe"] = EcoVivo; e["_trecho"] = ef["trecho"]
				l.main_ref.criar_objeto(l, e, Vector2.ZERO)
	elif ef["fase"] == "puxa" and q >= 8.0:
		ef["fase"] = "solta"; l.lancado = true
		if is_instance_valid(ef.get("corda")): ef["corda"].solta = 0.0
		if l.main_ref:
			var e2: Dictionary = l.esp.duplicate(); e2["classe"] = Flecha
			l.main_ref.criar_objeto(l, e2, l.posicao_osso(ARCO) + Vector2(l.olhando * 10.0, 0.0))
	return 1 if Especiais._anim_acabou(l) else 0

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	if is_instance_valid(l.ef.get("corda")): l.ef["corda"].queue_free()

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2]); var claro := c.lightened(0.75)
	match nome:
		"ilvar_aro":       # o instante marcado: um aro partido que abre
			var r := 6.0 + 20.0 * sqrt(k)
			for i in 6:
				if k > 0.5 and i % 2: continue
				var a := i * TAU / 6.0 + k * 0.9
				for j in 3: FxEsp.lin(ci, Vector2.from_angle(a + j * 0.16) * r, Vector2.from_angle(a + (j + 1) * 0.16) * r, claro if k < 0.35 else c, 1)
		"ilvar_cacos":     # a flecha se desfaz em lascas que caem devagar
			for i in 7:
				var d := Vector2.from_angle(i * 0.9 + 0.4) * (4.0 + 20.0 * k) + Vector2(0, 14.0 * k * k); var v := Vector2.from_angle(i * 1.7 + k * 4.0) * 4.0 * (1.0 - k)
				FxEsp.lin(ci, d - v, d + v, claro if i % 3 == 0 else (c if k < 0.6 else c.darkened(0.4)), 1)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if reage != "" or op.estado in ["caido", "levantando", "rolando", "queda", "nocaute"]: return 0.0
	if e.get("tipo", "") == "ilvar_flecha": return 0.4 if dist > 125.0 else (0.12 if dist > 80.0 else 0.02)
	var m := memoria(eu)
	if m == null or dist > 125.0: return 0.0
	for q in m.fila:
		if not (q[5] as Dictionary).is_empty() and m._t - float(q[0]) < 0.9: return 0.45
	return 0.0
