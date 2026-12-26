extends SceneTree
# Os dois especiais da TILDE, medidos na luta: o traço fica parado sem machucar, corta uma vez só no tempo certo e borra se ela apanhar; a marca aprende o último golpe, dá ele de novo e avisa como defender.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_tilde.gd
var main: Node; var falhas := 0; var a; var b; var E
func _init() -> void: _abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + txt); falhas += 0 if certo else 1
func _anda(n: int) -> void:
	for i in n: await physics_frame
func _solta() -> void:
	for t in ["p2_dir", "p2_esq", "p2_baixo"]: Input.action_release(t)
func _poe(xa: float, xb: float) -> void:
	_solta()
	for p in main.projeteis:
		if is_instance_valid(p): p.vivo = false; p.queue_free()
	var m = E.marca(a)
	if m: m.queue_free(); a.remove_meta("tilde_marca")
	main.projeteis = []; a.armadilha = null; a.reiniciar(xa); b.reiniciar(xb); a.espera_uso = {}; b.espera_uso = {}; b.congelado = 0.0; a.congelado = 0.0; main.tempo = 99.0; await _anda(22)
func _esp(k: int, forca: String) -> void: a.forca_esp = forca; a._comecar_especial(k)
## [quantos danos, dano somado, quadro do primeiro]
func _leva(n: int, faz := Callable()) -> Array:
	var v: float = b.vida; var v0 := v; var c := 0; var q := -1
	for i in n:
		if faz.is_valid(): faz.call(i)
		await physics_frame
		if b.vida < v: c += 1; v = b.vida; q = i if q < 0 else q
	return [c, v0 - v, q]
func _marca_nele(x := 44.0) -> bool:
	await _poe(-60, -60 + x); _esp(1, "forte"); await _anda(30); return E.marca(a) != null
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "TILDE"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true; E = load("res://scripts/esp_tilde.gd")
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2; var d: Array
	# 1) o traço: não machuca enquanto seca, corta uma vez, e o fraco vem antes do forte
	var quando := {}
	for f in [["fraco", 60.0], ["fraco", 84.0], ["forte", 70.0], ["forte", 120.0], ["forte", 190.0]]:
		await _poe(-90, -90 + f[1]); _esp(0, f[0]); d = await _leva(130); quando[f[0]] = d[2]
		_diz(d[0] == 1 and d[2] > 40, "traço %s a %.0f px: %d corte de %.0f no quadro %d" % [f[0], f[1], d[0], d[1], d[2]])
	_diz(quando["fraco"] + 15 < quando["forte"], "o fraco corta antes (%d contra %d)" % [quando["fraco"], quando["forte"]])
	await _poe(-90, 60); _esp(0, "fraco"); d = await _leva(130); _diz(d[0] == 0, "o fraco não chega longe"); _diz(main.projeteis.is_empty(), "e some sozinho")
	# 2) dá para sair: quem atravessa antes do corte não leva nada
	await _poe(-90, -20); _esp(0, "fraco"); d = await _leva(120, func(i): if i > 34: b.position.x = 90.0); _diz(d[0] == 0, "saiu antes do corte: nada")
	# 3) defendido: só o desgaste
	await _poe(-90, 0); Input.action_press("p2_dir"); await _anda(3); _esp(0, "forte"); d = await _leva(120, func(_i): b.position.x = minf(b.position.x, 6.0)); _solta(); _diz(d[0] == 1 and d[1] < 15.0, "defendido: %.0f" % d[1])
	# 4) apanhou enquanto secava: borra. E um só por vez
	await _poe(-90, 0); _esp(0, "forte"); await _anda(45); _diz(is_instance_valid(a.armadilha) and a.armadilha.fase == "seca", "parado, secando"); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); d = await _leva(100); _diz(d[0] == 0, "apanhou: o traço borra")
	# 5) os golpes dela funcionam com o traço no ar: empurrar o rival para dentro dele
	await _poe(-90, -40); _esp(0, "fraco"); await _anda(44); _diz(a.estado != "especial" and a.armadilha.fase == "seca", "livre antes do corte (estado %s)" % a.estado)
	# 6) a marca pega de perto, não de longe, e não gruda em quem defendeu
	_diz(await _marca_nele(), "marcou a 44 px"); _diz(await _marca_nele(66.0), "marcou a 66 px"); _diz(not await _marca_nele(130.0), "a 130 px não chega")
	await _poe(-60, -16); Input.action_press("p2_dir"); await _anda(3); b.position.x = -16.0; _esp(1, "forte"); await _anda(30); _solta(); _diz(E.marca(a) == null, "defendida: não marca")
	# 7) sem aprender nada, ela repete fraco; com o soco forte, mais; com gancho joga para o alto; rasteira é baixa
	var tira := {}
	for g in ["", "direto", "gancho", "rasteira"]:
		await _marca_nele(); var m = E.marca(a); await _anda(20); b.reiniciar(-16.0); a.reiniciar(-60.0); await _anda(2)
		if g != "": a._comecar_golpe(g); await _leva(40)
		var forma: String = m.forma if is_instance_valid(m) else "?"; if is_instance_valid(m): a.position.x = -160.0
		b.reiniciar(-16.0); var subiu := [0.0]; d = await _leva(170, func(_i): subiu[0] = minf(subiu[0], b.position.y)); tira[g] = d[1]
		_diz(d[0] == 1, "marca %s (%s): repetiu %.0f, subiu %.0f px" % [g if g else "vazia", forma, d[1], -subiu[0]]); if g == "gancho": _diz(forma == "sobe", "desenho de gancho"); 
		if g == "rasteira": _diz(forma == "baixo", "desenho baixo")
	_diz(tira["direto"] > tira[""] + 15.0, "aprender vale a pena")
	# 8) o desenho avisa: a baixa se defende agachado, não em pé
	for baixo in [false, true]:
		await _marca_nele(); await _anda(20); b.reiniciar(-16.0); a.reiniciar(-60.0); await _anda(2); a._comecar_golpe("rasteira"); await _anda(40); a.position.x = -160.0; b.reiniciar(-16.0); Input.action_press("p2_dir")
		if baixo: Input.action_press("p2_baixo")
		d = await _leva(170, func(_i): b.position.x = minf(b.position.x, 0.0)); _solta(); _diz((d[1] < 15.0) == baixo, "rasteira repetida, defesa %s: %.0f" % ["agachada" if baixo else "em pé", d[1]])
	# 9) round novo limpa a marca e o traço
	await _marca_nele(); _esp(0, "forte"); await _anda(30); a.controle = false; await _anda(40); _diz(E.marca(a) == null, "luta parada: a marca some"); a.controle = true
	print("TILDE FALHAS %d" % falhas); quit(falhas)
