extends RefCounted
## TISNE, a mancha do sol: Rajada de Manchas, Eclipse e o planar (gancho_ar em dados_tisne.gd).
## O estado do especial em andamento fica em l.ef (zerado a cada uso). Tudo é desenhado por código, em fileiras de
## pixels: a "tinta viva" é uma massa de bolas irregulares (contorno escuro, coroa dourada, miolo preto-violeta).

const T := Color8(16, 8, 24)
const SOL := [Color8(150, 70, 12), Color8(236, 124, 14), Color8(255, 178, 44), Color8(255, 216, 110), Color8(255, 244, 176)]
const MAN := [Color8(12, 8, 24), Color8(22, 16, 42), Color8(40, 30, 72), Color8(72, 56, 118), Color8(138, 106, 190)]

# ================================================================ PLANAR
const PLANA_MAX := 0.6      # s por pulo
const PLANA_VEL := 46.0     # px/s de queda planando
const PLANA_ALTO := 10.0    # px do chão em que já não plana

## chamado no começo de Lutador._no_ar, com o estado "pulo"
static func no_ar(l: Lutador, e: Dictionary, dt: float) -> void:
	if l.tempo_estado <= dt * 1.5 or not l.has_meta("ti_usou"):   # pulo novo
		l.set_meta("ti_usou", 0.0); l.set_meta("ti_plana", false)
		l.set_meta("ti_cpu", l.ia != null and randf() < 0.35)      # a CPU também plana, às vezes
	var usou: float = l.get_meta("ti_usou")
	var planava: bool = l.get_meta("ti_plana")
	var quer: bool = float(e.get("y", 0.0)) < -0.5 or bool(l.get_meta("ti_cpu"))
	var pode: bool = quer and l.vel.y > 0.0 and usou < PLANA_MAX and l.position.y < -PLANA_ALTO and not l.golpe.get("salto", false)
	if pode:
		l.set_meta("ti_usou", usou + dt)
		if not planava:
			l.set_meta("ti_plana", true)
			Som.tocar("ar_fraco", -10.0, 0.05)
			FxEsp.seguir(l.camada_fx if l.camada_fx else l.get_parent(), "tisne_bruma", l, "", 1.2, {}, Vector2.ZERO, 9)
		# com um golpe no ar ele ainda plana, só que desce mais depressa
		var alvo := PLANA_VEL if l.golpe.is_empty() else PLANA_VEL * 2.2
		l.vel.y = move_toward(l.vel.y, alvo, 2600.0 * dt)
		l.vel.y -= Lutador.GRAVIDADE * dt                          # o _no_ar soma a gravidade logo depois
		l.vel.x = move_toward(l.vel.x, clampf(float(e.get("x", 0.0)), -1.0, 1.0) * 80.0, 260.0 * dt)
		if l.golpe.is_empty() and l.boneco.pedido != "jump_planar": l.tocar("jump_planar", 1.2, true)
	elif planava:
		l.set_meta("ti_plana", false); l.set_meta("ti_usou", PLANA_MAX)   # soltou: não volta a planar neste pulo
		if l.golpe.is_empty() and l.boneco.pedido == "jump_planar":
			l.tocar("jump", 1.0, true); l.boneco.t = l.boneco.duracao() * 0.66

# ================================================================ ENTRADA
const SAI := [4.15, 6.15, 8.15, 10.15]      # quadro em que cada soco da rajada solta a mancha
const MAO := ["hand_r", "hand_l", "hand_r", "hand_l"]

static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	if l.esp.get("tipo", "") == "tisne_rajada":
		l.ef["fase"] = "rajada"; l.ef["n"] = 0
		l.tocar("special", vel * (1.12 if l.ef["fraco"] else 1.0), true)
		Especiais._seguir(l, "tisne_coroa", l, "spine_03", 0.3, {"r": 5.0}, Vector2(l.olhando * 6.0, -13.0))
	else:
		l.ef["fase"] = "recolhe"
		l.ef["t_rec"] = 0.36 if l.ef["fraco"] else 0.46
		l.tocar("eclipse", 6.6 / 15.0 / float(l.ef["t_rec"]), true)
		l.boneco.t_max = 6.4 / 15.0
		l.ef["escuro"] = Especiais._seguir(l, "tisne_escuro", l, "spine_03", 1.3, {"rec": l.ef["t_rec"]})
		if l.ef["escuro"]: l.ef["escuro"].z_index = 8     # atrás dos lutadores: só o palco escurece
		Especiais._seguir(l, "tisne_coroa", l, "spine_03", float(l.ef["t_rec"]), {"r": 9.0, "suga": true}, Vector2(l.olhando * 5.0, -8.0))

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	match l.ef.get("fase", ""):
		"rajada": return _rajada(l)
		"recolhe", "explode", "refaz": return _eclipse(l)
	return 1

