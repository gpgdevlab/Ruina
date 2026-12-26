extends RefCounted
class_name EspPeregrino
## O PEREGRINO IMÓVEL, preso no meio de um passo (chefe). Ninguém vê ele se mexer: ou está num lugar, ou já está no outro.
##   Passo (nó filho do lutador): anda aos saltos, some no meio do arranque, deixa flocos parados no ar à volta dele e guarda onde esteve e com quanta vida.
##   A volta: uma vez por luta, com pouca vida, refaz o caminho de trás para a frente e recupera a vida daquela hora.
##   Passo Adiante (peregrino_passo): ↓ ↘ → + soco. Vira a ampulheta e some; a silhueta de neve se enche onde ele vai estar (fraco: na frente do rival;
##     forte: nas costas) e, cheia, é ele com o golpe já dado.
##   Passos Que Faltam (peregrino_passos): ↓ ↙ ← + soco. Pegadas saem andando sozinhas até o rival. Pular uma delas basta.

const FUNDO := Color8(26, 38, 74)
const COR := [Color8(58, 84, 132), Color8(132, 172, 214), Color8(196, 228, 246), Color8(246, 252, 255)]
const AREIA := [Color8(236, 156, 52), Color8(255, 220, 120)]
const ECO := preload("res://shaders/eco_ilvar.gdshader")
const VOLTA := {"tipo": "peregrino_volta", "nome": "A Hora de Antes", "espera_uso": 0.0}

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])

static func tinta(c: Color) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = ECO
	m.set_shader_parameter("escuro", COR[0].lerp(c, 0.12)); m.set_shader_parameter("meio", COR[1].lerp(c, 0.2)); m.set_shader_parameter("claro", COR[3]); return m

# ================================================================ o vulto: um quadro dele feito de neve
class Vulto extends Node2D:
	var sp := Sprite2D.new()
	var dura := 0.34
	var t := 0.0
	var enche := false         # false: desmancha; true: enche e espera quem o criou apagar
	var m: ShaderMaterial
	static func de(l: Lutador, x: float, olhando: int, q: Dictionary, dura_: float, enche_: bool) -> Vulto:
		var v := Vulto.new(); v.dura = dura_; v.enche = enche_; v.position = Vector2(roundf(x), l.position.y); v.z_index = 7
		v.m = EspPeregrino.tinta(EspPeregrino.cor(l)); v.sp.centered = false; v.sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; v.sp.material = v.m
		v.sp.texture = q["tex"]; v.sp.offset = Vector2(-q["origem"]); v.sp.scale.x = float(olhando); v.add_child(v.sp); Especiais._pai(l).add_child(v); v._process(0.0); return v
	func _process(dt: float) -> void:
		t += dt; var k := clampf(t / dura, 0.0, 1.0); m.set_shader_parameter("solido", lerpf(0.30, 1.0, k * k) if enche else 0.85 * (1.0 - k)); m.set_shader_parameter("t", floorf(t * 16.0) * 0.06); m.set_shader_parameter("bate", 0.7 if enche and k > 0.78 else 0.0)
		if t >= dura and not enche: queue_free(); return
		queue_redraw()
	func _draw() -> void:
		if enche:      # neve do chão que sobe para dentro da forma
			for i in 14:
				var k := fmod(t * 1.7 + FxEsp.h(i), 1.0); var a := FxEsp.h(i + 20) * TAU; var p := Vector2(cos(a) * lerpf(52.0, 12.0, k), lerpf(-2.0, -30.0 - 70.0 * FxEsp.h(i + 40), k)); FxEsp.r(self, p.x, p.y, 2 if i % 3 == 0 else 1, 1, EspPeregrino.COR[3] if i % 2 else EspPeregrino.COR[2])
			var kk := clampf(t / dura, 0.0, 1.0); FxEsp.anel(self, Vector2.ZERO, lerpf(44.0, 20.0, kk), lerpf(9.0, 4.0, kk), 26, EspPeregrino.COR[3] if kk > 0.78 else EspPeregrino.COR[1], 0.0, 1)
		else:          # desmancha e a neve cai reta
			for i in 12:
				var p := Vector2((FxEsp.h(i) - 0.5) * 44.0, -100.0 * FxEsp.h(i + 9)); p.y = minf(0.0, p.y + 210.0 * t * t + 14.0 * t); FxEsp.r(self, p.x, p.y, 2 if i % 4 == 0 else 1, 1, EspPeregrino.COR[2 + i % 2])

