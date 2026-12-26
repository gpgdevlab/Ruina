extends RefCounted
class_name EspAster
## ASTER, o cartógrafo. Ele não some: anda por um caminho que não existia até ele riscar.
##   Rota Impossível (aster_rota): ↓ ↘ → + soco. A lâmina risca uma rota no ar e ele passa por ela de ponta a ponta, cortando quem ela toca.
##     Fraco: curta e baixa, dá para pular. Forte: longa, sobe no meio, dá para agachar embaixo. Sai do outro lado, de costas: defendida, é castigo.
##   Ponto de Retorno (aster_ponto): ↓ ↙ ← + soco. Marca o chão (fraco: ali; forte: adiante). De novo, volta para a marca de onde estiver:
##     solto, no ar ou no meio de um golpe que encostou. Corta o que estiver no caminho e quem estiver em cima da marca.

const COR := [Color8(120, 42, 40), Color8(226, 106, 82), Color8(255, 164, 122), Color8(255, 238, 212)]
const LATAO := [Color8(92, 58, 26), Color8(196, 142, 62), Color8(250, 214, 128)]
const TINTA := Color8(18, 40, 60)
const ECO := preload("res://shaders/eco_ilvar.gdshader")
const PASSA := [0.13, 0.19]    # tempo para percorrer a rota: curta, longa
const PEITO := -56.0           # altura do corpo que segue a linha

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])

static func marca(l: Lutador) -> Marca:
	return l.armadilha as Marca if is_instance_valid(l.armadilha) and l.armadilha is Marca and l.armadilha.fase != "apaga" else null

## o comando do Ponto de Retorno também vale no ar e depois de qualquer golpe que encostou, desde que a marca esteja no chão
static func pode_voltar(l: Lutador, k: int) -> bool:
	return k >= 0 and k < l.especiais.size() and l.especiais[k].get("tipo", "") == "aster_ponto" and marca(l) != null

# ================================================================ a rota: curva que passa por todos os pontos marcados
static func curva(p: PackedVector2Array, n := 72) -> PackedVector2Array:
	var r := PackedVector2Array(); var m := p.size() - 1
	for i in n + 1:
		var u := float(i) / n * m; var k := mini(int(u), m - 1)
		r.append(p[k].cubic_interpolate(p[k + 1], p[maxi(k - 1, 0)], p[mini(k + 2, m)], u - k).round())
	return r
static func em(c: PackedVector2Array, u: float) -> Vector2:
	var x := clampf(u, 0.0, 1.0) * (c.size() - 1); var k := mini(int(x), c.size() - 2); return c[k].lerp(c[k + 1], x - k)

