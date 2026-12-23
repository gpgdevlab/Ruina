extends CanvasLayer
class_name LuzEfeitos
## Luz dos especiais, projéteis e faíscas: eles iluminam o cenário, o chão e os lutadores em volta.
## Um lugar só para todos, em três passos:
##   1. uma segunda janela olha a MESMA luta, mas enxerga apenas os efeitos (bit CAMADA de visibility_layer)
##   2. shaders/luz_colhe.gdshader resume em blocos quanta luz sai deles e de que cor
##   3. shaders/luz_efeitos.gdshader derrama essa luz na tela, por baixo do HUD
## Especial novo não precisa fazer nada: basta nascer na camada de efeitos, como os outros. Só o que é desenhado
## fora dela (preso ao corpo do lutador, por exemplo) pede LuzEfeitos.acender(no).
## A luz do corpo dos lutadores é outra parte: scripts/luz_propria.gd.

const CAMADA := 2                 # quem tem este bit aparece na janela dos efeitos
const BLOCO := 4                  # px da luta em cada bloco de luz colhida

var _luta: Node2D
var _efeitos := SubViewport.new()
var _colhida := SubViewport.new()
var _luz := ShaderMaterial.new()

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
	for j in [_efeitos, _colhida]:
		j.transparent_bg = true; j.render_target_update_mode = SubViewport.UPDATE_ALWAYS
		j.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	_efeitos.size = tam; _efeitos.world_2d = tela.world_2d; _efeitos.canvas_cull_mask = CAMADA
	_efeitos.snap_2d_transforms_to_pixel = tela.snap_2d_transforms_to_pixel
	_colhida.size = Vector2i(ceili(tam.x / float(BLOCO)), ceili(tam.y / float(BLOCO)))
	_colhida.add_child(_efeitos); add_child(_colhida)      # janela dentro da outra: desenhada antes dela, sem atraso
	var resumo := ShaderMaterial.new(); resumo.shader = preload("res://shaders/luz_colhe.gdshader")
	_colhida.add_child(_quadro(resumo, 1.0 / BLOCO))
	_luz.shader = preload("res://shaders/luz_efeitos.gdshader"); _luz.set_shader_parameter("colhida", _colhida.get_texture())
	add_child(_quadro(_luz, 1.0))
	get_tree().node_added.connect(_entrou)
	RenderingServer.frame_pre_draw.connect(_seguir_camera)

func _exit_tree() -> void:
	RenderingServer.frame_pre_draw.disconnect(_seguir_camera)

## a janela dos efeitos inteira, passando por um shader
func _quadro(m: ShaderMaterial, escala: float) -> Sprite2D:
	var s := Sprite2D.new(); s.centered = false; s.texture = _efeitos.get_texture(); s.material = m; s.scale = Vector2.ONE * escala
	return s

## a mesma câmera da luta, acertada na hora de desenhar (senão a luz atrasa um quadro no tremor)
func _seguir_camera() -> void:
	var c := get_viewport().canvas_transform
	_efeitos.canvas_transform = c; _luz.set_shader_parameter("chao", c.origin.y)

## o que nasce dentro de um efeito herda o bit dele
func _entrou(n: Node) -> void:
	var pai := n.get_parent() as CanvasItem
	if n is CanvasItem and pai != null and pai != _luta and not pai is Lutador and pai.visibility_layer & CAMADA: n.visibility_layer |= CAMADA