static func quadro(l: Lutador, acao := "", i := 0) -> Dictionary:
	var a: Dictionary = l.boneco.anim() if acao == "" else l.boneco.anim_de(acao); var qs: Array = a["quadros"]
	return qs[l.boneco.quadro() if acao == "" else i]

# ================================================================ o jeito dele de andar
class Passo extends Node:
	var l: Lutador
	var fila: Array = []       # [hora, x, vida]
	var hora := 0.0
	var usou := false          # a volta é uma por luta
	var pe := 0                # qual pé está no ar
	var espera := 0.0
	var ant := ""
	var flocos: Flocos

	func _ready() -> void:
		flocos = Flocos.new(); flocos.l = l; Especiais._pai(l).add_child.call_deferred(flocos)

	func _physics_process(dt: float) -> void:
		espera = maxf(0.0, espera - dt)
		if not l.controle: fila.clear(); _alfa(1.0); return
		if l.congelado > 0.0: return
		hora += dt; fila.append([hora, l.position.x, l.vida]); var d: Dictionary = l.dados["volta"]
		while float(fila[0][0]) < hora - float(d["s"]): fila.pop_front()
		if l.estado == "andando": _anda()
		_some_no_arranque()
		if not usou and l.vida > 0.0 and l.vida <= float(d["marca"]) * l.vida_max and l.estado in ["atordoado", "parado", "andando", "agachado", "pouso", "defendendo"] and l.position.y >= 0.0: _volta()

	func _anda() -> void:
		var frente := l.boneco.nome == "walk_fwd"; var p: Dictionary = l.dados["passo"]
		if espera <= 0.0:
			espera = float(p["cada"]) * (2.0 if l.lento_t > 0.0 else 1.0); pe = 1 - pe; Vulto.de(l, l.position.x, l.olhando, EspPeregrino.quadro(l), 0.26, false)
			l.position.x += l.olhando * (float(p["frente"]) if frente else -float(p["tras"])); l._limitar(); Som.esp(l, "peregrino_estala", 0.0, 0.08, l.position.x)
		l.boneco.ir((0.5 if pe == 0 else 4.5) / l.boneco.fps)      # dois quadros parados: um pé, o outro pé

	## no arranque só se vê de onde saiu e onde chegou
	func _some_no_arranque() -> void:
		if l.estado == "arranque":
			if ant != "arranque": Vulto.de(l, l.position.x, l.olhando, EspPeregrino.quadro(l), 0.36, false); Som.esp(l, "peregrino_estala", 0.0, 0.05, l.position.x)
			_alfa(0.0 if l.tempo_estado < l.duracao_estado * 0.72 else 1.0)
		elif ant == "arranque": _alfa(1.0)
		ant = l.estado

	func _alfa(a: float) -> void:
		if l.oculto: return
		l.boneco.pivo.visible = a > 0.5; l.sombra.modulate.a = a

	func _volta() -> void:
		var d: Dictionary = l.dados["volta"]; usou = true; var ate := l.vida
		for q in fila: ate = maxf(ate, float(q[2]))
		var e := EspPeregrino.VOLTA.duplicate(); e["_vida0"] = l.vida; e["_vida1"] = minf(ate, l.vida + float(d["ganha"]) * l.vida_max); e["_fila"] = fila.duplicate()
		l.esp = e; l.estado = "especial"; l.tempo_estado = 0.0; l.agachado = false; l.golpe = {}; l.golpe_nome = "especial"; l.lancado = true; l.ja_acertou = true; l.empurrao = 0.0; l.sofridos = 0; l._n_especial += 1; l.ef = {"fase": "vira"}
		l.invencivel = true; l.boneco.t_max = -1.0; l._virar_pro_oponente(); l.tocar("peregrino_volta", 1.0, true); l.flash = 0.8; Som.esp(l, "peregrino_volta"); l.aviso_luta.emit(l, "VOLTOU NO TEMPO")

static func passo_de(l: Lutador) -> Passo: return l.get_node_or_null("Passo") as Passo

static func preparar(l: Lutador) -> void:
	var p := Passo.new(); p.l = l; p.name = "Passo"; l.add_child.call_deferred(p)

