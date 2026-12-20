extends RefCounted
## VAELOR, o herdeiro da fenda. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Lâmina Arremessada (vaelor_lamina): a meia-lua sai girando pelo alto e volta por baixo, para a mão. Acerta uma vez em
##     cada caminho. Enquanto ela voa ele está de mãos vazias e parado: se apanhar, ela se desfaz e volta para a mão.
##   Ascensão Rubra (vaelor_ascensao): sobe com a lâmina girando e cai agachado (antiaéreo, punível no vento).

const T := Color8(22, 8, 14)
const LAVA := [Color8(110, 18, 16), Color8(196, 40, 22), Color8(244, 92, 30), Color8(255, 166, 70), Color8(255, 236, 180)]
const VID := [Color8(14, 38, 30), Color8(30, 78, 54), Color8(74, 140, 92)]
const CINZA := [Color8(72, 62, 72), Color8(112, 98, 106), Color8(158, 142, 146)]
const FOTO := "res://assets/vaelor/pixel/lamina.png"

# ================================================================ a lâmina no ar (projétil próprio: ver main.criar_objeto)
class Lamina extends Projetil:
	var t_ida := 0.46
	var gira := 0.0
	var y0 := 0.0
	var pegou := {"voo": false, "retorno": false}
	var rastro: Array = []
	var foto: Texture2D

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "lamina"; fase = "voo"
		caixa_base = Rect2(-15, -15, 30, 30); caixa = caixa_base
		t_ida = float(esp["t_voo"]); y0 = position.y
		anula = true; foto = load(String(esp.get("foto", FOTO)))

	func ativo() -> bool:
		return vivo and fase in ["voo", "retorno"] and not pegou[fase] and _round_valendo()

	## um projétil do outro lado não destrói a lâmina, mas a manda de volta mais cedo
	func pode_anular() -> bool:
		return vivo and fase == "voo" and _round_valendo()

	func voador() -> bool:
		return false

	## defende-se sempre do lado do Vaelor (a volta vem de trás, mas não troca o lado da defesa)
	func origem_x(_alvo: Node2D) -> float:
		return dono.position.x if is_instance_valid(dono) else position.x

	func apos_acerto(_alvo: Node2D) -> void:
		pegou[fase] = true
		congelado = 0.05
		FxEsp.tocar(get_parent(), "vaelor_talho", position, dir, 0.24, {"baixo": fase == "retorno"})

	func explodir(com_fx := true) -> void:
		if not vivo: return
		if com_fx and fase == "voo" and _round_valendo():
			_vira()
			return
		vivo = false
		if com_fx: FxEsp.tocar(get_parent(), "vaelor_brasas", position, dir, 0.35, {})
		queue_free()

	func _vira() -> void:
		fase = "retorno"; t_fase = 0.0
		x0 = position.x; y0 = position.y
		golpe["dano"] = float(esp.get("dano_volta", 48.0))
		Som.tocar("ar_forte", -8.0, 0.05)

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		if not _round_valendo() or _dono_golpeado(): explodir(fase != "voo"); if vivo: vivo = false; queue_free()
		if not vivo: return
		tempo += dt; t_fase += dt; gira += dt
		rastro.push_front(position)
		if rastro.size() > 7: rastro.pop_back()
		if fase == "voo":
			var k := clampf(t_fase / t_ida, 0.0, 1.0)
			position.x = x0 + dir * alcance * (1.0 - pow(1.0 - k, 1.8))
			position.y = y0 - sin(k * PI) * 10.0
			if k >= 1.0 and t_fase >= t_ida + 0.07: _vira()
		else:
			var mao: Vector2 = dono.posicao_osso("hand_r")
			var k2 := clampf(t_fase / (t_ida + 0.06), 0.0, 1.0)
			var e := pow(k2, 1.7)
			position.x = lerpf(x0, mao.x, e)
			position.y = lerpf(y0, mao.y, e) + sin(k2 * PI) * 30.0      # volta por baixo: pega quem agachou
			if k2 >= 1.0: vivo = false; queue_free()
		queue_redraw()

	func _draw() -> void:
		# rastro de brasa: pedaços cada vez menores nas posições anteriores
		for i in range(rastro.size() - 1, 0, -1):
			var q: Vector2 = (rastro[i] as Vector2) - position
			var r := 11.0 - i * 1.4
			var a := gira * 26.0 - i * 0.7
			for s in [0.0, PI]:
				var p: Vector2 = q + Vector2(cos(a + s), sin(a + s)) * r
				FxEsp.r(self, p.x - 1, p.y - 1, 3 if i < 4 else 2, 3 if i < 4 else 2, LAVA[clampi(4 - i / 2, 0, 4)])
		if foto == null: return
		var passo_g := floorf(gira * 26.0 / (PI / 6.0)) * (PI / 6.0)       # giro em degraus: continua pixel art
		draw_set_transform(Vector2.ZERO, passo_g * dir, Vector2(dir, 1))
		draw_texture(foto, -(foto.get_size() * 0.5).round())
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## a lâmina da roupa que ele está usando
static func _foto(l: Lutador) -> String:
	var i := Skins.de(l.jogador, l.personagem)
	var c := "res://assets/vaelor/pixel/skins/%s/lamina.png" % Skins.LISTA["VAELOR"][i][0]
	return c if i > 0 and ResourceLoader.exists(c) else FOTO

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var ef := l.ef
	ef["fraco"] = l.forca_esp == "fraco"
	if l.esp["tipo"] == "vaelor_lamina":
		ef["fase"] = "carrega"
		Especiais._anim(l, "special", vel)
	else:
		ef["fase"] = "agacha"
		Especiais._anim(l, "ascensao", 1.35)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _lamina(l) if l.esp["tipo"] == "vaelor_lamina" else _ascensao(l, dt)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	var o = l.ef.get("lam")
	if o != null and is_instance_valid(o) and o.vivo:      # apanhou de mãos vazias: a lâmina se desfaz em brasa e reaparece na mão
		FxEsp.tocar(Especiais._pai(l), "vaelor_brasas", o.position, 1, 0.35, {})
		o.vivo = false; o.queue_free()
		Especiais._fx(l, "vaelor_brasas", l.posicao_osso("hand_r"), 0.3, {})
	l.boneco.vel = 1.0

