extends RefCounted
class_name EspHexagor
## HEXAGOR, o guerreiro montado com seis feras (grifo, pantera, aurilo, abissal, brasenho e caudalume).
##   Punho Aurilo (hexagor_punho): ↓ ↘ → + soco. O punho se solta, voa mordendo e volta em forma de luz. Fraco vai
##     perto, forte vai longe. Enquanto o punho está fora ele não pode fazer nada: errar de longe custa caro.
##   Lâmina dos Seis (hexagor_lamina): ↓ ↙ ← + soco. A luz das seis feras entra na espada, que cresce e desce inteira.
## Cada roupa tem a sua luz (LUZES) e o seu punho (skins/<roupa>/punho.png); tempo, alcance e dano são os mesmos.

const FERAS := [Color8(248, 204, 96), Color8(255, 132, 220), Color8(204, 216, 236), Color8(120, 240, 255), Color8(255, 146, 38), Color8(228, 52, 180)]
const LUZ := [Color8(60, 28, 130), Color8(138, 72, 240), Color8(200, 144, 255), Color8(250, 240, 255)]
const LUZES := {      # roupa -> [contorno, corpo, claro, miolo]; quem não está aqui usa LUZ
	"furtivo": [Color8(8, 60, 32), Color8(24, 140, 72), Color8(80, 232, 140), Color8(226, 255, 234)],
	"fossil": [Color8(84, 34, 8), Color8(208, 96, 16), Color8(255, 176, 48), Color8(255, 244, 200)],
	"enxame": [Color8(72, 8, 34), Color8(196, 28, 56), Color8(255, 88, 84), Color8(255, 226, 214)],
	"mare": [Color8(10, 52, 92), Color8(32, 144, 192), Color8(112, 232, 248), Color8(240, 255, 255)],
	"hidra": [Color8(92, 20, 10), Color8(224, 72, 8), Color8(255, 164, 40), Color8(255, 248, 190)],
}
## em que quadro da entrada cada peça encaixa, e em que osso (igual a CHEGA em golpes_hexagor.py)
const ENCAIXES := [[4, "thigh_r"], [6, "thigh_l"], [8, "upperarm_l"], [10, "upperarm_r"], [12, "spine_01"], [18, "arma"]]
## o mesmo para a transformação da abertura (CENA e CABECA em transforma.py)
const ENCAIXES_T := [[27, "spine_03"], [32, "thigh_r"], [35, "thigh_l"], [38, "upperarm_l"], [42, "upperarm_r"], [45, "spine_01"], [49, "head"]]
const ALCANCE_LAMINA := 128.0    # da mão até a ponta da lâmina de luz (px); quando desce, o chão corta o que sobra
const T_BATE := 0.14             # quanto tempo a lâmina acerta depois de descer (s)

static func luz_de(l: Lutador) -> Array:
	return LUZES.get(Skins.id_de(l.jogador, l.personagem), LUZ)

static func _tremer(l: Lutador, t: float, f: int) -> void:
	if l.main_ref:
		l.main_ref.tremor = maxf(l.main_ref.tremor, t); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, f)

