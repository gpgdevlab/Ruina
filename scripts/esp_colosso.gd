extends RefCounted
class_name EspColosso
## COLOSSO DE FERRO, a máquina de guerra que perdeu o comandante (chefe).
##   Placas: ele começa inteiro e não treme com golpe fraco. Em duas marcas de vida uma parte da couraça cai no chão e fica lá: ele troca de
##     folha (assets/colosso/pixel/skins/placas1 e placas2: as mesmas poses sem as peças), anda e bate mais depressa e apanha mais.
##   Fogo de Cobertura (colosso_fogo): ↓ ↘ → + soco. Escuta a antena e aponta: três tiros caem da frota, cada um com a sua mira no chão.
##   Recolher Placas (colosso_placas): ↓ ↙ ← + soco. Finca os punhos e puxa a sucata do chão: ela vem por trás do rival. Placa que chega nele
##     volta para o lugar (uma vez por round); projétil do rival ou um golpe nele no caminho estragam o plano.

const COR := [Color8(96, 48, 24), Color8(214, 116, 44), Color8(255, 184, 84), Color8(255, 240, 196)]
const TINTA := [Color8(24, 28, 26), Color8(54, 62, 50), Color8(92, 100, 66), Color8(142, 146, 94)]
const FERRO := [Color8(20, 20, 32), Color8(64, 68, 86), Color8(128, 138, 152), Color8(112, 56, 40)]
const FOGO := preload("res://assets/colosso/pixel/obus.png")      # 14 quadros (remodelagem/colosso_obus.py)
const FAIXA := Color8(228, 212, 168)

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])

# ================================================================ as placas
class Placas extends Node:
	var l: Lutador
	var etapa := 0
	var voltou := false        # já recuperou uma neste round
	var marca := 0.0           # fração da vida em que cai a próxima
	var ritmo := 1.0           # quanto os golpes estão acelerados agora
	var folhas: Array = []
	var chao: Array = []       # peças caídas (Peca)

	func _ready() -> void:
		var base: Dictionary = l.boneco.folha; folhas = [base]; var pasta: String = String(l.dados["sprites"]).get_base_dir()
		for n in [1, 2]:
			var c := "%s/skins/placas%d/colosso_bicho.json" % [pasta, n]; var f := {"ppm": base["ppm"], "fps": base["fps"], "anims": base["anims"].duplicate()}
			if ResourceLoader.exists(c) or FileAccess.file_exists(c): f["anims"].merge(Sprites.carregar(c)["anims"], true)
			folhas.append(f)
			for a in f["anims"].values():
				for q in a["quadros"]: LuzPropria.mapa(q["tex"].atlas)
		l.dados = l.dados.duplicate(); recomeca()

	func recomeca() -> void:
		for p in chao:
			if is_instance_valid(p): p.queue_free()
		chao = []; voltou = false; _vira(0); marca = float(l.dados["placa_cai"][0])

	func _vira(n: int) -> void:
		etapa = n; var e: Dictionary = l.dados["etapas"][n]
		l.resiste = int(e["resiste"]); l.pele_extra = float(e["pele"]); l.dados["vel_andar"] = float(e["andar"])
		var r := float(e["golpe"]) / ritmo; ritmo = float(e["golpe"])
		for g in l.golpes.values(): g["vel"] = float(g["vel"]) * r; g["recup"] = float(g["recup"]) / r
		if l.boneco.folha == folhas[n]: return
		l.boneco.folha = folhas[n]; l.boneco._anim = folhas[n]["anims"].get(l.boneco.nome, folhas[n]["anims"]["idle"]); l.boneco._quadro = -1; l.boneco._mostrar()

	func _physics_process(_dt: float) -> void:
		if (etapa > 0 or voltou) and l.vida >= l.vida_max: recomeca(); return
		if etapa < 2 and l.vida <= marca * l.vida_max and l.congelado <= 0.0: cai()

	func cai() -> void:
		_vira(etapa + 1); marca = float(l.dados["placa_cai"][1]) if etapa == 1 and not voltou else marca - 0.2
		var pai := Especiais._pai(l); var quais: Array = [["ombreira", -14.0, -112.0], ["ombreira", 18.0, -112.0], ["manopla", -6.0, -84.0], ["greva", -16.0, -34.0]] if etapa == 1 else [["couraca", 10.0, -92.0], ["manopla", 26.0, -86.0], ["greva", 18.0, -34.0]]
		for i in quais.size():
			var p := Peca.new(); p.qual = quais[i][0]; p.position = l.position + Vector2(l.olhando * float(quais[i][1]), float(quais[i][2])); p.limite = l.limite_x + 20.0
			p.v = Vector2(-l.olhando * (50.0 + 46.0 * i) * (1.0 if i % 2 == 0 else -0.9), -120.0 - 34.0 * i); p.giro = (4.0 + i) * (1 if i % 2 else -1); p.z_index = 4; p.dono = l; pai.add_child(p); chao.append(p)
		FxEsp.tocar(pai, "colosso_solta", l.position + Vector2(0, -84), l.olhando, 0.45, {"cor": EspColosso.cor(l)}); Som.esp(l, "colosso_cai"); l.flash = maxf(l.flash, 0.7)
		if l.main_ref: l.main_ref.tremor = maxf(l.main_ref.tremor, 0.22); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 2)
		if l.vida > 0.0: l.aviso_luta.emit(l, "PERDEU A COURAÇA" if etapa == 2 else "PERDEU PLACAS")

	## uma placa chegou de volta
	func volta() -> void:
		if voltou or etapa == 0 or l.vida <= 0.0: return
		voltou = true; marca = l.vida / l.vida_max - 0.16; _vira(etapa - 1); l.flash = 0.8
		FxEsp.tocar(Especiais._pai(l), "colosso_encaixa", l.position + Vector2(0, -88), l.olhando, 0.36, {"cor": EspColosso.cor(l)}); Som.esp(l, "colosso_placas_encaixa"); l.aviso_luta.emit(l, "RECUPEROU PLACAS")
	func pode_voltar() -> bool: return etapa > 0 and not voltou

