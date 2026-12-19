extends SceneTree
# Conta o que a CPU faz numa luta CPU x CPU (golpes, pulos, especiais, defesas, quedas) para calibrar a IA.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/estatistica.gd -- --demo [--sprites=/pasta]
var main: Node; var q := 0
var cont := {}
var ant := {}
func _init():
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	physics_frame.connect(_v)
func _v():
	q += 1
	if q == 1:
		for p in [main.p1, main.p2]:
			p.acertou.connect(func(a, d, dano, pt, def): _c("%s %s" % [d.name, "defendeu" if def else "apanhou"]))
	for p in [main.p1, main.p2]:
		var k: String = p.estado + ("/" + p.golpe_nome if p.golpe_nome != "" else "")
		if ant.get(p.name, "") != k:
			ant[p.name] = k
			if p.estado in ["golpe", "especial", "pulo", "caido", "nocaute"] or p.golpe_nome != "": _c(p.name + " " + k)
	if main.estado == "intro" and main.t_estado < 0.02: _c("round")
	if q > 60 * 240:
		var ks := cont.keys(); ks.sort()
		for k in ks: print("%-28s %d" % [k, cont[k]])
		print("vitorias ", main.vitorias)
		quit()
func _c(k: String): cont[k] = cont.get(k, 0) + 1
