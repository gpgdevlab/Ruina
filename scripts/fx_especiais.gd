extends RefCounted
class_name FxEsp
## (18/12) Efeitos dos especiais desenhados por código, em pixel art (contorno escuro, poucos tons, nada de círculo
## liso: runas, facetas, placas, elos). Cada lutador tem a sua paleta (PAL). Leves: só draw_rect/draw_line/
## polígono, um nó por efeito, sem partículas por nó e sem shader.
##
## Uso: FxEsp.tocar(pai, "bigorna", pos, olhando, vida, {params}) -> EfeitoCod (some sozinho depois de "vida" s)
##      FxEsp.desenhar(ci, nome, t, params)  (os objetos dos especiais chamam isto no _draw deles)
## O desenho é feito olhando para a direita; o nó espelha com scale.x = olhando.

const T := Color8(16, 8, 24)        # tinta do contorno
const _EspOdrane := preload("res://scripts/esp_odrane.gd")   # desenhos novos do Odrane (od_*)
const EspYsolde := preload("res://scripts/esp_ysolde.gd")
# paletas: [tinta, escuro, base, claro, brilho]
const PAL := {
	"runa": [Color8(22, 8, 42), Color8(74, 34, 150), Color8(158, 92, 255), Color8(206, 170, 255), Color8(250, 238, 255)],
	"casca": [Color8(30, 18, 12), Color8(70, 44, 26), Color8(112, 74, 42), Color8(156, 110, 62), Color8(196, 150, 92)],
	"seiva": [Color8(12, 40, 14), Color8(36, 110, 40), Color8(96, 210, 70), Color8(170, 250, 120), Color8(236, 255, 200)],
	"ambar": [Color8(60, 24, 8), Color8(140, 62, 14), Color8(224, 128, 24), Color8(255, 190, 70), Color8(255, 244, 186)],
	"vidro": [Color8(12, 44, 46), Color8(40, 104, 108), Color8(120, 196, 196), Color8(190, 240, 236), Color8(244, 255, 252)],
	"espectro": [Color8(14, 26, 48), Color8(46, 84, 130), Color8(96, 156, 210), Color8(168, 214, 250), Color8(236, 248, 255)],
	"bronze": [Color8(34, 20, 10), Color8(84, 52, 24), Color8(140, 92, 42), Color8(198, 144, 70), Color8(244, 206, 130)],
	"indigo": [Color8(16, 10, 40), Color8(42, 28, 96), Color8(78, 58, 150), Color8(132, 110, 200), Color8(196, 180, 240)],
	"prata": [Color8(40, 36, 64), Color8(120, 116, 150), Color8(196, 196, 222), Color8(236, 230, 250), Color8(255, 255, 255)],
	"luz": [Color8(90, 40, 30), Color8(200, 110, 60), Color8(255, 190, 110), Color8(255, 230, 170), Color8(255, 252, 230)],
	"basalto": [Color8(14, 10, 12), Color8(36, 28, 30), Color8(60, 50, 50), Color8(92, 80, 76), Color8(128, 116, 108)],
	"magma": [Color8(70, 14, 8), Color8(160, 40, 14), Color8(236, 96, 22), Color8(255, 172, 50), Color8(255, 240, 160)],
	"vapor": [Color8(70, 70, 86), Color8(130, 132, 148), Color8(186, 188, 202), Color8(226, 228, 238), Color8(255, 255, 255)],
	"gelo": [Color8(18, 36, 86), Color8(48, 96, 170), Color8(116, 176, 236), Color8(192, 232, 255), Color8(250, 254, 255)],
	"latao": [Color8(46, 26, 10), Color8(104, 64, 22), Color8(176, 120, 44), Color8(232, 186, 90), Color8(255, 238, 184)],
	"rubi": [Color8(40, 4, 14), Color8(110, 12, 34), Color8(206, 32, 62), Color8(255, 96, 116), Color8(255, 206, 212)],
	"sombra": [Color8(6, 4, 12), Color8(18, 14, 34), Color8(36, 30, 62), Color8(68, 58, 104), Color8(110, 96, 150)],
	"ouro": [Color8(70, 40, 10), Color8(150, 100, 26), Color8(232, 176, 60), Color8(255, 216, 110), Color8(255, 246, 200)],
	"abismo": [Color8(2, 16, 20), Color8(14, 60, 70), Color8(40, 140, 140), Color8(110, 226, 206), Color8(216, 255, 248)],
	"areia": [Color8(60, 38, 18), Color8(122, 84, 42), Color8(180, 132, 72), Color8(222, 178, 110), Color8(248, 222, 168)],
	"quitina": [Color8(26, 14, 18), Color8(74, 40, 38), Color8(124, 72, 54), Color8(172, 116, 74), Color8(220, 176, 118)],
	"cristal": [Color8(30, 14, 60), Color8(84, 50, 160), Color8(150, 110, 236), Color8(206, 184, 255), Color8(248, 240, 255)],
	"po_ouro": [Color8(80, 50, 16), Color8(170, 120, 44), Color8(240, 190, 90), Color8(255, 226, 150), Color8(255, 250, 222)],
}
# runas 3x5 (o juramento da Ysolde, a voz da Iskra, a faixa do sino do Grael)
const RUNAS := [
	["X.X", "XXX", ".X.", ".X.", ".X."], ["XX.", "X.X", "XX.", "X.X", "XX."], [".X.", "XXX", ".X.", "X.X", "X.X"],
	["X..", "XX.", "X.X", "XX.", "X.."], ["XXX", "X.X", ".X.", "X.X", "XXX"], [".XX", "X..", "XXX", "..X", "XX."],
	["X.X", ".X.", "XXX", ".X.", "X.X"], ["XXX", ".X.", ".X.", "XXX", "X.X"],
]

static func tocar(pai: Node, nome: String, pos: Vector2, olhando := 1, vida := 0.5, p: Dictionary = {}, z := 21) -> EfeitoCod:
	if pai == null: return null
	var e := EfeitoCod.new()
	e.nome = nome; e.vida = vida; e.p = p
	e.position = pos.round(); e.z_index = z
	e.scale.x = 1.0 if olhando >= 0 else -1.0
	e.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pai.add_child(e)
	return e

## efeito que acompanha um lutador (osso "" = o nó, no chão)
static func seguir(pai: Node, nome: String, quem: Node2D, osso: String, vida: float, p: Dictionary = {}, desl := Vector2.ZERO, z := 21) -> EfeitoCod:
	var pos: Vector2 = (quem.posicao_osso(osso) if osso != "" else quem.position) + desl
	var e := tocar(pai, nome, pos, quem.olhando, vida, p, z)
	if e: e.seguir = quem; e.osso = osso; e.desl = desl
	return e

class EfeitoCod extends Node2D:
	var nome := ""
	var t := 0.0
	var vida := 0.5
	var p := {}
	var seguir: Node2D = null
	var osso := ""
	var desl := Vector2.ZERO
	var vel := Vector2.ZERO     # px/s (gota, brilho)
	func _process(dt: float) -> void:
		t += dt
		if vida > 0.0 and t >= vida:
			queue_free(); return
		if seguir != null:
			if not is_instance_valid(seguir): queue_free(); return
			position = ((seguir.posicao_osso(osso) if osso != "" else seguir.position) + desl).round()
		elif vel != Vector2.ZERO:
			position += vel * dt
		queue_redraw()
	func _draw() -> void:
		FxEsp.desenhar(self, nome, t, p, vida)

# ---------------------------------------------------------------- primitivas
static func r(ci: CanvasItem, x: float, y: float, w: float, h: float, c: Color) -> void:
	ci.draw_rect(Rect2(roundf(x), roundf(y), roundf(w), roundf(h)), c)

static func px(ci: CanvasItem, x: float, y: float, c: Color) -> void:
	ci.draw_rect(Rect2(roundf(x), roundf(y), 1, 1), c)

## linha de pixels (sem antisserrilhado), larg = espessura
static func lin(ci: CanvasItem, a: Vector2, b: Vector2, c: Color, larg := 1) -> void:
	var n := int(maxf(absf(b.x - a.x), absf(b.y - a.y)))
	for i in n + 1:
		var q := a.lerp(b, float(i) / maxf(1.0, n)).round()
		ci.draw_rect(Rect2(q.x - (larg - 1) / 2, q.y - (larg - 1) / 2, larg, larg), c)

static func poli(ci: CanvasItem, pts: PackedVector2Array, c: Color, contorno := Color(0, 0, 0, 0)) -> void:
	var q := PackedVector2Array()
	for v in pts: q.append(v.round())
	if q.size() >= 3: ci.draw_colored_polygon(q, c)
	if contorno.a > 0.0:
		for i in q.size(): lin(ci, q[i], q[(i + 1) % q.size()], contorno)

## pontilhado (transparência de pixel art): xadrez de pixels dentro do retângulo
static func pontilhado(ci: CanvasItem, x: int, y: int, w: int, h: int, c: Color, fase := 0) -> void:
	for yy in h:
		for xx in range((yy + fase) % 2, w, 2):
			ci.draw_rect(Rect2(x + xx, y + yy, 1, 1), c)

static func runa(ci: CanvasItem, x: float, y: float, k: int, c: Color) -> void:
	var g: Array = RUNAS[posmod(k, RUNAS.size())]
	for yy in 5:
		var linha: String = g[yy]
		for xx in 3:
			if linha[xx] == "X": ci.draw_rect(Rect2(roundf(x) + xx, roundf(y) + yy, 1, 1), c)