static func placas(l: Lutador) -> Placas: return l.get_node_or_null("Placas") as Placas

static func preparar(l: Lutador) -> void:
	var p := Placas.new(); p.l = l; p.name = "Placas"; l.add_child.call_deferred(p)      # depois de o boneco e os golpes existirem

## peça caída: quica uma vez, assenta e fica até o fim do round
class Peca extends Node2D:
	var qual := "ombreira"
	var dono: Lutador
	var v := Vector2.ZERO
	var giro := 3.0
	var ang := 0.0
	var parada := false
	var limite := 220.0
	func _physics_process(dt: float) -> void:
		if parada: return
		v.y += 560.0 * dt; position += v * dt; position.x = clampf(position.x, -limite, limite); ang += giro * dt
		if position.y >= -3.0 and v.y > 0.0:
			position.y = -3.0
			if v.y > 130.0: v = Vector2(v.x * 0.45, -v.y * 0.3); giro *= 0.5; Som.esp(dono, "colosso_chao", 0.0, 0.08, position.x)
			else: parada = true; ang = roundf(ang / PI) * PI; position = position.round()
		queue_redraw()
	func _draw() -> void: EspColosso.peca(self, Vector2.ZERO, qual, ang)

## desenho de uma peça da couraça vista de lado
static func peca(ci: CanvasItem, p: Vector2, qual: String, ang: float) -> void:
	var f := func(L: Array) -> PackedVector2Array:
		var r := PackedVector2Array()
		for q in L: r.append((p + Vector2(q[0], q[1]).rotated(ang)).round())
		return r
	match qual:
		"ombreira":
			FxEsp.poli(ci, f.call([[-13, 3], [-12, -4], [-7, -9], [2, -10], [9, -6], [13, 3]]), TINTA[2], TINTA[0]); FxEsp.poli(ci, f.call([[-10, -4], [-6, -8], [2, -9], [6, -6], [-2, -5]]), TINTA[3])
			FxEsp.poli(ci, f.call([[-2, -10], [2, -10], [4, 2], [0, 2]]), FAIXA); FxEsp.poli(ci, f.call([[-13, 3], [13, 3], [12, 5], [-12, 5]]), FERRO[3], TINTA[0])
		"couraca":
			FxEsp.poli(ci, f.call([[-19, 4], [-17, -5], [-9, -11], [8, -12], [17, -6], [19, 4]]), TINTA[2], TINTA[0]); FxEsp.poli(ci, f.call([[-14, -5], [-8, -10], [7, -11], [12, -7], [0, -6]]), TINTA[3])
			FxEsp.poli(ci, f.call([[7, -12], [12, -10], [14, 3], [9, 3]]), FAIXA); FxEsp.poli(ci, f.call([[-19, 4], [19, 4], [17, 6], [-17, 6]]), FERRO[3], TINTA[0])
			for x in [-12, -4, 4]: var q: Vector2 = p + Vector2(x, 0).rotated(ang); FxEsp.r(ci, q.x - 1, q.y - 1, 2, 2, FERRO[2])
		"manopla":
			FxEsp.poli(ci, f.call([[-10, 4], [-9, -5], [8, -7], [11, 5]]), TINTA[2], TINTA[0]); FxEsp.poli(ci, f.call([[-8, -4], [7, -6], [8, -3], [-8, -2]]), TINTA[3]); FxEsp.poli(ci, f.call([[-3, -6], [1, -6], [1, 4], [-3, 4]]), FAIXA); FxEsp.poli(ci, f.call([[8, -7], [11, -7], [13, 5], [10, 5]]), FERRO[3], TINTA[0])
		"greva":
			FxEsp.poli(ci, f.call([[-12, 3], [-11, -4], [10, -7], [13, 4]]), TINTA[1], TINTA[0]); FxEsp.poli(ci, f.call([[-9, -3], [9, -6], [9, -3], [-9, -1]]), TINTA[2]); FxEsp.poli(ci, f.call([[2, -6], [4, -6], [5, 4], [3, 4]]), FERRO[3])
		_:      # sucata do hangar: viga, engrenagem e chapa torta
			FxEsp.poli(ci, f.call([[-18, 5], [-17, -1], [-6, -4], [15, -8], [19, -2], [2, 4]]), FERRO[1], FERRO[0]); FxEsp.poli(ci, f.call([[-15, 0], [-5, -3], [14, -6], [14, -4], [-4, 0], [-15, 3]]), FERRO[2])
			var dentes := []
			for i in 16: dentes.append(Vector2(10.0 if i % 4 < 2 else 7.5, 0).rotated(TAU * i / 16.0) + Vector2(1, -2))
			FxEsp.poli(ci, f.call(dentes.map(func(d): return [d.x, d.y])), FERRO[3], FERRO[0]); FxEsp.poli(ci, f.call([[-4, -4], [-1, -8], [4, -7], [1, -5]]), Color8(196, 116, 72)); FxEsp.poli(ci, f.call([[-2, -1], [0, -5], [4, -3], [2, 1]]), FERRO[0])

