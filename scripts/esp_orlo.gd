extends RefCounted
class_name EspOrlo
## ORLO, o bruxo de barro. A bruxaria dele é guardar. O que entra num pote dele sai um dia, e não é ele quem escolhe o dia.
##   Pote Fechado (orlo_pote): ↓ ↘ → + soco. Um pote por cima, em arco. Fraco cai perto, forte longe. Se quebra no rival, os cacos se
##     remontam em volta dele, com ele dentro, e o potão estoura. Defendido, os cacos só batem e caem.
##   Jarro Guardador (orlo_jarro): ↓ ↙ ← + soco. Bate as mãos no chão e puxa um jarro para cima (fraco: perto; forte: adiante). O jarro
##     engole o próximo golpe ou projétil do rival e fica cheio. De novo: solta, com a força do que guardou. Cheio, ele não espera para sempre.

const TINTA := Color8(26, 12, 22)
## [escuro, médio, claro, brilho] do barro, da pintura, do traço e do esmalte. Uma paleta por roupa
const PAL := {
	"normal": [[Color8(92, 34, 34), Color8(146, 60, 44), Color8(194, 92, 58), Color8(232, 138, 88)], [Color8(140, 104, 94), Color8(226, 198, 154), Color8(250, 232, 192)], Color8(44, 28, 40), [Color8(12, 44, 56), Color8(22, 82, 88), Color8(48, 132, 122), Color8(150, 214, 186)]],
	"chaleira": [[Color8(22, 22, 34), Color8(40, 42, 58), Color8(66, 72, 92), Color8(118, 130, 150)], [Color8(96, 48, 30), Color8(176, 98, 48), Color8(236, 164, 86)], Color8(20, 16, 26), [Color8(70, 30, 26), Color8(130, 60, 36), Color8(196, 104, 52), Color8(248, 178, 96)]],
	"queda": [[Color8(62, 52, 66), Color8(108, 94, 104), Color8(156, 142, 146), Color8(208, 198, 192)], [Color8(92, 34, 34), Color8(168, 78, 56), Color8(220, 128, 88)], Color8(44, 28, 40), [Color8(24, 40, 70), Color8(44, 74, 116), Color8(84, 128, 168), Color8(166, 212, 232)]],
}
## largura do jarro em cada altura (0 = chão, 1 = boca)
const PERFIL := [[0.0, 0.44], [0.10, 0.62], [0.34, 0.95], [0.48, 1.0], [0.64, 0.90], [0.78, 0.62], [0.86, 0.54], [0.93, 0.62], [1.0, 0.76]]

static func cor(l: Lutador) -> Color: return Skins.cor(l, Color(0.74, 1.0, 0.34))
## a chaleira é de ferro: o que cai, prende e estoura soa como ferro
static func som(l: Lutador, nome: String, v: float, x: float) -> void: Som.esp(l, nome + ("_ferro" if Skins.id_de(l.jogador, l.personagem) == "chaleira" else ""), v, 0.03, x)
static func pal(l: Lutador) -> Array: return PAL.get(Skins.id_de(l.jogador, l.personagem), PAL["normal"])
static func jarro(l: Lutador) -> Jarro:
	return l.armadilha as Jarro if is_instance_valid(l.armadilha) and l.armadilha is Jarro and l.armadilha.vivo and l.armadilha.fase in ["sobe", "fica"] else null

static func largura(v: float) -> float:
	for i in range(1, PERFIL.size()):
		if v <= PERFIL[i][0]: return lerpf(PERFIL[i - 1][1], PERFIL[i][1], (v - PERFIL[i - 1][0]) / (PERFIL[i][0] - PERFIL[i - 1][0]))
	return PERFIL[-1][1]

