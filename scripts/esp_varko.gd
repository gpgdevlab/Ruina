extends RefCounted
## Especiais de VARKO. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##  varko_bocarra: crava a manopla no chão; a cabeça gigante de sucata se junta, abre a boca (aviso) e fecha a mordida
##  varko_matilha: vira lobo, avança e emenda serra, corrente, marreta e garras; só continua enquanto acertar
## Cada skin é outro animal (FUTURISTA rinoceronte, FERRO-VELHO crocodilo): muda a folha, os golpes são os mesmos (skins.gd)
## As ações lobo_* moram na folha do próprio Varko: qualquer outra ação (apanhar, defender...) já é a forma humana.

const SUCATA := "res://assets/varko/pixel/extra/sucatao.json"
const Q := 15.0                 # quadros por segundo das folhas
const VEL_ESP := 1.25           # velocidade do corpo na Bocarra
const VEL_CAB := 1.3            # velocidade da cabeça de sucata
const CAB_MORDE := 9.0          # quadro em que a boca fecha
const T := [Color8(16, 10, 14), Color8(66, 24, 14), Color8(170, 78, 32), Color8(255, 132, 44), Color8(255, 214, 120), Color8(255, 250, 220)]
const ACO := [Color8(22, 24, 32), Color8(66, 74, 90), Color8(130, 142, 158), Color8(212, 222, 230)]

## golpes do lobo: anim, quadros ativos, distância ideal (px entre os nós), quadro em que emenda o próximo,
## px que o corpo andou no desenho até a emenda, efeito
const LOBO := [
	{"anim": "lobo_serra", "ativo": [2.0, 4.6], "dist": 94.0, "emenda": 5.0, "anda": 8.0, "fx": "varko_faisca", "empurra": 40.0, "som": "golpe_forte_metal"},
	{"anim": "lobo_corrente", "ativo": [3.0, 4.9], "dist": 100.0, "emenda": 6.0, "anda": 0.0, "fx": "varko_faisca", "empurra": -200.0, "som": "golpe_fraco_metal"},
	{"anim": "lobo_marreta", "ativo": [4.0, 5.8], "dist": 92.0, "emenda": 6.6, "anda": 8.0, "fx": "varko_pancada", "empurra": 50.0, "som": "golpe_forte_pedra"},
	{"anim": "lobo_garra", "ativo": [2.0, 2.9], "dist": 74.0, "emenda": -1.0, "anda": 0.0, "fx": "varko_rasgo", "empurra": 20.0, "som": "golpe_fraco_carne"},
	{"anim": "", "ativo": [5.0, 6.8], "dist": 50.0, "emenda": 8.5, "anda": 21.0, "fx": "varko_rasgo", "empurra": 220.0, "som": "golpe_forte_carne"},
]
const VEL_LOBO := 1.45

# ---------------------------------------------------------------- a cabeça de sucata (nó próprio, some sozinha)
class Cabeca extends Node2D:
	var boneco: Sprites.Boneco
	var solta := false          # true = desabando sozinha
	func _init(folha: String) -> void:
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		boneco = Sprites.Boneco.new(folha); add_child(boneco)
		boneco.tocar("bocarra", VEL_CAB, true)
		z_index = 20
	func quadro() -> float: return boneco.t * Q
	func anda(dt: float) -> void:
		boneco.avancar(dt)
		if boneco.t >= boneco.duracao() - 0.01: queue_free()
	func desaba() -> void:
		if solta: return
		solta = true
		if quadro() < 12.0:
			# ainda se juntando: o monte baixo do fim combina com o monte baixo do começo
			boneco.t = (15.0 if quadro() < 2.0 else 12.0) / Q
		boneco.vel = VEL_CAB * 1.1
	func _process(dt: float) -> void:
		if solta: anda(dt)

static func _matar(ef: Dictionary) -> void:
	var c = ef.get("cab")
	if c != null and is_instance_valid(c): c.desaba()

