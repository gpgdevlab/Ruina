extends RefCounted
## Especiais da ROMA, a legião de uma só. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Punho da Legião (roma_punho): ação "special". Afunda, os pistões carregam (vapor nas costas, placas de luz se juntam
##     na manopla), passo e direto de corpo inteiro dentro de uma manopla gigante de luz. Durante a carga aguenta UM golpe
##     fraco (metade do dano). Fraco = carga curta, empurra; forte = carga longa, avança mais e arremessa.
##   Via de Pistões (roma_via): ação "via". Crava as duas manoplas no chão e colunas de ferro com capitel de bronze sobem
##     em fila para longe dela. A tampa no chão acende AVISO s antes de cada coluna. Fraco = perto, forte = longe. Pula-se.
## Desenho todo por código (nomes "roma_x"), olhando para a direita.

const L := [Color8(4, 34, 44), Color8(10, 92, 98), Color8(30, 176, 168), Color8(108, 240, 218), Color8(228, 255, 248)]   # luz
const B := [Color8(40, 18, 14), Color8(98, 50, 26), Color8(168, 100, 46), Color8(222, 162, 84), Color8(255, 228, 160)]    # bronze
const F := [Color8(16, 18, 30), Color8(38, 44, 62), Color8(68, 78, 102), Color8(116, 130, 156), Color8(190, 204, 220)]    # ferro
const V := [Color8(84, 92, 112), Color8(140, 152, 168), Color8(196, 206, 216), Color8(240, 246, 248)]                       # vapor

const Q_CARGA := 3.0        # quadros da ação "special"
const Q_SOLTA := 7.0
const Q_BATE := 9.0
const Q_FIM_BATE := 12.0
const Q_CRAVA := 6.0        # quadro da ação "via" em que as manoplas tocam o chão
const VEL_SOCO := 1.5
const PONTA := 34.0         # centro da manopla de luz, à frente do osso da mão
const AVISO := 0.26         # s de aviso no chão antes da coluna
const SOBE := 0.06
const FICA := 0.30
const DESCE := 0.22
const PASSO := 27.0         # px entre colunas
const FILA := 0.10          # s entre uma coluna e a próxima
const N_COL := 4

static func _tremer(l: Lutador, t: float, f: int) -> void:
	if l.main_ref:
		l.main_ref.tremor = maxf(l.main_ref.tremor, t); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, f)

static func _vapor(l: Lutador, vida := 0.5, forca := 1.0) -> void:
	# sai dos dois escapes do gerador, nas costas
	Especiais._fx(l, "roma_vapor", l.posicao_osso("spine_03") + Vector2(-l.olhando * 11, -13), vida, {"f": forca})

static func iniciar(l: Lutador, _vel: float) -> void:
	if l.ia and l.has_meta("roma_forca"): l.forca_esp = l.get_meta("roma_forca")   # a CPU escolhe a força em vale()
	if l.has_meta("roma_forca"): l.remove_meta("roma_forca")
	var ef := l.ef
	if l.esp["tipo"] == "roma_punho":
		l.tocar("special", 1.6, true)
		l.boneco.t_max = (Q_CARGA + 0.5) / l.boneco.fps
		ef["fase"] = "carrega"; ef["puff"] = 0
		ef["carga"] = 0.2 + float(Especiais._forca(l, l.esp["carga_fraco"], l.esp["carga_forte"]))
		ef["placas"] = Especiais._seguir(l, "roma_placas", l, "hand_r", float(ef["carga"]) + 0.12, {"dur": ef["carga"]})
		Especiais._seguir(l, "roma_nucleo", l, "spine_03", float(ef["carga"]) + 0.1, {"dur": ef["carga"]}, Vector2(l.olhando * 8, -8))
	else:
		l.tocar("via", 1.25, true)
		ef["fase"] = "ergue"
		_vapor(l, 0.45, 0.8)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _punho(l, dt) if l.esp["tipo"] == "roma_punho" else _via(l, dt)

