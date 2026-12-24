extends RefCounted
class_name EspKobar
## KOBAR, o que dobra o caminho. Os dois especiais encurtam a distância, cada um para um lado:
##   Lança-Âncora (kobar_lanca): ↓ ↘ → + soco arremessa a lança, que fica cravada. O mesmo comando de novo: ele some num
##     vinco e sai onde ela está, já arrancando para cima. Fraco crava perto, forte crava longe. Sem a lança na mão ele luta
##     com os punhos: guarda e golpes próprios, curtos e rápidos (scripts/arma_solta.gd). Ninguém chamou: ela volta sozinha. Segurou ↓ em cima dela: pega de volta.
##   Dobra (kobar_dobra): ↓ ↙ ← + soco crava o cabo e puxa o chão como quem puxa um tapete. Quem está de pé nele vem junto
##     até a ponta. Pular escapa; defender a estocada também.
## O espaço dobrado é a própria tela, deslocada por shaders/dobra.gdshader (nó Vinco).

const COR := [Color8(10, 48, 54), Color8(40, 176, 160), Color8(118, 240, 212), Color8(228, 255, 244)]
const MAO := "hand_r"
const MEIA := 51.0         # do meio da lança até a ponta (px)
const PEGADA := 51.0       # quando ele chega, a ponta cravada fica a esta distância do corpo
const SOME := 0.11
const SURGE := 0.07
const PONTA := 84.0        # onde o chão puxado larga o rival: a ponta da estocada alcança
const PONTA_PUNHO := 60.0  # sem a lança quem espera é o direto

static func lanca(l: Lutador) -> Lanca:
	var n = l.get_meta("lanca", null) if l.has_meta("lanca") else null
	return n if n != null and is_instance_valid(n) and n.vivo else null

# ================================================================ o espaço dobrado
class Vinco extends ColorRect:
	var t := 0.0
	var vida := 0.3
	var sobe := 0.08
	func _init() -> void:
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		var m := ShaderMaterial.new(); m.shader = preload("res://shaders/dobra.gdshader"); material = m
	func _process(dt: float) -> void:
		t += dt
		if t >= vida: queue_free(); return
		material.set_shader_parameter("t", t)
		material.set_shader_parameter("forca", smoothstep(0.0, sobe, t) * (1.0 - smoothstep(vida - 0.12, vida, t)))

static func _vinco(l: Lutador, modo: int, em: Rect2, vida: float, z: int) -> void:
	if l.main_ref == null or Particulas.desligado: return
	var v := Vinco.new(); v.vida = vida; v.position = em.position.round(); v.size = em.size.round(); v.z_index = z
	var c := Skins.cor(l, COR[2])
	for k in {"modo": modo, "tamanho": v.size, "lado": float(l.olhando), "luz": c, "claro": c.lightened(0.8)}.keys():
		v.material.set_shader_parameter(k, {"modo": modo, "tamanho": v.size, "lado": float(l.olhando), "luz": c, "claro": c.lightened(0.8)}[k])
	l.main_ref.add_child(v)      # fora da camada de efeitos: ele lê a tela já desenhada

static func _fenda(l: Lutador, x: float, vida := 0.3) -> void:
	_vinco(l, 1, Rect2(x - 38.0, -132.0, 76.0, 140.0), vida, 22)
	Especiais._fx(l, "kobar_fenda", Vector2(x, 0.0), 0.34, {"cor": Skins.cor(l, COR[2])})

