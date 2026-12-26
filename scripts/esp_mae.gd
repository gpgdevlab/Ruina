extends RefCounted
class_name EspMae
## A MÃE DAS MIL FACES (chefe): a árvore de Selvara que guarda o rosto de quem passou por ela.
##   Faces: três folhas com o mesmo corpo, cada uma com uma máscara no rosto (a que falta na mão da raiz) e os movimentos de um estilo:
##     lisa = karatê, vermelha = capoeira, verde de um olho = muay thai. A luta inteira muda junto: sequências, tempos e jeito da CPU.
##   Troca de Rosto (mae_troca): ↓ ↘ → + soco. Fecha feito flor e abre com outra máscara, já com um golpe dela. Fraco: a próxima; forte: a outra.
##   Mil Raízes (mae_raizes): ↓ ↙ ← + soco. Crava os braços no chão; eles brotam embaixo do rival, com aviso.

const TERRA := [Color8(30, 24, 32), Color8(62, 50, 50), Color8(104, 86, 70), Color8(148, 128, 98)]
const FOLHA := [Color8(20, 48, 44), Color8(42, 92, 62), Color8(92, 144, 76), Color8(170, 204, 108)]
const SEIVA := Color8(255, 214, 110)
const BROTO := "res://assets/mae/pixel/extra/broto.json"      # remodelagem/mae_broto.py: um broto por máscara

static func cor(l: Lutador) -> Color: return Skins.cor(l, SEIVA)

# ================================================================ as máscaras
class Faces extends Node:
	var l: Lutador
	var qual := 0
	var folhas: Array = []

	func _ready() -> void:
		var base: Dictionary = l.boneco.folha; var pasta: String = String(l.dados["sprites"]).get_base_dir()
		for f in l.dados["faces"]:
			if f["folha"] == "": folhas.append(base); continue
			var c := "%s/skins/%s/mae_bicho.json" % [pasta, f["folha"]]; var n := {"ppm": base["ppm"], "fps": base["fps"], "anims": base["anims"].duplicate()}
			if ResourceLoader.exists(c) or FileAccess.file_exists(c): n["anims"].merge(Sprites.carregar(c)["anims"], true)
			folhas.append(n)
			for a in n["anims"].values():
				for q in a["quadros"]: LuzPropria.mapa(q["tex"].atlas)      # carrega já: trocar no meio da luta não pode engasgar
		veste(0)

	func veste(n: int) -> void:
		qual = n; var f: Dictionary = l.dados["faces"][n]
		if l.boneco.folha != folhas[n]:
			l.boneco.folha = folhas[n]; l.boneco._anim = folhas[n]["anims"].get(l.boneco.nome, folhas[n]["anims"]["idle"]); l.boneco._quadro = -1; l.boneco._mostrar()
		l.estilo = Estilos.LISTA[f["estilo"]]; var p := {}; var tempos: Dictionary = Lutador._tempos_de(f["de"])
		for g in Lutador.GOLPES: p[g] = (tempos.get(g, {}) as Dictionary).duplicate(); (p[g] as Dictionary).merge(f["golpes"].get(g, {}), true)
		l.golpes = l._montar_golpes(p, Lutador._alcance_de(l.personagem)); l.queda = Sprites.medir_queda(l.boneco.anim_de("knockdown"), l.boneco.fps); l._recuo_pe.clear()

static func faces(l: Lutador) -> Faces: return l.get_node_or_null("Faces") as Faces

static func preparar(l: Lutador) -> void:
	var f := Faces.new(); f.l = l; f.name = "Faces"; l.add_child.call_deferred(f)      # depois de o boneco e os golpes existirem

