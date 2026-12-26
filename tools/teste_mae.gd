extends SceneTree
# A MÃE DAS MIL FACES medida na luta: a troca de máscara (folha, estilo e golpes juntos) e as raízes que brotam embaixo do rival.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_mae.gd [-- troca | raizes | alcance]   (sem nada: os três)
var main: Node; var falhas := 0; var a; var b
func _init() -> void: _abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + txt); falhas += 0 if certo else 1
func _anda(n: int) -> void:
	for i in n: await physics_frame
func _poe(xa: float, xb: float) -> void:
	for p in main.projeteis:
		if is_instance_valid(p): p.vivo = false; p.queue_free()
	main.projeteis = []; a.reiniciar(xa); b.reiniciar(xb); a.espera_uso = {}; b.espera_uso = {}; b.congelado = 0.0; a.congelado = 0.0; main.tempo = 99.0; main.painel.reiniciar_vida(); await _anda(22)
func _esp(k: int, forca: String) -> void: a.forca_esp = forca; a._comecar_especial(k)
func _leva(n: int, ate_guarda := false) -> int:      # quantas vezes a vida de b desceu
	var v: float = b.vida; var q := 0
	for i in n:
		await physics_frame
		if b.vida < v: q += 1; v = b.vida
		if ate_guarda and i > 10 and a.estado != "especial": break
	return q
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "MAE"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	_diz(not pe.DADOS["MAE"]["jogavel"] and not "MAE" in pe.ORDEM, "fora da grade de escolha")
	var so := OS.get_cmdline_user_args()
	if so.is_empty() or "troca" in so: await _troca()
	if so.is_empty() or "raizes" in so: await _raizes()
	if so.is_empty() or "alcance" in so: await _alcance()
	print("MAE FALHAS %d" % falhas); quit(falhas)
func _troca() -> void:
	var f = a.get_node("Faces"); var vistos := {}
	for de in 3:
		for forca in ["fraco", "forte"]:
			for d in [58.0, 100.0]:
				await _poe(-60, -60 + d); f.veste(de); a.tocar("idle"); b.position.x = -60.0 + d; await _anda(2); _esp(0, forca); var q: int = await _leva(200, true); var para := (de + (1 if forca == "fraco" else 2)) % 3; vistos[a.estilo["nome"]] = true
				_diz(f.qual == para and a.boneco.folha == f.folhas[para] and q == 1, "máscara %d > %d (%s) a %.0f px: %d acerto, %.0f de dano" % [de, f.qual, a.estilo["nome"], d, q, b.vida_max - b.vida])
				_diz(absf(a.position.y) < 1.0 and a.resiste == 0 and a.estado != "especial", "   voltou ao chão e à guarda (%s, y %.0f)" % [a.estado, a.position.y])
	_diz(vistos.size() == 3, "três estilos: %s" % [vistos.keys()])
	f.veste(0); await _poe(-60, 0); _esp(0, "fraco"); await _anda(10); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); await _anda(60); _diz(f.qual == 1, "fechada, soco fraco não a para")
	f.veste(0); await _poe(-60, 0); _esp(0, "fraco"); await _anda(10); a.receber(b, b.golpes["chute_alto"], a.position + Vector2(0, -60), b.position.x); await _anda(60); _diz(f.qual == 0 and a.resiste == 0, "golpe forte cancela a troca")
	f.veste(2); await _poe(-60, 10); _esp(0, "fraco"); Input.action_press("p2_dir"); var v: float = b.vida; await _leva(200, true); Input.action_release("p2_dir"); _diz(v - b.vida < 40.0, "defendendo: %.0f de dano" % (v - b.vida))
	f.veste(1); await _poe(-200, a.limite_x); b.position.x = b.limite_x; a.position.x = b.limite_x - 60.0; _esp(0, "fraco"); await _leva(200, true); _diz(absf(a.position.x) <= a.limite_x + 1.0 and absf(b.position.x) <= b.limite_x + 1.0, "rival na parede: os dois dentro da arena")
func _raizes() -> void:
	for d in [80.0, 150.0, 240.0]:
		await _poe(-150, -150 + d); b.position.x = -150.0 + d; _esp(1, "fraco"); var q: int = await _leva(110); _diz(q == 1, "uma raiz, rival a %.0f px: %d acerto, %.0f de dano" % [d, q, b.vida_max - b.vida])
	for d in [70.0, 110.0, 160.0]:
		await _poe(-150, -150 + d); b.position.x = -150.0 + d; _esp(1, "forte"); var q: int = await _leva(130); _diz(q >= 1 and b.vida_max - b.vida < 190.0, "três raízes, rival a %.0f px: %d acerto(s), %.0f de dano" % [d, q, b.vida_max - b.vida])
	await _poe(-150, 0); _esp(1, "fraco")
	while main.projeteis.is_empty(): await physics_frame
	await _anda(6); b.position.x += 60.0; _diz((await _leva(90)) == 0, "andar 60 px durante o aviso escapa")
	await _poe(-150, 0); _esp(1, "forte")
	while main.projeteis.is_empty(): await physics_frame
	await _anda(4); a.receber(b, b.golpes["direto"], a.position + Vector2(0, -60), b.position.x); _diz((await _leva(110)) == 0, "bater nela durante o aviso: as raízes não saem")
	await _poe(-150, 0); _esp(1, "fraco"); Input.action_press("p2_dir"); var v: float = b.vida; await _leva(110); Input.action_release("p2_dir"); _diz(v - b.vida < 40.0, "defendendo: %.0f de dano" % (v - b.vida))
	await _anda(60); var sobra := 0
	for p in main.projeteis:
		if is_instance_valid(p) and p.vivo: sobra += 1
	_diz(sobra == 0, "nenhuma raiz sobrou")
func _alcance() -> void:
	var f = a.get_node("Faces")
	for k in 3:
		var ate := {}
		for go in ["jab", "direto", "chute", "chute_alto", "rasteira", "gancho", "soco_baixo"]:
			var d := 40.0
			while d < 150.0:
				await _poe(-80, -80 + d); f.veste(k); b.position.x = -80.0 + d; a._comecar_golpe(go)
				if (await _leva(50)) == 0 and d > 58.0: break
				ate[go] = d; d += 8.0
		_diz(ate.size() == 7 and float(ate["direto"]) > 60.0, "alcance da máscara %d: %s" % [k, ate]); print("      ", ["jab", "direto", "chute", "chute_alto", "rasteira"].map(func(g): return "%s bate no quadro %d" % [g, int(round(a.golpes[g]["ativo"][0] / a.golpes[g]["vel"] / a.golpes[g]["acel"] * 60.0))]))