class Rota extends Node2D:
	var c: PackedVector2Array      # a linha, no mundo
	var marcos: PackedVector2Array
	var cor: Color
	var risca := 0.0               # até onde já foi riscada
	var passou := -1.0             # até onde ele já passou
	var fim := -1.0
	var sinal := 1
	func _ready() -> void: z_index = 11
	func _process(dt: float) -> void:
		if fim >= 0.0:
			fim += dt
			if fim > 0.42: queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var claro := cor.lightened(0.7); var esc := cor.darkened(0.6); var n := c.size() - 1; var ate := int(risca * n); var k := clampf(fim / 0.42, 0.0, 1.0)
		# já percorrida: uma fenda fina de ponta afiada, com o céu do mapa dentro. Abre atrás dele e se fecha da saída para a chegada
		var alto := PackedVector2Array(); var baixo := PackedVector2Array(); var v := int(clampf(passou, 0.0, 1.0) * n)
		if v > 2:
			for i in v + 1:
				var u := float(i) / v; var w := pow(u, 0.7) * sin(PI * clampf(u, 0.0, 1.0)) * 6.5 * (1.0 - smoothstep(u * 0.55, u * 0.55 + 0.45, k)); var d := (c[mini(i + 1, n)] - c[maxi(i - 1, 0)]).orthogonal().normalized(); d *= -signf(d.y) if d.y != 0.0 else 1.0
				alto.append((c[i] + d * w).round()); baixo.append((c[i] - d * w * 0.45).round())
			for i in v: for g: PackedVector2Array in [alto, baixo]: FxEsp.lin(self, g[i], g[i + 1], esc, 3)
			for i in v:
				var a := alto[i]; var b := baixo[i]; var a2 := alto[i + 1]; var b2 := baixo[i + 1]; var m := maxi(1, int(maxf(absf(a2.x - a.x), absf(a2.y - a.y))))
				for q in m: var t := (q + 0.5) / m; var x := a.lerp(a2, t); var y := b.lerp(b2, t); FxEsp.lin(self, x, y, EspAster.TINTA, 2)
			for i in v:
				if alto[i].distance_to(baixo[i]) > 1.5: FxEsp.lin(self, baixo[i], baixo[i + 1], cor, 1)
				if k < 0.9: FxEsp.lin(self, alto[i], alto[i + 1], claro if k < 0.55 else cor, 1)
				if i % 8 == 3 and alto[i].distance_to(baixo[i]) > 5.0: var p := alto[i].lerp(baixo[i], 0.3 + 0.5 * FxEsp.h(i)).round(); FxEsp.r(self, p.x, p.y, 1.0, 1.0, EspAster.LATAO[2])
		if fim < 0.0:              # por percorrer: tracejada como num mapa, com contorno para aparecer em palco claro
			for passo_ in 2:
				for i in range(maxi(v, 0), ate):
					if i % 3 == 2: continue
					FxEsp.lin(self, c[i], c[i + 1], esc if passo_ == 0 else claro, 4 if passo_ == 0 else 2)
		if k > 0.5: return
		for i in marcos.size():    # os marcos: losango de latão que acende quando ele passa
			var u := float(i) / (marcos.size() - 1)
			if u > risca + 0.01: continue
			var a := 5.0 if u <= passou else 4.0; var p := marcos[i]
			FxEsp.poli(self, PackedVector2Array([p + Vector2(-a, 0), p + Vector2(0, -a), p + Vector2(a, 0), p + Vector2(0, a)]), claro if u <= passou else EspAster.LATAO[1], EspAster.LATAO[0])
			if u > passou: FxEsp.r(self, p.x - 1.0, p.y - 1.0, 2.0, 2.0, EspAster.LATAO[2])
		if passou < 0.0 and risca < 1.0 and ate > 0:      # a ponta que risca solta lascas
			for i in 4: var h := FxEsp.h(i + int(risca * 40.0)); FxEsp.r(self, c[ate].x + (h - 0.5) * 14.0, c[ate].y + (FxEsp.h(i + 7) - 0.5) * 14.0, 2.0, 1.0, claro)

static func _rota(l: Lutador, pts: PackedVector2Array) -> Rota:
	var r := Rota.new(); r.marcos = pts; r.c = curva(pts); r.cor = cor(l); r.sinal = l.olhando; Especiais._pai(l).add_child(r); return r

# ================================================================ quem passa pela rota deixa o próprio traço em alguns pontos dela
class Traco extends Node2D:
	var sp := Sprite2D.new(); var m := ShaderMaterial.new(); var t := 0.0
	static func de(l: Lutador, p: Vector2) -> void:
		var v := Traco.new(); v.position = p.round(); v.z_index = 7; var c := EspAster.cor(l); var qs: Array = l.boneco.anim()["quadros"]; var q: Dictionary = qs[l.boneco.quadro()]
		v.m.shader = EspAster.ECO; v.m.set_shader_parameter("escuro", c.darkened(0.7)); v.m.set_shader_parameter("meio", c); v.m.set_shader_parameter("claro", c.lightened(0.75)); v.sp.material = v.m
		v.sp.centered = false; v.sp.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; v.sp.texture = q["tex"]; v.sp.offset = Vector2(-q["origem"]); v.sp.scale.x = float(l.olhando)
		v.add_child(v.sp); Especiais._pai(l).add_child(v); v._process(0.0)
	func _process(dt: float) -> void:
		t += dt; var k := t / 0.3; m.set_shader_parameter("solido", 0.8 * (1.0 - k)); m.set_shader_parameter("t", floorf(t * 16.0) * 0.06); m.set_shader_parameter("bate", 0.3)
		if k >= 1.0: queue_free()

