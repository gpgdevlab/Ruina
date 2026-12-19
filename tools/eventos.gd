extends SceneTree
# Roda a luta CPU x CPU sem tela e imprime quando o estado/aviso muda (pra escolher tempos de captura).
# Uso: godot --headless --path . -s tools/eventos.gd -- --demo [--roteiro=...] [--vida=N]
var main: Node; var q := 0; var ultimo := ""
func _init():
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	physics_frame.connect(_v)
func _v():
	q += 1
	var e: String = "%s '%s' %s p1=%s(%.0f) p2=%s(%.0f)" % [main.estado, main.aviso_atual, main.vitorias,
		main.p1.estado, main.p1.vida, main.p2.estado, main.p2.vida]
	if e != ultimo: print("t=%.2f %s" % [q / 60.0, e]); ultimo = e
	if q > 60 * 150: quit()
