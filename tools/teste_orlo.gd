extends SceneTree
# Os dois especiais do ORLO, medidos na luta: o pote quebra, prende o rival dentro e estoura; o jarro sobe, engole um golpe (ou projétil) e devolve com a força dele, sozinho se demorar.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_orlo.gd
var main: Node; var falhas := 0; var a; var b; var E
func _init() -> void: _abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + txt); falhas += 0 if certo else 1
func _anda(n: int) -> void:
	for i in n: await physics_frame
func _poe(xa: float, xb: float) -> void:
	for p in main.projeteis:
		if is_instance_valid(p): p.vivo = false; p.queue_free()
	main.projeteis = []; a.armadilha = null; a.reiniciar(xa); b.reiniciar(xb); a.espera_uso = {}; b.espera_uso = {}; b.congelado = 0.0; a.congelado = 0.0; main.tempo = 99.0; await _anda(22)
func _esp(k: int, forca: String) -> void: a.forca_esp = forca; a._comecar_especial(k)
func _leva(n: int, faz := Callable()) -> Array:
	var v: float = b.vida; var v0 := v; var c := 0; var preso := 0
	for i in n:
		if faz.is_valid(): faz.call(i)
		await physics_frame
		if b.estado == "preso": preso += 1
		if b.vida < v: c += 1; v = b.vida
	return [c, v0 - v, preso]
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "ORLO"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true; E = load("res://scripts/esp_orlo.gd")
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	# 1) o pote: fraco perto, forte longe. Prende, treme e estoura: dois danos, rival no chão e solto depois
	for f in [["fraco", 78.0], ["fraco", 100.0], ["forte", 170.0]]:
		await _poe(-90, -90 + f[1]); _esp(0, f[0]); var r := await _leva(110)
		_diz(r[0] == 2 and r[2] > 20 and r[2] < 60, "pote %s a %.0f px: %d danos (%.0f), preso %d quadros" % [f[0], f[1], r[0], r[1], r[2]]); _diz(b.estado != "preso" and b.position.y > -90.0, "solto depois (%s)" % b.estado)
	await _poe(-90, 130); _esp(0, "fraco"); _diz((await _leva(110))[0] == 0, "o fraco não chega longe"); await _poe(-90, -20); _esp(0, "forte"); var perto := await _leva(110); print("      forte colado: ", perto)
	# 2) defendido: só o desgaste, ninguém preso
	await _poe(-90, 0); Input.action_press("p2_dir"); await _anda(3); b.position.x = 5.0; _esp(0, "fraco"); var d := await _leva(100, func(_i): b.position.x = minf(b.position.x, 8.0)); Input.action_release("p2_dir"); _diz(d[2] == 0 and d[1] < 25.0, "defendido: %.0f de dano, preso %d" % [d[1], d[2]])
	# 3) no ar: pega e desce com ele
	await _poe(-90, 0); _esp(0, "fraco"); d = await _leva(120, func(i): if i < 34: b.position.y = -40.0; b.vel = Vector2.ZERO); _diz(d[0] == 2, "no ar: %d danos" % d[0]); await _anda(60); _diz(b.position.y == 0.0, "e ele volta ao chão")
	# 4) apanhou antes de jogar: nada sai
	await _poe(-90, 0); _esp(0, "fraco"); await _anda(4); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); d = await _leva(80); _diz(d[0] == 0 and main.projeteis.is_empty(), "apanhou preparando: nada voa")
	# 5) o jarro sobe batendo, fica, e some sozinho se ninguém bater nele
	await _poe(-90, -44); _esp(1, "fraco"); d = await _leva(60); _diz(d[0] == 1, "subiu debaixo dele: %.0f" % d[1])
	for f in ["fraco", "forte"]:
		await _poe(-150, 200); _esp(1, f); await _anda(60); var j = E.jarro(a); _diz(j != null and a.estado != "especial", "jarro %s a %.0f px" % [f, j.position.x - a.position.x if j else -1.0])
	await _anda(300); _diz(E.jarro(a) == null, "sem uso, ele volta para o chão")
	# 6) engole um golpe do rival: o bruxo não leva nada; devolve mais forte do que vazio
	var tira := []
	for cheio in [false, true]:
		await _poe(-90, 200); _esp(1, "fraco"); await _anda(60); var j = E.jarro(a); a.position.x = j.position.x - 30.0; b.position.x = j.position.x + 36.0; await _anda(2); var va: float = a.vida
		if cheio: b._comecar_golpe("chute_alto"); await _anda(45); _diz(j.cheio and a.vida == va, "engoliu o chute forte (%.0f), o bruxo inteiro" % j.guardado)
		b.position.x = j.position.x + 30.0; _esp(1, "forte"); d = await _leva(45); tira.append(d[1]); _diz(d[0] == 1 and not a.pode_especial(1), "soltou %s: %.0f de dano, em espera" % ["cheio" if cheio else "vazio", d[1]])
	_diz(tira[1] > tira[0] + 30.0, "cheio bate mais (%.0f contra %.0f)" % [tira[1], tira[0]])
	# 7) cheio e esquecido: solta sozinho. E um golpe só: o segundo passa
	await _poe(-90, 200); _esp(1, "fraco"); await _anda(60); var jj = E.jarro(a); a.position.x = jj.position.x - 30.0; b.position.x = jj.position.x + 34.0; await _anda(2); b._comecar_golpe("jab"); await _anda(30); _diz(jj.cheio, "engoliu o jab"); var vv: float = a.vida; b._comecar_golpe("chute_alto"); await _anda(45); _diz(a.vida < vv, "o segundo golpe chega no bruxo")
	b.reiniciar(jj.position.x + 30.0) if is_instance_valid(jj) else null; d = await _leva(130); _diz(d[0] == 1 and E.jarro(a) == null, "cheio e esquecido: soltou sozinho (%.0f)" % d[1])
	# 8) engole projétil (a lança do Kobar)
	await _poe(-90, 120); _esp(1, "fraco"); await _anda(60); jj = E.jarro(a); a.position.x = jj.position.x - 40.0; vv = a.vida; b.forca_esp = "forte"; b._comecar_especial(0); await _anda(70); print("      lança: cheio %s, bruxo perdeu %.0f" % [is_instance_valid(jj) and jj.cheio, vv - a.vida]); _diz(vv == a.vida, "a lança não chegou no bruxo")
	# 9) round novo limpa; agarrão não é engolido
	await _poe(-90, 200); _esp(1, "fraco"); await _anda(60); a.reiniciar(-120.0); await _anda(3); _diz(a.estado != "especial", "round novo")
	# 10) a cabeçada (soco forte) pega de perto e de longe, em pé
	for x in [36.0, 60.0, 82.0]:
		await _poe(-90, -90 + x); a._comecar_golpe("direto"); d = await _leva(40); _diz(d[0] == 1, "cabeçada a %.0f px" % x)
	for sk in ["", "skins/chaleira/", "skins/queda/"]:      # o ponto que bate tem que existir em todos os quadros das três roupas
		var js: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://assets/orlo/pixel/%sorlo%s.json" % [sk, "_bicho" if sk else ""])); var sem := 0
		for ac in js["animacoes"].values():
			for q in ac["quadros"]: sem += 0 if q["ossos"].has("testa") else 1
		_diz(sem == 0, "testa em todos os quadros (%s)" % (sk if sk else "normal"))
	print("ORLO FALHAS %d" % falhas); quit(falhas)
