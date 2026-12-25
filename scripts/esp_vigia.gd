extends RefCounted
class_name EspVigia
## VIGIA OCO, o guarda do Arquivo dos Sem-Nome (chefe).
##   Gavetas Soltas (vigia_gavetas): ↓ ↘ → + soco. Puxa uma gaveta do nada; ela sai por cima dele, bate na ida, para no fim, vira de
##     lado e volta baixa, pelas costas de quem desviou. No forte saem duas, a segunda mais alta e um instante depois.
##   Página em Branco (vigia_apaga): ↓ ↙ ← + soco. Folhas saem do chão dos dois lados e se fecham no lugar em que o rival estava
##     (0,62 s para sair dali). Pegou: a barra de vida dele fica em branco por uns segundos e o nome perde letras.

const COR := [Color8(38, 20, 72), Color8(98, 66, 178), Color8(174, 144, 255), Color8(244, 236, 255)]
const PAPEL := [Color8(104, 88, 112), Color8(176, 160, 160), Color8(226, 214, 202), Color8(250, 244, 230)]
const FOLHA_GAVETA := "res://assets/vigia/pixel/extra/gaveta.json"

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])

## folha de papel girando: a largura aparente muda com o giro e o verso é mais escuro
static func folha(ci: CanvasItem, p: Vector2, giro: float, tam := 1.0, cr := -1) -> void:
	var w := cos(giro); var u := Vector2.from_angle(sin(giro * 0.6) * 0.9); var n := u.orthogonal()
	var a := u * maxf(1.0, absf(w) * 4.5 * tam); var b := n * 5.5 * tam; var c: Color = PAPEL[cr] if cr >= 0 else (PAPEL[3] if w > 0.35 else (PAPEL[2] if w > -0.35 else PAPEL[1]))
	FxEsp.poli(ci, PackedVector2Array([p - a - b, p + a - b, p + a + b, p - a + b]), c, PAPEL[0])
	if absf(w) > 0.6 and tam > 0.8: FxEsp.lin(ci, p - a * 0.5 - n * 1.5, p + a * 0.5 - n * 1.5, PAPEL[1], 1); FxEsp.lin(ci, p - a * 0.5 + n * 1.5, p + a * 0.2 + n * 1.5, PAPEL[1], 1)

