extends SceneTree
# Testa o combate com entrada humana, sem tela: arranque, defesa perfeita, levantar rápido e se cada emenda do
# estilo pega mesmo em sequência (o rival não pode ter tempo de agir entre um golpe e outro).
# Uso: godot --headless --fixed-fps 60 --path . -s tools/teste_combate.gd -- CALYX
const BT := {"jab": ["p1_jab", false], "direto": ["p1_direto", false], "chute": ["p1_chute", false], "chute_alto": ["p1_chute_alto", false],
	"soco_baixo": ["p1_jab", true], "rasteira": ["p1_chute", true], "gancho": ["p1_direto", true]}
var main: Node
var casos := []; var ic := -1; var f := 0; var id := "CALYX"
var c := {}; var solta := []; var n_ok := 0; var ruins := []; var avisos := []; var passo := 0

func _init() -> void:
	for a in OS.get_cmdline_user_args():
		if not a.begins_with("--"): id = a
	_abrir.call_deferred()

## só depois do primeiro quadro: antes disso o som do jogo (autoload) ainda não existe e os scripts não compilam
func _abrir() -> void:
	await process_frame
	var pe = load("res://scripts/personagens.gd")
	pe.p1 = id; pe.p2 = "CASSIO" if id != "CASSIO" else "ROMA"
	pe.p1_humano = true; pe.p2_humano = false
	main = load("res://scenes/main.tscn").instantiate(); root.add_child(main)
	physics_frame.connect(_v)

func _montar() -> void:
	main.p2.ia.roteiro = ["parado"]
	main.p1.aviso_luta.connect(func(_q, t): avisos.append(t))
	main.p2.aviso_luta.connect(func(_q, t): avisos.append("rival " + t))
	var es: Dictionary = main.p1.estilo
	for g in es["cadeias"]:
		for n in es["cadeias"][g]: casos.append({"tipo": "emenda", "seq": [g, n]})
	# a sequência que levanta: caminho até o golpe do estilo (o Kali não tem: ele gruda no rival em vez de levantar)
	if es.has("levanta"):
		var lv: Dictionary = es["levanta"]
		var cam := _caminho(es["cadeias"], str(lv["golpe"]), int(lv["min"]))
		if cam.is_empty(): ruins.append("SEM CAMINHO para levantar")
		else: casos.append({"tipo": "levanta", "seq": cam})
	casos.append({"tipo": "arranque", "dir": 1}); casos.append({"tipo": "arranque", "dir": -1})
	casos.append({"tipo": "perfeita"}); casos.append({"tipo": "normal"}); casos.append({"tipo": "rapido"})
	for r in ["repelir", "repelir_longe", "repelir_sem_guarda", "repelir_perfeita", "rolar", "rolar_baixo", "arranque_repete",
			"botao_gancho", "botao_agarrao", "botao_agarrao_longe", "botao_fuga", "agarrao_antigo"]: casos.append({"tipo": r})

func _caminho(cad: Dictionary, alvo: String, mini_: int) -> Array:
	var fila := []
	for g in cad: fila.append([g])
	while not fila.is_empty():
		var p: Array = fila.pop_front()
		if p[-1] == alvo and p.size() - 1 >= mini_: return p
		if p.size() > 4: continue
		for n in cad.get(p[-1], []):
			if n not in p or (n == "jab" and p.count("jab") < 3): fila.append(p + [n])
	return []

func _aperta(g: String) -> void:
	if BT[g][1]: Input.action_press("p1_baixo")
	else: Input.action_release("p1_baixo")
	Input.action_press(BT[g][0]); solta.append([f + 2, BT[g][0]])

func _proximo() -> void:
	ic += 1; f = 0; passo = 0; avisos.clear()
	for a in ["p1_esq", "p1_dir", "p1_cima", "p1_baixo", "p1_jab", "p1_direto", "p1_chute", "p1_chute_alto", "p1_agarrao", "p1_gancho"]: Input.action_release(a)
	solta.clear()
	if ic >= casos.size():
		print("COMBATE %s (%s): %d/%d ok %s" % [id, main.p1.estilo["nome"], n_ok, casos.size(), "" if ruins.is_empty() else "RUIM " + str(ruins)]); quit(); return
	c = casos[ic]
	main.p1.reiniciar(-30.0); main.p2.reiniciar(30.0)
	main.p1.tocar("idle", 1.0, true); main.p2.tocar("idle", 1.0, true); main.p2.ia.roteiro = ["parado"]; main.p2.ia._passo = -1
	c["mx"] = 0

func _fim(ok: bool, txt := "") -> void:
	if ok: n_ok += 1
	else: ruins.append(txt)
	_proximo()

