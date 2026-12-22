extends RefCounted
## CÁSSIO VERDAN, o detetive de fora. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Fora do Lugar (cassio_tiro): tiro que teleporta. Se pegar, o adversário some num clarão, reaparece no alto e cai; o dano maior
##     é a batida no chão. Defendido, é só um tiro.
##   Interrogatório (cassio_inter): cinco socos (quadros 2, 4, 6, 8 e 12). Para no meio se errar ou se for defendido.

const T := Color8(20, 8, 26)
const RO := [Color8(120, 14, 62), Color8(214, 30, 104), Color8(255, 66, 142), Color8(255, 160, 200), Color8(255, 236, 244)]
const VE := [Color8(8, 82, 34), Color8(20, 158, 62), Color8(64, 232, 104), Color8(176, 255, 190), Color8(238, 255, 240)]   # o teleporte
const ALTO := -112.0
const T_SOME := 0.15        # o corpo afina e some no clarão
const T_VAZIO := 0.17       # não está em lugar nenhum; um ponto de luz avisa onde ele volta
const T_VOLTA := 0.13       # reaparece lá em cima, parado no ar, e cai
const HITS := [2.0, 4.0, 6.0, 8.0, 12.0]

class Tiro extends Projetil:
	var op: Lutador = null
	var etapa := ""          # "" voando; some, vazio, volta, cai, fecha
	var te := 0.0
	var foi := 0.0
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); tipo = "reto"
	func ativo() -> bool: return etapa == "" and super.ativo()
	func pode_anular() -> bool: return etapa == "" and super.pode_anular()
	func ameaca() -> bool: return etapa == ""
	func voador() -> bool: return etapa == ""
	func apos_acerto(a: Node2D) -> void:
		var l := a as Lutador
		if l != null and l.estado == "preso" and l.preso_tipo == "teleporte" and is_instance_valid(dono) and l.preso_por == dono:
			op = l; etapa = "some"; te = 0.0; z_index = 9
			op.invencivel = true
			position = Vector2(op.position.x, op.position.y - 46.0).round()
			Som.tocar("golpe_forte_magia", -3.0, 0.05)
		else: explodir()
	func explodir(com_fx := true) -> void:
		if etapa != "": return
		if vivo and com_fx: FxEsp.tocar(get_parent(), "cassio_estouro", position + Vector2(dir * 6.0, 0.0), dir, 0.24, {"verde": true})
		super.explodir(com_fx)
	## 0 = corpo normal; 1 = um fio de luz
	func _afina(k: float) -> void:
		op.boneco.scale = Vector2(maxf(0.06, 1.0 - k * k), 1.0 + 0.18 * k)
		op.boneco.modulate = Color.WHITE.lerp(Color(0.35, 2.6, 0.6), minf(1.0, k * 1.6))
	## devolve o corpo do adversário como ele era (vale em qualquer saída: fim do round, reinício, troca de cena)
	func _devolve() -> void:
		if op == null or not is_instance_valid(op): return
		op.boneco.scale = Vector2.ONE; op.boneco.position.y = 0.0; op.boneco.modulate = Color.WHITE
		op.boneco.visible = true; op.sombra.visible = true
	func _exit_tree() -> void:
		if etapa in ["some", "vazio", "volta"] and op != null and is_instance_valid(op):
			_devolve()
			if op.estado == "preso" and op.preso_tipo == "teleporte": op.invencivel = false; op.tempo_estado = op.duracao_estado
	func _despeja() -> void:
		_devolve()
		if op.estado == "preso": op.tempo_estado = op.duracao_estado      # o jogo solta quem está preso no alto: ele cai
		etapa = "cai"; te = 0.0
	func _physics_process(dt: float) -> void:
		if etapa == "":
			super._physics_process(dt); foi = absf(position.x - x0); queue_redraw(); return
		if op == null or not is_instance_valid(op): vivo = false; queue_free(); return
		if op.congelado > 0.0 and etapa == "some": return
		te += dt; queue_redraw()
		# o round acabou ou recomeçou com ele guardado: solta na hora
		if etapa in ["some", "vazio", "volta"] and op.estado != "preso":
			_devolve(); etapa = "fecha"; te = 0.0; return
		match etapa:
			"some":
				var k := clampf(te / T_SOME, 0.0, 1.0); _afina(k)
				if k >= 1.0: op.boneco.visible = false; op.sombra.visible = false; etapa = "vazio"; te = 0.0
			"vazio":
				if te >= T_VAZIO:
					op.position.y = ALTO; position.y = ALTO - 46.0; op.boneco.visible = true; _afina(1.0)
					etapa = "volta"; te = 0.0; Som.tocar("golpe_forte_magia", -5.0, 0.12)
			"volta":
				_afina(1.0 - clampf(te / 0.09, 0.0, 1.0))
				if te >= T_VOLTA: _despeja()
			"cai":
				if op.estado == "queda" and op.position.y + op.vel.y * dt >= -1.0:
					_bate(); etapa = "fecha"; te = 0.0
				elif op.estado not in ["queda", "preso"] or te > 1.5: etapa = "fecha"; te = 0.0
			"fecha":
				if te >= 0.16: vivo = false; queue_free()
	## a batida no chão: é aqui que mora o dano
	func _bate() -> void:
		if not is_instance_valid(dono) or not dono.controle or not op.controle: return
		var d := float(esp.get("dano_queda", 74.0)); var p := Vector2(op.position.x, -8.0)
		op.vida = maxf(0.0, op.vida - d); op.flash = 1.0
		FxEsp.tocar(get_parent(), "cassio_queda", Vector2(op.position.x, 0.0), dir, 0.45, {})
		Som.tocar("queda", 0.0, 0.0)
		op.acertou.emit(dono, op, d, p, false)
		if op.soak: print("[soak] f=%d queda %s(%s) dano=%.0f" % [Engine.get_physics_frames(), op.personagem, op.name, d])
		if op.vida <= 0.0: op.nocauteado.emit(op)
	func _draw() -> void:
		if etapa == "":
			draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1)); _bala(); draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE); return
		match etapa:
			"some": _clarao(clampf(te / T_SOME, 0.0, 1.0), false)
			"vazio":
				var k := te / T_VAZIO
				_resto(k)
				var y := ALTO - 46.0 - position.y; var r := roundf(3.0 + 9.0 * k)      # aviso de onde ele volta
				FxEsp.r(self, -r, y, r * 2 + 1, 1, VE[2]); FxEsp.r(self, 0, y - r, 1, r * 2 + 1, VE[2]); FxEsp.r(self, -2, y - 2, 5, 5, VE[4])
			"volta": _clarao(clampf(te / T_VOLTA, 0.0, 1.0), true)
			"cai":
				if te < 0.16: _resto(te / 0.16)
	## coluna de luz em volta do corpo: fecha quando ele some, abre quando ele volta
	func _clarao(k: float, volta: bool) -> void:
		var a := 1.0 - k if volta else k
		var w := roundf(lerpf(22.0, 2.0, a)); var h := roundf(lerpf(40.0, 60.0, a))
		FxEsp.r(self, -w, -h, w * 2, h * 2, Color(VE[2], 0.38)); FxEsp.r(self, -w * 0.6, -h - 4, w * 1.2, h * 2 + 8, Color(VE[2], 0.3))
		FxEsp.r(self, -w - 2, -h * 0.7, 2, h * 1.4, VE[1]); FxEsp.r(self, w, -h * 0.7, 2, h * 1.4, VE[1])
		FxEsp.r(self, -w, -h, 1, h * 2, VE[3]); FxEsp.r(self, w - 1, -h, 1, h * 2, VE[3])
		if a > 0.55: FxEsp.r(self, -2, -h, 5, h * 2, VE[3]); FxEsp.r(self, -1, -h - 6, 3, h * 2 + 12, VE[4])
	## fagulhas que ficam onde o corpo estava
	func _resto(k: float) -> void:
		for i in 14:
			var x := (FxEsp.h(i) - 0.5) * (12.0 + 50.0 * k); var y := (FxEsp.h(i + 30) - 0.5) * 92.0 - 16.0 * k
			var g := 3 if k < 0.4 else (2 if k < 0.75 else 1)
			FxEsp.r(self, x, y, g, g, VE[2 + i % 3])
	func _bala() -> void:
		var c := minf(26.0, foi)
		FxEsp.r(self, -c, 0, c, 1, VE[1]); FxEsp.r(self, -c * 0.6, -1, c * 0.6, 3, VE[1]); FxEsp.r(self, -c * 0.4, 0, c * 0.4, 1, VE[3])
		FxEsp.r(self, -7, -4, 15, 9, VE[1]); FxEsp.r(self, -5, -5, 10, 11, VE[1]); FxEsp.r(self, -5, -3, 13, 7, VE[2]); FxEsp.r(self, -1, -2, 9, 5, VE[3]); FxEsp.r(self, 3, -1, 6, 3, VE[4])
		var g := int(tempo * 24.0) % 4
		FxEsp.r(self, -12 - g * 3, -7 + g * 2, 2, 2, VE[2]); FxEsp.r(self, -16 - g * 2, 6 - g * 2, 2, 2, VE[3])

