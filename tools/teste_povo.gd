extends Node
# Regras do povo do palco, em 60 lutas seguidas de 25 s: 1 ou 2 assistem desde o começo, ninguém repete de uma luta
# para a outra, ninguém está em dois lugares, no máximo um passante espia por vez e só a plateia vibra.
# Uso: godot --headless --path . res://tools/teste_povo.tscn
func _ready() -> void:
	var antes := []; var falhas := 0; var conta := {}; var cheio := 0; var quadros := 0; var gente := []; var vibrou := 0; var espiou := 0
	for luta in 60:
		var c := CenarioPixel.new(); c.usar("bosque"); add_child(c); c.set_process(false)
		var pl: Array = c._povo.filter(func(p): return p["plateia"]).map(func(p): return p["id"])
		var ids: Array = c._povo.map(func(p): return p["id"]); gente.append(ids.size())
		if pl.size() < 1 or pl.size() > 2: falhas += 1; print("FALHA plateia ", pl)
		for i in pl:
			conta[i] = conta.get(i, 0) + 1
			if i in antes: falhas += 1; print("FALHA repetiu ", i)
		for i in ids:
			if ids.count(i) > 1: falhas += 1; print("FALHA duplicado ", i)
		antes = pl
		for q in 750:
			c._agito = 1.0 if q % 150 < 20 else 0.0
			c._mover_povo(1.0 / 30.0); quadros += 1
			var fora := 0
			for p in c._povo:
				var linha: int = (p["no"] as Sprite2D).frame / int(p["n"])
				if linha >= 2 and not p["plateia"]: fora += 1
				if linha == 3:
					vibrou += 1
					if not p["plateia"]: falhas += 1; print("FALHA vibrou fora da plateia")
			if fora > 1: falhas += 1
			if fora == 1: espiou += 1
		c.free()
	print("POVO lutas 60 falhas ", falhas, " | elfos por luta ", gente.min(), " a ", gente.max(), " | espectadores diferentes ", conta.size(), " | tempo com um passante espiando ", roundf(100.0 * espiou / quadros), "% | vibraram ", vibrou > 0)
	get_tree().quit(1 if falhas > 0 else 0)
