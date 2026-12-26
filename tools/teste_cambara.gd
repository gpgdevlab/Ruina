extends SceneTree
# A CAMBARA medida na luta: pétalas que acertam na ida e na volta, o botão que segura um golpe e abre dos dois lados, o planar, e cada golpe batendo com a pétala.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_cambara.gd
var main: Node; var falhas := 0; var a; var b
func _init() -> void: _abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + txt); falhas += 0 if certo else 1
func _anda(n: int) -> void:
	for i in n: await physics_frame
func _solta() -> void:
	for t in ["p1_cima", "p1_dir", "p1_esq", "p2_dir", "p2_esq", "p2_baixo"]: Input.action_release(t)
func _poe(xa: float, xb: float) -> void:
	_solta()
	for p in main.projeteis:
		if is_instance_valid(p): p.vivo = false; p.queue_free()
	main.projeteis = []; a.armadilha = null; a.reiniciar(xa); b.reiniciar(xb); a.espera_uso = {}; b.espera_uso = {}; a.congelado = 0.0; b.congelado = 0.0; main.tempo = 99.0; await _anda(22)
func _esp(k: int, forca: String) -> void: a.forca_esp = forca; a._comecar_especial(k)
## [quantos danos, dano somado, quadro do primeiro, quadro do último]
func _leva(n: int, faz := Callable()) -> Array:
	var v: float = b.vida; var v0 := v; var c := 0; var q := -1; var u := -1
	for i in n:
		if faz.is_valid(): faz.call(i)
		await physics_frame
		if b.vida < v: c += 1; v = b.vida; u = i; q = i if q < 0 else q
	return [c, v0 - v, q, u]
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = "CAMBARA"; pe.p2 = "KOBAR"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	while main.estado != "luta": await physics_frame
	a = main.p1; b = main.p2; var d: Array
	# 1) as pétalas: uma acerta na ida e na volta; a forte solta duas e vai mais longe
	for f in [["fraco", 60.0, 2, 2], ["fraco", 100.0, 1, 2], ["forte", 90.0, 2, 4], ["forte", 170.0, 1, 4]]:
		await _poe(-90, -90 + f[1]); _esp(0, f[0]); d = await _leva(130); _diz(d[0] >= f[2] and d[0] <= f[3], "pétalas %s a %.0f px: %d acertos, %.0f de dano, quadros %d a %d" % [f[0], f[1], d[0], d[1], d[2], d[3]])
		_diz(main.projeteis.is_empty(), "e voltaram para ela")
	await _poe(-90, 125); _esp(0, "fraco"); d = await _leva(110); _diz(d[0] == 0, "a fraca não chega longe")
	# 2) pulou a ida e caiu na volta: a pétala vem pelas costas
	await _poe(-90, 0); _esp(0, "fraco"); d = await _leva(120, func(i): b.position.y = -200.0 if i < 52 else 0.0); _diz(d[0] == 1, "fora da ida, pega na volta (%d)" % d[0])
	# 3) defendida, só desgaste. Apanhou, elas murcham
	await _poe(-90, 0); Input.action_press("p2_dir"); await _anda(3); _esp(0, "forte"); d = await _leva(60, func(_i): b.position.x = 0.0); _solta(); _diz(d[1] < 24.0, "defendida: %.0f" % d[1])
	await _poe(-90, 60); _esp(0, "forte"); await _anda(36); _diz(main.projeteis.size() == 2, "duas no ar"); a.receber(b, b.golpes["jab"], a.position + Vector2(0, -60), b.position.x); d = await _leva(90); _diz(d[0] == 0 and main.projeteis.is_empty(), "apanhou: as pétalas murcham e caem")
	# 4) o botão no vazio: abre dos dois lados, e quem está longe não leva
	for f in [["fraco", 50.0, 1], ["fraco", -50.0, 1], ["forte", 70.0, 1], ["forte", -70.0, 1], ["forte", 145.0, 0]]:
		await _poe(0, f[1]); a.olhando = 1; a.boneco.olhando = 1; _esp(1, f[0]); d = await _leva(100); _diz(d[0] == f[2], "botão %s com o rival a %.0f px: %d corte, %.0f, quadro %d" % [f[0], f[1], d[0], d[1], d[2]])
	# 5) fechada ela segura o golpe, abre na hora e tira mais
	await _poe(0, 60); _esp(1, "forte"); var solto := await _leva(100)
	for g in ["direto", "rasteira", "gancho"]:
		await _poe(0, 60); _esp(1, "forte"); await _anda(16); _diz(a.ef.get("fase", "") == "botao", "fechada"); var va: float = a.vida; a.receber(b, b.golpes[g], a.position + Vector2(20, -50), b.position.x); d = await _leva(80)
		_diz(a.vida == va and d[0] == 1 and d[1] > solto[1] + 15.0 and d[2] < solto[2] - 14, "segurou %s: %.0f no quadro %d (no vazio %.0f no %d)" % [g, d[1], d[2] + 16, solto[1], solto[2]])
	# 6) antes de fechar e depois de abrir ela apanha
	await _poe(0, 60); _esp(1, "forte"); await _anda(1); var v1: float = a.vida; a.receber(b, b.golpes["jab"], a.position + Vector2(20, -50), b.position.x); await _anda(3); _diz(a.vida < v1, "antes de fechar: apanha")
	await _poe(0, 160); _esp(1, "forte"); await _anda(58); v1 = a.vida; _diz(a.estado == "especial", "ainda aberta (%s)" % a.estado); a.receber(b, b.golpes["jab"], a.position + Vector2(20, -50), b.position.x); await _anda(3); _diz(a.vida < v1, "abriu no vazio: castigo")
	# 7) agarrão passa pelo botão
	await _poe(0, 40); _esp(1, "forte"); await _anda(14); _diz(b._pode_agarrar(), "fechada, dá para agarrar")
	# 8) planar: cai mais devagar, anda para o lado, e tem fim
	var tempos := []; var andou := []
	for k in 3:
		await _poe(-60, 200); Input.action_press("p1_cima"); await _anda(3); Input.action_release("p1_cima"); await _anda(26)
		if k > 0: Input.action_press("p1_cima")
		if k == 2: Input.action_press("p1_dir")
		var x0: float = a.position.x; var n := 0; var viu := false
		while a.position.y < 0.0 and n < 200: await physics_frame; n += 1; viu = viu or a.boneco.nome == "cambara_plana"
		tempos.append(n); andou.append(a.position.x - x0); _diz(viu == (k > 0), "planou" if k > 0 else "sem segurar, cai normal")
	_diz(tempos[1] > tempos[0] + 20 and tempos[1] < 90, "no ar %d quadros contra %d" % [tempos[1], tempos[0]]); _diz(andou[2] > 35.0 and absf(andou[1]) < 8.0, "escolhe o lado (%.0f px)" % andou[2]); _solta()
	# 9) cada golpe acerta, e acerta com a pétala
	for g in [["jab", 62.0], ["soco_baixo", 58.0], ["direto", 74.0], ["rasteira", 70.0], ["chute", 52.0], ["chute_alto", 66.0], ["gancho", 48.0]]:
		await _poe(0, g[1]); a._comecar_golpe(g[0]); d = await _leva(60); var o: String = a.golpes[g[0]]["osso"]
		_diz(d[0] == 1 and (o.begins_with("arma") or g[0] == "chute"), "%s a %.0f px com %s: %.0f no quadro %d, alcance %.0f" % [g[0], g[1], o, d[1], d[2], a.golpes[g[0]]["alcance"]])
	print("CAMBARA FALHAS %d" % falhas); quit(falhas)