static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"; l.ef["n"] = 0
	Especiais._anim(l, "special" if l.esp["tipo"] == "cassio_tiro" else "inter", vel)
	if l.esp["tipo"] == "cassio_inter": Som.tocar("ar_fraco", -4.0, 0.05)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	l.boneco.vel = 1.0

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _tiro(l) if l.esp["tipo"] == "cassio_tiro" else _inter(l, dt)

static func _tiro(l: Lutador) -> int:
	if int(l.ef["n"]) == 0 and l.boneco.t * l.boneco.fps >= 5.0:
		l.ef["n"] = 1
		var boca := l.posicao_osso("hand_r") + Vector2(l.olhando * 18.0, -4.0)
		if l.main_ref:
			var e: Dictionary = l.esp.duplicate()
			e["classe"] = Tiro; e["vel"] = float(l.esp["vel_fraco" if l.ef["fraco"] else "vel_forte"])
			l.main_ref.criar_objeto(l, e, boca)
		Especiais._fx(l, "cassio_boca", boca + Vector2(l.olhando * 5.0, 1.0), 0.16, {})      # clarão na ponta do cano; o tiro nasce em "boca"
		Som.tocar("golpe_fraco_magia", -3.0, 0.05); Som.tocar("ar_forte", -8.0, 0.05)
	return 1 if Especiais._anim_acabou(l) else 0

