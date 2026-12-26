extends SceneTree
# Os dois especiais do ZAHRAK, medidos na luta: o poço abre no lugar certo, avisa, acerta uma vez, deixa pular e seca; a roda acerta dos dois lados e quebra projétil.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_zahrak.gd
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
func _poco():
	for p in main.projeteis:
		if is_instance_valid(p) and p.vivo and p.esp.get("tipo", "") == "zahrak_poco": return p
	return null
## conta as vezes em que a vida de b desceu em n quadros
func _leva(n: int) -> int:
	var v: float = b.vida; var c := 0
	for i in n:
		await physics_frame
		if b.vida < v: c += 1; v = b.vida
	return c
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "ZAHRAK"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	# 1) o poço abre perto (fraco) e longe (forte), espera, e quem não pisa não leva
	for f in ["fraco", "forte"]:
		await _poe(-150, 180); _esp(0, f); var n := 0; var p = null
		while n < 90 and (p == null or p.fase != "espera_pe"): await physics_frame; n += 1; p = _poco()
		_diz(p != null and absf(p.position.x + 150.0 - (54.0 if f == "fraco" else 132.0)) < 3.0, "poço %s aberto em %d quadros, a %.0f px" % [f, n, p.position.x + 150.0 if p else -1.0])
		var v: float = b.vida; await _anda(120); _diz(b.vida == v and _poco() != null, "esperou 2 s sem acertar ninguém"); _diz(not a.no_ar() and a.estado != "especial", "Zahrak já está livre")
		b.position.x = p.position.x; var c := await _leva(80); _diz(c == 1 and b.estado in ["queda", "caido", "levantando"], "pisou: levou %d vez, %.0f de dano, %s" % [c, v - b.vida, b.estado]); _diz(_poco() == null, "o poço secou")
	# 2) quem sai no aviso escapa; quem defende gasta só a guarda; quem pula passa por cima
	await _poe(-150, 180); _esp(0, "forte"); await _anda(60); var p2 = _poco(); b.position.x = p2.position.x; await _anda(5); _diz(p2.fase == "aviso", "a água avisa"); b.position.x = 180.0; _diz(await _leva(60) == 0, "saiu a tempo: não levou")
	await _poe(-150, 180); _esp(0, "forte"); await _anda(350); _diz(_poco() == null, "sem ninguém pisar, seca sozinho")
	await _poe(-150, 180); _esp(0, "forte"); await _anda(60); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); await _anda(25); _diz(_poco() == null, "apanhou: o poço seca")
	await _poe(-150, 180); _esp(0, "forte"); await _anda(60); a.espera_uso = {}; _esp(0, "fraco"); await _anda(60); var quantos := 0
	for p in main.projeteis: quantos += 1 if is_instance_valid(p) and p.vivo else 0
	_diz(quantos == 1, "um poço por vez")
	# 3) a roda: uma ou duas voltas, na frente e nas costas
	for f in ["fraco", "forte"]:
		for lado in [1, -1]:
			await _poe(-20, -20 + 60 * lado); a.olhando = 1; a.boneco.olhando = 1; b.position.x = a.position.x + 60.0 * lado; var v: float = b.vida; _esp(1, f); var c := await _leva(100)
			_diz(c >= 1 and c <= (1 if f == "fraco" else 2), "roda %s, rival %s: %d acerto(s), %.0f" % [f, "na frente" if lado > 0 else "atrás", c, v - b.vida])
	await _poe(-100, 90); _esp(1, "forte"); _diz(await _leva(100) == 0, "longe, a roda não pega")
	# 4) projétil: a lança do Kobar se parte no círculo
	await _poe(-100, 90); var v3: float = a.vida; b.forca_esp = "forte"; b._comecar_especial(0); await _anda(8); _esp(1, "forte"); await _anda(90); _diz(a.vida == v3, "a lança do rival não passou pela roda")
	await _poe(-100, 90); v3 = a.vida; b.forca_esp = "forte"; b._comecar_especial(0); await _anda(98); _diz(a.vida < v3, "(sem a roda, ela acerta)")
	# 5) o balde pega de mais longe que a lâmina
	var ate := {}
	for g in ["jab", "direto"]:
		var d := 60.0
		while d < 170.0:
			await _poe(-80, -80 + d); b.position.x = -80.0 + d; a._comecar_golpe(g)
			if await _leva(40) == 0: break
			ate[g] = d; d += 6.0
	_diz(float(ate.get("direto", 0)) > float(ate.get("jab", 0)) + 15.0, "alcance: lâmina %.0f px, balde %.0f px" % [ate.get("jab", 0), ate.get("direto", 0)])
	print("ZAHRAK FALHAS %d" % falhas); quit(falhas)