## os flocos da noite em que ele parou: não caem enquanto ele está perto; quando ele vai embora, lembram de cair
class Flocos extends Node2D:
	const N := 16
	var l: Lutador
	var f: Array = []          # [posição, caindo há]
	func _ready() -> void:
		z_index = 6
		for i in N: f.append([_novo(i), -1.0])
	func _novo(i: int) -> Vector2:
		var x := l.position.x if is_instance_valid(l) else 0.0; return Vector2(x + (FxEsp.h(i + int(x)) - 0.5) * 150.0, -8.0 - 130.0 * FxEsp.h(i * 3 + 7)).round()
	func _process(dt: float) -> void:
		if not is_instance_valid(l): queue_free(); return
		for i in N:
			var q: Array = f[i]
			if q[1] < 0.0 and absf(q[0].x - l.position.x) > 84.0: q[1] = 0.0
			if q[1] >= 0.0:
				q[1] += dt; q[0] += Vector2(sin(q[1] * 5.0 + i) * 9.0, 30.0 + 22.0 * FxEsp.h(i)) * dt
				if q[0].y >= 0.0: f[i] = [_novo(i + int(q[1] * 97.0)), -1.0]
		queue_redraw()
	func _draw() -> void:
		for i in N:
			var p: Vector2 = (f[i][0] as Vector2).round(); var c: Color = EspPeregrino.COR[3] if i % 3 else EspPeregrino.COR[2]
			if i % 4 == 0: FxEsp.r(self, p.x - 1, p.y, 3, 1, c); FxEsp.r(self, p.x, p.y - 1, 1, 3, c)
			else: FxEsp.r(self, p.x, p.y, 1, 1, c)

# ================================================================ as pegadas
class Pegadas extends Projetil:
	const BATE := 0.06         # cada passo só machuca no instante em que pisa
	const FICA := 1.5
	var marcas: Array = []     # [x, hora]
	var cada := 0.12
	var anda := 0.0
	var pegou := false
	var c: Color
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspPeregrino.cor(dono_ as Lutador); var fraco: bool = esp.get("_forca", "forte") == "fraco"; cada = float(esp["cada_fraco" if fraco else "cada_forte"]); alcance = float(esp["alcance_fraco" if fraco else "alcance_forte"]); fase = "voo"; z_index = 3; _pisa()
	func ativo() -> bool: return vivo and fase == "voo" and not pegou and t_fase < BATE and _round_valendo()
	func pode_anular() -> bool: return vivo and fase == "voo"
	func voador() -> bool: return fase == "voo"
	func ameaca() -> bool: return fase == "voo"
	func origem_x(alvo: Node2D) -> float: return alvo.position.x - dir * 20.0
	func apos_acerto(_alvo: Node2D) -> void: pegou = true; _acaba()
	func explodir(_fx := true) -> void: _acaba()
	func _acaba() -> void:
		if fase == "voo": fase = "fica"; t_fase = 0.0
	func _pisa() -> void:
		marcas.append([position.x, tempo]); t_fase = 0.0; Som.esp(dono, "peregrino_passos_pisa", 0.0, 0.09, position.x)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		tempo += dt; t_fase += dt
		if fase == "voo":
			if not _round_valendo(): _acaba()
			elif t_fase >= cada:
				if anda >= alcance or absf(position.x) > (dono as Lutador).limite_x: _acaba()
				else: position.x += dir * float(esp["pulo"]); anda += float(esp["pulo"]); _pisa()
		elif t_fase > FICA: vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		for i in marcas.size():
			var x: float = float(marcas[i][0]) - position.x; var t: float = tempo - float(marcas[i][1]); var y := -1.0 + 3.0 * (i % 2)
			if fase == "fica" and t_fase > FICA * 0.5 and int(t_fase * 18.0 + i) % 2 == 0: continue
			# a marca no gelo: borda de neve, sola e salto fundos
			FxEsp.poli(self, _para(x, y, [[-9, -3], [-3, -4], [6, -4], [12, -2], [12, 1], [6, 3], [-9, 3]]), EspPeregrino.COR[2], EspPeregrino.COR[3])
			FxEsp.poli(self, _para(x, y, [[-1, -2], [6, -2], [9, 0], [6, 1], [-1, 1]]), FUNDO); FxEsp.poli(self, _para(x, y, [[-7, -2], [-3, -2], [-3, 1], [-7, 1]]), FUNDO)
			if t < 0.42: _bota(x, y, t / 0.42, i, c)
	func _para(x: float, y: float, L: Array) -> PackedVector2Array:
		var r := PackedVector2Array()
		for q in L: r.append(Vector2(roundf(x + dir * float(q[0])), roundf(y + float(q[1]))))
		return r
	## o pé que ninguém vê: a neve pula na forma da bota, desmancha de cima para baixo
	func _bota(x: float, y: float, k: float, i: int, c_: Color) -> void:
		for a in 17:
			var alto := a * 2.0; var de := -7.0 if a > 1 else -8.0; var ate := 12.0 - 1.2 * a if a < 5 else 4.0 + 0.12 * a; var solido := clampf(1.5 - k * 1.7 - a / 19.0, 0.0, 1.0); var q := de
			while q < ate:
				if FxEsp.h(i * 131 + a * 17 + int(q)) < solido: FxEsp.r(self, x + dir * q - (2.0 if dir < 0 else 0.0), y - 2.0 - alto - 5.0 * k * a / 17.0, 2, 2, EspPeregrino.COR[3] if q > ate - 4.0 or a in [5, 6] else (c_ if (a + int(q)) % 3 else EspPeregrino.COR[1]))
				q += 2.0
		for j in 14:      # e espirra dos dois lados
			var v := Vector2((j - 6.5) * 13.0, -60.0 - 60.0 * FxEsp.h(i * 7 + j)); var p := Vector2(x, y) + v * k * 0.42 + Vector2(0, 230.0 * k * k * 0.176); FxEsp.r(self, p.x, minf(p.y, y), 3 if j % 3 == 0 else 2, 2 if k < 0.5 else 1, EspPeregrino.COR[3] if j % 2 else c_)
		if k < 0.45: FxEsp.anel(self, Vector2(x, y), 10.0 + 46.0 * k, 3.0 + 10.0 * k, 22, EspPeregrino.COR[3], 0.0, 1)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 100.0
	if l.esp["tipo"] == "peregrino_passos":
		l.ef["fase"] = "abre"
		if l.ia: l.forca_esp = "fraco" if d < 130.0 else "forte"
		Especiais._anim(l, "peregrino_passos", vel); return
	l.ef["fase"] = "vira"
	if l.ia: l.forca_esp = "fraco" if randf() < 0.45 else "forte"
	Especiais._anim(l, "special", 1.15)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	match l.esp["tipo"]:
		"peregrino_passos":
			if ef["fase"] == "abre" and q >= 5.0 and l.main_ref:
				ef["fase"] = "foi"; l.lancado = true; var e: Dictionary = l.esp.duplicate(); e["classe"] = Pegadas; l.main_ref.criar_objeto(l, e, Vector2(l.position.x + l.olhando * 44.0, 0.0)); FxEsp.tocar(Especiais._pai(l), "peregrino_finca", l.position + Vector2(l.olhando * 35.0, 0), l.olhando, 0.3, {"cor": cor(l)})
			return 1 if Especiais._anim_acabou(l) else 0
		"peregrino_volta": return _voltando(l, dt)
	match ef["fase"]:
		"vira":
			if q >= 5.0: _parte(l)
		"longe":
			ef["t"] += dt
			if ef["t"] >= float(ef["aviso"]): _chega(l)
		"chega":
			if q < 1.6: Especiais._bater(l, Especiais._g(l, {"raio": 0.16}), ["arma", "hand_l"], 11.0)
			return 1 if Especiais._anim_acabou(l) else 0
	return 0