# ================================================================ a marca no chão: uma rosa dos ventos cujo ponteiro sempre aponta para ele
class Marca extends Projetil:
	var c: Color
	var ang := 0.0
	var chamada := false       # ele já está vindo: não expira
	var de := 0.0              # de onde a marca corre até o lugar (só na forte)
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); var l := dono_ as Lutador; c = EspAster.cor(l); z_index = 3; fase = "abre"; de = position.x
		if esp.get("_forca", "forte") != "fraco": position.x += dir * float(esp["longe_forte"])
		position.x = roundf(clampf(position.x, -l.limite_x, l.limite_x)); de -= position.x; ang = -PI * 0.5; Som.esp(l, "aster_ponto_abre", 0.0, 0.03, position.x)
	func ativo() -> bool: return false
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return false
	func explodir(_fx := true) -> void: _apaga()
	func _apaga() -> void:
		if fase != "apaga": fase = "apaga"; t_fase = 0.0
	func _physics_process(dt: float) -> void:
		if not vivo: return
		t_fase += dt
		match fase:
			"abre":
				if t_fase >= 0.22: fase = "fica"; t_fase = 0.0
			"fica":
				if not _round_valendo(): _apaga()
				elif not chamada and t_fase >= float(esp["fica"]): _apaga(); Som.esp(dono, "aster_ponto_fim", 0.0, 0.03, position.x)
			"apaga":
				if t_fase > 0.24: vivo = false; queue_free(); return
		if is_instance_valid(dono):      # o ponteiro tem inércia: passa um pouco do ponto e volta
			var d: float = (dono as Node2D).position.x - position.x; ang = lerp_angle(ang, 0.0 if d > 9.0 else (PI if d < -9.0 else -PI * 0.5), 1.0 - exp(-9.0 * dt))
		queue_redraw()
	func _draw() -> void:
		var claro := c.lightened(0.7); var esc := c.darkened(0.62); var k := clampf(t_fase / 0.22, 0.0, 1.0) if fase == "abre" else (1.0 - clampf(t_fase / 0.24, 0.0, 1.0) if fase == "apaga" else 1.0)
		if fase == "abre" and absf(de) > 4.0: for i in 10: FxEsp.r(self, de * (1.0 - k) + signf(de) * i * 6.0, -1.0, 4.0, 1.0, claro if i < 3 else c)      # a linha corre pelo chão até o ponto
		var resta := float(esp["fica"]) - t_fase
		if fase == "fica" and resta < 1.0 and not chamada and int(t_fase * 14.0) % 2 == 0: return
		var rx := roundf(25.0 * k); var ry := roundf(7.0 * k)
		if rx < 3.0: return
		_disco(rx + 1.0, ry + 1.0, TINTA); _disco(rx - 1.0, ry - 1.0, esc.lerp(TINTA, 0.55))
		FxEsp.anel(self, Vector2(0, 0), rx, ry, 30, LATAO[1]); FxEsp.anel(self, Vector2(0, 0), rx * 0.62, ry * 0.62, 20, c)
		for i in 8:                # rosa dos ventos: quatro pontas compridas e quatro curtas
			var a := i * PI / 4.0; var d := Vector2(cos(a) * rx, sin(a) * ry) * (0.95 if i % 2 == 0 else 0.55); var o := Vector2(-sin(a) * 3.0, cos(a) * 1.5)
			FxEsp.poli(self, PackedVector2Array([-o, d, o]), LATAO[2] if i % 2 == 0 else LATAO[1])
		var p := Vector2(cos(ang) * (rx - 3.0), sin(ang) * (ry - 1.0)); FxEsp.lin(self, -p * 0.4, p, claro, 3); FxEsp.lin(self, Vector2.ZERO, p, Color.WHITE, 1); FxEsp.r(self, -2.0, -2.0, 4.0, 3.0, LATAO[0])
		if fase != "fica": return
		# em pé sobre a marca, três arcos finos que se cruzam: é a altura por onde ele volta. Cada volta do arco é um tempo que passa
		var cheio := clampf(resta / float(esp["fica"]), 0.0, 1.0)
		for i in 3:
			var r := 7.0 + i * 6.0; var n := 14
			for j in n:
				var u := float(j) / n
				if u > cheio or (j + int(t_fase * 8.0) + i * 3) % 5 == 0: continue
				var a := PI + PI * u; FxEsp.r(self, cos(a) * r, -2.0 + sin(a) * r * 1.5, 1.0, 1.0, claro if i == 1 else c)
	func _disco(rx: float, ry: float, cr: Color) -> void:
		for y in range(-int(ry), int(ry) + 1): var w := roundf(rx * sqrt(maxf(0.0, 1.0 - pow(y / (ry + 0.5), 2.0)))); FxEsp.r(self, -w, y, w * 2.0, 1.0, cr)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 120.0; var ef := l.ef
	if l.esp["tipo"] == "aster_ponto":
		var m := marca(l)
		if m != null:
			m.chamada = true; l.boneco.t_max = -1.0; var x := m.position.x; ef["x1"] = x; ef["marca"] = m
			var a := l.position + Vector2(0, PEITO); var b := Vector2(x, PEITO); var alto := -clampf(absf(x - a.x) * 0.24, 10.0, 46.0); var lado := signf(b.x - a.x) if absf(b.x - a.x) > 1.0 else float(l.olhando)
			ef["rota"] = _rota(l, PackedVector2Array([a, a.lerp(b, 0.3) + Vector2(-lado * 6.0, alto * 0.8), a.lerp(b, 0.72) + Vector2(lado * 8.0, alto), b])); ef["rota"].risca = 1.0
			if absf(x - l.position.x) > 6.0: l.olhando = int(lado); l.boneco.olhando = l.olhando
			Som.esp(l, "aster_ponto_volta", 0.0, 0.03, l.position.x); Especiais._anim(l, "special", 0.0); l.boneco.t = 7.2 / l.boneco.fps; _parte(l, clampf(absf(x - l.position.x) / 1500.0, 0.09, 0.2)); return
		if l.ia: l.forca_esp = "fraco"
		ef["fase"] = "marca"; Especiais._anim(l, "aster_marca", 1.45); return
	if l.ia: l.forca_esp = "fraco" if d < 92.0 else "forte"
	var forte := l.forca_esp != "fraco"; var x1 := l.position.x + l.olhando * float(l.esp["alcance" if forte else "alcance_fraco"]); var op := l.oponente
	if op and op.position.y > -20.0 and absf(x1 - op.position.x) < 46.0:      # sairia dentro do rival: vai até o outro lado dele, se houver chão
		x1 = op.position.x + l.olhando * 46.0
		if absf(x1) > l.limite_x: x1 = op.position.x - l.olhando * 46.0
	x1 = clampf(x1, -l.limite_x, l.limite_x)
	ef["x1"] = x1; ef["fase"] = "risca"; var a := l.position + Vector2(l.olhando * 16.0, PEITO); var dx := x1 - a.x
	# nada de linha reta: a curta serpenteia baixo, a longa desce, sobe e desce de novo
	var pts := PackedVector2Array([a, a + Vector2(dx * 0.3, 16), a + Vector2(dx * 0.62, -4), a + Vector2(dx, 10)]) if not forte else PackedVector2Array([a, a + Vector2(dx * 0.17, 8), a + Vector2(dx * 0.36, -48), a + Vector2(dx * 0.70, -52), a + Vector2(dx * 0.90, -8), a + Vector2(dx, 6)])
	ef["rota"] = _rota(l, pts); Especiais._anim(l, "special", vel)

