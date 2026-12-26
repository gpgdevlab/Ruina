extends SceneTree
## Confere o modo HISTÓRIA sem abrir tela: um planeta por luta, ruínas por último, só os chefes como inimigos, cada um no palco dele, falas do Rei
## para todos e textos que cabem na folha.  godot --headless --path . -s res://tools/teste_historia.gd
var erros := 0
func _init() -> void: _roda.call_deferred()
func _ok(c: bool, que: String) -> void:
	if not c:
		erros += 1
		if erros < 20: print("ERRO ", que)
func _roda() -> void:
	var MH = load("res://scripts/modo_historia.gd"); var tela = load("res://scripts/historia.gd").new()
	var tx: Dictionary = MH.texto(); var ordem: Array = load("res://scripts/personagens.gd").ORDEM
	var mundo_de := {}
	var dados: Dictionary = load("res://scripts/personagens.gd").DADOS
	for m in load("res://scripts/planetas.gd").todos():
		_ok(tx["sinais"].get(m["id"], []).size() >= 3, "sem sinais: " + m["id"])
		for l in m["lugares"]: mundo_de[l["id"]] = m["nome"]
	var primeiros := {}; var palcos := {}
	for semente in 1500:
		var j: String = ordem[semente % ordem.size()]
		MH.iniciar(j, semente)
		_ok(MH.rivais.size() == 7 and MH.viagem.size() == 6, "tamanho da viagem"); _ok(j not in MH.rivais, "luta contra si mesmo")
		var vistos := {}; var rs := {}
		for i in 6:
			MH.luta = i
			var o: Dictionary = MH.parada(); vistos[o["mundo"]] = 1; rs[MH.rivais[i]] = 1; palcos[o["palco"]] = int(palcos.get(o["palco"], 0)) + 1
			_ok(MH.palco_da_luta() == o["palco"] and mundo_de[o["palco"]] == o["mundo"], "palco fora do mundo"); _ok(o["palco"] != "coracao", "coração antes do Rei")
			var r: String = MH.rivais[i]; _ok(r in MH.secundarios() and not r in ordem, "lutador comum como inimigo: " + r)
			_ok(o["palco"] == dados[r]["chefe_em"] and o["sinal"] != "", "chefe fora do palco dele ou sem sinal: " + r); primeiros[MH.rivais[0]] = 1
		_ok(vistos.size() == 6 and rs.size() == 6, "mundo ou rival repetido"); _ok(MH.viagem[5]["mundo"] == "A RUÍNA", "ruínas não são a última")
		MH.luta = 6; _ok(MH.palco_da_luta() == "coracao" and MH.parada().is_empty(), "palco do Rei")
	_ok(primeiros.size() == 5, "a ordem não está sendo sorteada")
	for f in tx["prologo"]: _ok(tela._quebrar(f, 408).size() <= 6, "prólogo comprido: " + f)
	var s: Dictionary = tx["solennar"]; var falas := [s["fala"], s["motivo"], s["derrota"]]
	for r in MH.secundarios():
		falas.append(tx["lutadores"][r]["provocacao"])
		for f in tx["lutadores"][r]["encontro"]: _ok(tela._quebrar(f, 408).size() <= 4, "encontro comprido: " + f)
	var SK: GDScript = load("res://scripts/skins.gd")   # só agora: ele depende do Som, que ainda não existe quando este arquivo compila
	for id in ordem:
		_ok(s["para"].has(id), "o Rei não fala com " + id); falas.append(s["para"].get(id, "")); falas.append(tx["lutadores"][id]["resposta_ao_rei"])
		var c: String = tx["lutadores"][id].get("casa", ""); _ok(c == "" or mundo_de.has(c), "casa não existe: " + c)
		_ok(MH.terra_de(id)["nome"] != "", "sem planeta nem origem: " + id); _ok(c == "" or MH.terra_de(id)["nome"] == mundo_de[c], "planeta errado: " + id)
		for r in tx["lutadores"][id].get("skins", {}): _ok(SK.opcoes(id).any(func(o): return o[0] == r), "texto de roupa que não existe: %s %s" % [id, r])
		for o in SK.opcoes(id):   # motivo e final cabem na tela com qualquer roupa
			var dl: Dictionary = MH.dados_lutador(id, o[0]); _ok(tela._quebrar(dl["motivo"], 408).size() <= 6, "motivo comprido: %s %s" % [id, o[0]])
			for f in dl["final"]: _ok(tela._quebrar(f, 408).size() <= 6, "final comprido: %s %s" % [id, o[0]])
	for f in falas: _ok(tela._quebrar("\u201c" + f + "\u201d", 432).size() <= 3, "fala não cabe: " + f)
	for m in tx["sinais"]:
		for f in tx["sinais"][m]: _ok(tela._quebrar(f, 408).size() <= 4, "sinal comprido: " + f)
	print("HISTÓRIA %s: 1500 viagens, %d erros, %d palcos usados, %d chefes diferentes na primeira luta" % ["OK" if erros == 0 else "FALHOU", erros, palcos.size(), primeiros.size()])
	tela.free(); quit(0 if erros == 0 else 1)
