extends RefCounted
## (18/12, 2ª passada) Efeitos do Thallow refeitos para bater com o plano e os GIFs de conceito, vistos a 480x270:
##   Passo do Ladrão: sombra longa (~84 px) com borda roxa clara, olhos de ouro 2x2 piscando e fiapos;
##                    brilho roubado maior, com estouro no peito do oponente; contorno dourado enquanto guarda o bônus.
##   Bolso Sem Fundo: disco preto sólido quase da altura do braço estendido, espiral roxa de dois braços,
##                    borda de ouro grossa costurada; o projétil devolvido volta em ouro e branco com rastro de sombra.
## Tudo desenhado com draw_rect (pixel art, sem antisserrilhado), sem partículas por nó. Um nó por efeito.

const PAL_S := [Color8(6, 4, 12), Color8(18, 14, 34), Color8(36, 30, 62), Color8(84, 70, 132), Color8(160, 140, 220)]
const PAL_O := [Color8(70, 40, 10), Color8(150, 100, 26), Color8(232, 176, 60), Color8(255, 216, 110), Color8(255, 248, 210)]
const ROXO := [Color8(60, 30, 120), Color8(110, 70, 200), Color8(170, 130, 255), Color8(220, 200, 255)]
const T := Color8(16, 8, 24)
## alfa 0.99 = "não tingir" no shader dourado do projétil devolvido (o rastro de sombra fica escuro de verdade)
const SEM_TINTA := 0.99

# ---------------------------------------------------------------- Passo do Ladrão
## sombra correndo rente ao chão. Origem no chão, sob o Thallow; desenhada olhando para a direita (a cabeça vai na frente).
static func sombra(ci: CanvasItem, t: float, _p: Dictionary) -> void:
	var cresce := clampf(t / 0.16, 0.0, 1.0)
	var comp := 12.0 + 72.0 * cresce          # 84 px no total
	var cab := 9.0                            # a ponta da frente (cabeça), com os olhos
	var x0 := int(cab - comp)
	var xf := int(cab)
	# corpo: coluna a coluna, alto na cabeça e afinando até a cauda, com o topo serrilhado em fiapos que ondulam
	for x in range(x0, xf + 1):
		var u := float(x - x0) / maxf(1.0, float(xf - x0))   # 0 = cauda, 1 = cabeça
		var alt := 1.0 + 7.0 * pow(u, 0.7)
		if x > xf - 3: alt -= float(x - (xf - 3)) * 1.6         # cabeça arredondada
		var i := x - x0
		var fiapo := 0.0
		if i % 5 == 0 or i % 7 == 3:
			fiapo = (1.5 + FxEsp.h(i) * 3.5) * (0.4 + 0.6 * u) * (0.6 + 0.4 * sin(t * 18.0 + i * 0.7))
		var topo := -roundf(alt + fiapo)
		if topo > -1.0: topo = -1.0
		var h := int(-topo) + 2
		FxEsp.r(ci, x, topo - 1, 1, 1, ROXO[3] if u > 0.55 else (PAL_S[4] if u > 0.15 else PAL_S[3]))   # borda roxa clara (lê nos cenários escuros)
		FxEsp.r(ci, x, topo, 1, h, PAL_S[0])
		if h > 4 and i % 3 != 0: FxEsp.r(ci, x, topo + 1, 1, 1, PAL_S[2])     # brilho fosco de volume
	FxEsp.r(ci, x0, 1, xf - x0 + 1, 1, PAL_S[1])                               # base colada no chão
	# olhos de ouro 2x2, piscando de vez em quando
	var pisca := fposmod(t, 0.7) > 0.64
	for ex in [xf - 7, xf - 3]:
		if pisca:
			FxEsp.r(ci, ex, -4, 2, 1, PAL_O[2])
		else:
			FxEsp.r(ci, ex, -5, 2, 2, PAL_O[3]); FxEsp.px(ci, ex + 1, -5, PAL_O[4])
	# fiapos soltos ficando para trás da cauda
	if cresce > 0.5:
		for j in 5:
			var f := fposmod(t * 2.2 + j * 0.21, 1.0)
			var fx := float(x0) - 3.0 - f * 16.0 - j * 3.0
			var fy := -2.0 - f * 7.0 - FxEsp.h(j + 3) * 3.0
			var c: Color = PAL_S[4] if f < 0.4 else PAL_S[3]
			FxEsp.r(ci, fx, fy, 2 if j % 2 else 3, 1, Color(c, 1.0 - f))
	# poeira roxa levantada pela cabeça
	for j in 3:
		var f2 := fposmod(t * 5.0 + j * 0.33, 1.0)
		FxEsp.px(ci, xf - 4 - f2 * 10.0, -1 - f2 * 4.0 - j, Color(ROXO[2], 1.0 - f2))