# ================================================================ o punho que voa
class Punho extends Projetil:
	var tex: Texture2D
	var luz: Array = EspHexagor.LUZ
	var y0 := 0.0

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"   # voador: barreiras seguram e projéteis se chocam com ele
		y0 = position.y
		var l := dono_ as Lutador
		luz = EspHexagor.luz_de(l)
		var meu := "res://assets/hexagor/pixel/skins/%s/punho.png" % Skins.id_de(l.jogador, l.personagem)
		tex = load(meu if ResourceLoader.exists(meu) else "res://assets/hexagor/pixel/punho.png")

	func _physics_process(dt: float) -> void:
		super._physics_process(dt)
		# sai do ombro e desce até o peito: quem está agachado também leva
		position.y = lerpf(y0, -62.0, clampf(absf(position.x - x0) / 90.0, 0.0, 1.0))
		queue_redraw()

	func explodir(com_fx := true) -> void:
		if vivo and com_fx:
			FxEsp.tocar(get_parent(), "hexagor_mordida", position + Vector2(dir * 12, 0), dir, 0.26, {"luz": luz})
			if is_instance_valid(dono):   # o punho se desfaz e volta voando como luz
				FxEsp.tocar(get_parent(), "hexagor_volta", position, 1, 0.3, {"luz": luz, "ate": dono.posicao_osso("lowerarm_l") - position})
		super.explodir(com_fx)

	func _draw() -> void:
		var q := int(tempo * 30.0)
		for i in 9:      # jato do foguete: some para trás
			var larg := 7.0 - i * 0.7
			var x := -dir * (17.0 + i * 5.0)
			var y := 3.0 + (FxEsp.h(i * 3 + q) - 0.5) * 4.0
			if i > 5 and (i + q) % 2 == 0: continue
			FxEsp.r(self, x - 3, y - larg * 0.5, 6, larg, luz[3] if i < 2 else (luz[2] if i < 5 else luz[1]))
		if tex:
			draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
			draw_texture(tex, -(tex.get_size() * Vector2(0.5, 0.62)).round())
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ especiais
static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	l.ef["luz"] = luz_de(l)
	if l.esp["tipo"] == "hexagor_punho":
		l.ef["fase"] = "mira"
		Especiais._anim(l, "special", vel)
		return
	var v := float(l.esp["vel_fraco" if l.ef["fraco"] else "vel_forte"])
	l.ef["fase"] = "carrega"
	l.ja_acertou = false
	Especiais._anim(l, "lamina", v)
	var sobe := _quadro_evento(l, "lamina") / v
	Especiais._seguir(l, "hexagor_carga", l, "hand_r", sobe, {"l": l, "dur": sobe})
	l.ef["lam"] = Especiais._seguir(l, "hexagor_espada", l, "hand_r", sobe + 0.55, {"l": l, "sobe": sobe, "luz": l.ef["luz"]})
	Som.tocar("golpe_fraco_magia", -5.0, 0.0)

## tempo (s) do evento "lancar" da animação
static func _quadro_evento(l: Lutador, anim: String) -> float:
	return float(l.boneco.anim_de(anim).get("evento", {}).get("lancar", 6)) / l.boneco.fps

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _punho(l) if l.esp["tipo"] == "hexagor_punho" else _lamina(l, dt)

static func _punho(l: Lutador) -> int:
	var ef := l.ef
	match ef["fase"]:
		"mira":
			if l.boneco.t >= _quadro_evento(l, "special") and l.main_ref:
				ef["fase"] = "voa"
				var e: Dictionary = l.esp.duplicate()
				e["classe"] = Punho
				e["vel"] = float(e["vel_fraco" if ef["fraco"] else "vel_forte"])
				e["alcance"] = float(e["alcance_fraco" if ef["fraco"] else "alcance_forte"])
				ef["punho"] = l.main_ref.criar_objeto(l, e, l.posicao_osso("hand_l") + Vector2(l.olhando * 6.0, 2.0))
				l.boneco.t = 6.0 / l.boneco.fps; l.boneco.t_max = 9.5 / l.boneco.fps   # braço sem punho até ele voltar
				Som.tocar("ar_forte", -2.0, 0.0); Som.tocar("explosao", -13.0, 0.0)
				_tremer(l, 0.06, 1)
		"voa":
			if not is_instance_valid(ef["punho"]) or not ef["punho"].vivo:
				if not ef.has("volta"): ef["volta"] = l.tempo_estado + 0.16   # a luz chega e vira punho de novo
				elif l.tempo_estado >= float(ef["volta"]):
					ef["fase"] = "recolhe"
					l.boneco.t_max = -1.0; l.boneco.t = 11.0 / l.boneco.fps
					Som.tocar("golpe_fraco_metal", -8.0, 0.03)
		"recolhe":
			if Especiais._anim_acabou(l): return 1
	return 0

static func _lamina(l: Lutador, _dt: float) -> int:
	var ef := l.ef
	match ef["fase"]:
		"carrega":
			if l.boneco.t >= _quadro_evento(l, "lamina"):
				ef["fase"] = "desce"; ef["t_d"] = l.tempo_estado
				Especiais._fx(l, "hexagor_arco", l.position + Vector2(l.olhando * 30.0, -78.0), 0.24, {"luz": ef["luz"]})
				Som.tocar("ar_forte", 0.0, 0.0); Som.tocar("golpe_forte_magia", -4.0, 0.0)
		"desce":
			var td := l.tempo_estado - float(ef["t_d"])
			var q := lamina_px(l)
			if td >= 0.05 and not ef.has("chao"):
				ef["chao"] = true
				Especiais._fx(l, "hexagor_chao", Vector2(q[1].x, 0), 0.5, {"luz": ef["luz"]})
				_tremer(l, 0.22, 3)
				Som.tocar("queda", -1.0, 0.0); Som.tocar("golpe_forte_pedra", -4.0, 0.0)
			if td <= T_BATE and not l.ja_acertou and Especiais._op_ok(l):
				var g := Especiais._g(l, {"dano": float(l.esp["dano_fraco" if ef["fraco"] else "dano"])})
				var circ := []
				for i in 6: circ.append([(q[0] as Vector2).lerp(q[1], i / 5.0), 15.0])
				l._acertar_com(g, circ)
				if l.ja_acertou: _tremer(l, 0.3, 4)
			if Especiais._anim_acabou(l): return 1
	return 0

