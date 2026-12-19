class_name Cenarios
## Lista dos palcos. Cada palco é uma pasta com layout.json + PNGs lidos pelo CenarioPixel.
## O santuário original fica em assets/cenario_pixel/; os outros em assets/cenarios/<id>/.
## escolhido: definido pela tela de escolha (vazio = sorteio). --cenario=<id> na linha de comando força um.

const LISTA := [
	{"id": "santuario", "nome": "O SANTUÁRIO PARTIDO", "pasta": "res://assets/cenario_pixel/"},
]
static var escolhido := ""

static func ids() -> Array:
	var r := []
	for c in disponiveis(): r.append(c["id"])
	return r

## Só os palcos cuja pasta já tem layout.json (deixa o jogo abrir enquanto um palco está em produção).
static func disponiveis() -> Array:
	var r := []
	for c in LISTA:
		if FileAccess.file_exists(c["pasta"] + "layout.json"): r.append(c)
	for d in _extras():
		r.append(d)
	return r

## Palcos novos se registram sozinhos: assets/cenarios/<id>/info.json = {"nome": "...", "ordem": n}
static func _extras() -> Array:
	var r := []
	var base := "res://assets/cenarios/"
	var da := DirAccess.open(base)
	if da == null: return r
	var nomes := Array(da.get_directories()); nomes.sort()
	for id in nomes:
		var pasta: String = base + id + "/"
		if not FileAccess.file_exists(pasta + "layout.json"): continue
		var info: Variant = JSON.parse_string(FileAccess.get_file_as_string(pasta + "info.json")) if FileAccess.file_exists(pasta + "info.json") else {}
		if not (info is Dictionary): info = {}
		r.append({"id": id, "nome": str(info.get("nome", id.to_upper())), "pasta": pasta, "ordem": int(info.get("ordem", 50))})
	r.sort_custom(func(a, b): return int(a["ordem"]) < int(b["ordem"]))
	return r

static func pasta(id: String) -> String:
	for c in disponiveis():
		if c["id"] == id: return c["pasta"]
	return "res://assets/cenario_pixel/"

static func nome(id: String) -> String:
	for c in disponiveis():
		if c["id"] == id: return c["nome"]
	return "O SANTUÁRIO PARTIDO"

## Palco da próxima luta: argumento > escolha da tela > sorteio.
static func para_luta() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--cenario="): return a.split("=")[1]
	if escolhido != "" and escolhido != "aleatorio": return escolhido
	var l := ids()
	return l[randi() % l.size()] if not l.is_empty() else "santuario"
