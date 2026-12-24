extends SceneTree
# Mede a facilidade de um especial com entrada humana simulada, sem tela: em que ritmo de dedo o comando sai (e o que sai no lugar
# quando falha) e a que distância ele acerta o rival parado, andando para trás e pulando na direção de quem usa.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_comando.gd -- THOR 1        ritmo   (lutador, índice do especial, parte)
const TECLA := {4: ["p1_esq"], 1: ["p1_esq", "p1_baixo"], 2: ["p1_baixo"], 3: ["p1_baixo", "p1_dir"], 6: ["p1_dir"], 5: []}
const CAMINHO := {"hcf": [4, 1, 2, 3, 6], "qcb": [2, 1, 4], "qcf": [2, 3, 6], "dp": [6, 2, 3], "dd": [2, 5, 2]}
var main: Node; var id := "THOR"; var k := 1
func _init() -> void:
	var a := OS.get_cmdline_user_args(); id = a[0]; k = int(a[1]); _abrir.call_deferred()
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd")
	pe.p1 = id; pe.p2 = "CASSIO" if id != "CASSIO" else "ROMA"; pe.p1_humano = true; pe.p2_humano = false
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	await process_frame
	while main.estado != "luta": await physics_frame
	var a := OS.get_cmdline_user_args(); var so: String = a[2] if a.size() > 2 else ""      # partes: ritmo, parado, recuar, pulo
	if so in ["", "ritmo"]: await _ritmos()
	await _distancias(so)
	quit()
func _solta() -> void:
	for t in ["p1_esq", "p1_dir", "p1_cima", "p1_baixo", "p1_jab", "p1_direto", "p1_chute", "p1_chute_alto"]: Input.action_release(t)
func _zera(dist: float, roteiro := "parado") -> void:
	_solta(); main.tempo_round = 99.0; main.estado = "luta"
	for o in main.p1.get_parent().get_children(): if o.has_method("explodir"): o.queue_free()
	main.p1.reiniciar(-dist * 0.5); main.p2.reiniciar(dist * 0.5); main.p2.ia.roteiro = [roteiro]; main.p2.ia._passo = -1
	main.p1.tocar("idle", 1.0, true); main.p2.tocar("idle", 1.0, true)
	for i in 6: await physics_frame
func _dirige(d: int) -> void:
	for t in ["p1_esq", "p1_dir", "p1_baixo"]: if t in TECLA[d]: Input.action_press(t) 
	for t in ["p1_esq", "p1_dir", "p1_baixo"]: if t not in TECLA[d]: Input.action_release(t)
func _ritmos() -> void:
	var e: Dictionary = main.p1.especiais[k]; var bt := "p1_direto" if e["botao"] == "P" else "p1_chute_alto"
	for cm in CAMINHO if "--todos" in OS.get_cmdline_user_args() else [e["comando"]]:
		for dia in [true, false]:
			var L: Array = CAMINHO[cm] if dia else CAMINHO[cm].filter(func(x): return x not in [1, 3])
			var txt := ""
			for n in [2, 3, 4, 5, 6, 7, 8, 9, 10, 12]:
				await _zera(70.0 if "--perto" in OS.get_cmdline_user_args() else 120.0)
				for d in L:
					_dirige(d)
					for i in n: await physics_frame
				Input.action_press(bt); var saiu := "-"
				for i in 14:
					await physics_frame
					if main.p1.estado == "especial": saiu = main.p1.esp["nome"]; break
					if main.p1.estado == "golpe": saiu = "golpe:" + main.p1.golpe_nome; break
				txt += " %dq=%s" % [n, "SIM" if saiu == e["nome"] else saiu]
			print("RITMO %s %s %s |%s" % [id, cm, "com diagonal" if dia else "sem diagonal", txt])
func _usa(dist: float, roteiro: String, espera: int, forca: String) -> bool:
	await _zera(dist, roteiro)
	for i in espera: await physics_frame
	var vida: float = main.p2.vida
	main.p1._buf = "esp%d" % (k + 1); main.p1._buf_t = main.p1._relogio; main.p1._cpu_forca = forca
	for i in 70:
		await physics_frame
		if OS.get_environment("TRACO") != "" and i % 3 == 0: print("   %3d eu %s %d,%d  rival %s %d,%d" % [i, main.p1.estado, main.p1.position.x, main.p1.position.y, main.p2.estado, main.p2.position.x, main.p2.position.y])
		if main.p2.vida < vida or main.p2.estado == "agarrado": return true
	return false
func _distancias(so: String) -> void:
	for forca in ["fraco", "forte"]:
		for r in ["parado", "recuar"]:
			if so not in ["", r]: continue
			var ate := 0
			for d in range(34, 150, 4):
				if await _usa(d, r, 4 if r == "recuar" else 0, forca): ate = d
			print("DISTÂNCIA %s %s %s: pega até %d px" % [id, forca, r, ate])
		if so not in ["", "pulo"]: continue
		var txt := ""; var n := 0
		for d in [60, 80, 100, 120]:
			for w in range(10, 50, 5):
				if await _usa(d, "pulo", w, forca): n += 1; txt += " %d/%dq" % [d, w]
		print("PULO %s %s: acerta %d de 32 |%s" % [id, forca, n, txt])
