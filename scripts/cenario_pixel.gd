class_name CenarioPixel
extends Node2D
## Palco pixel "O Santuário Partido" (fliperama anos 90, tela base 480x270).
## Mundo em pixels: chão dos lutadores em y = 0, arena x ±480, câmera sem zoom com centro em x ∈ [-240, 240]
## e y = -101 (sobe até ~-141 nos pulos). Todas as camadas são PNG de paleta única (~52 cores), alfa binário,
## lidas de res://assets/cenario_pixel/ conforme layout.json (gerado por script).
##
## Paralaxe: cada camada tem fator f (horizontal) e fy (vertical); com a câmera deslocada de off = centro - (0,-101):
##   posição = base + (roundf(off.x*(1-f)), roundf(off.y*(1-fy)))
## (deslocamentos inteiros => as camadas nunca tremem entre si). O chão é rolado LINHA A LINHA (como os
## fliperamas): a linha y tem f = (y + E)/E, então as juntas das lajes giram em perspectiva em volta dos lutadores.
##
## Uso: var c := CenarioPixel.new(); add_child(c)  # antes dos lutadores
##      c.configurar(camera)                       # opcional (sem isso usa a câmera atual do viewport)
##      c.impacto(ponto, dano, defendeu)           # runas do chão acendem, fantasmas vibram, fragmentos tremem
##      c.pulsar_runas(forca)                      # início de round / nocaute
## z_index: fundo de -110 a -33 (relativos a este nó); vagalumes da frente em 25. Lutadores 10, FX 20.

const CHAO_Y := 0
const ARENA := 480
const DIR := "res://assets/cenario_pixel/"   # santuário (padrão e reserva de texturas comuns)
var dir := DIR                               # pasta do palco desta instância (Cenarios.pasta(id))
const CAM0 := Vector2(0, -101)

var camera: Camera2D
var centro_fixo := Vector2.INF   # menus: centro da "câmera" dado à mão (sem Camera2D)
var _lay: Dictionary = {}
var _itens: Array = []        # {no, base, f, fy}
var _faixas: Array = []       # {no, y, f, fy, vel, w, h}
var _linhas_chao: Array = []  # {no, x0, f}
var _chao_h := 0
var _chao_quadro := -1
var _anims: Array = []        # {no, n, fps, fase}
const GAVETA_T := 2.2
var _gavetas: Array = []      # {no, it, luz, t}: t = quanto falta para fechar
var _runas_arco: Array = []   # {no, glifo, i}
var _olhos: Array = []
var _frags: Array = []        # {it, fase}
var _fantasmas: Array = []    # {no, fase, sumir}
var _brilhos: Array = []      # {no, t, ativo}
var _pontos_brilho: Array = []
var _vagas: Array = []        # {it, c, ax, ay, w1, w2, p1, p2, pisca, fase}
var _t := 0.0
var _t_anim := 0.0           # relógio dos animados: corre mais rápido quando o palco é sacudido
var _vida: Array = []
var _runas := 0.0             # 0..3 (brilho das runas do chão / arco)
var _agito := 0.0             # fantasmas animados
var _tranco := 0.0            # fragmentos sacodem
var _prox_brilho := 0.5
var _off_ant := Vector2(INF, INF)  # deslocamento da câmera no quadro anterior (só reposiciona o que mudou)
var _rnd := RandomNumberGenerator.new()
var _pulsos: Array = []       # {no, a0, a1, per}: luz que pulsa (mistura aditiva, alfa em degraus)
var _por_tex := {}            # textura -> nós (a chegada esconde e mostra camadas pelo nome do PNG)
var pulso_extra := 0.0        # a chegada acende os pulsos além do normal logo depois do impacto
# povo do palco (chave opcional "povo"): figurantes que andam por um caminho, param e cuidam da vida. A cada luta
# são sorteados quais aparecem e um ou dois que assistem desde o começo; só esses reagem aos golpes fortes.
var _povo: Array = []         # {it, no, n, g, x, dir, vel, modo, t, cd, fps, plateia}
var _sorte := RandomNumberGenerator.new()   # sorteio próprio: não mexe na sequência fixa dos outros enfeites
static var _viram_antes: Array = []   # quem assistiu à luta anterior não assiste à seguinte
const POVO_ANDA := 0
const POVO_PARA := 1
const POVO_VE := 2
const POVO_VIBRA := 3
var mare: MarePalco = null    # água que sobe pela areia (chave opcional "mare")
var espelho: EspelhoPalco = null   # gelo que reflete a luta com atraso (chave opcional "espelho")
var ceu_gira: CeuPalco = null      # estrelas que giram (chave opcional "ceu_gira")
var _frutas: Array = []       # {it, no, d, a}: planetinhas que rodam num anel (chave opcional "frutas")
var _corda := 0.0              # as frutas correm depois de um golpe forte
var _andam: Array = []        # {it, vx, x0, x1}: animados que andam (chave opcional "anda": [vx, x_min, x_max])

