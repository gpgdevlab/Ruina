extends RefCounted
class_name EspCambara
## CAMBARA, a que plana. As cinco pétalas são dela: batem, fecham, planam e soltam pétalas menores.
##   Pétalas que Voltam (cambara_petalas): ↓ ↘ → + soco. Pétalas soltas vão por um lado da curva e voltam pelo outro, acertando na ida e na volta.
##     Fraco: uma, volta curta. Forte: duas, a segunda faz a curva ao contrário. Elas voltam para onde a Cambara estiver: andar muda o caminho.
##   Botão (cambara_botao): ↓ ↙ ← + soco. Fecha as pétalas, segura um golpe (até projétil) e abre cortando dos dois lados.
##     Fraco: abre logo. Forte: fica fechada mais tempo e abre maior. Fechada, ela não bloqueia agarrão, e abrir no vazio é castigo.
##   Planar: segurar para cima na descida do pulo (gancho_ar em dados_cambara.gd).

const COR := [Color8(98, 26, 34), Color8(206, 78, 72), Color8(255, 140, 112), Color8(255, 226, 204)]
const POLEN := Color8(250, 206, 104)

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])
## a roupa muda a pétala solta e o que voa dela: "noite" (três pontas acesas, pólen de luz), "chapa" (metal soldado, faísca)
static func jeito(l: Lutador) -> String: return Skins.id_de(l.jogador, l.personagem)
static func po(j: String) -> Color: return Color8(190, 255, 226) if j == "noite" else (Color8(255, 236, 170) if j == "chapa" else POLEN)

# ================================================================ PLANAR
const PLANA_MAX := 0.75     # s por pulo
const PLANA_VEL := 38.0     # px/s de queda planando
const PLANA_ALTO := 10.0    # px do chão em que já não plana
const PLANA_LADO := 104.0   # px/s para o lado: ela vai aonde quer, mas não mais depressa que um pulo

## chamado no começo de Lutador._no_ar, com o estado "pulo"
static func no_ar(l: Lutador, e: Dictionary, dt: float) -> void:
	if l.tempo_estado <= dt * 1.5 or not l.has_meta("cb_usou"):   # pulo novo
		l.set_meta("cb_usou", 0.0); l.set_meta("cb_plana", false)
		l.set_meta("cb_cpu", l.ia != null and randf() < 0.4)
	var usou: float = l.get_meta("cb_usou"); var planava: bool = l.get_meta("cb_plana")
	var quer: bool = float(e.get("y", 0.0)) < -0.5 or bool(l.get_meta("cb_cpu"))
	if quer and l.vel.y > 0.0 and usou < PLANA_MAX and l.position.y < -PLANA_ALTO and not l.golpe.get("salto", false):
		l.set_meta("cb_usou", usou + dt)
		if not planava:
			l.set_meta("cb_plana", true); Som.esp(l, "plana")
			FxEsp.tocar(Especiais._pai(l), "cambara_plana", l.position, l.olhando, 0.4, {"cor": cor(l), "jeito": jeito(l)}, 9)
		# batendo ela ainda plana, só que desce mais depressa
		l.vel.y = move_toward(l.vel.y, PLANA_VEL if l.golpe.is_empty() else PLANA_VEL * 2.4, 2600.0 * dt)
		l.vel.y -= Lutador.GRAVIDADE * dt                          # o _no_ar soma a gravidade logo depois
		l.vel.x = move_toward(l.vel.x, clampf(float(e.get("x", 0.0)), -1.0, 1.0) * PLANA_LADO, 420.0 * dt)
		if l.golpe.is_empty() and l.boneco.pedido != "cambara_plana": l.tocar("cambara_plana", 1.0, true)
	elif planava:
		l.set_meta("cb_plana", false); l.set_meta("cb_usou", PLANA_MAX)   # soltou: não volta a planar neste pulo
		if l.golpe.is_empty() and l.boneco.pedido == "cambara_plana":
			l.tocar("jump", 1.0, true); l.boneco.t = l.boneco.duracao() * 0.66

