extends RefCounted
class_name EspQuillon
## (18/12, correção dos especiais) Quillon: Saudação, Reverência, Golpe e Mola Real (docs/especiais_reimaginados.txt).
## O modelo não tem florete, então o florete rubi é desenhado aqui, preso à mão da frente (hand_l) e apontado por
## um ângulo que a lógica do especial escolhe (0 = para a frente, positivo = para baixo). A caixa de acerto é a
## própria lâmina (segmento do punho à ponta), do tamanho do desenho.
## Leve: um nó por efeito, nada de partícula por nó; as engrenagens são uma lista desenhada num nó só (até 14).

const T := Color8(16, 8, 24)          # tinta do contorno (a mesma do FxEsp)
const FPS := 15.0                     # quadros por segundo do atlas
const LAMINA := 40.0                  # px do punho à ponta: mão 56 px + lâmina 40 + deslize 18 = ~114 px (1,8 m)
const DESLIZE := 18.0                 # avanço do corpo na estocada
const RAIO_LAMINA := 3.0              # meia espessura da caixa da lâmina (px)
const MOLA_MAX := 50.0                # altura da mola solta (px)
const MOLA_TOPO := 16.0               # altura com que ela surge sob os pés
const MOLA_COMP := 10.0               # comprimida, antes de soltar
const T_AGACHA := 0.16                # tempo comprimindo a mola (o salto é previsível, como o documento pede)

static var _shader_fantasma: Shader = null

# ================================================================ nós dos efeitos
class Fx extends Node2D:
	var tipo := ""
	var l: Lutador = null
	var t := 0.0
	var vida := -1.0
	var p := {}
	var ang := 0.0          # florete: ângulo atual (rad)
	var alvo := 0.0         # florete: ângulo pedido pela lógica
	var vang := 14.0        # florete: rad/s até o alvo
	var a := 1.0            # transparência
	var amostras := []      # florete: rastro [punho, ponta, idade] (mundo)
	var gs := []            # estouro: engrenagens
	func _process(dt: float) -> void:
		EspQuillon._passo_fx(self, dt)
	func _draw() -> void:
		EspQuillon._desenhar(self)

static func _por(l: Lutador, f: Node2D, z: int) -> void:
	f.z_index = z
	f.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	Especiais._pai(l).add_child(f)

static func _novo(l: Lutador, tipo: String, z: int, vida := -1.0) -> Fx:
	var f := Fx.new()
	f.tipo = tipo; f.l = l; f.vida = vida
	_por(l, f, z)
	return f

## florete preso à mão (some junto com o especial: entra na lista ef.fx)
static func _florete(l: Lutador, graus: float) -> Fx:
	var f := _novo(l, "florete", 23)
	f.ang = deg_to_rad(graus); f.alvo = f.ang
	f.position = _geo(l, f.ang)[0].round()
	(l.ef.get_or_add("fx", []) as Array).append(f)
	return f

static func _mirar(f: Fx, graus: float, vel := 14.0) -> void:
	if f == null or not is_instance_valid(f): return
	f.alvo = deg_to_rad(graus); f.vang = vel

## [punho, ponta, direção] no mundo: o punho fica 3 px além do pulso, na linha do antebraço
static func _geo(l: Lutador, ang: float) -> Array:
	var hl := l.posicao_osso("hand_l")
	var la := l.posicao_osso("lowerarm_l")
	var fd := hl - la
	fd = fd / fd.length() if fd.length() > 0.5 else Vector2(l.olhando, 0.0)
	var g := hl + fd * 3.0
	var d := Vector2(cos(ang) * l.olhando, sin(ang))
	return [g, g + d * LAMINA, d]

