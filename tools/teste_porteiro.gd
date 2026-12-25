extends SceneTree
# O PORTEIRO CELESTE medido na luta: a chave que sai por outro arco e os dois arcos que devolvem tiro, golpe e gente.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_porteiro.gd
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
## em que quadros a vida de b desceu
func _leva(n: int) -> Array:
	var v: float = b.vida; var q := []
	for i in n:
		await physics_frame
		if b.vida < v: q.append(i); v = b.vida
	return q
## o rival (KOBAR) solta um tiro reto de teste para o lado do Porteiro
func _tiro(y := -60.0) -> void:
	main.criar_objeto(b, {"tipo": "reto", "dano": 80.0, "vel": 260.0, "slot": ""}, Vector2(b.position.x + b.olhando * 20.0, y))
func _abre(xa: float, xb: float) -> Node:
	await _poe(xa, xb); _esp(1, "forte"); var n := 0
	while n < 90 and (a.armadilha == null or not is_instance_valid(a.armadilha) or not a.armadilha.aberto()): await physics_frame; n += 1
	while a.estado == "especial": await physics_frame
	return a.armadilha
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "PORTEIRO"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2
	_diz(not pe.DADOS["PORTEIRO"]["jogavel"] and not "PORTEIRO" in pe.ORDEM, "fora da grade de escolha")
	# 1) A Outra Porta
	for f in ["fraco", "forte"]:
		await _poe(-140, 0); _esp(0, f); var n := 0
		while n < 60 and _vivos("porteiro_chave").is_empty(): await physics_frame; n += 1
		var o = _vivos("porteiro_chave")[0]; var lado := "frente" if o.position.x < b.position.x else "costas"; var q: Array = await _leva(80)
		_diz(q.size() == 1 and (lado == "frente") == (f == "fraco"), "outra porta %s: arco pela %s, %s quadros de aviso, %.0f de dano" % [f, lado, q, b.vida_max - b.vida])
		await _anda(60); _diz(_vivos("porteiro_chave").is_empty() and a.estado in ["parado", "andando"], "outra porta %s: fechou e ele voltou à guarda (%s)" % [f, a.estado])
	await _poe(-140, 0); _esp(0, "forte"); await _anda(14); b.position.x = 80.0; _diz((await _leva(80)).is_empty(), "outra porta: quem sai do lugar não leva")
	await _poe(-140, 0); b.position.x = b.limite_x; _esp(0, "forte"); await _anda(12); var s = _vivos("porteiro_chave"); _diz(s.size() == 1 and absf(s[0].position.x) <= a.limite_x + 6.0, "rival na parede: o arco cabe na arena"); await _anda(80)
	await _poe(-140, 0); _esp(0, "fraco"); await _anda(12); a.receber(b, b.golpes["direto"], a.position + Vector2(0, -60), b.position.x); _diz((await _leva(80)).is_empty(), "bater nele antes fecha a porta")
	# 2) Ida e Volta: tiro
	for y in [-40.0, -70.0]:
		var o = await _abre(-110, 90); b._virar_pro_oponente(); _tiro(y); var va: float = a.vida;
		var q: Array = await _leva(120)
		_diz(q.size() == 1 and a.vida == va, "tiro a %.0f px do chão voltou para o dono (%.0f de dano) e não encostou no Porteiro" % [-y, b.vida_max - b.vida])
		_diz(is_instance_valid(o) and o.aberto(), "o tiro não quebra os arcos")
	# 3) golpe
	var o3 = await _abre(-60, 60); b.position.x = o3.xs[0] + 40.0; await _anda(2); b._virar_pro_oponente(); var va3: float = a.vida; b._comecar_golpe("direto"); var q3: Array = await _leva(110)
	_diz(q3.size() == 1 and a.vida == va3, "golpe no arco: não chega ao Porteiro (%.0f) e volta por trás (%.0f de dano)" % [va3 - a.vida, b.vida_max - b.vida]); _diz(not is_instance_valid(o3) or not o3.aberto(), "o golpe quebra os dois arcos")
	# 4) andar para dentro
	var o4 = await _abre(-110, 90); var de: float = b.position.x; var xs: Array = o4.xs.duplicate(); Input.action_press("p2_esq"); var saiu := false; var pulo := 0.0
	for i in 160:
		var x: float = b.position.x; await physics_frame
		if absf(b.position.x - x) > 30.0: saiu = true; pulo = b.position.x; break
	Input.action_release("p2_esq"); _diz(saiu and absf(pulo - xs[1]) < 20.0, "rival andou para dentro do primeiro arco (%.0f) e saiu no outro (%.0f): de %.0f a %.0f" % [xs[0], xs[1], de, pulo])
	var o5 = await _abre(-110, 90); xs = o5.xs.duplicate(); Input.action_press("p1_dir"); saiu = false
	for i in 90:
		var x: float = a.position.x; await physics_frame
		if absf(a.position.x - x) > 30.0: saiu = true; break
	Input.action_release("p1_dir"); await _anda(3); _diz(saiu and a.position.x > b.position.x and a.olhando == -1, "o Porteiro entrou no dele e saiu atrás do rival, já virado (%.0f, rival %.0f)" % [a.position.x, b.position.x])
	# 5) pular passa; bater nele desfaz; o tempo acaba
	var o6 = await _abre(-60, 60); b.position.x = o6.xs[0] + 34.0; await _anda(2); b._virar_pro_oponente(); b._pular(1); var menor := 999.0; var longe := false
	for i in 50:
		var x: float = b.position.x; await physics_frame; menor = minf(menor, b.position.x); longe = longe or absf(b.position.x - x) > 30.0
	_diz(not longe and menor < o6.xs[0], "pulando, passa por cima (foi a %.0f, arco em %.0f)" % [menor, o6.xs[0]])
	var o7 = await _abre(-110, 90); a.receber(b, b.golpes["direto"], a.position + Vector2(0, -60), b.position.x); await _anda(14); _diz(not is_instance_valid(o7) or not o7.aberto(), "bater no Porteiro desfaz os arcos")
	var o8 = await _abre(-110, 90); var n8 := 0
	while is_instance_valid(o8) and n8 < 500: await physics_frame; n8 += 1
	_diz(n8 > 200 and n8 < 340, "os arcos fecham sozinhos em %.1f s" % (n8 / 60.0)); await _poe(-110, 0); b.position.x = b.limite_x; _esp(1, "forte"); await _anda(60)
	if is_instance_valid(a.armadilha): _diz(absf(a.armadilha.xs[1]) < b.limite_x and absf(a.armadilha.xs[1] - a.armadilha.xs[0]) >= 73.0, "rival na parede: arcos em %s" % [a.armadilha.xs])
	else: _diz(false, "rival na parede: sem arcos")
	# 6) alcance dos golpes comuns
	var ate := {}
	for go in ["jab", "direto", "chute", "chute_alto", "rasteira", "gancho"]:
		var d := 40.0
		while d < 170.0:
			await _poe(-80, -80 + d); b.position.x = -80.0 + d; a._comecar_golpe(go)
			if (await _leva(50)).is_empty() and d > 58.0: break
			ate[go] = d; d += 6.0
	_diz(ate.size() == 6 and float(ate["direto"]) > 60.0, "alcance: %s" % ate)
	print("PORTEIRO FALHAS %d" % falhas); quit(falhas)
