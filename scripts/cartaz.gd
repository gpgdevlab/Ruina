extends RefCounted
## Identidade visual do RUINA: a força de um cartaz de luta (cor chapada, faixa inclinada, letra cortada por um golpe) com as
## cores do Santuário: pôr do sol do lado 1, noite do lado 2, ruínas em silhueta e luz só no que importa. Toda tela desenha com estas peças (const CZ := preload(...)),
## então mudar uma cor ou fonte aqui muda o jogo inteiro. As imagens saem de fonte-blender/modelagem/ui_cartaz.py.

const VERM := Color8(214, 84, 82)        # brasa: perigo e nocaute
const VERM_ESC := Color8(146, 50, 78)
const SOL := Color8(242, 146, 104)       # lado 1: o pôr do sol
const SOL_ESC := Color8(204, 96, 104)
const CRISTAL := Color8(142, 98, 214)    # lado 2 (2P ou CPU): o lilás do Cristal-Mãe
const CRISTAL_ESC := Color8(92, 58, 160)
const ROXO := Color8(74, 42, 140)        # o Rei Sem Coroa
const ROXO_ESC := Color8(46, 24, 96)
const OSSO := Color8(246, 234, 210)      # letra e fios claros
const TINTA := Color8(21, 10, 36)        # a noite das silhuetas
const TINTA2 := Color8(46, 29, 72)       # tinta mais clara: divisórias e fundos sobre a TINTA
const AMA := Color8(255, 200, 115)       # luz do horizonte: destaque
const LUZ := Color8(255, 243, 210)       # a luz que sai do corte
const CINZA := Color8(158, 138, 192)     # texto apagado sobre a TINTA
const FIO := Color8(150, 118, 190)       # fio lilás das molduras
const LADO := [SOL, CRISTAL]
const LADO_ESC := [SOL_ESC, CRISTAL_ESC]
const LADO_LETRA := [TINTA, OSSO]        # cor da letra em cima da cor do lado

# fontes: [arquivo, corpo em que cada ponto da letra cai num pixel da tela, altura da maiúscula]
const P := 0      # Tiny5, 5 px: dicas e legendas
const M := 1      # Jersey 10, 10 px: menus e textos
const G := 2      # Jersey 15, 15 px: nomes
const X := 3      # Jersey 25, 25 px
const XX := 4     # Jersey 25 dobrada, 50 px: nome gigante de fundo, VS
const FONTES := [["tiny5", 8, 5], ["jersey-10", 18, 10], ["jersey-15", 27, 15], ["jersey-25", 41, 25], ["jersey-25", 82, 50]]

const CEUS := [preload("res://assets/ui/ceu_tarde.png"), preload("res://assets/ui/ceu_noite.png")]
const RUINAS := preload("res://assets/ui/ruinas_silhueta.png")

static var _fontes := {}
static var _reticula: Texture2D
static var _letras: Texture2D
static var _ext := []
static var _silhuetas := {}

## fonte pixel sem suavização
static func fonte(caminho: String) -> Font:
	if _fontes.has(caminho): return _fontes[caminho]
	var f: FontFile = load(caminho)
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	f.generate_mipmaps = false
	f.force_autohinter = false
	_fontes[caminho] = f
	return f

static func _f(tipo: int) -> Font:
	return fonte("res://assets/fontes/%s-400.woff2" % FONTES[tipo][0])

static func larg(tipo: int, s: String) -> int:
	return int(_f(tipo).get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, FONTES[tipo][1]).x)

## texto; y = linha de base; lado = -1 (x é a esquerda), 0 (x é o meio) ou 1 (x é a direita); borda = contorno em pixels
static func txt(ci: CanvasItem, tipo: int, x: float, y: float, s: String, cor: Color, lado := -1, contorno := TINTA, borda := 0) -> void:
	var f := _f(tipo); var c: int = FONTES[tipo][1]
	if lado >= 0: x -= larg(tipo, s) / (2 if lado == 0 else 1)
	var p := Vector2(roundf(x), roundf(y))
	for dy in range(-borda, borda + 1):
		for dx in range(-borda, borda + 1):
			# só o anel de fora e os cantos arredondados: o meio fica coberto pela letra
			if maxi(absi(dx), absi(dy)) == borda and borda > 0 and (borda == 1 or absi(dx) + absi(dy) < borda * 2):
				ci.draw_string(f, p + Vector2(dx, dy), s, HORIZONTAL_ALIGNMENT_LEFT, -1, c, contorno)
	ci.draw_string(f, p, s, HORIZONTAL_ALIGNMENT_LEFT, -1, c, cor)