func _ready() -> void:
	process_priority = 100        # depois de quem move a câmera
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_rnd.seed = 1234
	var txt := FileAccess.get_file_as_string(dir + "layout.json")
	_lay = JSON.parse_string(txt) if txt != "" else {}
	if _lay.is_empty():
		push_error("CenarioPixel: layout.json não encontrado em " + dir)
		return
	_montar()
	# vida extra (bandos no céu, partículas do ambiente, pedrinhas no impacto)
	var id := dir.trim_suffix("/").get_file()
	var f: Array = _lay.get("fundo_rgb", [60, 40, 90])
	for m in ([] if Particulas.desligado else ["longe", "perto"]):
		var v := VidaCenario.new(); v.preparar(self, id, m, Color8(int(f[0]), int(f[1]), int(f[2])))
		add_child(v); _vida.append(v)
	_atualizar(0.0)

## Escolhe o palco antes do add_child (id de Cenarios; vazio = santuário).
var id_palco := ""
func usar(id: String) -> void:
	dir = Cenarios.pasta(id); id_palco = id

## Tom da luz do palco aplicado nos lutadores ("luz": [r,g,b] 0..255 no layout.json; padrão por palco abaixo).
const LUZ_PADRAO := {"cenario_pixel": [255, 244, 238], "jardins": [255, 246, 236], "vidraria": [255, 228, 204],
	"campanario": [212, 224, 255], "coracao": [232, 218, 255]}
func luz() -> Color:
	var c: Array = _lay.get("luz", LUZ_PADRAO.get(dir.trim_suffix("/").get_file(), [255, 255, 255]))
	return Color8(int(c[0]), int(c[1]), int(c[2]))

## x da câmera na janela do mapa: em volta de "vitrine" (layout.json), se o palco tiver; senão o passeio normal
func vitrine(x: float) -> float:
	return roundf(float(_lay["vitrine"]) + x * 0.12) if _lay.has("vitrine") else x

## palco de NHEVAR: o nome de quem apanha perde uma letra (hud.gd)
func esquece() -> bool: return _lay.get("esquece", false)

func configurar(cam: Camera2D) -> void:
	camera = cam

func impacto(_ponto: Vector2, dano: float, defendeu: bool) -> void:
	var k := clampf(dano / 25.0, 0.6, 1.6) * (0.55 if defendeu else 1.0)
	_runas = maxf(_runas, 1.4 + k)
	_agito = maxf(_agito, 0.5 + k * 0.6)
	_tranco = maxf(_tranco, k)
	_disparar_brilho(); _disparar_brilho()
	for v in _vida: v.agitar(k)
	if not defendeu and dano >= 40.0: _abrir_gavetas(1 + int(k * 2.0))
	if not _frutas.is_empty() and not defendeu: _corda = maxf(_corda, k * 1.6)
	if ceu_gira and not defendeu and dano >= 60.0: ceu_gira.girar(k); Som.tocar("palcos/astrolabios_ceu", -5.0, 0.08)

## Arquivo dos Sem-Nome: o golpe sacode os armários e algumas gavetas saltam, com a memória acesa dentro
func _abrir_gavetas(n: int) -> void:
	var fechadas := _gavetas.filter(func(g): return g["t"] <= 0.0 and absf((g["it"]["base"] as Vector2).x - (_centro().x - CAM0.x) * float(g["it"]["f"])) < 260.0)
	if fechadas.is_empty(): return
	fechadas.shuffle()
	for g in fechadas.slice(0, n): g["t"] = GAVETA_T + _rnd.randf() * 0.8
	Som.tocar("palcos/arquivo_gaveta", -4.0, 0.12)

