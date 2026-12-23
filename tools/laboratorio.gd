extends Node
# Laboratório de golpes: joga cada golpe, sequência e especial de verdade (cena da luta, entradas simuladas) contra
# um boneco parado e mede o que acontece.
#   vantagem   quadros (60 fps) que sobram para quem bateu depois de acertar / de ser defendido, golpe por golpe
#   especiais  preparação, vantagem acertando/defendido, e quanto fica aberto no vazio
#   lacos      repetir o mesmo golpe no canto, andando para a frente entre um e outro: quantos o rival não consegue interromper
#   combos     todas as sequências que o estilo permite: quais o rival não consegue interromper e quanto tiram
# Uso: godot --headless --fixed-fps 60 --path . res://tools/laboratorio.tscn -- --ids=THOR,NYRA --saida=/tmp/lab.jsonl [--so=vantagem,combos,especiais]

class Mao extends Node:   # no lugar da CPU: aperta o que o laboratório mandar
	var fila := []            # [[condição, entrada]]; a condição recebe o lutador
	var segura := {}
	var rng := RandomNumberGenerator.new()
	var agressividade := 0.0
	var roteiro := []
	var ultima := {}
	var livre := Callable()   # decide a entrada quadro a quadro (laços)
	func decidir(eu: Lutador) -> Dictionary:
		var e := {"x": 0.0, "y": 0.0}
		if livre.is_valid(): e.merge(livre.call(eu), true)
		e.merge(segura, true)
		if not fila.is_empty() and fila[0][0].call(eu):
			e.merge(fila.pop_front()[1], true)
		ultima = e
		return e

const LIVRES := ["parado", "andando", "agachado", "arranque"]
const NORMAIS := ["jab", "direto", "chute", "chute_alto", "soco_baixo", "rasteira", "gancho"]
const APERTA := {"jab": {"jab": true}, "direto": {"direto": true}, "chute": {"chute": true}, "chute_alto": {"chute_alto": true},
	"soco_baixo": {"jab": true, "y": 1.0}, "rasteira": {"chute": true, "y": 1.0}, "gancho": {"direto": true, "y": 1.0}, "esp1": {"especial": true, "forca": "forte"}, "esp2": {"especial2": true, "forca": "forte"}}

var main: Node
var a: Lutador
var b: Lutador
var ma: Mao
var mb: Mao
var ids := []
var saida := ""
var so := ["vantagem", "especiais", "combos", "lacos"]
var _hits := []

func _ready() -> void:
	process_physics_priority = 3000
	for x in OS.get_cmdline_user_args():
		if x.begins_with("--ids="): ids = Array(x.split("=")[1].split(","))
		if x.begins_with("--saida="): saida = x.split("=")[1]
		if x.begins_with("--so="): so = Array(x.split("=")[1].split(","))
	Engine.max_fps = 0
	Personagens.p1_humano = false; Personagens.p2_humano = false
	_tudo.call_deferred()

func _tudo() -> void:
	for id in ids:
		Personagens.p1 = id; Personagens.p2 = "YSOLDE"   # rival de tamanho médio, igual para todos
		main = load("res://scenes/main.tscn").instantiate()
		main._sem_chegada = true
		add_child(main)
		a = main.p1; b = main.p2
		ma = Mao.new(); mb = Mao.new()
		a.ia.queue_free(); b.ia.queue_free()
		a.add_child(ma); b.add_child(mb); a.ia = ma; b.ia = mb
		b.acertou.connect(func(_x, _y, dano, _p, defendeu): _hits.append([Engine.get_physics_frames(), dano, defendeu, b.sofridos]))
		var o := {"id": id, "estilo": Estilos.DE.get(id, "")}
		if "vantagem" in so: o["vantagem"] = await _vantagens()
		if "especiais" in so: o["especiais"] = await _especiais()
		if "combos" in so: o["combos"] = await _combos()
		if "lacos" in so: o["lacos"] = await _lacos()
		var f := FileAccess.open(saida, FileAccess.READ_WRITE if FileAccess.file_exists(saida) else FileAccess.WRITE)
		f.seek_end(); f.store_line(JSON.stringify(o)); f.close()
		main.free()
	get_tree().quit()