## faixa inclinada; (x, y) = canto de baixo à esquerda do paralelogramo sem a inclinação; inc = quanto o topo anda para a direita
static func faixa(ci: CanvasItem, x: float, y: float, w: float, h: float, cor: Color, inc := 5.0) -> void:
	ci.draw_colored_polygon(PackedVector2Array([Vector2(x + inc, y), Vector2(x + w + inc, y), Vector2(x + w, y + h), Vector2(x, y + h)]), cor)

## etiqueta inclinada com texto dentro; devolve a largura
static func etiqueta(ci: CanvasItem, tipo: int, x: float, y: float, s: String, cor: Color, fundo: Color, lado := -1, folga := 6) -> int:
	var h: int = FONTES[tipo][2] + (6 if tipo == P else 8)
	var w := larg(tipo, s) + folga * 2
	var inc := ceilf(h * 0.35)
	if lado == 0: x -= roundf((w + inc) / 2.0)
	elif lado == 1: x -= w + inc
	faixa(ci, x, y, w, h, fundo, inc)
	txt(ci, tipo, x + folga + int(inc / 2.0), y + h - (3 if tipo == P else 4), s, cor)
	return w

## parte o texto em linhas que cabem na largura
static func quebra(fonte, s: String, larg_max: int) -> PackedStringArray:
	var r := PackedStringArray(); var linha := ""
	for p in s.split(" "):
		if linha != "" and larg(fonte, linha + " " + p) > larg_max: r.append(linha); linha = p
		else: linha = p if linha == "" else linha + " " + p
	r.append(linha)
	return r

## tira de tinta no pé da tela com os comandos
static func dica(ci: CanvasItem, s: String, cor := OSSO) -> void:
	ci.draw_rect(Rect2(0, 260, 480, 10), TINTA)
	txt(ci, P, 240, 267, s, cor, 0)

## degraus de céu que escurecem para baixo, só dentro de r (r = pedaço da tela)
static func reticula(ci: CanvasItem, r: Rect2, cor: Color, desce := 0.0) -> void:
	if not _reticula: _reticula = load("res://assets/ui/reticula.png")
	var o := Rect2(r.position + Vector2(0, desce), r.size)
	ci.draw_texture_rect_region(_reticula, r, o, cor)

## os mesmos degraus recortados num polígono
static func reticula_pol(ci: CanvasItem, pol: PackedVector2Array, cor: Color, desce := 0.0) -> void:
	if not _reticula: _reticula = load("res://assets/ui/reticula.png")
	var uv := PackedVector2Array()
	for v in pol: uv.append((v + Vector2(0, desce)) / Vector2(480, 270))
	ci.draw_colored_polygon(pol, cor, uv, _reticula)

## céu do lado (0 = pôr do sol, 1 = noite) recortado num polígono; tom escurece ou tinge; desce = começa mais perto do horizonte
static func ceu(ci: CanvasItem, pol: PackedVector2Array, lado: int, tom := Color.WHITE, desce := 0.0) -> void:
	var uv := PackedVector2Array()
	for v in pol: uv.append((v + Vector2(0, desce)) / Vector2(480, 270))
	ci.draw_colored_polygon(pol, tom, uv, CEUS[lado])

## as ruínas do Santuário em silhueta; x = esquerda da imagem, pe = altura do chão; pol = só dentro deste pedaço (vazio = inteiras)
static func ruinas(ci: CanvasItem, x: int, pe: int, cor: Color, pol := PackedVector2Array()) -> void:
	var tam := Vector2(RUINAS.get_size()); var o := Vector2(x, pe - tam.y)
	if pol.is_empty():
		ci.draw_texture(RUINAS, o, cor); return
	var uv := PackedVector2Array()
	for v in pol: uv.append((v - o) / tam)
	ci.draw_colored_polygon(pol, cor, uv, RUINAS)

## chão das telas: tinta com um fio de luz no horizonte, que sobe um ponto a cada 30; y = altura na esquerda
static func chao(ci: CanvasItem, y: int, fio := AMA) -> void:
	for x in range(0, 480, 30):
		var yy := y - x / 30
		ci.draw_rect(Rect2(x, yy, 30, 270 - yy), TINTA); ci.draw_rect(Rect2(x, yy, 30, 1), fio)

