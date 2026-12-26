extends SceneTree
# Os dois especiais do ILVAR, medidos na luta: o eco repete o golpe certo, no lugar certo, uma vez só; a flecha para, espera, vira para o rival e some se ele apanha.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_ilvar.gd
var main: Node; var falhas := 0; var a; var b
func _init() -> void: _abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + txt); falhas += 0 if certo else 1
func _anda(n: int) -> void:
	for i in n: await physics_frame
func _poe(xa: float, xb: float) -> void:
	for p in main.projeteis:
		if is_instance_valid(p): p.vivo = false; p.queue_free()
	main.projeteis = []; a.reiniciar(xa); b.reiniciar(xb); a.espera_uso = {}; b.congelado = 0.0; a.congelado = 0.0; main.tempo = 99.0; await _anda(20); a.get_node("Lembranca").fila.clear(); await _anda(2)
func _esp(k: int, forca: String) -> void: a.forca_esp = forca; a._comecar_especial(k)
func _acha(nome: String):
	for p in main.projeteis:
		if is_instance_valid(p) and p.vivo and p.esp.get("tipo", "") == nome: return p
	return null
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "ILVAR"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	# 1) eco fraco: só o último golpe, na hora
	await _poe(-40, 45); a._comecar_golpe("jab"); await _anda(16); var v0: float = b.vida; _diz(v0 < b.vida_max, "o jab acertou (%.0f)" % (b.vida_max - v0))
	await _anda(20); v0 = b.vida; b.position.x = 45.0; _esp(1, "fraco"); var n := 0; var levou := -1
	while n < 90:
		await physics_frame; n += 1
		if levou < 0 and b.vida < v0: levou = n
	_diz(levou > 0 and levou < 45, "eco fraco repetiu o jab em %d quadros, tirou %.0f" % [levou, v0 - b.vida])
	_diz(_acha("ilvar_eco") == null, "e sumiu sozinho")
	# 2) eco forte: o segundo inteiro, onde aconteceu. Rival longe dali não leva
	await _poe(-40, 45); a._comecar_golpe("jab"); await _anda(28); a._comecar_golpe("direto"); await _anda(50); v0 = b.vida; b.position.x = 45.0; _esp(1, "forte"); n = 0; var vezes := 0; var ant := v0
	while n < 130:
		await physics_frame; n += 1; b.position.x = 45.0
		if b.vida < ant: vezes += 1; ant = b.vida
	_diz(vezes >= 1 and vezes <= 2, "eco forte acertou %d vez(es), tirou %.0f" % [vezes, v0 - b.vida])
	await _poe(-40, 45); a._comecar_golpe("jab"); await _anda(40); v0 = b.vida; b.position.x = 190.0; _esp(1, "forte"); await _anda(110)
	_diz(b.vida == v0, "rival saiu de perto: o eco corta o ar")
	await _poe(-40, 45); v0 = b.vida; _esp(1, "fraco"); await _anda(110); _diz(b.vida == v0, "sem golpe recente o eco não machuca")
	# 3) bater nele desfaz o eco
	await _poe(-40, 45); a._comecar_golpe("jab"); await _anda(28); a._comecar_golpe("direto"); await _anda(45); b.position.x = 200.0; _esp(1, "forte"); await _anda(26); var e = _acha("ilvar_eco"); v0 = b.vida
	_diz(e != null, "eco em cena"); a.receber(b, b.golpes["direto"], a.position + Vector2(0, -60), b.position.x); await _anda(30); _diz(_acha("ilvar_eco") == null, "apanhou: o eco se desfez")
	# 4) a flecha
	for f in ["fraco", "forte"]:
		await _poe(-150, 180); v0 = b.vida; _esp(0, f); n = 0; var para := -1; var vai := -1; var pega := -1; var xp := 0.0
		while n < 240 and pega < 0:
			await physics_frame; n += 1; var p = _acha("ilvar_flecha")
			if p != null and p.fase == "parada" and para < 0: para = n; xp = p.position.x
			if p != null and p.fase == "volta" and vai < 0: vai = n
			if b.vida < v0: pega = n
		_diz(para > 0 and vai > para and pega > vai, "flecha %s: parou em %d (a %.0f px), partiu em %d, acertou em %d, tirou %.0f" % [f, para, xp + 150.0, vai, pega, v0 - b.vida])
	await _poe(-150, 20); v0 = b.vida; b.position.x = 20.0; _esp(0, "forte"); await _anda(20); b.position.x = -190.0; b.invencivel = true; await _anda(35); b.invencivel = false; b.position.x = -230.0; await _anda(150)
	_diz(b.vida < v0, "rival passou para o outro lado: ela voltou e acertou por trás")
	await _poe(-150, 180); _esp(0, "forte"); await _anda(80); var fl = _acha("ilvar_flecha"); _diz(fl != null and fl.fase == "parada", "flecha parada"); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); await _anda(4); _diz(_acha("ilvar_flecha") == null, "apanhou: a flecha se desfez")
	await _poe(-150, 180); _esp(0, "forte"); await _anda(60); _diz(not a.pode_especial(0), "uma flecha por vez")
	# 5) as duas juntas
	await _poe(-60, 25); _esp(0, "fraco"); await _anda(34); b.position.x = 25.0; a._comecar_golpe("jab"); await _anda(14); a._comecar_especial(1); var lev := 0; ant = b.vida
	for i in 110:
		await physics_frame
		if b.vida < ant: lev += 1; ant = b.vida
	_diz(lev >= 1, "flecha + jab + eco: mais %d acertos, %.0f no total" % [lev, b.vida_max - b.vida])
	print("ILVAR FALHAS %d" % falhas); quit(falhas)
