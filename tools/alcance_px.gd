extends Node
# Mede nos sprites quanto o desenho (punho, arma, pé) passa do osso que acerta e grava data/alcance_golpes.json ("alem",
# em metros). A medida sai do mesmo osso que o jogo usa em cada golpe: antes saía sempre da mão, e quem passou a acertar
# com a ponta da arma somava o cabo inteiro (a glaive da Crysse pegava quase um metro além da lâmina).
# Rode de novo quando mudar a folha de um lutador ou o "ossos" de um golpe; depois confira com tools/medir_acerto.tscn.
# Uso: godot --headless --path . res://tools/alcance_px.tscn [-- CRYSSE,VAELOR]
const SAIDA := "res://data/alcance_golpes.json"
const BURACO := 3   # px vazios seguidos que encerram a ponta (não pega cabelo nem capa soltos na mesma linha)

var _imagens := {}

func _ready() -> void:
	_medir.call_deferred()

func _medir() -> void:
	var ids: Array = Personagens.DADOS.keys()
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: ids = Array(args[0].split(","))
	var tudo: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(SAIDA))
	for id in ids:
		var l: Lutador = load("res://scripts/lutador.gd").new()
		l.personagem = id
		add_child(l)
		var res := {}
		for g in l.golpes: res[g] = snappedf(_ponta(l, l.golpes[g]), 0.001)
		var antes: Dictionary = tudo.get(id, {})
		var mudou := []
		for g in res:
			if absf(res[g] - float(antes.get(g, res[g]))) > 0.03: mudou.append("%s %.2f>%.2f" % [g, antes[g], res[g]])
		tudo[id] = res
		print("%-9s %s" % [id, ", ".join(mudou)])
		l.queue_free()
	var f := FileAccess.open(SAIDA, FileAccess.WRITE)
	f.store_string(JSON.stringify(tudo, "\t", false) + "\n")
	f.close()
	get_tree().quit()

## mediana, nos quadros em que o golpe acerta, de quanto o desenho continua depois do osso na direção do membro
func _ponta(l: Lutador, d: Dictionary) -> float:
	var qs: Array = l.boneco.anim_de(d["anim"])["quadros"]
	var medidas := []
	for i in range(roundi(d["ativo"][0] * l.boneco.fps), maxi(1, ceili(d["ativo"][1] * l.boneco.fps - 0.001))):
		var q: Dictionary = qs[mini(i, qs.size() - 1)]
		var o: Vector2 = q["ossos"].get(d["osso"], Vector2.ZERO)
		var b: Vector2 = q["ossos"].get(d["base"], o)
		var dir := Vector2(o.x - b.x, b.y - o.y)
		dir = dir.normalized() if dir.length() > 0.01 else Vector2.RIGHT
		medidas.append(_continua(q["tex"], Vector2(q["origem"]) + Vector2(o.x, -o.y) * l.ppm, dir, maxf(3.0, d["raio"] * l.ppm)))
	medidas.sort()
	return medidas[medidas.size() / 2] / l.ppm

func _continua(tex: AtlasTexture, ponto: Vector2, dir: Vector2, banda: float) -> float:
	if not _imagens.has(tex.atlas): _imagens[tex.atlas] = tex.atlas.get_image()
	var img: Image = _imagens[tex.atlas]
	var r := Rect2i(tex.region)
	var fim := 0.0
	var vazio := 0
	var t := 0.0
	while vazio <= BURACO and t < 90.0:
		var achou := false
		for s in range(-int(banda), int(banda) + 1):
			var p := Vector2i(ponto + dir * t + dir.orthogonal() * s)
			if p.x >= 0 and p.y >= 0 and p.x < r.size.x and p.y < r.size.y and img.get_pixelv(r.position + p).a > 0.5: achou = true; break
		if achou: fim = t; vazio = 0
		else: vazio += 1
		t += 1.0
	return fim
