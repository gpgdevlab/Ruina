extends Node
# Mede, com o mesmo código de acerto do jogo, até que distância (entre os nós) cada golpe pega contra o mesmo
# lutador parado em pé e agachado, e os tempos em quadros de 60 fps (preparação, ativo, recuperação).
# Uso: godot --headless --path . res://tools/medir_acerto.tscn [-- YSOLDE,MORROWEN]
# (cena, e não -s, para os autoloads Som/Passinho/Skins existirem)
func _ready():
	_medir.call_deferred()

func _lutador(id: String) -> Lutador:
	var l: Lutador = load("res://scripts/lutador.gd").new()
	l.personagem = id
	add_child(l)
	return l

func _medir():
	var args := OS.get_cmdline_user_args()
	var ids: Array = Personagens.ORDEM.duplicate()
	if args.size() > 0 and not args[0].begins_with("--"): ids = Array(args[0].split(","))
	for id in ids:
		var a := _lutador(id); var b := _lutador(id)
		a.position = Vector2.ZERO; a.olhando = 1; a.boneco.olhando = 1
		b.olhando = -1; b.boneco.olhando = -1
		print("== %s" % id)
		for g in ["jab", "direto", "chute", "chute_alto", "soco_baixo", "rasteira"]:
			var d: Dictionary = a.golpes[g]
			var linha := "  %-10s" % g
			for pose in ["idle", "crouch"]:
				b.tocar(pose, 1.0, true); b.boneco.t = 0.3
				b.agachado = pose == "crouch"
				var melhor := 0.0
				a.golpe = d
				a.tocar(d["anim"], d["vel"], true)
				var t: float = d["ativo"][0]
				while t <= d["ativo"][1] + 0.0001:
					a.boneco.t = t
					var sg := a._segmento_golpe(d)
					var dx := 420.0
					while dx >= 50.0:   # 50 px = distância mínima entre os dois
						b.position = Vector2(dx, 0)
						if a.testar_golpe_em(b, d)["folga"] < 0.0:
							melhor = maxf(melhor, dx); break
						dx -= 2.0
					t += 1.0 / 60.0 * d["vel"]
				linha += "  %s=%s" % ["pe" if pose == "idle" else "ag", ("%.2fm" % (melhor / a.ppm)) if melhor > 0.0 else "NUNCA"]
				linha += "(cpu %.2f)" % ((float(d["alcance"]) + b.frente_corpo()) / a.ppm)
			var v: float = d["vel"]
			linha += "   prep=%d ativo=%d recup=%d" % [roundi(d["ativo"][0] / (v * d["acel"]) * 60.0), roundi((d["ativo"][1] - d["ativo"][0]) / v * 60.0), roundi((d["fim"] - d["ativo"][1]) / (v * float(d.get("volta", 1.0))) * 60.0)]
			print(linha)
		for g in ["soco_ar", "chute_ar"]:   # no ar: só a preparação (depois disso o golpe segura até o chão)
			var d: Dictionary = a.golpes[g]
			print("  %-10s  alcance=%.2fm   prep=%d" % [g, float(d["alcance"]) / a.ppm, roundi(d["ativo"][0] / (d["vel"] * d["acel"]) * 60.0)])
		a.queue_free(); b.queue_free()
	get_tree().quit()
