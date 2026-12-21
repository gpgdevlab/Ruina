extends RefCounted
class_name EspThor
## THOR, o deus do trovão. Grappler: lento e forte, com um especial de distância.
##   Mjolnir (thor_martelo): ↓ ↘ → + soco. Arremessa o martelo, que vai e volta para a mão. Acerta uma vez, na ida ou
##     na volta (pulou por cima? leva pelas costas). Fraco vai perto, forte vai longe. Sem martelo, sem novo arremesso.
##   Queda do Trovão (thor_queda): ← ↙ ↓ ↘ → + soco. Agarra colado, ergue o rival e o crava no chão com um raio.
##     Não se defende; errou, fica aberto.
## O corpo é o do OGRUM com outra paleta (tools/recolor_thor.py). Só o martelo arremessado é desenhado aqui.

const T := Color8(20, 9, 7)   # contorno
const BRONZE := [Color8(66, 38, 10), Color8(136, 90, 30), Color8(204, 156, 64), Color8(246, 218, 128)]
const FERRO := [Color8(34, 34, 44), Color8(88, 92, 108), Color8(152, 158, 176), Color8(216, 222, 236)]
const RAIO := [Color8(36, 70, 190), Color8(100, 170, 255), Color8(196, 232, 255), Color8(255, 255, 255)]

const MAO := "hand_l"           # a mão da frente (a da manopla de bronze) segura o martelo

## o martelo está voando (a mão fica vazia)
static func sem_martelo(l: Lutador) -> bool:
	return l.projetil != null and is_instance_valid(l.projetil) and l.projetil is Martelo

## desenha o Mjolnir: cabo de "de" na direção "dir" (unitária), cabeça atravessada na ponta
static func martelo(ci: CanvasItem, de: Vector2, dir: Vector2, brilho: float) -> void:
	var fim := de + dir * 10.0
	var lado := dir.orthogonal()
	FxEsp.lin(ci, de, fim, T, 3)
	FxEsp.lin(ci, de + dir, fim, BRONZE[1], 1)                     # cabo de couro trançado
	FxEsp.r(ci, de.x - 1, de.y - 1, 3, 3, BRONZE[2])               # pomo
	var c := fim + dir * 3.0
	FxEsp.lin(ci, c - lado * 6.0, c + lado * 6.0, T, 7)             # cabeça de ferro: 12 x 5 com contorno
	FxEsp.lin(ci, c - lado * 5.0, c + lado * 5.0, FERRO[1], 5)
	FxEsp.lin(ci, c - lado * 5.0 - dir * 2.0, c + lado * 5.0 - dir * 2.0, FERRO[2], 1)
	FxEsp.lin(ci, c - lado * 4.0 - dir * 2.0, c - lado * 2.0 - dir * 2.0, FERRO[3], 1)
	FxEsp.lin(ci, c + dir * 2.0 - lado * 5.0, c + dir * 2.0 + lado * 5.0, FERRO[0], 1)
	FxEsp.lin(ci, c - lado * 1.0 - dir, c + lado * 1.0 - dir, BRONZE[2], 1)   # runa de bronze no meio
	FxEsp.lin(ci, c - lado * 1.0 + dir, c + lado * 1.0 + dir, BRONZE[2], 1)
	if brilho > 0.0:
		for i in 3:
			var q := c + Vector2(FxEsp.h(i) - 0.5, FxEsp.h(i + 7) - 0.5) * 18.0
			FxEsp.px(ci, q.x, q.y, RAIO[2 + (i % 2)])