## acerto com a lâmina (uma vez por especial; zere l.ja_acertou para o próximo). Guarda o ponto em ef.t_ponto
static func _acertar_lamina(l: Lutador, g: Dictionary) -> bool:
	if l.ja_acertou or not l.controle or l.oponente == null or l.oponente.invencivel or l.oponente.estado == "nocaute":
		return false
	var f = l.ef.get("florete")
	var ang: float = f.ang if f != null and is_instance_valid(f) else 0.0
	var gp := _geo(l, ang)
	var base: Vector2 = gp[0] + (gp[2] as Vector2) * 3.0
	var ct := l.oponente.contato_seg(base, gp[1], RAIO_LAMINA)
	if ct["folga"] >= 0.0: return false
	l.ja_acertou = true
	var ponto: Vector2 = (ct["ponto_golpe"] as Vector2).lerp(ct["ponto"], 0.5)
	l.ef["t_acerto"] = l.tempo_estado; l.ef["t_ponto"] = ponto
	l.oponente.levar(l, g, ponto, l.position.x, "")
	return true

## mostrador vermelho dos três tempos, parado sobre a cabeça de onde a saudação começou (como no GIF)
static func _dial(l: Lutador) -> Fx:
	var f := _novo(l, "dial", 24)
	f.position = (l.posicao_osso("head") + Vector2(0, -30)).round()
	f.p["idx"] = 0
	return f

## chuva de engrenagens (latão e rubi); grande = faíscas vermelhas em estrela também
static func _estouro(l: Lutador, pos: Vector2, n: int, grande: bool) -> void:
	if grande: Som.esp(l, "duelo_quebra", 0.0, 0.03, pos.x)
	var f := _novo(l, "estouro", 22, 0.95)
	f.position = pos.round()
	f.p["grande"] = grande
	var sem := int(Engine.get_physics_frames()) % 97
	for i in n:
		var h1 := FxEsp.h(sem + i * 7); var h2 := FxEsp.h(sem + i * 7 + 1); var h3 := FxEsp.h(sem + i * 7 + 2)
		var ang := -PI + PI * (float(i) + 0.5) / float(n) + (h1 - 0.5) * 0.5
		var v := Vector2(cos(ang), sin(ang)) * ((70.0 + h2 * (130.0 if grande else 70.0)))
		v.x += l.olhando * 25.0
		var rr := 2 + int(h3 * 3.0)
		if grande and i % 5 == 0: rr = 5
		f.gs.append({"c": Vector2.ZERO, "v": v, "r": rr, "giro": h1 * TAU, "w": (h2 - 0.5) * 24.0, "rubi": i % 3 == 0})

## silhueta vermelha pontilhada que fica para trás na estocada (cópia do quadro atual, i = 0 a mais perto)
static func _fantasma(l: Lutador, i: int) -> void:
	var sp := l.boneco.sprite
	if sp.texture == null: return
	if _shader_fantasma == null:
		_shader_fantasma = Shader.new()
		_shader_fantasma.code = """shader_type canvas_item;
uniform vec4 cor : source_color = vec4(1.0, 0.25, 0.35, 0.8);
uniform float fase = 0.0;
void fragment() {
	vec4 c = texture(TEXTURE, UV);
	vec2 q = floor(UV / TEXTURE_PIXEL_SIZE);
	if (c.a < 0.5 || mod(q.x + q.y + fase, 2.0) < 1.0) discard;
	COLOR = vec4(cor.rgb, cor.a * COLOR.a);
}"""
	var f := _novo(l, "fantasma", l.z_index - 1, 0.2 + 0.05 * i)
	var s := Sprite2D.new()
	s.texture = sp.texture; s.centered = sp.centered; s.offset = sp.offset
	s.region_enabled = sp.region_enabled; s.region_rect = sp.region_rect
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var m := ShaderMaterial.new(); m.shader = _shader_fantasma
	var rb: Array = FxEsp.PAL["rubi"]
	m.set_shader_parameter("cor", Color(rb[2] if i > 0 else rb[3], 0.75 - 0.18 * i)); m.set_shader_parameter("fase", float(i % 2))
	s.material = m
	f.add_child(s)
	s.global_transform = sp.global_transform
	s.position.x -= l.olhando * (10.0 + 11.0 * i)