# ================================================================ a pétala solta: desenho
## p = centro, ang = para onde a ponta aponta, giro = 0..TAU (ela roda sobre o próprio eixo, então fica estreita e larga de novo)
## mesma cara das pétalas do corpo: vermelho fundo, nervura e borda claras, duas pontas
static func petala(ci: CanvasItem, p: Vector2, ang: float, giro: float, comp: float, c: Color, some := 0.0, j := "") -> void:
	if j == "noite" or j == "chapa": _petala_outra(ci, p, ang, giro, comp, c, some, j); return
	var d := Vector2(cos(ang), sin(ang)); var n := d.orthogonal(); var lado := cos(giro); var larg := comp * 0.27 * (0.5 + 0.5 * absf(lado)) * (1.0 - some)
	var base := Color.from_hsv(fposmod(c.h - 0.04, 1.0), minf(1.0, c.s * 1.22), c.v * 0.68); var luz := Color.from_hsv(fposmod(c.h - 0.03, 1.0), minf(1.0, c.s * 1.12), c.v * 0.84); var fundo := base.darkened(0.3); var esc := base.darkened(0.68); var nerv := c.lightened(0.55)
	if lado < 0.0: luz = base; base = fundo
	var m := int(comp / 1.5); var cima := PackedVector2Array(); var baixo := PackedVector2Array(); var eixo := PackedVector2Array()
	for i in m + 1:
		var u := float(i) / m; var w := larg * pow(sin(PI * pow(u, 0.8)), 1.25); var o := p + d * comp * (u - 0.5) + n * sin(PI * u) * comp * 0.06      # a nervura faz um S leve: nunca uma lâmina reta
		eixo.append(o); cima.append(o - n * w); baixo.append(o + n * w)
	for i in m + 1: FxEsp.lin(ci, cima[i], baixo[i], esc, 3)
	for i in m + 1: FxEsp.lin(ci, cima[i], eixo[i], luz, 2); FxEsp.lin(ci, eixo[i], baixo[i], base, 2)
	for i in m:
		if lado > 0.0 and i > 2 and i < m - 2: FxEsp.px(ci, cima[i].x, cima[i].y, nerv)
		if i > 1 and i < m - 1: FxEsp.px(ci, eixo[i].x, eixo[i].y, nerv if lado > 0.0 else luz)
		if i % 4 == 2 and i < m - 3 and comp > 20.0: FxEsp.lin(ci, eixo[i], eixo[i + 2].lerp(baixo[i + 2], 0.7), fundo, 1)