static func _inter(l: Lutador, dt: float) -> int:
	var ef := l.ef; var op := l.oponente; var q := l.boneco.t * l.boneco.fps
	var n: int = ef["n"]; var total := 3 if ef["fraco"] else 5
	if n < total:
		var ini: float = HITS[n]
		# entre um soco e outro o pé da frente acompanha o adversário
		if op != null and absf(op.position.x - l.position.x) > 47.0 and q > 0.8:
			l.position.x += l.olhando * (210.0 if n == 0 else 150.0) * dt; l._limitar()
		if q >= ini and not ef.has("sai%d" % n):
			ef["sai%d" % n] = true; l.ja_acertou = false; Som.tocar("ar_fraco" if n < 4 else "ar_forte", -8.0, 0.08)
		if q >= ini and q < ini + 1.5:
			if not l.ja_acertou and Especiais._op_ok(l):
				var mao := l.posicao_osso("hand_l" if n in [0, 2] else "hand_r"); var fim := n == 4
				var g := Especiais._g(l, {"dano": float(l.esp["danos"][n]), "hitstop": 0.15 if fim else 0.05})
				if fim: g["lanca"] = true
				elif n == total - 1: g["empurra"] = 190.0
				l._acertar_com(g, [[mao, 11.0], [mao - Vector2(l.olhando * 12.0, 0.0), 11.0]] if not fim else [[mao, 14.0], [mao + Vector2(0.0, 22.0), 14.0], [mao + Vector2(l.olhando * 8.0, 40.0), 14.0]])
				if l.ja_acertou:
					ef["pegou"] = n
					FxEsp.tocar(Especiais._pai(l), "cassio_estouro", mao + Vector2(l.olhando * 6.0, 0.0), l.olhando, 0.3 if fim else 0.16, {"r": 26.0 if fim else 13.0})
		elif q >= ini + 1.5:
			ef["n"] = n + 1
			# errou, foi defendido duas vezes ou a versão fraca acabou: recolhe
			var pegou: bool = int(ef.get("pegou", -1)) == n
			if n + 1 >= total or not pegou or (n >= 1 and Especiais._defendeu(l)):
				if n < 4: ef["n"] = 9; l.boneco.t = 15.0 / l.boneco.fps; l.boneco.vel = 0.8 if not pegou else 1.0
	return 1 if Especiais._anim_acabou(l) else 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"cassio_boca":
			for i in 5:
				var v := Vector2(18.0 - absf(i - 2) * 5.0, 0).rotated((i - 2) * 0.5) * (1.0 - k * 0.6)
				FxEsp.lin(ci, Vector2.ZERO, v, VE[2], 3); FxEsp.lin(ci, Vector2.ZERO, v * 0.7, VE[4], 1)
			FxEsp.r(ci, -3, -3, 6, 6, VE[4])
		"cassio_estouro":
			var c := VE if p.get("verde", false) else RO
			var r := float(p.get("r", 18.0)) * (0.5 + 0.5 * k)
			for i in 8:
				var a := TAU * i / 8.0 + 0.2; var d := Vector2(r, 0).rotated(a) * (1.0 if i % 2 == 0 else 0.6)
				FxEsp.lin(ci, d * (0.25 + 0.6 * k), d, c[2] if k < 0.6 else c[1], 3 if k < 0.4 else 1)
			if k < 0.4: FxEsp.r(ci, -4, -4, 8, 8, c[3]); FxEsp.r(ci, -2, -2, 5, 5, c[4])
		"cassio_queda":
			for i in 12:
				var s := 3 if k < 0.5 else 2; var lado := (FxEsp.h(i) - 0.5) * 2.0
				FxEsp.r(ci, lado * 54.0 * (0.3 + k), -s - sin(k * PI) * 18.0 * FxEsp.h(i + 20), s + 1, s, Color(Color8(170, 156, 146) if i % 3 else VE[2], 1.0 - k))
			var w := 20.0 + 46.0 * k
			if k < 0.6: FxEsp.r(ci, -w, -1, w * 2.0, 2 if k < 0.3 else 1, VE[2])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["caido", "levantando", "queda", "preso"]: return 0.0
	if e.get("tipo", "") == "cassio_tiro":
		if eu.projetil != null and is_instance_valid(eu.projetil): return 0.0
		if reage == "projetil_longe": return 0.5
		if reage != "" or op.estado == "defendendo": return 0.0
		return 0.36 if dist > 100.0 else 0.03
	if reage != "" or op.no_ar(): return 0.0
	if op.estado == "defendendo": return 0.04
	return 0.3 if dist > 44.0 and dist < 88.0 else 0.0