# ================================================================ Saudação, Reverência, Golpe
static func iniciar_duelo(l: Lutador) -> void:
	var ef := l.ef
	ef["fase"] = "saudacao"; ef["marca"] = l._relogio; ef["t_f"] = 0.0
	Especiais._segura(l, "block", 1.5 / FPS)            # braço da frente erguido diante do rosto (saudação)
	var f := _florete(l, -84.0)                           # lâmina em pé
	f.p["flare"] = true                                   # punho dourado brilhando
	ef["florete"] = f
	ef["q_dial"] = _dial(l)

static func duelo(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var t := l.tempo_estado - float(ef.get("t_f", 0.0))
	var f = ef.get("florete")
	var apertou := l._buf in ["jab", "direto"] and l._buf_t > float(ef.get("marca", 0.0))
	match ef["fase"]:
		"saudacao":   # 0,3 s: ergue o florete e baixa num corte curto até apontar para o oponente
			if t >= 0.13 and not ef.get("corte", false):
				ef["corte"] = true
				Especiais._solta(l); Especiais._anim(l, "jab", 1.2)
				l.boneco.t = 1.5 / FPS; l.boneco.t_max = 3.5 / FPS
				_mirar(f, 5.0, 17.0)
				if f: f.p["rastro"] = true
			if t >= 0.16 and t < 0.30 and Especiais._op_ok(l):
				if _acertar_lamina(l, Especiais._g(l, {"dano": float(l.esp.get("dano", 40.0)), "atordoa": 0.62, "empurra": 50.0, "hitstop": 0.1})):
					ef["tocou"] = true
					_estouro(l, ef["t_ponto"], 6, false)
			if t >= 0.30 and not ef.get("volta", false):
				ef["volta"] = true
				Especiais._solta(l)
				if f: f.p["rastro"] = false
			if t >= 0.24: ef["pede"] = true
			if ef.get("pede", false) and apertou and t >= 0.26:
				l._consumir()
				ef["completa"] = ef.get("tocou", false) and not Especiais._defendeu(l)
				Especiais._trocar_fase(l, "reverencia")
				Especiais._segura(l, "crouch", 0.05)            # curvatura (ver interceptar: esquiva alto e médio)
				_mirar(f, 70.0, 16.0)                           # florete baixado para o chão
				if f: f.p["rastro"] = false
			elif t >= 0.6:
				Especiais._fim(l, 0.15)
		"reverencia":
			ef["pede"] = t >= 0.08
			if ef["pede"] and apertou:
				l._consumir()
				Especiais._trocar_fase(l, "golpe")
				var completa: bool = ef.get("completa", false)
				Especiais._solta(l)
				Especiais._anim(l, "special", 2.0 if completa else 1.4)    # (v3) fente do special novo; completa sai mais rápida
				l.boneco.t = 5.5 / FPS
				l.ja_acertou = false
				ef["x0"] = l.position.x; ef["fantasmas"] = 0
				_mirar(f, 4.0, 30.0)
				if f: f.p["rastro"] = true
			elif t >= 0.5:
				Especiais._fim(l, 0.25)
		"golpe":   # estocada longa: o braço estica (quadros 7 a 9 do special v3) e só então a lâmina acerta
			ef["pede"] = false
			var completa: bool = ef.get("completa", false)
			var bt := l.boneco.t
			var k := clampf((bt - 6.0 / FPS) / (2.0 / FPS), 0.0, 1.0)
			l.position.x = float(ef["x0"]) + l.olhando * DESLIZE * (1.0 - pow(1.0 - k, 2.0)); l._limitar()
			var q := l.boneco.quadro()
			if q >= 7 and int(ef.get("fantasmas", 0)) == 0:   # rastro: três silhuetas pontilhadas atrás dele
				ef["fantasmas"] = 3
				for i in 3: _fantasma(l, i)
			if q >= 7 and q <= 9 and Especiais._op_ok(l):
				var dano := float(l.esp.get("dano_completo" if completa else "dano_golpe", 90.0))
				var g := Especiais._g(l, {"dano": dano, "atordoa": 0.6, "empurra": 210.0, "hitstop": 0.2, "derruba": completa})
				if _acertar_lamina(l, g):
					_estouro(l, ef["t_ponto"], 14 if completa else 9, true)
			if q >= 10 and f: f.p["rastro"] = false
			if bt >= 11.0 / FPS: Especiais._fim(l, 0.2)
	return 0

# ================================================================ Mola Real
static func iniciar_mola(l: Lutador) -> void:
	var ef := l.ef
	Especiais._segura(l, "crouch", 0.05)
	ef["fase"] = "agacha"
	var m := _novo(l, "mola", 20)
	m.position = Vector2(l.position.x, 0.0).round()
	m.p = {"h": 0.0, "fase": "comp", "t0": 0.0}
	ef["q_mola"] = m
	ef["florete"] = _florete(l, 35.0)

static func mola(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var f = ef.get("florete")
	var m = ef.get("q_mola")
	match ef["fase"]:
		"agacha":   # a mola surge sob os pés, levanta o Quillon e comprime
			var t := l.tempo_estado
			var h := MOLA_TOPO * clampf(t / 0.05, 0.0, 1.0)
			if t >= 0.05: h = lerpf(MOLA_TOPO, MOLA_COMP, clampf((t - 0.05) / (T_AGACHA - 0.05), 0.0, 1.0))
			l.position.y = -h
			if m and is_instance_valid(m):
				m.p["h"] = h; m.position.x = roundf(l.position.x)
			if t >= T_AGACHA:
				var dist := float(Especiais._forca(l, l.esp.get("dist_fraco", 70.0), l.esp.get("dist_forte", 135.0)))
				var tv := 0.56
				l.vel = Vector2(l.olhando * dist / tv, -Lutador.GRAVIDADE * tv * 0.5)
				ef["fase"] = "salto"
				Especiais._segura(l, "jump", 2.5 / FPS)    # pula a guarda velha (q0/q1): sai esticado, em pé na mola
				ef["t_salto"] = l.tempo_estado
				_mirar(f, -70.0, 14.0)
				if m and is_instance_valid(m):
					m.p["fase"] = "solta"; m.p["t0"] = m.t
					_estouro(l, Vector2(m.position.x, -h), 5, false)
		"salto":
			if not ef.get("solto", false) and l.tempo_estado - float(ef.get("t_salto", 0.0)) >= 0.08:
				ef["solto"] = true
				Especiais._solta(l)                     # e então encolhe as pernas (jump q3...)
			if l.vel.y > -40.0 and not ef.get("desce", false):
				ef["desce"] = true
				Especiais._segura(l, "jump_punch", 2.5 / FPS)   # braço da frente para baixo: estocada de cima
				_mirar(f, 52.0, 16.0)
				if f: f.p["rastro"] = true
			elif not ef.get("desce", false) and l.boneco.t > 3.5 / FPS:
				_mirar(f, 10.0, 8.0)
			if ef.get("desce", false) and Especiais._op_ok(l):
				var g := Especiais._g(l, {"altura": "alto", "hitstop": 0.15, "empurra": 120.0, "derruba": true})
				if _acertar_lamina(l, g):
					_estouro(l, ef["t_ponto"], 14, true)
			if Especiais._fisica_ar(l, dt):
				if f: f.p["rastro"] = false
				Especiais._segura(l, "crouch", 0.05)
				Especiais._fim(l, 0.18)
	return 0

# ================================================================ andamento dos efeitos
static func _passo_fx(f: Fx, dt: float) -> void:
	f.t += dt
	match f.tipo:
		"florete":
			if not is_instance_valid(f.l): f.queue_free(); return
			f.ang = move_toward(f.ang, f.alvo, f.vang * dt)
			var gp := _geo(f.l, f.ang)
			f.position = (gp[0] as Vector2).round()
			for s in f.amostras: s[2] += dt
			if f.p.get("rastro", false): f.amostras.push_front([gp[0], gp[1], 0.0])
			while f.amostras.size() > 9 or (not f.amostras.is_empty() and float(f.amostras.back()[2]) > 0.14):
				f.amostras.pop_back()
			if f.l.ef.get("fase", "") == "fim": f.a = maxf(0.0, f.a - dt / 0.15)
		"dial":
			var l := f.l
			var vivo: bool = is_instance_valid(l) and l.estado == "especial" and l.ef.get("q_dial") == f
			if vivo:
				f.p["idx"] = {"saudacao": 0, "reverencia": 1, "golpe": 2}.get(l.ef.get("fase", ""), f.p["idx"])
				f.p["pede"] = l.ef.get("pede", false)
				f.p["completa"] = l.ef.get("completa", false)
			else:
				f.p["pede"] = false
				f.a -= dt / 0.25
				if f.a <= 0.0: f.queue_free(); return
		"mola":
			var l := f.l
			var vivo: bool = is_instance_valid(l) and l.estado == "especial" and l.ef.get("q_mola") == f
			var h := float(f.p["h"])
			match f.p["fase"]:
				"comp":
					if not vivo: f.p["fase"] = "cai"; f.p["t0"] = f.t
				"solta":   # estica acompanhando os pés e balança
					h = move_toward(h, MOLA_MAX, 520.0 * dt)
					if f.t - float(f.p["t0"]) > 0.5: f.p["fase"] = "cai"; f.p["t0"] = f.t
				"cai":     # desaba e some
					h = move_toward(h, 8.0, 260.0 * dt)
					f.a = 1.0 - clampf((f.t - float(f.p["t0"]) - 0.12) / 0.16, 0.0, 1.0)
					if f.a <= 0.0: f.queue_free(); return
			f.p["h"] = h
		"estouro":
			if f.t >= f.vida: f.queue_free(); return
			for g in f.gs:
				g["v"].y += 330.0 * dt
				g["c"] += g["v"] * dt
				g["giro"] += g["w"] * dt
		"fantasma":
			if f.t >= f.vida: f.queue_free(); return
			f.modulate.a = 1.0 - f.t / f.vida
	f.queue_redraw()

static func _desenhar(f: Fx) -> void:
	match f.tipo:
		"florete": _d_florete(f)
		"dial": _d_dial(f)
		"mola": _d_mola(f)
		"estouro": _d_estouro(f)

# ================================================================ desenhos (pixel art: contorno escuro, poucos tons)
## florete rubi: lâmina fina com gume claro, guarda dourada em cruz (os "quillons") com gema, pomo de latão
static func _d_florete(f: Fx) -> void:
	if not is_instance_valid(f.l) or f.a <= 0.0: return
	var rb: Array = FxEsp.PAL["rubi"]; var ou: Array = FxEsp.PAL["ouro"]
	var a := f.a
	var o := f.position
	# rastro (atrás da lâmina): meia-lua pontilhada da metade de fora da lâmina + fio das pontas
	var n := f.amostras.size()
	for i in range(n - 1, 0, -1):
		var s0: Array = f.amostras[i]; var s1: Array = f.amostras[i - 1]
		var ka := a * (1.0 - float(s0[2]) / 0.14)
		var p0: Vector2 = s0[1] - o; var p1: Vector2 = s1[1] - o
		var m0: Vector2 = (s0[0] as Vector2).lerp(s0[1], 0.45) - o
		FxEsp.lin(f, m0, p0, Color(rb[2], ka * 0.55))
		FxEsp.lin(f, p0, p1, Color(rb[1], ka), 3)
		FxEsp.lin(f, p0, p1, Color(rb[3], ka), 1)
	var gp := _geo(f.l, f.ang)
	var g: Vector2 = gp[0] - o; var tip: Vector2 = gp[1] - o; var d: Vector2 = gp[2]
	var nn := Vector2(-d.y, d.x)
	var base := g + d * 3.0
	var meio := base + d * (LAMINA * 0.5)
	FxEsp.lin(f, base, tip - d, Color(T, a), 4)
	FxEsp.lin(f, base, meio, Color(T, a), 5)
	FxEsp.lin(f, base, tip - d * 2.0, Color(rb[2], a), 2)
	FxEsp.lin(f, base, meio, Color(rb[2], a), 3)
	FxEsp.lin(f, base + nn * 0.6, tip - d * 2.0, Color(rb[3], a), 1)
	FxEsp.lin(f, base + d + nn * 0.6, base + d * (LAMINA * 0.6) + nn * 0.6, Color(rb[4], a), 1)
	FxEsp.px(f, (tip - d).x, (tip - d).y, Color(rb[3], a))
	FxEsp.px(f, tip.x, tip.y, Color(rb[4], a))
	# guarda em cruz com as pontas viradas, gema rubi no centro
	var c := g + d * 1.5
	FxEsp.lin(f, c - nn * 4.0, c + nn * 4.0, Color(T, a), 3)
	FxEsp.lin(f, c - nn * 3.0, c + nn * 3.0, Color(ou[3], a), 1)
	FxEsp.px(f, (c + nn * 4.0 + d).x, (c + nn * 4.0 + d).y, Color(ou[2], a))
	FxEsp.px(f, (c - nn * 4.0 + d).x, (c - nn * 4.0 + d).y, Color(ou[2], a))
	FxEsp.px(f, c.x, c.y, Color(rb[4], a))
	var pm := g - d * 3.0
	FxEsp.r(f, pm.x - 1, pm.y - 1, 3, 3, Color(T, a)); FxEsp.px(f, pm.x, pm.y, Color(ou[3], a))
	# punho dourado na saudação: brilho em estrela e quatro faíscas girando
	if f.p.get("flare", false) and f.t < 0.24:
		var k := f.t / 0.24
		FxEsp.brilho(f, c.round(), int(2.0 + 4.0 * sin(k * PI)), Color(ou[3], a), Color(ou[4], a))
		for i in 4:
			var aa := k * 5.0 + TAU * i / 4.0
			var q := c + Vector2(cos(aa), sin(aa)) * (5.0 + k * 5.0)
			FxEsp.px(f, q.x, q.y, Color(ou[4] if i % 2 == 0 else ou[2], a * (1.0 - k * 0.5)))

## mostrador: engrenagem rubi com três marcas (os tempos), ponteiro em forma de florete; pulsa quando pede o próximo
static func _d_dial(f: Fx) -> void:
	var rb: Array = FxEsp.PAL["rubi"]; var ou: Array = FxEsp.PAL["ouro"]
	var a := clampf(f.a, 0.0, 1.0)
	var idx := int(f.p.get("idx", 0))
	var pede: bool = f.p.get("pede", false)
	var completa: bool = f.p.get("completa", false) and idx >= 2
	var giro := floorf(f.t * 8.0) * TAU / 48.0      # tique de relógio
	for i in 12:   # dentes
		var aa := giro + TAU * i / 12.0
		var q := Vector2(cos(aa), sin(aa)) * 14.5
		FxEsp.r(f, q.x - 1.5, q.y - 1.5, 3, 3, Color(T, a))
		FxEsp.r(f, q.x - 0.5, q.y - 0.5, 2, 2, Color(rb[3] if i % 2 == 0 else rb[2], a))
	var oct := PackedVector2Array()
	for i in 10: oct.append(Vector2(cos(TAU * i / 10.0), sin(TAU * i / 10.0)) * 12.0)
	FxEsp.poli(f, oct, Color(rb[0], a))
	FxEsp.anel(f, Vector2.ZERO, 12, 12, 16, Color(T, a), 0.0, 3)
	FxEsp.anel(f, Vector2.ZERO, 12, 12, 16, Color(rb[3], a), 0.0, 1)
	FxEsp.anel(f, Vector2.ZERO, 8, 8, 12, Color(rb[1], a), 0.3, 1)
	var angs := [deg_to_rad(-150.0), deg_to_rad(-90.0), deg_to_rad(-30.0)]
	for i in 3:
		var q: Vector2 = Vector2(cos(angs[i]), sin(angs[i])) * 9.5
		var cor: Color = ou[3] if i <= idx else rb[1]
		if pede and i == idx + 1 and int(f.t * 12.0) % 2 == 0: cor = ou[4]
		if completa: cor = ou[4]
		FxEsp.r(f, q.x - 1, q.y - 1, 3, 3, Color(T, a)); FxEsp.px(f, q.x, q.y, Color(cor, a))
	# ponteiro: mini florete dourado apontando para o tempo atual
	var dv := Vector2(cos(angs[mini(idx, 2)]), sin(angs[mini(idx, 2)]))
	FxEsp.lin(f, -dv * 2.0, dv * 7.0, Color(T, a), 3)
	FxEsp.lin(f, -dv * 2.0, dv * 7.0, Color(ou[3], a), 1)
	var nv := Vector2(-dv.y, dv.x)
	FxEsp.lin(f, -nv * 2.0, nv * 2.0, Color(ou[4], a), 1)
	FxEsp.px(f, 0, 0, Color(rb[4], a))
	if pede or completa:   # pulso e raios (o ritmo do próximo aperto)
		var ka := a * (0.55 + 0.45 * sin(f.t * 40.0))
		FxEsp.anel(f, Vector2.ZERO, 18, 18, 20, Color(rb[4], ka), 0.0, 1)
		for i in 8:
			var aa := TAU * i / 8.0 + 0.2
			var dd := Vector2(cos(aa), sin(aa))
			FxEsp.lin(f, dd * 20.0, dd * (23.0 + (i % 2) * 2.0), Color(rb[3], ka))

## mola de latão com quatro voltas em hélice (fio de trás escuro, da frente claro), base rebitada e prato com rubi
static func _d_mola(f: Fx) -> void:
	var lt: Array = FxEsp.PAL["latao"]; var rb: Array = FxEsp.PAL["rubi"]
	var a := f.a
	var h := float(f.p.get("h", 0.0))
	if f.p.get("fase", "") == "solta":
		h += 3.0 * sin((f.t - float(f.p["t0"])) * 34.0) * exp(-(f.t - float(f.p["t0"])) * 6.0)
	if h < 2.0: return
	var span := maxf(4.0, h - 9.0)
	var step := span / 4.0
	var rx := 13.0; var ry := 3.0
	var y0 := -4.0
	# voltas de trás (atrás das da frente)
	for i in 4:
		var yb := y0 - i * step
		var pts := PackedVector2Array()
		for s in 9:
			var u := float(s) / 8.0
			pts.append(Vector2(rx * cos(PI * u), yb - step * 0.5 - step * 0.5 * u - ry * sin(PI * u)))
		for s in 8: FxEsp.lin(f, pts[s], pts[s + 1], Color(T, a), 4)
		for s in 8: FxEsp.lin(f, pts[s], pts[s + 1], Color(lt[1], a), 2)
	for i in 4:
		var yb := y0 - i * step
		var pts := PackedVector2Array()
		for s in 9:
			var u := float(s) / 8.0
			pts.append(Vector2(-rx * cos(PI * u), yb - step * 0.5 * u + ry * sin(PI * u)))
		for s in 8: FxEsp.lin(f, pts[s], pts[s + 1], Color(T, a), 5)
		for s in 8: FxEsp.lin(f, pts[s], pts[s + 1], Color(lt[2], a), 3)
		for s in 8: FxEsp.lin(f, pts[s] + Vector2(0, -1), pts[s + 1] + Vector2(0, -1), Color(lt[3], a), 1)
		for s in range(1, 4): FxEsp.lin(f, pts[s] + Vector2(0, -1), pts[s + 1] + Vector2(0, -1), Color(lt[4], a), 1)
	# base rebitada
	FxEsp.r(f, -16, -4, 32, 4, Color(T, a)); FxEsp.r(f, -15, -3, 30, 2, Color(lt[2], a)); FxEsp.r(f, -15, -3, 30, 1, Color(lt[3], a))
	FxEsp.px(f, -12, -2, Color(T, a)); FxEsp.px(f, 12, -2, Color(T, a)); FxEsp.px(f, 0, -2, Color(T, a))
	# prato de cima com o rubi
	var yt := -roundf(h)
	FxEsp.r(f, -14, yt - 1, 28, 5, Color(T, a)); FxEsp.r(f, -13, yt, 26, 3, Color(lt[2], a)); FxEsp.r(f, -13, yt, 26, 1, Color(lt[4], a))
	FxEsp.r(f, -2, yt - 1, 5, 4, Color(T, a)); FxEsp.r(f, -1, yt, 3, 2, Color(rb[2], a)); FxEsp.px(f, -1, yt, Color(rb[4], a))

static func _engrenagem(ci: CanvasItem, c: Vector2, rr: int, giro: float, pal: Array, a: float) -> void:
	var nd := 6 if rr < 4 else 8
	for j in nd:
		var aa := giro + TAU * j / nd
		var q := c + Vector2(cos(aa), sin(aa)) * (rr + 1.0)
		FxEsp.r(ci, q.x - 1, q.y - 1, 2, 2, Color(T, a))
		FxEsp.px(ci, q.x, q.y, Color(pal[3], a))
	var oc := PackedVector2Array()
	for j in 8: oc.append(c + Vector2(cos(giro + TAU * j / 8.0), sin(giro + TAU * j / 8.0)) * rr)
	FxEsp.poli(ci, oc, Color(pal[2], a), Color(T, a))
	FxEsp.px(ci, c.x - rr * 0.4, c.y - rr * 0.4, Color(pal[4], a))
	if rr >= 4: FxEsp.r(ci, c.x - 1, c.y - 1, 2, 2, Color(T, a))
	else: FxEsp.px(ci, c.x, c.y, Color(T, a))

static func _d_estouro(f: Fx) -> void:
	var rb: Array = FxEsp.PAL["rubi"]; var lt: Array = FxEsp.PAL["latao"]
	var a := 1.0 - clampf((f.t - (f.vida - 0.25)) / 0.25, 0.0, 1.0)
	if f.p.get("grande", false) and f.t < 0.2:   # estrela de faíscas vermelhas no ponto do acerto
		var k := f.t / 0.2
		for i in 8:
			var aa := TAU * i / 8.0 + 0.2
			var dd := Vector2(cos(aa), sin(aa))
			FxEsp.lin(f, dd * (3.0 + k * 8.0), dd * (7.0 + k * 14.0 + (i % 2) * 4.0), Color(rb[4] if i % 2 else rb[3], 1.0 - k), 1)
		FxEsp.brilho(f, Vector2.ZERO, int(5.0 - k * 3.0), Color(rb[3], 1.0 - k), Color(rb[4], 1.0 - k))
	for g in f.gs:
		_engrenagem(f, (g["c"] as Vector2).round(), int(g["r"]), float(g["giro"]), rb if g["rubi"] else lt, a)