## as pétalas das skins, com a mesma medida da normal. noite: três pontas finas, a luz só na beirada da ponta. chapa: duas folhas de metal de tamanho diferente, soldadas no comprimento
static func _petala_outra(ci: CanvasItem, p: Vector2, ang: float, giro: float, comp: float, c: Color, some: float, j: String) -> void:
	var d := Vector2(cos(ang), sin(ang)); var n := d.orthogonal(); var lado := cos(giro); var larg := comp * 0.27 * (0.5 + 0.5 * absf(lado)) * (1.0 - some); var m := int(comp / 1.5); var frente := lado > 0.0
	if j == "noite":
		var corpo := Color8(44, 70, 122) if frente else Color8(26, 40, 82); var luz := Color8(90, 128, 178) if frente else corpo; var fundo := Color8(16, 20, 48)
		for k: Vector2 in [Vector2(-0.62, 0.84), Vector2(0.62, 0.84), Vector2(0.0, 1.0)]:      # as dos lados primeiro, a do meio por cima
			for passo in 2:
				for i in int(m * k.y) + 1:
					var u := float(i) / (m * k.y); var w := larg * 0.60 * pow(sin(PI * pow(minf(1.0, u), 1.15)), 0.8); var o := p + d * comp * (u * k.y - 0.5) + n * larg * k.x * pow(u, 0.7)
					if passo == 0: FxEsp.lin(ci, o - n * (w + 0.8), o + n * (w + 0.8), fundo, 3); continue
					FxEsp.lin(ci, o - n * w, o + n * w, luz if u < 0.42 and k.x == 0.0 else corpo, 2)
					if u > 0.42: FxEsp.r(ci, (o - n * w).x, (o - n * w).y, 1.5, 1.5, c); FxEsp.r(ci, (o + n * w).x, (o + n * w).y, 1.5, 1.5, c)
				if passo == 1: var q := p + d * comp * (k.y - 0.5) + n * larg * k.x; FxEsp.r(ci, q.x - 1.0, q.y - 1.0, 2.0, 2.0, c.lightened(0.6))
		return
	for passo in 2:
		for i in m + 1:      # inner = a emenda; a folha de baixo acaba antes, e a ponta sai quebrada
			var u := float(i) / m; var o := p + d * comp * (u - 0.5); var a := larg * minf(u * 3.2, 1.0) * minf(1.0, (1.0 - u) * 1.9); var b := larg * 1.05 * minf(u * 3.0, 1.0) * minf(1.0, (1.02 - u) * 2.4) if u < 0.8 else 0.0
			if passo == 0: FxEsp.lin(ci, o - n * a, o + n * b, Color8(28, 26, 38), 3)
			else:
				FxEsp.lin(ci, o - n * a, o, Color8(222, 228, 234) if frente and u > 0.3 and u < 0.62 else (Color8(154, 162, 176) if frente else Color8(66, 68, 86)), 2)
				if b > 0.0: FxEsp.lin(ci, o, o + n * b, Color8(104, 110, 128) if frente else Color8(40, 40, 56), 2)
	for i in range(1, m): var o := p + d * comp * (float(i) / m - 0.5); FxEsp.px(ci, o.x, o.y, c if i % 3 else c.lightened(0.5))

## a curva: u de 0 a 1. Vai por um lado e volta pelo outro; na volta mira onde a Cambara está
static func curva(u: float, longe: float, lado: float) -> Vector2:
	var a := TAU * u
	return Vector2(longe * 0.5 * (1.0 - cos(a)), -sin(a) * lado * (30.0 if longe > 150.0 else 22.0))