# ================================================================ o jarro, desenhado de verdade: fileiras de pixel em cacos
## w, h = tamanho. o: "monta" 0..1 os cacos chegam de fora; "abre" 0..1 voam para longe; "ergue" 0..1 cresce do chão;
## "luz" 0..1 rachaduras acesas; "giro" anda com a pintura (roda de oleiro); "olhos" desenha a cara
static func vaso(ci: CanvasItem, p: Array, c: Color, w: float, h: float, o: Dictionary) -> void:
	var monta := float(o.get("monta", 1.0)); var abre := float(o.get("abre", 0.0)); var luz := float(o.get("luz", 0.0)); var giro := float(o.get("giro", 0.0)); var alto := h * float(o.get("ergue", 1.0))
	var barro: Array = p[0]; var creme: Array = p[1]; var esm: Array = p[3]; var n := int(alto / 2.0); var solto := monta < 1.0 or abre > 0.0
	for j in n:
		var y := -2.0 * (j + 1); var v := (j + 0.5) / n; var m := w * 0.5 * largura(v)
		for z in 6:      # seis colunas de caco por fileira
			var x0 := -1.0 + z / 3.0; var x1 := x0 + 1.0 / 3.0; var des := Vector2.ZERO
			if solto:
				var linha := int((j + (2 if z % 2 else 0)) / 5.0); var id := linha * 7 + z * 3; var d := Vector2((x0 + x1) * 0.5 * 1.3, float(linha) * 5.0 / n - 0.55).normalized()      # o caco inteiro anda junto
				if monta < 1.0:
					var u := clampf(monta * 1.7 - FxEsp.h(id) * 0.7, 0.0, 1.0)
					if u <= 0.02: continue
					des = Vector2(d.x, -d.y + 0.35 * FxEsp.h(id + 3)) * (1.0 - u * u * (3.0 - 2.0 * u)) * (34.0 + 40.0 * FxEsp.h(id + 9))
				if abre > 0.0:
					if abre > 0.55 + 0.45 * FxEsp.h(id + 5): continue
					des += Vector2(d.x * (46.0 + 50.0 * FxEsp.h(id)), -(d.y + 0.5) * (40.0 + 40.0 * FxEsp.h(id + 1)) + 90.0 * abre) * abre
			var a := roundf(x0 * m + des.x); var b := roundf(x1 * m + des.x)
			if b <= a: b = a + 1.0
			var tom := 1 if z == 0 else (2 if z < 2 else (3 if z == 2 and v > 0.3 else (2 if z < 4 else (1 if z == 4 else 0)))); var cr: Color = barro[tom]
			var lado := (x0 + x1) * 0.5; var pint := int(floorf((asin(clampf(lado, -1.0, 1.0)) / PI + 0.5 + giro) * 6.0))
			if v > 0.90 or v > 0.76 + 0.07 * sin(float(pint) * 2.1): cr = esm[mini(tom, 3)]
			elif v > 0.56 and v < 0.70: cr = p[2] if v < 0.58 + 0.04 * posmod(pint, 3) else creme[clampi(tom - 1, 0, 2)]
			elif v > 0.16 and v < 0.20: cr = creme[clampi(tom - 1, 0, 2)]
			FxEsp.r(ci, a, y + roundf(des.y), b - a, 2.0, cr)
			if z == 0: FxEsp.r(ci, a - 1.0, y + roundf(des.y), 1.0, 2.0, TINTA)
			if z == 5: FxEsp.r(ci, b, y + roundf(des.y), 1.0, 2.0, TINTA)
	if solto and monta < 0.75 or abre > 0.05 or alto < h * 0.6: return
	if luz > 0.0:      # rachaduras: a luz de dentro aparece por elas
		for k in 5:
			var q := Vector2((FxEsp.h(k * 5 + 1) - 0.5) * w * 0.66, -h * (0.15 + 0.62 * FxEsp.h(k * 5 + 2)))
			if float(k) / 5.0 > luz: break
			for s in 5:
				var e := q + Vector2((FxEsp.h(k * 11 + s) - 0.5) * 15.0, -3.0 - 6.0 * FxEsp.h(k * 7 + s) if k % 2 else 3.0 + 6.0 * FxEsp.h(k * 7 + s))
				if absf(e.x) < w * 0.46 * largura(clampf(-e.y / h, 0.0, 1.0)): FxEsp.lin(ci, q, e, TINTA, 2); FxEsp.lin(ci, q, e, c.lightened(0.45) if luz > 0.6 else c, 1)
				q = e
	if o.get("olhos", false):
		var r := roundf(w * 0.10); var ey := -roundf(h * 0.44)
		for s in [-1.0, 1.0]:
			var ex: float = roundf(s * w * 0.20) + float(o.get("vira", 0.0)); FxEsp.poli(ci, _oct(Vector2(ex, ey), r + 2.0), barro[3]); FxEsp.poli(ci, _oct(Vector2(ex, ey), r), TINTA)
			if luz > 0.0: FxEsp.poli(ci, _oct(Vector2(ex, ey), maxf(1.5, r * (0.35 + 0.5 * luz))), c.lightened(0.25))
			else: FxEsp.r(ci, ex - r + 1.0, ey, r * 2.0 - 2.0, 1.0, barro[2])      # vazio, ele dorme
