extends RefCounted
class_name Sprites
## Folhas de sprites PIXEL (contrato pixel): páginas de atlas + JSON com quadros, origem e ossos.
## Cada personagem é lido uma vez só (cache estático); cada quadro vira uma AtlasTexture (filtro NEAREST).
##
## Formato devolvido por carregar():
##   {"ppm": 63.0, "fps": 15.0, "anims": {"idle": {"loop": true, "duracao": 1.0, "evento": {"lancar": 6},
##       "quadros": [{"tex": AtlasTexture, "origem": Vector2i, "ossos": {"hand_l": Vector2(m_frente, m_cima)}}]}}}
## Para testar com outra pasta de sprites (fora do projeto): -- --sprites=/pasta  (lê /pasta/<id>/<id>.json)

## Ações que podem faltar no JSON enquanto os sprites novos não chegam: o jogo usa um substituto.
const SUBSTITUTOS := {
	"crouch": ["crouch_block", "block"], "crouch_down": ["crouch"], "crouch_block": ["block"],
	"crouch_punch": ["jab"], "crouch_kick": ["kick_front"], "jump": ["idle"],
	"jump_kick": ["kick_front"], "jump_punch": ["jump_kick", "jab"], "special": ["cross"],
	"getup": ["idle"], "intro": ["idle"], "victory": ["idle"],
	"dash_fwd": ["walk_fwd"], "dash_back": ["walk_back", "walk_fwd"],
	"walk_fwd": ["idle"], "walk_back": ["walk_fwd", "idle"], "hit_low": ["hit_high"], "hit_high": ["hit_low"],
}

static var _cache := {}

static func _pasta_teste() -> String:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--sprites="): return a.split("=")[1]
	return ""

## caminho: res://assets/<id>/pixel/<id>.json
static func carregar(caminho: String) -> Dictionary:
	if _cache.has(caminho): return _cache[caminho]
	var id := caminho.get_file().get_basename()
	var json_path := caminho
	var teste := _pasta_teste()
	# a pasta de teste vale para os personagens que ela tiver; os outros vêm do projeto
	if teste != "" and FileAccess.file_exists("%s/%s/%s.json" % [teste, id, id]):
		json_path = "%s/%s/%s.json" % [teste, id, id]
	var pasta := json_path.get_base_dir()
	var bruto = null
	if json_path.begins_with("res://") and ResourceLoader.exists(json_path):
		# importado como recurso JSON: entra na exportação sem filtro extra
		var res = load(json_path)
		if res is JSON: bruto = res.data
	if bruto == null:
		var texto := FileAccess.get_file_as_string(json_path)
		bruto = JSON.parse_string(texto) if texto != "" else null
	var r := {"ppm": 63.0, "fps": 15.0, "anims": {}}
	if not (bruto is Dictionary):
		push_error("Sprites: não consegui ler %s" % json_path)
		_cache[caminho] = r
		return r
	r["ppm"] = float(bruto.get("px_por_metro", 63.0))
	r["fps"] = float(bruto.get("fps", 15.0))
	var paginas := {}
	for nome in bruto.get("animacoes", {}):
		var a: Dictionary = bruto["animacoes"][nome]
		var quadros := []
		var evento := {}
		if a.get("evento") is Dictionary: evento = (a["evento"] as Dictionary).duplicate()
		var i := 0
		for q in a.get("quadros", []):
			var n := int(q.get("pagina", 0))
			if not paginas.has(n): paginas[n] = _pagina("%s/%s_%d.png" % [pasta, id, n])
			var rc: Array = q["rect"]
			var at := AtlasTexture.new()
			at.atlas = paginas[n]
			at.region = Rect2(int(rc[0]), int(rc[1]), int(rc[2]), int(rc[3]))
			var ossos := {}
			for o in q.get("ossos", {}):
				var v: Array = q["ossos"][o]
				ossos[o] = Vector2(v[0], v[1])
			# evento marcado no próprio quadro: {"evento": "lancar"} ou {"evento": {"lancar": true}}
			var ev = q.get("evento")
			if ev is String: evento[ev] = i
			elif ev is Dictionary:
				for k in ev: evento[k] = i
			var org: Array = q.get("origem", [0, 0])
			var quadro := {"tex": at, "origem": Vector2i(roundi(org[0]), roundi(org[1])), "ossos": ossos}
			if q.has("arma_a_vista"): quadro["a_vista"] = float(q["arma_a_vista"])   # quanto da arma aparece (0 = atrás do corpo)
			if q.has("lamina"): quadro["lamina"] = Vector4(q["lamina"][0], q["lamina"][1], q["lamina"][2], q["lamina"][3])   # cabo e ponta, em pixels do recorte
			quadros.append(quadro)
			i += 1
		if quadros.is_empty(): continue
		r["anims"][nome] = {"loop": bool(a.get("loop", false)), "quadros": quadros, "evento": evento,
			"duracao": quadros.size() / r["fps"], "nome": nome}
	_derivar(r)
	_cache[caminho] = r
	return r

