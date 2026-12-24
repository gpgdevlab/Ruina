extends SceneTree
# Mede o abuso do arranque para a frente: o jogador 1 só repete arranque + golpe, com tempo perfeito, contra um rival que só
# defende ("guarda") e contra um que revida com o soco fraco no primeiro quadro livre ("revida").
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_arranque.gd -- NYRA [segundos=8] [sem]      (sem: chega andando, para comparar)
# livre: quadros que o rival tem entre soltar da defesa e levar o próximo golpe (0 = não consegue fazer nada).
const GOLPES := ["jab", "soco_baixo", "chute", "direto"]
const BT := {"jab": "p1_jab", "soco_baixo": "p1_jab", "direto": "p1_direto", "chute": "p1_chute"}
var main: Node; var id := "NYRA"; var seg := 8.0; var sem := false
var m := {}; var solta := []; var f := 0
func _init() -> void:
	var a := OS.get_cmdline_user_args(); id = a[0]
	if a.size() > 1: seg = float(a[1])
	sem = "sem" in a
	_abrir.call_deferred()
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd")
	pe.p1 = id; pe.p2 = "CASSIO" if id != "CASSIO" else "ROMA"; pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	await process_frame
	while main.estado != "luta": await physics_frame
	for rival in ["guarda", "revida"]:
		for g in GOLPES: await _caso(rival, g)
	quit()
func _limpa() -> void:
	for j in ["p1_", "p2_"]:
		for t in ["esq", "dir", "cima", "baixo", "jab", "direto", "chute", "chute_alto"]: Input.action_release(j + t)
	solta.clear()
func _caso(rival: String, g: String) -> void:
	_limpa(); main.tempo_round = 99.0; main.estado = "luta"
	var p1 = main.p1; var p2 = main.p2
	p1.reiniciar(-70.0); p2.reiniciar(70.0)
	for k in 20: await physics_frame
	var v1: float = p1.vida; var v2: float = p2.vida; var livres := []; var solto := -1; var ant := ""; var arr := 0; var ant1 := ""
	var golpes := 0; var preso := 0; var n := int(seg * 60.0); var ant_v1 := v1; var dado := 0.0; var levado := 0.0; var ultimo := -9
	for q in n:
		main.tempo_round = 99.0
		for s in solta.duplicate():
			if q >= s[0]: Input.action_release(s[1]); solta.erase(s)
		var fr: float = signf(p2.position.x - p1.position.x)
		# --- quem abusa: arranca sempre que dá; golpeia assim que o alcance deixa
		var dist: float = absf(p2.position.x - p1.position.x)
		Input.action_release("p1_baixo")
		if g == "soco_baixo": Input.action_press("p1_baixo") if p1.estado == "arranque" and p1.tempo_estado > 0.04 else null
		if p1.estado in ["parado", "andando", "agachado"] or (p1.estado == "golpe" and p1.contato_golpe != ""):
			if p1.estado != "golpe" and dist < 62.0 and q - ultimo > 3: _toca(q, g, p1); ultimo = q
			elif sem: Input.action_press("p1_dir" if fr > 0 else "p1_esq"); solta.append([q + 1, "p1_dir" if fr > 0 else "p1_esq"])
			else: p1._pede_arranque = 1; p1._pede_t = p1._relogio
		elif p1.estado == "arranque" and p1.tempo_estado > 0.05 and q - ultimo > 3: _toca(q, g, p1); ultimo = q
		# --- o rival
		var tras := "p2_dir" if fr > 0 else "p2_esq"
		Input.action_release("p2_esq"); Input.action_release("p2_dir"); Input.action_press(tras)
		if rival == "revida" and p2.estado in ["parado", "andando"] and dist < 95.0 and p1.estado != "golpe": Input.action_press("p2_jab"); solta.append([q + 2, "p2_jab"])
		await physics_frame
		if p1.estado == "arranque" and ant1 != "arranque": arr += 1
		var preso_agora: bool = p2.estado in ["defendendo", "atordoado", "preso", "queda", "caido"]
		if preso_agora: preso += 1
		if p2.vida < v2: dado += v2 - p2.vida; v2 = p2.vida
		if p1.vida < ant_v1: levado += ant_v1 - p1.vida; ant_v1 = p1.vida
		if preso_agora and ant not in ["defendendo", "atordoado", "preso", "queda", "caido"]:
			golpes += 1
			if solto >= 0: livres.append(q - solto)
		if not preso_agora and ant in ["defendendo", "atordoado", "preso", "queda", "caido"]: solto = q
		ant = p2.estado; ant1 = p1.estado
		if p2.vida < 300.0: p2.vida = 1000.0; v2 = 1000.0
		if p1.vida < 300.0: p1.vida = 1000.0; ant_v1 = 1000.0
	livres.sort()
	print("ARR %s %s %s arranques=%d prende=%d livre_med=%d livre_min=%d preso%%=%d dado=%d levado=%d" % [id, rival, g, arr, golpes, livres[livres.size() / 2] if livres.size() else 99, livres[0] if livres.size() else 99, 100 * preso / n, int(dado), int(levado)])
func _toca(q: int, g: String, p1) -> void:
	if g == "soco_baixo": Input.action_press("p1_baixo"); solta.append([q + 2, "p1_baixo"])
	Input.action_press(BT[g]); solta.append([q + 2, BT[g]])
