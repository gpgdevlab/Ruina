class_name Planetas
## Planetas do mapa de escolha de palco (data/planetas.json): nome, posição no mapa do espaço, aparência e, em
## "palcos", onde fica cada palco no globo (lon/lat em graus; "altura" 1 = no chão, maior = em órbita).
## Palco sem planeta no arquivo não some: entra sozinho no primeiro planeta, num lugar livre.

const ARQ := "res://data/planetas.json"
static var _cache := []

## [{...dados do planeta..., "lugares": [{"id", "nome", "lon", "lat", "altura"}, ...] de oeste para leste}, ...]
static func todos() -> Array:
	if not _cache.is_empty(): return _cache
	var d: Variant = JSON.parse_string(FileAccess.get_file_as_string(ARQ))
	var r: Array = d["planetas"] if d is Dictionary and d.has("planetas") else []
	var livres := {}
	for c in Cenarios.disponiveis(): livres[c["id"]] = c["nome"]
	for p in r:
		var l := []
		for id in p["palcos"]:
			if not livres.has(id): continue   # palco que ainda não existe
			var o: Dictionary = p["palcos"][id]
			l.append({"id": id, "nome": livres[id], "lon": float(o["lon"]), "lat": float(o["lat"]), "altura": float(o.get("altura", 1.0))})
			livres.erase(id)
		p["lugares"] = l
	if not r.is_empty():
		var i := 0
		for id in livres:
			r[0]["lugares"].append({"id": id, "nome": livres[id], "lon": 110.0 + i * 34.0, "lat": 18.0 - 32.0 * (i % 2), "altura": 1.0}); i += 1
		for p in r: p["lugares"].sort_custom(func(a, b): return a["lon"] < b["lon"])
	r = r.filter(func(p): return not p["lugares"].is_empty())
	_cache = r
	return r

## nome do planeta onde fica o palco ("" se não houver)
static func nome_do(id: String) -> String:
	for p in todos():
		for l in p["lugares"]:
			if l["id"] == id: return p["nome"]
	return ""
