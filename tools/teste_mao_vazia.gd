extends SceneTree
# Quem arremessa a própria arma não pode aparecer com ela na mão enquanto ela está longe, e tem que acertar com os punhos.
# 1) cada ação da folha de mãos vazias vem mesmo de uma folha sem a arma; 2) CPU x CPU, a cada quadro: arma no ar ou no chão <=> mão vazia;
# 3) Kobar: passar por cima da lança não pega, abaixar em cima dela pega; 4) mostra alcance, janela e dano dos golpes com e sem ela.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_mao_vazia.gd -- KOBAR [skin] [segundos]
const LIVRES := ["special", "kobar_chega", "passinho", "victory"]     # some da mão no meio da própria ação, ou só tocam com a arma de volta
var main: Node; var falhas := 0; var id := "KOBAR"; var skin := ""; var seg := 60
func _init() -> void:
	var a := OS.get_cmdline_user_args()
	if a.size() > 0: id = a[0]
	if a.size() > 1: skin = a[1]
	if a.size() > 2: seg = int(a[2])
	_abrir.call_deferred()
func _diz(certo: bool, txt: String) -> void:
	print(("ok    " if certo else "FALHA ") + id + " " + skin + ": " + txt); falhas += 0 if certo else 1
func _arma(l) -> bool:
	if l.has_meta("lanca"): return is_instance_valid(l.get_meta("lanca")) and l.get_meta("lanca").vivo
	return id == "THOR" and l.projetil != null and is_instance_valid(l.projetil) and l.projetil.get("poses") != null and l.projetil.vivo
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd"); pe.p1 = id; pe.p2 = "CASSIO"; pe.p1_humano = false; pe.p2_humano = false
	if skin not in ["", "normal"]:
		var sk = load("res://scripts/skins.gd")
		for i in sk.opcoes(id).size():
			if sk.opcoes(id)[i][0] == skin: sk.p1 = i
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main); await process_frame
	var l = main.p1; var solta_ = load("res://scripts/arma_solta.gd")      # carregado aqui: antes disso o som ainda não existe
	var com: Dictionary = l.golpes; var folha: Dictionary = l.boneco.folha
	solta_.mao_vazia(l, true, load("res://scripts/esp_thor.gd").DE_MARTELO if id == "THOR" else {})
	var faltam := []
	for n in l.boneco.folha["anims"]:
		if n in LIVRES: continue
		for q in l.boneco.folha["anims"][n]["quadros"]:
			if not "/sem/" in q["tex"].atlas.resource_path: faltam.append(n); break
	_diz(faltam.is_empty(), "toda ação tem desenho sem a arma " + str(faltam))
	for g in com:
		var a: Dictionary = com[g]; var b: Dictionary = l.golpes[g]; var f := func(d): return "%s %3.0f px  sai em %4.1f  recolhe %.2f s  dano %3.0f" % [d["osso"], d["alcance"], float(d["ativo"][0]) / (float(d["vel"]) * float(d["acel"])) * 60.0, d["recup"], d["dano"]]
		print("      %-11s com: %s | sem: %s" % [g, f.call(a), f.call(b)])
	solta_.mao_vazia(l, false)
	_diz(l.golpes == com and l.boneco.folha == folha, "pegou de volta: folha e golpes de antes")
	while main.estado != "luta": await physics_frame
	var ruins := 0; var fora := 0; var arremessos := 0; var antes := false; var usados := {}; var acertos := {}
	for i in 60 * seg:
		await physics_frame
		if not is_instance_valid(main.p1) or main.estado != "luta": antes = false; continue
		l = main.p1; main.p1.vida = main.p1.vida_max; main.p2.vida = main.p2.vida_max; main.tempo = 99.0
		var solta := _arma(l)
		if solta: fora += 1
		if solta and not antes: arremessos += 1
		antes = solta
		var tex: String = l.boneco.sprite.texture.atlas.resource_path
		if solta != l.has_meta("com_arma") or (solta and not "/sem/" in tex and not l.boneco.nome in LIVRES): ruins += 1; print("      quadro %d: solta=%s vazia=%s %s %s" % [i, solta, l.has_meta("com_arma"), l.boneco.nome, tex.get_file()])
		if solta and l.estado == "golpe": usados[l.golpe_nome] = true; acertos[l.golpe_nome] = acertos.get(l.golpe_nome, false) or l.contato_golpe == "acertou"
	_diz(ruins == 0, "%d s de luta, %d arremessos, %.1f s sem a arma: ela nunca em dois lugares (%d quadros ruins)" % [seg, arremessos, fora / 60.0, ruins])
	print("      golpes usados sem ela (acertou?): ", acertos)
	if id == "KOBAR":
		var la = null
		for tentativa in 20:
			main.p1.reiniciar(-120.0); main.p2.reiniciar(150.0); main.p1.ia.roteiro = ["especial1", "parado"]; main.p1.ia._passo = -1; main.p2.ia.roteiro = ["parado"]; main.p2.ia._passo = -1
			for i in 90:
				await physics_frame
				main.p1.vida = main.p1.vida_max; main.p2.vida = main.p2.vida_max; main.tempo = 99.0
			la = main.p1.get_meta("lanca") if main.p1.has_meta("lanca") else null
			if la != null and la.fase == "cravada": break
		_diz(la != null, "a lança ficou cravada")
		if la != null:
			main.p2.position.x = la.position.x + 120.0; main.p1.position.x = la.position.x - la.dir * 14.0
			for i in 40: await physics_frame
			_diz(main.p1.has_meta("com_arma"), "em pé em cima dela, continua com os punhos")
			main.p1.ia.roteiro = ["agacha"]; main.p1.ia._passo = -1
			for i in 40: await physics_frame
			_diz(not main.p1.has_meta("com_arma") and not main.p1.has_meta("lanca"), "abaixou em cima dela: pegou")
	print("FALHAS %d" % falhas); quit(falhas)
