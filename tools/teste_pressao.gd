extends SceneTree
# Procura golpes que não acabam: o jogador 1 só repete golpe fraco (colado, arrancando ou andando de volta ao alcance) com tempo
# perfeito, e o rival tenta sair de um jeito só: parado, defendendo, socando, pulando ou arrancando para trás.
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_pressao.gd -- NYRA [segundos=6] [--rival=MORROWEN] [--so=parado,jab2]
# laco: maior tempo (s) seguido apanhando ou defendendo sem nunca ter tido RESPIRO quadros livres. canto: o rival começa na parede.
const ATAQUES := {"jab2": ["p1_jab", 2, false], "jab": ["p1_jab", 9, false], "baixo2": ["p1_jab", 2, true], "chute2": ["p1_chute", 2, false]}
const RIVAIS := ["parado", "guarda", "soca", "pula", "recua"]
const RESPIRO := 14
const PRESO := ["defendendo", "atordoado", "preso", "queda", "caido", "levantando", "agarrado"]
const LIMITE := 2.5       # s: acima disso o rival está preso de verdade
var main: Node; var ruins := 0; var id := "NYRA"; var seg := 6.0; var rival_id := ""; var so := ""; var solta := []
func _init() -> void:
	var a := OS.get_cmdline_user_args(); id = a[0]
	if a.size() > 1: seg = float(a[1])
	for x in a:
		if x.begins_with("--rival="): rival_id = x.split("=")[1]
		if x.begins_with("--so="): so = x.split("=")[1]
	_abrir.call_deferred()
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd")
	pe.p1 = id; pe.p2 = rival_id if rival_id != "" else ("CASSIO" if id != "CASSIO" else "ROMA"); pe.p1_humano = true; pe.p2_humano = true
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	await process_frame
	while main.estado != "luta": await physics_frame
	for canto in [false, true]:
		for r in RIVAIS:
			for g in ATAQUES:
				if so == "" or so == r + "," + g: await _caso(r, g, canto)
	print("PRESSAO %s: %s" % [id, "ok" if ruins == 0 else "%d casos passam de %.1f s" % [ruins, LIMITE]])
	quit(1 if ruins else 0)
func _limpa() -> void:
	for j in ["p1_", "p2_"]:
		for t in ["esq", "dir", "cima", "baixo", "jab", "direto", "chute", "chute_alto"]: Input.action_release(j + t)
	solta.clear()
func _ap(q: int, acao: String, quadros := 1) -> void: Input.action_press(acao); solta.append([q + quadros, acao])
func _caso(rival: String, g: String, canto: bool) -> void:
	_limpa(); main.estado = "luta"
	var p1 = main.p1; var p2 = main.p2; var at: Array = ATAQUES[g]
	p1.reiniciar(-70.0 if not canto else 364.0); p2.reiniciar(70.0 if not canto else 460.0)
	main.tempo = 99.0; p1.controle = true; p2.controle = true; p1.oculto = false; p2.oculto = false
	for k in 20: await physics_frame
	var n := int(seg * 60.0); var ant := ""; var livre := 99; var laco := 0; var pior := 0; var preso := 0; var arr := 0; var ant1 := ""; var v2: float = p2.vida; var v1: float = p1.vida
	var dado := 0.0; var levado := 0.0; var gaps := []; var cont := 0; var serie := 0; var ng := -1; var golpes := 0
	for q in n:
		main.tempo = 99.0
		for s in solta.duplicate():
			if q >= s[0]: Input.action_release(s[1]); solta.erase(s)
		var fr: float = signf(p2.position.x - p1.position.x); var dist: float = absf(p2.position.x - p1.position.x)
		# --- quem abusa
		var perto: bool = dist < float(p1.golpes["soco_baixo" if at[2] else ("chute" if at[0] == "p1_chute" else "jab")]["alcance"]) + p2.frente_corpo() - 6.0
		var pode: bool = p1.estado in ["parado", "andando", "agachado"] or (p1.estado == "arranque" and p1.tempo_estado > 0.05)
		if p1._n_golpe != ng: ng = p1._n_golpe; serie += 1
		if pode:
			serie = 0
			if perto or p1.estado == "arranque":
				if q % 2 == 0: _soca(q, at)
			elif p1._arr_espera[1] <= 0.0: p1._pede_arranque = 1; p1._pede_t = p1._relogio
			else: _ap(q, "p1_dir" if fr > 0 else "p1_esq")
		elif p1.estado == "golpe" and serie < int(at[1]) and p1.contato_golpe != "" and q % 2 == 0: _soca(q, at)
		elif p1.estado == "golpe" and serie >= int(at[1]) and p1.contato_golpe != "": p1._pede_arranque = 1; p1._pede_t = p1._relogio
		# --- o rival
		var tras := "p2_dir" if fr > 0 else "p2_esq"
		match rival:
			"guarda": _ap(q, tras)
			"soca": if q % 3 == 0: _ap(q, "p2_jab")
			"pula": _ap(q, "p2_cima"); _ap(q, tras)
			"recua": p2._pede_arranque = -1; p2._pede_t = p2._relogio
		await physics_frame
		if p1.estado == "arranque" and ant1 != "arranque": arr += 1
		if p2.vida < v2 - 0.5: golpes += 1
		var pr: bool = p2.estado in PRESO
		if pr:
			if ant not in PRESO and livre < 60: gaps.append(livre)
			if livre >= RESPIRO: laco = 0
			livre = 0; preso += 1; laco += 1; pior = maxi(pior, laco)
			if p2.estado in ["caido", "queda", "levantando"]: laco = 0
		else: livre += 1; if livre < RESPIRO: laco += 1
		cont = maxi(cont, p2.sofridos)
		dado += maxf(0.0, v2 - p2.vida); levado += maxf(0.0, v1 - p1.vida); v2 = p2.vida; v1 = p1.vida
		if v2 < 300.0: p2.vida = 1000.0; v2 = 1000.0
		if v1 < 300.0: p1.vida = 1000.0; v1 = 1000.0
		ant = p2.estado; ant1 = p1.estado
	gaps.sort()
	if pior / 60.0 > LIMITE: ruins += 1
	print("PRE %s %s %s %s laco=%.1f preso=%d livre=%d golpes=%d contador=%d dado=%d levado=%d arr=%d" % [id, "canto" if canto else "meio", rival, g, pior / 60.0, 100 * preso / n, gaps[gaps.size() / 2] if gaps.size() else 99, golpes, cont, int(dado), int(levado), arr])
func _soca(q: int, at: Array) -> void:
	if at[2]: _ap(q, "p1_baixo", 2)
	_ap(q, at[0])