# ================================================================ LÂMINA ARREMESSADA
static func _lamina(l: Lutador) -> int:
	var ef := l.ef
	match ef["fase"]:
		"carrega":
			if l.boneco.t * l.boneco.fps >= 5.5 and l.main_ref:
				var e: Dictionary = l.esp.duplicate()
				var fraco: bool = ef["fraco"]
				e["classe"] = Lamina; e["foto"] = _foto(l)
				e["alcance"] = float(e["alcance_fraco" if fraco else "alcance"])
				e["t_voo"] = float(e["t_ida_fraco" if fraco else "t_ida"])
				var mao := l.posicao_osso("hand_r")
				ef["lam"] = l.main_ref.criar_objeto(l, e, Vector2(mao.x + l.olhando * 8.0, mao.y))
				ef["fase"] = "voando"
				Especiais._anim(l, "lamina_vai", 1.0)
				Som.tocar("ar_forte", -3.0, 0.05); Som.tocar("especial", -9.0, 0.1)
		"voando":
			if l.boneco.pedido == "lamina_vai" and Especiais._anim_acabou(l): Especiais._anim(l, "lamina_espera", 1.0)
			var o = ef.get("lam")
			if o == null or not is_instance_valid(o) or not o.vivo:
				ef["fase"] = "pega"
				Especiais._anim(l, "lamina_pega", 1.25)
				Som.tocar("golpe_fraco_pedra", -8.0, 0.05)
				Especiais._fx(l, "vaelor_brasas", l.posicao_osso("hand_r"), 0.25, {})
		"pega":
			if Especiais._anim_acabou(l): return 1
	return 0