## Animações que saem de outras, sem desenho novo: levantar do agachado (e amortecer a chegada do pulo) é o "crouch_down"
## de trás para a frente, e o pulo que sai do agachado passa por esses mesmos quadros. Sem isto o corpo pulava de uma pose para a outra.
static func _derivar(r: Dictionary) -> void:
	var an: Dictionary = r["anims"]
	var desce: Array = an.get("crouch_down", {}).get("quadros", [])
	if desce.size() < 2: return
	var sobe := [desce[1], desce[0]]
	an["crouch_up"] = {"loop": false, "quadros": sobe, "evento": {}, "duracao": 2.0 / float(r["fps"]), "nome": "crouch_up"}
	if an.has("jump") and an["jump"]["quadros"].size() > 4:
		var pulo: Dictionary = an["jump"].duplicate()
		pulo["quadros"] = sobe + pulo["quadros"].slice(2); pulo["nome"] = "jump_baixo"
		an["jump_baixo"] = pulo

static func _pagina(p: String) -> Texture2D:
	if p.begins_with("res://") and ResourceLoader.exists(p):
		return load(p)
	# fora do projeto (teste) ou ainda não importado: lê a imagem direto, sem mipmaps
	var img := Image.load_from_file(p)
	if img == null:
		push_error("Sprites: página não encontrada %s" % p)
		return PlaceholderTexture2D.new()
	return ImageTexture.create_from_image(img)

## nome da ação que existe de fato na folha (segue a cadeia de substitutos; "idle" em último caso)
static func resolver(folha: Dictionary, acao: String) -> String:
	var anims: Dictionary = folha["anims"]
	if anims.has(acao): return acao
	var fila: Array = [acao]
	var vistos := {}
	while not fila.is_empty():
		var a: String = fila.pop_front()
		if vistos.has(a): continue
		vistos[a] = true
		if anims.has(a): return a
		fila.append_array(SUBSTITUTOS.get(a, []))
	return "idle"

## índice do quadro no tempo t (segundos)
static func indice(a: Dictionary, t: float, fps: float) -> int:
	var n: int = a["quadros"].size()
	var i := int(floor(t * fps + 0.0001))
	return posmod(i, n) if a["loop"] else clampi(i, 0, n - 1)

## posição do osso (metros: x para a frente, y para cima) interpolada entre os quadros
static func osso(a: Dictionary, t: float, fps: float, nome: String) -> Vector2:
	var qs: Array = a["quadros"]
	var n := qs.size()
	var f := maxf(0.0, t * fps)
	var i := int(floor(f)); var k := f - i
	var i0: int; var i1: int
	if a["loop"]: i0 = posmod(i, n); i1 = posmod(i + 1, n)
	else:
		i0 = mini(i, n - 1); i1 = mini(i + 1, n - 1)
	var p0: Vector2 = qs[i0]["ossos"].get(nome, Vector2.ZERO)
	var p1: Vector2 = qs[i1]["ossos"].get(nome, p0)
	return p0.lerp(p1, k)

## Mede a janela de acerto de um golpe lendo o JSON: o osso (entre os candidatos) que mais avança para a
## frente e os quadros em que ele está perto do alcance máximo. Devolve
## {"osso", "i0", "i1", "pico", "alcance"} (índices de quadro; alcance em metros).
static func medir_golpe(a: Dictionary, candidatos: Array, limiar := 0.9) -> Dictionary:
	var qs: Array = a["quadros"]
	var melhor := {}
	for o in candidatos:
		var xs := []
		for q in qs: xs.append((q["ossos"].get(o, Vector2.ZERO) as Vector2).x)
		var ipico := 0
		for i in xs.size():
			if xs[i] > xs[ipico]: ipico = i
		# o primeiro candidato é o preferido; outro osso só vence se avançar bem mais (golpe com o outro lado)
		var avanco: float = xs[ipico] - xs[0]
		if not melhor.is_empty() and avanco <= melhor["avanco"] + 0.08: continue
		var mn: float = xs.min()
		var corte: float = mn + (xs[ipico] - mn) * limiar
		var i0 := ipico; var i1 := ipico
		while i0 > 0 and xs[i0 - 1] >= corte: i0 -= 1
		while i1 < xs.size() - 1 and xs[i1 + 1] >= corte: i1 += 1
		# (18/12) no máximo um desenho de cada lado do mais esticado: membro dobrado não conta como ativo
		i1 = clampi(i1, ipico, ipico + 1)
		i0 = maxi(i0, ipico - 1)
		melhor = {"osso": o, "i0": i0, "i1": i1, "pico": ipico, "alcance": xs[ipico], "avanco": avanco}
	return melhor

## Momentos de uma queda (knockdown): quando o corpo começa a cair e quando já está deitado.
static func medir_queda(a: Dictionary, fps: float) -> Dictionary:
	var qs: Array = a["quadros"]
	var hs := []
	for q in qs: hs.append((q["ossos"].get("head", Vector2(0, 1.6)) as Vector2).y)
	var imax := 0
	for i in hs.size():
		if hs[i] > hs[imax]: imax = i
	var mn: float = hs.min()
	var i_cai := imax
	while i_cai < hs.size() - 1 and hs[i_cai] > hs[imax] * 0.9: i_cai += 1
	var i_deita := i_cai
	while i_deita < hs.size() - 1 and hs[i_deita] > mn + 0.06: i_deita += 1
	return {"t_cai": maxf(0.0, (i_cai - 1) / fps), "t_deitado": i_deita / fps, "deitado": hs[hs.size() - 1] < 0.6}