static func _oct(c: Vector2, r: float) -> PackedVector2Array:
	var p := PackedVector2Array()
	for i in 8: p.append(c + Vector2.from_angle(PI / 8.0 + i * PI / 4.0) * r)
	return p
static func tampa(ci: CanvasItem, p: Array, w: float, y: float, ang: float, x := 0.0) -> void:
	ci.draw_set_transform(Vector2(x, y).round(), ang, Vector2.ONE); var m := roundf(w * 0.40)
	FxEsp.r(ci, -m - 1.0, -3.0, m * 2.0 + 2.0, 4.0, TINTA); FxEsp.r(ci, -m, -2.0, m * 2.0, 2.0, p[0][2]); FxEsp.r(ci, -m * 0.7 - 1.0, -6.0, m * 1.4 + 2.0, 3.0, TINTA); FxEsp.r(ci, -m * 0.7, -5.0, m * 1.4, 3.0, p[3][2]); FxEsp.r(ci, -m * 0.6, -5.0, m * 0.7, 1.0, p[3][3]); FxEsp.r(ci, -3.0, -10.0, 6.0, 4.0, TINTA); FxEsp.r(ci, -2.0, -9.0, 4.0, 4.0, p[3][2])
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

# ================================================================ o pote que voa, quebra e se remonta
class Pote extends Projetil:
	var c: Color
	var p: Array
	var preso: Lutador = null
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		var l := dono_ as Lutador; var e := esp_.duplicate(); e["vel"] = e["vel_fraco" if e.get("_forca", "forte") == "fraco" else "vel_forte"]; e["tipo"] = "arco"
		super.iniciar(dono_, e, dir_); golpe["som"] = "orlo_pote"; c = EspOrlo.cor(l); p = EspOrlo.pal(l); z_index = 22
	func voador() -> bool: return fase == "voo"
	func ameaca() -> bool: return fase == "voo"
	func _estourar() -> void:
		super._estourar(); EspOrlo.som(dono, "orlo_pote_quebra", 0.0, position.x); FxEsp.tocar(get_parent(), "orlo_cacos", position, dir, 0.42, {"p": p, "c": c})
	func explodir(_fx := true) -> void:
		if not vivo: return
		if fase in ["monta", "treme"]: _abre(false); return
		if fase == "abre": return
		vivo = false; EspOrlo.som(dono, "orlo_pote_quebra", 0.0, position.x); FxEsp.tocar(get_parent(), "orlo_cacos", position, dir, 0.42, {"p": p, "c": c}); queue_free()
	func apos_acerto(alvo: Node2D) -> void:
		congelado = 0.0
		if alvo.estado != "preso" or alvo.preso_tipo != "pote": explodir(); return
		preso = alvo; fase = "monta"; t_fase = 0.0; position = Vector2(alvo.position.x, 0.0); EspOrlo.som(dono, "orlo_pote_monta", 0.0, position.x)
	func _abre(bate: bool) -> void:
		fase = "abre"; t_fase = 0.0; EspOrlo.som(dono, "orlo_pote_estoura", 0.0, position.x)
		if bate and is_instance_valid(preso):
			var g := golpe.duplicate(); g.erase("prende"); g.erase("prende_pose"); g["dano"] = float(esp["dano_estouro"]); g["lanca"] = true; g["hitstop"] = 0.14
			preso.receber(dono, g, preso.posicao_osso("spine_03"), preso.position.x - dir * 10.0)
			if dono.main_ref: dono.main_ref.tremor = maxf(dono.main_ref.tremor, 0.16); dono.main_ref.tremor_forca = maxi(dono.main_ref.tremor_forca, 2)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if fase in ["voo", "estouro"]: super._physics_process(dt); queue_redraw(); return
		t_fase += dt; queue_redraw()
		if fase == "abre":
			if t_fase > 0.42: vivo = false; queue_free()
			return
		var dentro: bool = is_instance_valid(preso) and preso.estado == "preso" and preso.preso_por == dono
		if not dentro or not _round_valendo(): _abre(false); return      # alguém bateu no potão antes da hora, ou o round acabou
		preso.position.y = minf(0.0, preso.position.y + 420.0 * dt); position.x = preso.position.x
		if fase == "monta" and t_fase >= 0.26: fase = "treme"; t_fase = 0.0
		elif fase == "treme" and t_fase >= 0.40: _abre(true)
	func _draw() -> void:
		match fase:
			"voo":
				draw_set_transform(Vector2.ZERO, floorf(tempo * 14.0) * PI / 4.0 * dir, Vector2.ONE)
				for q in [[-6, -7, 12, 14, EspOrlo.TINTA], [-8, -4, 16, 9, EspOrlo.TINTA], [-5, -6, 10, 12, p[0][1]], [-7, -3, 14, 7, p[0][1]], [-6, -3, 6, 5, p[0][2]], [-7, 0, 14, 2, p[1][1]], [-5, -8, 10, 3, p[3][2]], [-4, -8, 4, 1, p[3][3]]]: FxEsp.r(self, q[0], q[1], q[2], q[3], q[4])
				draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE); var tr := Vector2(-v.x, -v.y).normalized()
				for i in 5: var d := tr * (10.0 + i * 6.0); FxEsp.r(self, d.x, d.y + (FxEsp.h(i + int(tempo * 20.0)) - 0.5) * 6.0, 2.0 if i < 2 else 1.0, 2.0 if i < 2 else 1.0, c.lightened(0.4) if i < 2 else c)
			"monta": EspOrlo.vaso(self, p, c, 72.0, 104.0, {"monta": t_fase / 0.26, "olhos": true})
			"treme":
				var k := t_fase / 0.40; draw_set_transform(Vector2(roundf(sin(t_fase * 70.0) * (1.0 + 2.0 * k)), 0.0), sin(t_fase * 38.0) * 0.035, Vector2.ONE)
				EspOrlo.vaso(self, p, c, 72.0, 104.0, {"luz": 0.15 + k, "olhos": true}); EspOrlo.tampa(self, p, 72.0, -104.0 - absf(sin(t_fase * 30.0)) * 5.0 * k, sin(t_fase * 26.0) * 0.12 * k)
			"abre":
				var k := t_fase / 0.42
				if k < 0.3: FxEsp.brilho(self, Vector2(0, -52), int(38.0 * (1.0 - k * 2.0)), c, c.lightened(0.7))
				EspOrlo.vaso(self, p, c, 72.0, 104.0, {"abre": maxf(k, 0.001)}); EspOrlo.tampa(self, p, 72.0, -104.0 - 90.0 * k + 80.0 * k * k, k * 5.0, dir * 24.0 * k)