## brilho dourado arrancado do estilhaço do peito do oponente (estouro na origem) e voando até o Thallow (p.ate)
static func brilho_roubo(ci: CanvasItem, _t: float, p: Dictionary, k: float) -> void:
	var ate: Vector2 = p.get("ate", Vector2(-40, 0))
	# estouro no peito do oponente: raios e lascas de ouro abrindo
	if k < 0.45:
		var e := k / 0.45
		var r0 := 3.0 + e * 11.0
		for i in 10:
			var a := TAU * i / 10.0 + 0.3
			var dv := Vector2(cos(a), sin(a) * 0.85)
			var c: Color = PAL_O[4] if e < 0.3 else (PAL_O[3] if i % 2 else PAL_O[2])
			FxEsp.lin(ci, dv * r0 * 0.45, dv * r0, Color(c, 1.0 - e * 0.7))
		if e < 0.5:
			FxEsp.r(ci, -2, -2, 5, 5, T); FxEsp.r(ci, -1, -1, 3, 3, PAL_O[4])
	# a centelha voando num arco, com contorno escuro e rastro
	var kv := clampf((k - 0.1) / 0.9, 0.0, 1.0)
	if kv <= 0.0: return
	var ease := 1.0 - pow(1.0 - kv, 2.0)
	var q := (ate * ease + Vector2(0, -sin(ease * PI) * 22.0)).round()
	for i in 6:
		var kk := maxf(0.0, ease - 0.045 * (i + 1))
		var qq := ate * kk + Vector2(0, -sin(kk * PI) * 22.0)
		FxEsp.r(ci, qq.x, qq.y, 2 if i < 3 else 1, 1, PAL_O[3] if i < 2 else (PAL_O[2] if i < 4 else PAL_O[1]))
	var tam := 4 if kv < 0.85 else 3
	FxEsp.r(ci, q.x - tam, q.y - 1, tam * 2 + 1, 3, T); FxEsp.r(ci, q.x - 1, q.y - tam, 3, tam * 2 + 1, T)
	FxEsp.brilho(ci, q, tam, PAL_O[3], PAL_O[4])
	FxEsp.r(ci, q.x - 1, q.y - 1, 3, 3, PAL_O[4])