## painel de tinta com fio lilás
static func painel(ci: CanvasItem, x: int, y: int, w: int, h: int, fio := FIO) -> void:
	ci.draw_rect(Rect2(x - 1, y - 1, w + 2, h + 2), TINTA); ci.draw_rect(Rect2(x, y, w, h), fio); ci.draw_rect(Rect2(x + 1, y + 1, w - 2, h - 2), TINTA)

## tira de céu que atravessa a tela, com um fio de luz em cada borda; ye/yd = topo na esquerda e na direita; ate = até onde já chegou
static func tira(ci: CanvasItem, ye: float, yd: float, alto: float, lado: int, tom := Color.WHITE, desce := 0.0, ate := 480.0) -> void:
	var y1 := lerpf(ye, yd, ate / 480.0)
	for f in [[3, TINTA], [1, LUZ]]:
		ci.draw_colored_polygon(PackedVector2Array([Vector2(0, ye - f[0]), Vector2(ate, y1 - f[0]), Vector2(ate, y1 + alto + f[0]), Vector2(0, ye + alto + f[0])]), f[1])
	ceu(ci, PackedVector2Array([Vector2(0, ye), Vector2(ate, y1), Vector2(ate, y1 + alto), Vector2(0, ye + alto)]), lado, tom, desce)

static func seta(ci: CanvasItem, x: int, y: int, s: int, c: Color) -> void:
	for i in 5: ci.draw_rect(Rect2(x + i * s, y - (4 - i), 1, (4 - i) * 2 + 1), c)

static func quadro(ci: CanvasItem, r: Rect2, n: int, c: Color) -> void:
	ci.draw_rect(Rect2(r.position, Vector2(r.size.x, n)), c); ci.draw_rect(Rect2(r.position.x, r.end.y - n, r.size.x, n), c)
	ci.draw_rect(Rect2(r.position.x, r.position.y + n, n, r.size.y - n * 2), c); ci.draw_rect(Rect2(r.end.x - n, r.position.y + n, n, r.size.y - n * 2), c)

# ---------------------------------------------------------------- letras grandes dos avisos (cortadas por um golpe)
const CHARS := "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,-:ÁÂÃÉÊÍÓÔÕÚÇ"
const CEL := Vector2i(44, 46)
const COLS := 16
const ESPACO := 11

static func _medir_letras() -> void:
	_letras = load("res://assets/ui/letras_cartaz.png")
	var img := _letras.get_image()
	if img.is_compressed(): img.decompress()
	for i in CHARS.length():
		var u := img.get_region(Rect2i(Vector2i(i % COLS, i / COLS) * CEL, CEL)).get_used_rect()
		_ext.append([u.position.x, u.end.x])

static func larg_letras(s: String) -> int:
	if _ext.is_empty(): _medir_letras()
	var x := 0
	for ch in s:
		var i := CHARS.find(ch)
		x += ESPACO if i < 0 else _ext[i][1] - _ext[i][0] + 2
	return x - 2

## y = topo da maiúscula (26 px de altura); golpe = 0..1, quanto a metade de baixo já escorregou;
## desl = quanto cada letra está deslocada na vertical (-999 = ainda não apareceu); esc = ampliação inteira
static func letras(ci: CanvasItem, x: int, y: int, s: String, cor: Color, sombra: Color, golpe := 1.0, desl := PackedInt32Array(), esc := 1) -> void:
	if _ext.is_empty(): _medir_letras()
	var total := larg_letras(s)
	var pecas := []
	var px := 0; var k := 0
	for ch in s:
		var i := CHARS.find(ch)
		if i < 0:
			px += ESPACO; k += 1; continue
		var w: int = _ext[i][1] - _ext[i][0]
		var dy: int = desl[k] if k < desl.size() else 0
		if dy > -900:
			var org := Vector2((i % COLS) * CEL.x + _ext[i][0], (i / COLS) * CEL.y)
			var corte := 29 - int(9.0 * px / maxi(1, total))   # o golpe sobe da esquerda para a direita
			if golpe <= 0.0: pecas.append([Rect2(px, dy - 10, w, CEL.y), Rect2(org, Vector2(w, CEL.y))])
			else:
				pecas.append([Rect2(px, dy - 10, w, corte), Rect2(org, Vector2(w, corte))])
				pecas.append([Rect2(px + int(2.0 * golpe), dy - 10 + corte + int(1.0 * golpe), w, CEL.y - corte), Rect2(org + Vector2(0, corte), Vector2(w, CEL.y - corte))])
		px += w + 2; k += 1
	for passo in ([2, 1, 0] if sombra.a > 0.0 else [0]):
		for p in pecas:
			var r: Rect2 = p[0]
			ci.draw_texture_rect_region(_letras, Rect2(Vector2(x, y) + (r.position + Vector2(passo, passo)) * esc, r.size * esc), p[1], cor if passo == 0 else sombra)