# ================================================================ a gaveta
class Gaveta extends Projetil:
	const IDA := 0.46
	const PARA := 0.20
	const VOLTA := 0.58
	var ordem := 0             # 0 = a de baixo, 1 = a de cima (só no forte)
	var saida := Vector2.ZERO
	var ate := 0.0
	var bateu := false         # uma vez na ida, outra na volta
	var ang := 0.0
	var poses: Array = []
	var papeis: Array = []     # [posição no mundo, velocidade, idade, giro]
	var c: Color

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		var l := dono_ as Lutador; tipo = "reto"; alcance = 0.0; c = EspVigia.cor(l); ordem = int(esp.get("ordem", 0)); saida = position
		ate = float(esp["alcance_fraco" if esp.get("_forca", "forte") == "fraco" else "alcance_forte"]) - ordem * 26.0
		if ResourceLoader.exists(EspVigia.FOLHA_GAVETA) or FileAccess.file_exists(EspVigia.FOLHA_GAVETA): poses = Sprites.carregar(EspVigia.FOLHA_GAVETA)["anims"]["giro"]["quadros"]

	func ativo() -> bool: return vivo and not bateu and fase in ["voo", "volta"] and _round_valendo()
	func pode_anular() -> bool: return vivo and fase == "voo" and not bateu
	func voador() -> bool: return fase == "voo"
	func ameaca() -> bool: return fase != "para" or t_fase > PARA * 0.4
	## na volta o golpe vem de trás de quem desviou
	func origem_x(alvo: Node2D) -> float:
		if fase == "volta": return alvo.position.x + dir * 20.0
		return super.origem_x(alvo)

	func _onde(k: float, volta: bool) -> Vector2:
		if not volta:
			var x := ate * sin(k * PI * 0.5); var alto := -70.0 - ordem * 34.0
			return Vector2(x0 + dir * x, lerpf(saida.y, alto, smoothstep(0.0, 0.42, k)) - 10.0 * sin(k * PI))
		var de := Vector2(x0 + dir * ate, -70.0 - ordem * 34.0); var fim := Vector2(dono.position.x - dir * 6.0, -84.0) if is_instance_valid(dono) else saida
		var kk := k * k * (1.4 - 0.4 * k); return Vector2(lerpf(de.x, fim.x, kk), lerpf(de.y, -34.0 - ordem * 14.0, smoothstep(0.0, 0.3, k)) + (fim.y + 34.0 + ordem * 14.0) * smoothstep(0.82, 1.0, k))

	func _physics_process(dt: float) -> void:
		if not vivo: return
		for q in papeis: q[2] += dt; q[1].y = minf(q[1].y + 160.0 * dt, 34.0); q[1].x *= 0.97; q[0] += q[1] * dt; q[3] += dt * 7.0
		papeis = papeis.filter(func(q): return q[2] < 0.9)
		if congelado > 0.0: congelado -= dt; return
		if not _round_valendo(): explodir(); return
		t_fase += dt; tempo = 0.0
		match fase:
			"voo":
				var k := minf(1.0, t_fase / IDA); position = _onde(k, false).round(); ang += dt * 13.0 * (1.0 - k * 0.7)
				if k >= 1.0: _muda("para"); _solta_papel(3)
			"para":            # fica no ar, vira e aponta para o dono: é o aviso
				position = (_onde(1.0, false) + Vector2(0, sin(t_fase * 26.0) * 1.4)).round(); ang = lerp_angle(ang, 0.0, minf(1.0, dt * 14.0))
				if _dono_golpeado(): explodir(); return
				if t_fase >= PARA: _muda("volta"); bateu = false; golpe["dano"] = float(esp["dano_volta"]); Som.esp(dono, "vigia_gavetas_volta", 0.0, 0.04, position.x)
			"volta":
				var k := t_fase / VOLTA; ang -= dt * 11.0
				if k >= 1.0: vivo = false; Som.esp(dono, "vigia_gavetas_fecha", 0.0, 0.04, position.x); FxEsp.tocar(get_parent(), "vigia_guarda", position, dir, 0.3, {"cor": c}, 9); queue_free(); return
				position = _onde(k, true).round()
		if fase != "para" and Engine.get_physics_frames() % 7 == 0: _solta_papel(1)
		queue_redraw()

	func _muda(f: String) -> void: fase = f; t_fase = 0.0
	func _solta_papel(n: int) -> void:
		for i in n: papeis.append([position + Vector2(randf_range(-6, 6), -8), Vector2(randf_range(-40, 40), randf_range(-60, -20)), 0.0, randf() * 6.0])

	func apos_acerto(_alvo: Node2D) -> void:
		bateu = true; _solta_papel(4); FxEsp.tocar(get_parent(), "vigia_lascas", position, dir, 0.3, {"cor": c})
	func explodir(com_fx := true) -> void:
		if not vivo: return
		vivo = false; queue_free()
		if com_fx and get_parent(): Som.esp(dono, "vigia_gavetas_quebra", 0.0, 0.04, position.x); FxEsp.tocar(get_parent(), "vigia_lascas", position, dir, 0.42, {"cor": c, "tudo": true})

	func _draw() -> void:
		for q in papeis: EspVigia.folha(self, q[0] - position, q[3], 0.7)
		if fase != "para":     # rastro: dois fios que se desfazem, na cor do vazio
			var s := -dir if fase == "volta" else dir
			for i in 5: FxEsp.lin(self, Vector2(-s * (12.0 + i * 7.0), -5.0 + (i % 2) * 9.0), Vector2(-s * (17.0 + i * 7.0), -5.0 + (i % 2) * 9.0), Color(c if i < 2 else c.darkened(0.4), 0.9 - i * 0.16), 2 if i < 2 else 1)
		elif int(t_fase * 24.0) % 2 == 0: FxEsp.anel_tracejado(self, Vector2.ZERO, 21.0, 19.0, 12, c, t_fase * 6.0)
		if poses.is_empty(): FxEsp.r(self, -10, -7, 20, 14, Color8(150, 90, 66)); return
		var qd: Dictionary = poses[posmod(int(round(ang / (PI / 4.0))), poses.size())]; var at: AtlasTexture = qd["tex"]
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1)); draw_texture_rect_region(at.atlas, Rect2(-Vector2(qd["origem"]), at.region.size), at.region); draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ as folhas que se fecham
class Pagina extends Projetil:
	const FECHA := 0.16
	const SOLTA := 0.62
	const N := 34
	var pegou := false
	var junta := 0.6
	var c: Color
	var q0 := 0.0

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspVigia.cor(dono_ as Lutador); fase = "junta"; junta = float(esp["junta"]); z_index = 14
	func ativo() -> bool: return vivo and fase == "fecha" and not pegou and _round_valendo()
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return fase == "fecha" or (fase == "junta" and t_fase > junta - 0.3)
	func origem_x(alvo: Node2D) -> float:
		var d := alvo.position.x - position.x
		return position.x if absf(d) > 5.0 else super.origem_x(alvo)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		t_fase += dt; q0 += dt; tempo = 0.0
		if fase == "junta" and (not _round_valendo() or _dono_golpeado()): fase = "solta"; t_fase = 0.0; pegou = true      # bateram nele antes: as folhas caem
		match fase:
			"junta":
				if t_fase >= junta:
					fase = "fecha"; t_fase = 0.0; Som.esp(dono, "vigia_apaga_fecha", 0.0, 0.03, position.x)
					var m = (dono as Lutador).main_ref
					if m: m.tremor = maxf(m.tremor, 0.14); m.tremor_forca = maxi(m.tremor_forca, 1)
			"fecha":
				if t_fase >= FECHA: fase = "solta"; t_fase = 0.0
			"solta":
				if t_fase >= SOLTA: vivo = false; queue_free(); return
		queue_redraw()
	func apos_acerto(alvo: Node2D) -> void:
		pegou = true
		var l := dono as Lutador; var m = l.main_ref
		if m == null or alvo.estado == "defendendo": return
		var lado := 0 if alvo == m.p1 else 1
		m.painel.apagar_vida(lado, float(esp["apaga"])); m.painel.esquecer(lado, 99, float(esp["apaga"]))
		Som.esp(l, "vigia_apaga_some", 0.0, 0.0, alvo.position.x); FxEsp.seguir(get_parent(), "vigia_branco", alvo, "spine_03", 0.5, {"cor": c})
	func explodir(_com_fx := true) -> void:
		if fase != "solta": fase = "solta"; t_fase = 0.0; pegou = true

	## cada folha nasce no chão, longe, e sobe em espiral até a coluna; fechada, a coluna é uma pilha apertada; depois tudo cai
	func _draw() -> void:
		var esc := c.darkened(0.55)
		if fase == "junta":
			var k := t_fase / junta; var rx := 34.0 - 12.0 * k
			for i in 14:           # a marca no chão: o anel que não fecha
				if i in [3, 4]: continue
				var a := TAU * i / 14.0 + q0 * 1.6; FxEsp.lin(self, Vector2(cos(a) * rx, sin(a) * rx * 0.2), Vector2(cos(a + 0.28) * rx, sin(a + 0.28) * rx * 0.2), c if int(k * 10.0) % 2 or k < 0.6 else EspVigia.COR[3], 2 if k > 0.5 else 1)
			for i in N:
				var h := FxEsp.h(i); var kk := clampf((k - h * 0.35) / 0.65, 0.0, 1.0)
				if kk <= 0.0: continue
				var lado := 1.0 if i % 2 else -1.0; var e := kk * kk * (3.0 - 2.0 * kk); var alto := -6.0 - 98.0 * FxEsp.h(i + 70); var r := lerpf(120.0 + 60.0 * h, 21.0, e); var a := lado * (1.0 - e) * 1.9
				var p := Vector2(lado * r * cos(a) , lerpf(-3.0, alto, sqrt(e)) + sin(a * lado * 2.0 + i) * 9.0 * (1.0 - e)); EspVigia.folha(self, p.round(), q0 * (6.0 + 5.0 * h) + i, 0.75 if i % 3 else 1.0)
		elif fase == "fecha":
			var k := t_fase / FECHA; var w := lerpf(20.0, 12.0, k)
			for y in range(0, 104, 4): var d := roundf(sin(y * 0.7 + 1.0) * 3.0); FxEsp.r(self, -w + d - 1.0, -y - 5.0, w * 2.0 + 2.0, 5.0, EspVigia.PAPEL[0]); FxEsp.r(self, -w + d, -y - 4.0, w * 2.0, 3.0, EspVigia.PAPEL[3] if (y / 4) % 3 else EspVigia.PAPEL[2])
			for i in 8: var y := -8.0 - i * 13.0; FxEsp.lin(self, Vector2(-w - 6.0 - 8.0 * k, y), Vector2(-w - 14.0 - 12.0 * k, y - 2.0), c, 1); FxEsp.lin(self, Vector2(w + 6.0 + 8.0 * k, y), Vector2(w + 14.0 + 12.0 * k, y - 2.0), c, 1)
		else:
			var k := t_fase / SOLTA
			for i in 26:
				var h := FxEsp.h(i + 3); var vx := (FxEsp.h(i + 31) - 0.5) * 190.0; var p := Vector2(vx * (1.0 - pow(1.0 - k, 2.0)) * 0.6, -8.0 - 92.0 * h - 26.0 * sin(minf(1.0, k * 2.0) * PI * 0.5) + 118.0 * k * k)
				if p.y > -2.0 or (k > 0.7 and (i + int(t_fase * 30.0)) % 2 == 0): continue
				EspVigia.folha(self, p.round(), q0 * (5.0 + 4.0 * h) + i, 0.75 if i % 3 else 1.0)
			if k < 0.4: FxEsp.anel_tracejado(self, Vector2(0, 0), 24.0 + 40.0 * k, 5.0 + 8.0 * k, 16, esc if k > 0.2 else c, 0.3)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 100.0
	l.ef["fase"] = "abre"; l.ef["n"] = 0
	if l.esp["tipo"] == "vigia_apaga":
		if l.ia: l.forca_esp = "fraco" if d < 80.0 else "forte"
		Especiais._anim(l, "vigia_apaga", 1.05); return
	if l.ia: l.forca_esp = "fraco" if d < 130.0 else "forte"
	Especiais._anim(l, "special", vel * 1.15)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.main_ref == null: return 1 if Especiais._anim_acabou(l) else 0
	if l.esp["tipo"] == "vigia_apaga":
		if ef["fase"] == "abre" and q >= 3.0:
			ef["fase"] = "foi"; l.lancado = true; var x := l.position.x + l.olhando * float(l.esp["perto"])
			if l.forca_esp != "fraco" and l.oponente: x = l.oponente.position.x
			var e: Dictionary = l.esp.duplicate(); e["classe"] = Pagina; l.main_ref.criar_objeto(l, e, Vector2(clampf(x, -l.limite_x, l.limite_x), 0.0))
	elif int(ef["n"]) < (1 if l.forca_esp == "fraco" else 2) and q >= 6.0 + int(ef["n"]) * 2.0:
		var e: Dictionary = l.esp.duplicate(); e["classe"] = Gaveta; e["ordem"] = ef["n"]; ef["n"] = int(ef["n"]) + 1; l.lancado = true
		var p := l.position + Vector2(-l.olhando * (44.0 + 6.0 * int(e["ordem"])), -132.0 - 26.0 * int(e["ordem"])); l.main_ref.criar_objeto(l, e, p); FxEsp.tocar(Especiais._pai(l), "vigia_guarda", p, l.olhando, 0.34, {"cor": cor(l)}, -1)
	return 1 if Especiais._anim_acabou(l) else 0

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(_l: Lutador) -> void: pass

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2])
	match nome:
		"vigia_guarda":     # a gaveta sai do nada ou volta para ele: um vão retangular que abre e fecha
			var w := roundf(17.0 * sin(PI * minf(1.0, k * 1.15 + 0.1))); var h := roundf(12.0 * sin(PI * minf(1.0, k * 1.15 + 0.1)))
			if w < 2.0: return
			FxEsp.r(ci, -w - 1.0, -h - 1.0, w * 2.0 + 2.0, h * 2.0 + 2.0, c); FxEsp.r(ci, -w, -h, w * 2.0, h * 2.0, COR[0])
			for i in 5: FxEsp.r(ci, (FxEsp.h(i) - 0.5) * w * 1.6, (FxEsp.h(i + 9) - 0.5) * h * 1.6, 1.0, 1.0, COR[3])
		"vigia_lascas":     # lascas de madeira e folhas
			for i in (14 if p.get("tudo", false) else 7):
				var d := Vector2.from_angle(TAU * FxEsp.h(i) - PI * 0.5); var v := 40.0 + 80.0 * FxEsp.h(i + 20); var o := d * v * t + Vector2(0, 210.0 * t * t)
				if k > 0.7 and i % 2: continue
				if i % 3 == 0: folha(ci, o.round(), t * 14.0 + i, 0.7)
				else: FxEsp.lin(ci, o, o + d.rotated(t * 9.0) * 6.0, Color8(196, 134, 90) if i % 2 else Color8(104, 56, 50), 2)
			if k < 0.3: FxEsp.brilho(ci, Vector2.ZERO, int(11.0 * (1.0 - k * 2.0)), c, COR[3])
		"vigia_branco":     # quem foi apagado: letras saem dele e somem
			for i in 9:
				var kk := clampf(k * 1.3 - FxEsp.h(i) * 0.3, 0.0, 1.0)
				if kk <= 0.0 or kk >= 1.0: continue
				FxEsp.runa(ci, (FxEsp.h(i + 5) - 0.5) * 40.0, 24.0 - 60.0 * FxEsp.h(i + 11) - 30.0 * kk, i, PAPEL[3] if kk < 0.6 else c)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado == "nocaute": return 0.0
	if e.get("tipo", "") == "vigia_apaga":
		if reage != "" or is_instance_valid(eu.armadilha): return 0.0
		if op.estado in ["caido", "queda"]: return 0.45 if dist > 60.0 else 0.2      # as folhas se fecham quando ele levanta
		return 0.24 if dist > 90.0 else 0.05
	if is_instance_valid(eu.projetil) or op.estado in ["caido", "queda", "levantando", "rolando"]: return 0.0
	if reage == "projetil": return 0.3
	return 0.0 if reage != "" else (0.42 if dist > 105.0 else 0.05)