func pulsar_runas(forca: float = 1.5) -> void:
	_runas = maxf(_runas, clampf(forca * 2.0, 0.0, 3.4))
	_agito = maxf(_agito, forca * 0.8)

# ---------------------------------------------------------------- montagem
func _tex(nome: String) -> Texture2D:
	if ResourceLoader.exists(dir + nome): return load(dir + nome) as Texture2D
	return load(DIR + nome) as Texture2D   # brilho/vagalume etc. do santuário quando o palco não tem os seus

func _v2(a) -> Vector2:
	return Vector2(float(a[0]), float(a[1]))

func _item(no: Node2D, base: Vector2, f: float, fy: float, z: int) -> Dictionary:
	add_child(no)
	no.z_index = z
	# din: o item se mexe sozinho (extra/base mudam todo quadro); os outros só andam quando a câmera anda
	var it := {"no": no, "base": base, "f": f, "fy": fy, "extra": Vector2.ZERO, "din": false}
	_itens.append(it)
	return it

func _sprite(tex: Texture2D, hf := 1, vf := 1) -> Sprite2D:
	var s := Sprite2D.new()
	s.texture = tex; s.centered = false; s.hframes = hf; s.vframes = vf
	return s

func _montar() -> void:
	# cor de fundo atrás de tudo (cobre qualquer folga)
	var fundo := Polygon2D.new()
	fundo.polygon = PackedVector2Array([Vector2(-2000, -1200), Vector2(2000, -1200), Vector2(2000, 400), Vector2(-2000, 400)])
	var cf: String = _lay.get("fundo", "S0")
	fundo.color = Color8(40, 26, 70) if cf == "S0" else Color.BLACK
	if _lay.has("fundo_rgb"):
		var fr: Array = _lay["fundo_rgb"]; fundo.color = Color8(int(fr[0]), int(fr[1]), int(fr[2]))
	fundo.z_index = -110
	add_child(fundo)
	for c in _lay["camadas"]:
		var tex := _tex(c["tex"])
		if tex == null: continue
		if c.has("vel"):
			var s := _sprite(tex)
			s.region_enabled = true
			s.texture_repeat = CanvasItem.TEXTURE_REPEAT_ENABLED
			s.region_rect = Rect2(0, 0, 520, tex.get_height())
			add_child(s); s.z_index = int(c.get("z", 0))
			_faixas.append({"no": s, "y": float(c["pos"][1]), "f": float(c["f"]), "fy": float(c.get("fy", 1.0)),
				"vel": float(c["vel"]), "w": tex.get_width(), "h": tex.get_height()})
		else:
			var sc := _sprite(tex)
			_item(sc, _v2(c["pos"]), float(c["f"]), float(c.get("fy", 1.0)), int(c.get("z", 0)))
			_registrar(c["tex"], sc)
	_montar_chao()
	if _lay.has("mare"):
		mare = MarePalco.new(); add_child(mare); mare.preparar(_lay["mare"], int(_lay["chao"].get("z", -40)) + 1)
	if _lay.has("espelho") and not Particulas.desligado:
		espelho = EspelhoPalco.new(); add_child(espelho); espelho.preparar(_lay["espelho"], _tex(_lay["espelho"]["dentro"]), int(_lay["chao"].get("z", -40)) + 1)
	for a in _lay.get("animados", []):
		var n := int(a["quadros"])
		var s := _sprite(_tex(a["tex"]), n)
		var ita := _item(s, _v2(a["pos"]), float(a["f"]), float(a.get("fy", 1.0)), int(a.get("z", 0)))
		_anims.append({"no": s, "n": n, "fps": float(a["fps"]), "fase": float(a.get("fase", 0))})
		if a.has("anda"):   # opcional: o animado atravessa a camada (bicho andando) e volta pelo outro lado
			var an: Array = a["anda"]; ita["din"] = true
			_andam.append({"it": ita, "vx": float(an[0]), "x0": float(an[1]), "x1": float(an[2])})
		_registrar(a["tex"], s)
	_montar_povo()
	if _lay.has("ceu_gira"):
		var cg: Dictionary = _lay["ceu_gira"]; ceu_gira = CeuPalco.new(); ceu_gira.preparar(cg)
		_item(ceu_gira, _v2(cg["centro"]), float(cg["f"]), float(cg["fy"]), int(cg["z"]))
	for fr_ in _lay.get("frutas", []):   # {centro, a, b: eixos do anel (x, y, para a câmera), volta: s (negativo = ao contrário)}
		var s := _sprite(_tex(fr_["tex"]), int(fr_["quadros"])); s.centered = true
		var itf := _item(s, _v2(fr_["centro"]), float(fr_["f"]), 1.0, int(fr_["z"])); itf["din"] = true
		_frutas.append({"it": itf, "no": s, "d": fr_, "a": float(fr_["fase"]) * TAU})
	for pu in _lay.get("pulsos", []):
		var s := _sprite(_tex(pu["tex"]))
		var mat := CanvasItemMaterial.new(); mat.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		s.material = mat
		_item(s, _v2(pu["pos"]), float(pu["f"]), float(pu.get("fy", 1.0)), int(pu.get("z", 0)))
		_pulsos.append({"no": s, "a0": float(pu["a0"]), "a1": float(pu["a1"]), "per": float(pu.get("periodo", 2.0))})
		_registrar(pu["tex"], s)
	for g in _lay.get("gavetas", []):   # [tex de 2 quadros: saindo, aberta]
		var s := _sprite(_tex(g["tex"]), 2); s.visible = false
		var itg := _item(s, _v2(g["pos"]), float(g["f"]), 1.0, int(g["z"]))
		var luz_g := _sprite(_tex("clarao_gaveta.png")); luz_g.position = _v2(g["centro"]) - luz_g.texture.get_size() * 0.5
		var mg := CanvasItemMaterial.new(); mg.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD; luz_g.material = mg; s.add_child(luz_g)
		_gavetas.append({"no": s, "it": itg, "luz": luz_g, "t": 0.0})
	var fr: float = float(_lay.get("ruinas_f", 0.5))
	var t_runa := _tex("runas_arco.png")
	var i := 0
	for r in _lay.get("runas_arco", []):
		var s := _sprite(t_runa, 4, 6)
		_item(s, _v2(r["pos"]), fr, 1.0, -59)
		_runas_arco.append({"no": s, "glifo": int(r["glifo"]), "i": i}); i += 1
	for o in _lay.get("olhos", []):
		var s := _sprite(_tex("olhos.png"), 3)
		_item(s, _v2(o["pos"]), fr, 1.0, -59)
		_olhos.append(s)
	for fd in _lay.get("fragmentos", []):
		var s := _sprite(_tex("fragmentos.png"), 4)
		s.frame = int(fd["var"])
		var itf := _item(s, _v2(fd["pos"]), fr, 1.0, -58); itf["din"] = true
		_frags.append({"it": itf, "fase": float(fd["fase"])})
	for g in _lay.get("fantasmas", []):
		var s := _sprite(_tex("fantasma.png"), 4)
		_item(s, _v2(g["pos"]), fr, 1.0, -59)
		_fantasmas.append({"no": s, "fase": float(g["fase"]), "sumir": 0.0})
	for p in _lay.get("brilhos", []):
		_pontos_brilho.append(_v2(p))
	for k in 4:
		var s := _sprite(_tex("brilho.png"), 5)
		s.frame = 4
		var it := _item(s, Vector2.ZERO, fr, 1.0, -57); it["din"] = true
		_brilhos.append({"it": it, "t": 0.0, "ativo": false})
	var t_vaga := _tex("vagalume.png")
	for grupo in _lay.get("vagalumes", []):
		var ar: Array = grupo["area"]
		for k in int(grupo["qtd"]):
			var s := _sprite(t_vaga, 4)
			var c := Vector2(_rnd.randf_range(ar[0], ar[0] + ar[2]), _rnd.randf_range(ar[1], ar[1] + ar[3]))
			var it := _item(s, c, float(grupo["f"]), float(grupo.get("fy", 1.0)), int(grupo.get("z", -50))); it["din"] = true
			_vagas.append({"it": it, "c": c, "ax": _rnd.randf_range(8, 30), "ay": _rnd.randf_range(4, 14),
				"w1": _rnd.randf_range(0.15, 0.45), "w2": _rnd.randf_range(0.2, 0.6),
				"p1": _rnd.randf() * TAU, "p2": _rnd.randf() * TAU,
				"pisca": _rnd.randf_range(0.25, 0.5), "fase": _rnd.randf()})