## as mesmas letras, centradas em cx
static func letras_c(ci: CanvasItem, cx: int, y: int, s: String, cor: Color, sombra := TINTA) -> void:
	letras(ci, cx - larg_letras(s) / 2, y, s, cor, sombra)

# ---------------------------------------------------------------- papel recortado
## silhueta branca de uma imagem (para o contorno dos retratos)
static func silhueta(tex: Texture2D) -> Texture2D:
	if _silhuetas.has(tex): return _silhuetas[tex]
	var img := tex.get_image()
	if img.is_compressed(): img.decompress()
	img.convert(Image.FORMAT_RGBA8)
	for y in img.get_height():
		for x in img.get_width(): img.set_pixel(x, y, Color(1, 1, 1, 1.0 if img.get_pixel(x, y).a > 0.5 else 0.0))
	_silhuetas[tex] = ImageTexture.create_from_image(img)
	return _silhuetas[tex]

static var _desenhos := {}
## desenho do lutador (assets/desenhos/<id>_<qual>.png; com skin, <id>_<skin>_<qual>.png; já com contorno); null = não tem. Skin sem desenho mostra o da roupa normal.
## sol e noite: tela VS, com a luz do lado em que ele luta (virado para a direita); fim: tela final, feito das cores do céu e já na posição
static func desenho(id: String, qual: String, skin := "normal") -> Texture2D:
	if skin != "normal":
		var com_skin := desenho(id, skin + "_" + qual)
		if com_skin != null: return com_skin
	var p := "res://assets/desenhos/%s_%s.png" % [id.to_lower(), qual]
	if not _desenhos.has(p): _desenhos[p] = load(p) if ResourceLoader.exists(p) else null   # guardada: textura solta seria liberada antes de o quadro ser desenhado
	return _desenhos[p]

## retrato com contorno de papel; reg = pedaço da imagem, em (x, y), ampliado esc vezes; virado = olhando para a esquerda
static func retrato(ci: CanvasItem, tex: Texture2D, x: int, y: int, reg: Rect2, esc := 1, virado := false, tom := Color.WHITE, borda := 2) -> void:
	if tex == null: return
	var tam := reg.size * esc
	if virado: ci.draw_set_transform(Vector2(x * 2 + tam.x, 0), 0.0, Vector2(-1, 1))
	var sil := silhueta(tex)
	if borda > 0:
		for o in Recorte.anel(borda):
			# o contorno não vaza para baixo do corte do retrato
			var d := Rect2(Vector2(x, y) + o, tam)
			var corta := maxf(0.0, o.y)
			ci.draw_texture_rect_region(sil, Rect2(d.position, d.size - Vector2(0, corta)), Rect2(reg.position, reg.size - Vector2(0, corta / esc)), OSSO * Color(tom, 1.0))
	ci.draw_texture_rect_region(tex, Rect2(Vector2(x, y), tam), reg, tom)
	if virado: ci.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

## contorno de papel de um lutador animado (Sprites.Boneco): entra na árvore antes dele e repete o quadro atual em volta
class Recorte extends Node2D:
	var boneco: Node2D
	var _tex: Texture2D
	var _anel: PackedVector2Array
	func _init(b: Node2D, n := 1, cor := OSSO) -> void:
		boneco = b; _anel = anel(n)
		var m := ShaderMaterial.new(); m.shader = preload("res://shaders/recorte.gdshader")
		m.set_shader_parameter("cor", cor); material = m
	func _process(_dt: float) -> void:
		if is_instance_valid(boneco) and boneco.sprite.texture != _tex: queue_redraw()
	func _draw() -> void:
		if not is_instance_valid(boneco): return
		_tex = boneco.sprite.texture
		if _tex == null: return
		draw_set_transform(Vector2.ZERO, 0.0, Vector2(boneco.scale.x * boneco.olhando, boneco.scale.y))
		for o in _anel: draw_texture(_tex, boneco.sprite.offset + o / boneco.scale.y)

	## pontos do anel de raio n
	static func anel(n: int) -> PackedVector2Array:
		var r := PackedVector2Array()
		for y in range(-n, n + 1):
			for x in range(-n, n + 1):
				var d := Vector2(x, y).length()
				if d <= n + 0.4 and d > n - 1.0: r.append(Vector2(x, y))
		return r