class Solta extends Projetil:
	var c: Color
	var j := ""
	var u := 0.0
	var dura := 1.0
	var longe := 118.0
	var lado := 1.0
	var atraso := 0.0
	var ida := false          # já acertou na ida
	var volta := false        # já acertou na volta
	var o0 := Vector2.ZERO
	var rastro := PackedVector2Array()
	var ang := 0.0
	var cai := Vector2.ZERO
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspCambara.cor(dono_ as Lutador); j = EspCambara.jeito(dono_ as Lutador); o0 = position; tipo = "cambara_petalas"
		longe = float(esp["longe_fraco" if esp.get("_forca", "forte") == "fraco" else "longe_forte"]); dura = 0.55 + longe * 0.0034; caixa = Rect2(-11, -9, 22, 18); z_index = 20
		lado = float(esp.get("_lado", 1.0)); atraso = float(esp.get("_atraso", 0.0)); fase = "espera" if atraso > 0.0 else "voo"; golpe["som"] = "cambara_petalas"
	func ativo() -> bool: return vivo and fase == "voo" and _round_valendo() and not (ida if u < 0.5 else volta)
	func pode_anular() -> bool: return vivo and fase == "voo" and _round_valendo()
	func voador() -> bool: return fase != "cai"
	func origem_x(alvo: Node2D) -> float: return alvo.position.x - (dir if u < 0.5 else -dir) * 20.0
	func apos_acerto(_alvo: Node2D) -> void:
		if u < 0.5: ida = true
		else: volta = true
		FxEsp.tocar(get_parent(), "cambara_pega", position, dir if u < 0.5 else -dir, 0.2, {"cor": c, "jeito": j})
	func explodir(fx := true) -> void:      # murcha e cai: não some de repente
		if not vivo or fase == "cai": return
		if not fx: vivo = false; queue_free(); return
		fase = "cai"; t_fase = 0.0; cai = Vector2(dir * (40.0 if u < 0.5 else -40.0), -30.0); Som.esp(dono, "cambara_petalas_murcha", 0.0, 0.05, position.x)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		t_fase += dt; tempo += dt
		match fase:
			"espera":
				if t_fase >= atraso: fase = "voo"
			"voo":
				if _dono_golpeado() or not _round_valendo(): explodir(); return
				var antes := position; var vira := u < 0.5
				u = minf(1.0, u + dt / dura)
				if vira and u >= 0.5: Som.esp(dono, "cambara_petalas_volta", 0.0, 0.04, position.x)
				var q := EspCambara.curva(u, longe, lado); var alvo := o0
				if u > 0.5: var k := smoothstep(0.5, 1.0, u); alvo = o0.lerp((dono as Lutador).posicao_osso("spine_03"), k)
				position = alvo + Vector2(q.x * dir, q.y); var v2 := position - antes
				if v2.length() > 0.3: ang = lerp_angle(ang, v2.angle(), 1.0 - exp(-14.0 * dt))
				rastro.append(position)
				if rastro.size() > 11: rastro.remove_at(0)
				if u >= 1.0:
					FxEsp.tocar(get_parent(), "cambara_pousa", position, dir, 0.22, {"cor": c, "jeito": j}); Som.esp(dono, "cambara_petalas_pousa", 0.0, 0.05, position.x); vivo = false; queue_free(); return
			"cai":
				cai.y = minf(cai.y + 170.0 * dt, 46.0); cai.x = move_toward(cai.x, sin(t_fase * 9.0) * 26.0, 160.0 * dt); ang += dt * 3.0 * dir
				position += cai * dt
				if position.y > -2.0: position.y = -2.0; cai.x = 0.0
				if t_fase > 0.9: vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		if fase == "espera": return
		if fase == "cai":
			if t_fase > 0.55 and int(t_fase * 24.0) % 2 == 0: return
			EspCambara.petala(self, Vector2.ZERO, ang, t_fase * 7.0, 24.0, c.darkened(0.15), clampf(t_fase * 0.6, 0.0, 0.6), j); return
		var n := rastro.size()                # rastro: a borda da pétala deixa um fio que afina
		for i in n - 1:
			var k := float(i) / n; FxEsp.lin(self, rastro[i] - position, rastro[i + 1] - position, c.darkened(0.5) if k < 0.35 else (c if k < 0.75 else c.lightened(0.55)), 1 if k < 0.5 else 2)
		for i in 3: var h := FxEsp.h(i + int(tempo * 18.0)); if n > 4: var p := rastro[int(h * (n - 2))] - position; FxEsp.r(self, p.x, p.y + 3.0 + i * 2.0, 1.0, 1.0, EspCambara.po(j))
		EspCambara.petala(self, Vector2.ZERO, ang, tempo * 13.0, 32.0, c, 0.0, j)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 120.0; var ef := l.ef
	if l.esp["tipo"] == "cambara_botao":
		if l.ia: l.forca_esp = "fraco" if d < 74.0 and randf() < 0.5 else "forte"
		ef["fase"] = "fecha"; ef["segurou"] = 0.0; Especiais._anim(l, "cambara_botao", 1.7); return
	if l.ia: l.forca_esp = "fraco" if d < 116.0 else "forte"
	ef["fase"] = "lanca"; Especiais._anim(l, "special", vel)

