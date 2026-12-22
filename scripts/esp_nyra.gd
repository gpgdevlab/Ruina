extends RefCounted
## NYRA VARENNE, a condutora. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Descarga (nyra_choque): soco com o bastão carregado. Se pegar, o adversário fica paralisado por um instante.
##     Quem já está paralisado não é paralisado de novo: leva um golpe comum (não dá para prender sem fim).
##   Chave de Perna (nyra_chave): mergulha com as pernas abertas, prende e derruba. Passa pela defesa; no vento ela fica no chão.

const T := Color8(30, 26, 8)
const RAIO := [Color8(120, 98, 14), Color8(206, 178, 26), Color8(250, 236, 84), Color8(255, 252, 190), Color8(255, 255, 246)]
const AGARRA := ["parado", "andando", "agachado", "golpe", "pouso", "defendendo", "atordoado", "preso", "especial"]

static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	if l.esp["tipo"] == "nyra_choque":
		l.ef["fase"] = "carrega"
		Especiais._anim(l, "special", vel)
		Especiais._seguir(l, "nyra_carga", l, "arma", 0.24, {})      # a carga junta na ponta do bastão
		Som.tocar("golpe_fraco_magia", -12.0, 0.1)
	else:
		l.ef["fase"] = "salta"
		Especiais._anim(l, "tesoura", vel)
		Som.tocar("ar_forte", -5.0, 0.05)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _choque(l, dt) if l.esp["tipo"] == "nyra_choque" else _chave(l, dt)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	l.boneco.vel = 1.0
	var op := l.oponente
	if op != null and is_instance_valid(op) and op.estado == "agarrado" and op.agarrado_por == l:
		op.agarrado_por = null; op.boneco.t_max = -1.0; op.estado = "parado"; op.tempo_estado = 0.0

# ================================================================ DESCARGA
static func _choque(l: Lutador, dt: float) -> int:
	var q := l.boneco.t * l.boneco.fps
	if l.ef["fase"] == "carrega" and q >= 3.0:
		l.ef["fase"] = "bate"
		Som.tocar("ar_forte", -4.0, 0.05)
	if l.ef["fase"] == "bate":
		if q < 4.6:                                   # o passo que leva o corpo junto
			l.position.x += l.olhando * (70.0 if l.ef["fraco"] else 150.0) * dt
			l._limitar()
		if q >= 4.0 and q < 7.0 and Especiais._op_ok(l) and not l.ja_acertou:
			var ponta := l.posicao_osso("arma")      # o choque sai do bastão, não do punho
			var op := l.oponente
			var g := Especiais._g(l)
			if op.estado == "preso": g.erase("prende")
			elif l.ef["fraco"]: g["prende"] = float(l.esp["prende_fraco"])
			l._acertar_com(g, [[l.posicao_osso("hand_r").lerp(ponta, 0.5), 10.0], [ponta, 11.0]])
			if l.ja_acertou:
				FxEsp.tocar(Especiais._pai(l), "nyra_estouro", ponta, l.olhando, 0.3, {})
				Som.tocar("golpe_forte_magia", -3.0, 0.05)
				if g.has("prende"): FxEsp.seguir(Especiais._pai(l), "nyra_presa", op, "spine_03", float(g["prende"]) + 0.25, {"alvo": op})
	return 1 if Especiais._anim_acabou(l) else 0

