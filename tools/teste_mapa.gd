extends SceneTree
## Testa o mapa de escolha de palco com teclas simuladas (sai com o número de falhas):
##   godot --headless --path . -s res://tools/teste_mapa.gd
var falhas := 0

func _init() -> void: _rodar.call_deferred()

func ok(nome: String, certo: bool) -> void:
	print(("ok    " if certo else "FALHA ") + nome)
	if not certo: falhas += 1

func quadros(n: int) -> void:
	for i in n: await process_frame

func tecla(k: Key) -> void:
	for apertada in [true, false]:
		var e := InputEventKey.new(); e.physical_keycode = k; e.keycode = k; e.pressed = apertada
		Input.parse_input_event(e); Input.flush_buffered_events()
		await quadros(2)

func _rodar() -> void:
	await process_frame   # os autoloads (Som etc.) só existem depois do 1º quadro: por isso os load() ficam aqui
	var cen: Script = load("res://scripts/cenarios.gd"); var pla: Script = load("res://scripts/planetas.gd"); var per: Script = load("res://scripts/personagens.gd")
	var ids: Array = cen.ids(); var vistos := {}
	for p in pla.todos():
		for l in p["lugares"]: vistos[l["id"]] = int(vistos.get(l["id"], 0)) + 1
	ok("os %d palcos estão no mapa, cada um uma vez" % ids.size(), vistos.size() == ids.size() and ids.all(func(i): return vistos.get(i, 0) == 1))
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(pla.ARQ))
	var inexistentes := []
	for p in d["planetas"]:
		for id in p["palcos"]:
			if not ids.has(id): inexistentes.append(id)
	ok("planetas.json só cita palcos que existem %s" % [inexistentes], inexistentes.is_empty())

	var ti = load("res://scenes/titulo.tscn").instantiate(); root.add_child(ti); await quadros(3)
	per.treino = false; ti._mudar_estado("escolha"); await quadros(1); ti.confirmado = [true, true]; ti.p2_entrou = false; ti.historia = false
	ti.estado = "palco"; ti.mapa.reiniciar(); ti._aplicar_visual()
	var m = ti.mapa
	ok("começa no ALEATÓRIO", m.nivel == "sistema" and m.cursor == 0)
	await tecla(KEY_A); ok("A dá a volta até o último planeta", m.cursor == m.planetas.size())
	await tecla(KEY_D); ok("D volta ao ALEATÓRIO", m.cursor == 0)
	var alcancados := {}
	for i in m.planetas.size():
		await tecla(KEY_D); await tecla(KEY_ENTER)
		for k in m.planetas[i]["lugares"].size():
			alcancados[m.palco_marcado()] = true
			if ti.palco_id != m.palco_marcado(): ok("a janela mostra o palco marcado (%s)" % m.palco_marcado(), false)
			await tecla(KEY_D)
		if m.nivel != "planeta" or m.local[i] != 0: ok("dá a volta dentro de " + m.planetas[i]["nome"], false)
		await tecla(KEY_ESCAPE)
		if m.nivel != "sistema" or ti.estado != "palco": ok("ESC sai só do planeta em " + m.planetas[i]["nome"], false)
	ok("dá para chegar em todos pelo teclado (%d)" % alcancados.size(), alcancados.size() == ids.size())
	await tecla(KEY_ENTER); await tecla(KEY_D); var marcado: String = m.palco_marcado()
	await tecla(KEY_ESCAPE); await tecla(KEY_ENTER); ok("o planeta lembra o palco marcado", m.palco_marcado() == marcado)
	await tecla(KEY_ENTER); ok("ENTER no planeta escolhe o palco e vai para o VS", ti.estado == "vs" and cen.escolhido == marcado and ti.palco_id == marcado)
	ti.estado = "palco"; m.reiniciar(); m.cursor = 0; ti._aplicar_visual()
	await tecla(KEY_ENTER); ok("ALEATÓRIO sorteia e vai para o VS", ti.estado == "vs" and ids.has(cen.escolhido))
	ti.estado = "palco"; m.reiniciar(); ti._aplicar_visual()
	await tecla(KEY_ESCAPE); ok("ESC no espaço volta para a escolha de personagem", ti.estado == "escolha" and not m.visible)
	print("FALHAS ", falhas)
	ti.queue_free(); await process_frame
	quit(falhas)
