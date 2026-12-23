extends CanvasLayer
class_name LuzEfeitos
## Luz dos especiais, projéteis e faíscas: eles iluminam o cenário, o chão e os lutadores em volta.
## Um lugar só para todos, em quatro passos:
##   1. uma segunda janela olha a MESMA luta, mas enxerga apenas os efeitos (bit CAMADA de visibility_layer)
##   2. shaders/luz_colhe.gdshader resume em blocos quanta luz sai deles e de que cor
##   3. shaders/luz_espalha.gdshader espalha essa luz em volta e no chão, ainda em blocos (leve)
##   4. shaders/luz_efeitos.gdshader derrama tudo na tela, por baixo do HUD, só onde tem luz
## Especial novo não precisa fazer nada: basta nascer na camada de efeitos, como os outros. Só o que é desenhado
## fora dela (preso ao corpo do lutador, por exemplo) pede LuzEfeitos.acender(no).
## A luz do corpo dos lutadores é outra parte: scripts/luz_propria.gd.

const CAMADA := 2                 # quem tem este bit aparece na janela dos efeitos
const BLOCO := 4                  # px da luta em cada bloco de luz colhida

var _luta: Node2D
var _efeitos := SubViewport.new()
var _colhida := SubViewport.new()
var _espalhada := SubViewport.new()
var _espalha := ShaderMaterial.new()

static func ligar(luta: Node2D, efeitos: Node2D) -> void:
	if Particulas.desligado: return
	var l := LuzEfeitos.new(); l._luta = luta; l.name = "LuzEfeitos"; l.layer = 1   # por cima da luta, por baixo do HUD
	luta.visibility_layer |= CAMADA; luta.add_child(l); _marcar(efeitos)

## efeito desenhado fora da camada de efeitos: ele também passa a iluminar
static func acender(n: CanvasItem) -> void:
	_marcar(n)
	# a janela só mostra um nó se todos os pais dele também tiverem o bit
	var pai := n.get_parent() as CanvasItem
	while pai != null: pai.visibility_layer |= CAMADA; pai = pai.get_parent() as CanvasItem

static func _marcar(n: CanvasItem) -> void:
	n.visibility_layer |= CAMADA
	for f in n.get_children():
		if f is CanvasItem: _marcar(f)

func _ready() -> void:
	var tela := get_viewport(); var tam := Vector2i(tela.get_visible_rect().size)
	for j in [_efeitos, _colhida, _espalhada]:
		j.transparent_bg = true; j.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		j.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_efeitos.size = tam; _efeitos.world_2d = tela.world_2d; _efeitos.canvas_cull_mask = CAMADA
	_efeitos.snap_2d_transforms_to_pixel = tela.snap_2d_transforms_to_pixel
	var blocos := Vector2i(ceili(tam.x / float(BLOCO)), ceili(tam.y / float(BLOCO)))
	_colhida.size = blocos; _espalhada.size = blocos
	# uma janela dentro da outra: a de dentro é desenhada antes, então a luz não atrasa nenhum quadro
	_colhida.add_child(_efeitos); _espalhada.add_child(_colhida); add_child(_espalhada)
	var colhe := ShaderMaterial.new(); colhe.shader = preload("res://shaders/luz_colhe.gdshader")
	_colhida.add_child(_quadro(_efeitos, colhe, 1.0 / BLOCO))
	_espalha.shader = preload("res://shaders/luz_espalha.gdshader")
	var e := _quadro(_colhida, _espalha, 1.0); e.texture_filter = CanvasItem.TEXTURE_FILTER_LINEAR; _espalhada.add_child(e)
	var luz := ShaderMaterial.new(); luz.shader = preload("res://shaders/luz_efeitos.gdshader")
	luz.set_shader_parameter("espalhada", _espalhada.get_texture()); luz.set_shader_parameter("encaixe", Vector2(tam) / Vector2(blocos * BLOCO))
	add_child(_quadro(_efeitos, luz, 1.0))
	get_tree().node_added.connect(_entrou)
	RenderingServer.frame_pre_draw.connect(_seguir_camera)

func _exit_tree() -> void:
	RenderingServer.frame_pre_draw.disconnect(_seguir_camera)

## uma janela inteira, passando por um shader
func _quadro(janela: SubViewport, m: ShaderMaterial, escala: float) -> Sprite2D:
	var s := Sprite2D.new(); s.centered = false; s.texture = janela.get_texture(); s.material = m; s.scale = Vector2.ONE * escala
	return s

## a mesma câmera da luta, acertada na hora de desenhar (senão a luz atrasa um quadro no tremor)
func _seguir_camera() -> void:
	var c := get_viewport().canvas_transform
	_efeitos.canvas_transform = c; _espalha.set_shader_parameter("chao", c.origin.y)

## o que nasce dentro de um efeito herda o bit dele
func _entrou(n: Node) -> void:
	var pai := n.get_parent() as CanvasItem
	if n is CanvasItem and pai != null and pai != _luta and not pai is Lutador and pai.visibility_layer & CAMADA: n.visibility_layer |= CAMADA