## a lâmina de luz em pixels do mundo: [mão, ponta], na direção em que a espada desenhada aponta
static func lamina_px(l: Lutador) -> Array:
	# lê o quadro que está na tela (posicao_osso interpola entre dois, e a luz descolaria da espada na descida)
	var b: Sprites.Boneco = l.boneco
	var a := b.anim()
	var ossos: Dictionary = a["quadros"][Sprites.indice(a, b.t, b.fps)]["ossos"]
	if not ossos.has("arma"): return [l.posicao_osso("hand_r"), l.posicao_osso("hand_r")]
	var px := func(o: String) -> Vector2: return b.global_transform * Vector2(ossos[o].x * b.olhando * b.ppm, -ossos[o].y * b.ppm)
	var m: Vector2 = px.call("hand_r")
	var d: Vector2 = (px.call("arma") - m).normalized()
	var comp := ALCANCE_LAMINA
	if d.y > 0.05: comp = minf(comp, (l.position.y - m.y) / d.y)
	return [m, m + d * comp]

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

## apanhou no meio: a lâmina e as luzes somem (o punho que já saiu continua voando)
static func limpar(l: Lutador) -> void:
	for f in l.ef.get("fx", []):
		if is_instance_valid(f): f.queue_free()

# ================================================================ DESENHO (olhando para a direita)
## espada de luz: contorno escuro, corpo e miolo, mais larga no meio
static func _espada(ci: CanvasItem, a: Vector2, b: Vector2, larg: float, luz: Array, q: int) -> void:
	var d := (b - a).normalized(); var n := d.orthogonal(); var c := a.distance_to(b)
	for cam in [[larg + 2.0, luz[0], 3.0], [larg, luz[1], 0.0], [larg * 0.62, luz[2], -3.0], [larg * 0.26, luz[3], -7.0]]:
		var w: float = cam[0]; var f: float = c + float(cam[2])
		if f < 4.0 or w < 1.0: continue
		FxEsp.poli(ci, PackedVector2Array([a + n * w * 0.55, a + d * f * 0.72 + n * w, a + d * f, a + d * f * 0.72 - n * w, a - n * w * 0.55]), cam[1])
	for i in 6:      # faíscas que sobem pela lâmina
		var k := fposmod(FxEsp.h(i) + q * 0.07, 1.0)
		var p := a + d * c * k + n * (FxEsp.h(i + 20) - 0.5) * (larg * 2.0 + 10.0)
		FxEsp.r(ci, p.x, p.y, 2, 2, FERAS[i] if luz == LUZ else luz[2])