# ================================================================ o martelo arremessado
class Martelo extends Projetil:
	var acertou := false
	var giro := 0.0

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"   # voador: barreiras seguram e projéteis se chocam com ele

	func ativo() -> bool:
		return vivo and not acertou and fase in ["voo", "volta"] and _round_valendo()

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0:
			congelado -= dt; return
		if not _round_valendo():
			vivo = false; queue_free(); return
		tempo += dt; t_fase += dt
		giro += dt * 22.0
		if fase == "voo":
			# perde velocidade perto do fim do alcance, como um bumerangue
			var resto := 1.0 - clampf(absf(position.x - x0) / alcance, 0.0, 1.0)
			position.x += dir * vel * maxf(0.3, resto) * dt
			if absf(position.x - x0) >= alcance - 1.0: _voltar()
		else:
			var mao: Vector2 = dono.posicao_osso(EspThor.MAO)
			var d := mao - position
			var passo := float(esp.get("vel_volta", 330.0)) * minf(1.0, 0.4 + t_fase * 2.0) * dt
			if d.length() <= passo + 4.0:
				vivo = false; queue_free()
				Som.tocar("golpe_fraco_metal", -8.0, 0.03)
				return
			position += d.normalized() * passo
		queue_redraw()

	func apos_acerto(alvo: Node2D) -> void:
		acertou = true
		FxEsp.tocar(get_parent(), "thor_faisca", position, dir, 0.25, {})
		if fase == "voo": _voltar()

	## bateu num projétil ou saiu da tela: volta para a mão em vez de sumir
	func explodir(com_fx := true) -> void:
		if not vivo: return
		if _round_valendo():
			if fase == "voo":
				if com_fx: FxEsp.tocar(get_parent(), "thor_faisca", position, dir, 0.2, {})
				_voltar()
			return
		vivo = false; queue_free()

	func origem_x(alvo: Node2D) -> float:
		if fase == "volta":   # voltando vem do lado em que está: pode pegar pelas costas
			return alvo.position.x + (20.0 if position.x > alvo.position.x else -20.0)
		return super.origem_x(alvo)

	func _draw() -> void:
		var a := snappedf(giro, PI / 4.0)
		var dd := Vector2(cos(a), sin(a))
		EspThor.martelo(self, -dd * 8.0, dd, 1.0)
		# faíscas de raio em volta
		for i in 2:
			var k := fmod(tempo * 9.0 + i * 0.5, 1.0)
			var b := Vector2(cos(i * 2.4 + tempo * 7.0), sin(i * 2.4 + tempo * 7.0)) * (10.0 + k * 4.0)
			FxEsp.lin(self, b * 0.6, b, RAIO[1 + i])

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	if l.esp["tipo"] == "thor_martelo":
		l.ef["fase"] = "mira"
		Especiais._anim(l, "cross", vel)
	else:
		l.ef["fase"] = "pega"
		Especiais._anim(l, "jab", 1.6)
		Som.tocar("ar_forte", -6.0, 0.05)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	return _martelo(l) if l.esp["tipo"] == "thor_martelo" else _queda(l)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

## solta quem estava preso no agarrão (apanhou no meio, round acabou...)
static func limpar(l: Lutador) -> void:
	var op := l.oponente
	if l.esp.get("tipo", "") == "thor_queda" and op and op.estado == "agarrado" and op.agarrado_por == l:
		op.agarrado_por = null; op.boneco.t_max = -1.0
		op.position.y = 0.0
		op.estado = "atordoado"; op.tempo_estado = 0.0; op.duracao_estado = 0.2
		op.tocar("hit_low", 1.0, true)

static func _martelo(l: Lutador) -> int:
	var ativo: float = l.golpes["direto"]["ativo"][0]
	if l.ef["fase"] == "mira" and l.boneco.t >= ativo and l.main_ref:
		l.ef["fase"] = "solta"
		var e: Dictionary = l.esp.duplicate()
		e["classe"] = Martelo
		e["vel"] = float(e["vel_fraco" if l.ef["fraco"] else "vel_forte"])
		e["alcance"] = float(e["alcance_fraco" if l.ef["fraco"] else "alcance_forte"])
		l.main_ref.criar_objeto(l, e, l.posicao_osso(MAO) + Vector2(l.olhando * 8.0, 0.0))
		Som.tocar("ar_forte", -4.0, 0.05); Som.tocar("golpe_fraco_magia", -8.0, 0.05)
	return 1 if Especiais._anim_acabou(l) else 0

static func _queda(l: Lutador) -> int:
	var ef := l.ef
	var op := l.oponente
	match ef["fase"]:
		"pega":
			if l.tempo_estado < 0.1: return 0
			var d := absf(op.position.x - l.position.x) if op else 999.0
			var pode: bool = op != null and Especiais._op_ok(l) and d <= float(l.esp.get("alcance", 70.0)) and not op.oculto \
				and op.position.y > -6.0 and op.estado in ["parado", "andando", "agachado", "golpe", "pouso", "defendendo", "atordoado", "preso", "especial"]
			if pode:
				op._ser_agarrado(l)
				ef["fase"] = "ergue"; ef["t"] = l.tempo_estado
				Especiais._anim(l, "special", 1.0)
				Som.tocar("golpe_forte_carne", -4.0, 0.0)
			elif l.tempo_estado >= 0.18:   # errou: braço esticado no vento, aberto para punição
				l.boneco.t_max = l.boneco.t
				Especiais._fim(l, float(l.esp.get("parado", 0.45)))
		"ergue":
			if op == null or op.estado != "agarrado":
				Especiais._fim(l, 0.2); return 0
			var k := clampf((l.tempo_estado - float(ef["t"])) / 0.42, 0.0, 1.0)
			op.position = Vector2(l.position.x + l.olhando * 34.0, -60.0 * (1.0 - pow(1.0 - k, 2.0)))
			op._limitar()
			op.tocar("hit_high", 1.0, true); op.boneco.t_max = 0.08
			if int(l.tempo_estado * 30.0) % 4 == 0:
				Especiais._fx(l, "thor_faisca", l.posicao_osso(MAO) + Vector2(0, -6), 0.15, {})
			if k >= 1.0: _cravar(l, op)
	return 0