## anel poligonal (n lados) de pixels: nada de círculo liso
static func anel(ci: CanvasItem, c: Vector2, rx: float, ry: float, n: int, cor: Color, giro := 0.0, larg := 1) -> void:
	for i in n:
		var a0 := giro + TAU * i / n; var a1 := giro + TAU * (i + 1) / n
		lin(ci, c + Vector2(cos(a0) * rx, sin(a0) * ry), c + Vector2(cos(a1) * rx, sin(a1) * ry), cor, larg)

## tracejado em anel (pontos de costura, ondas de som)
static func anel_tracejado(ci: CanvasItem, c: Vector2, rx: float, ry: float, n: int, cor: Color, giro := 0.0) -> void:
	for i in n:
		if i % 2 == 1: continue
		var a0 := giro + TAU * i / n; var a1 := giro + TAU * (i + 1) / n
		lin(ci, c + Vector2(cos(a0) * rx, sin(a0) * ry), c + Vector2(cos(a1) * rx, sin(a1) * ry), cor)

## estrela de 4 pontas (brilho)
static func brilho(ci: CanvasItem, c: Vector2, tam: int, cor: Color, miolo: Color) -> void:
	r(ci, c.x - tam, c.y, tam * 2 + 1, 1, cor)
	r(ci, c.x, c.y - tam, 1, tam * 2 + 1, cor)
	px(ci, c.x, c.y, miolo)

## ruído determinístico (sem RandomNumberGenerator: o mesmo quadro desenha igual)
static func h(i: int) -> float:
	return fposmod(sin(float(i) * 12.9898 + 4.1414) * 43758.5453, 1.0)

static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, vida := 1.0) -> void:
	var k := clampf(t / maxf(vida, 0.01), 0.0, 1.0) if vida > 0.0 else 0.0
	match nome:
		"selo", "grade", "selo_traco", "selo_impacto", "grade_anel", "grade_corte", "grade_po": EspYsolde.desenhar(ci, nome, t, p, k)
		"semente": _semente(ci, t, p)
		"costura": _costura(ci, t, p, k)
		"raizes": _raizes(ci, t, p)
		"agulha": EspCalyx.agulha(ci, t, p)
		"catalisador": EspCalyx.catalisador(ci, t, p)
		"explosao_ambar": EspCalyx.explosao(ci, k, p)
		"gota": EspCalyx.gota(ci, t, p, k)
		"vidro": EspCalyx.vidro(ci, t, p)
		"cacos": EspCalyx.cacos(ci, t, p, k)
		"calyx_disparo": EspCalyx.disparo(ci, k, p)
		"cupula": _cupula(ci, t, p)
		"sino": _sino(ci, t, p)
		"sino_onda": _sino_onda(ci, t, p)
		"po_mariposa": _po_mariposa(ci, k, p)
		"lanterna": _lanterna(ci, t, p)
		"bigorna": _bigorna(ci, t, p, k)
		"faisca_forja": _faisca_forja(ci, k)
		"vapor": _vapor(ci, k)
		"basalto": _basalto(ci, t, p)
		"lascas": _lascas(ci, k, "basalto", "magma")
		"cruz_brasa": _cruz_brasa(ci, k)
		"floco": _floco(ci, t, p)
		"joia_gelo": _joia_gelo(ci, t, p, k)
		"inverno": _inverno(ci, t, p)
		"bloco_gelo": _bloco_gelo(ci, t, p, k)
		"estilhaco_gelo": _estilhaco_floco(ci, t, k)
		"estilhaco_joia": _estilhaco_joia(ci, t, k)
		"cacos_gelo": _cacos_gelo(ci, t, k)
		"neve": _neve(ci, t, k)
		"mola": _mola(ci, t, p, k)
		"corte_rubi": _corte_rubi(ci, k)
		"engrenagens": _engrenagens(ci, k)
		"sombra_ladrao": _sombra_ladrao(ci, t, p)
		"brilho_roubo": _brilho_roubo(ci, t, p, k)
		"bolso": _bolso(ci, t, p)
		"devolvido": _devolvido(ci, t, p)
		"brilho_abismo": _brilho_abismo(ci, t, p)
		"maos_abismo": _maos_abismo(ci, k)
		"ancora": _ancora(ci, t, p)
		"defesa_perfeita": _defesa_perfeita(ci, p.get("cor", Color.WHITE), k)
		"od_poca", "od_trilha", "od_maos", "od_impacto", "od_respingo", "od_ancora": _EspOdrane.desenhar(ci, nome, t, p, k)
		"duna_onda": _duna_onda(ci, t, p)
		"devorador": _devorador(ci, t, p)
		"monte_areia": _monte_areia(ci, t, p)
		"leque_areia": _leque_areia(ci, k)
		"batida": _batida(ci, k)
		"palavra": EspIskra.onda(ci, t, p)   # (18/12) arcos de runas: scripts/esp_iskra.gd
		"ancestrais": _ancestrais(ci, t, p, k)
		"rastro_dourado": _rastro_dourado(ci, k)
		"runas_soltas": _runas_soltas(ci, k, p.get("pal", "runa"))
		"isk_ancestrais": EspIskra.ancestrais(ci, t, p, k, vida)
		"isk_op_fundo", "isk_op_frente": EspIskra.opcao(ci, nome, t, p, vida)   # (19/12) opções a/b/c dos ancestrais
		"isk_entrada": EspIskra.entrada(ci, t, p, k)
		"isk_olhos": EspIskra.olhos(ci, t, p)
		"isk_acerto": EspIskra.acerto(ci, t, p, k)
		_:   # (20/12) lutadores novos: "<id>_<efeito>" é desenhado em esp_<id>.gd
			var nv := Especiais.novo(nome)
			if nv: nv.desenhar(ci, nome, t, p, k, vida)

# ================================================================ YSOLDE
# (correção 18/12) o Selo e a Grade agora são desenhados em scripts/esp_ysolde.gd

static func _runas_soltas(ci: CanvasItem, k: float, pal: String) -> void:
	var c: Array = PAL[pal]
	for i in 7:
		var a := TAU * i / 7.0 + h(i)
		var d := 4.0 + k * (16.0 + h(i + 3) * 10.0)
		runa(ci, cos(a) * d - 1, sin(a) * d - 2 - k * 6.0, i, c[4] if k < 0.4 else (c[3] if k < 0.75 else c[1]))

# ================================================================ MORROWEN
## semente brilhante plantada: casulo com costura, pulsando. p.armada = já pode brotar
static func _semente(ci: CanvasItem, t: float, p: Dictionary) -> void:
	if EspMorrowen.semente_desenho(ci, t, p): return
	var c: Array = PAL["seiva"]; var b: Array = PAL["casca"]
	var pulso := 1 if int(t * 4.0) % 2 == 0 else 0
	r(ci, -5, -1, 11, 2, b[0])                      # terra mexida
	r(ci, -4, -2, 9, 1, b[2])
	poli(ci, PackedVector2Array([Vector2(0, -10), Vector2(3, -6), Vector2(3, -2), Vector2(0, 0), Vector2(-3, -2), Vector2(-3, -6)]), b[2], T)
	r(ci, 0, -9, 1, 8, c[2])                         # costura de fibra
	px(ci, -1, -7, c[3]); px(ci, 1, -5, c[3]); px(ci, -1, -3, c[3])
	px(ci, -2, -7, b[4])
	# brilho que pulsa em losango (não círculo)
	var rr := 6 + pulso
	for v in [Vector2(0, -6 - rr), Vector2(rr, -5), Vector2(0, -4 + rr), Vector2(-rr, -5)]:
		px(ci, v.x, v.y, c[3] if pulso == 1 else c[2])
	if p.get("armada", true) and int(t * 10.0) % 4 == 0: px(ci, 0, -11, c[4])