# ================================================================ a lança arremessada
class Lanca extends Projetil:
	var poses: Dictionary = {}
	var acertou := false
	var ang := 0.0             # inclinação para baixo, em graus
	var de := Vector2.ZERO     # queda depois de encostar
	var ate := Vector2.ZERO
	var ang0 := 0.0
	var chamada := false       # ele já está vindo: não expira
	var agacha := 0.0          # há quanto tempo ele está abaixado em cima dela

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"          # voadora: barreiras seguram e projéteis se chocam com ela
		var l := dono_ as Lutador
		poses = Sprites.carregar(Skins.extra("res://assets/kobar/pixel/extra/lanca.json", l.personagem, l.jogador))["anims"]
		v = Vector2(dir * vel, -20.0 if vel > 300.0 else 0.0)
		l.set_meta("lanca", self)
		ArmaSolta.mao_vazia(l, true)
		_caixa()

	## round acabou, foi pega, voltou: por qualquer caminho a lança reaparece na mão
	func _exit_tree() -> void:
		if is_instance_valid(dono) and dono.has_meta("lanca") and dono.get_meta("lanca") == self:
			dono.remove_meta("lanca"); ArmaSolta.mao_vazia(dono as Lutador, false)

	func ativo() -> bool: return vivo and not acertou and fase == "voo" and _round_valendo()
	func ameaca() -> bool: return fase == "voo"
	func ponta() -> Vector2: return position + Vector2(dir * cos(deg_to_rad(ang)), sin(deg_to_rad(ang))) * EspKobar.MEIA

	func _caixa() -> void:     # só a metade da frente fura
		var c := Vector2(cos(deg_to_rad(ang)), sin(deg_to_rad(ang))) * 32.0
		caixa = Rect2(c - Vector2(19, 8), Vector2(38, 16))

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		if not _round_valendo(): vivo = false; queue_free(); return
		t_fase += dt
		match fase:
			"voo":
				tempo += dt
				v.y += (680.0 if vel > 300.0 else 900.0) * dt; position += v * dt
				ang = rad_to_deg(atan2(v.y, absf(v.x))); _caixa()
				var p := ponta(); var parede := float(dono.limite_x) + 4.0
				if p.y >= 0.0: _cravar(p.x)
				elif absf(p.x) > parede: _cair(signf(p.x) * (parede - 14.0))
			"cai":
				var k := clampf(t_fase / 0.24, 0.0, 1.0)
				position = de.lerp(ate, k) + Vector2(0, -26.0 * sin(PI * k)); ang = lerpf(ang0, 52.0, k)
				if k >= 1.0: _cravar(ponta().x)
			"cravada":
				var l := dono as Lutador
				if not chamada and t_fase >= float(esp.get("fica", 5.0)) and not l.estado in ["golpe", "pulo", "especial"]: _volta(); return      # não volta no meio de um soco
				# agachou e ficou em cima dela: pega. Só de passar não: ela cai aos pés do rival, bem onde ele luta com os punhos
				agacha = agacha + dt if l.estado == "agachado" and absf(l.position.x - (position.x - dir * 14.0)) < 30.0 else 0.0
				if not chamada and agacha > 0.24:
					Som.esp(l, "kobar_lanca_pega"); vivo = false; queue_free(); return
		queue_redraw()

	func _cair(x: float) -> void:
		fase = "cai"; t_fase = 0.0; de = position; ang0 = ang
		ate = Vector2(x, 0.0) - Vector2(dir * cos(deg_to_rad(52.0)), sin(deg_to_rad(52.0))) * EspKobar.MEIA

	## fincou: a partir daqui "position" é a ponta no chão, e o comando fica livre para ele vir
	func _cravar(x: float) -> void:
		fase = "cravada"; t_fase = 0.0; ang = 52.0; tempo = 0.0
		var lim := float(dono.limite_x) - 6.0
		position = Vector2(clampf(x, -lim, lim), 0.0).round(); z_index = 9
		(dono as Lutador).espera_uso[0] = 0.0
		Som.esp(dono, "kobar_lanca_crava", 0.0, 0.03, position.x)
		if get_parent():
			FX.tocar(get_parent(), "poeira_pouso", position, dir, 9)
			FxEsp.tocar(get_parent(), "kobar_anel", position, dir, 0.4, {"cor": Skins.cor(dono, EspKobar.COR[2])}, 9)

	## ninguém chamou: um vinco engole a lança e ela sai na mão
	func _volta() -> void:
		var l := dono as Lutador; var cor := {"cor": Skins.cor(l, EspKobar.COR[2])}
		FxEsp.tocar(get_parent(), "kobar_risco", position + Vector2(-dir * 30.0, -40.0), dir, 0.25, cor)
		FxEsp.tocar(get_parent(), "kobar_risco", l.posicao_osso(EspKobar.MAO), l.olhando, 0.25, cor)
		Som.esp(l, "kobar_lanca_volta"); vivo = false; queue_free()

	func apos_acerto(alvo: Node2D) -> void:
		acertou = true; _cair(alvo.position.x - dir * 32.0)      # cai de ponta aos pés de quem levou

	## bateu num projétil: perde a força e crava ali mesmo. Saiu da tela: volta para a mão
	func explodir(com_fx := true) -> void:
		if not vivo: return
		if _round_valendo() and com_fx:
			if fase == "voo": acertou = true; _cair(ponta().x - dir * 20.0)
			return
		if _round_valendo() and fase == "cravada" and tempo <= 6.0 and absf(position.x) <= float(dono.limite_x): return
		vivo = false; queue_free()

	func _pose(anim: String, i: int, onde: Vector2) -> void:
		if not poses.has(anim): return
		var qs: Array = poses[anim]["quadros"]; var q: Dictionary = qs[clampi(i, 0, qs.size() - 1)]
		draw_set_transform(onde.round(), 0.0, Vector2(dir, 1)); draw_texture(q["tex"], -Vector2(q["origem"])); draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

	func _draw() -> void:
		var cor := Skins.cor(dono, EspKobar.COR[2]) if is_instance_valid(dono) else EspKobar.COR[2]
		if fase != "cravada":
			var u := Vector2(dir * cos(deg_to_rad(ang)), sin(deg_to_rad(ang))); var n := u.orthogonal()
			if fase == "voo":      # o ar se dobra atrás dela: lascas em V que abrem e somem
				for i in 5:
					var c := -u * (30.0 + i * 13.0); var a := 3.0 + i * 1.9
					if (int(tempo * 30.0) + i) % 5 == 0: continue
					for s in [-1.0, 1.0]: FxEsp.lin(self, c, c - u * 7.0 + n * s * a, cor.lightened(0.6) if i == 0 else (cor if i < 3 else cor.darkened(0.45)), 1)
			_pose("voo", roundi((ang + 4.0) / 8.0), Vector2.ZERO)
			return
		var resta := float(esp.get("fica", 5.0)) - t_fase
		_pose("crava", int(t_fase * 18.0), Vector2.ZERO)
		if chamada or (resta < 0.6 and int(t_fase * 16.0) % 2 == 0): return      # perto de voltar, o aviso pisca
		# o laço que a prende a ele: três vincos pequenos que sobem pela haste
		for i in 3:
			var k := fposmod(t_fase * 0.9 + i / 3.0, 1.0); var c := Vector2(-dir * 56.0, -76.0) * k + Vector2(-dir * 5.0, -8.0)
			var a := 2.0 + 3.0 * sin(PI * k); var tom := cor.lightened(0.6) if k < 0.3 else cor
			for p in [[Vector2(-a, 0), Vector2(0, -a)], [Vector2(0, -a), Vector2(a, 0)], [Vector2(a, 0), Vector2(0, a)], [Vector2(0, a), Vector2(-a, 0)]]: FxEsp.lin(self, c + p[0], c + p[1], tom, 1)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 150.0
	if l.esp["tipo"] == "kobar_dobra":
		if l.ia: l.forca_esp = "fraco" if d < 125.0 else "forte"
		l.ef["fase"] = "puxa"; Especiais._anim(l, "kobar_dobra", 1.35); return
	var la := lanca(l)
	if la != null and la.fase == "cravada":
		la.chamada = true; l.ef["fase"] = "some"; l.invencivel = true
		_fenda(l, l.position.x); Som.esp(l, "kobar_lanca_some")
		return
	if l.ia: l.forca_esp = "fraco" if d < 165.0 else "forte"
	l.ef["fase"] = "mira"; Especiais._anim(l, "special", vel)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	if l.esp["tipo"] == "kobar_dobra": return _dobra(l, dt)
	var ef := l.ef; var fps: float = l.boneco.fps
	match ef["fase"]:
		"mira":
			if l.boneco.t >= float(l.boneco.anim_de("special").get("evento", {}).get("lancar", 6)) / fps and l.main_ref:
				ef["fase"] = "solta"; l.lancado = true
				var e: Dictionary = l.esp.duplicate(); e["classe"] = Lanca
				e["vel"] = float(e["vel_fraco" if l.forca_esp == "fraco" else "vel_forte"])
				l.main_ref.criar_objeto(l, e, l.posicao_osso(MAO) + Vector2(l.olhando * 13.0, 0.0))
		"solta":
			if l.boneco.t >= 12.0 / fps: return 1
		"some":
			var k := clampf(l.tempo_estado / SOME, 0.0, 1.0)
			_espreme(l, 1.0 - k)
			if k >= 1.0: _surge(l)
		"chega":
			var s := l.tempo_estado - float(ef["t"])
			_espreme(l, clampf(s / SURGE, 0.0, 1.0))
			if s < SURGE: l.boneco.t = 0.0; return 0
			l.invencivel = false
			if l.boneco.t >= 1.0 / fps and l.boneco.t < 5.0 / fps:
				Especiais._bater(l, Especiais._g(l, {"dano": float(l.esp["dano_chega"]), "derruba": true, "empurra": 120.0, "projetil": false}), ["arma", "hand_l"], 15.0)
			if Especiais._anim_acabou(l): return 1
	return 0