# ================================================================ RAJADA DE MANCHAS
static func _rajada(l: Lutador) -> int:
	var n: int = l.ef["n"]
	if n < 4 and l.boneco.t * l.boneco.fps >= float(SAI[n]):
		l.ef["n"] = n + 1
		_soltar(l, n)
	if l.boneco.t >= l.boneco.duracao() or not l.boneco.tocando(): return 1
	return 0

static func _soltar(l: Lutador, n: int) -> void:
	if l.main_ref == null: return
	var fraco: bool = l.ef["fraco"]; var ultima := n == 3
	var e: Dictionary = l.esp.duplicate()
	e["tipo"] = "tisne_mancha"
	e["vel"] = float(e["vel_fraco" if fraco else "vel_forte"])
	e["alcance"] = float(e["alcance_fraco"]) if fraco else float(e["alcance"])
	e["caixa"] = [-11, -9, 24, 28]                    # a mancha pinga: pega quem está agachado
	if ultima:
		e["dano"] = float(e["dano_fim"]); e["empurra"] = 190.0; e["atordoa"] = 0.5; e["hitstop"] = 0.1
	var mao := l.posicao_osso(MAO[n])
	var pr: Projetil = l.main_ref.criar_objeto(l, e, Vector2(mao.x + l.olhando * 10.0, clampf(mao.y, -84.0, -70.0)))
	pr.golpe["forca"] = "especial" if ultima else "fraco"   # quatro batidas pequenas: não pode quebrar a guarda sozinha
	pr.set_meta("r", 11.0 if ultima else 8.5)
	var j = l.ef.get("jorro")
	if j == null or not is_instance_valid(j):
		j = FxEsp.tocar(Especiais._pai(l), "tisne_jorro", Vector2.ZERO, 1, 4.0, {"objs": [], "resp": [], "dono": l})
		l.ef["jorro"] = j
	if j: (j.p["objs"] as Array).append({"o": pr, "pos": pr.position, "dir": pr.dir, "r": pr.get_meta("r"), "vivo": true, "t": j.t})
	Som.tocar("golpe_fraco_magia", -5.0 if not ultima else -2.0, 0.08)

# ================================================================ ECLIPSE
static func _eclipse(l: Lutador) -> int:
	var ef := l.ef
	match ef["fase"]:
		"recolhe":
			if l.tempo_estado >= float(ef["t_rec"]):
				ef["fase"] = "explode"; ef["t_x"] = l.tempo_estado
				ef["raio"] = float(l.esp["raio_fraco" if ef["fraco"] else "raio_forte"])
				Especiais._sumir(l)                         # o corpo vira a onda: some (e não apanha) só enquanto ela abre
				l.boneco.t_max = -1.0
				var o := Especiais._fx(l, "tisne_onda", Vector2(l.position.x, 0.0), 0.5, {"raio": ef["raio"]})
				if o: o.z_index = 22
				Som.tocar("explosao", 0.0, 0.03); Som.tocar("golpe_forte_magia", -4.0, 0.03)
				if l.main_ref: l.main_ref.tremor = 0.22; l.main_ref.tremor_forca = 2
		"explode":
			var tx := l.tempo_estado - float(ef["t_x"])
			var op := l.oponente
			if tx <= 0.24 and not l.ja_acertou and op and Especiais._op_ok(l):
				var raio := raio_onda(tx / 0.5, float(ef["raio"]))
				if absf(op.position.x - l.position.x) <= raio + 13.0 and op.position.y > -62.0:
					l.ja_acertou = true
					op.levar(l, Especiais._g(l), op.posicao_osso("spine_03"), l.position.x, "")
			if tx >= 0.16 and not ef.has("junta"):
				ef["junta"] = true
				Especiais._fx(l, "tisne_junta", Vector2(l.position.x, 0.0), 0.2, {})
			if tx >= 0.32:
				Especiais._aparecer(l)
				ef["fase"] = "refaz"; ef["t_r"] = l.tempo_estado
				l.tocar("eclipse", 1.05, true)
				l.boneco.t = 9.02 / 15.0
		"refaz":   # volta inteira punível: levanta de encolhido
			if l.boneco.t >= l.boneco.duracao() - 0.02:
				Especiais._fim(l, 0.0 if l.ja_acertou else float(l.esp.get("parado", 0.16)))
	return 0

