extends RefCounted
## KESSA DUROTH, a caçadora de runas. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Dardo Rúnico (kessa_dardo): tiro reto e rápido da manopla, recuperação curta. Um por vez na tela.
##   Corrente de Captura (kessa_corrente): o gancho sai preso à manopla; se pegar, ela crava os pés e puxa.

const T := Color8(14, 16, 34)
const AZUL := [Color8(18, 44, 120), Color8(28, 92, 214), Color8(72, 158, 255), Color8(160, 214, 255), Color8(238, 250, 255)]
const ACO := [Color8(36, 40, 54), Color8(78, 86, 106), Color8(128, 138, 158), Color8(184, 194, 210)]
const COBRE := [Color8(92, 42, 26), Color8(176, 94, 52), Color8(236, 158, 98)]

# ================================================================ o dardo
class Dardo extends Projetil:
	var foi := 0.0
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"
	func _physics_process(dt: float) -> void:
		super._physics_process(dt)
		foi = absf(position.x - x0)
		queue_redraw()
	func explodir(com_fx := true) -> void:
		if vivo and com_fx: FxEsp.tocar(get_parent(), "kessa_quebra", position + Vector2(dir * 8.0, 0.0), dir, 0.26, {})
		super.explodir(com_fx)
	func _draw() -> void:
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
		for i in 6:      # runas que se soltam da cauda
			var u := fposmod(tempo * 2.6 + FxEsp.h(i + 2), 1.0); var ux := -12.0 - u * 48.0
			if -ux < foi: FxEsp.runa(self, ux, (FxEsp.h(i + 8) - 0.5) * 18.0 - 2.0 - u * 5.0, i, AZUL[4] if u < 0.35 else (AZUL[3] if u < 0.65 else AZUL[1]))
		for i in 9:      # ar cortado em V na frente da ponta
			FxEsp.r(self, 13 - i * 3, -i - 3, 3, 1, AZUL[3 if i < 4 else 2]); FxEsp.r(self, 13 - i * 3, i + 3, 3, 1, AZUL[3 if i < 4 else 2])
		var c := minf(66.0, foi)                     # a cauda cresce até o tamanho todo: não atravessa a mão dela
		FxEsp.r(self, -c, 0, c, 1, AZUL[1])
		FxEsp.r(self, -c * 0.7, -2, c * 0.55, 1, AZUL[0]); FxEsp.r(self, -c * 0.6, 2, c * 0.45, 1, AZUL[0])
		FxEsp.r(self, -c * 0.4, -1, c * 0.4, 3, AZUL[2])
		# ponta: losango comprido com contorno
		for x in range(-7, 15):
			var h := (float(x) + 8.0) / 8.0 * 4.0 if x < 1 else (15.0 - float(x)) / 14.0 * 4.0
			var n := int(roundf(h))
			FxEsp.r(self, x, -n - 1, 1, n * 2 + 3, T)
		for x in range(-6, 13):
			var h2 := (float(x) + 7.0) / 7.0 * 3.4 if x < 1 else (13.5 - float(x)) / 13.0 * 3.4
			var n2 := int(roundf(h2))
			FxEsp.r(self, x, -n2, 1, n2 * 2 + 1, AZUL[2]); if n2 > 1: FxEsp.r(self, x, -n2, 1, 1, AZUL[3])
		FxEsp.r(self, -3, 0, 13, 1, AZUL[4])
		# dois anéis de runa giram em volta da cauda
		for i in 2:
			var xx := -10.0 - i * 12.0
			if -xx > foi: continue
			var b := 2.0 + roundf(absf(sin(tempo * 16.0 + i * 1.3)) * 4.0)
			FxEsp.r(self, xx, -b, 2, 2, AZUL[3]); FxEsp.r(self, xx, b - 1, 2, 2, AZUL[3]); FxEsp.r(self, xx - 2, -1, 1, 2, AZUL[2])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ o gancho e a corrente