static func _cravar(l: Lutador, op: Lutador) -> void:
	op.estado = "parado"; op.agarrado_por = null; op.boneco.t_max = -1.0
	var g := Especiais._g(l, {"dano": float(l.esp.get("dano", 170.0)), "derruba": true, "altura": "agarrao",
		"empurra": 120.0, "chip": 0.0, "hitstop": 0.2})
	var x := op.position.x
	if op.receber(l, g, op.posicao_osso("spine_03"), l.position.x):
		op.vel = Vector2(l.olhando * 40.0, 520.0)   # cravado: desce reto em vez de cair em arco
	else:
		op.position.y = 0.0
	Especiais._fx(l, "thor_raio", Vector2(x, 0.0), 0.4, {})
	Especiais._anim(l, "cross", 1.6)
	Som.tocar("nocaute", -6.0, 0.0); Som.tocar("queda", -1.0, 0.0)
	if l.main_ref:
		l.main_ref.tremor = maxf(l.main_ref.tremor, 0.3); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 3)
	Especiais._fim(l, 0.35)

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, _p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"thor_faisca":   # estalo de raio: quatro galhos tortos que somem
			for i in 4:
				var a := TAU * i / 4.0 + FxEsp.h(i) * 0.8
				var b := Vector2(cos(a), sin(a)) * (4.0 + k * 10.0)
				var m := b * 0.5 + Vector2(-b.y, b.x).normalized() * 2.0
				FxEsp.lin(ci, Vector2.ZERO, m, RAIO[1], 1); FxEsp.lin(ci, m, b, RAIO[2 if k < 0.5 else 1], 1)
			if k < 0.4: FxEsp.r(ci, -2, -2, 4, 4, RAIO[3])
		"thor_raio":     # o raio que cai do céu no ponto do agarrão, com o estouro no chão
			if k < 0.55:
				var x := 0.0
				var y := -240.0
				var i := 0
				while y < 0.0:
					var ny := minf(0.0, y + 14.0 + FxEsp.h(i) * 10.0)
					var nx := (FxEsp.h(i + 31) - 0.5) * 16.0
					FxEsp.lin(ci, Vector2(x, y), Vector2(nx, ny), RAIO[0], 5)
					FxEsp.lin(ci, Vector2(x, y), Vector2(nx, ny), RAIO[2] if k < 0.3 else RAIO[1], 3)
					FxEsp.lin(ci, Vector2(x, y), Vector2(nx, ny), RAIO[3], 1)
					x = nx; y = ny; i += 1
			var r := 6.0 + k * 34.0
			FxEsp.anel(ci, Vector2(0, -2), r, r * 0.22, 14, RAIO[1 if k < 0.6 else 0], k * 2.0, 2)
			if k < 0.3: FxEsp.r(ci, -12, -6, 24, 6, RAIO[3])
			for j in 8:
				var a2 := PI + FxEsp.h(j + 3) * PI
				var dd := (6.0 + FxEsp.h(j) * 26.0) * minf(1.0, k * 3.0)
				FxEsp.r(ci, cos(a2) * dd, sin(a2) * dd * 0.6 - 2.0, 2, 2, RAIO[2] if k < 0.5 else RAIO[1])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if e.get("tipo", "") == "thor_martelo":
		if sem_martelo(eu): return 0.0
		if reage == "projetil_longe": return 0.45
		if reage != "" or op.estado in ["caido", "levantando"]: return 0.0
		return 0.3 if dist > 110.0 and dist < float(e.get("alcance_forte", 210.0)) + 40.0 else 0.04
	# agarrão: só colado, com o rival no chão e sem estar reagindo a nada
	if reage != "" or op.no_ar() or op.estado in ["caido", "levantando", "queda", "nocaute"]: return 0.0
	return 0.55 if dist <= float(e.get("alcance", 70.0)) - 6.0 else 0.0
