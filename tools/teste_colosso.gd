extends SceneTree
# O COLOSSO DE FERRO medido na luta: as placas (caem na vida certa, trocam a folha, mudam o quanto ele aguenta) e os dois especiais.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_colosso.gd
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
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "COLOSSO"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2; var pl = a.get_node("Placas"); var cheia: float = a.vida_max
	_diz(not pe.DADOS["COLOSSO"]["jogavel"] and not "COLOSSO" in pe.ORDEM, "fora da grade de escolha")
	# 1) as placas
	await _poe(-60, 0); _apanha("jab"); _diz(a.estado != "atordoado" and pl.etapa == 0, "inteiro: o soco fraco não o para (%s)" % a.estado)
	await _poe(-60, 0); _apanha("direto"); _diz(a.estado == "atordoado", "inteiro: o soco forte para")
	var folha0 = a.boneco.folha; var vel0: float = a.golpes["direto"]["vel"]
	for n in [1, 2]:
		await _poe(-60, 60); a.vida = cheia * (0.7 if n == 1 else 0.5)
		if n == 2: await _anda(4); a.vida = cheia * 0.37
		_apanha("direto"); await _anda(50)
		_diz(pl.etapa == n and a.boneco.folha == pl.folhas[n] and a.boneco.folha != folha0, "placas %d: etapa %d, folha trocada, %d peças no chão, golpe %.2fx" % [n, pl.etapa, pl.chao.size(), a.golpes["direto"]["vel"] / vel0])
	await _poe(-60, 0); a.vida = cheia * 0.3; await _anda(40); a.estado = "parado"; _apanha("jab"); _diz(a.estado == "atordoado" and pl.etapa == 2, "sem placas: o soco fraco para")
	await _poe(-60, 0); _diz(pl.etapa == 0 and pl.chao.is_empty() and a.boneco.folha == folha0 and is_equal_approx(a.golpes["direto"]["vel"], vel0), "round novo: inteiro de novo, chão limpo, velocidade de volta")
	# 2) os tiros: três miras, dá tempo de sair, quem fica leva
	await _poe(-120, 40); _esp(0, "forte"); var n := 0
	while n < 90 and _vivos("colosso_fogo").is_empty(): await physics_frame; n += 1
	_diz(_vivos("colosso_fogo").size() == 3, "três tiros pedidos em %d quadros" % n)
	await _poe(-120, 40); _esp(0, "forte"); var q: Array = await _leva(170); _diz(q.size() >= 1 and q.size() <= 3, "parado: levou nos quadros %s, %.0f de dano" % [q, b.vida_max - b.vida])
	var livre := 0.0
	for d in [30.0, 38.0, 44.0, 50.0, 56.0]:
		await _poe(-120, 40); _esp(0, "forte"); var bateu := false; var lado := 1.0
		for i in 170:
			await physics_frame
			for p in _vivos("colosso_fogo"):
				if p.fase == "mira" and p.t_fase > 0.3 and absf(b.position.x - p.position.x) < d: b.position.x = p.position.x + lado * d
			if b.vida < b.vida_max: bateu = true; break
		if not bateu: livre = d; break
	_diz(livre > 0.0 and livre <= 56.0, "saindo %.0f px de cada mira não leva nada" % livre)
	await _poe(-120, 40); _esp(0, "forte"); await _anda(n + 6); a.receber(b, b.golpes["direto"], a.position + Vector2(0, -60), b.position.x); await _anda(3); _diz(_vivos("colosso_fogo").size() <= 1, "apanhou: os tiros que faltavam se perdem (%d ainda cai)" % _vivos("colosso_fogo").size())
	# 3) a sucata: vem por trás, e a placa volta uma vez por round
	for f in ["fraco", "forte"]:
		await _poe(-120, 0); _esp(1, f); var q2: Array = await _leva(120); _diz(q2.size() == (1 if f == "fraco" else 2) or (f == "forte" and q2.size() == 1), "sucata %s: acertos %s, %.0f de dano" % [f, q2, b.vida_max - b.vida])
	await _poe(-120, 0); b.agachado = true; _esp(1, "fraco"); await _anda(120)
	await _poe(-120, 120); a.vida = cheia * 0.6; await _anda(60); _diz(pl.etapa == 1, "perdeu a primeira"); b.position.x = 190.0; var antes: int = pl.chao.size()
	_esp(1, "forte"); await _anda(130); _diz(pl.etapa == 0 and pl.voltou, "a placa voltou para o lugar (%d → %d no chão)" % [antes, pl.chao.size()])
	a.vida = cheia * 0.3; await _anda(80); _diz(pl.etapa >= 1, "e cai de novo quando apanha mais"); _esp(1, "forte"); await _anda(130); var e: int = pl.etapa; _diz(e >= 1, "não volta duas vezes no mesmo round (etapa %d)" % e)
	# 4) alcance dos golpes comuns
	var ate := {}
	for go in ["jab", "direto", "chute", "chute_alto", "rasteira", "gancho"]:
		var d := 40.0
		while d < 170.0:
			await _poe(-80, -80 + d); b.position.x = -80.0 + d; a._comecar_golpe(go)
			if (await _leva(50)).is_empty() and d > 58.0: break
			ate[go] = d; d += 6.0
	_diz(ate.size() == 6 and float(ate["direto"]) > 60.0, "alcance: %s" % ate)
	print("COLOSSO FALHAS %d" % falhas); quit(falhas)