# ================================================================== PUNHO DA LEGIÃO
static func _punho(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var fps: float = l.boneco.fps
	match ef["fase"]:
		"carrega":
			var t := l.tempo_estado
			if t > 0.16:   # manopla travada atrás: o corpo vibra com os pistões
				var q := Q_CARGA + 0.5 + float(int(t * 24.0) % 2)
				l.boneco.t = q / fps; l.boneco.t_max = l.boneco.t
			if t > 0.06 + int(ef["puff"]) * 0.14:
				ef["puff"] = int(ef["puff"]) + 1
				_vapor(l, 0.5, 0.7 + 0.15 * int(ef["puff"]))
				Som.tocar("golpe_fraco_metal", -14.0 + 2.0 * int(ef["puff"]), 0.0)
			if t >= float(ef["carga"]):
				ef["fase"] = "soco"; ef["t_s"] = t; l.ja_acertou = false
				l.boneco.t_max = -1.0; l.boneco.t = Q_SOLTA / fps; l.boneco.vel = VEL_SOCO
				if is_instance_valid(ef["placas"]): ef["placas"].queue_free()
				Som.tocar("ar_forte", 0.0, 0.0); Som.tocar("explosao", -14.0, 0.0)
				_vapor(l, 0.6, 1.5)
		"soco":
			var q := l.boneco.t * fps
			# o passo: do quadro em que solta até o corpo chegar
			if q < Q_BATE + 1.0:
				var dist := float(Especiais._forca(l, l.esp["avanco_fraco"], l.esp["avanco_forte"]))
				var op := l.oponente
				if op == null or absf(op.position.x - l.position.x) > 52.0 or op.position.y < -30.0:
					l.position.x += l.olhando * dist * dt / ((Q_BATE + 1.0 - Q_SOLTA) / fps / VEL_SOCO); l._limitar()
			if q >= Q_BATE - 0.4 and not ef.has("manopla"):
				ef["manopla"] = Especiais._seguir(l, "roma_manopla", l, "hand_r", 0.52, {})
				Especiais._fx(l, "roma_pisada", Vector2(l.position.x + l.olhando * 46, 0), 0.4, {})
				_tremer(l, 0.08, 1)
			if q >= Q_BATE and q < Q_FIM_BATE:
				l.boneco.vel = 1.1
				if not l.ja_acertou and Especiais._op_ok(l):
					var forte: bool = l.forca_esp != "fraco"
					var m := l.posicao_osso("hand_r")
					var g := Especiais._g(l, {"dano": float(l.esp["dano"] if forte else l.esp["dano_fraco"]), "lanca": forte,
						"empurra": float(l.esp["empurra"]) * (1.0 if forte else 1.15)})
					l._acertar_com(g, [[m + Vector2(l.olhando * PONTA, 0), 18.0], [m, 14.0]])
					if l.ja_acertou:
						Especiais._fx(l, "roma_impacto", m + Vector2(l.olhando * (PONTA + 12), 0), 0.42, {})
						_tremer(l, 0.2, 3 if forte else 2)
						Som.tocar("golpe_forte_pedra", 0.0, 0.0)
						ef["joga"] = forte
			# o acerto entra no passo do oponente: quando ele já está no ar, é jogado longe
			if ef.get("joga", false) and l.oponente and l.oponente.estado == "queda":
				ef["joga"] = false
				l.oponente.vel = Vector2(l.olhando * 300.0, -215.0)
			if q >= 13.0: l.boneco.vel = 1.0
			if Especiais._anim_acabou(l): return 1
	return 0

# ================================================================== VIA DE PISTÕES
static func _via(l: Lutador, _dt: float) -> int:
	var ef := l.ef
	var fps: float = l.boneco.fps
	match ef["fase"]:
		"ergue":
			if l.boneco.t >= Q_CRAVA / fps:
				ef["fase"] = "via"; ef["t_v"] = l.tempo_estado; ef["i"] = 0; ef["cols"] = []; l.ja_acertou = false
				l.lancado = true
				Especiais._fx(l, "roma_cratera", Vector2(l.posicao_osso("hand_r").x + l.olhando * 3, 0), 0.55, {})
				_vapor(l, 0.6, 1.3)
				_tremer(l, 0.16, 2)
				Som.tocar("queda", 0.0, 0.0); Som.tocar("golpe_forte_pedra", -4.0, 0.0)
		"via":
			var tv := l.tempo_estado - float(ef["t_v"])
			var q := l.boneco.t * fps
			if q >= 13.0 and int(ef["i"]) < 99:   # cravada, bombeando, até a última coluna subir
				l.boneco.t = 7.0 / fps
			var i: int = ef["i"]
			if i < N_COL and tv >= i * FILA:
				ef["i"] = i + 1
				var x := l.position.x + l.olhando * (float(Especiais._forca(l, l.esp["perto_fraco"], l.esp["perto_forte"])) + i * PASSO)
				if absf(x) <= l.limite_x + 8.0:
					var f := Especiais._fx(l, "roma_coluna", Vector2(x, 0), AVISO + SOBE + FICA + DESCE, {"alt": 34.0 + i * 10.0, "i": i})
					if f: (ef["cols"] as Array).append(f)
			for f in ef["cols"]:
				if not is_instance_valid(f): continue
				var tc: float = f.t - AVISO
				if tc >= 0.0 and not f.p.has("subiu"):
					f.p["subiu"] = true
					Som.tocar("golpe_fraco_metal", -3.0, 0.05); Som.tocar("golpe_forte_pedra", -9.0, 0.05)
					_tremer(l, 0.07, 1)
				if tc >= 0.0 and tc < SOBE + 0.08 and not l.ja_acertou and Especiais._op_ok(l):
					var op := l.oponente
					if absf(op.position.x - f.position.x) < 25.0 and op.position.y > -(float(f.p["alt"]) - 6.0) and not op.oculto:
						l.ja_acertou = true
						var g := Especiais._g(l, {"lanca": true, "projetil": true})
						op.levar(l, g, op.posicao_osso("pelvis"), l.position.x, "")
						Especiais._fx(l, "roma_impacto", Vector2(op.position.x, -float(f.p["alt"])), 0.36, {"p": true})
			if i >= N_COL and tv >= (N_COL - 1) * FILA + AVISO + 0.16 and int(ef["i"]) < 99:
				ef["i"] = 99; l.boneco.t = 13.0 / fps; l.boneco.vel = 0.95   # solta o chão e se levanta
			if Especiais._anim_acabou(l): return 1
	return 0

## golpe chegando durante o especial: 0 = apanha normal, 1 = segurou, 2 = passou sem acertar
static func interceptar(l: Lutador, at: Lutador, g: Dictionary, ponto: Vector2, _de_x: float) -> int:
	var ef := l.ef
	if l.esp["tipo"] != "roma_punho" or ef.get("fase", "") != "carrega" or ef.has("segurou"): return 0
	if g.get("forca", "") != "fraco" or g.get("projetil", false) or g.get("altura", "") == "agarrao" or l.tempo_estado < 0.06: return 0
	ef["segurou"] = true
	l.dano_direto(at, float(g.get("dano", 40.0)) * 0.5, ponto, "")
	l.congelado = 0.08
	if at: at.congelado = 0.08
	if l.vida > 0.0:
		Especiais._fx(l, "roma_placa_bate", ponto, 0.3, {})
		Som.tocar("golpe_forte_metal", -5.0, 0.03)
	return 1

## colunas que ainda só avisavam somem; as que já subiram descem sozinhas (some tudo em < 0,6 s)
static func limpar(l: Lutador) -> void:
	for f in l.ef.get("cols", []):
		if is_instance_valid(f) and f.t < AVISO: f.queue_free()

## CPU: quanto vale usar agora (0..1)
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	var chao := not op.no_ar() and op.position.y > -10.0
	if e.get("tipo", "") == "roma_punho":
		if reage == "golpe" and dist < 110.0:   # a carga aguenta um golpe fraco
			eu.set_meta("roma_forca", "fraco"); return 0.22
		if reage != "" or not chao or dist > 150.0: return 0.0
		if dist > 125.0: return 0.15
		eu.set_meta("roma_forca", "forte" if dist > 92.0 else "fraco")
		return 0.55 if dist > 60.0 else 0.3
	if reage != "" or not chao: return 0.0
	if dist < 58.0 or dist > 225.0: return 0.0
	eu.set_meta("roma_forca", "fraco" if dist < 135.0 else "forte")
	return 0.42 if dist > 100.0 else 0.2

# ================================================================== desenho
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"roma_placas": _d_placas(ci, t, p)
		"roma_nucleo": _d_nucleo(ci, t, p)
		"roma_manopla": _d_manopla(ci, t, k)
		"roma_vapor": _d_vapor(ci, t, k, float(p.get("f", 1.0)))
		"roma_pisada": _d_pisada(ci, t, k)
		"roma_impacto": _d_impacto(ci, t, k, p.get("p", false))
		"roma_placa_bate": _d_escudo(ci, k)
		"roma_cratera": _d_cratera(ci, t, k)
		"roma_coluna": _d_coluna(ci, t, p)

## placa com chanfro: contorno, corpo, luz em cima e à esquerda, sombra embaixo e à direita
static func _placa(ci: CanvasItem, x: float, y: float, w: float, h: float, pal: Array, tom := 2, a := 1.0) -> void:
	FxEsp.r(ci, x - 1, y - 1, w + 2, h + 2, Color(pal[0], a))
	FxEsp.r(ci, x, y, w, h, Color(pal[tom], a))
	FxEsp.r(ci, x, y, w, 1, Color(pal[mini(tom + 1, 4)], a)); FxEsp.r(ci, x, y, 1, h, Color(pal[mini(tom + 1, 4)], a))
	FxEsp.r(ci, x, y + h - 1, w, 1, Color(pal[maxi(tom - 1, 0)], a)); FxEsp.r(ci, x + w - 1, y, 1, h, Color(pal[maxi(tom - 1, 0)], a))

## engrenagem de n dentes (aro + dentes quadrados + furo)
static func _engrenagem(ci: CanvasItem, c: Vector2, r: float, n: int, giro: float, pal: Array, a := 1.0) -> void:
	for i in n:
		var an := giro + TAU * i / n
		var d := Vector2(cos(an), sin(an))
		var s := 3.0 if r < 14.0 else 5.0
		var q := c + d * (r + s * 0.4)
		FxEsp.r(ci, q.x - s * 0.5 - 1, q.y - s * 0.5 - 1, s + 2, s + 2, Color(pal[0], a))
	for i in n:
		var an := giro + TAU * i / n
		var s := 3.0 if r < 14.0 else 5.0
		var q := c + Vector2(cos(an), sin(an)) * (r + s * 0.4)
		FxEsp.r(ci, q.x - s * 0.5, q.y - s * 0.5, s, s, Color(pal[3], a))
	var lados := n * 2
	FxEsp.anel(ci, c, r, r, lados, Color(pal[0], a), giro, 3)
	FxEsp.anel(ci, c, r - 1, r - 1, lados, Color(pal[2], a), giro, 2)
	FxEsp.anel(ci, c, r - 4, r - 4, lados, Color(pal[1], a), giro, 1)

## carga: placas de luz voam em espiral e se encaixam em volta da manopla; uma engrenagem gira cada vez mais rápido
static func _d_placas(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var dur := maxf(float(p.get("dur", 0.5)), 0.1)
	var k := clampf(t / dur, 0.0, 1.0)
	_engrenagem(ci, Vector2(0, 2), 10.0 + 5.0 * k, 8, t * (4.0 + 14.0 * k), L, 0.35 + 0.65 * k)
	for i in 9:
		var t0 := float(i) / 9.0 * 0.7
		var kk := clampf((k - t0) / 0.3, 0.0, 1.0)
		if kk <= 0.0: continue
		var an := TAU * float(i) / 9.0 + (1.0 - kk) * 2.2
		var d := lerpf(46.0, 17.0, 1.0 - pow(1.0 - kk, 2.0))
		var c := Vector2(cos(an) * d, 2.0 + sin(an) * d * 0.9)
		var s := 5.0 + float(i % 3)
		if kk < 1.0:   # rastro
			var an2 := an + 0.35
			FxEsp.lin(ci, c, Vector2(cos(an2) * (d + 5), 2.0 + sin(an2) * (d + 5) * 0.9), L[1])
		_placa(ci, c.x - s * 0.5, c.y - s * 0.5, s, s, L, 3 if (kk >= 1.0 and int(t * 20.0 + i) % 4 == 0) else 2)
	if k >= 0.95:   # pronto: lampejo
		FxEsp.brilho(ci, Vector2(0, 2), 16, L[3], L[4])

## o núcleo no peito acende
static func _d_nucleo(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var k := clampf(t / maxf(float(p.get("dur", 0.5)), 0.1), 0.0, 1.0)
	var s := 2 + int(k * 6.0) + int(t * 24.0) % 2
	FxEsp.brilho(ci, Vector2.ZERO, s, L[3], L[4])
	if k > 0.4: FxEsp.r(ci, -1, -1, 3, 3, L[4])

## a manopla gigante: punho de placas, com engrenagem no pulso e pistões. Entra inteira em 2 quadros e se desfaz em placas
static func _d_manopla(ci: CanvasItem, t: float, k: float) -> void:
	var surge := clampf(t / 0.05, 0.0, 1.0)
	var fim := clampf((k - 0.6) / 0.4, 0.0, 1.0)      # 0 inteira, 1 desfeita
	var a := 0.94 if fim <= 0.0 else 0.94 * (1.0 - fim)
	var rec := 18.0 - 12.0 * (1.0 - surge)   # a luz fica à frente da manopla de ferro: o corpo dela aparece
	var treme := 1.0 if (t > 0.05 and t < 0.16 and int(t * 60.0) % 2 == 0) else 0.0
	ci.draw_set_transform(Vector2(rec + treme, 0), 0.0, Vector2.ONE)
	# rastro do soco
	if k < 0.45:
		for i in 7:
			var y := -20.0 + i * 6.6
			var c := 26.0 + FxEsp.h(i + 3) * 30.0
			FxEsp.lin(ci, Vector2(-36 - c * (1.0 - k), y), Vector2(-38, y), Color(L[3 if i % 2 else 2], 1.0 - k * 2.0), 1 + (i + 1) % 2)
	# explosão em placas no fim: cada peça anda para fora e some no seu tempo
	var sai := func(i: int, dx: float, dy: float) -> Vector2:
		return Vector2(dx, dy) * fim * (10.0 + FxEsp.h(i) * 14.0)
	var vis := func(i: int) -> bool: return fim < 0.45 + FxEsp.h(i + 20) * 0.55
	if fim < 0.35: _engrenagem(ci, Vector2(-14, 0), 25.0 - 14.0 * fim, 12, t * 16.0, L, a)
	# punho da luva (três anéis que alargam para trás) e dois pistões
	for i in 3:
		if not vis.call(i): continue
		var o: Vector2 = sai.call(i, -1.0, 0.0)
		var h := 15.0 + i * 2.5
		_placa(ci, -20.0 - i * 8.0 + o.x, -h + o.y, 7, h * 2.0, L, 2 if i % 2 == 0 else 1, a)
	for sy in [-1.0, 1.0]:
		if vis.call(5):
			var o: Vector2 = sai.call(5, -0.8, sy)
			_placa(ci, -34.0 + o.x, sy * 10.0 - 2.0 + o.y, 24, 4, L, 3, a)
	# costas da mão: placa grande chanfrada + painel + núcleo
	if vis.call(6):
		var o: Vector2 = sai.call(6, 0.0, -0.4)
		var mao := PackedVector2Array([Vector2(-13, -19), Vector2(-7, -24), Vector2(15, -24), Vector2(19, -20), Vector2(19, 20), Vector2(15, 24), Vector2(-7, 24), Vector2(-13, 19)])
		for j in mao.size(): mao[j] += o
		FxEsp.poli(ci, mao, Color(L[2], a), Color(L[0], a))
		FxEsp.r(ci, -6 + o.x, -23 + o.y, 21, 2, Color(L[4], a)); FxEsp.r(ci, -6 + o.x, 21 + o.y, 21, 2, Color(L[1], a))
		_placa(ci, -8 + o.x, -14 + o.y, 22, 28, L, 1, a)
		FxEsp.anel(ci, Vector2(3, 0) + o, 9, 9, 6, Color(L[3], a), t * 5.0, 2)
		FxEsp.r(ci, o.x, -3 + o.y, 7, 7, Color(L[4], a)); FxEsp.r(ci, o.x + 2, -1 + o.y, 3, 3, Color.WHITE)
		for q in [Vector2(-6, -12), Vector2(11, -12), Vector2(-6, 11), Vector2(11, 11)]: FxEsp.r(ci, q.x + o.x, q.y + o.y, 2, 2, Color(L[3], a))
	# quatro dedos fechados: falange e nó
	for i in 4:
		if not vis.call(8 + i): continue
		var o: Vector2 = sai.call(8 + i, 1.0, (i - 1.5) * 0.7)
		var y := -24.0 + i * 12.2
		_placa(ci, 21 + o.x, y + o.y, 14, 11, L, 2, a)
		_placa(ci, 33 + o.x, y + 1 + o.y, 6, 9, L, 3, a)
		FxEsp.r(ci, 37 + o.x, y + 3 + o.y, 1, 5, Color(L[4], a))
	# polegar por cima
	if vis.call(13):
		var o: Vector2 = sai.call(13, 0.2, 1.0)
		_placa(ci, 4 + o.x, 14 + o.y, 22, 9, L, 3, a)
		FxEsp.r(ci, 18 + o.x, 15 + o.y, 1, 7, Color(L[1], a))
	if t < 0.07: FxEsp.poli(ci, PackedVector2Array([Vector2(20, -24), Vector2(40, -18), Vector2(44, 0), Vector2(40, 18), Vector2(20, 24)]), Color(L[4], 0.85))
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

static func _caroco(ci: CanvasItem, c: Vector2, rx: float, ry: float, cor: Color) -> void:
	var n := int(ceilf(ry))
	for yy in range(-n, n + 1):
		var f := 1.0 - pow(float(yy) / maxf(ry, 1.0), 2.0)
		if f > 0.0: ci.draw_rect(Rect2(roundf(c.x - rx * sqrt(f)), roundf(c.y + yy), roundf(rx * sqrt(f)) * 2.0 + 1.0, 1.0), cor)

## jato de vapor para trás e para cima (dois escapes)
static func _d_vapor(ci: CanvasItem, t: float, k: float, f: float) -> void:
	for camada in 3:
		for i in 6:
			var tt := t - i * 0.03
			if tt <= 0.0: continue
			var kk := clampf(tt / 0.4, 0.0, 1.0)
			if kk >= 1.0: continue
			var d := Vector2(-0.62 - FxEsp.h(i) * 0.4, -0.75 - FxEsp.h(i + 7) * 0.3) * (34.0 * f) * (1.0 - pow(1.0 - kk, 2.0)) + Vector2((i % 2) * 4, 0)
			var r := (2.0 + 5.0 * sin(minf(kk * 1.6, 1.0) * PI * 0.5)) * (0.7 + 0.3 * f) * (1.0 - maxf(0.0, kk - 0.55) * 1.9)
			if r < 1.0: continue
			var o: Vector2 = [Vector2(1, 1), Vector2.ZERO, Vector2(-1, -1)][camada]
			_caroco(ci, d + o, r * [1.0, 0.95, 0.5][camada], r * [0.85, 0.8, 0.4][camada], V[camada + (1 if camada == 2 else 0)])
	if k < 0.25:
		FxEsp.lin(ci, Vector2.ZERO, Vector2(-12, -14) * f, V[3], 2)

## a passada: pedrinhas e poeira no pé da frente
static func _d_pisada(ci: CanvasItem, t: float, k: float) -> void:
	for i in 8:
		var lado := -1.0 if i % 2 == 0 else 1.0
		var x := lado * (6.0 + (50.0 + FxEsp.h(i) * 60.0) * t)
		var y := minf(0.0, -(50.0 + FxEsp.h(i + 3) * 70.0) * t + 420.0 * t * t)
		FxEsp.r(ci, x - 1, y - 3, 4, 4, F[0]); FxEsp.r(ci, x, y - 2, 2, 2, F[3] if i % 2 else L[2])
	for lado in [-1.0, 1.0]:
		var r := 6.0 * (1.0 - k)
		if r > 1.0: _caroco(ci, Vector2(lado * (10.0 + k * 22.0), -r * 0.5), r * 1.5, r * 0.7, V[1])

## impacto: estrela cortada, anel de engrenagem que abre e placas que voam
static func _d_impacto(ci: CanvasItem, t: float, k: float, pequeno: bool) -> void:
	var e := 0.65 if pequeno else 1.0
	if t < 0.12:
		var s := (26.0 - t * 90.0) * e
		for cam in 2:
			for i in 8:
				var an := TAU * i / 8.0 + 0.2
				var d := Vector2(cos(an), sin(an))
				FxEsp.lin(ci, d * s * 0.25, d * s * (1.0 if i % 2 == 0 else 0.6), L[0] if cam == 0 else (L[4] if i % 2 == 0 else L[3]), 5 if cam == 0 else 3)
		FxEsp.r(ci, -6 * e, -6 * e, 12 * e, 12 * e, Color.WHITE)
	if k < 0.7:
		var r := (14.0 + 120.0 * t * (1.0 - k * 0.5)) * e
		_engrenagem(ci, Vector2.ZERO, r, 12, t * 3.0, L, 1.0 - k / 0.7)
	for i in (7 if pequeno else 12):
		var an := TAU * FxEsp.h(i * 3 + 1)
		var v := (80.0 + FxEsp.h(i + 2) * 150.0) * e
		var c := Vector2(cos(an) * v * t + 10.0 * t * 12.0 * e, sin(an) * v * t + 190.0 * t * t)
		var s := (6.0 - 5.0 * k) * (0.6 + 0.5 * FxEsp.h(i + 9))
		if s >= 1.5: _placa(ci, c.x - s * 0.5, c.y - s * 0.5, roundf(s), roundf(s), L if i % 3 else B, 3)

## a placa de luz que segura um golpe fraco durante a carga
static func _d_escudo(ci: CanvasItem, k: float) -> void:
	var a := 1.0 - k
	for i in 3:
		_placa(ci, -3 + k * 4.0 * (i - 1), -17 + i * 12 + (i - 1) * k * 8.0, 6, 10, L, 3 if k < 0.4 else 2, a)
	if k < 0.4: FxEsp.brilho(ci, Vector2(4, 0), 12 - int(k * 20.0), L[4], Color.WHITE)

## as manoplas cravadas: piso rachado com luz nas fendas, pedras e poeira
static func _d_cratera(ci: CanvasItem, t: float, k: float) -> void:
	var a := 1.0 if k < 0.7 else (1.0 - k) / 0.3
	var ab := clampf(t / 0.08, 0.0, 1.0)
	for i in 6:
		var lado := -1.0 if i % 2 == 0 else 1.0
		var x1 := lado * (10.0 + i * 5.0) * ab
		FxEsp.lin(ci, Vector2(lado * 3, 1), Vector2(x1, 1 + i % 3), Color(F[0], a), 2)
		FxEsp.lin(ci, Vector2(lado * 3, 1), Vector2(x1 * 0.9, 1 + i % 3), Color(L[3] if k < 0.35 else L[2], a))
	for i in 12:
		var lado := -1.0 if i % 2 == 0 else 1.0
		var x := lado * (8.0 + (30.0 + FxEsp.h(i) * 90.0) * t)
		var y := -(90.0 + FxEsp.h(i + 3) * 120.0) * t + 480.0 * t * t
		if y > 0.0: continue
		var s := 2.0 + i % 3
		FxEsp.r(ci, x - 1, y - s - 1, s + 2, s + 2, F[0]); FxEsp.r(ci, x, y - s, s, s, F[3] if i % 3 else L[3])
	if t < 0.1:
		FxEsp.lin(ci, Vector2(-26, -2), Vector2(26, -2), L[4], 3)
	for i in 4:
		var lado := -1.0 if i % 2 == 0 else 1.0
		var r := (7.0 - i) * (1.0 - k)
		if r > 1.0: _caroco(ci, Vector2(lado * (12.0 + k * (24.0 + i * 6.0)), -r * 0.6), r * 1.5, r * 0.8, V[1 + i % 2])

## uma coluna-pistão: tampa no chão que acende (aviso) -> fuste de ferro canelado com anéis de luz e capitel de bronze
## que sobe num golpe só -> desce. Nada passa abaixo do chão (y = 0).
static func _d_coluna(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var alt := float(p.get("alt", 50.0))
	var tc := t - AVISO
	var some := clampf((tc - SOBE - FICA - DESCE * 0.6) / (DESCE * 0.4), 0.0, 1.0)
	# tampa redonda no piso, vista de lado: abre do meio para fora; pisca no aviso
	var ka := clampf(t / 0.08, 0.0, 1.0)
	var w := roundf(13.0 * ka)
	var luz: Color = L[4] if int(t * 22.0) % 2 == 0 else L[2]
	if some < 1.0 and w >= 2.0:
		FxEsp.r(ci, -w - 2, -1, w * 2 + 4, 4, F[0])
		FxEsp.r(ci, -w - 1, 0, w * 2 + 2, 2, B[2]); FxEsp.r(ci, -w - 1, 0, w * 2 + 2, 1, B[3])
		if tc < 0.0: FxEsp.r(ci, -w + 1, 0, w * 2 - 2, 2, luz)
	if tc < 0.0:
		# aviso: feixe pontilhado na altura que a coluna vai ter + vapor saindo pela fresta
		var kk := t / AVISO
		var ha := int(alt * clampf(kk * 1.4, 0.0, 1.0))
		for lado in [-1, 1]:
			for y in range(2, ha, 4): FxEsp.r(ci, lado * 11 - (1 if lado < 0 else 0), -y - int(t * 40.0) % 4, 1, 2, L[3] if kk > 0.6 else L[2])
		for i in 3:
			var kv := fposmod(t * 5.0 + i * 0.33, 1.0)
			var r := 2.5 * (1.0 - kv) + 0.6
			_caroco(ci, Vector2(-8 + i * 8, -3 - kv * 9.0), r, r, V[2])
		return
	var sobe := clampf(tc / SOBE, 0.0, 1.0)
	var hh := alt * sobe
	if tc > SOBE and tc < SOBE + 0.1: hh += roundf(4.0 * sin((tc - SOBE) / 0.1 * PI))   # passa do ponto e assenta
	if tc > SOBE + FICA: hh = alt * (1.0 - pow(clampf((tc - SOBE - FICA) / DESCE, 0.0, 1.0), 2.0))
	hh = roundf(hh)
	if hh >= 3.0:
		var topo := -hh
		# peça cortada no chão
		var rc := func(x: float, y: float, lw: float, lh: float, c: Color) -> void:
			var y1 := minf(y + lh, 0.0)
			if y1 > y: FxEsp.r(ci, x, y, lw, y1 - y, c)
		# base fixa (camisa do pistão)
		var hb := minf(12.0, hh)
		# fuste canelado
		rc.call(-9, topo + 8, 18, hh, F[0])
		rc.call(-8, topo + 8, 16, hh, F[2])
		rc.call(-7, topo + 8, 2, hh, F[3]); rc.call(-4, topo + 8, 2, hh, F[4]); rc.call(-1, topo + 8, 1, hh, F[1]); rc.call(2, topo + 8, 1, hh, F[1])
		rc.call(5, topo + 8, 3, hh, F[1])
		# anéis de luz
		for j in 3:
			var y := topo + 15.0 + j * 17.0
			rc.call(-9, y - 1, 18, 5, F[0]); rc.call(-8, y, 16, 3, L[2]); rc.call(-8, y, 11, 1, L[4]); rc.call(-8, y + 1, 11, 1, L[3])
		# capitel: ábaco, volutas e colarinho
		rc.call(-15, topo - 1, 30, 6, B[0]); rc.call(-14, topo, 28, 4, B[2]); rc.call(-14, topo, 28, 1, B[4]); rc.call(-14, topo + 1, 18, 1, B[3]); rc.call(8, topo + 1, 6, 3, B[1])
		for lado in [-1.0, 1.0]:
			var vx := -15.0 if lado < 0.0 else 8.0
			rc.call(vx - 0, topo + 4, 7, 7, B[0]); rc.call(vx + 1, topo + 5, 5, 5, B[3] if lado < 0.0 else B[2]); rc.call(vx + 2, topo + 6, 3, 3, B[1]); rc.call(vx + 3, topo + 7, 1, 1, B[4])
		rc.call(-8, topo + 5, 16, 4, B[2]); rc.call(-8, topo + 5, 10, 1, B[3]); rc.call(-9, topo + 9, 18, 1, B[0])
		# camisa no chão por cima do fuste
		rc.call(-13, -hb * 0.55 - 1, 26, hb, B[0]); rc.call(-12, -hb * 0.55, 24, hb, B[2]); rc.call(-12, -hb * 0.55, 24, 1, B[4]); rc.call(-12, -hb * 0.55 + 1, 6, hb, B[3]); rc.call(7, -hb * 0.55 + 1, 5, hb, B[1])
		# clarão no topo ao bater
		if tc < SOBE + 0.06:
			FxEsp.r(ci, -18, topo - 3, 36, 2, L[4]); FxEsp.r(ci, -12, topo - 5, 24, 2, L[3])
	# pedras e vapor da subida
	if tc < 0.4:
		var i0 := int(p.get("i", 0)) * 13
		for i in 8:
			var lado := -1.0 if i % 2 == 0 else 1.0
			var x := lado * (12.0 + (30.0 + FxEsp.h(i + i0) * 50.0) * tc)
			var y := -(70.0 + FxEsp.h(i + 3 + i0) * 110.0) * tc + 460.0 * tc * tc
			if y > 0.0: continue
			var s := 2.0 + i % 2
			FxEsp.r(ci, x - 1, y - s - 1, s + 2, s + 2, F[0]); FxEsp.r(ci, x, y - s, s, s, F[3] if i % 3 else B[3])
		for lado in [-1.0, 1.0]:
			var r := 6.0 * (1.0 - tc / 0.4)
			if r > 1.0: _caroco(ci, Vector2(lado * (14.0 + tc * 50.0), -r * 0.6 - tc * 10.0), r * 1.3, r * 0.8, V[2])