# ================================================================ ASCENSÃO RUBRA
static func _ascensao(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var fraco: bool = ef["fraco"]
	match ef["fase"]:
		"agacha":
			if l.boneco.t * l.boneco.fps >= 2.0:
				ef["fase"] = "sobe"; ef["t_s"] = l.tempo_estado
				l.vel = Vector2(l.olhando * (50.0 if fraco else 85.0), -(sqrt(2.0 * Lutador.GRAVIDADE * (34.0 if fraco else 60.0))))
				l.position.y = -1.0
				l.ja_acertou = false
				Especiais._seguir(l, "vaelor_giro", l, "spine_03", 0.42, {"r": 44.0})
				Especiais._fx(l, "vaelor_salto", Vector2(l.position.x, 0.0), 0.4, {})
				Som.tocar("ar_forte", -1.0, 0.05); Som.tocar("golpe_fraco_magia", -8.0, 0.05)
		"sobe":
			var ts := l.tempo_estado - float(ef["t_s"])
			if ts < 0.34 and Especiais._op_ok(l) and not l.ja_acertou:
				var mao := l.posicao_osso("hand_r"); var peito := l.posicao_osso("spine_03")
				l._acertar_com(Especiais._g(l), [[mao, 17.0], [mao.lerp(peito, 0.5) + Vector2(l.olhando * 12.0, 0.0), 16.0], [peito + Vector2(l.olhando * 22.0, -8.0), 14.0]])
				if l.ja_acertou:
					FxEsp.tocar(Especiais._pai(l), "vaelor_talho", l.oponente.posicao_osso("spine_03"), l.olhando, 0.28, {"sobe": true})
			if Especiais._fisica_ar(l, dt):
				Som.tocar("pouso", -4.0, 0.05)
				Especiais._anim(l, "ascensao_cai", 1.0)
				ef["fase"] = "cai"; ef["t_c"] = l.tempo_estado
		"cai":
			if Especiais._anim_acabou(l): Especiais._fim(l, 0.0 if l.ja_acertou else float(l.esp.get("parado", 0.2)))
	return 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"vaelor_fumaca": _fumaca(ci, t)
		"vaelor_brasas": _brasas(ci, k)
		"vaelor_talho": _talho(ci, k, p)
		"vaelor_giro": _giro(ci, t, k, float(p.get("r", 44.0)))
		"vaelor_salto": _salto(ci, k)

## fumaça da cratera: três bolotas de pixel que sobem, abrem e somem, com uma fagulha de vez em quando
static func _fumaca(ci: CanvasItem, t: float) -> void:
	for i in 4:
		var ph := fposmod(t * 0.75 + i * 0.25, 1.0)
		var x := -1.0 - ph * 9.0 + sin(t * 2.0 + i * 2.1) * 1.5
		var y := -17.0 - ph * 18.0
		var s := 2.0 + floorf(sin(ph * PI) * 3.4)
		var c: Color = CINZA[1 if ph < 0.45 else 0]; c.a = 0.75 if ph < 0.7 else 0.4
		FxEsp.r(ci, x - s * 0.5, y, s + 1.0, s, c)
		if ph < 0.4: FxEsp.r(ci, x - s * 0.5 + 1.0, y, s - 1.0, 1.0, CINZA[2])
	var f := fposmod(t * 1.3, 1.0)
	if f < 0.5: FxEsp.px(ci, 1.0 - f * 8.0, -16.0 - f * 20.0, LAVA[3 if f < 0.25 else 2])

static func _brasas(ci: CanvasItem, k: float) -> void:
	for i in 12:
		var a := FxEsp.h(i) * TAU; var d := (4.0 + FxEsp.h(i + 20) * 20.0) * (1.0 - pow(1.0 - k, 2.0))
		var s := 3 if k < 0.35 and i % 3 == 0 else (2 if k < 0.7 else 1)
		FxEsp.r(ci, cos(a) * d, sin(a) * d + k * k * 12.0, s, s, LAVA[clampi(4 - int(k * 5.0), 0, 4)])
	for i in 4:
		if k < 0.6: FxEsp.r(ci, (i - 1.5) * 5.0 * (0.5 + k), -2.0 - k * 8.0 + i % 2 * 3, 2, 3, VID[1 + i % 2])

## risco curvo do corte: grosso no meio, fino nas pontas
static func _talho(ci: CanvasItem, k: float, p: Dictionary) -> void:
	var g := -0.9 if p.get("sobe", false) else (0.55 if p.get("baixo", false) else -0.25)
	var n := 26
	for i in n:
		var f := float(i) / (n - 1)
		if f < k * 1.1 - 0.35 or f > k * 4.0 + 0.2: continue
		var q := Vector2((f - 0.5) * 46.0, -sin(f * PI) * 9.0).rotated(g)
		var w := maxf(1.0, sin(f * PI) * 6.0 * (1.0 - k))
		FxEsp.r(ci, q.x - w * 0.5 - 1, q.y - w * 0.5 - 1, w + 2, w + 2, LAVA[1])
		FxEsp.r(ci, q.x - w * 0.5, q.y - w * 0.5, w, w, LAVA[4] if k < 0.5 else LAVA[3])

## a lâmina girando na subida: dois arcos opostos que fecham o círculo
static func _giro(ci: CanvasItem, t: float, k: float, r: float) -> void:
	var larg := 1.9 * (1.0 - k * 0.7)
	for s in 2:
		var ini := -0.9 + t * 17.0 + s * PI
		for i in 34:
			var f := i / 33.0
			var a := ini - f * larg
			var rr := r - f * 5.0
			var q := Vector2(cos(a) * rr * 0.86, sin(a) * rr)
			var w := maxf(1.0, (1.0 - f) * 5.0 * (1.0 - k * 0.6))
			FxEsp.r(ci, q.x - w * 0.5, q.y - w * 0.5, w, w, LAVA[4 if f < 0.12 else (3 if f < 0.32 else (2 if f < 0.65 else 1))])

static func _salto(ci: CanvasItem, k: float) -> void:
	for i in 9:
		var x := (i - 4) * 5.0 * (0.7 + k * 0.6)
		var alt := (8.0 + FxEsp.h(i) * 22.0) * sin(minf(1.0, k * 1.6) * PI)
		if alt < 1.0: continue
		FxEsp.r(ci, x - 1, -alt - 1, 4, alt + 1, LAVA[0]); FxEsp.r(ci, x, -alt, 2, alt, LAVA[2 if i % 2 else 3])
	for i in 8:
		FxEsp.r(ci, (FxEsp.h(i + 5) - 0.5) * 60.0 * (0.4 + k), -k * 10.0 * FxEsp.h(i + 9), 3 if k < 0.5 else 2, 2, CINZA[i % 3])

# ================================================================ CPU
static func vale(_eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["caido", "levantando"]: return 0.0
	if e.get("tipo", "") == "vaelor_lamina":
		if reage == "projetil_longe": return 0.35
		if reage != "": return 0.0
		return 0.36 if dist > 90.0 and dist < 225.0 else 0.03
	if reage == "ar" and dist < 88.0: return 0.95
	if reage != "" or op.estado == "queda": return 0.0
	return 0.12 if dist < 58.0 else 0.0
