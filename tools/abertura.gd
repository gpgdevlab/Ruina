## Desenha a tela de carregamento (assets/ui/abertura.png) com as mesmas peças do título, para o nome cair em cima dela.
## Uso: godot --path . --rendering-driver opengl3 -s res://tools/abertura.gd
extends SceneTree
const CZ := preload("res://scripts/cartaz.gd")
var n := 0
var sv: SubViewport
func _initialize() -> void:
	sv = SubViewport.new(); sv.size = Vector2i(480, 270); sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	sv.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	root.add_child(sv)
	var c := Node2D.new(); c.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; sv.add_child(c)
	c.draw.connect(func():
		CZ.ceu(c, PackedVector2Array([Vector2.ZERO, Vector2(480, 0), Vector2(480, 270), Vector2(0, 270)]), 0)
		CZ.ruinas(c, -150, 214, Color8(29, 15, 51))
		CZ.chao(c, 212)
		CZ.txt(c, CZ.P, 240, 242, "CARREGANDO", CZ.OSSO, 0))
func _process(_d: float) -> bool:
	n += 1
	if n < 6: return false
	sv.get_texture().get_image().save_png("res://assets/ui/abertura.png"); return true