# ================================================================ um braço de raiz saindo do chão
class Broto extends Projetil:
	const SOBE := [1, 4]       # quadros em que bate
	var pegou := false
	var aviso := 0.42
	var atraso := 0.0
	var quadros: Array = []
	var c: Color
	var sem := 0
	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_); c = EspMae.cor(dono_ as Lutador); fase = "aviso"; aviso = float(esp["aviso"]); atraso = float(esp["_ordem"]) * float(esp["entre"]); caixa = Rect2(); z_index = 9; sem = int(esp["_ordem"]) * 17
		golpe["derruba"] = bool(esp["_ultimo"])
		if ResourceLoader.exists(EspMae.BROTO) or FileAccess.file_exists(EspMae.BROTO): quadros = Sprites.carregar(EspMae.BROTO)["anims"]["broto%d" % int(esp["_mascara"])]["quadros"]
	func _q() -> int: return int(t_fase * 15.0)
	func ativo() -> bool: return vivo and fase == "sobe" and not pegou and _q() >= SOBE[0] and _q() <= SOBE[1] and _round_valendo()
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return (fase == "aviso" and t_fase > atraso + aviso - 0.3) or (fase == "sobe" and _q() <= SOBE[1])
	func apos_acerto(_alvo: Node2D) -> void: pegou = true
	func explodir(_fx := true) -> void:
		if fase == "aviso": vivo = false; queue_free()
	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		t_fase += dt; tempo = 0.0
		if fase == "aviso":
			if not _round_valendo() or _dono_golpeado(): explodir(); return      # tirou ela do lugar antes de brotar: a raiz não sai
			if t_fase >= atraso + aviso:
				fase = "sobe"; t_fase = 0.0; Som.esp(dono, "mae_raizes_brota", 0.0, 0.05, position.x); FxEsp.tocar(get_parent(), "mae_terra", position, dir, 0.5, {"cor": c}, 22)
		else:
			var alto: float = [30.0, 58.0, 84.0, 92.0, 88.0][mini(_q(), 4)]; caixa = Rect2(-15.0, -alto, 34.0 if _q() < 3 else 40.0, alto)
			if _q() >= maxi(1, quadros.size()): vivo = false; queue_free(); return
		queue_redraw()
	func _draw() -> void:
		if fase == "aviso":
			if t_fase >= atraso: EspMae.racha(self, clampf((t_fase - atraso) / aviso, 0.0, 1.0), t_fase, c, sem)
			return
		if quadros.is_empty(): FxEsp.r(self, -5, -60, 10, 60, TERRA[2]); return
		var q: Dictionary = quadros[mini(_q(), quadros.size() - 1)]; var at: AtlasTexture = q["tex"]
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1)); draw_texture_rect_region(at.atlas, Rect2(-Vector2(q["origem"]), at.region.size), at.region); EspMae.torrao(self, 1.0 if _q() < quadros.size() - 3 else 0.5, sem); draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## o aviso: a terra abre em riscos, incha, e brotinhos nascem na borda
static func racha(ci: CanvasItem, k: float, t: float, c: Color, sem := 0) -> void:
	for i in 7:
		var a := -PI + PI * i / 6.0; var d := Vector2(cos(a), sin(a) * 0.2); var fim := d * (6.0 + 20.0 * k * (0.7 + 0.5 * FxEsp.h(i + sem))); FxEsp.lin(ci, (d * 2.0).round(), fim.round(), TERRA[0], 2); FxEsp.lin(ci, (d * 2.0).round(), (fim * 0.8).round(), c if int(t * 20.0 + i) % 3 else FOLHA[3], 1)
	torrao(ci, k * 0.7, sem)
	for i in 5:
		var kk := clampf(k * 1.8 - i * 0.16, 0.0, 1.0)
		if kk <= 0.0: continue
		var x := roundf((i - 2) * 9.0 + 3.0 * (FxEsp.h(i + sem) - 0.5)); var alto := roundf(kk * (7.0 + 5.0 * FxEsp.h(i + sem + 9))); var vira := sin(t * 26.0 + i) * k; FxEsp.lin(ci, Vector2(x, 0), Vector2(x + roundf(vira), -alto), FOLHA[1], 1)
		FxEsp.poli(ci, PackedVector2Array([Vector2(x + vira, -alto), Vector2(x + vira + 4, -alto - 3), Vector2(x + vira + 1, -alto - 4)]), FOLHA[3]); FxEsp.poli(ci, PackedVector2Array([Vector2(x + vira, -alto), Vector2(x + vira - 4, -alto - 2), Vector2(x + vira - 1, -alto - 4)]), FOLHA[2])

## o monte de terra na boca do buraco
static func torrao(ci: CanvasItem, k: float, sem := 0) -> void:
	for i in 7:
		var x := (i - 3) * 5.0 + 2.0 * FxEsp.h(i + sem) - 1.0; var alto := (9.0 - absf(i - 3) * 2.0 + 3.0 * FxEsp.h(i + 5 + sem)) * k
		if alto >= 1.0: FxEsp.poli(ci, PackedVector2Array([Vector2(x - 5, 1), Vector2(x - 2, -alto).round(), Vector2(x + 2, -alto * 0.8).round(), Vector2(x + 5, 1)]), TERRA[1 + (i * 2) % 3], TERRA[0])

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fase"] = "abre"
	if l.esp["tipo"] == "mae_raizes":
		if l.ia: l.forca_esp = "fraco" if randf() < 0.4 else "forte"
		Especiais._anim(l, "special", vel); return
	if l.ia: l.forca_esp = "fraco" if randf() < 0.5 else "forte"
	l.resiste = 2; Especiais._anim(l, "mae_fecha", 1.25)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.esp["tipo"] == "mae_raizes":
		if ef["fase"] == "abre" and q >= 6.0 and l.main_ref: ef["fase"] = "foi"; l.lancado = true; _brota(l)
		return 1 if Especiais._anim_acabou(l) else 0
	match ef["fase"]:
		"abre":
			if not Especiais._anim_acabou(l): return 0
			var fs := faces(l); var n := 0 if fs == null else (fs.qual + (1 if l.forca_esp == "fraco" else 2)) % 3
			if fs: fs.veste(n)
			var f: Dictionary = l.dados["faces"][n]; ef["fase"] = "bate"; ef["f"] = f["abre"]; l.lancado = true; Especiais._virar(l); Especiais._anim(l, "mae_abre", 1.15); l.flash = maxf(l.flash, 0.5)
			Especiais._fx(l, "mae_abre", l.position + Vector2(0, -92), 0.42, {"cor": f["cor"]}); Som.esp(l, "mae_troca_abre"); l.aviso_luta.emit(l, String(Estilos.LISTA[f["estilo"]]["nome"]))
		"bate":
			var a: Dictionary = ef["f"]; var i0 := float(a["quadros"][0]); var i1 := float(a["quadros"][1])
			if q < i0 and q > 0.8 and l.oponente and absf(l.oponente.position.x - l.position.x) > 46.0: l.position.x += l.olhando * float(a["px"]) * dt * l.boneco.fps * 1.15 / (i0 - 0.8); l._limitar()
			if a.has("pulo"):
				if not ef.has("subiu") and q >= 2.0: ef["subiu"] = true; l.vel = Vector2(l.olhando * float(a["vai"]), -float(a["pulo"])); l.boneco.t_max = (i1 + 0.5) / l.boneco.fps
				elif ef.has("subiu") and not ef.has("desceu") and Especiais._fisica_ar(l, dt): ef["desceu"] = true; l.boneco.t_max = -1.0; l.boneco.t = maxf(l.boneco.t, (i1 + 1.0) / l.boneco.fps)
			if q >= i0 and q < i1 + 1.0 and not ef.has("desceu"): Especiais._bater(l, Especiais._g(l, a["g"]), a["ossos"], float(a["raio"]))
			if q >= i1 + 1.0: l.resiste = 0
			return 1 if Especiais._anim_acabou(l) else 0
	return 0