# ---------------------------------------------------------------- começo
static func iniciar(l: Lutador, _vel: float) -> void:
	l.ef["fase"] = "comeca"
	if l.esp.get("tipo", "") == "varko_bocarra":
		l.ef["folha"] = Skins.extra(SUCATA, l.personagem, l.jogador); Sprites.carregar(l.ef["folha"])
		l.tocar("special", VEL_ESP, true)
	else:
		l.tocar("vira_lobo", 1.8, true)
		Especiais._seguir(l, "varko_junta", l, "spine_01", 0.34, {})

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _bocarra(l, dt) if l.esp.get("tipo", "") == "varko_bocarra" else _matilha(l, dt)

# ---------------------------------------------------------------- 1. BOCARRA DE SUCATA
static func _bocarra(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var q := l.boneco.t * Q
	var cab = ef.get("cab")
	var viva: bool = cab != null and is_instance_valid(cab)
	match ef["fase"]:
		"comeca":
			if q >= 4.0:
				ef["fase"] = "junta"
				var d := float(Especiais._forca(l, l.esp.get("dist_fraco", 14.0), l.esp.get("dist_forte", 44.0)))
				var c := Cabeca.new(ef["folha"])
				c.position = Vector2(roundf(l.position.x + l.olhando * d), 0.0)
				c.boneco.olhando = l.olhando
				Especiais._pai(l).add_child(c)
				ef["cab"] = c; ef["lado"] = l.olhando
				Especiais._fx(l, "varko_poeira", Vector2(l.posicao_osso("hand_r").x, 0.0), 0.4, {})
				Som.tocar("golpe_forte_pedra", -4.0, 0.05); Som.tocar("queda", -8.0, 0.1)
		"junta", "morde":
			if not viva:
				Especiais._fim(l, 0.2); return 0
			cab.anda(dt)
			var qc: float = cab.quadro()
			if ef["fase"] == "junta":
				# segura o braço erguido até a boca chegar no ponto de fechar
				l.boneco.t_max = 9.5 / Q
				if qc >= 5.0 and not ef.get("rosnou", false):
					ef["rosnou"] = true; Som.tocar("explosao", -12.0, 0.15)
				if qc >= CAB_MORDE - 0.6:
					ef["fase"] = "morde"; l.boneco.t_max = -1.0; l.boneco.t = maxf(l.boneco.t, 9.6 / Q)
			else:
				if qc >= CAB_MORDE and not ef.get("fechou", false):
					ef["fechou"] = true
					var lado: int = ef["lado"]
					Especiais._fx(l, "varko_mordida", cab.position + Vector2(lado * 84.0, -52.0), 0.26, {}, lado)
					Som.tocar("golpe_forte_metal", -2.0, 0.05); Som.tocar("queda", -6.0, 0.0)
				if qc >= CAB_MORDE and qc < CAB_MORDE + 1.8 and Especiais._op_ok(l) and not l.ja_acertou:
					var x: float = cab.position.x; var s: float = ef["lado"]
					var circ := []
					for k in [[4.0, 40.0, 20.0], [28.0, 50.0, 19.0], [50.0, 52.0, 19.0], [72.0, 52.0, 19.0], [92.0, 52.0, 17.0]]:
						circ.append([Vector2(x + s * k[0], -k[1]), k[2]])
					l._acertar_com(Especiais._g(l, {"projetil": false}), circ)
				if l.ja_acertou and Especiais._defendeu(l): ef["defendeu"] = true
				if qc >= 12.0:
					cab.desaba(); ef["cab"] = null; ef["fase"] = "volta"
		"volta":
			pass
	if ef["fase"] == "volta" and (l.boneco.t >= l.boneco.duracao() or not l.boneco.tocando()):
		l.tocar("idle", 1.0, true)
		Especiais._fim(l, 0.0 if l.ja_acertou and not ef.get("defendeu", false) else 0.28)
	return 0

# ---------------------------------------------------------------- 2. MATILHA DE UM
static func _matilha(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var q := l.boneco.t * Q
	var op := l.oponente
	match ef["fase"]:
		"comeca":
			if q >= 3.4:
				ef["fase"] = "uiva"; ef["lobo"] = true
				l.tocar("lobo_entra", 1.5, true)
				Especiais._seguir(l, "varko_brasa", l, "spine_01", 0.3, {})
				Som.tocar("explosao", -6.0, 0.05)
		"uiva":
			if q >= 4.0:
				ef["fase"] = "corre"; ef["andou"] = 0.0
				Especiais._fx(l, "varko_poeira", Vector2(l.position.x, 0.0), 0.35, {}, -l.olhando)
				Som.tocar("ar_forte", -5.0, 0.1)
		"corre":
			var mx := float(Especiais._forca(l, l.esp.get("dist_fraco", 60.0), l.esp.get("dist_forte", 115.0)))
			var dx := minf(430.0 * dt, mx - float(ef["andou"]))
			var falta := (op.position.x - l.position.x) * l.olhando - LOBO[0]["dist"] if op else mx
			if falta > 0.0: dx = minf(dx, falta)
			else: dx = 0.0
			ef["andou"] = float(ef["andou"]) + dx
			l.position.x += l.olhando * dx; l._limitar()
			if float(ef["andou"]) >= mx - 0.5 or falta <= 0.5: _proximo(l, 0)
		"golpes":
			var i: int = ef["i"]; var g0: Dictionary = LOBO[i]
			# ajusta a distância no começo de cada golpe (negativo = recua para a ponta da arma pegar em cheio)
			var passo_px := float(ef.get("passo_px", 0.0))
			if passo_px != 0.0:
				var d := clampf(passo_px, -460.0 * dt, 460.0 * dt); ef["passo_px"] = passo_px - d
				l.position.x += l.olhando * d; l._limitar()
			var a0: float = g0["ativo"][0]; var a1: float = g0["ativo"][1]
			if q >= a0 - 0.5 and not ef.get("zuniu", false):
				ef["zuniu"] = true; Som.tocar("ar_forte", -7.0, 0.12)
			if q >= a0 and q < a1 and not l.ja_acertou and Especiais._op_ok(l):
				var ult := i == LOBO.size() - 1
				var g := Especiais._g(l, {"dano": float((l.esp["danos"] as Array)[i]), "atordoa": 0.55, "defesa": 0.3, "empurra": g0["empurra"],
					"hitstop": 0.2 if ult else 0.085, "derruba": ult, "lanca": ult, "projetil": false})
				var circ := _area(l, i)
				l._acertar_com(g, circ)
				if l.ja_acertou:
					var onde: Vector2 = circ[0][0].lerp(op.posicao_osso("spine_03"), 0.5)
					Especiais._fx(l, g0["fx"], onde, 0.28, {"sobe": ult})
					Som.tocar(g0["som"], -4.0, 0.08)
			var pegou: bool = l.ja_acertou and not ef.get("defendeu", false)
			if l.ja_acertou and op and op.estado == "defendendo": ef["defendeu"] = true; pegou = false
			# a primeira garra emenda na segunda dentro da mesma ação
			if i == 3 and q >= 4.4:
				if pegou: _proximo(l, 4)
				else: _volta(l, 0.24)
				return 0
			if i != 3 and q >= float(g0["emenda"]):
				l.position.x += l.olhando * float(g0["anda"]) * (1.0 if i == 4 or op == null or absf(op.position.x - l.position.x) > 50.0 + float(g0["anda"]) else 0.0)
				l._limitar()
				if i == LOBO.size() - 1: _volta(l, 0.1 if pegou else 0.2)
				elif pegou: _proximo(l, i + 1)
				else: _volta(l, 0.26)
		"volta":
			if q >= 6.0 and not ef.get("humano", false):
				ef["humano"] = true; ef["lobo"] = false
				Especiais._seguir(l, "varko_solta", l, "spine_01", 0.4, {})
				Especiais._seguir(l, "varko_brasa", l, "spine_01", 0.2, {})
				Som.tocar("golpe_fraco_metal", -10.0, 0.1)
				l.tocar("idle", 1.0, true)
				Especiais._fim(l, float(ef.get("extra", 0.1)))
	return 0

static func _proximo(l: Lutador, i: int) -> void:
	var ef := l.ef
	ef["fase"] = "golpes"; ef["i"] = i; ef["zuniu"] = false; ef["defendeu"] = false
	l.ja_acertou = false
	if LOBO[i]["anim"] != "": l.tocar(LOBO[i]["anim"], VEL_LOBO, true)
	ef["passo_px"] = 0.0
	if l.oponente:
		var recuo := -40.0 if i in [1, 2] else 0.0      # corrente e marreta são compridas: coladas, passariam por trás do adversário
		ef["passo_px"] = clampf((l.oponente.position.x - l.position.x) * l.olhando - float(LOBO[i]["dist"]), recuo, 40.0)

static func _volta(l: Lutador, extra: float) -> void:
	l.ef["fase"] = "volta"; l.ef["extra"] = extra
	l.tocar("lobo_sai", 1.35, true)

## onde cada arma bate (círculos no mundo)
static func _area(l: Lutador, i: int) -> Array:
	var s := float(l.olhando)
	var m := l.posicao_osso("hand_l" if i == 3 else "hand_r")
	match i:
		0: return [[m + Vector2(s * 42, 2), 17.0], [m + Vector2(s * 18, 0), 11.0], [m, 10.0]]
		1: return [[m + Vector2(s * 62, 2), 13.0], [m + Vector2(s * 40, 0), 9.0], [m + Vector2(s * 18, 0), 9.0], [m, 10.0]]
		2: return [[m + Vector2(s * 44, 12), 17.0], [m + Vector2(s * 22, 5), 12.0], [m, 12.0]]
		3: return [[m + Vector2(s * 12, 2), 15.0], [m, 12.0]]
	return [[m + Vector2(s * 4, -6), 17.0], [m + Vector2(s * 2, 22), 18.0], [l.posicao_osso("spine_03") + Vector2(s * 18, 4), 15.0]]

# ---------------------------------------------------------------- interrupções
## golpe chegando durante o especial: 0 = apanha normal, 1 = segurou, 2 = passou sem acertar
static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	_matar(l.ef)
	if l.ef.get("lobo", false):
		l.ef["lobo"] = false
		Especiais._fx(l, "varko_solta", l.posicao_osso("spine_01"), 0.4, {})
		# nunca fica um quadro de lobo para trás: quem chamou troca a ação logo depois, mas no round novo não
		if l.boneco.nome.begins_with("lobo_"): l.tocar("idle", 1.0, true)

# ---------------------------------------------------------------- desenhos (pixel a pixel, olhando para a direita)
static func _caco(ci: CanvasItem, p: Vector2, tam: int, i: int) -> void:
	var c: Color = [T[2], ACO[2], ACO[1], T[3]][i % 4]
	FxEsp.r(ci, p.x - 1, p.y - 1, tam + 2, tam + 2, T[0]); FxEsp.r(ci, p.x, p.y, tam, tam, c)
	FxEsp.px(ci, p.x, p.y, ACO[3] if i % 4 in [1, 2] else T[4])

static func _fenda(ci: CanvasItem, c: Vector2, ang: float, r0: float, r1: float, larg: float, cor: Color) -> void:
	var d := Vector2(cos(ang), sin(ang)); var n := Vector2(-d.y, d.x)
	FxEsp.poli(ci, PackedVector2Array([c + d * r0 - n * larg, c + d * r1, c + d * r0 + n * larg]), cor)

static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"varko_poeira":      # pancada no chão: placas levantam e faíscas
			for i in 11:
				var h := FxEsp.h(i); var v := Vector2(lerpf(-60, 130, h), -lerpf(60, 190, FxEsp.h(i + 20)))
				var q := v * t + Vector2(0, 420.0 * t * t)
				if q.y < 1.0 and k < 0.75 + h * 0.25: _caco(ci, q, 1 + i % 3, i)
			for i in 7:
				var x := lerpf(-10, 46, i / 6.0) * (0.5 + k * 0.7); var w := roundf((1.0 - k) * (5 + 4 * FxEsp.h(i + 3)))
				if w >= 1.0: FxEsp.r(ci, x - w, -w * 0.7, w * 2, w * 0.7, Color8(120, 92, 74) if i % 2 == 0 else Color8(82, 62, 56))
		"varko_mordida":     # dentes batendo: estilhaço de metal em dentes de serra
			if k < 0.3:
				for s in [-1.0, 1.0]:
					for i in 5:
						var x := -34.0 + i * 15.0; var a := (1.0 - k * 1.8) * 12.0
						FxEsp.poli(ci, PackedVector2Array([Vector2(x - 4, s * 2), Vector2(x + 4, s * 2), Vector2(x + 1, s * (4 + a))]), T[5] if k < 0.2 else T[4])
			for i in 14:
				var an := -1.35 + 2.7 * FxEsp.h(i); var r := 16.0 + k * (46.0 + 40.0 * FxEsp.h(i + 9))
				var d := Vector2(cos(an), sin(an)); var cor: Color = T[5] if k < 0.25 else (T[4] if k < 0.55 else T[3])
				if k < 0.9: FxEsp.lin(ci, Vector2(14, 0) + d * r, Vector2(14, 0) + d * (r + 9.0 * (1.0 - k)), cor)
		"varko_junta":       # sucata voando para o corpo
			for i in 18:
				var a := TAU * FxEsp.h(i) ; var r := (1.0 - fposmod(k * 1.2 + FxEsp.h(i + 7) * 0.35, 1.0)) * (46.0 + 26.0 * FxEsp.h(i + 3))
				var q := Vector2(cos(a) * r, sin(a) * r * 0.9)
				if k > 0.05 and r > 8.0 and q.y < 46.0: _caco(ci, q, 1 + i % 3, i)
			var n := int(k * 6.0)
			for i in n: FxEsp.brilho(ci, Vector2(8, -6) + Vector2(FxEsp.h(i) * 20 - 10, FxEsp.h(i + 5) * 24 - 12), 2, T[3], T[5])
		"varko_brasa":       # clarão de brasa: estrela de lascas, nada de círculo
			var f := sin(minf(1.0, k * 1.6) * PI * 0.5)
			for i in 13:
				var an := TAU * i / 13.0 + FxEsp.h(i) * 0.3; var r1 := f * (34.0 + 26.0 * FxEsp.h(i + 2)); var r0 := r1 * maxf(0.12, k * 1.15 - 0.15)
				if k < 0.92:
					_fenda(ci, Vector2(0, -8), an, r0, r1, 5.0 * (1.0 - k) + 1.0, T[2])
					if k < 0.7: _fenda(ci, Vector2(0, -8), an, r0, r1 * 0.82, 3.0 * (1.0 - k), T[4])
			for i in 16:
				var an2 := TAU * FxEsp.h(i + 30); var q2 := Vector2(cos(an2), sin(an2)) * (14.0 + k * 62.0 * (0.5 + FxEsp.h(i + 31))) + Vector2(0, -8.0 - 22.0 * k * k)
				if k < 0.6 + 0.4 * FxEsp.h(i): FxEsp.r(ci, q2.x, q2.y, 2 if k < 0.5 else 1, 2 if k < 0.5 else 1, T[4] if i % 3 == 0 else T[3])
		"varko_solta":       # a casca de lobo cai do corpo
			for i in 20:
				var v := Vector2(lerpf(-95, 95, FxEsp.h(i)), -lerpf(20, 130, FxEsp.h(i + 11)))
				var q := Vector2((FxEsp.h(i + 5) - 0.5) * 22.0, (FxEsp.h(i + 6) - 0.5) * 50.0 - 10.0) + v * t + Vector2(0, 380.0 * t * t)
				if q.y < 52.0 and k < 0.6 + 0.4 * FxEsp.h(i + 2): _caco(ci, q, 1 + i % 3, i)
			if k < 0.35:
				for i in 8: FxEsp.brilho(ci, Vector2((FxEsp.h(i) - 0.5) * 30, (FxEsp.h(i + 1) - 0.5) * 54 - 8), 2, T[3], T[5])
		"varko_faisca":      # metal no metal: leque de faíscas para trás e para cima
			for i in 16:
				var an := lerpf(-2.9, 0.5, FxEsp.h(i)); var d := Vector2(cos(an), sin(an)); var r := k * (30.0 + 34.0 * FxEsp.h(i + 8))
				var q := d * r + Vector2(0, 26.0 * k * k)
				if k < 0.65 + 0.35 * FxEsp.h(i + 1): FxEsp.lin(ci, q, q + d * (7.0 * (1.0 - k) + 1.0), T[5] if k < 0.3 else (T[4] if i % 2 == 0 else T[3]))
			if k < 0.4:
				for i in 4: _fenda(ci, Vector2.ZERO, PI * 0.25 + PI * 0.5 * i, 0.0, 14.0 * (1.0 - k), 3.0, T[5])
		"varko_pancada":     # marreta: lascas grossas e cacos
			for i in 9:
				var an := TAU * i / 9.0 + 0.2; var r := 8.0 + 26.0 * sqrt(k)
				if k < 0.75: _fenda(ci, Vector2.ZERO, an, r, r + 15.0 * (1.0 - k), 4.0 * (1.0 - k), T[5] if k < 0.25 else T[4])
			for i in 10:
				var v := Vector2(lerpf(-70, 120, FxEsp.h(i)), -lerpf(10, 120, FxEsp.h(i + 4)))
				var q := v * t + Vector2(0, 300.0 * t * t)
				if k < 0.95: _caco(ci, q, 1 + i % 3, i)
		"varko_rasgo":       # três rasgos paralelos; "sobe" = o último, de baixo para cima
			var sobe: bool = p.get("sobe", false)
			var ini := clampf(k * 1.5 - 0.5, 0.0, 1.0); var fim := clampf(k * 4.0 + 0.3, 0.0, 1.0)
			for borda in [true, false]:      # contorno primeiro, miolo por cima
				for i in 3:
					for j in 40:
						var u := j / 39.0
						if u < ini or u > fim: continue
						var y := (lerpf(26, -30, u) if sobe else lerpf(-24, 20, u)) + (i - 1) * 3.0
						var x := -6.0 + i * 9.0 + 15.0 * sin(u * PI) - 6.0 + (u * 10.0 if sobe else -u * 8.0)
						var w := maxf(1.0, roundf(3.5 * sin(u * PI)))
						if borda: FxEsp.r(ci, x - 1, y - 1, w + 2, 4, T[1])
						else: FxEsp.r(ci, x, y, w, 2, T[5] if k < 0.4 else T[4])

## CPU: quanto vale usar agora (0..1)
static func vale(_eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if reage != "" or op.no_ar() or op.position.y < -10.0 or op.estado in ["caido", "levantando", "queda"]: return 0.0
	if e.get("tipo", "") == "varko_bocarra": return 0.5 if dist > 55.0 and dist < 150.0 else 0.05
	if dist > 190.0: return 0.0
	return 0.5 if op.estado in ["golpe", "pouso", "especial"] else (0.4 if dist > 60.0 else 0.2)