# ================================================================ CHAVE DE PERNA
static func _chave(l: Lutador, dt: float) -> int:
	var ef := l.ef; var op := l.oponente
	var q := l.boneco.t * l.boneco.fps
	match ef["fase"]:
		"salta":
			if q >= 1.5 and q < 5.0:
				l.position.x += l.olhando * (150.0 if ef["fraco"] else 285.0) * dt
				l._limitar()
			if q >= 3.0:
				var d := (op.position.x - l.position.x) * l.olhando if op else 999.0
				if op != null and Especiais._op_ok(l) and not op.oculto and op.position.y > -6.0 and op.estado in AGARRA and d > 0.0 and d <= float(l.esp["alcance"]):
					op._ser_agarrado(l)
					l.ja_acertou = true
					ef["fase"] = "torce"
					l.aviso_luta.emit(l, "CHAVE DE PERNA")
					Especiais._anim(l, "tesoura_gira", 1.0)
					Som.tocar("golpe_fraco", -4.0, 0.05)
					return 0
			if q >= 5.6 or Especiais._anim_acabou(l):
				ef["fase"] = "errou"
				Especiais._anim(l, "tesoura_erra", 1.0)
		"torce":
			if op == null or op.estado != "agarrado":
				ef["fase"] = "levanta"
			elif q >= 1.2:
				ef["fase"] = "levanta"
				op.estado = "parado"; op.agarrado_por = null; op.boneco.t_max = -1.0
				var g := Especiais._g(l, {"derruba": true, "altura": "agarrao", "chip": 0.0})
				op.receber(l, g, op.posicao_osso("spine_03"), l.position.x)
				FxEsp.tocar(Especiais._pai(l), "nyra_poeira", Vector2(op.position.x, 0.0), l.olhando, 0.4, {})
				Som.tocar("queda", -2.0, 0.0)
				if l.main_ref: l.main_ref.tremor = maxf(l.main_ref.tremor, 0.14); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 2)
		"levanta", "errou":
			if ef["fase"] == "errou" and q >= 2.0 and not ef.has("bateu"):
				ef["bateu"] = true
				Som.tocar("queda", -9.0, 0.0)
				Especiais._fx(l, "nyra_poeira", Vector2(l.position.x, 0.0), 0.3, {})
			if Especiais._anim_acabou(l): return 1
	return 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"nyra_carga":
			for i in 3: _raio(ci, Vector2.ZERO, Vector2(6.0 + 8.0 * k, 0).rotated(TAU * i / 3.0 + floorf(t * 30.0) * 1.7), int(t * 30.0) + i * 7, 1)
			FxEsp.r(ci, -2, -2, 4, 4, RAIO[4])
		"nyra_estouro":
			var n := int(t * 30.0)
			for i in 8:
				var a := TAU * i / 8.0 + 0.3
				_raio(ci, Vector2(3, 0).rotated(a), Vector2(10.0 + 24.0 * minf(1.0, k * 2.4), 0).rotated(a), n + i * 5, 3 if k < 0.45 else 1)
			if k < 0.35: FxEsp.r(ci, -7, -7, 14, 14, RAIO[2]); FxEsp.r(ci, -5, -5, 10, 10, RAIO[4])
		"nyra_presa":
			# enquanto o adversário estiver paralisado, faíscas correm pelo corpo dele
			var alvo = p.get("alvo")
			if alvo == null or not is_instance_valid(alvo) or alvo.estado != "preso": return
			var m := int(t * 16.0)
			for i in 4:
				var y := -30.0 + FxEsp.h(m * 3 + i) * 74.0; var x := -15.0 + FxEsp.h(m * 5 + i + 40) * 12.0
				_raio(ci, Vector2(x, y), Vector2(x + 14.0 + FxEsp.h(m + i) * 12.0, y + (FxEsp.h(m + i * 9) - 0.5) * 22.0), m * 4 + i, 2 if i == 0 else 1)
		"nyra_poeira":
			for i in 10:
				var s := 3 if k < 0.5 else 2
				FxEsp.r(ci, (FxEsp.h(i) - 0.5) * 74.0 * (0.35 + k), -k * 13.0 * FxEsp.h(i + 9) - s, s + 1, s, Color8(150, 138, 130, int(220 * (1.0 - k))))

## linha quebrada de pixel: contorno escuro, miolo claro
static func _raio(ci: CanvasItem, a: Vector2, b: Vector2, s: int, larg: int) -> void:
	var de := a; var n := 4; var lado := (b - a).orthogonal().normalized()
	var pts := [a]
	for i in range(1, n + 1):
		pts.append(b if i == n else a.lerp(b, float(i) / n) + lado * (FxEsp.h(s * 7 + i) - 0.5) * 11.0)
	for i in range(1, pts.size()): FxEsp.lin(ci, de, pts[i], RAIO[1], larg + 1); de = pts[i]
	de = a
	for i in range(1, pts.size()): FxEsp.lin(ci, de, pts[i], RAIO[4] if s % 2 else RAIO[3], maxi(1, larg - 1)); de = pts[i]

# ================================================================ CPU
static func vale(_eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if reage != "" or op.no_ar() or op.estado in ["caido", "levantando", "queda"]: return 0.0
	if e.get("tipo", "") == "nyra_choque":
		if op.estado == "defendendo" or op.estado == "preso": return 0.0
		return 0.3 if dist > 48.0 and dist < 92.0 else 0.02
	if op.estado == "defendendo" and dist < 112.0: return 0.5
	return 0.2 if dist > 58.0 and dist < 112.0 else 0.0