func _montar_povo() -> void:
	var grupos: Array = _lay.get("povo", [])
	if grupos.is_empty(): return
	_sorte.randomize()
	var assistem := _sorte.randi_range(1, 2)          # quantos olham a luta desde o começo, no palco inteiro
	var usados: Array = []; var viram: Array = []      # a mesma pessoa nunca está em dois lugares
	var onde: Array = []
	for i in assistem: onde.append(_sorte.randi_range(0, grupos.size() - 1))
	for gi in grupos.size():
		var g: Dictionary = grupos[gi]
		var quem: Array = range((g["tex"] as Array).size())
		for i in range(quem.size() - 1, 0, -1):
			var j := _sorte.randi_range(0, i); var tr = quem[i]; quem[i] = quem[j]; quem[j] = tr
		quem = quem.filter(func(i): return not int(g["id"][i]) in usados)
		var novos: Array = quem.filter(func(i): return not int(g["id"][i]) in _viram_antes)
		var lugares: Array = (g["ver"] as Array).duplicate()
		var plateia: int = onde.count(gi)
		var total: int = plateia + _sorte.randi_range(int(g["qtd"][0]), int(g["qtd"][1]))
		if plateia > 0:      # os espectadores vêm primeiro na fila, e são gente nova
			var frente: Array = novos.slice(0, plateia)
			quem = frente + quem.filter(func(i): return not i in frente)
		var cam: Array = g["caminho"]
		var x0: float = float(cam[0][0]); var x1: float = float(cam[-1][0])
		for k in mini(total, quem.size()):
			var tex := _tex(g["tex"][quem[k]])
			if tex == null: continue
			var ident := int(g["id"][quem[k]]); usados.append(ident)
			if k < plateia: viram.append(ident)
			var s := _sprite(tex, int(g["quadros"]), 4)
			s.offset = -_v2(g["pe"])
			var it := _item(s, Vector2.ZERO, float(g["f"]), float(g["fy"]), int(g["z"])); it["din"] = true
			var p := {"it": it, "no": s, "n": int(g["quadros"]), "g": g, "x": lerpf(x0, x1, (float(k) + _sorte.randf()) / float(total)),
				"dir": 1.0 if _sorte.randf() < 0.5 else -1.0, "vel": _sorte.randf_range(float(g["vel"][0]), float(g["vel"][1])),
				"modo": POVO_ANDA, "t": _sorte.randf_range(1.0, 12.0), "cd": _sorte.randf_range(6.0, 30.0), "fps": _sorte.randf_range(4.5, 7.0),
				"fase": _sorte.randf() * 12.0, "plateia": k < plateia, "id": ident}
			if k < plateia:
				var v: Array = lugares.pop_at(_sorte.randi_range(0, lugares.size() - 1))
				p["x"] = float(v[0]); p["modo"] = POVO_VE; p["t"] = _sorte.randf_range(9.0, 20.0)
			_povo.append(p)
	_viram_antes = viram