## raio da onda (px) no instante k (0..1 da vida do efeito): abre depressa e freia
static func raio_onda(k: float, mx: float) -> float:
	return lerpf(14.0, mx, 1.0 - pow(1.0 - clampf(k / 0.5, 0.0, 1.0), 2.2))

## golpe chegando durante o especial: 0 = apanha normal, 1 = segurou, 2 = passou sem acertar
static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	l.ef.erase("jorro")      # as manchas já soltas seguem o caminho delas

# ================================================================ DESENHO
## massa de tinta viva: bolas [centro, raio]; cada camada cobre todas, então elas se fundem numa mancha só
static func massa(ci: CanvasItem, bolas: Array, t: float, coroa := 1.0) -> void:
	_camada(ci, bolas, t, 2.0, T, Vector2.ZERO)
	_camada(ci, bolas, t, 1.0, SOL[2] if coroa > 0.5 else SOL[1], Vector2.ZERO)
	_camada(ci, bolas, t, 0.0, MAN[0], Vector2.ZERO)
	_camada(ci, bolas, t, -2.0, MAN[1], Vector2(-0.6, -0.8))
	_camada(ci, bolas, t, -4.5, MAN[2], Vector2(-1.2, -1.6))
	_camada(ci, bolas, t, -7.0, MAN[3], Vector2(-1.8, -2.4))

static func _camada(ci: CanvasItem, bolas: Array, t: float, cresce: float, c: Color, desl: Vector2) -> void:
	for i in bolas.size():
		var r: float = float(bolas[i][1]) + cresce
		if r < 1.0: continue
		var o: Vector2 = ((bolas[i][0] as Vector2) + desl).round()
		var n := int(r)
		for y in range(-n, n + 1):
			var m := sqrt(maxf(0.0, r * r - y * y))
			var a := roundf(m + sin(y * 1.1 + t * 17.0 + i * 2.3) * 0.9)     # borda viva
			var b := roundf(m + sin(y * 1.4 - t * 13.0 + i * 1.7) * 0.9)
			if a + b < 1.0: continue
			ci.draw_rect(Rect2(o.x - a, o.y + y, a + b, 1), c)

## gotas com coroa, pequenas (respingo)
static func _gota(ci: CanvasItem, q: Vector2, s: int) -> void:
	q = q.round()
	ci.draw_rect(Rect2(q.x - s - 1, q.y - s, s * 2 + 3, s * 2 + 1), SOL[2]); ci.draw_rect(Rect2(q.x - s, q.y - s - 1, s * 2 + 1, s * 2 + 3), SOL[2])
	ci.draw_rect(Rect2(q.x - s, q.y - s, s * 2 + 1, s * 2 + 1), MAN[0])
	if s > 0: ci.draw_rect(Rect2(q.x - s, q.y - s, 1, 1), MAN[3])

static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"tisne_jorro": _jorro(ci, t, p)
		"tisne_coroa": _coroa(ci, t, p, k)
		"tisne_escuro": _escuro(ci, t, p)
		"tisne_onda": _onda(ci, t, p, k)
		"tisne_junta": _junta(ci, t, k)
		"tisne_bruma": _bruma(ci, t, p)