var _total := 0
func _v() -> void:
	_total += 1
	if _total > 9000 or main.get("estado") == null:
		print("COMBATE %s: PAROU no caso %d de %d" % [id, ic, casos.size()]); quit(); return
	if main.estado != "luta": return
	if casos.is_empty(): _montar(); _proximo(); return
	if ic >= casos.size(): return
	f += 1; main.tempo_round = 99.0
	for s in solta.duplicate():
		if f >= s[0]: Input.action_release(s[1]); solta.erase(s)
	var p1 = main.p1; var p2 = main.p2
	c["mx"] = maxi(c["mx"], p2.sofridos)
	match c["tipo"]:
		"emenda", "levanta":
			var seq: Array = c["seq"]
			if f == 30: Input.action_press("p1_baixo") if BT[seq[0]][1] else null
			if f == 40: _aperta(seq[0]); passo = 1
			if passo > 0 and passo < seq.size() and p1.corrente == passo - 1 and p1.golpe_nome == seq[passo - 1] and p1.contato_golpe == "acertou" and p1.congelado <= 0.0:
				_aperta(seq[passo]); passo += 1
			if c["tipo"] == "levanta" and p1._levantou: Input.action_press("p1_cima"); c["subiu"] = true
			if c.get("subiu", false) and p1.estado == "pulo":
				Input.action_release("p1_cima")
				if not c.has("ar"): c["ar"] = f
				if f == int(c["ar"]) + 5: _aperta("jab")
			if OS.get_environment("TRACO") == ">".join(PackedStringArray(c["seq"])) and f % 3 == 0 and f > 15:
				var fo = p1.testar_golpe_em(p2, p1.golpe) if p1.golpe.get("ar", false) else {}
				if not fo.is_empty(): print("    folga=%.0f mao=%s corpo=%s ativo=%s" % [fo["folga"], fo["ponto_golpe"], fo["ponto"], p1.golpe["ativo"]])
				print("  f%d p1 %s %s y=%.0f x=%.0f t=%.2f | p2 %s y=%.0f x=%.0f inv=%s" % [f, p1.estado, p1.golpe_nome, p1.position.y, p1.position.x, p1.boneco.t, p2.estado, p2.position.y, p2.position.x, p2.invencivel])
			if passo == seq.size() and p1.golpe_nome == seq[-1] and not c.has("obs") and p1.boneco.t >= float(p1.golpe["ativo"][0]):
				c["obs"] = "dist=%.0f alcanca=%.0f rival=%s" % [absf(p2.position.x - p1.position.x), float(p1.golpe["alcance"]) + p2.frente_corpo(), p2.estado]
			if f == 165:
				if c["tipo"] == "emenda": _fim(c["mx"] >= 2, "%s>%s %s" % [seq[0], seq[1], c.get("obs", "")])
				else: _fim(c.get("subiu", false) and c["mx"] >= seq.size() + 1, "levanta %s subiu=%s golpes=%d" % [seq, c.get("subiu", false), c["mx"]])
		"arranque":
			var a := "p1_dir" if c["dir"] > 0 else "p1_esq"
			if f == 10: c["x"] = p1.position.x; main.p2.position.x = 200.0
			if f in [12, 18]: Input.action_press(a)
			if f in [15, 21]: Input.action_release(a)
			if p1.estado == "arranque": c["foi"] = true
			if f == 60: _fim(c.get("foi", false) and absf(p1.position.x - c["x"]) > 35.0, "arranque %d andou %.0f" % [c["dir"], p1.position.x - c["x"]])
		"arranque_repete":      # dedo no tempo perfeito: em 3 s só cabem 3 arranques para a frente; para trás logo depois dele, pode
			if f == 1: p1.reiniciar(-180.0); p2.reiniciar(180.0)
			if f >= 10 and f < 190: p1._pede_arranque = 1; p1._pede_t = p1._relogio
			if f == 10 + 4 * 45: p1._pede_arranque = -1; p1._pede_t = p1._relogio
			if p1.estado == "arranque" and c.get("ant", "") != "arranque": c["n%d" % p1._arr_dir] = int(c.get("n%d" % p1._arr_dir, 0)) + 1
			c["ant"] = p1.estado
			if f == 215: _fim(c.get("n1", 0) in [2, 3], "arranques em 3 s: %d" % c.get("n1", 0))
		"botao_gancho", "botao_agarrao", "botao_agarrao_longe", "botao_fuga", "agarrao_antigo":
			var tp: String = c["tipo"]
			if f == 1: p1.reiniciar(-26.0 if tp != "botao_agarrao_longe" else -90.0); p2.reiniciar(26.0 if tp != "botao_agarrao_longe" else 90.0); c["v"] = p2.vida
			if f == 20:
				if tp == "agarrao_antigo": Input.action_press("p1_dir"); solta.append([24, "p1_dir"])
				var bt: String = {"botao_gancho": "p1_gancho", "agarrao_antigo": "p1_direto"}.get(tp, "p1_agarrao")
				Input.action_press(bt); solta.append([22, bt])
			if tp == "botao_fuga" and p2.estado == "agarrado" and not c.has("pediu"): c["pediu"] = true; p2._buf = "agarrao"; p2._buf_t = p2._relogio
			if tp == "botao_gancho" and p1.golpe_nome == ("gancho" if p1.boneco.tem("gancho") else "soco_baixo"): c["foi"] = true
			if p1.estado == "agarrao": c["foi"] = true
			if f == 110:
				var tirou: float = c["v"] - p2.vida; var bom: bool = c.get("foi", false) and (tirou > 0.0) == (tp not in ["botao_agarrao_longe", "botao_fuga"])
				_fim(bom and p1.estado in ["parado", "andando", "agachado"], "%s saiu=%s tirou=%.0f fim=%s %s" % [tp, c.get("foi", false), tirou, p1.estado, avisos])
		"perfeita", "normal":
			if f == 5: main.p2.ia.roteiro = ["direto", "parado"]; main.p2.ia._passo = -1
			if c["tipo"] == "normal" and f == 5: Input.action_press("p1_esq"); Input.action_press("p1_baixo")
			if c["tipo"] == "perfeita" and p2.estado == "golpe" and p2.boneco.t >= float(p2.golpe["ativo"][0]) - 0.045 * p2.boneco.vel: Input.action_press("p1_esq")
			if p1.estado == "defendendo": c["def"] = true
			if f == 90: _fim(c.get("def", false) and avisos.has("DEFESA PERFEITA") == (c["tipo"] == "perfeita"), "defesa %s: %s %s" % [c["tipo"], c.get("def", false), avisos])
		"repelir", "repelir_longe", "repelir_sem_guarda", "repelir_perfeita":
			if f == 1 and c["tipo"] == "repelir_longe": main.p1.reiniciar(-39.0); main.p2.reiniciar(39.0)   # rival acertando de longe: o passo tem que chegar
			var pf: bool = c["tipo"] == "repelir_perfeita"
			if f == 5: main.p2.ia.roteiro = ["direto", "parado"]; main.p2.ia._passo = -1
			if f == 5 and not pf: Input.action_press("p1_esq"); Input.action_press("p1_baixo")
			if f == 6 and c["tipo"] == "repelir_sem_guarda": p1.guarda = 30.0
			if pf and p2.estado == "golpe" and p2.boneco.t >= float(p2.golpe["ativo"][0]) - 0.045 * p2.boneco.vel: Input.action_press("p1_esq")
			if p1.estado == "defendendo" and not c.has("t0"):
				c["t0"] = f; c["g"] = p1.guarda; c["v"] = p2.vida; c["d"] = absf(p2.position.x - p1.position.x)
				Input.action_release("p1_esq"); Input.action_release("p1_baixo"); Input.action_press("p1_dir")
			if c.has("t0") and f == int(c["t0"]) + 3: Input.action_press("p1_direto"); solta.append([f + 2, "p1_direto"])
			if c.has("t0"): c["longe"] = maxf(c.get("longe", 0.0), absf(p2.position.x - p1.position.x))
			if p1.golpe_nome == "repelir" and p1.estado == "golpe": c["foi"] = true; Input.action_release("p1_dir")
			if f == 90:
				var tirou: float = float(c.get("v", 0.0)) - p2.vida
				var txt := "%s: saiu=%s tirou=%.0f guarda %.0f>%.0f distância %.0f>%.0f" % [c["tipo"], c.get("foi", false), tirou, c.get("g", -1.0), p1.guarda, c.get("d", 0.0), c.get("longe", 0.0)]
				if c["tipo"] in ["repelir", "repelir_longe"]: print("  ", txt); _fim(c.get("foi", false) and tirou > 0.0 and tirou <= 32.0 and c["longe"] > c["d"] + 30.0, txt)
				else: _fim(c.has("t0") and not c.get("foi", false), txt)
		"rolar", "rolar_baixo":
			if f == 5: main.p2.ia.roteiro = ["rasteira", "parado"]; main.p2.ia._passo = -1
			if p1.estado == "caido" and not c.has("x"): c["x"] = p1.position.x; Input.action_press("p1_esq"); if c["tipo"] == "rolar_baixo": Input.action_press("p1_baixo")
			if p1.estado == "rolando":
				c["foi"] = true
				if not p1.invencivel: c["aberto"] = int(c.get("aberto", 0)) + 1
			if c.get("foi", false) and p1.estado != "rolando" and not c.has("fim"): c["fim"] = c["x"] - p1.position.x; Input.action_release("p1_esq")
			if f == 170:
				var tx := "%s: rolou=%s andou=%.0f aberto=%dq fim=%s" % [c["tipo"], c.get("foi", false), c.get("fim", 0.0), c.get("aberto", 0), p1.estado]
				if c["tipo"] == "rolar": print("  ", tx); _fim(c.get("foi", false) and c.get("fim", 0.0) > 40.0 and int(c.get("aberto", 0)) >= 6, tx)
				else: _fim(c.has("x") and not c.get("foi", false), tx)
		"rapido":
			if f == 5: main.p2.ia.roteiro = ["rasteira", "parado"]; main.p2.ia._passo = -1
			if p1.estado == "caido" and p1._deitou: Input.action_press("p1_cima"); c["t0"] = c.get("t0", f)
			if p1.estado == "levantando" and not c.has("t1"): c["t1"] = f; Input.action_release("p1_cima")
			if f == 150: _fim(c.has("t1") and c["t1"] - c["t0"] < 14, "levantar rapido %s %s" % [c.get("t0"), c.get("t1")])