func _prepara(dist: float, defende := "", canto := false) -> void:
	main.vitorias = [0, 0]; main.round_atual = 1; main.fim_de_partida = false; main._transformou = true
	main._comecar_round()
	main.estado = "luta"; main.tempo = 99.0
	a.controle = true; b.controle = true
	a.vida_max = 9000.0; b.vida_max = 9000.0; a.vida = 9000.0; b.vida = 9000.0
	a.espera_uso.clear(); a.frascos = 0
	var x0: float = a.limite_x - 4.0 - dist if canto else -dist * 0.5
	a.position.x = x0; b.position.x = x0 + dist
	ma.fila = []; ma.segura = {}; ma.livre = Callable(); mb.fila = []
	mb.segura = {"": {}, "pe": {"x": 1.0}, "baixo": {"x": 1.0, "y": 1.0}}[defende]
	_hits = []
	for i in 3: await get_tree().physics_frame
	a.position.x = x0; b.position.x = x0 + dist   # quem segura "trás" anda um pouco: volta para o lugar

## distância em que o golpe encosta bem (perto do alcance, sem ser a pontinha)
func _dist(g: String) -> float:
	return clampf(float(a.golpes[g]["alcance"]) + b.frente_corpo() - 16.0, 50.0, 150.0)

func _vantagens() -> Dictionary:
	var r := {}
	for g in NORMAIS:
		var d: Dictionary = a.golpes[g]
		var linha := {"dano": d["dano"], "alc": roundi(d["alcance"]), "prep": roundi(float(d["ativo"][0]) / (float(d["vel"]) * float(d["acel"])) * 60.0)}
		for modo in ["", "defende"]:
			var pos: String = "" if modo == "" else ("baixo" if d["altura"] == "baixo" else "pe")
			var res := []
			var dist := _dist(g)
			while true:   # chega mais perto até encostar
				await _prepara(dist, pos)
				res = await _solta(g)
				if not _hits.is_empty() or dist <= 50.0: break
				dist = maxf(50.0, dist - 12.0)
			linha["acerta" if modo == "" else "defendido"] = res[0]
			if modo != "": linha["afasta"] = res[1]
		r[g] = linha
	return r

## aperta e espera os dois ficarem livres: [vantagem em quadros, distância final] ou [null, …] se não encostou
func _solta(g: String) -> Array:
	ma.fila = [[func(_l): return true, APERTA[g]]]
	var la := -1; var lb := -1; var ini := Engine.get_physics_frames(); var foi := false; var caiu := false
	for i in 260:
		await get_tree().physics_frame
		var q := Engine.get_physics_frames() - ini
		if a.estado not in LIVRES: foi = true; la = -1
		elif foi and la < 0: la = q
		if not _hits.is_empty():
			if b.estado in ["caido", "queda"]: caiu = true
			if b.estado not in LIVRES: lb = -1
			elif lb < 0: lb = q
		if foi and la >= 0 and (lb >= 0 or (_hits.is_empty() and main.projeteis.is_empty())): break
	if _hits.is_empty() or la < 0 or lb < 0: return [null, 0]
	return ["cai" if caiu else lb - la, roundi(absf(a.position.x - b.position.x))]

func _especiais() -> Array:
	var r := []
	for k in a.especiais.size():
		var e: Dictionary = a.especiais[k]
		var o := {"nome": e.get("nome", "?"), "tipo": e.get("tipo", ""), "dano": 0.0}
		for modo in ["", "pe"]:
			for dist in [58.0, 90.0, 130.0, 180.0]:
				await _prepara(dist, modo)
				var ini := Engine.get_physics_frames()
				var res := await _solta("esp%d" % (k + 1))
				if _hits.is_empty(): continue
				if modo == "" and not o.has("prep"): o["prep"] = int(_hits[0][0]) - ini
				if modo == "":
					var tot := 0.0
					for h in _hits: if not h[2]: tot += float(h[1])
					o["dano"] = maxf(float(o["dano"]), tot)
				o.get_or_add("acerta" if modo == "" else "defendido", {})[str(int(dist))] = res[0] if _hits.any(func(h): return h[2] == (modo != "")) else "passou a guarda"
		await _prepara(330.0)   # no vazio: quanto tempo fica sem poder agir
		var t0 := Engine.get_physics_frames(); var foi := false
		ma.fila = [[func(_l): return true, APERTA["esp%d" % (k + 1)]]]
		for i in 300:
			await get_tree().physics_frame
			if a.estado == "especial": foi = true
			elif foi and a.estado in LIVRES: break
		o["vazio"] = Engine.get_physics_frames() - t0
		r.append(o)
	return r