static func _brota(l: Lutador) -> void:
	var o := l.oponente; var d := l.olhando; var dist: float = absf(o.position.x - l.position.x) if o else 110.0; var um := l.forca_esp == "fraco"; var n := 1 if um else 3; var fs := faces(l); var usa := 0 if fs == null else fs.qual
	var anda := clampf((dist - 52.0) / 2.0, 40.0, 58.0)
	Especiais._fx(l, "mae_terra", Vector2(l.position.x - d * 26.0, 0), 0.45, {"cor": cor(l)}); Som.esp(l, "mae_raizes_crava")
	for i in n:
		var e: Dictionary = l.esp.duplicate(); e["classe"] = Broto; e["_ordem"] = i; e["_ultimo"] = um or i == 2; e["_mascara"] = (usa + 1 + i) % 3
		if um: e["dano"] = e["dano_um"]
		var x: float = (o.position.x - d * 8.0 if o else l.position.x + d * 110.0) if um else l.position.x + d * (54.0 + anda * i); l.main_ref.criar_objeto(l, e, Vector2(clampf(x, -l.limite_x - 4.0, l.limite_x + 4.0), 0.0))

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int: return 0

static func limpar(l: Lutador) -> void: l.resiste = 0

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", SEIVA)
	match nome:
		"mae_abre":      # pétalas de folha que voam em roda e um clarão na cor da máscara nova
			if k < 0.4: FxEsp.brilho(ci, Vector2.ZERO, int(30.0 * (1.0 - k * 2.0)), c, Color8(255, 250, 232))
			for i in 16:
				var a := TAU * i / 16.0 + k * 1.6; var d := Vector2.from_angle(a) * (16.0 + (46.0 + 26.0 * FxEsp.h(i)) * sqrt(k)); d.y = d.y * 0.86 + 60.0 * k * k
				if k > 0.65 and i % 2: continue
				var u := Vector2.from_angle(a + 1.2 + t * 7.0); var v := u.orthogonal(); var s := 5.5 * (1.0 - 0.5 * k); FxEsp.poli(ci, PackedVector2Array([(d - u * s).round(), (d + v * s * 0.45).round(), (d + u * s).round(), (d - v * s * 0.45).round()]), FOLHA[1 + i % 3], FOLHA[0])
			for i in 8: var d := Vector2.from_angle(TAU * FxEsp.h(i + 40)) * (14.0 + 60.0 * k); FxEsp.r(ci, roundf(d.x), roundf(d.y), 2 if k < 0.5 else 1, 2 if k < 0.5 else 1, c)
		"mae_terra":     # torrões e folhas para cima
			for i in 18:
				var v := Vector2((FxEsp.h(i) - 0.5) * 150.0, -70.0 - 150.0 * FxEsp.h(i + 20)); var o := v * t + Vector2(0, 440.0 * t * t)
				if o.y > 0.0 or (k > 0.7 and i % 2): continue
				FxEsp.r(ci, roundf(o.x), roundf(o.y), 3 if i % 3 == 0 else 2, 2, FOLHA[2 + i % 2] if i % 4 == 0 else TERRA[1 + i % 3])

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado == "nocaute" or reage != "": return 0.0
	if e.get("tipo", "") == "mae_raizes":
		if is_instance_valid(eu.projetil): return 0.0
		if op.estado in ["caido", "queda"]: return 0.3 if dist > 70.0 else 0.1
		return 0.26 if dist > 85.0 else 0.04
	if op.estado in ["caido", "queda", "levantando"]: return 0.42 if dist > 60.0 else 0.2      # aproveita que ele está no chão para trocar em paz
	return 0.4 if dist < 120.0 else 0.14