func _altura_povo(cam: Array, x: float) -> float:
	for i in range(1, cam.size()):
		if x <= float(cam[i][0]):
			return lerpf(float(cam[i - 1][1]), float(cam[i][1]), clampf(inverse_lerp(float(cam[i - 1][0]), float(cam[i][0]), x), 0.0, 1.0))
	return float(cam[-1][1])

func _mover_povo(dt: float) -> void:
	var olhando := 0
	for p in _povo:
		if not p["plateia"] and p["modo"] == POVO_VE: olhando += 1
	for p in _povo:
		var g: Dictionary = p["g"]; var cam: Array = g["caminho"]; var s: Sprite2D = p["no"]
		p["t"] -= dt; p["cd"] -= dt
		if p["plateia"]:      # assiste o tempo todo, com uma olhada para o lado de vez em quando
			if p["t"] <= 0.0:
				p["modo"] = POVO_PARA if p["modo"] == POVO_VE else POVO_VE
				p["t"] = _sorte.randf_range(1.2, 2.6) if p["modo"] == POVO_PARA else _sorte.randf_range(9.0, 20.0)
		elif p["modo"] == POVO_ANDA:
			p["x"] += float(p["dir"]) * float(p["vel"]) * dt
			var x0: float = float(cam[0][0]); var x1: float = float(cam[-1][0])
			if p["x"] < x0 or p["x"] > x1:      # saiu de cena: volta depois, para o outro lado
				p["x"] = clampf(p["x"], x0, x1); p["dir"] = -float(p["dir"]); p["vel"] = _sorte.randf_range(float(g["vel"][0]), float(g["vel"][1]))
			if p["t"] <= 0.0:
				var livre := true
				for o in _povo:
					if o != p and o["g"] == g and o["modo"] != POVO_ANDA and absf(float(o["x"]) - float(p["x"])) < float(g["passo"]): livre = false
				if not livre: p["t"] = 0.8
				elif olhando == 0 and p["cd"] <= 0.0:      # no máximo um passante espia a luta por vez, e por pouco tempo
					p["modo"] = POVO_VE; p["t"] = _sorte.randf_range(1.6, 3.2); p["cd"] = _sorte.randf_range(25.0, 50.0); olhando += 1
				else: p["modo"] = POVO_PARA; p["t"] = _sorte.randf_range(2.5, 8.0)
		elif p["t"] <= 0.0:
			p["modo"] = POVO_ANDA; p["t"] = _sorte.randf_range(4.0, 15.0)
			if _sorte.randf() < 0.3: p["dir"] = -float(p["dir"])
		var linha: int = p["modo"]
		if p["plateia"] and linha == POVO_VE and _agito > 0.75: linha = POVO_VIBRA
		var n: int = p["n"]; var q: int
		if linha == POVO_ANDA: q = posmod(floori(float(p["x"]) * float(p["dir"]) / float(g["passo"]) * n), n)   # o passo segue o chão
		else: q = int(floor(_t * float(p["fps"]) + float(p["fase"]))) % n
		s.frame = linha * n + q
		if linha < POVO_VE: s.flip_h = float(p["dir"]) < 0.0
		else: s.flip_h = false
		(p["it"] as Dictionary)["extra"] = Vector2(roundf(p["x"]), roundf(_altura_povo(cam, p["x"])))

