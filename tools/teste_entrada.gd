extends SceneTree
# Testa a entrada humana sem tela: meia-lua + soco solta o especial; defesa alta x baixa contra a rasteira.
# Uso: godot --headless --path . -s tools/teste_entrada.gd [-- --sprites=/pasta]
var main: Node; var q := 0; var t0 := -1
var log := []
var guarda := ""
func _init(): _abrir.call_deferred()
func _abrir():
	await process_frame      # os autoloads (Som) só existem depois do primeiro quadro
	var pe = load("res://scripts/personagens.gd")
	pe.p1 = "YSOLDE"; pe.p2 = "MORROWEN"; pe.p1_humano = true; pe.p2_humano = false
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	physics_frame.connect(_v)
var _pronto := false
func _preparar():
	_pronto = true
	main.p2.ia.roteiro = ["parado"]
	main.p1.acertou.connect(func(a, d, dano, p, def): log.append("P1 apanhou dano=%d defendeu=%s golpe=%s" % [dano, def, a.golpe_nome]))
	main.p2.acertou.connect(func(a, d, dano, p, def): log.append("P2 apanhou dano=%d defendeu=%s" % [dano, def]))
func _ap(a: String, on: bool):
	if on: Input.action_press(a)
	else: Input.action_release(a)
func _v():
	q += 1
	if not _pronto: _preparar()
	if main.estado != "luta": return
	if t0 < 0: t0 = q
	var f := q - t0
	if guarda != "" and main.p2.estado == "golpe":
		_ap("p1_esq", true)
		if guarda == "baixa": _ap("p1_baixo", true)
		guarda = ""
	match f:
		5: _ap("p1_baixo", true)
		11: _ap("p1_dir", true)
		15: _ap("p1_baixo", false)
		18: _ap("p1_jab", true)
		19: _ap("p1_jab", false)
		21: print("especial? ", main.p1.estado); _ap("p1_dir", false)
		90: print("projeteis=", main.projeteis.size(), " p2=", main.p2.estado)
		150:
			main.p2.ia.roteiro = ["aproxima", "rasteira", "parado"]; main.p2.ia._passo = -1
			guarda = "alta"      # P1 à esquerda: trás = esquerda, em pé
		450:
			print("em pé contra rasteira: ", log); log.clear()
			main.p2.ia.roteiro = ["aproxima", "rasteira", "parado"]; main.p2.ia._passo = -1
			_ap("p1_esq", false); guarda = "baixa"    # agachado + trás
		500, 550, 600, 650, 700: print(f, " ", main.p1.estado, " ", main.p2.estado, " passo=", main.p2.ia._passo, " d=", main.p2.position.x - main.p1.position.x, " guarda=", guarda)
		750:
			print("agachado contra rasteira: ", log); log.clear()
			_ap("p1_baixo", false); _ap("p1_esq", false)
			main.p2.ia.roteiro = ["aproxima", "chute_alto", "parado"]; main.p2.ia._passo = -1
			guarda = "alta"
		1050:
			print("em pé contra chute alto: ", log); log.clear()
			_ap("p1_esq", false)
			_ap("p1_cima", true)
		1053:
			_ap("p1_cima", false); print("pulou? ", main.p1.estado, " y=", main.p1.position.y)
		1150: quit()