## todas as sequências do estilo a partir de cada golpe, jogadas quadro a quadro
func _combos() -> Array:
	var r := []
	var pilha := []
	for g in NORMAIS: pilha.append([g])
	while not pilha.is_empty():
		var seq: Array = pilha.pop_back()
		var res := await _joga(seq)
		if res.is_empty(): continue
		r.append(res)
		if res["golpes"] < seq.size(): continue     # não ligou: o que vem depois também não
		if seq.size() >= 5 or String(seq[-1])[0] in "^_" or String(seq[-1]).begins_with("esp"): continue
		if res["levantou"]:   # rival no alto: pulo atrás dele (^) ou golpe em pé quando ele desce (_)
			for n in ["^jab", "^chute", "_jab", "_direto", "_chute", "_chute_alto"]: pilha.append(seq + [n])
		if res["caiu"]: continue
		for n in res["emendas"]: pilha.append(seq + [n])
		for k in a.especiais.size():
			if a.golpes[seq[-1]]["forca"] == "fraco": pilha.append(seq + ["esp%d" % (k + 1)])
	return r

func _joga(seq: Array) -> Dictionary:
	await _prepara(minf(_dist(seq[0]), 78.0))
	var emendas := []; var levantou := false
	ma.fila = [[func(_l): return true, APERTA[seq[0]]]]
	for i in range(1, seq.size()):
		var c := i
		if seq[c].begins_with("^"):
			for _k in 4: ma.fila.append([func(l: Lutador): return (l._levantou and l.congelado <= 0.02) or l.estado == "pulo", {"y": -1.0}])   # segura cima (um quadro só se perde no congelamento)
			ma.fila.append([func(l: Lutador): return l.estado == "pulo" and l.golpe.is_empty() and l.tempo_estado > 0.2 and absf(b.position.x - l.position.x) < 70.0, APERTA[seq[c].substr(1)]])
			continue
		if seq[c].begins_with("_"):
			var g: String = seq[c].substr(1)
			var prep := float(a.golpes[g]["ativo"][0]) / (float(a.golpes[g]["vel"]) * float(a.golpes[g]["acel"]))
			ma.fila.append([func(l: Lutador): return l.estado in LIVRES and b.estado == "queda" and b.position.y + b.vel.y * prep + 0.5 * Lutador.GRAVIDADE * prep * prep > -46.0, APERTA[g]])
			continue
		ma.fila.append([func(l: Lutador): return l.estado == "golpe" and l.corrente == c - 1 and l.contato_golpe == "acertou" and l.congelado <= 0.0, APERTA[seq[c]]])
	var parado := 0; var comecou := false; var maximo := 0; var dano := 0.0; var caiu := false
	for i in 420:
		await get_tree().physics_frame
		if a.estado not in LIVRES: comecou = true
		if a.estado == "golpe" and a.corrente == seq.size() - 1 and a.contato_golpe == "acertou" and emendas.is_empty(): emendas = a.emendas()
		if b.estado in ["caido", "queda"]: caiu = true
		if a._levantou and not _hits.is_empty() and _hits.size() >= seq.size(): levantou = true
		parado = parado + 1 if comecou and a.estado in LIVRES and b.estado in LIVRES and main.projeteis.is_empty() else 0
		if parado > 2: break
	for h in _hits:
		if int(h[3]) == 1 and maximo > 0: break   # o rival já tinha se recuperado: acabou a sequência
		maximo = int(h[3]); dano += float(h[1])
	if _hits.is_empty(): return {}
	return {"seq": ">".join(PackedStringArray(seq)), "golpes": maximo, "dano": roundi(dano), "caiu": caiu, "levantou": levantou, "emendas": emendas, "t": int(_hits[-1][0]) - int(_hits[0][0])}

func _lacos() -> Dictionary:
	var r := {}
	for g in ["jab", "soco_baixo", "chute", "direto"]:
		await _prepara(52.0, "", true)
		var alcance := _dist(g) + 8.0
		ma.livre = func(l: Lutador) -> Dictionary:
			if l.estado not in LIVRES: return {}
			if absf(b.position.x - l.position.x) <= alcance: return APERTA[g]
			return {"x": 1.0}
		var maximo := 0; var dano := 0.0
		for i in 60 * 6:
			await get_tree().physics_frame
			if not _hits.is_empty() and b.estado in LIVRES: break
		for h in _hits:
			if int(h[3]) == 1 and maximo > 0: break
			maximo = int(h[3]); dano += float(h[1])
		r[g] = [maximo, roundi(dano)]
	return r