func _montar_chao() -> void:
	var ch: Dictionary = _lay["chao"]
	var tex := _tex(ch["tex"])
	_chao_h = int(ch["h"])
	var e: float = float(ch["E"])
	var y0 := int(ch["y0"])
	for r in _chao_h:
		var s := _sprite(tex)
		s.region_enabled = true
		s.region_rect = Rect2(0, r, tex.get_width(), 1)
		add_child(s); s.z_index = int(ch.get("z", -40))
		var y := y0 + r
		s.position = Vector2(float(ch["x0"]), float(y))
		_linhas_chao.append({"no": s, "x0": float(ch["x0"]), "f": (float(y) + 0.5 + e) / e, "r": r})

# ---------------------------------------------------------------- atualização
func _process(dt: float) -> void:
	_atualizar(dt)

func _centro() -> Vector2:
	if centro_fixo != Vector2.INF: return centro_fixo
	var cam := camera if is_instance_valid(camera) else get_viewport().get_camera_2d()
	return cam.get_screen_center_position() if cam else CAM0

func _atualizar(dt: float) -> void:
	if _lay.is_empty(): return
	_t += dt
	_t_anim += dt * (1.0 + minf(_agito, 1.5))
	_runas = maxf(0.0, _runas - dt * 1.5)
	_agito = maxf(0.0, _agito - dt * 0.6)
	_tranco = maxf(0.0, _tranco - dt * 3.0)
	var c := _centro()
	var off := c - CAM0
	# detalhes vivos antes de posicionar
	for a in _anims:
		(a["no"] as Sprite2D).frame = int(floor(_t_anim * a["fps"] + a["fase"])) % int(a["n"])
	# respiração das runas: um pulso fraco a cada ~5 s
	var resp := 1.0 if fmod(_t, 5.2) < 0.5 else 0.0
	var nivel_chao := clampi(int(roundf(maxf(_runas, resp))), 0, 3)
	if nivel_chao != _chao_quadro:
		_chao_quadro = nivel_chao
		for l in _linhas_chao:
			var s: Sprite2D = l["no"]
			s.region_rect.position.y = float(nivel_chao * _chao_h + int(l["r"]))
	for ra in _runas_arco:
		var onda := sin(_t * 2.1 - float(ra["i"]) * 0.8)
		var nv := 0 if onda < -0.2 else (1 if onda < 0.55 else (2 if onda < 0.92 else 3))
		nv = clampi(maxi(nv, int(roundf(_runas))), 0, 3)
		(ra["no"] as Sprite2D).frame = int(ra["glifo"]) * 4 + nv
	for pu in _pulsos:   # mesmo relógio dos animados: a luz pulsa junto com a coluna; alfa em 5 degraus (pixel)
		var k := 0.5 - 0.5 * cos(TAU * _t_anim / float(pu["per"]))
		k = clampf(roundf(k * 4.0) / 4.0 + pulso_extra, 0.0, 1.6)
		(pu["no"] as Sprite2D).modulate.a = lerpf(float(pu["a0"]), float(pu["a1"]), k)
	pulso_extra = maxf(0.0, pulso_extra - dt * 0.7)
	for g in _gavetas:
		if g["t"] <= 0.0: continue
		g["t"] -= dt
		var sg: Sprite2D = g["no"]; sg.visible = g["t"] > 0.0
		sg.frame = 1 if g["t"] > 0.22 else 0
		(g["luz"] as Sprite2D).modulate.a = clampf(roundf(float(g["t"]) / GAVETA_T * 4.0) / 4.0, 0.0, 1.0)
	var olho := 2 if (_runas > 1.0 or fmod(_t, 3.7) < 0.25) else (1 if fmod(_t, 3.7) < 2.6 else 0)
	for o in _olhos:
		(o as Sprite2D).frame = olho
	for fr in _frags:
		var it: Dictionary = fr["it"]
		var sac := Vector2(roundf(sin(_t * 41.0 + fr["fase"]) * _tranco * 1.5), 0)
		it["extra"] = Vector2(0, roundf(sin(_t * 1.3 + float(fr["fase"])) * 1.6)) + sac
	for g in _fantasmas:
		var s: Sprite2D = g["no"]
		if _agito > 0.25:
			s.frame = 2 + (int(floor(_t * 8.0 + g["fase"] * 5.0)) % 2)
		else:
			s.frame = int(floor(_t * 1.6 + g["fase"] * 3.0)) % 2
		# some de vez em quando (piscada espectral)
		var ciclo := fmod(_t * 0.23 + float(g["fase"]) * 2.7, 1.0)
		s.visible = ciclo < 0.86 or (ciclo > 0.9 and int(_t * 20.0) % 3 == 0)
	_prox_brilho -= dt
	if _prox_brilho <= 0.0:
		_disparar_brilho()
		_prox_brilho = _rnd.randf_range(0.35, 1.1)
	const SEQ := [0, 1, 2, 3, 1, 0]
	for b in _brilhos:
		var s: Sprite2D = (b["it"] as Dictionary)["no"]
		if b["ativo"]:
			b["t"] += dt
			var q := int(b["t"] * 14.0)
			if q >= SEQ.size():
				b["ativo"] = false; s.frame = 4
			else:
				s.frame = SEQ[q]
	for v in _vagas:
		var it: Dictionary = v["it"]
		it["extra"] = Vector2(roundf(sin(_t * v["w1"] + v["p1"]) * v["ax"]), roundf(sin(_t * v["w2"] + v["p2"]) * v["ay"]))
		var ph := fmod(_t * float(v["pisca"]) + float(v["fase"]), 1.0)
		(it["no"] as Sprite2D).frame = 0 if ph < 0.3 else (1 if ph < 0.42 else (2 if ph < 0.52 else 3))
	if ceu_gira: ceu_gira.atualizar(dt)
	_corda = maxf(0.0, _corda - dt * (0.5 + _corda * 0.6))
	for fr in _frutas:
		var d: Dictionary = fr["d"]; fr["a"] = fposmod(float(fr["a"]) + dt * TAU / float(d["volta"]) * (1.0 + 5.0 * _corda), TAU)
		var ca := cos(float(fr["a"])); var sa := sin(float(fr["a"])); var s: Sprite2D = fr["no"]
		(fr["it"] as Dictionary)["extra"] = Vector2(roundf(float(d["a"][0]) * ca + float(d["b"][0]) * sa), roundf(float(d["a"][1]) * ca + float(d["b"][1]) * sa))
		s.z_index = int(d["z"]) + (1 if float(d["a"][2]) * ca + float(d["b"][2]) * sa > 0.0 else -1)   # passa por trás da árvore e volta pela frente
		s.frame = int(_t_anim * 5.0 + float(d["fase"]) * 12.0) % int(d["quadros"])
	for an in _andam:
		var ia: Dictionary = an["it"]
		var lar: float = float(an["x1"]) - float(an["x0"])
		var bx: float = (ia["base"] as Vector2).x
		ia["extra"] = Vector2(roundf(fposmod(bx - float(an["x0"]) + _t_anim * float(an["vx"]), lar) + float(an["x0"]) - bx), 0)
	if not _povo.is_empty(): _mover_povo(dt)
	if mare: mare.atualizar(dt, off.x)
	if espelho: espelho.atualizar(dt, off.x)
	# paralaxe. Node2D.position não confere se o valor mudou (cada atribuição manda a transformação ao
	# RenderingServer e avisa os filhos), então só reposiciona o que de fato mudou: com a câmera parada, só os
	# itens que se mexem sozinhos (vagalumes, fragmentos, brilhos) e as faixas que rolam.
	var andou := off != _off_ant
	var andou_x := off.x != _off_ant.x
	_off_ant = off
	for it in _itens:
		if not (andou or it["din"]): continue
		var f: float = it["f"]; var fy: float = it["fy"]
		var no: Node2D = it["no"]
		var p: Vector2 = (it["base"] as Vector2) + Vector2(roundf(off.x * (1.0 - f)), roundf(off.y * (1.0 - fy))) + (it["extra"] as Vector2)
		if no.position != p: no.position = p
	var cx := roundf(c.x)
	for fx in _faixas:
		var s: Sprite2D = fx["no"]
		var w: float = float(fx["w"])
		var p := Vector2(cx - 260.0, float(fx["y"]) + roundf(off.y * (1.0 - float(fx["fy"]))))
		if s.position != p: s.position = p
		s.region_rect = Rect2(fposmod(roundf(off.x * float(fx["f"]) - _t * float(fx["vel"])), w), 0, 520, float(fx["h"]))
	if andou_x:   # as linhas do chão só dependem do deslocamento horizontal
		for l in _linhas_chao:
			var s: Sprite2D = l["no"]
			var x := float(l["x0"]) + roundf(off.x * (1.0 - float(l["f"])))
			if s.position.x != x: s.position.x = x