## o jorro: as quatro manchas coladas por fios de tinta; some quando a última estoura
static func _jorro(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var objs: Array = p["objs"]; var resp: Array = p["resp"]
	var bolas := []
	for i in objs.size():
		var d: Dictionary = objs[i]
		if d["vivo"]:
			var o = d["o"]
			if is_instance_valid(o) and o.vivo: d["pos"] = (o as Node2D).position
			else:
				d["vivo"] = false; resp.append([d["pos"] + Vector2(int(d["dir"]) * 6.0, 4.0), t, int(d["dir"]), float(d["r"])])
	for i in objs.size():
		var d: Dictionary = objs[i]
		if not d["vivo"]: continue
		var c: Vector2 = d["pos"] + Vector2(0.0, 3.0 + sin(t * 14.0 + i * 1.9) * 2.5)
		var r: float = d["r"]; var dir := float(d["dir"])
		bolas.append([c, r])
		bolas.append([c + Vector2(dir * r * 0.55, -r * 0.35 + sin(t * 20.0 + i) * 1.5), r * 0.62])      # beiço da frente
		bolas.append([c + Vector2(-dir * r * 0.3, r * 0.75), r * 0.5])                                   # pingo
		# fio de tinta até a mancha de trás (ou a cauda, se não houver)
		var atras := c - Vector2(dir * 26.0, 0.0)
		var elo := false
		if i + 1 < objs.size() and objs[i + 1]["vivo"]:
			var q: Vector2 = objs[i + 1]["pos"] + Vector2(0.0, 3.0)
			if c.distance_to(q) < 78.0: atras = q; elo = true
		elif i + 1 == objs.size() and t - float(d["t"]) < 0.1 and is_instance_valid(p["dono"]) and p["dono"].estado == "especial":
			atras = p["dono"].posicao_osso(MAO[mini(i, 3)]); elo = true      # ainda sai do punho
		var passos := clampi(int(c.distance_to(atras) / 4.0), 2, 18)
		for s in range(1, passos):
			var f := float(s) / passos
			var barriga := sin(PI * f) * 4.0 + sin(f * 9.0 - t * 22.0 + i) * 2.0
			var rr := lerpf(r * 0.7, 4.4, sin(PI * f)) if elo else lerpf(r * 0.7, 1.2, f)
			bolas.append([c.lerp(atras, f) + Vector2(0.0, barriga), rr])
	if not bolas.is_empty(): massa(ci, bolas, t)
	for i in objs.size():       # fagulhas da coroa
		if not objs[i]["vivo"]: continue
		var c2: Vector2 = objs[i]["pos"]
		for j in 3:
			var ph := fposmod(t * 4.0 + FxEsp.h(i * 5 + j), 1.0)
			var q2 := c2 + Vector2(-float(objs[i]["dir"]) * ph * 16.0, (FxEsp.h(i * 7 + j) - 0.5) * 20.0 - ph * 5.0)
			FxEsp.r(ci, q2.x, q2.y, 2 if ph < 0.5 else 1, 1, SOL[4] if ph < 0.4 else SOL[2])
	var algum := false
	for s in resp:
		var kk := (t - float(s[1])) / 0.3
		if kk >= 1.0: continue
		algum = true
		_respingo(ci, s[0], kk, int(s[2]), float(s[3]))
	if bolas.is_empty() and not algum and t > 0.1: (ci as FxEsp.EfeitoCod).vida = t

static func _respingo(ci: CanvasItem, c: Vector2, k: float, dir: int, r: float) -> void:
	if k < 0.45:
		var rr := r * (1.1 - k)
		massa(ci, [[c, rr], [c + Vector2(-dir * 3, -rr * 0.9), rr * 0.5], [c + Vector2(-dir * 2, rr * 0.9), rr * 0.6]], k * 3.0)
		if k < 0.25:          # lascas do estouro, tortas, só para trás e para os lados
			for j in 5:
				var a1 := PI + (j - 2) * 0.62 + (FxEsp.h(j + 2) - 0.5) * 0.3
				var u1 := Vector2(cos(a1) * dir, sin(a1))
				FxEsp.lin(ci, c + u1 * (rr + 2.0), c + u1 * (rr + 6.0 + FxEsp.h(j + 40) * 8.0), SOL[4] if j % 2 == 0 else SOL[2])
	for i in 9:
		var ang := PI + (FxEsp.h(i) - 0.5) * 4.6
		var d := (4.0 + FxEsp.h(i + 9) * 24.0) * (1.0 - pow(1.0 - k, 2.0))
		var q := c + Vector2(cos(ang) * d * dir, sin(ang) * d + k * k * 16.0)
		_gota(ci, q, 1 if k < 0.6 and i % 2 == 0 else 0)

## coroa do eclipse acesa no peito: disco preto, aro irregular e raios; "suga" = fios de luz entrando nele
static func _coroa(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var r := float(p.get("r", 8.0)) * minf(1.0, k * 3.0 + 0.2)
	if p.get("suga", false):
		for i in 14:
			var ph := fposmod(t * 2.6 + FxEsp.h(i), 1.0)
			var ang := TAU * i / 14.0 + FxEsp.h(i + 4) * 0.5
			var d0 := lerpf(62.0, r, ph * ph); var d1 := lerpf(62.0, r, minf(1.0, ph * ph + 0.16))
			var u := Vector2(cos(ang), sin(ang) * 0.85)
			FxEsp.lin(ci, u * d0, u * d1, SOL[1] if ph < 0.4 else (SOL[2] if ph < 0.75 else SOL[4]))
	for i in 8:
		var ang2 := TAU * i / 8.0 + 0.2
		var c := r + 3.0 + (3.0 if (i + int(t * 16.0)) % 2 == 0 else 0.0)
		FxEsp.lin(ci, Vector2(cos(ang2), sin(ang2)) * r, Vector2(cos(ang2), sin(ang2)) * c, SOL[3])
	_camada(ci, [[Vector2.ZERO, r]], t, 2.0, SOL[2], Vector2.ZERO)
	_camada(ci, [[Vector2.ZERO, r]], t, 1.0, SOL[4], Vector2.ZERO)
	_camada(ci, [[Vector2.ZERO, r]], t, -0.6, MAN[0], Vector2.ZERO)

## a luz em volta se apaga: o palco escurece em degraus, menos um halo pontilhado que encolhe até o peito
static func _escuro(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var rec := float(p["rec"])
	var a := clampf(t / rec, 0.0, 1.0)
	if t > rec: a = 1.0 - clampf((t - rec - 0.14) / 0.35, 0.0, 1.0)
	a = roundf(a * 5.0) / 5.0
	if a <= 0.0: return
	ci.draw_rect(Rect2(-700, -420, 1400, 840), Color(0.03, 0.015, 0.07, a * 0.72))
	if t < rec:
		var r := lerpf(120.0, 26.0, t / rec)
		for j in 3: FxEsp.anel_tracejado(ci, Vector2.ZERO, r + j * 7.0, (r + j * 7.0) * 0.85, 40, Color(SOL[1 if j > 0 else 2], 0.8 - j * 0.22), t * (2.0 + j))

## a explosão: casca de tinta que abre para os dois lados (mesma matéria da rajada) e se parte em manchas
static func _onda(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var mx := float(p["raio"]); var r := raio_onda(k, mx)
	if k < 0.07:          # clarão do primeiro instante
		for i in 12:
			var a0 := TAU * i / 12.0
			var u0 := Vector2(cos(a0), sin(a0) * 0.8)
			FxEsp.lin(ci, Vector2(0, -44) + u0 * 8.0, Vector2(0, -44) + u0 * (34.0 + (i % 2) * 16.0), SOL[4] if i % 2 == 0 else SOL[2], 2)
	var some := clampf((k - 0.5) / 0.5, 0.0, 1.0)
	var bolas := []
	var n := 27
	for i in n:           # casca: do chão de um lado ao chão do outro, mais grossa embaixo (é onde ela bate)
		var f := float(i) / (n - 1)
		var ang := PI * f
		var lado := absf(cos(ang))
		var rr := (4.0 + 8.5 * lado * lado + 5.0 * FxEsp.h(i)) * (1.0 - some * (0.7 + 0.6 * FxEsp.h(i + 3)))
		if rr < 1.4: continue
		var d := 1.0 + (FxEsp.h(i + 11) - 0.5) * 0.26 + some * 0.10
		var cai := some * some * 30.0 * sin(ang)
		var c := Vector2(cos(ang) * r * d, minf(-rr * 0.7, -sin(ang) * r * 0.92 * d - 4.0 + cai))
		if k < 0.22:                  # começo: estouro em volta do tronco, que desce e vira a casca
			var e := k / 0.22
			c = Vector2(cos(TAU * f - PI * 0.5) * r * 1.1, -40.0 - sin(TAU * f - PI * 0.5) * r * 1.3).lerp(c, e * e)
			rr *= lerpf(0.75, 1.0, e)
		bolas.append([c, rr])
		if i % 3 == 1 and k > 0.1:   # língua para fora, torta, afinando (o mesmo jorro da rajada)
			var fora := Vector2(cos(ang), -sin(ang) * 0.92)
			var torce := Vector2(-fora.y, fora.x) * (1.0 if f < 0.5 else -1.0)
			var comp := (12.0 + 13.0 * FxEsp.h(i + 17)) * (1.0 - some)
			for j in 4:
				var g := (j + 1) / 4.0
				var q0 := c + fora * (rr * 0.5 + comp * g) + torce * (g * g * 7.0 + sin(t * 15.0 + i + g * 4.0) * 1.5)
				bolas.append([Vector2(q0.x, minf(q0.y, -2.0)), maxf(rr * 0.62 * (1.0 - g * 0.8), 1.3)])
	for i in 5:           # miolo: o tronco ainda cheio, que se esvazia no primeiro instante
		var r3 := (17.0 - 2.0 * i) * (1.0 - k / 0.3)
		if r3 > 1.4: bolas.append([Vector2((FxEsp.h(i + 70) - 0.5) * 26.0, -22.0 - i * 10.0), r3])
	for i in 9:           # pedaços do corpo no meio, abrindo e minguando
		var ang2 := TAU * FxEsp.h(i + 20)
		var d2 := r * (0.25 + 0.45 * FxEsp.h(i + 30))
		var r2 := (10.0 - i * 0.6) * (1.0 - clampf(k / 0.45, 0.0, 1.0))
		if r2 > 1.2: bolas.append([Vector2(cos(ang2) * d2, -42.0 + sin(ang2) * (d2 * 0.8 + 12.0 * (1.0 - k))), r2])
	massa(ci, bolas, t, 1.0 - some)
	for i in 16:          # gotas soltas
		var a3 := PI * FxEsp.h(i + 50)
		var v := mx * (0.7 + 0.75 * FxEsp.h(i + 60))
		var q := Vector2(cos(a3) * v * (1.0 - pow(1.0 - k, 2.0)), -18.0 - sin(a3) * v * (1.0 - pow(1.0 - k, 2.0)) + k * k * 60.0)
		if q.y < -2.0: _gota(ci, q, 1 if i % 3 and k < 0.7 else 0)
	if k > 0.14 and k < 0.5:   # fio aceso correndo no chão na frente da onda
		for s in [-1, 1]:
			FxEsp.r(ci, s * r - 7, -2, 14, 2, SOL[4]); FxEsp.r(ci, s * r - 10, 0, 20, 1, SOL[2])

## as manchas voltam e se juntam no lugar dele
static func _junta(ci: CanvasItem, t: float, k: float) -> void:
	var bolas := [[Vector2(0, -18), 4.0 + 11.0 * k], [Vector2(2, -34), 2.0 + 10.0 * k], [Vector2(5, -50), 8.0 * k]]
	for i in 12:
		var ang := PI * (i + 0.5) / 12.0
		var f := clampf(k * 1.35 - FxEsp.h(i) * 0.3, 0.0, 1.0); f = f * f
		var de := Vector2(cos(ang) * 74.0, -6.0 - sin(ang) * 66.0)
		var c := de.lerp(Vector2((FxEsp.h(i + 2) - 0.5) * 12.0, -16.0 - 34.0 * FxEsp.h(i + 8)), f)
		bolas.append([c, 3.0 + 3.0 * FxEsp.h(i + 5)])
		bolas.append([c + (de - c).normalized() * 6.0, 2.0])
	massa(ci, bolas, t)

## bruma embaixo dele enquanto plana: línguas que se soltam das pernas e somem
static func _bruma(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var f := ci as FxEsp.EfeitoCod
	var l = f.seguir
	if not p.has("fim") and (not is_instance_valid(l) or l.estado != "pulo" or not bool(l.get_meta("ti_plana", false))):
		p["fim"] = t; f.vida = t + 0.22
	var abre := minf(1.0, t / 0.1)
	if p.has("fim"): abre *= 1.0 - clampf((t - float(p["fim"])) / 0.22, 0.0, 1.0)
	var bolas := []
	for i in 9:
		var ph := fposmod(t * 1.9 + FxEsp.h(i + 1), 1.0)
		var x := (FxEsp.h(i + 13) - 0.5) * 44.0 * (0.5 + ph * 0.7) - 8.0
		var rr := (7.0 - 5.5 * ph) * abre
		if rr > 1.2: bolas.append([Vector2(x + sin(t * 6.0 + i) * 3.0, -24.0 + ph * 20.0), rr])
	_camada(ci, bolas, t, 1.0, SOL[1], Vector2.ZERO)
	_camada(ci, bolas, t, 0.0, MAN[1], Vector2.ZERO)
	_camada(ci, bolas, t, -2.0, MAN[2], Vector2(-0.5, -1.0))
	_camada(ci, bolas, t, -4.0, MAN[3], Vector2(-1.0, -1.5))

# ================================================================ CPU
static func vale(_eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if e.get("tipo", "") == "tisne_rajada":
		if reage == "projetil_longe": return 0.5          # quatro manchas: anulam o projétil e ainda passam
		if reage != "" or op.estado in ["caido", "levantando"]: return 0.0
		return 0.38 if dist > 85.0 and dist < 290.0 else 0.05
	if reage == "ar" and dist < 85.0: return 0.6
	if reage != "" or op.estado in ["caido", "levantando", "queda"]: return 0.0
	return 0.45 if dist < 78.0 else 0.0
