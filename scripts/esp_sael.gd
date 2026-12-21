extends RefCounted
## SAEL VARENNE, a vigia da neve. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Tiro de Cristal (sael_tiro): um tiro só, reto e rápido. Um por vez na tela.
##   Rajada (sael_rajada): três tiros curtos em alturas diferentes (dois na versão fraca). Alcance limitado e demora a se recompor.

const T := Color8(6, 30, 34)
const CR := [Color8(10, 84, 84), Color8(18, 158, 142), Color8(78, 236, 206), Color8(186, 255, 238), Color8(244, 255, 252)]
const SAI := [3.2, 6.2, 9.2]        # quadros da animação em que cada tiro da rajada sai

class Tiro extends Projetil:
	var foi := 0.0
	var curto := false
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"; curto = bool(esp.get("curto", false))
	func _physics_process(dt: float) -> void:
		super._physics_process(dt)
		if vivo and congelado <= 0.0: position.y += float(esp.get("desce", 0.0)) * dt
		foi = absf(position.x - x0)
		queue_redraw()
	func explodir(com_fx := true) -> void:
		if vivo and com_fx: FxEsp.tocar(get_parent(), "sael_quebra", position + Vector2(dir * 6.0, 0.0), dir, 0.24, {"r": 13.0 if curto else 20.0})
		super.explodir(com_fx)
	func _draw() -> void:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
		var c := minf(18.0 if curto else 34.0, foi)
		FxEsp.r(self, -c, 0, c, 1, CR[1]); FxEsp.r(self, -c * 0.55, -1, c * 0.55, 3, CR[1]); FxEsp.r(self, -c * 0.4, 0, c * 0.4, 1, CR[3])
		# lasca de cristal facetada: metade de cima clara, metade de baixo escura
		var n := 7 if curto else 11; var alt := 2.0 if curto else 3.6
		for x in range(-4, n):
			var h := int(roundf(alt * (float(x) + 5.0) / 5.0 if x < 1 else alt * (float(n) - float(x)) / float(n - 1)))
			FxEsp.r(self, x, -h - 1, 1, h * 2 + 3, T)
		for x in range(-3, n - 1):
			var h2 := int(roundf((alt - 0.4) * (float(x) + 4.0) / 4.0 if x < 1 else (alt - 0.4) * (float(n) - 1.0 - float(x)) / float(n - 2)))
			FxEsp.r(self, x, -h2, 1, h2 + 1, CR[3] if x < 3 else CR[4]); FxEsp.r(self, x, 1, 1, h2, CR[2])
		if not curto and foi > 14.0:      # duas lasquinhas acompanham o tiro grande
			var g := sin(tempo * 22.0) * 5.0
			FxEsp.r(self, -9, g - 1, 3, 2, CR[3]); FxEsp.r(self, -16, -g - 1, 2, 2, CR[2])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	l.ef["n"] = 0
	Especiais._anim(l, "special" if l.esp["tipo"] == "sael_tiro" else "rajada", vel)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	l.boneco.vel = 1.0

## a boca do cano: à frente e um pouco acima da mão
static func _boca(l: Lutador) -> Vector2:
	return l.posicao_osso("hand_r") + Vector2(l.olhando * 21.0, -5.0)

static func _atira(l: Lutador, extra: Dictionary) -> void:
	if l.main_ref == null: return
	var e: Dictionary = l.esp.duplicate()
	e["classe"] = Tiro; e.merge(extra, true)
	l.main_ref.criar_objeto(l, e, _boca(l))
	Especiais._fx(l, "sael_boca", _boca(l), 0.14, {})
	Som.tocar("golpe_fraco_cristal", -4.0, 0.08); Som.tocar("ar_fraco", -7.0, 0.05)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var q := l.boneco.t * l.boneco.fps
	var n: int = l.ef["n"]
	if l.esp["tipo"] == "sael_tiro":
		if n == 0 and q >= 3.1:
			l.ef["n"] = 1
			_atira(l, {"vel": float(l.esp["vel_fraco" if l.ef["fraco"] else "vel_forte"])})
	else:
		var total := 2 if l.ef["fraco"] else 3
		if n < total and q >= SAI[n]:
			l.ef["n"] = n + 1
			_atira(l, {"curto": true, "desce": [0.0, -22.0, 34.0][n]})
			l.ef["coice"] = 0.09
		if n >= total and total == 2 and q >= 8.6 and q < 11.5: l.boneco.t = 11.6 / l.boneco.fps     # a versão fraca pula o terceiro tiro
		if float(l.ef.get("coice", 0.0)) > 0.0:
			l.ef["coice"] -= dt; l.position.x -= l.olhando * 42.0 * dt; l._limitar()
	return 1 if Especiais._anim_acabou(l) else 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"sael_boca":                       # clarão em leque na boca do cano
			for i in 5:
				var v := Vector2(16.0 - absf(i - 2) * 4.0, 0).rotated((i - 2) * 0.55) * (1.0 - k * 0.6)
				FxEsp.lin(ci, Vector2.ZERO, v, CR[2], 3); FxEsp.lin(ci, Vector2.ZERO, v * 0.7, CR[4], 1)
			FxEsp.r(ci, -3, -3, 6, 6, CR[4])
		"sael_quebra":                     # o cristal se parte em lascas
			var rr := float(p.get("r", 20.0))
			for i in 9:
				var a := PI + (FxEsp.h(i) - 0.5) * 3.8; var d := (3.0 + FxEsp.h(i + 11) * rr) * (1.0 - pow(1.0 - k, 2.0))
				var v2 := Vector2(d, 0).rotated(a); var s := 4.0 * (1.0 - k) + 1.0
				FxEsp.lin(ci, v2, v2 + Vector2(s, 0).rotated(a), CR[clampi(4 - int(k * 4.0), 1, 4)], 2 if k < 0.5 else 1)
			if k < 0.3: FxEsp.r(ci, -4, -4, 8, 8, CR[3]); FxEsp.r(ci, -2, -2, 5, 5, CR[4])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["caido", "levantando"]: return 0.0
	if e.get("tipo", "") == "sael_tiro":
		if eu.projetil != null and is_instance_valid(eu.projetil): return 0.0
		if reage == "projetil_longe": return 0.6
		if reage != "": return 0.0
		return 0.45 if dist > 110.0 else 0.05
	if reage != "" or op.no_ar(): return 0.0
	return 0.3 if dist > 82.0 and dist < 190.0 else 0.0
