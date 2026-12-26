extends SceneTree
# Os dois especiais do VIGIA OCO, medidos na luta: a gaveta acerta na ida e nas costas, some se ele apanha; as folhas dão tempo de sair e escondem a vida.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_vigia.gd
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
func _vivos(tipo: String) -> Array:
	return main.projeteis.filter(func(p): return is_instance_valid(p) and p.vivo and p.esp.get("tipo", "") == tipo)
## [quantas vezes a vida de b desceu, em que quadros]
func _leva(n: int) -> Array:
	var v: float = b.vida; var q := []
	for i in n:
		await physics_frame
		if b.vida < v: q.append(i); v = b.vida
	return q
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "VIGIA"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	_diz(not pe.DADOS["VIGIA"]["jogavel"] and not "VIGIA" in pe.ORDEM, "fora da grade de escolha")
	# 1) as gavetas: na ida, na volta, e a fraca vai menos longe
	for f in ["fraco", "forte"]:
		await _poe(-120, 0); var v: float = b.vida; _esp(0, f); var q: Array = await _leva(130)
		_diz(q.size() >= (1 if f == "fraco" else 2) and q.size() <= (2 if f == "fraco" else 4), "gaveta %s: acertos nos quadros %s, %.0f de dano" % [f, q, v - b.vida])
	await _poe(-120, 0); _esp(0, "fraco"); var maior := -999.0; var g: Array = []
	b.position.x = 220.0
	for i in 120:
		await physics_frame; g = _vivos("vigia_gavetas")
		if not g.is_empty(): maior = maxf(maior, g[0].position.x - a.position.x)
	_diz(maior > 110.0 and maior < 190.0 and _vivos("vigia_gavetas").is_empty(), "a fraca vira a %.0f px e volta para ele" % maior)
	# quem abaixa escapa da ida e apanha da volta; quem defende virado para ele defende a ida
	await _poe(-120, 0); _esp(0, "fraco"); await _anda(12); a.oponente.agachado = true
	await _poe(-120, 0); _esp(0, "fraco"); await _anda(28); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); await _anda(40); _diz(_vivos("vigia_gavetas").is_empty(), "apanhou: a gaveta cai")
	# 2) as folhas: dá tempo de sair; quem fica leva uma vez e a barra some
	await _poe(-120, 60); _esp(1, "forte"); var n := 0
	while n < 60 and _vivos("vigia_apaga").is_empty(): await physics_frame; n += 1
	var p = _vivos("vigia_apaga")[0]; _diz(absf(p.position.x - b.position.x) < 4.0, "as folhas marcam o lugar do rival em %d quadros" % n)
	var v2: float = b.vida; var livre := 0.0
	for d in [24.0, 32.0, 40.0, 48.0, 56.0, 64.0]:
		await _poe(-120, 60); _esp(1, "forte"); await _anda(14); b.position.x += d
		if (await _leva(70)).is_empty(): livre = d; break
	_diz(livre > 0.0 and livre <= 56.0 and main.painel._apagada[1] <= 0.0, "saiu %.0f px para o lado: não leva nada" % livre)
	await _poe(-120, 60); v2 = b.vida; _esp(1, "forte"); var q2: Array = await _leva(100)
	_diz(q2.size() == 1 and main.painel._apagada[1] > 3.0 and main.painel._sumiu[1][0].size() == main.painel.nomes[1].length(), "ficou: %.0f de dano no quadro %s, barra em branco por mais %.1f s, nome apagado" % [v2 - b.vida, q2, main.painel._apagada[1]])
	await _anda(320); _diz(main.painel._apagada[1] <= 0.0 and main.painel._sumiu[1][0].is_empty(), "a barra e o nome voltam sozinhos")
	await _poe(-120, 60); _esp(1, "forte"); await _anda(25); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); _diz((await _leva(80)).is_empty(), "apanhou no meio: as folhas caem sem pegar")
	# 3) golpe comum forte tira letra; o soco com a gaveta alcança mais que o jab
	await _poe(-60, 0); a._comecar_golpe("direto"); await _anda(30); _diz(main.painel._sumiu[1][0].size() == 1, "soco forte apaga uma letra")
	var ate := {}
	for go in ["jab", "direto", "chute", "rasteira", "gancho"]:
		var d := 50.0
		while d < 170.0:
			await _poe(-80, -80 + d); b.position.x = -80.0 + d; a._comecar_golpe(go)
			if (await _leva(44)).is_empty(): break
			ate[go] = d; d += 6.0
	_diz(ate.size() == 5 and float(ate["direto"]) > float(ate["jab"]) + 10.0, "alcance: %s" % ate)
	print("VIGIA FALHAS %d" % falhas); quit(falhas)