## Boneco animado: mostra uma ação da folha, com espelhamento e fila (usado na luta e na tela de escolha).
class Boneco extends Node2D:
	var folha: Dictionary
	var fps := 15.0
	var ppm := 63.0
	var nome := ""          # ação que está tocando de fato
	var pedido := ""        # ação pedida (pode ter sido trocada por um substituto)
	var t := 0.0
	var vel := 1.0
	var t_max := -1.0       # >= 0: segura a animação neste tempo (ex.: chute no ar até tocar o chão)
	var fila := ""          # ação que entra quando uma sem loop termina
	var olhando := 1:       # 1 = direita, -1 = esquerda (espelha com scale.x)
		set(v):
			olhando = v
			if pivo: pivo.scale.x = float(v)
	var pivo: Node2D
	var sprite: Sprite2D
	var _quadro := -1
	var _piso := 0                # quadro mais adiantado já mostrado (ver adiantar)
	var aceso := false            # veste o material dos lutadores (LuzPropria.vestir)
	var copias: Array[ShaderMaterial] = []   # materiais que acompanham o dele (reflexo no chão)
	var pagina: Texture2D = null  # folha do último quadro mostrado
	var eixo_arma := Vector2.ZERO # direção e giro da arma viva (só a luz usa)
	var giro_arma := 0.0

	func _init(caminho_json: String) -> void:
		folha = Sprites.carregar(caminho_json)
		fps = folha["fps"]; ppm = folha["ppm"]
		_anim = folha["anims"].get("idle", {})
		pivo = Node2D.new(); add_child(pivo)
		sprite = Sprite2D.new(); sprite.centered = false
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		pivo.add_child(sprite)

	func tem(acao: String) -> bool:
		return folha["anims"].has(acao)

	## true se a ação pedida não existe e está aparecendo um substituto
	func substituto() -> bool:
		return pedido != nome

	var _anim := {}         # anim() da ação atual (guardada: osso_local() chama isto dezenas de vezes por quadro)

	func anim() -> Dictionary:
		return _anim

	func anim_de(acao: String) -> Dictionary:
		return folha["anims"].get(Sprites.resolver(folha, acao), {})

	func duracao() -> float:
		var a := anim()
		return a["duracao"] if not a.is_empty() else 0.0

	func tocando() -> bool:
		var a := anim()
		return not a.is_empty() and (a["loop"] or t < a["duracao"])

	## recomeça do início (a não ser que já esteja tocando a mesma ação e reiniciar = false)
	func tocar(acao: String, velocidade := 1.0, reiniciar := false, depois := "") -> void:
		var real := Sprites.resolver(folha, acao)
		fila = depois
		vel = velocidade
		if real == nome and not reiniciar and (pedido == acao or anim()["loop"]):
			pedido = acao
			return
		pedido = acao
		nome = real; t = 0.0; t_max = -1.0; _quadro = -1; _piso = 0
		_anim = folha["anims"].get(nome, folha["anims"].get("idle", {}))
		_mostrar()

	## vai para o tempo t e já mostra o quadro dele (o congelamento do acerto acontece antes do próximo avancar)
	func ir(tempo: float) -> void:
		t = tempo; _mostrar()

	## só o desenho: adianta até o quadro i, sem mexer no tempo. O golpe congela no quadro em que encosta, não no anterior
	func adiantar(i: int) -> void:
		_piso = i; _mostrar()

	func avancar(dt: float) -> void:
		t += dt * vel
		if t_max >= 0.0 and t > t_max: t = t_max
		var a := anim()
		if fila != "" and not a.is_empty() and not a["loop"] and t >= a["duracao"]:
			var f := fila; fila = ""
			tocar(f, 1.0, true)
		_mostrar()

	func _mostrar() -> void:
		var a := anim()
		if a.is_empty(): return
		var i := Sprites.indice(a, t, fps)
		if _piso > i and not a["loop"]: i = mini(_piso, a["quadros"].size() - 1)
		if i == _quadro: return
		_quadro = i
		var q: Dictionary = a["quadros"][i]
		sprite.texture = q["tex"]
		sprite.offset = Vector2(-q["origem"])
		if aceso: LuzPropria.quadro(self, q)   # contorno, halo e arma acesa dependem do quadro

	func quadro() -> int:
		return maxi(_quadro, 0)

	## osso em metros, já com o espelhamento (x positivo = direita da tela)
	func osso_local(o: String) -> Vector2:
		var a := anim()
		if a.is_empty(): return Vector2.ZERO
		var p := Sprites.osso(a, t, fps, o)
		return Vector2(p.x * olhando, p.y)

	## osso em pixels do mundo (y para baixo), considerando a posição do nó
	func osso_global(o: String) -> Vector2:
		var m := osso_local(o)
		return global_transform * Vector2(m.x * ppm, -m.y * ppm)