## daqui em diante ele anda pela linha
static func _parte(l: Lutador, dura: float) -> void:
	var ef := l.ef; ef["fase"] = "passa"; ef["t"] = 0.0; ef["dura"] = dura; ef["p0"] = l.position; ef["n"] = 0; ef["u"] = 0.0; l.lancado = true; l.ja_acertou = false; l.vel = Vector2.ZERO
	l.oculto = true; l.invencivel = true; Traco.de(l, l.position)
	FxEsp.tocar(Especiais._pai(l), "aster_sai", l.position + Vector2(0, PEITO), l.olhando, 0.26, {"cor": cor(l)})

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps; var ponto: bool = l.esp["tipo"] == "aster_ponto"
	match ef["fase"]:
		"marca":
			if q >= 5.0 and not l.lancado:
				l.lancado = true
				if l.main_ref: var e: Dictionary = l.esp.duplicate(); e["classe"] = Marca; l.main_ref.criar_objeto(l, e, Vector2(l.position.x + l.olhando * 14.0, 0.0))
				l.espera_uso[l.esp_i] = 0.35      # a volta fica livre quase na hora; a espera de verdade vem depois dela
		"risca":
			if is_instance_valid(ef["rota"]): ef["rota"].risca = clampf((q - 1.5) / 4.0, 0.0, 1.0)
			if q >= 6.0:
				l.boneco.t = 7.2 / l.boneco.fps; l.boneco.t_max = l.boneco.t; _parte(l, PASSA[0 if l.forca_esp == "fraco" else 1]); return 0
			return 0
		"passa":
			ef["t"] += dt; var u := clampf(float(ef["t"]) / float(ef["dura"]), 0.0, 1.0); var r: Rota = ef["rota"] if is_instance_valid(ef["rota"]) else null; var p0: Vector2 = ef["p0"]
			var v := em(r.c, u) if r else Vector2(float(ef["x1"]), PEITO)
			l.position = Vector2(lerpf(p0.x, float(ef["x1"]), u), minf(0.0, v.y - PEITO) if u < 1.0 else 0.0)
			if r: r.passou = u
			if int(u * 4.0) > int(ef["n"]) and u < 1.0: ef["n"] = int(u * 4.0); Traco.de(l, l.position)
			if r and l.oponente and not l.ja_acertou:      # corta quem a linha toca, no pedaço percorrido neste quadro. Conta como vindo de onde ele partiu
				var a := em(r.c, float(ef["u"])); var ct := l.oponente.contato_seg(a, v, 9.0)
				if ct["folga"] < 0.0: _corta(l, v, p0.x)
			ef["u"] = u
			if u < 1.0: return 0
			_chega(l, ponto); return 0
		"chega":
			if ponto and q >= 1.0 and q < 5.0 and not l.ja_acertou: Especiais._bater(l, Especiais._g(l), ["arma", "arma_l"], 14.0)
	return 1 if Especiais._anim_acabou(l) else 0