class Gancho extends Projetil:
	var pegou := 0          # 0 = nada, 1 = prendeu, 2 = defendido
	var preso: Node2D = null
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "fisga"; osso_corrente = "hand_r"; saida_corrente = Vector2(9, 0); anula = false
	func apos_acerto(alvo: Node2D) -> void:
		pegou = 2 if alvo.estado == "defendendo" else 1
		if pegou == 1: preso = alvo
		FxEsp.tocar(get_parent(), "kessa_prende" if pegou == 1 else "kessa_quebra", position, dir, 0.3, {})
		super.apos_acerto(alvo)
	## prendeu: o gancho vem cravado no adversário até ele chegar perto
	func _fisga(dt: float) -> void:
		if fase == "volta" and preso != null and is_instance_valid(preso):
			if _dono_golpeado() or t_fase > 0.55 or absf(preso.position.x - dono.position.x) < 66.0: vivo = false; queue_free(); return
			position = Vector2(preso.position.x - dir * 12.0, lerpf(position.y, preso.posicao_osso("spine_03").y + 4.0, 0.3))
			return
		super._fisga(dt)
	func explodir(com_fx := true) -> void:
		if fase == "voo" and com_fx and _round_valendo(): _voltar(); return
		vivo = false; queue_free()
	func _draw() -> void:
		if not is_instance_valid(dono): return
		var de := (_ponta_corrente() - position).round()
		var ate := Vector2(-dir * 5, 0)
		if (de - ate).x * dir <= 0.0:
			var n := maxi(1, int(de.distance_to(ate) / 6.0))
			var folga := 5.0 if fase == "voo" and pegou == 0 else 0.0     # indo: barriga; puxando: esticada
			for i in n + 1:
				var f := float(i) / n
				var q := ate.lerp(de, f) + Vector2(0, sin(f * PI) * folga + sin(f * 14.0 - tempo * 40.0) * (1.2 if folga > 0.0 else 0.0))
				if i % 2 == 0:
					FxEsp.r(self, q.x - 4, q.y - 3, 8, 6, T); FxEsp.r(self, q.x - 3, q.y - 2, 6, 4, ACO[1]); FxEsp.r(self, q.x - 3, q.y - 2, 6, 1, ACO[3])
					FxEsp.r(self, q.x - 1, q.y - 1, 2, 2, AZUL[4] if fmod(tempo * 12.0 + i * 0.5, 3.0) < 1.0 else AZUL[2])
				else:
					FxEsp.r(self, q.x - 4, q.y - 1, 8, 3, T); FxEsp.r(self, q.x - 4, q.y, 8, 1, ACO[2])
		# garra de cobre: cabo e três dentes curvos
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
		FxEsp.r(self, -6, -3, 8, 7, T); FxEsp.r(self, -5, -2, 6, 5, COBRE[1]); FxEsp.r(self, -5, -2, 6, 1, COBRE[2])
		var abre := 3 if fase == "voo" else 1
		for s in [-1, 1]:
			for j in 6:
				var x := 1 + j * 2; var y: int = s * (2 + (abre if j in [1, 2, 3] else (abre / 2 if j != 5 else 0)))
				FxEsp.r(self, x - 1, y - 1, 4, 4, T)
			for j in 6:
				var x := 1 + j * 2; var y: int = s * (2 + (abre if j in [1, 2, 3] else (abre / 2 if j != 5 else 0)))
				FxEsp.r(self, x, y, 2, 2, COBRE[2] if s < 0 else COBRE[1])
		FxEsp.r(self, 1, 0, 4, 1, AZUL[3])
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	l.ef["fase"] = "mira"
	Especiais._anim(l, "special" if l.esp["tipo"] == "kessa_dardo" else "corrente", vel)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	return _dardo(l) if l.esp["tipo"] == "kessa_dardo" else _corrente(l)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	l.boneco.vel = 1.0       # o gancho solta sozinho (Projetil._fisga vê que ela apanhou)

static func _boca(l: Lutador, d := 9.0) -> Vector2:
	return l.posicao_osso("hand_r") + Vector2(l.olhando * d, 0.0)

static func _dardo(l: Lutador) -> int:
	if l.ef["fase"] == "mira" and l.boneco.t * l.boneco.fps >= 3.2 and l.main_ref:
		l.ef["fase"] = "volta"
		var e: Dictionary = l.esp.duplicate()
		e["classe"] = Dardo
		e["vel"] = float(e["vel_fraco" if l.ef["fraco"] else "vel_forte"])
		l.main_ref.criar_objeto(l, e, _boca(l, 10.0))
		Especiais._fx(l, "kessa_disparo", _boca(l), 0.2, {})
		Som.tocar("golpe_fraco_magia", -3.0, 0.06); Som.tocar("ar_fraco", -6.0, 0.05)
	return 1 if Especiais._anim_acabou(l) else 0