static func _abre(l: Lutador) -> void:
	var ef := l.ef; ef["fase"] = "abre"; l.boneco.t_max = -1.0; l.boneco.vel = 1.35; l.boneco.t = maxf(l.boneco.t, 6.5 / l.boneco.fps)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	match ef["fase"]:
		"lanca":
			if q >= 5.0 and not l.lancado:
				l.lancado = true; var saida := l.position + Vector2(l.olhando * 26.0, -58.0)
				if l.main_ref:
					for i in 1 if l.forca_esp == "fraco" else 2:
						var e: Dictionary = l.esp.duplicate(); e["classe"] = Solta; e["_lado"] = 1.0 if i == 0 else -1.0; e["_atraso"] = i * 0.13
						if i == 1: e.erase("slot")
						l.main_ref.criar_objeto(l, e, saida)
				FxEsp.tocar(Especiais._pai(l), "cambara_solta", saida, l.olhando, 0.24, {"cor": cor(l), "jeito": jeito(l)})
			return 1 if Especiais._anim_acabou(l) else 0
		"fecha":
			if q >= 3.0:
				ef["fase"] = "botao"; ef["t"] = 0.0; l.boneco.t_max = 5.4 / l.boneco.fps
				ef["dura"] = float(l.esp["fecha_fraco" if l.forca_esp == "fraco" else "fecha_forte"])
				FxEsp.tocar(Especiais._pai(l), "cambara_fecha", l.position, l.olhando, 0.22, {"cor": cor(l), "jeito": jeito(l)})
		"botao":
			ef["t"] += dt
			if ef["t"] >= float(ef["dura"]): _abre(l)
		"abre":
			if q >= 7.0 and not ef.has("cortou"):
				ef["cortou"] = true; ef["t"] = 0.0; l.ja_acertou = false; var r := _raio(l)
				FxEsp.tocar(Especiais._pai(l), "cambara_abre", l.position + Vector2(0, -44), l.olhando, 0.34, {"cor": cor(l), "jeito": jeito(l), "raio": r, "forte": float(ef["segurou"]) > 0.0}); Som.esp(l, "cambara_botao_corta")
			if ef.has("cortou"):
				ef["t"] += dt
				if ef["t"] < 0.13: _corta(l, ef["t"] / 0.10)
			return 1 if Especiais._anim_acabou(l) else 0
	return 0

static func _raio(l: Lutador) -> float: return float(l.esp["raio_fraco" if l.forca_esp == "fraco" else "raio_forte"]) + (10.0 if float(l.ef.get("segurou", 0.0)) > 0.0 else 0.0)

## as pétalas abrem do corpo para fora: a área cresce com elas, igual dos dois lados
static func _corta(l: Lutador, k: float) -> void:
	if l.ja_acertou: return
	var r := _raio(l) * clampf(0.55 + 0.45 * k, 0.0, 1.0); var circ := []; var o := l.position + Vector2(0, -44)
	for i in 9: var a := -PI * (i / 8.0); circ.append([o + Vector2(cos(a) * (r - 13.0), sin(a) * (r - 13.0) * 0.72), 15.0])
	for s in [-1.0, 1.0]: circ.append([o + Vector2(s * (r - 20.0), 24.0), 15.0]); circ.append([o + Vector2(s * r * 0.45, 0.0), 18.0])
	var g := Especiais._g(l, {"dano": float(l.esp["dano"]) + float(l.ef["segurou"])}); g["som"] = "cambara_botao"
	l._acertar_com(g, circ)

## fechada: o golpe não entra e a flor abre na hora
static func interceptar(l: Lutador, _at: Lutador, _g: Dictionary, ponto: Vector2, _de_x: float) -> int:
	var ef := l.ef
	if l.esp.get("tipo", "") != "cambara_botao" or ef.get("fase", "") != "botao": return 1 if ef.has("segura_ate") and l.tempo_estado < float(ef["segura_ate"]) else 0
	ef["segurou"] = float(l.esp["dano_segurou"]); ef["segura_ate"] = l.tempo_estado + 0.14; l.congelado = 0.1
	FxEsp.tocar(Especiais._pai(l), "cambara_segura", ponto, l.olhando, 0.3, {"cor": cor(l), "jeito": jeito(l)}); Som.esp(l, "cambara_botao_segura"); _abre(l)
	return 1