# ================================================================ o jarro que nasce do chão, engole um golpe e devolve
class Jarro extends Projetil:
	const L := 48.0
	const A := 62.0
	var c: Color
	var p: Array
	var guardado := 0.0          # dano do que ele engoliu
	var cheio := false
	var bateu := false
	var giro := 0.0
	var pula := 0.0              # a tampa salta quando algo entra
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); var l := dono_ as Lutador; golpe["som"] = "orlo_jarro"; c = EspOrlo.cor(l); p = EspOrlo.pal(l); z_index = 3; fase = "sobe"; caixa = Rect2(-L * 0.5, -A, L, A)
		position = Vector2(roundf(clampf(position.x, -l.limite_x, l.limite_x)), 0.0)
	func voador() -> bool: return false
	func pode_anular() -> bool: return false
	func ameaca() -> bool: return fase in ["sobe", "solta"]
	func e_barreira() -> bool: return fase == "fica" and not cheio
	func origem_x(_alvo: Node2D) -> float: return dono.position.x      # quem defende olha para o bruxo, não para o jarro
	func ativo() -> bool: return vivo and not bateu and _round_valendo() and ((fase == "sobe" and t_fase < 0.16) or (fase == "solta" and t_fase > 0.03 and t_fase < 0.15))
	func apos_acerto(_alvo: Node2D) -> void: bateu = true
	func explodir(_fx := true) -> void:
		if fase != "some" and fase != "solta": fase = "some"; t_fase = 0.0
	func absorver(pr: Projetil) -> void: engole(float(pr.golpe.get("dano", 60.0)), pr.position); pr.vivo = false; pr.queue_free()
	func engole(dano: float, de: Vector2) -> void:
		cheio = true; guardado = dano; t_fase = 0.0; pula = 1.0; EspOrlo.som(dono, "orlo_jarro_engole", 0.0, position.x); FxEsp.tocar(get_parent(), "orlo_engole", position + Vector2(0, -A), 1, 0.34, {"c": c, "de": de - position - Vector2(0, -A)})
		dono.aviso_luta.emit(dono, "GUARDADO")
	## golpe de corpo que ia chegar no bruxo com o jarro no meio do caminho: o jarro fica com ele
	func protege(l: Lutador, at: Lutador, g: Dictionary) -> bool:
		if fase != "fica" or cheio or at == null or g.get("altura", "") == "agarrao": return false
		var lado := signf(at.position.x - l.position.x)
		if (position.x - l.position.x) * lado < -6.0 or absf(position.x - l.position.x) > 62.0 or (position.x - at.position.x) * lado > 14.0: return false
		_pega(at, g); return true
	func _pega(at: Lutador, g: Dictionary) -> void:
		at.ja_acertou = true; at.congelado = maxf(at.congelado, 0.14); at._tremor = 1.0; engole(float(g.get("dano", 50.0)), at.position + Vector2(0, -56))
	func solta() -> void:
		fase = "solta"; t_fase = 0.0; bateu = false; dir = 1 if dono.oponente and dono.oponente.position.x >= position.x else -1; var r := 58.0 if cheio else 40.0
		caixa = Rect2(-r, -A - 14.0, r * 2.0, A + 14.0); golpe["dano"] = float(esp["dano_solta"]) + minf(guardado * 0.8, float(esp["guarda_ate"])); golpe["lanca"] = cheio; EspOrlo.som(dono, "orlo_jarro_devolve", 0.0 if cheio else -4.0, position.x)
		if dono.main_ref: dono.main_ref.tremor = maxf(dono.main_ref.tremor, 0.18 if cheio else 0.08); dono.main_ref.tremor_forca = maxi(dono.main_ref.tremor_forca, 2 if cheio else 1)
	func _physics_process(dt: float) -> void:
		if not vivo: return
		t_fase += dt; giro += dt * (1.6 if fase == "sobe" else (0.5 if cheio else 0.12)); pula = maxf(0.0, pula - dt * 2.6)
		match fase:
			"sobe":
				if t_fase >= 0.30: fase = "fica"; t_fase = 0.0
			"fica":
				var r: Lutador = dono.oponente
				if not _round_valendo(): explodir()
				elif cheio:
					if t_fase >= float(esp["aguenta"]): solta()      # o que entrou tem de sair, com ou sem ele querer
				elif t_fase >= float(esp["fica"]): explodir(); EspOrlo.som(dono, "orlo_jarro_some", 0.0, position.x)
				elif r and r.estado in ["golpe", "pulo"] and not r.golpe.is_empty() and not r.ja_acertou and r.golpe.has("ativo") and r.boneco.t >= float(r.golpe["ativo"][0]) and r.boneco.t <= float(r.golpe["ativo"][1]):
					for o: String in r.golpe.get("ossos", []):
						if retangulo().grow(-4.0).has_point(r.posicao_osso(o)): _pega(r, r.golpe); break
			"solta":
				if t_fase > 0.46: vivo = false; queue_free(); return
			"some":
				if t_fase > 0.26: vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		match fase:
			"sobe":
				var k := clampf(t_fase / 0.24, 0.0, 1.0); _roda(L * 0.62 * sqrt(k)); EspOrlo.vaso(self, p, c, L * (1.25 - 0.25 * k), A, {"ergue": k * (2.0 - k), "giro": giro})
				for i in 8: var s := -1.0 if i % 2 else 1.0; FxEsp.r(self, s * (L * 0.4 + 26.0 * k * FxEsp.h(i)), -4.0 - 26.0 * k * (1.0 - k) * (1.0 + FxEsp.h(i + 4)), 3.0, 2.0, p[0][1 + i % 2])
			"fica":
				var resta := float(esp["fica"]) - t_fase
				if not cheio and resta < 1.0 and int(t_fase * 14.0) % 2 == 0: return
				var f := clampf(t_fase / float(esp["aguenta"]), 0.0, 1.0) if cheio else 0.0; _roda(L * 0.62)
				if cheio: draw_set_transform(Vector2(roundf(sin(t_fase * 46.0) * (0.5 + 1.6 * f)), 0.0), 0.0, Vector2.ONE)
				EspOrlo.vaso(self, p, c, L, A, {"giro": giro, "luz": 0.4 + 0.6 * f if cheio else 0.0, "olhos": true, "vira": dir * 2.0})
				if cheio: for i in 6: var u := fmod(t_fase * 1.6 + FxEsp.h(i), 1.0); FxEsp.r(self, (FxEsp.h(i + 3) - 0.5) * L * 0.6, -A - 4.0 - 20.0 * u, 2.0 if u < 0.5 else 1.0, 2.0 if u < 0.5 else 1.0, c.lightened(0.4) if u < 0.4 else c)
				EspOrlo.tampa(self, p, L, -A - 18.0 * sin(PI * pula) - (absf(sin(t_fase * 24.0)) * (1.0 + 3.0 * f) if cheio else 0.0), sin(t_fase * 21.0) * 0.14 * f + pula * 0.5)
			"solta":
				var k := t_fase / 0.46; var g := 1.0 if cheio else 0.65
				if cheio:      # o que estava guardado sai girando, em espiral, para cima e para os lados
					for s in 2:
						for i in 34:
							var u := i / 34.0; var a := u * 5.2 + s * PI + t_fase * 9.0; var r := (12.0 + 60.0 * u) * minf(1.0, k * 2.6); var gros := maxf(1.0, roundf(6.0 * sin(PI * u) * (1.0 - k)))
							if u < k * 1.2 - 0.3: continue
							var o := Vector2(cos(a) * r, -34.0 + sin(a) * r * 0.62); FxEsp.r(self, o.x - gros, o.y - gros * 0.5, gros * 2.0, gros, c.lightened(0.55) if u < 0.45 else c)
				if k < 0.3: FxEsp.brilho(self, Vector2(0, -34), int(34.0 * g * (1.0 - k * 2.0)), c, c.lightened(0.7))
				EspOrlo.vaso(self, p, c, L, A, {"abre": maxf(k, 0.001)}); EspOrlo.tampa(self, p, L, -A - 110.0 * g * k + 90.0 * k * k, k * 6.0, dir * 20.0 * k)
			"some": var k := t_fase / 0.26; EspOrlo.vaso(self, p, c, L * (1.0 + 0.3 * k), A, {"ergue": 1.0 - k})      # volta a ser chão
	## a roda de oleiro no chão, sob o jarro
	func _roda(r: float) -> void:
		if r < 3.0: return
		for y in range(-5, 6): var w := roundf(r * sqrt(maxf(0.0, 1.0 - y * y / 30.0))); FxEsp.r(self, -w, y, w * 2.0, 1.0, EspOrlo.TINTA if absi(y) > 4 else p[0][0])
		FxEsp.anel(self, Vector2.ZERO, r - 3.0, 3.0, 18, p[0][1], giro * 5.0)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 120.0
	if l.esp["tipo"] == "orlo_pote":
		if l.ia: l.forca_esp = "fraco" if d < 118.0 else "forte"
		l.ef["fase"] = "joga"; Especiais._anim(l, "special", vel); return
	var j := jarro(l)
	if j != null: l.ef["fase"] = "chama"; l.ef["jarro"] = j; Especiais._anim(l, "orlo_roda", 1.5); return
	if l.ia: l.forca_esp = "fraco" if d < 96.0 else "forte"
	l.ef["fase"] = "ergue"; Especiais._anim(l, "orlo_roda", 1.25)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	var q: float = l.boneco.t * l.boneco.fps
	match l.ef["fase"]:
		"joga":
			if q >= 6.0 and not l.lancado:
				l.lancado = true
				if l.main_ref: var e: Dictionary = l.esp.duplicate(); e["classe"] = Pote; l.main_ref.criar_objeto(l, e, l.posicao_osso("hand_r") + Vector2(l.olhando * 6.0, -4.0))
		"ergue":
			if q >= 4.0 and not l.lancado:
				l.lancado = true; _poeira(l)
				if l.main_ref: var e: Dictionary = l.esp.duplicate(); e["classe"] = Jarro; l.main_ref.criar_objeto(l, e, Vector2(l.position.x + l.olhando * float(l.esp["perto" if l.forca_esp == "fraco" else "longe"]), 0.0))
				l.espera_uso[l.esp_i] = 0.5      # soltar fica livre logo; a espera de verdade vem depois
		"chama":
			if q >= 4.0 and not l.lancado:
				l.lancado = true; _poeira(l); l.espera_uso[l.esp_i] = float(l.esp["espera_volta"])
				if is_instance_valid(l.ef["jarro"]) and l.ef["jarro"].fase == "fica": l.ef["jarro"].solta()
			if q >= 9.0: return 1
	return 1 if Especiais._anim_acabou(l) else 0