# ================================================================ um tiro da frota
class Obus extends Projetil:
	const CAI := 0.13
	const ESTOURA := 0.12
	const FUMO := 0.6
	var espera := 0.0          # a vez dele
	var mira := 0.6
	var segue := false         # forte: a mira marca o rival quando acende
	var pegou := false
	var ultimo := false
	var c: Color

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspColosso.cor(dono_ as Lutador); fase = "espera_vez"; mira = float(esp["mira"]); espera = float(esp["ordem"]) * float(esp["entre"]); segue = bool(esp["segue"]); ultimo = int(esp["ordem"]) == 2; z_index = 14
		if ultimo: golpe["derruba"] = true
	func ativo() -> bool: return vivo and fase == "estoura" and not pegou and _round_valendo()
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return fase in ["cai", "estoura"] or (fase == "mira" and t_fase > mira - 0.32)
	func origem_x(alvo: Node2D) -> float:
		return position.x if absf(alvo.position.x - position.x) > 6.0 else super.origem_x(alvo)
	func apos_acerto(_alvo: Node2D) -> void: pegou = true
	func explodir(_fx := true) -> void:
		if fase in ["espera_vez", "mira"]: vivo = false; queue_free()
	func _physics_process(dt: float) -> void:
		if not vivo: return
		t_fase += dt; tempo = 0.0
		if fase in ["espera_vez", "mira"] and not _round_valendo(): explodir(); return
		match fase:
			"espera_vez":
				if _dono_golpeado(): explodir(); return      # a ordem que ainda não saiu se perde
				if t_fase >= espera:
					fase = "mira"; t_fase = 0.0; var l := dono as Lutador
					if segue and l.oponente: position.x = clampf(roundf(l.oponente.position.x), -l.limite_x, l.limite_x)
					Som.esp(dono, "colosso_fogo_mira", 0.0, 0.03, position.x)
			"mira":
				if t_fase >= mira: fase = "cai"; t_fase = 0.0
			"cai":
				if t_fase >= CAI:
					fase = "estoura"; t_fase = 0.0; Som.esp(dono, "colosso_fogo_estoura", 0.0, 0.05, position.x); var m = (dono as Lutador).main_ref
					if m: m.tremor = maxf(m.tremor, 0.16); m.tremor_forca = maxi(m.tremor_forca, 2)
			"estoura":
				if t_fase >= ESTOURA: fase = "fumo"; t_fase = 0.0
			"fumo":
				if t_fase >= FUMO: vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		match fase:
			"mira":      # quatro cantos que se fecham no chão, e um fio de luz que desce do teto
				var k := clampf(t_fase / mira, 0.0, 1.0); var rx := lerpf(34.0, 19.0, k); var ry := rx * 0.24; var acesa := k < 0.55 or int(t_fase * 20.0) % 2 == 0; var cc: Color = c if acesa else EspColosso.COR[1]
				for sx in [-1.0, 1.0]:
					for sy in [-1.0, 1.0]: FxEsp.lin(self, Vector2(sx * rx, sy * ry), Vector2(sx * (rx - 9.0), sy * ry), cc, 2 if k > 0.55 else 1); FxEsp.lin(self, Vector2(sx * rx, sy * ry), Vector2(sx * rx, sy * (ry - 3.0)), cc, 2 if k > 0.55 else 1)
				FxEsp.r(self, -1, -1, 3, 2, EspColosso.COR[3] if acesa else cc)
				for y in range(int(fmod(t_fase * 90.0, 12.0)), 210, 12): FxEsp.r(self, 0, -y - 6, 1, 4, Color(cc, 0.55 * (1.0 - y / 230.0)))
			"cai":
				var k := t_fase / CAI; var y := -230.0 * (1.0 - k * k)
				for i in 7: FxEsp.r(self, -3 + i % 2, y - 16.0 - i * 9.0, 6 - i * 0.7, 9, Color([EspColosso.COR[3], EspColosso.COR[2], EspColosso.COR[1], EspColosso.COR[0]][mini(3, i / 2)], 0.95 - i * 0.12))
				FxEsp.poli(self, PackedVector2Array([Vector2(-5, y - 14), Vector2(5, y - 14), Vector2(5, y - 3), Vector2(0, y + 5), Vector2(-5, y - 3)]), EspColosso.FERRO[1], EspColosso.FERRO[0]); FxEsp.r(self, -5, y - 11, 10, 3, EspColosso.FAIXA)
				FxEsp.anel_tracejado(self, Vector2.ZERO, 19.0, 4.5, 14, EspColosso.COR[3], t_fase * 9.0)
			"estoura", "fumo":      # clarão, coluna de fogo que vira fumaça e lascas do piso
				var t := t_fase + (ESTOURA if fase == "fumo" else 0.0); var k := t / (ESTOURA + FUMO)
				if k < 0.24: FxEsp.anel(self, Vector2.ZERO, 20.0 + 150.0 * k, 5.0 + 28.0 * k, 26, c, 0.0, 2)
				var q := mini(13, int(k * 14.0)); draw_texture_rect_region(EspColosso.FOGO, Rect2(-48, -106, 96, 112), Rect2(q * 96, 0, 96, 112))
				for i in 8:
					var vx := (FxEsp.h(i + 41) - 0.5) * 190.0; var p := Vector2(vx * t, -(90.0 + 80.0 * FxEsp.h(i + 60)) * t + 330.0 * t * t)
					if p.y < -1.0: FxEsp.lin(self, p.round(), (p + Vector2(4, 2).rotated(t * 14.0 + i)).round(), EspColosso.FERRO[2] if i % 2 else EspColosso.FERRO[3], 2)