static func _corta(l: Lutador, ponto: Vector2, de_x: float) -> void:
	var op := l.oponente
	if not l.controle or op.invencivel or op.oculto or op.estado in ["nocaute", "caido", "levantando", "rolando"]: return
	l.ja_acertou = true; var g := Especiais._g(l)
	if l.esp["tipo"] == "aster_ponto": g["empurra"] = 40.0
	op.levar(l, g, Vector2(op.position.x, ponto.y), de_x, "")
	FxEsp.tocar(Especiais._pai(l), "aster_corte", Vector2(op.position.x, ponto.y), l.olhando, 0.3, {"cor": cor(l)})

static func _chega(l: Lutador, ponto: bool) -> void:
	var ef := l.ef; l.oculto = false; l.invencivel = false; l.position = Vector2(float(ef["x1"]), 0.0); l._limitar(); ef["fase"] = "chega"; l.boneco.t_max = -1.0
	if is_instance_valid(ef["rota"]): ef["rota"].passou = 1.0; ef["rota"].fim = 0.0
	if ponto:
		var m = ef.get("marca"); l.espera_uso[l.esp_i] = float(l.esp["espera_volta"]); l._virar_pro_oponente(); l.boneco.olhando = l.olhando
		if is_instance_valid(m): m._apaga()
		FxEsp.tocar(Especiais._pai(l), "aster_chega", l.position, l.olhando, 0.34, {"cor": cor(l)}, 9); Som.esp(l, "aster_ponto_corta", 0.0, 0.03, l.position.x); Especiais._anim(l, "aster_volta", 1.2)
	else: Especiais._anim(l, "special", 1.25); l.boneco.t = 8.0 / l.boneco.fps

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0

