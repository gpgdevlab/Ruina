extends RefCounted
## VAELOR, o herdeiro da fenda. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Corte de Energia (vaelor_corte): desce a espada e o corte se solta da lâmina, alto como ele. Perde força no fim do
##     caminho e some. A espada continua na mão.
##   Ascensão Rubra (vaelor_ascensao): sobe com a espada girando e cai agachado (antiaéreo, punível no vento).

const T := Color8(22, 8, 14)
const LAVA := [Color8(110, 18, 16), Color8(196, 40, 22), Color8(244, 92, 30), Color8(255, 166, 70), Color8(255, 236, 180)]
const CINZA := [Color8(72, 62, 72), Color8(112, 98, 106), Color8(158, 142, 146)]
## a cor da energia acompanha a roupa (mesma ordem de Skins.LISTA)
const CORES := [LAVA,
	[Color8(12, 50, 120), Color8(20, 104, 214), Color8(60, 176, 255), Color8(150, 226, 255), Color8(232, 252, 255)],
	[Color8(24, 74, 14), Color8(48, 140, 22), Color8(110, 210, 40), Color8(184, 248, 90), Color8(244, 255, 206)]]

static func _cores(l: Lutador) -> Array:
	return CORES[clampi(Skins.de(l.jogador, l.personagem), 0, CORES.size() - 1)]

# ================================================================ o corte (projétil próprio: ver main.criar_objeto)
class Corte extends Projetil:
	var foi := 0.0
	var c: Array = LAVA
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"; c = esp.get("cores", LAVA)
	func _physics_process(dt: float) -> void:
		super._physics_process(dt)
		foi = absf(position.x - x0)
		queue_redraw()
	func explodir(com_fx := true) -> void:
		if vivo and com_fx: FxEsp.tocar(get_parent(), "vaelor_brasas", position, dir, 0.35, {"c": c})
		super.explodir(com_fx)
	func _draw() -> void:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
		var cresce := clampf(0.45 + foi / 40.0, 0.45, 1.0)          # nasce do tamanho da lâmina e abre
		var fim := clampf((alcance - foi) / 45.0, 0.25, 1.0) if alcance > 0.0 else 1.0
		var r := 31.0 * cresce; var n := int(r)
		for y in range(-n, n + 1):
			var f := float(y) / r
			var lombo := sqrt(maxf(0.0, 1.0 - f * f))
			var treme := (FxEsp.h(y + 60 + int(tempo * 18.0) * 13) - 0.5) * 5.0
			var x := lombo * 15.0 - 8.0 - f * 5.0                   # tombado: a ponta de cima vai na frente
			var w := (3.0 + lombo * 9.0) * fim
			FxEsp.r(self, x - w - 5.0 + treme, y, w + 5.0, 1, c[1])
			FxEsp.r(self, x - w, y, w, 1, c[2]); FxEsp.r(self, x - w * 0.6, y, w * 0.6 + 1.0, 1, c[3])
			if lombo > 0.3: FxEsp.r(self, x - w * 0.28, y, w * 0.28 + 1.0, 1, c[4])
		var piso := -position.y                                      # o corte rasga o chão por onde passa
		for i in 13:
			var fx := -4.0 - i * 6.0
			if -fx > foi: break
			var fh := (3.0 + FxEsp.h(i + int(tempo * 16.0) * 3) * 9.0) * (1.0 - i / 13.0) * fim
			FxEsp.r(self, fx - 1, piso - fh - 1, 5, fh + 2, c[0]); FxEsp.r(self, fx, piso - fh, 3, fh, c[2]); FxEsp.r(self, fx + 1, piso - fh * 0.6, 1, fh * 0.6, c[4])
		FxEsp.r(self, -minf(foi, 84.0), piso, minf(foi, 84.0), 2, c[1]); FxEsp.r(self, -minf(foi, 40.0), piso, minf(foi, 40.0), 1, c[3])
		for i in 7:                                                 # línguas que ficam para trás
			var y2 := (FxEsp.h(i + 3) - 0.5) * r * 1.7; var v := fposmod(tempo * 3.4 + FxEsp.h(i), 1.0)
			FxEsp.r(self, -10.0 - v * 26.0, y2 - v * 4.0, 6.0 * (1.0 - v) + 1.0, 2 if v < 0.5 else 1, c[2 if v < 0.5 else 1])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var ef := l.ef
	ef["fraco"] = l.forca_esp == "fraco"
	if l.esp["tipo"] == "vaelor_corte":
		ef["fase"] = "carrega"
		Especiais._anim(l, "special", vel)
	else:
		ef["fase"] = "agacha"
		Especiais._anim(l, "ascensao", 1.35)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _corte(l) if l.esp["tipo"] == "vaelor_corte" else _ascensao(l, dt)