static func limpar(l: Lutador) -> void: l.boneco.t_max = -1.0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2]); var claro := c.lightened(0.6); var esc := c.darkened(0.55); var s := 1.0 - k; var j: String = p.get("jeito", ""); var graos := po(j)
	match nome:
		"cambara_solta":      # o pólen que sai quando a pétala descola
			for i in 12: var a := -1.0 + 2.0 * FxEsp.h(i); var o := Vector2(cos(a), sin(a)) * (5.0 + 30.0 * FxEsp.h(i + 3)) * sqrt(k); var z := 2.0 if i % 3 == 0 and k < 0.6 else 1.0; FxEsp.r(ci, o.x, o.y, z, z, graos if i % 2 else claro)
		"cambara_pousa":
			for i in 7: var a := TAU * i / 7.0 + 0.4; var o := Vector2(cos(a), sin(a) * 0.8) * (4.0 + 9.0 * k); FxEsp.lin(ci, o, o * (1.0 + 0.5 * s), claro if i % 2 else graos, 1)
		"cambara_pega":       # corte curvo, no rumo da pétala
			for i in 3: _risco(ci, Vector2(-6.0 + i * 5.0, (i - 1) * 8.0), 24.0 - absf(i - 1.0) * 8.0, -0.5 + i * 0.35, k, c)
		"cambara_plana":      # o ar que as pétalas empurram para baixo
			for i in 9:
				var x := (i - 4) * 9.0; var y := -26.0 + absf(i - 4.0) * 3.0 + k * 26.0; var h := (5.0 + 7.0 * FxEsp.h(i)) * s
				if h > 1.0: FxEsp.r(ci, x, y, 1.0, h, claro if i % 2 else c)
		"cambara_fecha":      # riscos curvos que correm para dentro, até o corpo
			for i in 8:
				var a := -PI * (0.02 + 0.96 * i / 7.0); var r0 := lerpf(62.0, 30.0, k); var d := Vector2(cos(a), sin(a) * 1.15)
				FxEsp.lin(ci, Vector2(0, -30) + d * r0, Vector2(0, -30) + d.rotated(0.14) * (r0 + 14.0 * s), claro if i % 2 else c, 1)
		"cambara_segura":     # a batida corre pela pétala fechada, e o pólen pula
			for i in 2: var r := 6.0 + 24.0 * k - i * 5.0; if r > 2.0: _arcos(ci, Vector2.ZERO, r, r * 0.8, claro if i == 0 else c, s)
			for i in 14: var a := TAU * FxEsp.h(i); var v := Vector2(cos(a), sin(a)) * (14.0 + 32.0 * FxEsp.h(i + 9)) * sqrt(k) + Vector2(0, 26.0 * k * k); FxEsp.r(ci, v.x, v.y, 2.0 if k < 0.5 else 1.0, 2.0 if k < 0.5 else 1.0, graos)
		"cambara_abre":       # as cinco pontas cortam o ar: um arco por pétala, em volta dela, e o vento que sai para os lados
			var r: float = p.get("raio", 80.0); var forte: bool = p.get("forte", false)
			var e := [[-0.30, 0.95, 1.0], [-2.84, 0.95, -1.0], [-1.57, 0.55, 1.0]]      # frente, costas e por cima
			for q in e: _meia_lua(ci, q[0], r + (2.0 if q[1] > 0.9 else 14.0), q[1], q[2], minf(1.0, k * 4.0), clampf((k - 0.24) / 0.6, 0.0, 1.0), c, claro, esc, (13.0 if forte else 10.0) * q[1])
			for i in 20:
				var a := -PI * FxEsp.h(i + 4); var v := Vector2(cos(a), sin(a) * 0.8) * r * (0.6 + 0.75 * FxEsp.h(i + 40)) * sqrt(k) + Vector2(0, 40.0 * k * k)
				if i % 5 == 0 and k < 0.92: petala(ci, v, a + t * 9.0, t * 20.0 + i, 11.0, c, 0.0, j)
				else: FxEsp.r(ci, v.x, v.y, 2.0 if k < 0.45 else 1.0, 2.0 if k < 0.45 else 1.0, graos if i % 2 else claro)
			if k < 0.7: for i in 16: var x := (i - 7.5) / 7.5; if (i + int(t * 40.0)) % 3: FxEsp.r(ci, x * r * minf(1.0, k * 2.6), 43.0 - FxEsp.h(i) * 4.0 * s, 4.0 * s + 1.0, 1.0, claro)

