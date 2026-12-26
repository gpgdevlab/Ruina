extends SceneTree
## Testa as falas de rivalidade da tela de VS (sai com o número de falhas):
##   godot --headless --path . -s res://tools/teste_rivais.gd
var falhas := 0
var ti: Node

func _init() -> void: _rodar.call_deferred()

func ok(nome: String, certo: bool) -> void:
	print(("ok    " if certo else "FALHA ") + nome)
	if not certo: falhas += 1

func abrir(a: String, b: String) -> void:
	ti.cursor[0] = ti.ORDEM.find(a); ti.cursor[1] = ti.ORDEM.find(b); ti._indo = false; ti._abrir_vs()

func _rodar() -> void:
	var MH = load("res://scripts/modo_historia.gd"); var CZ = load("res://scripts/cartaz.gd")
	change_scene_to_file("res://scenes/titulo.tscn")
	for i in 10: await process_frame
	ti = current_scene
	var conta := {}; var pares := {}; var tortos := []
	for r in MH.texto()["rivalidades"]:
		var par: Array = [r["a"], r["b"]]; par.sort()
		if pares.has(par) or r["a"] == r["b"]: tortos.append(par)
		pares[par] = true
		for q in ["a", "b"]:
			conta[r[q]] = conta.get(r[q], 0) + 1
			if not r[q] in ti.ORDEM: tortos.append(r[q])
			if CZ.quebra(CZ.M, r["fala_" + q], 196).size() > 3: tortos.append(r["fala_" + q])   # três linhas é o que cabe no pé da tela
	ok("%d pares, sem repetir, com lutadores que existem e falas que cabem %s" % [pares.size(), tortos], tortos.is_empty())
	var poucos: Array = Array(ti.ORDEM).filter(func(id): return conta.get(id, 0) < 2)
	ok("todo lutador tem pelo menos dois rivais %s" % [poucos], poucos.is_empty())
	var ida: Array = MH.rivalidade("NYRA", "SAEL"); var volta: Array = MH.rivalidade("SAEL", "NYRA")
	ok("trocar de lado não troca quem fala", ida[0]["texto"] == volta[0]["texto"] and ida[0]["lado"] == 0 and volta[0]["lado"] == 1 and volta[1]["lado"] == 0)
	Personagens.treino = false
	abrir("NYRA", "SAEL")
	ok("rivais: o VS espera as duas falas (%.1f s)" % ti.vs_dura, ti.falas.size() == 2 and ti.vs_dura > ti.falas[1]["em"] + 1.0)
	var maior := 0.0
	for p in pares: abrir(p[0], p[1]); maior = maxf(maior, ti.vs_dura)
	ok("a conversa mais longa dura %.1f s" % maior, maior < 8.0)
	abrir("NYRA", "THALLOW")
	ok("quem não é rival vai direto", ti.falas.is_empty() and ti.vs_dura == ti.VS_CURTO)
	Personagens.treino = true; abrir("NYRA", "SAEL")
	ok("no treino não tem conversa", ti.falas.is_empty() and ti.vs_dura == ti.VS_CURTO)
	Personagens.treino = false; abrir("NYRA", "SAEL"); ti.t_estado = 1.0
	for apertada in [true, false]:
		var e := InputEventKey.new(); e.physical_keycode = KEY_ENTER; e.keycode = KEY_ENTER; e.pressed = apertada
		Input.parse_input_event(e); Input.flush_buffered_events()
		for i in 3: await process_frame
	ok("confirmar pula a conversa", not is_instance_valid(ti) or ti._indo)
	print("RIVAIS FALHAS ", falhas); load("res://scripts/memoria.gd").fechar(self, falhas)
