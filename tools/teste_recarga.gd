extends SceneTree
# Confere a recarga dos especiais com entrada humana simulada, sem tela: o mesmo especial não repete antes da hora (e o placar avisa),
# volta a sair depois, e o outro continua livre.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_recarga.gd -- THOR
const TECLA := {4: ["p1_esq"], 1: ["p1_esq", "p1_baixo"], 2: ["p1_baixo"], 3: ["p1_baixo", "p1_dir"], 6: ["p1_dir"], 5: []}
const CAMINHO := {"hcf": [4, 1, 2, 3, 6], "qcb": [2, 1, 4], "qcf": [2, 3, 6], "dp": [6, 2, 3], "dd": [2, 5, 2]}
var main: Node; var id := "THOR"; var falhas := 0
func _init() -> void:
	for a in OS.get_cmdline_user_args(): id = a
	_abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + id + ": " + txt); falhas += 0 if certo else 1
func _pede(k: int) -> Array:     # [saiu, placar avisou]
	var e: Dictionary = main.p1.especiais[k]; var avisou := false
	for d in CAMINHO[e["comando"]]:
		for t in ["p1_esq", "p1_dir", "p1_baixo"]:
			if t in TECLA[d]: Input.action_press(t)
			else: Input.action_release(t)
		for i in 4: await physics_frame
	var bt := "p1_direto" if e["botao"] == "P" else "p1_chute_alto"; Input.action_press(bt); var saiu := false
	for i in 14:
		await physics_frame
		if main.p1.recargas()[k][1]: avisou = true
		if main.p1.estado == "especial" and main.p1.esp["nome"] == e["nome"]: saiu = true; break
	for t in ["p1_esq", "p1_dir", "p1_baixo", bt]: Input.action_release(t)
	return [saiu, avisou]
func _livre() -> void:
	for i in 400:
		await physics_frame
		main.p2.vida = main.p2.vida_max; main.tempo = 99.0
		if main.p1.estado in ["livre", "idle", "parado", "andando"] or (main.p1.estado != "especial" and main.p1.estado != "golpe"): return
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = id; pe.p2 = "CASSIO" if id != "CASSIO" else "ROMA"; pe.p1_humano = true; pe.p2_humano = false
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	for k in 2:
		main.p1.reiniciar(-150.0); main.p2.reiniciar(150.0); main.p2.ia.roteiro = ["parado"]; main.p2.ia._passo = -1
		for i in 8: await physics_frame
		_diz((await _pede(k))[0], "especial %d sai" % (k + 1)); await _livre()
		if main.p1.especiais[k]["tipo"] == "kobar_lanca":     # a lança cravada é a exceção: o mesmo comando leva ele até ela na hora
			_diz(main.p1.has_meta("lanca"), "a lança ficou no chão"); var de: float = main.p1.position.x
			_diz((await _pede(k))[0], "repetir com a lança cravada sai"); await _livre()
			_diz(absf(main.p1.position.x - de) > 40.0 and not main.p1.has_meta("lanca") and not main.p1.has_meta("com_arma"), "ele foi até a lança e pegou de volta")
		if float(main.p1.espera_uso.get(k, 0.0)) > 0.5:      # golpe comprido pode terminar já quase recarregado
			var r: Array = await _pede(k); _diz(not r[0], "repetir na hora não sai"); _diz(r[1], "o placar avisa que ainda recarrega"); await _livre()
		_diz(float(main.p1.espera_uso.get(1 - k, 0.0)) <= 0.0, "o outro especial continua livre")
		for i in 60 * 12:
			if float(main.p1.espera_uso.get(k, 0.0)) <= 0.0: break
			await physics_frame
		for i in 30: await physics_frame
		main.p1.reiniciar(-150.0); main.p2.reiniciar(150.0)
		for i in 8: await physics_frame
		_diz((await _pede(k))[0], "volta a sair depois de recarregar"); await _livre()
	print("FALHAS %d" % falhas); quit(falhas)