static func _poeira(l: Lutador) -> void:
	Som.esp(l, "orlo_jarro_chao", 0.0, 0.03, l.position.x); Especiais._fx(l, "orlo_palmas", Vector2(l.position.x + l.olhando * 32.0, 0.0), 0.3, {"c": cor(l), "p": pal(l)})

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0

static func limpar(l: Lutador) -> void: l.boneco.t_max = -1.0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, _t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("c", Color(0.74, 1.0, 0.34)); var pl: Array = p.get("p", PAL["normal"])
	match nome:
		"orlo_cacos":      # o pote quebrou no chão ou na defesa
			for i in 14:
				var a := -PI * (0.08 + 0.84 * FxEsp.h(i)); var o := Vector2(cos(a) * 44.0 * k, sin(a) * 52.0 * k + 70.0 * k * k); var s := 5.0 if i % 3 == 0 else 3.0
				if k > 0.6 + 0.4 * FxEsp.h(i + 2): continue
				FxEsp.r(ci, o.x - 1.0, o.y - 1.0, s + 2.0, s + 1.0, TINTA); FxEsp.r(ci, o.x, o.y, s, s - 1.0, [pl[0][2], pl[1][1], pl[3][2], pl[0][1]][i % 4])
			if k < 0.3: FxEsp.brilho(ci, Vector2(0, -6), int(12.0 * (1.0 - k * 2.0)), c, c.lightened(0.6))
		"orlo_engole":     # o golpe vira um fio de luz que entra pela boca do jarro
			var de: Vector2 = p.get("de", Vector2(30, 0))
			for i in 16:
				var u := clampf(k * 1.7 - i * 0.045, 0.0, 1.0)
				if u <= 0.0 or u >= 1.0: continue
				var a := (1.0 - u) * 5.0; var o := de.lerp(Vector2.ZERO, u) + Vector2(cos(a), sin(a) * 0.6) * 16.0 * (1.0 - u); var s := 4.0 if i < 5 else 2.0; FxEsp.r(ci, o.x - s * 0.5, o.y - s * 0.5, s, s, c.lightened(0.5) if i < 5 else c)
		"orlo_palmas":
			FxEsp.anel(ci, Vector2(0, -1), 12.0 + 34.0 * sqrt(k), 3.0 + 6.0 * sqrt(k), 26, c.lightened(0.4) if k < 0.4 else pl[0][2])
			for i in 9: var d := (FxEsp.h(i) - 0.5) * 2.0; FxEsp.r(ci, d * (14.0 + 34.0 * k), -3.0 - 60.0 * k * (1.0 - k) * FxEsp.h(i + 6), 3.0 if k < 0.5 else 2.0, 2.0, pl[0][1 + i % 2])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	var caido: bool = op.estado in ["caido", "levantando", "rolando", "queda", "nocaute"]
	if e.get("tipo", "") == "orlo_jarro":
		var j := jarro(eu)
		if j == null: return 0.42 if reage.begins_with("projetil") and dist > 90.0 else (0.0 if reage != "" else (0.30 if caido and dist < 130.0 else (0.16 if dist > 70.0 and dist < 170.0 else 0.0)))
		return 0.0 if caido or j.fase != "fica" else ((0.7 if j.cheio else 0.12) if absf(op.position.x - j.position.x) < (56.0 if j.cheio else 38.0) else 0.0)
	if reage != "" or caido or op.estado == "defendendo": return 0.0
	return 0.30 if dist > 74.0 and dist < 190.0 else 0.0