# ================================================================ a sucata que volta
class Sucata extends Projetil:
	const TREME := 0.34        # treme no chão e sobe: o aviso
	var qual := "viga"
	var pegou := false
	var ang := 0.0
	var de := Vector2.ZERO
	var alto := -46.0
	var atraso := 0.0
	var c: Color
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspColosso.cor(dono_ as Lutador); de = position; fase = "treme"; qual = esp["qual"]; alto = float(esp["alto"]); atraso = float(esp["atraso"]); ang = float(esp.get("ang", 0.0)); z_index = 13; dir = 1 if dono.position.x > position.x else -1
	func ativo() -> bool: return vivo and fase == "voo" and not pegou and _round_valendo()
	func pode_anular() -> bool: return vivo and fase == "voo"
	func voador() -> bool: return fase == "voo"
	func ameaca() -> bool: return fase == "voo" or t_fase > TREME * 0.4
	func origem_x(alvo: Node2D) -> float: return alvo.position.x - dir * 20.0
	func apos_acerto(_alvo: Node2D) -> void: pegou = true; FxEsp.tocar(get_parent(), "colosso_lascas", position, dir, 0.3, {})
	func explodir(com_fx := true) -> void:
		if not vivo: return
		vivo = false; queue_free()
		if com_fx and get_parent(): Som.esp(dono, "colosso_placas_quebra", 0.0, 0.05, position.x); FxEsp.tocar(get_parent(), "colosso_lascas", position, dir, 0.45, {"tudo": true})
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		if not _round_valendo() or _dono_golpeado(): explodir(); return
		t_fase += dt; tempo = 0.0
		if fase == "treme":
			var k := clampf((t_fase - atraso) / TREME, 0.0, 1.0); position = (de + Vector2(sin(t_fase * 70.0) * 1.5 * (1.0 - k), lerpf(0.0, alto, k * k))).round(); ang += dt * 9.0 * k
			if k >= 1.0: fase = "voo"; t_fase = 0.0; Som.esp(dono, "colosso_placas_voa", 0.0, 0.05, position.x)
		else:
			dir = 1 if dono.position.x > position.x else -1; var v_ := vel * minf(1.35, 0.5 + t_fase * 2.4); var falta := absf(dono.position.x - position.x); position.x += dir * v_ * dt; ang += dt * 12.0 * dir
			position.y = move_toward(position.y, -86.0, dt * 150.0) if falta < 70.0 else position.y
			if falta < 14.0:
				vivo = false; var p := EspColosso.placas(dono as Lutador)
				if p and p.pode_voltar() and esp.get("placa", false): p.volta()
				else: FxEsp.tocar(get_parent(), "colosso_lascas", position, dir, 0.25, {}); Som.esp(dono, "colosso_chao", 0.0, 0.05, position.x)
				queue_free(); return
		queue_redraw()
	func _draw() -> void:
		if fase == "voo":
			for i in 5: FxEsp.lin(self, Vector2(-dir * (13.0 + i * 8.0), -6.0 + (i * 5) % 12), Vector2(-dir * (18.0 + i * 8.0), -6.0 + (i * 5) % 12), Color(c if i < 2 else EspColosso.COR[1], 0.85 - i * 0.15), 1)
		else: FxEsp.anel_tracejado(self, Vector2(0, -(position.y - de.y) + 2.0), 15.0, 4.0, 10, c, t_fase * 8.0)
		EspColosso.peca(self, Vector2.ZERO, qual, ang)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 100.0
	l.ef["fase"] = "abre"
	if l.esp["tipo"] == "colosso_placas":
		if l.ia: l.forca_esp = "forte" if placas(l) and placas(l).etapa > 0 or randf() < 0.5 else "fraco"
		Especiais._anim(l, "colosso_placas", vel); return
	if l.ia: l.forca_esp = "fraco" if d < 150.0 and randf() < 0.35 else "forte"
	Especiais._anim(l, "special", vel * 1.05)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.main_ref == null: return 1 if Especiais._anim_acabou(l) else 0
	var fraco := l.forca_esp == "fraco"
	if l.esp["tipo"] == "colosso_fogo":
		if ef["fase"] == "abre" and q >= 9.0:
			ef["fase"] = "foi"; l.lancado = true
			for i in 3:
				var e: Dictionary = l.esp.duplicate(); e["classe"] = Obus; e["ordem"] = i; e["segue"] = not fraco; var x := l.position.x + l.olhando * (float(e["perto"]) + float(e["passo"]) * i)
				l.main_ref.criar_objeto(l, e, Vector2(clampf(x, -l.limite_x, l.limite_x), 0.0))
	elif ef["fase"] == "abre" and q >= 5.0:
		ef["fase"] = "foi"; l.lancado = true; _puxa(l, 1 if fraco else 2)
	return 1 if Especiais._anim_acabou(l) else 0