# ---------------------------------------------------------------- chegada (palcos com "chegada" no layout)
func _registrar(tex: String, no: Node2D) -> void:
	if not _por_tex.has(tex): _por_tex[tex] = []
	_por_tex[tex].append(no)

func dados_chegada() -> Dictionary:
	return _lay.get("chegada", {})

## esconde (ou mostra) o que só existe depois que a luz chega
func esconder_chegada(esconder: bool) -> void:
	for t in dados_chegada().get("esconder", []):
		for no in _por_tex.get(t, []): (no as Node2D).visible = not esconder

## ponto de uma camada (coordenadas da camada, paralaxe f/fy) em coordenadas da tela 480x270
func ponto_na_tela(base: Vector2, f: float, fy: float) -> Vector2:
	var off := _centro() - CAM0
	return base + Vector2(roundf(off.x * (1.0 - f)), roundf(off.y * (1.0 - fy))) - (_centro() - Vector2(240, 135))

func agitar_vida(k: float) -> void:
	for v in _vida: v.agitar(k)

func _disparar_brilho() -> void:
	if _pontos_brilho.is_empty(): return
	for b in _brilhos:
		if not b["ativo"]:
			b["ativo"] = true; b["t"] = 0.0
			(b["it"] as Dictionary)["base"] = _pontos_brilho[_rnd.randi() % _pontos_brilho.size()]
			return