## a Ascensão existe para derrubar quem pula: do começo até a espada fechar a primeira volta, golpe dado do ar não o pega
static func interceptar(l: Lutador, _at: Lutador, g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	if l.esp.get("tipo", "") != "vaelor_ascensao" or not g.get("ar", false): return 0
	return 2 if l.ef.get("fase", "") == "agacha" or (l.ef.get("fase", "") == "sobe" and l.tempo_estado - float(l.ef["t_s"]) < 0.2) else 0

static func limpar(l: Lutador) -> void:
	l.boneco.vel = 1.0

# ================================================================ CORTE DE ENERGIA
static func _corte(l: Lutador) -> int:
	if l.ef["fase"] == "carrega" and l.boneco.t * l.boneco.fps >= 5.6 and l.main_ref:
		l.ef["fase"] = "solto"
		var e: Dictionary = l.esp.duplicate()
		var fraco: bool = l.ef["fraco"]
		e["classe"] = Corte; e["cores"] = _cores(l)
		e["alcance"] = float(e["alcance_fraco" if fraco else "alcance"])
		e["vel"] = float(e["vel_fraco" if fraco else "vel_forte"])
		var mao := l.posicao_osso("hand_r")
		l.main_ref.criar_objeto(l, e, Vector2(mao.x + l.olhando * 26.0, -60.0))
	return 1 if Especiais._anim_acabou(l) else 0

# ================================================================ ASCENSÃO RUBRA
static func _ascensao(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var fraco: bool = ef["fraco"]
	match ef["fase"]:
		"agacha":
			if l.boneco.t * l.boneco.fps >= 2.0:
				ef["fase"] = "sobe"; ef["t_s"] = l.tempo_estado
				l.vel = Vector2(l.olhando * (60.0 if fraco else 100.0), -(sqrt(2.0 * Lutador.GRAVIDADE * (34.0 if fraco else 60.0))))
				l.position.y = -1.0
				l.ja_acertou = false
				Especiais._seguir(l, "vaelor_giro", l, "spine_03", 0.42, {"r": 46.0, "c": _cores(l)})
				Especiais._fx(l, "vaelor_salto", Vector2(l.position.x, 0.0), 0.4, {"c": _cores(l)})
		"sobe":
			var ts := l.tempo_estado - float(ef["t_s"])
			if ts < 0.38 and Especiais._op_ok(l) and not l.ja_acertou:
				var mao := l.posicao_osso("hand_r"); var peito := l.posicao_osso("spine_03")
				var ponta := l.posicao_osso("arma")      # a lâmina inteira corta, e a volta que ela desenha em torno dele também
				var corta := [[mao.lerp(ponta, 0.5), 15.0], [ponta, 13.0]] if ts < 0.27 else []      # só subindo: na queda ela vem deitada para a frente
				l._acertar_com(Especiais._g(l), corta + [[mao, 17.0], [mao.lerp(peito, 0.5) + Vector2(l.olhando * 12.0, 0.0), 16.0],
					[peito + Vector2(l.olhando * 25.0, -4.0), 18.0], [peito + Vector2(l.olhando * -22.0, -10.0), 14.0]])
				if l.ja_acertou:
					FxEsp.tocar(Especiais._pai(l), "vaelor_talho", l.oponente.posicao_osso("spine_03"), l.olhando, 0.28, {"sobe": true, "c": _cores(l)})
			if Especiais._fisica_ar(l, dt):
				Som.tocar("golpes/pouso_" + Som.piso, 0.0, 0.05, l.position.x)
				Especiais._anim(l, "ascensao_cai", 1.0)
				ef["fase"] = "cai"; ef["t_c"] = l.tempo_estado
		"cai":
			if Especiais._anim_acabou(l): Especiais._fim(l, 0.0 if l.ja_acertou else float(l.esp.get("parado", 0.2)))
	return 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"vaelor_fumaca": _fumaca(ci, t)
		"vaelor_brasas": _brasas(ci, k, p.get("c", LAVA))
		"vaelor_talho": _talho(ci, k, p)
		"vaelor_giro": _giro(ci, t, k, float(p.get("r", 44.0)), p.get("c", LAVA))
		"vaelor_salto": _salto(ci, k, p.get("c", LAVA))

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

static func _brasas(ci: CanvasItem, k: float, c: Array) -> void:
	for i in 12:
		var a := FxEsp.h(i) * TAU; var d := (4.0 + FxEsp.h(i + 20) * 20.0) * (1.0 - pow(1.0 - k, 2.0))
		var s := 3 if k < 0.35 and i % 3 == 0 else (2 if k < 0.7 else 1)
		FxEsp.r(ci, cos(a) * d, sin(a) * d + k * k * 12.0, s, s, c[clampi(4 - int(k * 5.0), 0, 4)])

## risco curvo do corte: grosso no meio, fino nas pontas
static func _talho(ci: CanvasItem, k: float, p: Dictionary) -> void:
	var c: Array = p.get("c", LAVA)
	var g := -0.9 if p.get("sobe", false) else (0.55 if p.get("baixo", false) else -0.25)
	var n := 26
	for i in n:
		var f := float(i) / (n - 1)
		if f < k * 1.1 - 0.35 or f > k * 4.0 + 0.2: continue
		var q := Vector2((f - 0.5) * 46.0, -sin(f * PI) * 9.0).rotated(g)
		var w := maxf(1.0, sin(f * PI) * 6.0 * (1.0 - k))
		FxEsp.r(ci, q.x - w * 0.5 - 1, q.y - w * 0.5 - 1, w + 2, w + 2, c[1])
		FxEsp.r(ci, q.x - w * 0.5, q.y - w * 0.5, w, w, c[4] if k < 0.5 else c[3])

## a espada girando na subida: dois arcos opostos que fecham o círculo
static func _giro(ci: CanvasItem, t: float, k: float, r: float, c: Array) -> void:
	var larg := 1.9 * (1.0 - k * 0.7)
	for s in 2:
		var ini := -0.9 + t * 17.0 + s * PI
		for i in 34:
			var f := i / 33.0
			var a := ini - f * larg
			var rr := r - f * 5.0
			var q := Vector2(cos(a) * rr * 0.86, sin(a) * rr)
			var w := maxf(1.0, (1.0 - f) * 5.0 * (1.0 - k * 0.6))
			FxEsp.r(ci, q.x - w * 0.5, q.y - w * 0.5, w, w, c[4 if f < 0.12 else (3 if f < 0.32 else (2 if f < 0.65 else 1))])

static func _salto(ci: CanvasItem, k: float, c: Array) -> void:
	for i in 9:
		var x := (i - 4) * 5.0 * (0.7 + k * 0.6)
		var alt := (8.0 + FxEsp.h(i) * 22.0) * sin(minf(1.0, k * 1.6) * PI)
		if alt < 1.0: continue
		FxEsp.r(ci, x - 1, -alt - 1, 4, alt + 1, c[0]); FxEsp.r(ci, x, -alt, 2, alt, c[2 if i % 2 else 3])
	for i in 8:
		FxEsp.r(ci, (FxEsp.h(i + 5) - 0.5) * 60.0 * (0.4 + k), -k * 10.0 * FxEsp.h(i + 9), 3 if k < 0.5 else 2, 2, CINZA[i % 3])

# ================================================================ CPU
static func vale(_eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["caido", "levantando", "rolando"]: return 0.0
	if e.get("tipo", "") == "vaelor_corte":
		if _eu.projetil != null and is_instance_valid(_eu.projetil): return 0.0
		if reage == "projetil_longe": return 0.5
		if reage != "": return 0.0
		return 0.36 if dist > 90.0 and dist < 225.0 else 0.03
	if reage == "ar" and dist < 88.0: return 0.95
	if reage != "" or op.estado == "queda": return 0.0
	return 0.12 if dist < 58.0 else 0.0
