extends SceneTree
# O PEREGRINO IMÓVEL medido na luta: o andar aos saltos, o arranque escondido, a volta no tempo (uma por luta) e os dois especiais.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_peregrino.gd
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
func _apanha(nome: String) -> void: a.receber(b, b.golpes[nome], a.position + Vector2(0, -60), b.position.x)
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "PEREGRINO"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2; var pa = a.get_node("Passo"); var cheia: float = a.vida_max
	_diz(not pe.DADOS["PEREGRINO"]["jogavel"] and not "PEREGRINO" in pe.ORDEM, "fora da grade de escolha")
	# 1) o andar: sempre no mesmo lugar ou já no outro
	for frente in [true, false]:
		await _poe(-100, 100); var x: float = a.position.x; var saltos := 0; var maior := 0.0; Input.action_press("p1_dir" if frente else "p1_esq")
		for i in 120:
			await physics_frame
			var d := absf(a.position.x - x); x = a.position.x
			if d > 0.01: saltos += 1; maior = maxf(maior, d)
		Input.action_release("p1_dir" if frente else "p1_esq"); _diz(saltos >= 5 and saltos <= 9 and maior > 12.0, "andar para %s: %d saltos de até %.0f px em 2 s, foi a %.0f" % ["frente" if frente else "trás", saltos, maior, x])
	# 2) o arranque: some no meio e volta a aparecer
	await _poe(-100, 100); a._arrancar(1); var sumiu := 0
	for i in 40:
		await physics_frame
		if not a.boneco.pivo.visible: sumiu += 1
	_diz(sumiu > 4 and a.boneco.pivo.visible and a.position.x > -90.0, "arranque: %d quadros sem corpo, parou em %.0f" % [sumiu, a.position.x])
	# 3) Passo Adiante
	for f in ["fraco", "forte"]:
		await _poe(-120, 0); _esp(0, f); var n := 0
		while n < 60 and a.boneco.visible: await physics_frame; n += 1
		var m := 0
		while m < 90 and not a.boneco.visible: await physics_frame; m += 1
		var lado := "frente" if a.position.x < b.position.x else "costas"; var q: Array = await _leva(40); _diz(q.size() == 1 and (lado == "frente") == (f == "fraco"), "passo adiante %s: sumiu no %d, avisou %d quadros, chegou pela %s, acerto %s, %.0f de dano" % [f, n, m, lado, q, b.vida_max - b.vida])
	await _poe(-120, 0); _esp(0, "forte"); await _anda(25); b.position.x = 90.0; _diz((await _leva(70)).is_empty(), "passo adiante: quem sai do lugar não leva")
	await _poe(-120, 0); b.position.x = b.limite_x; _esp(0, "forte"); await _anda(45); _diz(a.position.x < b.position.x and absf(a.position.x) <= a.limite_x, "rival na parede: chega pela frente (%.0f, rival %.0f)" % [a.position.x, b.position.x])
	await _poe(-120, 0); _esp(0, "forte"); await _anda(26); _diz(a.oculto and a.invencivel, "no meio do passo não há em quem bater"); await _anda(90); _diz(a.boneco.visible and not a.invencivel and a.estado in ["parado", "andando"], "terminou inteiro (%s)" % a.estado)
	# 4) Passos Que Faltam
	for f in ["fraco", "forte"]:
		var longe := 0.0
		for d in [90.0, 130.0, 170.0, 210.0, 250.0, 290.0, 330.0]:
			await _poe(-180, -180 + d); b.position.x = -180.0 + d; _esp(1, f); var q3: Array = await _leva(190)
			if q3.size() == 1: longe = d
			elif q3.size() > 1: _diz(false, "pegadas acertaram %d vezes" % q3.size())
		_diz(longe >= (170.0 if f == "fraco" else 290.0), "pegadas %s: pegam até %.0f px" % [f, longe])
	for f in ["fraco", "forte"]:
		var bons := []
		for d in [36.0, 46.0, 56.0, 66.0, 76.0, 86.0, 96.0]:
			await _poe(-120, 0); _esp(1, f); var pulou := false; var levou := false
			for i in 170:
				await physics_frame
				for p in _vivos("peregrino_passos"):
					if not pulou and p.fase == "voo" and absf(p.position.x - b.position.x) < d: pulou = true; b._pular(0)
				if b.vida < b.vida_max: levou = true
			if pulou and not levou: bons.append(d)
		_diz(bons.size() >= 3, "pegadas %s: dá para pular saindo com elas a %s px" % [f, bons])
	# 5) a volta: uma por luta
	await _poe(-160, 100); a.vida = cheia * 0.5; await _anda(120); a.position.x = -20.0; await _anda(60); a.vida = cheia * 0.34; _apanha("direto"); var v0: float = a.vida; await _anda(18)
	_diz(a.esp.get("tipo", "") == "peregrino_volta" and a.invencivel, "pouca vida: começou a voltar (%.0f de vida, %s)" % [v0, a.estado]); await _anda(80)
	_diz(a.vida > v0 + 60.0 and a.vida <= v0 + 0.221 * cheia and a.position.x < -100.0 and a.estado in ["parado", "andando"] and not a.invencivel, "voltou: vida %.0f → %.0f, lugar %.0f, %s" % [v0, a.vida, a.position.x, a.estado])
	await _anda(30); a.vida = cheia * 0.2; await _anda(40); _diz(a.vida <= cheia * 0.2, "na mesma luta não volta de novo"); await _poe(-60, 60); a.vida = cheia * 0.2; await _anda(40); _diz(a.vida <= cheia * 0.2, "nem no round seguinte")
	await _poe(-60, 0); a.vida = 10.0; pa.usou = false; _apanha("direto"); await _anda(20); _diz(a.vida <= 0.0 and a.estado in ["nocaute", "queda", "caido"], "golpe que mata, mata (%s)" % a.estado)
	# 6) alcance dos golpes comuns
	var ate := {}
	for go in ["jab", "direto", "chute", "chute_alto", "rasteira", "gancho"]:
		var d := 40.0
		while d < 170.0:
			await _poe(-80, -80 + d); b.position.x = -80.0 + d; a._comecar_golpe(go)
			if (await _leva(50)).is_empty() and d > 58.0: break
			ate[go] = d; d += 6.0
	_diz(ate.size() == 6 and float(ate["direto"]) > 60.0, "alcance: %s" % ate)
	print("PEREGRINO FALHAS %d" % falhas); quit(falhas)