static func _corrente(l: Lutador) -> int:
	var ef := l.ef
	match ef["fase"]:
		"mira":
			if l.boneco.t * l.boneco.fps >= 4.2 and l.main_ref:
				ef["fase"] = "voa"
				var e: Dictionary = l.esp.duplicate()
				e["classe"] = Gancho
				if ef["fraco"]: e["alcance"] = e["alcance_fraco"]
				ef["gancho"] = l.main_ref.criar_objeto(l, e, _boca(l, 12.0))
				Especiais._fx(l, "kessa_disparo", _boca(l), 0.2, {})
				Som.tocar("golpe_fraco_metal", -6.0, 0.05); Som.tocar("ar_forte", -8.0, 0.05)
		"voa":
			l.boneco.t_max = 6.9 / 15.0         # braço esticado enquanto a corrente corre
			var o = ef.get("gancho")
			var vivo: bool = o != null and is_instance_valid(o) and o.vivo
			if vivo and o.pegou == 1:
				ef["fase"] = "puxa"
				Especiais._solta(l); Especiais._anim(l, "corrente_puxa", 1.25)
				Som.tocar("golpe_forte_metal", -8.0, 0.05)
			elif not vivo or (o.fase == "volta" and absf(o.position.x - l.position.x) < 70.0):
				ef["fase"] = "volta"
				Especiais._solta(l); Especiais._anim(l, "corrente_volta", 0.8)
		"puxa", "volta":
			if Especiais._anim_acabou(l): return 1
	return 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, _p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"kessa_disparo":                     # anel de runas que abre na boca da manopla
			var r := 4.0 + k * 11.0
			for i in 10:
				var a := TAU * i / 10.0 + k
				FxEsp.r(ci, cos(a) * r * 0.45, sin(a) * r, 2, 2, AZUL[3 if i % 2 else 2])
			if k < 0.5: FxEsp.r(ci, 0, -2, 12.0 * (1.0 - k), 4, AZUL[4]); FxEsp.r(ci, 0, -1, 18.0 * (1.0 - k), 2, AZUL[3])
		"kessa_quebra":                      # lascas de luz para trás
			for i in 10:
				var a2 := PI + (FxEsp.h(i) - 0.5) * 3.4; var d := (3.0 + FxEsp.h(i + 11) * 20.0) * (1.0 - pow(1.0 - k, 2.0))
				var s := 3 if k < 0.4 and i % 3 == 0 else 2
				FxEsp.r(ci, cos(a2) * d, sin(a2) * d, s, s if k < 0.7 else 1, AZUL[clampi(4 - int(k * 4.0), 1, 4)])
			if k < 0.3: FxEsp.r(ci, -5, -5, 10, 10, AZUL[3]); FxEsp.r(ci, -3, -3, 6, 6, AZUL[4])
		"kessa_prende":                      # a runa da captura: losango que fecha em volta do alvo
			var l0 := 24.0 * (1.0 - minf(1.0, k * 2.2)) + 9.0
			for i in 4:
				var a3 := Vector2(l0, 0).rotated(PI * 0.5 * i); var b := Vector2(l0, 0).rotated(PI * 0.5 * (i + 1))
				FxEsp.lin(ci, a3, b, AZUL[1], 3); FxEsp.lin(ci, a3, b, AZUL[4] if k < 0.6 else AZUL[2], 1)
				FxEsp.r(ci, a3.x - 2, a3.y - 2, 4, 4, AZUL[3])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if e.get("tipo", "") == "kessa_dardo":
		if eu.projetil != null and is_instance_valid(eu.projetil): return 0.0
		if reage == "projetil_longe": return 0.6
		if reage != "" or op.estado in ["caido", "levantando"]: return 0.0
		return 0.5 if dist > 105.0 else 0.06
	if reage != "" or op.no_ar() or op.estado in ["caido", "levantando", "queda"]: return 0.0
	return 0.34 if dist > 70.0 and dist < 185.0 else 0.0