# ---------------------------------------------------------------- Bolso Sem Fundo
## a boca de sombra: disco preto sólido, espiral roxa de dois braços, borda de ouro grossa costurada e faíscas.
## p.k abertura (0..1), p.incha (0..1, antes de cuspir)
static func bolso(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var k := float(p.get("k", 1.0))
	var incha := float(p.get("incha", 0.0))
	var abre := 1.0 - pow(1.0 - k, 3.0)
	var treme := sin(t * 40.0) * incha * 1.5
	var rx := (13.0 + incha * 4.0 + treme) * abre
	var ry := (25.0 + incha * 6.0) * (0.35 + 0.65 * abre)
	if rx < 1.5: return
	var ryi := int(ceilf(ry)) + 3
	# anéis por linha: contorno escuro (+3), ouro (+2..+1), interior preto
	for y in range(-ryi, ryi + 1):
		var fy := float(y)
		var wo := _meia(rx + 3.0, ry + 3.0, fy)
		if wo < 0.0: continue
		FxEsp.r(ci, -wo, y, wo * 2.0 + 1.0, 1, T)
		var wg := _meia(rx + 2.0, ry + 2.0, fy)
		if wg >= 0.0:
			var cg: Color = PAL_O[3] if fy < -ry * 0.35 else (PAL_O[2] if fy < ry * 0.45 else PAL_O[1])
			if incha > 0.5 and int(t * 20.0) % 2 == 0: cg = PAL_O[4]
			FxEsp.r(ci, -wg, y, wg * 2.0 + 1.0, 1, cg)
		var wi := _meia(rx, ry, fy)
		if wi >= 0.0:
			FxEsp.r(ci, -wi, y, wi * 2.0 + 1.0, 1, PAL_S[0])
			# luz de borda do lado de cima/esquerda do ouro
			if wg >= 0.0 and fy < 0.0: FxEsp.px(ci, -wg, y, PAL_O[4] if fy < -ry * 0.5 else PAL_O[3])
	# espiral de dois braços girando (mais rápida quando incha)
	var giro := t * (5.0 + incha * 14.0)
	for braco in 2:
		var ant := Vector2.ZERO
		for s in 18:
			var u := float(s + 1) / 18.0
			var a := giro + braco * PI + u * 5.2
			var q := Vector2(cos(a) * rx * 0.84 * u, sin(a) * ry * 0.86 * u)
			var c: Color = ROXO[3] if u < 0.3 else (ROXO[2] if u < 0.7 else ROXO[1])
			FxEsp.lin(ci, ant, q, c, 2 if u > 0.15 and rx > 6.0 else 1)
			ant = q
	FxEsp.r(ci, -1, -1, 3, 3, PAL_S[0]); FxEsp.px(ci, 0, 0, ROXO[0])   # olho do redemoinho
	# costura: pontos brilhantes regulares sobre o ouro
	for i in 14:
		var a2 := TAU * i / 14.0 + 0.2
		var q2 := Vector2(cos(a2) * (rx + 1.5), sin(a2) * (ry + 1.5)).round()
		FxEsp.px(ci, q2.x, q2.y, T if i % 2 else PAL_O[4])
	# faíscas espetando para fora da borda (piscam)
	for i in 9:
		var a3 := TAU * i / 9.0 + t * 0.8
		if int(t * 12.0 + i * 3) % 3 == 0: continue
		var n := Vector2(cos(a3), sin(a3))
		var base := Vector2(n.x * (rx + 4.0), n.y * (ry + 4.0))
		FxEsp.lin(ci, base, base + n * (2.0 + incha * 3.0), PAL_O[3])

## meia largura da elipse (rx, ry) na linha y; -1 = fora
static func _meia(rx: float, ry: float, y: float) -> float:
	if absf(y) > ry: return -1.0
	return roundf(rx * sqrt(maxf(0.0, 1.0 - (y * y) / (ry * ry))))

## o projétil devolvido: rastro de sombra atrás, o desenho original (tingido de ouro pelo material) e a ponta branca
static func devolvido(ci: CanvasItem, t: float, p: Dictionary) -> void:
	# rastro de sombra (alfa SEM_TINTA: o shader dourado não mexe nele)
	for i in 26:
		var x := -10.0 - i
		var h := 5.0 - i * 0.17 + sin(t * 30.0 + i * 0.6) * 0.8
		if h < 1.0: continue
		var yy := sin(t * 18.0 - i * 0.35) * 1.5
		FxEsp.r(ci, x, yy - h, 1, 1, Color(PAL_S[4], SEM_TINTA))
		FxEsp.r(ci, x, yy - h + 1, 1, maxf(1.0, h * 2.0 - 1.0), Color(PAL_S[0], SEM_TINTA))
		FxEsp.r(ci, x, yy + h, 1, 1, Color(PAL_S[3], SEM_TINTA))
	var base: String = p.get("base", "")
	if base != "" and base != "devolvido":
		FxEsp.desenhar(ci, base, t, p)
	elif not p.get("tem_sprite", false):
		# sem desenho próprio: uma ponta de lança dourada
		FxEsp.poli(ci, PackedVector2Array([Vector2(-12, -2), Vector2(6, -3), Vector2(13, 0), Vector2(6, 3), Vector2(-12, 2)]), PAL_O[2], T)
		FxEsp.r(ci, -10, 0, 18, 1, PAL_O[4])
	# faíscas de ouro soltas no rastro e brilho na ponta
	for i in 4:
		var x2 := -14.0 - i * 6.0 - fposmod(t * 90.0, 6.0)
		FxEsp.px(ci, x2, sin(t * 25.0 + i) * 3.0, PAL_O[4] if i % 2 else PAL_O[3])
	FxEsp.brilho(ci, Vector2(10, 0), 2 + int(t * 14.0) % 2, PAL_O[4], Color.WHITE)

# ---------------------------------------------------------------- material dourado do projétil devolvido
static var _mat_ouro: ShaderMaterial = null

static func material_ouro() -> ShaderMaterial:
	if _mat_ouro == null:
		var sh := Shader.new()
		sh.code = """shader_type canvas_item;
// tinge pelo brilho: escuro vira tinta/sombra, meio vira ouro, claro vira branco-dourado.
// alfa 0.99 marca o que não deve ser tingido (rastro de sombra).
void fragment() {
	vec4 c = texture(TEXTURE, UV) * COLOR;
	if (abs(COLOR.a - 0.99) < 0.004) {
		COLOR = vec4(c.rgb, texture(TEXTURE, UV).a);
	} else {
		float l = dot(c.rgb, vec3(0.3, 0.55, 0.15));
		vec3 g;
		if (l < 0.14) g = mix(vec3(0.06, 0.03, 0.09), vec3(0.27, 0.16, 0.04), l / 0.14);
		else if (l < 0.34) g = mix(vec3(0.27, 0.16, 0.04), vec3(0.91, 0.69, 0.24), (l - 0.14) / 0.2);
		else if (l < 0.6) g = mix(vec3(0.91, 0.69, 0.24), vec3(1.0, 0.85, 0.43), (l - 0.34) / 0.26);
		else g = mix(vec3(1.0, 0.85, 0.43), vec3(1.0, 0.98, 0.88), clamp((l - 0.6) / 0.25, 0.0, 1.0));
		COLOR = vec4(g, c.a);
	}
}
"""
		_mat_ouro = ShaderMaterial.new(); _mat_ouro.shader = sh
	return _mat_ouro

## liga o tingido dourado num projétil devolvido (e no sprite de voo original, se houver)
static func tingir_devolvido(obj: CanvasItem, visual: Node2D) -> void:
	obj.material = material_ouro()
	if visual != null:
		visual.modulate = Color.WHITE
		var spr = visual.get("sprite")
		if spr is CanvasItem: (spr as CanvasItem).material = material_ouro()

# ---------------------------------------------------------------- contorno dourado enquanto guarda o brilho
## liga (uma vez) o contorno dourado do Thallow; some sozinho quando o bônus é gasto ou o round recomeça
static func ligar_aura(l: Lutador, atraso := 0.0) -> void:
	if l.has_meta("aura_roubo"):
		var v = l.get_meta("aura_roubo")
		if v != null and is_instance_valid(v): return
	var pai: Node = l.camada_fx if l.camada_fx else l.get_parent()
	if pai == null: return
	var a := AuraRoubo.new()
	a.l = l; a.atraso = atraso
	a.z_index = 22
	a.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pai.add_child(a)
	l.set_meta("aura_roubo", a)

class AuraRoubo extends Node2D:
	var l: Lutador = null
	var t := 0.0
	var atraso := 0.0
	var _tinta_orig = null
	var _forca_orig = null
	var _ligado := false

	func _process(dt: float) -> void:
		t += dt
		if l == null or not is_instance_valid(l):
			queue_free(); return
		if not l.bonus_roubo:
			_desligar(); queue_free(); return
		position = l.position.round()
		if t < atraso: return
		var m: ShaderMaterial = l.mat_flash
		if m == null: return
		if not _ligado:
			_ligado = true
			_tinta_orig = m.get_shader_parameter("tinta")
			_forca_orig = m.get_shader_parameter("forca_contorno")
		# pulsa entre ouro e ouro claro: o contorno lê como brilho guardado, não como clarão de acerto
		var pul := 0.5 + 0.5 * sin(t * 7.0)
		m.set_shader_parameter("tinta", Color8(232, 176, 60).lerp(Color8(255, 226, 140), pul))
		m.set_shader_parameter("forca_contorno", 0.92); m.set_shader_parameter("contorno_luz", 0.5 + 0.5 * pul)
		queue_redraw()

	func _desligar() -> void:
		if not _ligado or l == null or not is_instance_valid(l) or l.mat_flash == null: return
		l.mat_flash.set_shader_parameter("tinta", _tinta_orig if _tinta_orig != null else Color(0.07, 0.03, 0.11, 1.0))
		l.mat_flash.set_shader_parameter("forca_contorno", _forca_orig if _forca_orig != null else 0.78); l.mat_flash.set_shader_parameter("contorno_luz", 0.0)
		_ligado = false

	func _exit_tree() -> void:
		_desligar()

	func _draw() -> void:
		if not _ligado or l.oculto or not l.boneco.visible: return
		# três cintilas de ouro passeando pelo corpo (cabeça, peito, mão da frente)
		var ossos := ["head", "spine_03", "hand_l", "hand_r", "pelvis"]
		for i in 3:
			var ciclo := int(t * 2.5 + i * 0.37)
			var f := fposmod(t * 2.5 + i * 0.37, 1.0)
			if f > 0.6: continue
			var o: String = ossos[(ciclo * 3 + i * 2) % ossos.size()]
			var q := (l.posicao_osso(o) - l.position).round() + Vector2(FxEsp.h(ciclo * 7 + i) * 10.0 - 5.0, FxEsp.h(ciclo * 5 + i) * 10.0 - 5.0).round()
			var tam := 1 if f < 0.15 or f > 0.45 else 2
			FxEsp.brilho(self, q, tam, Color8(255, 216, 110), Color8(255, 250, 225))