## nó de raízes que sobe pelas pernas e costura os pés no chão (sobre o alvo). k = 0..1 da vida
static func _costura(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	if EspMorrowen.costura_desenho(ci, t, p): return
	var c: Array = PAL["seiva"]; var b: Array = PAL["casca"]
	var alt := 46.0 * minf(1.0, k * 5.0)
	var some := clampf((k - 0.8) / 0.2, 0.0, 1.0)
	for lado in [-1, 1]:
		for j in 2:
			var x0 := float(lado) * (9 + j * 4)
			var prev := Vector2(x0, 0)
			var passos := int(alt / 4.0)
			for s in passos:
				var y := -float(s) * 4.0
				var x := x0 * (1.0 - float(s) / 14.0) + sin(float(s) * 0.9 + j + lado) * 3.0
				var q := Vector2(x, y)
				lin(ci, prev, q, T, 3)
				lin(ci, prev, q, b[2] if s % 3 else b[3], 1)
				if s % 3 == 1: px(ci, x + lado * 2, y - 1, b[4])   # espinho
				prev = q
	# pontos de costura em X de fibra verde
	var n := int(alt / 9.0)
	for i in n:
		var y := -6.0 - i * 9.0
		lin(ci, Vector2(-6, y - 3), Vector2(6, y + 3), c[2]); lin(ci, Vector2(-6, y + 3), Vector2(6, y - 3), c[3])
	if some > 0.0:
		for i in 5: px(ci, -10 + i * 5, -alt * h(i) - some * 10.0, c[3])
	r(ci, -12, -1, 24, 2, b[1])

## cinco raízes de casca em leque para cima, com folhas; p.k crescimento 0..1, p.pega (prendeu alguém), p.alvo (x,y local)
static func _raizes(ci: CanvasItem, t: float, p: Dictionary) -> void:
	if EspMorrowen.raizes_desenho(ci, t, p): return
	var c: Array = PAL["seiva"]; var b: Array = PAL["casca"]
	var k := float(p.get("k", 1.0))
	var angs := [-1.25, -1.05, -0.85, -0.65, -0.45]   # radianos acima do chão, para a frente
	for i in 5:
		var x0 := 14.0 + i * 11.0
		var comp := (58.0 + i * 8.0 - absf(i - 2) * 6.0) * k
		var a: float = -angs[i] - PI * 0.5 + 0.35
		var dirv := Vector2(sin(a) * 0.45, -cos(a)).normalized()
		var prev := Vector2(x0, 2)
		var passos := int(comp / 4.0)
		for s in passos:
			var f := float(s) / maxf(1.0, passos)
			var q := Vector2(x0, 2) + dirv * (s * 4.0) + Vector2(sin(s * 0.7 + i) * 2.0, 0)
			var larg := 4 if f < 0.35 else (3 if f < 0.7 else 1)
			lin(ci, prev, q, T, larg + 2)
			lin(ci, prev, q, b[2] if (s + i) % 4 else b[3], larg)
			if s % 4 == 2:   # folha
				var lf := q + Vector2(3 if i % 2 else -3, -1)
				r(ci, lf.x - 1, lf.y - 1, 3, 2, T); r(ci, lf.x - 1, lf.y - 1, 2, 1, c[2]); px(ci, lf.x + 1, lf.y, c[1])
			prev = q
		# ponta em gancho
		if passos > 2:
			lin(ci, prev, prev + Vector2(-3, -2), T, 3); lin(ci, prev, prev + Vector2(-3, -2), b[3], 1)
	# terra rompida
	for i in 7:
		var x := 10.0 + i * 9.0
		poli(ci, PackedVector2Array([Vector2(x - 3, 1), Vector2(x, -3 - (i % 2) * 2), Vector2(x + 3, 1)]), b[1], T)
	if p.get("pega", false):
		var al: Vector2 = p.get("alvo", Vector2(40, -60))
		for i in 4:
			var y := al.y + 8 - i * 8.0
			lin(ci, Vector2(al.x - 8, y - 3), Vector2(al.x + 8, y + 3), c[3]); lin(ci, Vector2(al.x - 8, y + 3), Vector2(al.x + 8, y - 3), c[2])
		for i in 3: px(ci, al.x - 6 + i * 6, al.y - 20 - fposmod(t * 40.0 + i * 5, 12.0), c[4])

# ================================================================ CALYX
## (18/12, correção) os desenhos novos da Calyx ficam em esp_calyx.gd (as funções abaixo não são mais usadas)
const EspCalyx = preload("res://scripts/esp_calyx.gd")
## agulha-pipeta de vidro com líquido âmbar
static func _agulha(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a: Array = PAL["ambar"]; var v: Array = PAL["vidro"]
	for i in 3: r(ci, -22 - i * 6 - fposmod(t * 80.0, 6.0), -1 + (i % 2) * 2 - 1, 4, 1, Color(a[3], 0.7))   # gotas no rastro
	r(ci, -12, -3, 20, 5, T)              # corpo
	r(ci, -11, -2, 18, 3, v[1])
	r(ci, -11, -2, 18, 1, v[3])
	r(ci, -9, -1, 15, 1, a[2])            # líquido âmbar
	r(ci, -4, -1, 4, 1, a[4])
	r(ci, -15, -4, 3, 7, T); r(ci, -14, -3, 1, 5, v[0])   # êmbolo petróleo
	poli(ci, PackedVector2Array([Vector2(8, -3), Vector2(16, 0), Vector2(8, 2)]), v[2], T)   # ponta
	px(ci, 15, 0, v[4]); px(ci, 10, -1, a[3])

## três frascos voando juntos, girando em degraus
static func _catalisador(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a: Array = PAL["ambar"]; var v: Array = PAL["vidro"]
	var giro := int(t * 10.0)
	for i in 3:
		var ang := TAU * i / 3.0 + giro * 0.5
		var c := Vector2(cos(ang) * 8.0, sin(ang) * 6.0)
		_frasco(ci, c, (giro + i) % 4, a, v)
	for i in 3:   # faíscas entre eles
		var ang := t * 9.0 + i * 2.1
		px(ci, cos(ang) * 4.0, sin(ang) * 3.0, a[4])

static func _frasco(ci: CanvasItem, c: Vector2, rot: int, a: Array, v: Array) -> void:
	# 4 posições: em pé, deitado, de cabeça para baixo, deitado do outro lado
	var horiz := rot % 2 == 1
	var w := 7 if horiz else 5
	var hh := 5 if horiz else 7
	r(ci, c.x - w / 2 - 1, c.y - hh / 2 - 1, w + 2, hh + 2, T)
	r(ci, c.x - w / 2, c.y - hh / 2, w, hh, v[1])
	if horiz: r(ci, c.x - w / 2 + (0 if rot == 1 else 2), c.y - 1, w - 2, 3, a[2])
	else: r(ci, c.x - 2, c.y - hh / 2 + (2 if rot == 0 else 0), 4, hh - 2, a[2])
	px(ci, c.x - 1, c.y - 1, a[4])
	var rolha := Vector2(0, -hh / 2 - 2) if rot == 0 else (Vector2(w / 2 + 1, 0) if rot == 1 else (Vector2(0, hh / 2 + 1) if rot == 2 else Vector2(-w / 2 - 2, 0)))
	r(ci, c.x + rolha.x - 1, c.y + rolha.y, 2, 2, Color8(150, 104, 60))

static func _explosao(ci: CanvasItem, k: float, pal1: String, pal2: String) -> void:
	var a: Array = PAL[pal1]; var v: Array = PAL[pal2]
	var rr := 4.0 + k * 18.0
	for i in 10:
		var ang := TAU * i / 10.0 + h(i) * 0.4
		var d := rr * (0.7 + h(i + 5) * 0.5)
		var q := Vector2(cos(ang) * d, sin(ang) * d * 0.85)
		lin(ci, q * 0.4, q, a[3] if k < 0.5 else a[1], 2 if k < 0.4 else 1)
		px(ci, q.x, q.y, a[4] if k < 0.6 else v[2])
	if k < 0.35:
		poli(ci, PackedVector2Array([Vector2(0, -7), Vector2(6, 0), Vector2(0, 7), Vector2(-6, 0)]), a[4], a[2])
	for i in 5:
		var ang := TAU * i / 5.0 + 0.3
		r(ci, cos(ang) * rr * 1.2, sin(ang) * rr * 1.1 + k * 6.0, 2, 1, v[3])

## gota de luz que volta do oponente para o frasco do cinto (p.de/p.ate: deslocamento local inicial e final)
static func _gota(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var a: Array = PAL["ambar"]
	var ate: Vector2 = p.get("ate", Vector2(-40, 10))
	var q := ate * k + Vector2(0, -sin(k * PI) * 22.0)
	r(ci, q.x - 1, q.y - 2, 3, 4, T)
	r(ci, q.x, q.y - 1, 1, 2, a[3]); px(ci, q.x, q.y - 2, a[4])
	for i in 3:
		var kk := maxf(0.0, k - 0.06 * (i + 1))
		var qq := ate * kk + Vector2(0, -sin(kk * PI) * 22.0)
		px(ci, qq.x, qq.y, a[2] if i == 0 else a[1])

## placa de vidro facetado com veios âmbar crescendo do braço. p.k crescimento, p.racha (0..1), p.some
static func _vidro(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a: Array = PAL["ambar"]; var v: Array = PAL["vidro"]
	var k := float(p.get("k", 1.0))
	var hh := 56.0 * k
	var cx := 16.0
	var pts := PackedVector2Array([Vector2(cx - 4, -24 - hh * 0.5), Vector2(cx + 6, -30 - hh * 0.62), Vector2(cx + 11, -24 - hh * 0.4),
		Vector2(cx + 11, -24 + hh * 0.35), Vector2(cx + 5, -22 + hh * 0.5), Vector2(cx - 4, -24 + hh * 0.38)])
	poli(ci, pts, Color(v[2], 0.55), T)
	# facetas
	lin(ci, pts[0], Vector2(cx + 4, -26), v[3]); lin(ci, pts[2], Vector2(cx + 4, -26), v[3]); lin(ci, pts[4], Vector2(cx + 4, -26), v[1])
	lin(ci, Vector2(cx - 3, -26 - hh * 0.3), Vector2(cx - 3, -26 + hh * 0.2), v[4])
	# veios âmbar
	var vy := -26.0
	for i in 3:
		lin(ci, Vector2(cx - 2, vy - 8 + i * 8), Vector2(cx + 8, vy - 12 + i * 9 + sin(t * 3.0 + i) * 2.0), a[2] if i != 1 else a[3])
	var racha := float(p.get("racha", 0.0))
	if racha > 0.0:
		var o := Vector2(cx + 4, -30)
		for i in 6:
			var ang := TAU * i / 6.0 + 0.4
			var d := 6.0 + racha * 12.0
			lin(ci, o, o + Vector2(cos(ang) * d, sin(ang) * d * 1.6), v[4])
	if int(t * 12.0) % 6 == 0: px(ci, cx + 7, -24 - hh * 0.3, v[4])

## cacos de vidro voando de volta (projétil do revide)
static func _cacos(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a: Array = PAL["ambar"]; var v: Array = PAL["vidro"]
	for i in 7:
		var c := Vector2(-10.0 + i * 4.0 + h(i) * 4.0, -10.0 + h(i + 11) * 20.0)
		var giro := t * (8.0 + i) + i
		var s := 3.0 + h(i + 3) * 2.0
		var pts := PackedVector2Array([c + Vector2(cos(giro), sin(giro)) * s, c + Vector2(cos(giro + 2.3), sin(giro + 2.3)) * s, c + Vector2(cos(giro + 4.1), sin(giro + 4.1)) * s * 0.7])
		poli(ci, pts, v[2] if i % 2 else v[3], T)
		px(ci, c.x, c.y, a[3] if i % 3 == 0 else v[4])
	for i in 3: r(ci, -18 - i * 5, -6 + i * 6, 4, 1, v[3])

# ================================================================ GRAEL
## cúpula de silêncio oval com aro dourado, malha e arcos de som (esp_grael.gd). p.raio, p.ry, p.dur
static func _cupula(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspGrael.desenhar_cupula(ci, t, p)

## sino de bronze gigante com faixa de runas (esp_grael.gd). p.a, p.imp, p.sobe
static func _sino(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspGrael.desenhar_sino(ci, t, p)

## ondas de choque rente ao chão para os dois lados, levantando lascas (esp_grael.gd). p.raio (atual), p.max
static func _sino_onda(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspGrael.desenhar_onda(ci, t, p)

# ================================================================ VESPERA
## pó de mariposa no rastro do mergulho (espiral prata e rosa)
static func _po_mariposa(ci: CanvasItem, k: float, p: Dictionary) -> void:
	var pr: Array = PAL["prata"]; var ind: Array = PAL["indigo"]
	var giro := float(p.get("giro", 0.0))
	for i in 6:
		var ang := giro + TAU * i / 6.0 + k * 3.0
		var d := 3.0 + k * 10.0
		px(ci, cos(ang) * d, sin(ang) * d * 0.7 - k * 4.0, pr[4] if i % 2 else Color8(236, 174, 230))
	if k < 0.5:   # silhueta das asas que fica para trás
		var a := 1.0 - k * 2.0
		poli(ci, PackedVector2Array([Vector2(0, 0), Vector2(-9, -7), Vector2(-7, 1)]), Color(ind[2], a * 0.7), Color(pr[2], a))
		poli(ci, PackedVector2Array([Vector2(0, 0), Vector2(-8, 6), Vector2(-4, 1)]), Color(ind[1], a * 0.7), Color(pr[2], a))

## (18/12) Luz Falsa refeita: gaiola rosa e branca, mariposas maiores com borda prata (scripts/esp_vespera.gd)
static func _lanterna(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspVespera.lanterna(ci, t, p)

# ================================================================ OGRUM
## bigorna de pedra que surge do chão (k = vida)
static func _bigorna(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var b: Array = PAL["basalto"]; var m: Array = PAL["magma"]
	var sobe := minf(1.0, k * 8.0)
	var some := clampf((k - 0.85) / 0.15, 0.0, 1.0)
	var y := (1.0 - sobe) * 22.0 + some * 22.0
	var top := -22.0 + y
	poli(ci, PackedVector2Array([Vector2(-14, 0), Vector2(14, 0), Vector2(9, top + 8), Vector2(-9, top + 8)]), b[2], T)   # pé de pedra
	lin(ci, Vector2(-6, -2), Vector2(-3, top + 10), b[1]); lin(ci, Vector2(5, -3), Vector2(7, top + 12), b[1])           # rachaduras
	poli(ci, PackedVector2Array([Vector2(-12, top + 8), Vector2(12, top + 8), Vector2(15, top + 2), Vector2(24, top + 1), Vector2(15, top),
		Vector2(-14, top), Vector2(-16, top + 4)]), b[3], T)   # topo de ferro com o chifre
	r(ci, -13, top + 1, 27, 1, b[4])
	r(ci, -12, top + 7, 24, 1, m[2] if int(t * 10.0) % 2 else m[1])   # fio de brasa
	r(ci, -18, -1, 36, 2, Color(b[0], 1.0 - some))

static func _faisca_forja(ci: CanvasItem, k: float) -> void:
	var m: Array = PAL["magma"]
	for i in 9:
		var ang := -PI * 0.5 + (h(i) - 0.5) * 2.6
		var d := 3.0 + k * (12.0 + h(i + 4) * 12.0)
		var q := Vector2(cos(ang) * d, sin(ang) * d + k * k * 10.0)
		lin(ci, q * 0.6, q, m[4] if k < 0.3 else m[3])
	if k < 0.4:
		brilho(ci, Vector2.ZERO, 5, m[3], m[4])

static func _vapor(ci: CanvasItem, k: float) -> void:
	var v: Array = PAL["vapor"]
	for i in 8:
		var d := k * (30.0 + i * 6.0)
		var c := Vector2(d, -d * 0.35 - h(i) * 8.0 - k * 10.0)
		var s := int(3 + k * 5 + h(i + 2) * 3)
		var a := 1.0 - k
		r(ci, c.x - s / 2.0, c.y - s / 2.0, s, s, Color(v[1], a))
		r(ci, c.x - s / 2.0 + 1, c.y - s / 2.0, s - 2, s - 2, Color(v[3], a))
		px(ci, c.x, c.y - s / 2.0 + 1, Color(v[4], a))

## placas de basalto com veios de magma sobre o corpo. p.pts = pontos locais (osso -> placa)
static func _basalto(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var b: Array = PAL["basalto"]; var m: Array = PAL["magma"]
	var pts: Array = p.get("pts", [])
	var k := float(p.get("k", 1.0))
	for i in pts.size():
		if float(i) / maxf(1.0, pts.size()) > k: break
		var c: Vector2 = pts[i]
		var s := 8.0 if i < 4 else 6.0
		var pl := PackedVector2Array([c + Vector2(-s, -s * 0.6), c + Vector2(s * 0.2, -s), c + Vector2(s, -s * 0.3), c + Vector2(s * 0.8, s * 0.7), c + Vector2(-s * 0.7, s * 0.8)])
		# placa de pedra com a borda em brasa (pulsa), para se destacar do corpo de rocha do Ogrum
		poli(ci, pl, b[4], m[3] if (int(t * 6.0) + i) % 2 else m[4])
		lin(ci, c + Vector2(-s * 0.5, -s * 0.2), c + Vector2(s * 0.5, s * 0.3), m[2] if (int(t * 8.0) + i) % 3 else m[3])
		lin(ci, c + Vector2(-s * 0.6, s * 0.5), c + Vector2(s * 0.6, s * 0.4), b[2])
		px(ci, c.x - s * 0.4, c.y - s * 0.5, Color.WHITE.lerp(b[4], 0.5))

static func _lascas(ci: CanvasItem, k: float, pal1: String, pal2: String) -> void:
	var a: Array = PAL[pal1]; var b: Array = PAL[pal2]
	for i in 10:
		var ang := TAU * i / 10.0 + h(i)
		var d := 4.0 + k * (18.0 + h(i + 2) * 14.0)
		var c := Vector2(cos(ang) * d, sin(ang) * d * 0.8 + k * k * 18.0)
		var s := 3.0 - k * 1.5
		poli(ci, PackedVector2Array([c + Vector2(-s, 0), c + Vector2(0, -s), c + Vector2(s, s * 0.5)]), a[2] if i % 2 else a[3], T)
		if i % 3 == 0: px(ci, c.x, c.y, b[3])

## cruz de brasa do revide
static func _cruz_brasa(ci: CanvasItem, k: float) -> void:
	var m: Array = PAL["magma"]
	var s := 6.0 + k * 10.0
	var a := 1.0 - k * 0.8
	for d in [Vector2(1, 1), Vector2(1, -1)]:
		lin(ci, -d * s, d * s, Color(T, a), 5)
		lin(ci, -d * s, d * s, Color(m[2], a), 3)
		lin(ci, -d * s * 0.8, d * s * 0.8, Color(m[4], a), 1)
	for i in 6:
		var ang := TAU * i / 6.0 + 0.5
		px(ci, cos(ang) * s * 1.4, sin(ang) * s * 1.4 - k * 6.0, m[3])

# ================================================================ CRYSSE
## (18/12, refeito) Desenhos da Joia de Inverno e do Inverno Sem Fim no tamanho do plano (GIF de conceito),
## julgados a 480x270: floco ~34 px na altura do peito, joia que cobre o corpo todo com cristais na base,
## faixa de gelo grossa com cristas, bloco lapidado nos pés, estacas largas, cacos e neve.
## Os objetos do especial (ObjEsp) não espelham o nó: _crysse_lado() lê o "dir" deles e espelha o desenho.
static func _crysse_lado(ci: CanvasItem) -> float:
	var d = ci.get("dir")
	return -1.0 if d != null and int(d) < 0 else 1.0

static func _crysse_espelhar(ci: CanvasItem) -> void:
	var s := _crysse_lado(ci)
	if s < 0.0: ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2(-1, 1))

static func _crysse_desfaz(ci: CanvasItem) -> void:
	ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## lasca de gelo facetada (losango com metade clara e metade escura e contorno). d = direção do comprimento
static func _crysse_lasca(ci: CanvasItem, c: Vector2, d: Vector2, comp: float, larg: float, g: Array, a := 1.0) -> void:
	var n := Vector2(-d.y, d.x)
	var p0 := c - d * comp * 0.35
	var p1 := c + d * comp * 0.65
	var lado := c + n * larg
	var lado2 := c - n * larg
	poli(ci, PackedVector2Array([p0, lado, p1, lado2]), Color(g[2], a), Color(T, a))
	var luz := n.dot(Vector2(-0.6, -0.8)) > 0.0
	poli(ci, PackedVector2Array([p0, lado if luz else lado2, p1]), Color(g[3], a))
	lin(ci, p0 + d, p1 - d, Color(g[4], a))

## floco de gelo lapidado: seis braços largos e facetados, ramos em losango, miolo hexagonal, rastro de geada
static func _floco(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var g: Array = PAL["gelo"]
	_crysse_espelhar(ci)
	var cresce := clampf(0.35 + t / 0.14, 0.35, 1.0)   # nasce pequeno na ponta da glaive e abre
	var R := 17.0 * cresce
	# rastro de geada para trás (o floco anda para +x)
	for i in 7:
		var x := -R - 2.0 - i * 4.0 - fposmod(t * 60.0, 4.0)
		var y := sin(t * 8.0 + i * 1.9) * (2.0 + i * 0.8)
		var c: Color = g[4] if i < 2 else (g[3] if i < 5 else g[2])
		px(ci, x, y, c)
		if i % 3 == 0: px(ci, x + 1, y - 1, Color(g[3], 0.7))
	var giro := floorf(t * 5.0) * (PI / 9.0)            # gira em degraus (pixel art)
	for i in 6:
		var a := giro + TAU * i / 6.0
		var d := Vector2(cos(a), sin(a))
		var n := Vector2(-d.y, d.x)
		var base := d * 4.0
		var meio := d * (R * 0.58)
		var ponta := d * R
		var larg := maxf(2.0, R * 0.27)
		poli(ci, PackedVector2Array([base + n * larg * 0.6, meio + n * larg, ponta, meio - n * larg, base - n * larg * 0.6]), g[2], T)
		var luz := n.dot(Vector2(-0.6, -0.8)) > 0.0
		var s := 1.0 if luz else -1.0
		poli(ci, PackedVector2Array([base, meio + n * larg * 0.85 * s, ponta]), g[3])
		poli(ci, PackedVector2Array([base, meio - n * larg * 0.85 * s, ponta]), g[1])
		lin(ci, base + d, meio, g[4])
		# ramos laterais em losango (o "lapidado" do plano)
		var rp := d * (R * 0.6)
		for sl in [-1.0, 1.0]:
			var dr: Vector2 = (d * 0.6 + n * sl * 0.8).normalized()
			_crysse_lasca(ci, rp + n * float(sl) * larg * 0.7 + dr * R * 0.12, dr, R * 0.34, maxf(1.2, R * 0.08), g)
		px(ci, ponta.x, ponta.y, g[4])
	# miolo hexagonal com facetas
	var hx := PackedVector2Array()
	for i in 6: hx.append(Vector2(cos(giro + TAU * i / 6.0 + 0.52), sin(giro + TAU * i / 6.0 + 0.52)) * 5.0)
	poli(ci, hx, g[3], T)
	poli(ci, PackedVector2Array([Vector2.ZERO, hx[3], hx[4], hx[5]]), g[4])
	poli(ci, PackedVector2Array([Vector2.ZERO, hx[0], hx[1]]), g[2])
	px(ci, 0, 0, g[4])
	if int(t * 10.0) % 4 == 0: brilho(ci, Vector2(R * 0.45, -R * 0.55), 3, g[4], g[4])
	_crysse_desfaz(ci)

## joia de gelo que prende o alvo: prisma hexagonal largo e alto (passa da cabeça), quase opaco, com cristais
## na base e um floco grande estampado no acerto. Racha no fim do tempo e cai em pedaços. Se o alvo levar um
## golpe dentro da joia, ela some na hora (o estilhaço grande é o "estilhaco_joia" do lutador).
## p.alt (altura do prisma), p.prende (s)
static func _joia_gelo(ci: CanvasItem, t: float, p: Dictionary, _k: float) -> void:
	var g: Array = PAL["gelo"]
	var prende := float(p.get("prende", 0.7))
	var alvo = ci.get("seguir")
	if not p.has("fim"):
		var vivo := alvo != null and is_instance_valid(alvo)
		if vivo and not p.has("vida0"): p["vida0"] = float(alvo.vida)
		var preso: bool = vivo and alvo.estado == "preso" and alvo.preso_tipo == "gelo"
		if t > 0.04 and not preso:
			var mudou_vida: bool = not vivo or absf(float(alvo.vida) - float(p.get("vida0", 0.0))) > 0.5
			if mudou_vida:       # golpe dentro da joia (ou round reiniciado): some, o estilhaço assume
				ci.queue_free(); return
			p["fim"] = t        # o tempo acabou: racha e cai onde estava
			ci.set("seguir", null)
			ci.set("vida", t + 0.34)
	var alt := float(p.get("alt", 118.0))
	var w := 24.0
	var sobe := clampf(t / 0.14, 0.0, 1.0)
	sobe = 1.0 - (1.0 - sobe) * (1.0 - sobe)
	var base_k := clampf(t / 0.09, 0.0, 1.0)
	if p.has("fim"):
		_crysse_joia_cai(ci, t - float(p["fim"]), alt, w, g)
		return
	var hh := alt * sobe
	var omb := maxf(0.0, hh - w * 0.95)       # onde começa a ponta
	var cx := w * 0.12                          # ápice levemente fora do centro (prisma visto de lado)
	var xl := -w; var xm1 := -w * 0.32; var xm2 := w * 0.42; var xr := w
	var a_f := 0.66                             # quase opaco: o corpo aparece só como sombra
	if hh > 2.0:
		# faces verticais
		poli(ci, PackedVector2Array([Vector2(xl, 0), Vector2(xl, -omb), Vector2(xm1, -omb - 3), Vector2(xm1, 0)]), Color(g[2], a_f))
		poli(ci, PackedVector2Array([Vector2(xm1, 0), Vector2(xm1, -omb - 3), Vector2(xm2, -omb - 2), Vector2(xm2, 0)]), Color(g[3], a_f * 0.9))
		poli(ci, PackedVector2Array([Vector2(xm2, 0), Vector2(xm2, -omb - 2), Vector2(xr, -omb), Vector2(xr, 0)]), Color(g[1], a_f))
		# ponta em pirâmide
		var ap := Vector2(cx, -hh)
		poli(ci, PackedVector2Array([Vector2(xl, -omb), ap, Vector2(xm1, -omb - 3)]), Color(g[3], a_f))
		poli(ci, PackedVector2Array([Vector2(xm1, -omb - 3), ap, Vector2(xm2, -omb - 2)]), Color(g[4], a_f * 0.8))
		poli(ci, PackedVector2Array([Vector2(xm2, -omb - 2), ap, Vector2(xr, -omb)]), Color(g[2], a_f))
		# geada pontilhada dentro (textura de gelo)
		pontilhado(ci, int(xm1) + 2, int(-omb * 0.9), int(xm2 - xm1) - 4, int(omb * 0.25), Color(g[4], 0.35), int(t * 8.0) % 2)
		pontilhado(ci, int(xl) + 2, int(-omb * 0.35), int(xm1 - xl) - 3, int(omb * 0.3), Color(g[3], 0.3), 1)
		# arestas: contorno escuro por fora, arestas claras por dentro
		var sil := PackedVector2Array([Vector2(xl, 0), Vector2(xl, -omb), ap, Vector2(xr, -omb), Vector2(xr, 0)])
		for i in sil.size() - 1:
			lin(ci, sil[i], sil[i + 1], T)
		lin(ci, Vector2(xl + 1, -1), Vector2(xl + 1, -omb), g[3])
		lin(ci, Vector2(xm1, -2), Vector2(xm1, -omb - 3), g[4])
		lin(ci, Vector2(xm2, -2), Vector2(xm2, -omb - 2), g[3])
		lin(ci, Vector2(xl + 1, -omb), ap + Vector2(0, 1), g[4])
		lin(ci, Vector2(xm1, -omb - 3), ap, g[4])
		lin(ci, Vector2(xm2, -omb - 2), ap, g[3])
		lin(ci, Vector2(xr - 1, -omb), Vector2(xr - 1, -2), g[2])
		# reflexo diagonal na face clara
		lin(ci, Vector2(xm1 + 3, -omb * 0.55), Vector2(xm1 + 9, -omb * 0.8), g[4], 2)
		lin(ci, Vector2(xm1 + 4, -omb * 0.35), Vector2(xm1 + 8, -omb * 0.47), g[4])
		# brilhos piscando
		for i in 3:
			if (int(t * 9.0) + i) % 3 == 0:
				brilho(ci, Vector2(xl + 6 + i * 14, -omb * (0.3 + 0.22 * i)), 2, g[4], g[4])
	# rachaduras crescendo no fim do tempo
	var trinca := clampf((t - prende * 0.6) / (prende * 0.4), 0.0, 1.0)
	if trinca > 0.0 and hh > 20.0:
		var c0 := Vector2(-2, -alt * 0.5)
		for i in 5:
			var ang := -PI * 0.5 + (i - 2) * 0.9 + h(i + 31) * 0.4
			var d := Vector2(cos(ang) * w * 0.9, sin(ang) * alt * 0.42) * trinca
			var m := c0 + d * 0.5 + Vector2(h(i + 40) * 4.0 - 2.0, 0)
			lin(ci, c0, m, T); lin(ci, m, c0 + d, T)
			lin(ci, c0 + Vector2(1, 0), m + Vector2(1, 0), g[4]); lin(ci, m + Vector2(1, 0), c0 + d + Vector2(1, 0), g[4])
	# cristais na base (nascem antes do prisma)
	var cr := [[-w - 5.0, 30.0, -0.45, 5.0], [-w + 1.0, 20.0, -0.2, 4.0], [-w - 11.0, 14.0, -0.75, 3.5],
		[w + 5.0, 36.0, 0.4, 5.0], [w - 1.0, 22.0, 0.15, 4.0], [w + 12.0, 17.0, 0.7, 3.5]]
	for c in cr:
		var comp: float = c[1] * base_k
		if comp < 2.0: continue
		var d := Vector2(sin(c[2]), -cos(c[2]))
		_crysse_lasca(ci, Vector2(c[0], 0) + d * comp * 0.35, d, comp, c[3], g)
	# floco grande estampado no ponto do acerto (primeiro instante)
	if t < 0.3:
		var kf := t / 0.3
		var ce := Vector2(w * 0.55, -alt * 0.6)   # lado de quem lançou (o alvo olha para a Crysse)
		var rr := 12.0 + kf * 6.0
		var af := 1.0 - kf * kf
		for i in 6:
			var a := TAU * i / 6.0 + 0.26
			var d := Vector2(cos(a), sin(a))
			lin(ci, ce + d * 2.0, ce + d * rr, Color(g[2], af * 0.8), 3)
			lin(ci, ce + d * 2.0, ce + d * rr, Color(g[4], af))
			var rm := ce + d * rr * 0.6
			var n := Vector2(-d.y, d.x)
			lin(ci, rm, rm + (d + n) * 3.0, Color(g[4], af)); lin(ci, rm, rm + (d - n) * 3.0, Color(g[4], af))
		r(ci, ce.x - 2, ce.y - 2, 5, 5, Color(g[4], af))

## a joia que rachou sozinha: pedaços do prisma se soltam e caem, os cristais da base afundam
static func _crysse_joia_cai(ci: CanvasItem, tf: float, alt: float, w: float, g: Array) -> void:
	var k := clampf(tf / 0.34, 0.0, 1.0)
	var a := 1.0 - k * k
	for i in 12:
		var x0 := -w * 0.85 + h(i + 50) * w * 1.7
		var y0 := -alt * (0.08 + 0.85 * h(i + 60))
		var lado := signf(x0 + 0.5) if x0 != 0.0 else 1.0
		var c := Vector2(x0 + lado * (4.0 + h(i + 70) * 14.0) * k, y0 + k * k * 70.0)
		if c.y > -2.0: continue
		var d := Vector2(cos(i * 1.3 + k * 3.0), sin(i * 1.3 + k * 3.0))
		_crysse_lasca(ci, c, d, 6.0 + h(i + 80) * 5.0, 2.5, g, a)
	for i in 4:
		var x := -w - 4.0 + i * (w * 2.0 + 8.0) / 3.0
		var hh := (22.0 - i * 2.0) * (1.0 - k)
		if hh > 2.0: _crysse_lasca(ci, Vector2(x, -hh * 0.35), Vector2(0, -1), hh, 3.5, g, a)

## estilhaço da joia no golpe seguinte: estrela branca grande e cacos do prisma voando (o oponente cai)
static func _estilhaco_joia(ci: CanvasItem, t: float, k: float) -> void:
	var g: Array = PAL["gelo"]
	if t < 0.2:
		var ke := t / 0.2
		var rr := 20.0 + ke * 16.0
		var af := 1.0 - ke * ke * 0.8
		for i in 8:
			var a := TAU * i / 8.0 + 0.2
			var d := Vector2(cos(a), sin(a))
			var n := Vector2(-d.y, d.x)
			var l := rr * (1.0 if i % 2 == 0 else 0.55)
			poli(ci, PackedVector2Array([d * l, n * 4.0, -n * 4.0]), Color(g[3], af), Color(g[2], af))
			lin(ci, Vector2.ZERO, d * (l - 2.0), Color(1, 1, 1, af))
		r(ci, -5, -5, 11, 11, Color(1, 1, 1, af))
	# cacos do prisma: nascem espalhados pela altura do corpo e voam para os lados, caindo
	for i in 18:
		var lado := -1.0 if i % 3 == 0 else 1.0
		var c0 := Vector2((h(i + 1) - 0.5) * 30.0, -40.0 + h(i + 2) * 95.0)
		var vx := lado * (40.0 + h(i + 9) * 120.0)
		var vy := -(30.0 + h(i + 4) * 110.0)
		var c := c0 + Vector2(vx * t, vy * t + 260.0 * t * t)
		if c.y > 68.0: c.y = 68.0 - h(i) * 2.0
		var d := Vector2(cos(i * 1.9 + t * 10.0 * lado), sin(i * 1.9 + t * 10.0 * lado))
		_crysse_lasca(ci, c, d, 8.0 + h(i + 13) * 7.0, 2.5 + h(i + 17), g, 1.0 - k * k)
		if i % 4 == 0: px(ci, c.x + 4, c.y - 3, Color(g[4], 1.0 - k))

## floco que se parte (acertou defendido, sumiu na parede): lascas médias e um clarão
static func _estilhaco_floco(ci: CanvasItem, t: float, k: float) -> void:
	var g: Array = PAL["gelo"]
	if t < 0.08: brilho(ci, Vector2.ZERO, 8, g[4], Color.WHITE)
	for i in 9:
		var ang := TAU * i / 9.0 + h(i + 3)
		var dist := 4.0 + k * (14.0 + h(i + 2) * 16.0)
		var c := Vector2(cos(ang) * dist, sin(ang) * dist * 0.8 + k * k * 20.0)
		_crysse_lasca(ci, c, Vector2(cos(ang), sin(ang)), 6.0 - k * 2.0, 2.0, g, 1.0 - k * 0.6)

## camada de gelo correndo pelo chão: placa grossa com topo claro e cristas lapidadas. p.comp, p.some
static func _inverno(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var g: Array = PAL["gelo"]
	_crysse_espelhar(ci)
	var comp := float(p.get("comp", 30.0))
	var some := float(p.get("some", 0.0))
	var a := 1.0 - some * some
	# placa: 6 px de altura, contorno escuro em cima, topo branco, corpo azul, borda de baixo pontilhada
	r(ci, 2, -6, comp - 2, 1, Color(T, a))
	r(ci, 0, -5, comp, 1, Color(g[4], a))
	r(ci, 0, -4, comp, 2, Color(g[3], a))
	r(ci, 0, -2, comp, 2, Color(g[2], a))
	if some < 0.5: pontilhado(ci, 0, 0, int(comp), 1, Color(g[1], a), 0)
	# brilho correndo na superfície
	for i in 3:
		var x := fposmod(t * 140.0 + i * 37.0, maxf(comp, 1.0))
		r(ci, x, -4, 3, 1, Color(g[4], a))
	# cristas (some uma a uma quando a camada se desfaz)
	var n := int(comp / 8.0)
	for i in n:
		if some > 0.0 and h(i + 17) < some: continue
		var x := 5.0 + i * 8.0 + h(i) * 3.0
		var hh := 6.0 + h(i + 3) * 7.0
		var inc := (h(i + 6) - 0.5) * 3.0
		poli(ci, PackedVector2Array([Vector2(x - 3, -4), Vector2(x + inc, -4 - hh), Vector2(x + 3, -4)]), Color(g[2], a), Color(T, a))
		poli(ci, PackedVector2Array([Vector2(x - 2, -4), Vector2(x + inc, -4 - hh + 1), Vector2(x, -4)]), Color(g[4], a))
		if h(i + 9) > 0.55:   # crista dupla
			var x2 := x + 3.0
			poli(ci, PackedVector2Array([Vector2(x2 - 1, -4), Vector2(x2 + 1, -8 - hh * 0.3), Vector2(x2 + 3, -4)]), Color(g[3], a), Color(T, a))
	# frente: um aglomerado maior, brilhando
	if some < 0.05:
		var f := comp
		poli(ci, PackedVector2Array([Vector2(f - 9, -4), Vector2(f - 5, -16), Vector2(f - 2, -9), Vector2(f + 1, -19), Vector2(f + 4, -8), Vector2(f + 6, -4)]), g[2], T)
		poli(ci, PackedVector2Array([Vector2(f - 8, -5), Vector2(f - 5, -15), Vector2(f - 3, -6)]), g[4])
		poli(ci, PackedVector2Array([Vector2(f - 1, -6), Vector2(f + 1, -18), Vector2(f + 2, -6)]), g[3])
		for i in 3: px(ci, f - 4 - i * 5, -8 - fposmod(t * 30.0 + i * 5, 12.0), g[4])
	_crysse_desfaz(ci)

## bloco de gelo lapidado nos pés, geada subindo pelo corpo e estacas largas rompendo o chão no fim.
## p.alt = altura da cabeça do alvo
static func _bloco_gelo(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var g: Array = PAL["gelo"]
	var sobe := clampf(t / 0.1, 0.0, 1.0)
	var ke := clampf((k - 0.6) / 0.22, 0.0, 1.0)
	# estacas de trás e dos lados (num leque largo), antes do bloco
	if ke > 0.0:
		for e in [[-31.0, 36.0, -0.42], [-21.0, 52.0, -0.24], [21.0, 58.0, 0.24], [32.0, 38.0, 0.44], [-9.0, 46.0, -0.1], [10.0, 50.0, 0.12]]:
			_crysse_estaca(ci, Vector2(e[0], 0), e[1] * ke, e[2], 6.0, g)
	# bloco irregular facetado, mais alto que largo, azul (não branco)
	var s := 0.4 + 0.6 * sobe
	var pts := [Vector2(-21, 0), Vector2(-24, -15), Vector2(-15, -34), Vector2(-3, -44), Vector2(10, -38), Vector2(19, -26), Vector2(23, -10), Vector2(20, 0)]
	var q := PackedVector2Array()
	for v in pts: q.append(Vector2(v.x * (0.8 + 0.2 * sobe), v.y * s))
	var mi := Vector2(-4, -22 * s)
	var cores := [g[2], g[3], g[3], g[2], g[1], g[1], g[1]]
	for i in q.size() - 1:
		poli(ci, PackedVector2Array([mi, q[i], q[i + 1]]), Color(cores[i], 0.9))
	poli(ci, PackedVector2Array([mi, q[q.size() - 1], q[0]]), Color(g[2], 0.9))
	poli(ci, PackedVector2Array([mi, q[2], q[3], mi + Vector2(4, -6 * s)]), Color(g[4], 0.75))   # faceta que pega luz
	for i in q.size():
		lin(ci, q[i], q[(i + 1) % q.size()], T)
	for i in [1, 3, 5]: lin(ci, mi, q[i], g[4] if i < 4 else g[3])
	lin(ci, mi, q[7], g[2])
	lin(ci, q[1] + Vector2(1, 0), q[2] + Vector2(1, 1), g[3])
	pontilhado(ci, -16, int(-12 * s), 12, int(9 * s), Color(g[3], 0.5), 0)
	if int(t * 9.0) % 3 == 0: brilho(ci, Vector2(-7, -36 * s), 2, g[4], g[4])
	# estacas da frente rompendo por cima do bloco
	if ke > 0.0:
		for e in [[-15.0, 40.0, -0.3], [3.0, 54.0, 0.02], [16.0, 34.0, 0.32]]:
			_crysse_estaca(ci, Vector2(e[0], -2), e[1] * clampf(ke * 1.3 - 0.3, 0.0, 1.0), e[2], 5.0, g)
	_crysse_geada_corpo(ci, clampf(k / 0.72, 0.0, 1.0), g)

## estaca de gelo larga e facetada (base b no chão, inclinação ang)
static func _crysse_estaca(ci: CanvasItem, b: Vector2, hh: float, ang: float, larg: float, g: Array) -> void:
	if hh < 2.0: return
	var d := Vector2(sin(ang), -cos(ang))
	var n := Vector2(-d.y, d.x)
	var topo := b + d * hh
	poli(ci, PackedVector2Array([b + n * larg, topo, b - n * larg]), g[2], T)
	poli(ci, PackedVector2Array([b + n * larg * 0.85 * (1.0 if ang < 0.0 else -1.0), topo, b]), g[3])
	lin(ci, b + d * 2.0, topo - d * 3.0, g[4])
	px(ci, topo.x, topo.y + 1, g[4])

## geada subindo pelo corpo do alvo, seguindo os ossos (do bloco até a cabeça, k 0..1)
static func _crysse_geada_corpo(ci: CanvasItem, k: float, g: Array) -> void:
	var alvo = ci.get("seguir")
	if alvo == null or not is_instance_valid(alvo) or not alvo.has_method("posicao_osso"): return
	var n2 := ci as Node2D
	var cad: Array[Vector2] = [Vector2(0, -40)]
	for o in ["pelvis", "spine_01", "spine_03", "neck_01", "head"]:
		var w: Vector2 = alvo.posicao_osso(o)
		cad.append(Vector2((w.x - n2.position.x) * n2.scale.x, w.y - n2.position.y))
	cad[cad.size() - 1] += Vector2(0, -5)
	var tot := 0.0
	for i in cad.size() - 1: tot += cad[i].distance_to(cad[i + 1])
	var falta := tot * (1.0 - (1.0 - k) * (1.0 - k))
	var j := 0
	for i in cad.size() - 1:
		var a: Vector2 = cad[i]; var b: Vector2 = cad[i + 1]
		var l := a.distance_to(b)
		var ate := minf(l, falta)
		var passos := int(ate / 6.0)
		for sp in passos + 1:
			var q := a.lerp(b, (sp * 6.0) / maxf(l, 1.0))
			for sl in [-1.0, 1.0]:
				var x0: float = q.x + sl * (6.0 + h(j * 2 + int(sl) + 40) * 3.0)
				lin(ci, Vector2(x0, q.y), Vector2(x0 + sl * 2.0, q.y - 3.0), Color(g[4], 0.9))
				px(ci, x0 - sl, q.y - 2.0, Color(g[3], 0.8))
			j += 1
		if falta < l:   # frente da geada: cristais serrilhados atravessando o corpo
			var f := a.lerp(b, falta / maxf(l, 1.0))
			for c in 7:
				var x := f.x - 9.0 + c * 3.0
				var y := f.y + h(c + 23) * 4.0 - 2.0
				px(ci, x, y, g[4]); px(ci, x, y - 1, g[3]); px(ci, x - 1, y + 1, Color(g[3], 0.7)); px(ci, x + 1, y + 1, Color(g[3], 0.7))
			return
		falta -= l

## cacos do bloco quando estilhaça (o oponente sobe junto): pedaços grandes subindo e caindo
static func _cacos_gelo(ci: CanvasItem, t: float, k: float) -> void:
	var g: Array = PAL["gelo"]
	if t < 0.1: brilho(ci, Vector2(0, -22), 10, g[4], Color.WHITE)
	for i in 16:
		var lado := -1.0 if i % 2 == 0 else 1.0
		var vx := lado * (20.0 + h(i + 3) * 70.0)
		var vy := -(60.0 + h(i + 7) * 150.0)
		var c := Vector2(vx * t * 1.4, -14.0 - h(i + 11) * 24.0 + vy * t + 300.0 * t * t)
		if c.y > -1.0: c.y = -1.0 - h(i) * 2.0   # pousa no chão
		var d := Vector2(cos(i * 1.7 + t * 12.0 * lado), sin(i * 1.7 + t * 12.0 * lado))
		_crysse_lasca(ci, c, d, 6.0 + h(i + 15) * 7.0, 2.5 + h(i + 19), g, 1.0 - k * k)

## neve caindo depois do Inverno Sem Fim (um nó só, ~30 flocos desenhados)
static func _neve(ci: CanvasItem, t: float, k: float) -> void:
	var g: Array = PAL["gelo"]
	var a := 1.0 if k < 0.65 else (1.0 - k) / 0.35
	for i in 30:
		var vy := 22.0 + h(i + 2) * 18.0
		var x := (h(i) - 0.5) * 260.0 + sin(t * 1.8 + i) * 4.0
		var y := -230.0 + h(i + 5) * 200.0 + vy * t
		if y > -2.0: continue
		if i % 3 == 0:
			px(ci, x, y, Color(g[4], a)); px(ci, x - 1, y, Color(g[3], a * 0.8)); px(ci, x + 1, y, Color(g[3], a * 0.8))
			px(ci, x, y - 1, Color(g[3], a * 0.8)); px(ci, x, y + 1, Color(g[3], a * 0.8))
		else:
			px(ci, x, y, Color(g[4] if i % 2 else g[3], a))

# ================================================================ QUILLON
## mola de latão com quatro voltas que comprime (p.c = compressão 0..1) e solta
static func _mola(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var l: Array = PAL["latao"]; var rb: Array = PAL["rubi"]
	var comp := float(p.get("c", 0.0))
	var some := clampf((k - 0.7) / 0.3, 0.0, 1.0)
	var passo := 6.0 - comp * 3.5 + (1.0 - comp) * 0.0
	var a := 1.0 - some
	r(ci, -12, -2, 24, 3, Color(T, a)); r(ci, -11, -2, 22, 1, Color(l[3], a))    # base
	for i in 4:
		var y := -4.0 - i * passo
		for s in 13:
			var f := float(s) / 12.0
			var x := -10.0 + f * 20.0
			var yy := y - sin(f * PI) * 2.0
			px(ci, x, yy, Color(l[3] if f < 0.5 else l[2], a))
			px(ci, x, yy + 1, Color(T, a * 0.7))
	r(ci, -9, -6 - 4 * passo, 18, 3, Color(T, a)); r(ci, -8, -6 - 4 * passo, 16, 1, Color(rb[2], a))   # prato com rubi

## rastro do florete rubi (corte em meia-lua)
static func _corte_rubi(ci: CanvasItem, k: float) -> void:
	var rb: Array = PAL["rubi"]
	var a := 1.0 - k
	for i in 14:
		var ang := -1.4 + i * 0.2
		var rr := 18.0 + k * 6.0
		var q := Vector2(cos(ang) * rr, sin(ang) * rr)
		var q2 := Vector2(cos(ang) * (rr - 3.0), sin(ang) * (rr - 3.0))
		lin(ci, q2, q, Color(rb[2] if i % 3 else rb[3], a))
	px(ci, cos(1.4) * 18.0, sin(1.4) * 18.0, Color(rb[4], a))

## engrenagens voando no impacto
static func _engrenagens(ci: CanvasItem, k: float) -> void:
	var l: Array = PAL["latao"]
	for i in 4:
		var ang := -PI * 0.5 + (i - 1.5) * 0.7
		var d := 4.0 + k * 24.0
		var c := Vector2(cos(ang) * d, sin(ang) * d + k * k * 26.0)
		var giro := k * 8.0 + i
		r(ci, c.x - 2, c.y - 2, 5, 5, T); r(ci, c.x - 1, c.y - 1, 3, 3, l[2]); px(ci, c.x, c.y, T)
		for j in 6:
			var a := giro + TAU * j / 6.0
			px(ci, c.x + cos(a) * 3.5, c.y + sin(a) * 3.5, l[3])

# ================================================================ THALLOW
## (2ª passada) os desenhos do Thallow ficam em scripts/esp_thallow.gd
const EspThallow := preload("res://scripts/esp_thallow.gd")

## a sombra dele correndo rente ao chão, com os olhos de brasa dourada
static func _sombra_ladrao(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspThallow.sombra(ci, t, p)

## brilho dourado arrancado do estilhaço do oponente, voando para o bolso (p.ate)
static func _brilho_roubo(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	EspThallow.brilho_roubo(ci, t, p, k)

## bolso de sombra: boca escura em redemoinho com a borda costurada em ouro. p.k abertura, p.estado, p.incha
static func _bolso(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspThallow.bolso(ci, t, p)

## o projétil devolvido: tingido de sombra e ouro (p.base: nome do desenho original, se houver)
static func _devolvido(ci: CanvasItem, t: float, p: Dictionary) -> void:
	EspThallow.devolvido(ci, t, p)

# ================================================================ ODRANE
## brilho verde-água no chão onde ele está, por baixo da terra
static func _brilho_abismo(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var c: Array = PAL["abismo"]
	for j in 3:
		var kk := fposmod(t * 3.0 + j * 0.33, 1.0)
		anel_tracejado(ci, Vector2(0, 0), 6.0 + kk * 14.0, 2.0 + kk * 2.0, 12, Color(c[3], 1.0 - kk), t * 2.0)
	r(ci, -5, -1, 10, 1, c[2])
	for i in 3: px(ci, -4 + i * 4, -3 - fposmod(t * 24.0 + i * 3.0, 9.0), c[4])

## mãos das vozes do abismo saindo do chão, agarrando
static func _maos_abismo(ci: CanvasItem, k: float) -> void:
	var c: Array = PAL["abismo"]
	var sobe := minf(1.0, k * 4.0)
	var some := clampf((k - 0.7) / 0.3, 0.0, 1.0)
	var a := 1.0 - some
	for i in 3:
		var x := -12.0 + i * 12.0
		var alt := (34.0 + i % 2 * 10.0) * sobe
		var top := -alt
		r(ci, x - 3, top + 6, 6, alt - 6, Color(T, a * 0.8))
		r(ci, x - 2, top + 6, 4, alt - 6, Color(c[1], a * 0.8))
		r(ci, x - 2, top + 6, 1, alt - 6, Color(c[3], a))
		var fecha := clampf((k - 0.3) * 4.0, 0.0, 1.0)
		for f in 4:   # dedos que se fecham
			var fx := x - 3.0 + f * 2.0
			lin(ci, Vector2(fx, top + 6), Vector2(fx + fecha * (2.0 - f), top - 2 + fecha * 4.0), Color(c[3], a))
		lin(ci, Vector2(x + 3, top + 8), Vector2(x + 6 - fecha * 3.0, top + 3), Color(c[3], a))
	for i in 4: px(ci, -14 + i * 9, -10 - k * 30.0 * h(i), Color(c[4], a))

## âncora de ferro com brilhos verde-água
static func _ancora(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var c: Array = PAL["abismo"]; var f: Array = PAL["basalto"]
	r(ci, -10, -1, 14, 3, T); r(ci, -9, 0, 12, 1, f[3])                  # haste
	r(ci, -10, -5, 3, 11, T); r(ci, -9, -4, 1, 9, f[3])                  # cruzeta
	r(ci, -13, -2, 4, 5, T); r(ci, -12, -1, 2, 3, c[2])                  # argola
	for s in [-1, 1]:   # braços curvos com unhas
		var prev := Vector2(4, 0)
		for i in 6:
			var q := Vector2(4 + i * 1.3, s * (i * 1.4 - i * i * 0.08))
			lin(ci, prev, q, T, 3); lin(ci, prev, q, f[3]); prev = q
		poli(ci, PackedVector2Array([prev, prev + Vector2(4, -s * 1), prev + Vector2(-1, s * 3)]), f[4], T)
	poli(ci, PackedVector2Array([Vector2(4, -3), Vector2(9, 0), Vector2(4, 3)]), f[2], T)
	if int(t * 10.0) % 3 == 0: px(ci, 6, -1, c[4])

# ================================================================ VESSRA
## onda que corre por baixo da areia (monte que ondula)
static func _duna_onda(ci: CanvasItem, t: float, p: Dictionary) -> void:
	preload("res://scripts/esp_vessra.gd").duna_onda(ci, t, p)   # desenho em scripts/esp_vessra.gd

## o Devorador das Dunas irrompendo: placas de quitina, cristais nas costas e mandíbulas em gancho.
## p.fase "funil"|"sobe"|"desce", p.k (0..1 na fase)
static func _devorador(ci: CanvasItem, t: float, p: Dictionary) -> void:
	preload("res://scripts/esp_vessra.gd").devorador(ci, t, p)   # desenho em scripts/esp_vessra.gd

## monte de areia com a ponta da adaga correndo por baixo do piso
static func _monte_areia(ci: CanvasItem, t: float, p: Dictionary) -> void:
	# monte de areia que corre: crista com luz, sombra pontilhada, a ponta da adaga cortando e um rastro de grãos
	var a: Array = PAL["areia"]; var pr: Array = PAL["prata"]
	for s in 29:
		var f := float(s) / 28.0
		var x := -14.0 + f * 28.0
		var y := -sin(f * PI) * (9.0 + sin(t * 20.0 + f * 6.0) * 0.8)
		r(ci, x, y, 1, -y + 1, a[2])
		px(ci, x, y, a[4] if f > 0.35 and f < 0.75 else a[3])
		if f < 0.45 and (s + int(t * 30.0)) % 2 == 0: px(ci, x, y + 3, a[1])
	r(ci, 4, -18, 1, 10, T); px(ci, 4, -18, pr[4]); r(ci, 5, -17, 1, 8, pr[3])   # ponta da adaga
	for i in 7: px(ci, -18 - i * 4 - fposmod(t * 60.0, 4.0), -1 - (i % 3), a[3] if i % 2 else a[2])

## leque de jatos de areia na saída
static func _leque_areia(ci: CanvasItem, k: float) -> void:
	preload("res://scripts/esp_vessra.gd").leque_frente(ci, k)   # desenho em scripts/esp_vessra.gd

## batida no chão (as três batidas do Chamado)
static func _batida(ci: CanvasItem, k: float) -> void:
	var a: Array = PAL["areia"]
	var rr := 4.0 + k * 14.0
	for lado in [-1, 1]:
		for i in 3:
			var x: float = lado * (rr - i * 3.0)
			r(ci, x, -1 - (2 - i), 2, 1, Color(a[3], 1.0 - k))
	for i in 3: px(ci, -2 + i * 2, -6 - k * 8.0, Color(a[4], 1.0 - k))

# ================================================================ ISKRA
## a voz: ondas de runas douradas atravessando a arena
static func _palavra(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var o: Array = PAL["po_ouro"]
	for j in 3:
		var x := -j * 8.0 - fposmod(t * 30.0, 8.0)
		var alt := 28.0 - j * 5.0
		var a := 1.0 - j * 0.28
		for i in 7:
			var f := (float(i) / 6.0 - 0.5) * 2.0
			var y := f * alt
			var xx := x + (1.0 - f * f) * 6.0
			runa(ci, xx - 1, y - 2 - 14.0, i + j + int(t * 8.0), Color(o[3] if j == 0 else o[2], a))
	brilho(ci, Vector2(6, -14), 2 + int(t * 10.0) % 2, o[3], o[4])

## dois ancestrais de pó dourado segurando os ombros do alvo e anéis de runas prendendo o corpo
static func _ancestrais(ci: CanvasItem, t: float, p: Dictionary, k: float) -> void:
	var o: Array = PAL["po_ouro"]
	var alt := float(p.get("alt", 60.0))
	var a := minf(1.0, k * 6.0) * (1.0 - clampf((k - 0.8) / 0.2, 0.0, 1.0))
	for s in [-1, 1]:
		var x: float = s * 18.0
		# silhueta de pó (cabeça, corpo, braço sobre o ombro) em pontilhado
		pontilhado(ci, int(x - 4), int(-alt - 14), 8, 8, Color(o[3], a), int(t * 10.0) % 2)
		pontilhado(ci, int(x - 5), int(-alt - 5), 10, int(alt * 0.7), Color(o[2], a * 0.8), int(t * 10.0 + 1) % 2)
		lin(ci, Vector2(x, -alt), Vector2(s * 7.0, -alt + 4), Color(o[3], a), 2)
		px(ci, x - 1, -alt - 11, Color(o[4], a)); px(ci, x + 1, -alt - 11, Color(o[4], a))
	for j in 2:
		var y := -alt * (0.3 + j * 0.35)
		anel_tracejado(ci, Vector2(0, y), 15.0, 4.0, 12, Color(o[3], a), t * (2.0 if j else -2.0))
		for i in 3: runa(ci, -10 + i * 8, y - 2, i + j * 3 + int(t * 4.0), Color(o[4], a))

static func _rastro_dourado(ci: CanvasItem, k: float) -> void:
	var o: Array = PAL["po_ouro"]
	for i in 5:
		var y := -20.0 - i * 12.0
		r(ci, -24.0 + k * 10.0 - i * 2, y, 18 - i * 2, 1, Color(o[3] if i % 2 else o[2], 1.0 - k))
	for i in 4: px(ci, -10 - i * 6, -30 - h(i) * 40.0, Color(o[4], 1.0 - k))

# ================================================================ DEFESA PERFEITA
## um aro que abre em pé na frente da guarda, com um brilho no meio e quatro riscos curtos: nada parecido com a faísca da defesa comum
static func _defesa_perfeita(ci: CanvasItem, cor: Color, k: float) -> void:
	var a := 1.0 - k * k
	var abre := 1.0 - (1.0 - k) * (1.0 - k)
	var clara := cor.lerp(Color.WHITE, 0.65)
	anel(ci, Vector2.ZERO, 3.0 + abre * 9.0, 8.0 + abre * 24.0, 20, Color(0.05, 0.03, 0.09, a), 0.0, 4)
	anel(ci, Vector2.ZERO, 3.0 + abre * 9.0, 8.0 + abre * 24.0, 20, Color(clara, a), 0.0, 2)
	if k < 0.6: anel(ci, Vector2.ZERO, 1.0 + abre * 5.0, 4.0 + abre * 15.0, 16, Color(cor, a * 0.8), 0.0, 1)
	for i in 4:
		var d := Vector2(0.55 if i % 2 == 0 else -0.55, -1.0 if i < 2 else 1.0)
		lin(ci, d * (10.0 + abre * 20.0), d * (14.0 + abre * 27.0), Color(clara, a), 2 if k < 0.35 else 1)
	brilho(ci, Vector2.ZERO, int(9.0 * (1.0 - k)) + 1, cor, Color.WHITE)