static func _parte(l: Lutador) -> void:
	var ef := l.ef; var fraco := l.forca_esp == "fraco"; Vulto.de(l, l.position.x, l.olhando, quadro(l), 0.4, false); Especiais._sumir(l)
	var o := l.oponente; var lado := float(Especiais._lado_op(l)); var x := l.position.x + lado * 110.0
	if o:
		x = o.position.x - lado * float(l.esp["longe"]) * (1.0 if fraco else -1.0)
		if absf(x) > l.limite_x - 2.0: x = o.position.x - lado * float(l.esp["longe"])      # rival na parede: não cabe nas costas dele
	x = clampf(x, -l.limite_x, l.limite_x); var vira := (1 if o.position.x > x else -1) if o else l.olhando
	ef["fase"] = "longe"; ef["t"] = 0.0; ef["aviso"] = float(l.esp["aviso_fraco" if fraco else "aviso_forte"]); ef["x"] = x; ef["vira"] = vira; ef["vulto"] = Vulto.de(l, x, vira, quadro(l, "peregrino_chega", 0), ef["aviso"], true)
	l.position.x = x; Som.esp(l, "peregrino_passo_neve", 0.0, 0.03, x)      # já está lá, sem corpo: a câmera acompanha

static func _chega(l: Lutador) -> void:
	var ef := l.ef; _apaga(l); Especiais._aparecer(l); l.position.x = float(ef["x"]); l.olhando = int(ef["vira"]); l.boneco.olhando = l.olhando; ef["fase"] = "chega"; l.lancado = true
	Especiais._anim(l, "peregrino_chega", 1.0); FxEsp.tocar(Especiais._pai(l), "peregrino_estoura", l.position + Vector2(0, -50), l.olhando, 0.36, {"cor": cor(l)}); Som.esp(l, "peregrino_passo_chega", 0.0, 0.03, l.position.x)