static func _espreme(l: Lutador, k: float) -> void:
	l.boneco.sprite.scale = Vector2(maxf(k, 0.03), 1.0 + (1.0 - k) * 0.12)

static func _surge(l: Lutador) -> void:
	var la := lanca(l)
	l.ef["fase"] = "chega"; l.ef["t"] = l.tempo_estado; l.lancado = true; l.ja_acertou = false
	if la != null:
		var x := la.position.x
		if l.oponente and absf(l.oponente.position.x - x) > 1.0: l.olhando = 1 if l.oponente.position.x > x else -1; l.boneco.olhando = l.olhando
		l.position.x = x - l.olhando * PEGADA; l._limitar()
		la.vivo = false; ArmaSolta.mao_vazia(l, false); la.queue_free()
	Especiais._anim(l, "kobar_chega", 1.05)
	_fenda(l, l.position.x, 0.17); Som.esp(l, "kobar_lanca_surge")

# ================================================================ Dobra
static func _dobra(l: Lutador, _dt: float) -> int:
	var ef := l.ef; var op := l.oponente; var q: float = l.boneco.t * l.boneco.fps
	if ef["fase"] == "puxa" and q >= 3.0:
		ef["fase"] = "corre"; ef["k"] = 0.0
		var alc := float(l.esp["alcance_fraco"] if l.forca_esp == "fraco" else l.esp["alcance"])
		var x0 := l.position.x + l.olhando * 22.0; var larg := alc + 24.0
		_vinco(l, 0, Rect2(x0 if l.olhando > 0 else x0 - larg, -58.0, larg, 104.0), 0.46, 1)
		Especiais._fx(l, "kobar_anel", Vector2(l.position.x + l.olhando * 28.0, 0.0), 0.4, {"cor": Skins.cor(l, COR[2])})
		Som.esp(l, "kobar_dobra_puxa")
		if l.main_ref: l.main_ref.tremor = maxf(l.main_ref.tremor, 0.2); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 1)
		var d := (op.position.x - l.position.x) * l.olhando if op else 0.0
		var larga := PONTA if lanca(l) == null else PONTA_PUNHO
		if op and d > larga and d <= alc: ef["puxa"] = d - larga
	if ef.has("puxa"):      # o chão anda e leva quem está em cima. Quem saiu dele (pulou, caiu) fica onde está
		var k := smoothstep(4.0, 9.0, q)
		if op.position.y < -4.0 or op.invencivel or op.estado in ["queda", "caido", "nocaute", "agarrado", "levantando", "rolando"]: ef.erase("puxa")
		else:
			op.position.x -= l.olhando * float(ef["puxa"]) * (k - float(ef["k"])); op._limitar(); ef["k"] = k
			if k >= 1.0: ef.erase("puxa")
	if q >= 10.6 and not ef.has("furou"): ef["furou"] = true; Som.esp(l, "kobar_dobra_fura")
	if q >= 11.0 and q < 14.0: Especiais._bater(l, Especiais._g(l), ["arma", "hand_l"] if lanca(l) == null else ["hand_r"], 13.0)
	return 1 if Especiais._anim_acabou(l) else 0

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	if l.boneco.sprite.scale != Vector2.ONE: l.boneco.sprite.scale = Vector2.ONE; l.invencivel = false
	var la := lanca(l)
	if la != null: la.chamada = false

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2]); var esc := c.darkened(0.55); var claro := c.lightened(0.75)
	match nome:
		"kobar_fenda":     # folhas de espaço que se fecham na linha onde ele some (e se abrem onde ele sai)
			var a := 1.0 - k
			for i in 7:
				var y := -12.0 - i * 16.0; var s := 1.0 if i % 2 == 0 else -1.0; var larg := (20.0 + 9.0 * FxEsp.h(i)) * a * a
				if larg < 2.0: continue
				FxEsp.poli(ci, PackedVector2Array([Vector2(0, y - 9.0), Vector2(s * larg, y - 2.0 * s), Vector2(0, y + 8.0)]), Color(c if i % 3 else claro, 0.5 * a + 0.2), c)
			if k < 0.7: FxEsp.r(ci, -1.0 if k < 0.35 else 0.0, -122.0 * (1.0 - k * 0.4), 3.0 if k < 0.35 else 1.0, 120.0 * (1.0 - k * 0.4), claro)
			for i in 8:
				var u := Vector2(cos(i * 0.785 + 0.3), sin(i * 0.785 + 0.3) * 0.9) * (10.0 + 46.0 * k); FxEsp.r(ci, u.x, -58.0 + u.y, 2.0 if k < 0.5 else 1.0, 1.0, claro if i % 2 else c)
		"kobar_anel":      # o chão marcado em quadros achatados, um dentro do outro
			for i in 3:
				var r := (8.0 + i * 11.0) * (0.35 + 0.65 * sqrt(k)); if k > 0.55 + i * 0.15: continue
				var q := PackedVector2Array([Vector2(-r, 0), Vector2(0, -r * 0.3), Vector2(r, 0), Vector2(0, r * 0.3)])
				for j in 4: FxEsp.lin(ci, q[j], q[(j + 1) % 4], claro if i == 0 else (c if k < 0.6 else esc), 1)
		"kobar_risco":     # a lança some (ou volta) por um risco
			var r := 26.0 * (1.0 - k); FxEsp.lin(ci, Vector2(-r * 0.7, -r), Vector2(r * 0.7, r), claro, 3 if k < 0.3 else 1); FxEsp.brilho(ci, Vector2.ZERO, int(8.0 * (1.0 - k)), c, claro)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	var caido: bool = op.estado in ["caido", "levantando", "rolando", "queda", "nocaute"]
	if e.get("tipo", "") == "kobar_lanca":
		var la := lanca(eu)
		if la == null:
			if reage == "projetil_longe": return 0.3
			if reage != "" or caido: return 0.0
			return 0.4 if dist > 105.0 and dist < 260.0 else 0.03
		if la.fase != "cravada": return 0.0
		var dl := absf(op.position.x - la.position.x)      # vem quando a lança está perto do rival (ou para fugir de um projétil)
		if reage.begins_with("projetil"): return 0.7
		return 0.0 if caido else (0.7 if dl < 72.0 else 0.06)
	if reage != "" or caido or op.no_ar(): return 0.0
	return 0.36 if dist > 88.0 and dist < float(e["alcance"]) - 8.0 else (0.08 if dist <= 88.0 else 0.0)
