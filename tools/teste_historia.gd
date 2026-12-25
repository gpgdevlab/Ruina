extends SceneTree
## Confere o modo HISTÓRIA sem abrir tela: um planeta por luta, ruínas por último, casa de cada um respeitada, falas do Rei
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
	var em_casa := 0; var com_casa := 0; var palcos := {}
	for semente in 1500:
		var j: String = ordem[semente % ordem.size()]
		MH.iniciar(j, semente)
		_ok(MH.rivais.size() == 7 and MH.viagem.size() == 6, "tamanho da viagem"); _ok(j not in MH.rivais, "luta contra si mesmo")
		var vistos := {}; var rs := {}
		for i in 6:
			MH.luta = i
			var o: Dictionary = MH.parada(); vistos[o["mundo"]] = 1; rs[MH.rivais[i]] = 1; palcos[o["palco"]] = int(palcos.get(o["palco"], 0)) + 1
			_ok(MH.palco_da_luta() == o["palco"] and mundo_de[o["palco"]] == o["mundo"], "palco fora do mundo"); _ok(o["palco"] != "coracao", "coração antes do Rei")
			var casa: String = tx["lutadores"][MH.rivais[i]].get("casa", "")
			if casa != "": com_casa += 1; em_casa += int(casa == o["palco"])
		_ok(vistos.size() == 6 and rs.size() == 6, "mundo ou rival repetido"); _ok(MH.viagem[5]["mundo"] == "A RUÍNA", "ruínas não são a última")
		var seg: Array = MH.rivais.filter(func(r): return r in MH.secundarios()); _ok(seg.size() == 1, "um chefe secundário por viagem")
		for r in seg: _ok(MH.viagem[MH.rivais.find(r)]["palco"] == dados[r]["chefe_em"] and not r in ordem, "chefe secundário fora do palco dele")
		MH.luta = 6; _ok(MH.palco_da_luta() == "coracao" and MH.parada().is_empty(), "palco do Rei")
	var s: Dictionary = tx["solennar"]; var falas := [s["fala"], s["motivo"], s["derrota"]]
	for r in MH.secundarios():
		falas.append(tx["lutadores"][r]["provocacao"])
		for f in tx["lutadores"][r]["encontro"]: _ok(tela._quebrar(f, 408).size() <= 4, "encontro comprido: " + f)
	for id in ordem:
		_ok(s["para"].has(id), "o Rei não fala com " + id); falas.append(s["para"].get(id, "")); falas.append(tx["lutadores"][id]["resposta_ao_rei"])
		var c: String = tx["lutadores"][id].get("casa", ""); _ok(c == "" or mundo_de.has(c), "casa não existe: " + c)
	for f in falas: _ok(tela._quebrar("\u201c" + f + "\u201d", 432).size() <= 3, "fala não cabe: " + f)
	for m in tx["sinais"]:
		for f in tx["sinais"][m]: _ok(tela._quebrar(f, 408).size() <= 4, "sinal comprido: " + f)
	print("HISTÓRIA %s: 1500 viagens, %d erros, em casa %d de %d, %d palcos usados (o menos: %d, o mais: %d)" % ["OK" if erros == 0 else "FALHOU", erros, em_casa, com_casa, palcos.size(), palcos.values().min(), palcos.values().max()])
	tela.free(); quit(0 if erros == 0 else 1)