## escolhe o que vem: primeiro as placas caídas mais longe dele; faltando, sucata do hangar que estava atrás do rival
static func _puxa(l: Lutador, n: int) -> void:
	var p := placas(l); var caidas: Array = [] if p == null else p.chao.filter(func(x): return is_instance_valid(x) and x.parada)
	var ox: float = l.oponente.position.x if l.oponente else l.position.x + l.olhando * 80.0; var lado := signf(ox - l.position.x); lado = float(l.olhando) if lado == 0.0 else lado
	caidas.sort_custom(func(a, b): return (a.position.x - l.position.x) * lado > (b.position.x - l.position.x) * lado)
	for i in n:
		var e: Dictionary = l.esp.duplicate(); e["classe"] = Sucata; e["alto"] = -52.0 if i == 0 else -22.0; e["atraso"] = 0.16 * i; e["qual"] = "viga"; e["placa"] = i == 0 and p != null and p.pode_voltar()
		var pos := Vector2(clampf(ox + lado * (float(e["atras"]) + 22.0 * i), -l.limite_x - 16.0, l.limite_x + 16.0), -3.0)
		if not caidas.is_empty():
			var c: Peca = caidas.pop_front(); e["qual"] = c.qual; e["ang"] = c.ang; pos = c.position if (c.position.x - ox) * lado > 26.0 else pos; p.chao.erase(c); c.queue_free()
		pos.x = clampf(pos.x, l.main_ref.cam_x - 246.0, l.main_ref.cam_x + 246.0)      # fora da tela o jogo apaga o objeto
		if i > 0: e["slot"] = ""      # só a primeira ocupa a vaga de armadilha: a vaga guarda um objeto e apagaria a outra
		l.main_ref.criar_objeto(l, e, pos)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(_l: Lutador) -> void: pass

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2])
	match nome:
		"colosso_solta":     # os rebites estouram: vapor pelas juntas e faíscas
			for i in 12:
				var d := Vector2.from_angle(TAU * FxEsp.h(i)); var r := 9.0 * (1.0 - k); ci.draw_circle((d * (10.0 + 54.0 * sqrt(k)) * Vector2(1, 0.8)).round(), maxf(1.0, r), Color(Color8(196, 190, 196) if i % 2 else Color8(132, 126, 140), 0.8 * (1.0 - k)))
			for i in 9:
				var d := Vector2.from_angle(TAU * FxEsp.h(i + 30)); var o := d * (60.0 + 90.0 * FxEsp.h(i + 50)) * t + Vector2(0, 220.0 * t * t); FxEsp.lin(ci, o.round(), (o + d * 4.0).round(), c if i % 2 else COR[3], 1)
			if k < 0.25: FxEsp.brilho(ci, Vector2.ZERO, int(22.0 * (1.0 - k * 3.0)), c, COR[3])
		"colosso_encaixa":     # a placa bate no lugar e os rebites acendem em volta
			for i in 10:
				var d := Vector2.from_angle(TAU * i / 10.0); FxEsp.lin(ci, d * lerpf(46.0, 20.0, k), d * lerpf(56.0, 24.0, k), c if k < 0.6 else COR[1], 2)
			if k > 0.5: FxEsp.brilho(ci, Vector2.ZERO, int(26.0 * (1.0 - k)), c, COR[3])
		"colosso_lascas":
			for i in (12 if p.get("tudo", false) else 6):
				var d := Vector2.from_angle(TAU * FxEsp.h(i) - PI * 0.5); var o := d * (40.0 + 80.0 * FxEsp.h(i + 20)) * t + Vector2(0, 230.0 * t * t)
				if k > 0.7 and i % 2: continue
				FxEsp.lin(ci, o.round(), (o + d.rotated(t * 12.0) * 5.0).round(), [FERRO[2], FERRO[3], TINTA[2]][i % 3], 2)
			if k < 0.3: FxEsp.brilho(ci, Vector2.ZERO, int(12.0 * (1.0 - k * 2.0)), c, COR[3])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado == "nocaute" or reage != "": return 0.0
	if e.get("tipo", "") == "colosso_placas":
		if is_instance_valid(eu.armadilha): return 0.0
		var p := placas(eu)
		return (0.4 if p and p.pode_voltar() else 0.14) if dist > 75.0 else 0.03
	if is_instance_valid(eu.projetil): return 0.0
	if op.estado in ["caido", "queda"]: return 0.4 if dist > 60.0 else 0.15
	return 0.34 if dist > 115.0 else 0.04
