extends SceneTree
# A SERPENTE DO SAL medida na luta: os arcos da Costura do Mar e a onda que quebra e vira pedra.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_serpente.gd [-- costura | onda | alcance]   (sem nada: os três)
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
func _onda() -> Node:
	for p in main.projeteis:
		if is_instance_valid(p) and p.vivo and p.esp.get("tipo", "") == "serpente_onda": return p
	return null
func _arcos() -> int: return get_nodes_in_group("arco_da_serpente").size()
## quantas vezes a vida de b desceu em n quadros, ou até a Serpente voltar à guarda
func _leva(n: int, ate_guarda := false) -> int:
	var v: float = b.vida; var q := 0
	for i in n:
		await physics_frame
		if b.vida < v: q += 1; v = b.vida
		if ate_guarda and i > 10 and a.estado != "especial": break
	return q
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "SERPENTE"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	_diz(not pe.DADOS["SERPENTE"]["jogavel"] and not "SERPENTE" in pe.ORDEM, "fora da grade de escolha")
	var so := OS.get_cmdline_user_args()
	if so.is_empty() or "costura" in so: await _costura()
	if so.is_empty() or "onda" in so: await _pedra()
	if so.is_empty() or "alcance" in so: await _alcance()
	print("SERPENTE FALHAS %d" % falhas); quit(falhas)
func _costura() -> void:
	for f in ["fraco", "forte"]:
		for d in [70.0, 130.0, 200.0]:
			await _poe(-150, -150 + d); b.position.x = -150.0 + d; var bx: float = b.position.x; _esp(0, f); var q: int = await _leva(260, true)
			var passou: bool = a.position.x > bx; _diz((q == 1 or (f == "fraco" and d > 160.0)) and (f == "fraco" or passou), "costura %s a %.0f px: %d acerto, %.0f de dano, saiu %s (%.0f; rival estava em %.0f)" % [f, d, q, b.vida_max - b.vida, "do outro lado" if passou else "na frente", a.position.x, bx])
			_diz(not a.oculto and not a.invencivel and a.estado != "especial" and absf(a.position.y) < 1.0, "   voltou inteira para o chão (%s)" % a.estado)
			await _anda(40); _diz(_arcos() == 0, "   nenhum arco sobrou")
	await _poe(-150, -10); _esp(0, "forte"); await _anda(24); b._pular(0); var q1: int = await _leva(240, true); print("      rival pulando na hora: %d acerto" % q1)
	for lado in [1.0, -1.0]:
		await _poe(100.0 * lado, 200.0 * lado); b.position.x = b.limite_x * lado; a.position.x = b.position.x - 100.0 * lado; _esp(0, "forte"); await _leva(260, true); await _anda(10)
		_diz(absf(a.position.x) <= a.limite_x + 1.0 and absf(b.position.x) <= b.limite_x + 1.0 and not a.oculto, "rival na parede (%s): os dois dentro da arena (%.0f, %.0f)" % [lado, a.position.x, b.position.x])
	await _poe(-100, 0); _esp(0, "forte"); await _anda(8); a.receber(b, b.golpes["direto"], a.position + Vector2(0, -60), b.position.x); await _anda(60); _diz(not a.oculto and not a.invencivel and _arcos() == 0, "bater nela antes do mergulho cancela tudo (%s)" % a.estado)
	await _poe(-100, 0); _esp(0, "forte"); Input.action_press("p2_dir"); var v2: float = b.vida; await _leva(260, true); Input.action_release("p2_dir"); _diz(v2 - b.vida < 40.0, "defendendo: %.0f de dano" % (v2 - b.vida))
func _pedra() -> void:
	for f in ["fraco", "forte"]:
		await _poe(-150, 60 if f == "forte" else -40); _esp(1, f); var q2: int = await _leva(110); _diz(q2 == 1, "onda %s acerta uma vez (%d), %.0f de dano" % [f, q2, b.vida_max - b.vida])
	await _poe(-190, 200); _esp(1, "fraco"); var n := 0
	while n < 150 and (_onda() == null or _onda().fase != "pedra"): await physics_frame; n += 1
	var o = _onda(); _diz(o != null and o.fase == "pedra", "a onda quebra e vira pedra em %.0f" % (o.position.x if o else 0.0))
	if o:
		await _anda(20); var va: float = a.vida; b._virar_pro_oponente(); main.criar_objeto(b, {"tipo": "reto", "dano": 80.0, "vel": 260.0, "slot": ""}, Vector2(b.position.x - 20.0, -40.0)); await _anda(110)
		_diz(a.vida == va and _onda() == null, "a pedra segura um tiro e quebra (%.0f de dano nela)" % (va - a.vida))
	for quem in ["rival", "ela"]:
		await _poe(-190, 200); _esp(1, "fraco"); n = 0
		while n < 150 and (_onda() == null or _onda().fase != "pedra"): await physics_frame; n += 1
		o = _onda(); await _anda(24); (b if quem == "rival" else a).position.x = o.position.x + 18.0; await _anda(40); _diz(_onda() == null and b.vida == b.vida_max, "encostar na pedra (%s) só a desfaz" % quem)
	await _poe(-190, 200); _esp(1, "fraco"); n = 0
	while n < 420 and (n < 60 or _onda() != null): await physics_frame; n += 1
	_diz(n > 150 and n < 330, "sozinha, a pedra some em %.1f s" % (n / 60.0))
	await _poe(-60, 0); _esp(1, "forte"); await _anda(8); b._pular(0); _diz((await _leva(60)) == 0, "pular escapa da onda")
func _alcance() -> void:
	var ate := {}
	for go in ["jab", "direto", "chute", "chute_alto", "rasteira", "gancho"]:
		var d := 40.0
		while d < 170.0:
			await _poe(-80, -80 + d); b.position.x = -80.0 + d; a._comecar_golpe(go)
			if (await _leva(50)) == 0 and d > 58.0: break
			ate[go] = d; d += 6.0
	_diz(ate.size() == 6 and float(ate["direto"]) > 60.0, "alcance: %s" % ate)
