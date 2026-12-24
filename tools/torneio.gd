extends Node
# Torneio CPU x CPU para medir o equilíbrio e o ritmo das lutas. Cada round é independente (sem intro nem comemoração).
# Uso: godot --headless --fixed-fps 60 --path . res://tools/torneio.tscn -- --pares=THOR,NYRA;KESSA,ROMA --rounds=12 --saida=/tmp/t.jsonl [--semente=7]
# Escreve uma linha JSON por par. Resumo: python3 tools/torneio_resumo.py /tmp/t.jsonl
# (cena, e não -s, para os autoloads Som/Passinho/Skins existirem)

var pares := []
var rounds := 12
var saida := ""
var semente := 7
var main: Node
var m := {}          # medidas do par atual
var r := {}          # medidas do round atual
var k := -1
var feitos := 0
var ant := ["", ""]
var lev := [-9.0, -9.0]   # quando cada um acabou de levantar (s do round)

func _ready() -> void:
	process_physics_priority = 2000
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--pares="):
			for p in a.split("=")[1].split(";"): pares.append(Array(p.split(",")))
		if a.begins_with("--rounds="): rounds = int(a.split("=")[1])
		if a.begins_with("--saida="): saida = a.split("=")[1]
		if a.begins_with("--semente="): semente = int(a.split("=")[1])
	Engine.max_fps = 0
	Personagens.p1_humano = false; Personagens.p2_humano = false; Personagens.treino = false
	_par.call_deferred()

func _par() -> void:
	if main: main.free()
	k += 1
	if k >= pares.size():
		get_tree().quit(); return
	Personagens.p1 = pares[k][0]; Personagens.p2 = pares[k][1]
	main = load("res://scenes/main.tscn").instantiate()
	main._sem_chegada = true
	add_child(main)
	for i in 2:
		var p: Lutador = [main.p1, main.p2][i]
		p.ia.rng.seed = semente * 1000003 + hash(p.personagem) * 31 + i
		p.acertou.connect(_acerto)
		p.aviso_luta.connect(_aviso)
	m = {"a": pares[k][0], "b": pares[k][1], "rounds": [], "lados": [_vazio(), _vazio()]}
	feitos = 0
	_round()

func _vazio() -> Dictionary:
	return {"usos": {}, "acertos": {}, "defendidos": {}, "dano": {}, "seqs": [], "avisos": {}, "oki": 0, "levantou": 0, "rolou": 0, "livre": 0, "preso": 0, "longe": 0}

func _round() -> void:
	main.vitorias = [0, 0]; main.round_atual = 1; main.fim_de_partida = false; main._transformou = true
	main._comecar_round()
	main.t_estado = 9.0; main._mostrar("LUTEM!")   # pula a intro
	r = {"t": 0.0, "lider": 0, "viradas": 0, "pior": [0.0, 0.0]}
	ant = ["", ""]; lev = [-9.0, -9.0]

func _nome(a: Lutador, d: Lutador) -> String:
	if d.veio_especial or a.estado == "especial" or a.golpe_nome == "especial":
		return "esp%d" % (a.esp_i + 1)
	return a.golpe_nome if a.golpe_nome != "" else "?"

func _acerto(a: Lutador, d: Lutador, dano: float, _pt: Vector2, defendeu: bool) -> void:
	if a == null or main == null or r.is_empty(): return
	var i := 0 if a == main.p1 else 1
	var l: Dictionary = m["lados"][i]
	var n := _nome(a, d)
	if defendeu:
		l["defendidos"][n] = l["defendidos"].get(n, 0) + 1; return
	l["acertos"][n] = l["acertos"].get(n, 0) + 1
	l["dano"][n] = l["dano"].get(n, 0.0) + dano
	if d.sofridos >= 2 and not l["seqs"].is_empty():
		var s: Array = l["seqs"][-1]
		s[0] = d.sofridos; s[1] = roundi(d._dano_sofrido); s[2] += ">" + n
	else: l["seqs"].append([1, roundi(dano), n])
	if r["t"] - float(lev[1 - i]) < 0.35: l["oki"] += 1

func _aviso(q: Lutador, txt: String) -> void:
	if main == null: return
	var l: Dictionary = m["lados"][0 if q == main.p1 else 1]
	if "GOLPES" in txt: return
	l["avisos"][txt] = l["avisos"].get(txt, 0) + 1

func _physics_process(dt: float) -> void:
	if main == null or r.is_empty(): return
	var ps := [main.p1, main.p2]
	if main.estado == "luta":
		r["t"] += dt
		for i in 2:
			var p: Lutador = ps[i]; var l: Dictionary = m["lados"][i]
			var ch: String = p.estado + ":" + p.golpe_nome + (str(p.corrente) if p.estado == "golpe" else "") + (str(p.jabs) if p.golpe_nome == "jab" else "")
			if ch != ant[i]:
				if p.golpe_nome != "" and p.estado in ["golpe", "pulo", "especial", "agarrao"]:
					var n: String = "esp%d" % (p.esp_i + 1) if p.estado == "especial" else p.golpe_nome
					l["usos"][n] = l["usos"].get(n, 0) + 1
				if ant[i].begins_with("levantando") or ant[i].begins_with("rolando"):
					lev[i] = r["t"]; l["levantou"] += 1
					if ant[i].begins_with("rolando"): l["rolou"] += 1
				ant[i] = ch
			if p.estado in ["parado", "andando", "agachado", "arranque", "pouso"]: l["livre"] += 1
			elif p.estado in ["atordoado", "defendendo", "preso", "queda", "caido", "levantando", "rolando", "agarrado"]: l["preso"] += 1
			if absf(ps[0].position.x - ps[1].position.x) > 150.0: l["longe"] += 1
		var dif: float = main.p1.vida / main.p1.vida_max - main.p2.vida / main.p2.vida_max
		if absf(dif) > 0.05 and int(signf(dif)) != r["lider"]:
			if r["lider"] != 0: r["viradas"] += 1
			r["lider"] = int(signf(dif))
		r["pior"][0] = minf(r["pior"][0], dif); r["pior"][1] = minf(r["pior"][1], -dif)
	elif main.estado in ["ko", "tempo"]:
		var v := 0
		if main.vencedor == main.p1: v = 1
		elif main.vencedor == main.p2: v = 2
		m["rounds"].append([v, main.estado, snappedf(r["t"], 0.1), roundi(main.p1.vida), roundi(main.p2.vida), r["viradas"],
			snappedf(r["pior"][v - 1], 0.01) if v > 0 else 0.0])
		feitos += 1
		if feitos >= rounds:
			r = {}
			var f := FileAccess.open(saida, FileAccess.READ_WRITE if FileAccess.file_exists(saida) else FileAccess.WRITE)
			f.seek_end(); f.store_line(JSON.stringify(m)); f.close()
			_par.call_deferred()
		else: _round()