static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var q := int(t * 30.0)
	var luz: Array = p.get("luz", LUZ)
	match nome:
		"hexagor_espada":    # a lâmina cresce enquanto ele carrega e se apaga depois do golpe
			var l = p.get("l")
			if not is_instance_valid(l): return
			var seg := lamina_px(l)
			var aqui := (ci as Node2D).global_position; var lado := Vector2(l.olhando, 1)
			var a: Vector2 = (seg[0] - aqui) * lado; var d: Vector2 = (seg[1] - seg[0]) * lado
			var sobe := float(p.get("sobe", 0.5))
			var c := smoothstep(0.35, 0.95, t / sobe)
			var some := clampf((t - sobe - 0.2) / 0.3, 0.0, 1.0)
			if c <= 0.0 or (some > 0.4 and q % 2 == 0): return
			_espada(ci, a + d * 0.1, a + d * maxf(0.15, c), (3.0 + 10.0 * c) * (1.0 - some), luz, q)
		"hexagor_carga":     # uma luz de cada fera entra na espada
			var l = p.get("l")
			if not is_instance_valid(l): return
			var seg := lamina_px(l)
			var ponta: Vector2 = (seg[1] - seg[0]) * Vector2(l.olhando, 1) * 0.5
			var cores_l := luz_de(l)
			for i in 6:
				var kk := clampf((k * 1.5 - i * 0.09), 0.0, 1.0)
				if kk <= 0.0 or kk >= 1.0: continue
				var ang := TAU * i / 6.0 + kk * 2.4
				var cor: Color = FERAS[i] if cores_l == LUZ else cores_l[2]
				for j in 4:      # rastro curto
					var kj := maxf(0.0, kk - j * 0.05)
					var pj := ponta + Vector2(cos(ang - j * 0.1), sin(ang - j * 0.1)) * 58.0 * (1.0 - kj * kj)
					FxEsp.r(ci, pj.x - 1, pj.y - 1, 4 - j, 4 - j, cor if j > 0 else Color.WHITE)
		"hexagor_arco":      # o caminho da lâmina: meia-lua que vai do alto até a frente
			var raio := 126.0
			for cam in [[0.0, luz[1]], [7.0, luz[2]], [14.0, luz[3]]]:
				var pts := PackedVector2Array(); var volta := PackedVector2Array()
				var ini := lerpf(-1.9, 0.1, k)      # a cauda corre atrás da ponta
				for i in 13:
					var f := i / 12.0
					var a := lerpf(ini, 0.42, f)
					var g := (34.0 - float(cam[0]) * 1.7) * f * (1.0 - k * 0.7)
					pts.append(Vector2(cos(a), sin(a)) * raio); volta.append(Vector2(cos(a), sin(a)) * (raio - maxf(1.0, g)))
				volta.reverse(); pts.append_array(volta)
				if k < 0.75 or q % 2 == 0: 
					for i in 12: FxEsp.poli(ci, PackedVector2Array([pts[i], pts[i + 1], pts[24 - i], pts[25 - i]]), cam[1])
		"hexagor_chao":      # onde a ponta bate: clarão, pedras e onda rente ao chão
			if k < 0.2: FxEsp.r(ci, -14, -7, 28, 7, luz[3]); FxEsp.r(ci, -7, -16, 14, 9, luz[2])
			var rr := 8.0 + k * 52.0
			if k < 0.7: FxEsp.anel(ci, Vector2(0, -2), rr, rr * 0.18, 16, luz[2] if k < 0.35 else luz[1], 0.0, 2 if k < 0.3 else 1)
			for j in 12:
				var ang := PI + 0.2 + FxEsp.h(j + 3) * (PI - 0.4)
				var v := 80.0 + FxEsp.h(j + 17) * 130.0
				var pos := Vector2(cos(ang) * v * t, sin(ang) * v * t + 380.0 * t * t)
				if pos.y > 0.0: continue
				FxEsp.r(ci, pos.x, pos.y, 3 if j % 3 == 0 else 2, 2, Color8(62, 54, 74) if j % 2 else (luz[2] if k < 0.5 else luz[1]))
		"hexagor_mordida":   # duas fileiras de dentes que se fecham
			var ab := 13.0 * (1.0 - minf(1.0, k * 2.2))
			for s in [-1.0, 1.0]:
				for i in 4:
					var x := -12.0 + i * 7.0; var y: float = s * (ab + 2.0)
					FxEsp.poli(ci, PackedVector2Array([Vector2(x - 1, y + s * 8.0), Vector2(x + 7, y + s * 8.0), Vector2(x + 3, y - s * 3.0)]), luz[3] if k < 0.6 else luz[2])
			if k > 0.4:
				for i in 8:
					var a := TAU * i / 8.0
					FxEsp.lin(ci, Vector2(cos(a), sin(a)) * (6.0 + 14.0 * k), Vector2(cos(a), sin(a)) * (10.0 + 20.0 * k), luz[2] if i % 2 else luz[3])
		"hexagor_volta":     # a luz do punho voltando para o braço
			var ate: Vector2 = p.get("ate", Vector2.ZERO)
			for i in 10:
				var kk := clampf(k * 1.6 - i * 0.06, 0.0, 1.0)
				if kk >= 1.0: continue
				var pos := ate * (kk * kk) + ate.orthogonal().normalized() * sin(kk * PI) * (FxEsp.h(i) - 0.5) * 34.0
				FxEsp.r(ci, pos.x - 1, pos.y - 1, 3 if i < 4 else 2, 3 if i < 4 else 2, luz[3] if i % 3 == 0 else luz[2])
		"hexagor_brilho":    # fim da transformação: raios que abrem de trás dele, nas cores das seis feras, e um anel
			if t < 0.1: FxEsp.r(ci, -700, -420, 1400, 900, Color(luz[3], 0.4 if t < 0.05 else 0.2))
			var abre := 1.0 - pow(1.0 - minf(1.0, k * 2.2), 3.0)
			for i in 12:
				if k > 0.65 and (i + q) % 2 == 0: continue      # apaga piscando
				var a := TAU * i / 12.0 + k * 0.5
				var comp := (150.0 if i % 2 == 0 else 96.0) * abre
				var meia := 0.075 * (1.0 - k)
				var cor: Color = luz[2] if luz != LUZ else FERAS[i % 6]
				var ini := maxf(0.0, k - 0.35) * 1.5 * comp      # o começo do raio corre atrás da ponta
				var d1 := Vector2(cos(a - meia), sin(a - meia)); var d2 := Vector2(cos(a + meia), sin(a + meia))
				if comp - ini < 6.0 or meia < 0.008: continue
				FxEsp.poli(ci, PackedVector2Array([d1 * (ini + 4.0), d1 * comp, d2 * comp, d2 * (ini + 4.0)]), cor)
				FxEsp.lin(ci, Vector2(cos(a), sin(a)) * (ini + 6.0), Vector2(cos(a), sin(a)) * comp * 0.8, luz[3])
			if k < 0.6: FxEsp.anel(ci, Vector2.ZERO, 20.0 + abre * 88.0, 20.0 + abre * 88.0, 24, luz[3] if k < 0.25 else luz[2], 0.0, 3 if k < 0.2 else 1)
		"hexagor_montagem":  # permanente: só desenha na entrada, quando cada peça encaixa
			var l := ci.get_parent() as Lutador
			if l == null or not l.boneco.nome in ["intro", "transforma"]: return
			var lista: Array = ENCAIXES if l.boneco.nome == "intro" else ENCAIXES_T
			var cores := luz_de(l)
			var qi: float = l.boneco.t * l.boneco.fps
			for e in lista:
				var idade := qi - float(e[0])
				if idade < 0.0 or idade > (4.5 if e[1] == "arma" else 3.0): continue
				var c: Vector2 = (l.posicao_osso(e[1]) - (ci as Node2D).global_position) * Vector2(l.olhando, 1)
				var kk := idade / 3.0
				if e[1] == "arma":      # espada no céu: a ponta faísca
					var tam := 30.0 * sin(clampf(idade / 4.5 + 0.12, 0.0, 1.0) * PI)
					for cam in [[tam + 3.0, 5.0, cores[1]], [tam, 3.5, cores[3]]]:
						var g: float = cam[0]; var m: float = cam[1]
						if g < 4.0: continue
						FxEsp.poli(ci, PackedVector2Array([c + Vector2(0, -g), c + Vector2(m, -m), c + Vector2(g, 0), c + Vector2(m, m), c + Vector2(0, g), c + Vector2(-m, m), c + Vector2(-g, 0), c + Vector2(-m, -m)]), cam[2])
					continue
				if kk < 0.35: FxEsp.brilho(ci, c, 9, cores[2], cores[3])
				FxEsp.anel(ci, c, 5.0 + kk * 17.0, 5.0 + kk * 17.0, 10, cores[2] if kk < 0.5 else cores[1], kk)
				if e[1] == "head":      # os olhos acendem: um risco de luz na altura do visor
					var comp := 70.0 * (1.0 - kk)
					FxEsp.r(ci, c.x - comp, c.y - 1, comp * 2.0, 3, cores[2]); FxEsp.r(ci, c.x - comp * 0.7, c.y, comp * 1.4, 1, cores[3])
				for i in 8:
					var a := TAU * i / 8.0 + float(e[0])
					var f := c + Vector2(cos(a), sin(a)) * (4.0 + kk * 24.0) + Vector2(0, kk * kk * 14.0)
					FxEsp.r(ci, f.x, f.y, 2, 2, FERAS[i % 6] if cores == LUZ else cores[2])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["caido", "levantando"]: return 0.0
	if e.get("tipo", "") == "hexagor_punho":
		if eu.projetil != null and is_instance_valid(eu.projetil): return 0.0
		if reage == "projetil_longe": return 0.45
		if reage != "": return 0.0
		return 0.3 if dist > 95.0 and dist < 230.0 else 0.03
	# lenta: só quando o rival está preso, no alcance da ponta, ou caindo na frente
	if reage != "" or op.no_ar(): return 0.0
	if dist < 60.0 or dist > 145.0: return 0.0
	return 0.5 if op.estado in ["atordoado", "preso", "golpe", "especial"] else 0.09
