extends SceneTree
# Os dois especiais do ASTER, medidos na luta: a rota atravessa e corta uma vez, dá para pular a curta e agachar na longa; a marca fica, expira e ele volta para ela solto, no ar e no meio de um golpe.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_aster.gd
var main: Node; var falhas := 0; var a; var b
func _init() -> void: _abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + txt); falhas += 0 if certo else 1
func _anda(n: int) -> void:
	for i in n: await physics_frame
func _poe(xa: float, xb: float) -> void:
	for p in main.projeteis:
		if is_instance_valid(p): p.vivo = false; p.queue_free()
	main.projeteis = []; a.reiniciar(xa); b.reiniciar(xb); a.espera_uso = {}; b.espera_uso = {}; b.congelado = 0.0; a.congelado = 0.0; main.tempo = 99.0; await _anda(22)
func _esp(k: int, forca: String) -> void: a.forca_esp = forca; a._comecar_especial(k)
func _marca(): return load("res://scripts/esp_aster.gd").marca(a)
func _leva(n: int, faz := Callable()) -> int:
	var v: float = b.vida; var c := 0
	for i in n:
		if faz.is_valid(): faz.call(i)
		await physics_frame
		if b.vida < v: c += 1; v = b.vida
	return c
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "ASTER"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	# 1) a rota: sai do outro lado, um corte só, no lugar certo e livre de novo
	for f in [["fraco", 70.0], ["forte", 70.0], ["forte", 150.0]]:
		await _poe(-60, -60 + f[1]); var v: float = b.vida; var bx: float = b.position.x; _esp(0, f[0]); var c := await _leva(75)
		_diz(c == 1 and a.position.x > bx + 20.0, "rota %s a %.0f px: %d corte, %.0f de dano, parou %.0f px depois do lugar dele" % [f[0], f[1], c, v - b.vida, a.position.x - bx]); _diz(a.position.y == 0.0 and not a.oculto and not a.invencivel and a.estado != "especial", "no chão, visível e livre (%s)" % a.estado)
	await _poe(-60, 160); _esp(0, "fraco"); _diz(await _leva(75) == 0, "a curta não chega longe")
	await _poe(-60, 30); _esp(0, "fraco"); _diz(await _leva(75, func(i): b.position.y = -95.0 if i < 60 else 0.0; b.vel = Vector2.ZERO) == 0, "pular a curta escapa")
	# agachado bem no meio da longa, com a animação de agachar
	await _poe(-60, 50); Input.action_press("p2_baixo"); await _anda(14); _esp(0, "forte"); var c2 := await _leva(75); Input.action_release("p2_baixo"); _diz(c2 == 0, "agachar embaixo da longa escapa (%d corte)" % c2)
	await _poe(-60, 130); Input.action_press("p2_baixo"); await _anda(14); _esp(0, "forte"); c2 = await _leva(75); Input.action_release("p2_baixo"); _diz(c2 == 1, "agachar no fim da longa não adianta")
	# 2) a parede: não sai da arena nem termina dentro do rival
	for x in [a.limite_x - 30.0, a.limite_x]:
		await _poe(x - 90.0, x); _esp(0, "forte"); await _anda(80); _diz(absf(a.position.x) <= a.limite_x + 0.5 and absf(a.position.x - b.position.x) > 24.0, "canto: terminou a %.0f px do rival" % absf(a.position.x - b.position.x))
	# 3) apanhou riscando: não sai do lugar
	await _poe(-60, 40); _esp(0, "forte"); await _anda(6); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); await _anda(40); _diz(a.position.x < -40.0 and a.position.y == 0.0 and not a.oculto, "apanhou riscando: a rota morre")
	# 4) a marca: perto e adiante, uma por vez, some sozinha
	for f in ["fraco", "forte"]:
		await _poe(-120, 180); _esp(1, f); await _anda(50); var m = _marca(); _diz(m != null and a.estado != "especial", "marca %s a %.0f px, e ele livre" % [f, m.position.x - a.position.x if m else -1.0])
	await _anda(380); _diz(_marca() == null, "sem uso, a marca some")
	# 5) a volta: solto, corta quem está em cima dela; a marca some e a espera começa
	await _poe(-120, 180); _esp(1, "fraco"); await _anda(50); var mx: float = _marca().position.x; a.position.x = 90.0; b.position.x = mx + 24.0; await _anda(4); var c5 := 0; _esp(1, "forte"); c5 = await _leva(60)
	_diz(c5 == 1 and absf(a.position.x - mx) < 40.0, "voltou para a marca: %d corte, a %.0f px dela" % [c5, absf(a.position.x - mx)]); _diz(_marca() == null and not a.pode_especial(1), "marca gasta, em espera")
	# 6) no ar e no meio de um golpe, com o comando de verdade (botão direto)
	await _poe(-120, 180); _esp(1, "fraco"); await _anda(50); a.position.x = 60.0; a._pular(0); await _anda(14); _diz(a.no_ar(), "(está no ar)"); a._buf = "esp2"; a._buf_t = a._relogio; await _anda(30); _diz(absf(a.position.x + 106.0) < 25.0 and not a.no_ar(), "voltou do ar: x %.0f" % a.position.x)
	await _poe(-120, 180); _esp(1, "fraco"); await _anda(50); a.position.x = 60.0; b.position.x = 110.0; await _anda(3); var v6: float = b.vida; a._comecar_golpe("chute_alto"); var n := 0
	while b.vida == v6 and n < 60: await physics_frame; n += 1
	a._buf = "esp2"; a._buf_t = a._relogio + 0.1; await _anda(40); _diz(b.vida < v6 and a.position.x < -60.0, "no meio do chute forte que encostou: x %.0f" % a.position.x)
	await _poe(-120, 180); a.position.x = 60.0; b.position.x = 110.0; await _anda(3); v6 = b.vida; a._comecar_golpe("chute_alto"); n = 0
	while b.vida == v6 and n < 60: await physics_frame; n += 1
	a._buf = "esp2"; a._buf_t = a._relogio + 0.1; await _anda(8); _diz(a.estado == "golpe", "(sem marca, o chute forte não vira especial)")
	# 7) round novo limpa tudo
	await _poe(-120, 180); _esp(1, "fraco"); await _anda(50); a.reiniciar(-120.0); await _anda(3); _diz(_marca() == null and a.position.y == 0.0, "round novo: sem marca")
	print("ASTER FALHAS %d" % falhas); quit(falhas)
