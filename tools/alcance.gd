extends SceneTree
# Mostra as janelas de acerto medidas no JSON dos sprites pixel (as mesmas que o jogo usa) e o alcance
# (metros e px) do osso de cada golpe, além de quais ações estão faltando (e o substituto em uso).
# Uso: godot --headless --path . -s tools/alcance.gd -- MORROWEN [--sprites=/pasta]
func _init():
	process_frame.connect(_medir, CONNECT_ONE_SHOT)

func _medir():
	var args := OS.get_cmdline_user_args()
	var id: String = args[0] if args.size() > 0 and not args[0].begins_with("--") else "YSOLDE"
	var l: Lutador = load("res://scripts/lutador.gd").new()
	l.personagem = id
	root.add_child(l)
	var f: Dictionary = l.boneco.folha
	print("== %s  ppm=%.0f fps=%.0f" % [id, f["ppm"], f["fps"]])
	for acao in ["idle", "walk_fwd", "walk_back", "crouch", "crouch_down", "crouch_block", "crouch_punch",
			"crouch_kick", "jump", "jump_kick", "jump_punch", "special", "knockdown", "getup", "intro", "victory"]:
		var r := Sprites.resolver(f, acao)
		if r != acao: print("  falta %-13s -> usando %s" % [acao, r])
	for g in l.golpes:
		var d: Dictionary = l.golpes[g]
		var a: Dictionary = l.boneco.anim_de(d["anim"])
		var m := Sprites.medir_golpe(a, d["ossos"])
		print("  %-10s anim=%-12s osso=%-7s ativo=[%.3f, %.3f] fim=%.3f (anim %.2fs, vel %.2f) alcance=%.2fm=%dpx" % [
			g, a.get("nome", "?"), d["osso"], d["ativo"][0], d["ativo"][1], d["fim"], a.get("duracao", 0.0),
			d["vel"], m.get("alcance", 0.0), int(m.get("alcance", 0.0) * f["ppm"])])
	print("  especial: lança em t=%.3f (anim %s)" % [l.t_lancar, l.boneco.anim_de("special").get("nome", "?")])
	print("  queda: ", l.queda)
	quit()