## um corte em meia-lua na elipse em volta do corpo: nasce numa ponta, corre até a outra e se apaga por onde começou
static func _meia_lua(ci: CanvasItem, meio: float, r: float, abre: float, sinal: float, corre: float, some: float, c: Color, claro: Color, esc: Color, grosso: float) -> void:
	var m := int(r * abre * 1.6); var fora := PackedVector2Array(); var dentro := PackedVector2Array()
	for i in m + 1:
		var u := float(i) / m
		if u > corre or u < some: continue
		var a := meio + sinal * abre * (u - 0.5) * 2.0; var d := Vector2(cos(a), sin(a) * 0.86); var w := grosso * pow(sin(PI * clampf(pow(u, 1.4), 0.0, 1.0)), 1.5) * (1.0 - some * 0.6)
		fora.append(d * (r + 4.0 * some)); dentro.append(d * (r + 4.0 * some - w))
	for i in fora.size(): FxEsp.lin(ci, fora[i], dentro[i], esc, 4 if fora[i].distance_to(dentro[i]) > grosso * 0.45 else 2)      # a ponta afina de verdade, contorno junto
	for i in fora.size(): if fora[i].distance_to(dentro[i]) > 2.0: FxEsp.lin(ci, fora[i], dentro[i], c, 2)
	for i in fora.size(): if fora[i].distance_to(dentro[i]) > 1.0: FxEsp.lin(ci, fora[i], fora[i].lerp(dentro[i], 0.45), claro, 2 if fora[i].distance_to(dentro[i]) > grosso * 0.45 else 1)

static func _risco(ci: CanvasItem, o: Vector2, comp: float, ang: float, k: float, c: Color) -> void:
	var d := Vector2(cos(ang), sin(ang)); var n := d.orthogonal(); var m := 9; var a := Vector2.ZERO
	for i in m + 1:
		var u := float(i) / m; var p := o + d * comp * (u - 0.35) + n * sin(PI * u) * 6.0
		if i > 0 and u > k * 1.1 - 0.1: FxEsp.lin(ci, a, p, c.darkened(0.5), 3 if u > 0.2 and u < 0.8 else 2); FxEsp.lin(ci, a, p, c.lightened(0.6), 1)
		a = p

static func _arcos(ci: CanvasItem, o: Vector2, rx: float, ry: float, c: Color, some: float) -> void:
	for i in 18:
		if FxEsp.h(i + 2) > some + 0.25: continue
		var a := TAU * i / 18.0; var b := a + TAU / 18.0; FxEsp.lin(ci, o + Vector2(cos(a) * rx, sin(a) * ry), o + Vector2(cos(b) * rx, sin(b) * ry), c, 1)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["nocaute", "caido", "queda"]: return 0.0
	if e.get("tipo", "") == "cambara_botao":
		if reage != "": return 0.6 if dist < 80.0 or reage == "projetil" else 0.3      # fechada ela segura o golpe que já vem
		if dist > 72.0: return 0.0
		return 0.34 if op.estado == "golpe" else 0.12
	if reage != "" or is_instance_valid(eu.armadilha): return 0.0
	return 0.6 if dist > 90.0 and dist < 210.0 else (0.12 if dist > 60.0 else 0.0)
