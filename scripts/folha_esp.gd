extends RefCounted
class_name FolhaEsp
## Desenha os efeitos modelados dos especiais (efeitos.png + efeitos.json de cada lutador, feitos em fonte-blender/animacao/especiais).
## Um lugar só para todos: quadro solto, quadro cortado por altura e "tira" (desenho reto que se dobra por uma curva: raiz, braço).

static var _guarda := {}   # "res://assets/morrowen/pixel/efeitos.png" -> [textura, medidas]

static func _de(quem: String) -> Array:
	var c := "res://assets/%s/pixel/efeitos.png" % quem
	if not _guarda.has(c): _guarda[c] = [load(c), JSON.parse_string(FileAccess.get_file_as_string(c.replace(".png", ".json")))]
	return _guarda[c]

## lê a folha antes da luta, para não travar no meio do primeiro especial (Odrane cuida das suas, que mudam com a roupa)
static func preparar(id: String) -> void:
	if id != "ODRANE" and ResourceLoader.exists("res://assets/%s/pixel/efeitos.png" % id.to_lower()): _de(id.to_lower())

static func tem(quem: String, nome: String) -> bool: return (_de(quem)[1] as Dictionary).has(nome)

## [x, y, largura, altura, origem x, origem y] do quadro; laço dá a volta, o resto para no último
static func medida(quem: String, nome: String, i := 0) -> Array:
	var an: Dictionary = _de(quem)[1][nome]; var qs: Array = an["quadros"]
	return qs[posmod(i, qs.size()) if an["loop"] else clampi(i, 0, qs.size() - 1)]

## quadro com a origem em "onde". y0..y1: só essas linhas (contadas a partir de "onde"), para nascer do chão ou se desfazer.
## antes: a transformação que já estava ligada no nó (espelho), para voltar a ela depois de girar
static func quadro(ci: CanvasItem, quem: String, nome: String, i: int, onde: Vector2, cor := Color.WHITE, y0 := -INF, y1 := INF,
		giro := 0.0, escala := Vector2.ONE, antes := Transform2D.IDENTITY) -> void:
	var q := medida(quem, nome, i)
	var de := Rect2(q[0], q[1], q[2], q[3]); var em := Vector2(-q[4], -q[5])
	var corta := maxf(0.0, ceilf(y0 - em.y)); em.y += corta; de.position.y += corta
	de.size.y = minf(de.size.y - corta, floorf(y1 - em.y))
	if de.size.y <= 0.0: return
	var solto := giro != 0.0 or escala != Vector2.ONE
	if solto: ci.draw_set_transform_matrix(antes * Transform2D(giro, escala, 0.0, onde.round())); onde = Vector2.ZERO
	ci.draw_texture_rect_region(_de(quem)[0], Rect2(onde.round() + em, de.size), de, cor)
	if solto: ci.draw_set_transform_matrix(antes)

## dobra o desenho em pé pela linha "pts" (do pé para a ponta). alt[j]: que altura do desenho cai no ponto j. larg: escala da largura
static func tira(ci: CanvasItem, quem: String, nome: String, pts: PackedVector2Array, alt: PackedFloat32Array, cor := Color.WHITE,
		larg := 1.0, vira := false) -> void:
	var n := pts.size()
	if n < 2: return
	var q := medida(quem, nome); var tex: Texture2D = _de(quem)[0]; var tam := tex.get_size()
	var u0 := float(q[0]) / tam.x; var u1 := float(q[0] + q[2]) / tam.x; var esq := float(q[4]) * larg; var dirt := float(q[2] - q[4]) * larg
	if vira: var troca := u0; u0 = u1; u1 = troca; troca = esq; esq = dirt; dirt = troca
	var pa := Vector2.ZERO; var pb := Vector2.ZERO; var va := 0.0
	for j in n:
		var d := (pts[mini(j + 1, n - 1)] - pts[maxi(j - 1, 0)]).normalized(); var lado := Vector2(-d.y, d.x)
		var a := pts[j] - lado * esq; var b := pts[j] + lado * dirt
		var v := (float(q[1]) + clampf(float(q[5]) - alt[j], 0.0, float(q[3]))) / tam.y
		if j > 0: ci.draw_primitive(PackedVector2Array([pa, pb, b, a]), PackedColorArray([cor, cor, cor, cor]),
			PackedVector2Array([Vector2(u0, va), Vector2(u1, va), Vector2(u1, v), Vector2(u0, v)]), tex)
		pa = a; pb = b; va = v