## a volta: a ampulheta vira, ele refaz o caminho de trás para a frente e a vida sobe junto
static func _voltando(l: Lutador, dt: float) -> int:
	var ef := l.ef; var fila: Array = l.esp["_fila"]; var v0 := float(l.esp["_vida0"]); var v1 := float(l.esp["_vida1"]); l.boneco.vel = 0.0 if ef["fase"] == "volta" else 1.0
	if ef["fase"] == "vira":
		if l.tempo_estado >= 0.26: ef["fase"] = "volta"; ef["k"] = 0.0; ef["n"] = 0
		return 0
	if ef["fase"] == "volta":
		ef["k"] = minf(1.0, float(ef["k"]) + dt / 0.5); var k: float = ef["k"]; ef["n"] += 1
		if not fila.is_empty():
			var x := float(fila[int((1.0 - k) * (fila.size() - 1))][1])
			if int(ef["n"]) % 5 == 0 and absf(x - l.position.x) > 8.0: Vulto.de(l, l.position.x, l.olhando, quadro(l), 0.3, false); l.position.x = x; l._limitar(); l._virar_pro_oponente()
		l.vida = maxf(l.vida, lerpf(v0, v1, k))
		if int(ef["n"]) % 6 == 1: FxEsp.tocar(Especiais._pai(l), "peregrino_areia", l.position + Vector2(0, -60), l.olhando, 0.3, {})
		if k >= 1.0: ef["fase"] = "fim"; ef["t"] = l.tempo_estado; l.invencivel = false; l._virar_pro_oponente(); Som.esp(l, "peregrino_volta_fim"); FxEsp.tocar(Especiais._pai(l), "peregrino_estoura", l.position + Vector2(0, -50), l.olhando, 0.36, {"cor": cor(l)})
		return 0
	return 1 if l.tempo_estado - float(ef["t"]) > 0.12 else 0

static func _apaga(l: Lutador) -> void:
	var v = l.ef.get("vulto")
	if is_instance_valid(v): v.queue_free()

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0

static func limpar(l: Lutador) -> void:
	_apaga(l)
	if l.esp.get("tipo", "") == "peregrino_volta": l.invencivel = false; l.boneco.vel = 1.0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2])
	match nome:
		"peregrino_finca":     # o cajado bate e o gelo racha em volta
			for i in 7:
				var a := -PI + PI * i / 6.0; var d := Vector2(cos(a), sin(a) * 0.32); FxEsp.lin(ci, (d * 4.0).round(), (d * (10.0 + 24.0 * minf(1.0, k * 2.5))).round(), COR[3] if k < 0.4 else c, 1)
			for i in 8:
				var d := Vector2.from_angle(-PI * FxEsp.h(i)); var o := d * (50.0 + 60.0 * FxEsp.h(i + 9)) * t + Vector2(0, 260.0 * t * t); FxEsp.r(ci, o.x, minf(o.y, 0.0), 2 if i % 3 == 0 else 1, 1, COR[3])
		"peregrino_estoura":   # a casca de neve se abre de uma vez
			for i in 18:
				var d := Vector2.from_angle(TAU * FxEsp.h(i)); var o := Vector2(d.x * 16.0, d.y * 46.0) + d * (80.0 + 90.0 * FxEsp.h(i + 20)) * t + Vector2(0, 160.0 * t * t)
				if k > 0.6 and i % 2: continue
				var s := 4.0 * (1.0 - k) + 1.0; FxEsp.poli(ci, PackedVector2Array([o + Vector2(-s, 0).rotated(i), o + Vector2(0, -s * 0.8).rotated(i), o + Vector2(s, s * 0.3).rotated(i)]), COR[3] if i % 3 else c)
		"peregrino_areia":     # a areia da ampulheta sobe
			for i in 10: FxEsp.r(ci, (FxEsp.h(i) - 0.5) * 34.0, 46.0 - 100.0 * (k + 0.5 * FxEsp.h(i + 12)), 1, 3, AREIA[i % 2])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado == "nocaute" or reage != "": return 0.0
	if e.get("tipo", "") == "peregrino_passos":
		if is_instance_valid(eu.projetil): return 0.0
		return 0.24 if dist > 90.0 else 0.04
	if op.estado in ["caido", "queda", "levantando"]: return 0.12
	return 0.26 if dist > 100.0 else 0.06