static func limpar(l: Lutador) -> void:
	var ef := l.ef; l.boneco.t_max = -1.0
	if ef.has("rota") and is_instance_valid(ef["rota"]) and ef["rota"].fim < 0.0: ef["rota"].fim = 0.0
	if is_instance_valid(ef.get("marca")) and ef["marca"].fase == "fica": ef["marca"].chamada = false
	if ef.get("fase", "") == "passa": l.position.y = 0.0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2]); var claro := c.lightened(0.7); var esc := c.darkened(0.6)
	match nome:
		"aster_sai":       # onde ele entra na linha: um compasso abre e some
			var r := 6.0 + 24.0 * sqrt(k); FxEsp.anel_tracejado(ci, Vector2.ZERO, r * 0.45, r, 18, claro if k < 0.4 else c, k * 1.4)
			for i in 6: var d := Vector2.from_angle(i * 1.047 + 0.4) * r; FxEsp.lin(ci, d * 0.7, d, LATAO[2] if i % 2 else LATAO[1], 1)
		"aster_corte":     # a meia-lua do corte, com a borda escura e o fio claro
			var a := 1.0 - k
			for passo_ in 2:       # borda escura, depois o corpo da lua, em tiras (cheia no meio, fina nas pontas)
				for s in [-1.0, 1.0]:
					for i in 44:
						var g := -1.25 + 2.5 * (i + 0.5) / 44.0; var larg := maxf(1.0, roundf(9.0 * a * cos(g * 1.2))); var o := Vector2(cos(g) * 25.0 * s, sin(g) * 30.0 + s * 5.0)
						if passo_ == 0: FxEsp.r(ci, minf(o.x, o.x - s * larg) - 1.0, o.y - 2.0, larg + 2.0, 4.0, esc)
						else: FxEsp.r(ci, minf(o.x, o.x - s * larg), o.y - 1.0, larg, 2.0, claro if k < 0.35 else c)
			if k < 0.5: FxEsp.brilho(ci, Vector2.ZERO, int(10.0 * a), c, claro.lightened(0.5))
		"aster_chega":     # os três arcos da marca se abrem em volta dele
			for i in 3:
				var r := (14.0 + i * 13.0) * (0.4 + 0.6 * sqrt(k)); var n := 16
				if k > 0.45 + i * 0.2: continue
				for j in n: var g := PI + PI * (j + 0.5) / n; FxEsp.r(ci, cos(g) * r, sin(g) * r * 1.5, 2.0 if k < 0.4 else 1.0, 2.0, claro if i == 1 else (c if k < 0.5 else esc))
			for i in 10: var d := (FxEsp.h(i) - 0.5) * 2.0; FxEsp.r(ci, d * (10.0 + 46.0 * k), -3.0 * FxEsp.h(i + 5) - 18.0 * k * (1.0 - k), 2.0, 1.0, LATAO[2] if i % 2 else claro)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	var caido: bool = op.estado in ["caido", "levantando", "rolando", "queda", "nocaute"]
	if e.get("tipo", "") == "aster_ponto":
		var m := marca(eu)
		if m == null: return 0.0 if reage != "" else (0.4 if caido and dist > 40.0 else (0.22 if dist > 110.0 else 0.0))      # marca quando tem tempo
		var dm := absf(m.position.x - op.position.x); var entre := (m.position.x - op.position.x) * (eu.position.x - op.position.x) < 0.0
		if reage.begins_with("projetil"): return 0.6
		return 0.0 if caido else (0.62 if dm < 44.0 or (entre and dist < 80.0) else 0.05)
	if reage == "projetil": return 0.45
	if reage != "" or caido: return 0.0
	return 0.34 if dist > 80.0 and dist < float(e["alcance"]) - 16.0 else (0.05 if dist <= 80.0 else 0.0)
