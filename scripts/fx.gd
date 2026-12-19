extends RefCounted
class_name FX
## Efeitos em pixel art (faíscas, poeira, projéteis, runa). Lê res://assets/fx/fx.json e, de cada personagem,
## o FX próprio do especial (Personagens: "fx" = res://assets/<id>/pixel/fx_<id>.json, páginas fx_<id>_N.png):
##   {"fps": 15, "animacoes": {"<nome>": {"loop": bool, "quadros": [{"pagina": 0, "rect": [x,y,w,h], "origem": [ox,oy]}]}}}
## Se o arquivo (ou um efeito) ainda não existir, desenha um substituto simples por código, no mesmo estilo
## (contorno escuro de 1 px, poucos tons, alfa binário).
##
## Uso: FX.tocar(pai, "faisca_forte", ponto, olhando)  -> some sozinho no fim (se não for loop)
##      var s := FX.criar("lanca_runica"); add_child(s)  -> loop, para projéteis

const CAMINHO := "res://assets/fx/fx.json"
static var _lib := {}
static var _carregado := false
static var _aditivo: CanvasItemMaterial

static func biblioteca() -> Dictionary:
	if _carregado: return _lib
	_carregado = true
	_lib = {"fps": 15.0, "anims": {}}
	_ler(CAMINHO, true)
	for p in Personagens.caminhos_fx(): _ler(p, false)
	return _lib

## lê um arquivo de FX (páginas <nome_do_json>_N.png ao lado dele); falta de arquivo não é erro
static func _ler(caminho: String, principal: bool) -> void:
	var bruto = null
	if ResourceLoader.exists(caminho):
		var res = load(caminho)
		if res is JSON: bruto = res.data
	if bruto == null and FileAccess.file_exists(caminho):
		bruto = JSON.parse_string(FileAccess.get_file_as_string(caminho))
	if not (bruto is Dictionary):
		if principal: push_warning("FX: %s não encontrado; usando substitutos desenhados." % caminho)
		return
	var fps := float(bruto.get("fps", 15.0))
	if principal: _lib["fps"] = fps
	var base := caminho.get_file().get_basename()   # fx ou fx_<id>
	var paginas := {}
	for nome in bruto.get("animacoes", {}):
		var a: Dictionary = bruto["animacoes"][nome]
		var qs := []
		for q in a.get("quadros", []):
			var n := int(q.get("pagina", 0))
			if not paginas.has(n): paginas[n] = Sprites._pagina("%s/%s_%d.png" % [caminho.get_base_dir(), base, n])
			var rc: Array = q["rect"]
			var at := AtlasTexture.new(); at.atlas = paginas[n]
			at.region = Rect2(int(rc[0]), int(rc[1]), int(rc[2]), int(rc[3]))
			var org: Array = q.get("origem", [rc[2] / 2, rc[3] / 2])
			qs.append({"tex": at, "origem": Vector2i(roundi(org[0]), roundi(org[1]))})
		if not qs.is_empty():
			_lib["anims"][nome] = {"loop": bool(a.get("loop", false)), "quadros": qs, "fps": float(a.get("fps", fps))}

static func tem(nome: String) -> bool:
	return biblioteca()["anims"].has(nome) or nome in SUBSTITUTOS

static func anim(nome: String) -> Dictionary:
	var lib := biblioteca()
	if not lib["anims"].has(nome):
		var a := _substituto(nome)
		if a.is_empty(): return {}
		lib["anims"][nome] = a
	return lib["anims"][nome]

static func criar(nome: String, olhando := 1, aditivo := false) -> FxSprite:
	var s := FxSprite.new()
	s.configurar(anim(nome), olhando)
	if aditivo:
		if _aditivo == null:
			_aditivo = CanvasItemMaterial.new(); _aditivo.blend_mode = CanvasItemMaterial.BLEND_MODE_ADD
		s.sprite.material = _aditivo
	return s

## vida > 0: some depois desse tempo (s) mesmo se o efeito for loop
static func tocar(pai: Node, nome: String, pos: Vector2, olhando := 1, z := 20, vida := -1.0) -> FxSprite:
	if pai == null or anim(nome).is_empty(): return null
	var s := criar(nome, olhando)
	s.position = pos.round(); s.z_index = z; s.vida = vida
	pai.add_child(s)
	return s


# ---------------------------------------------------------------- paleta dos efeitos
const TINTA := preload("res://shaders/fx_tinta.gdshader")
static var _tintas := {}
## rampa de 5 tons (tinta, sombra, base, claro, brilho) a partir da cor de destaque de um lutador e da luz do palco:
## o efeito usa as cores de quem bateu e fica iluminado como o resto da cena, em vez de amarelo genérico por cima.
static func rampa(cor: Color, luz: Color) -> Array:
	# mesma lógica do pixel art dos lutadores: sombra puxa pro frio, luz puxa pro quente (amarelo)
	var h := cor.h
	var pro_quente := clampf(fposmod(0.15 - h + 0.5, 1.0) - 0.5, -0.06, 0.06)
	var tinta := Color.from_hsv(fposmod(h + 0.04, 1.0), 0.75, 0.13)
	var sombra := Color.from_hsv(fposmod(h + 0.03, 1.0), 0.95, 0.55)
	var base := Color.from_hsv(h, clampf(cor.s * 1.1, 0.75, 1.0), 1.0)
	var claro := Color.from_hsv(fposmod(h + pro_quente, 1.0), clampf(cor.s * 0.7, 0.5, 0.7), 1.0)
	var brilho := Color.from_hsv(fposmod(h + pro_quente * 1.5, 1.0), 0.18, 1.0)
	# luz do palco: só o matiz, sem escurecer (canal mais forte vira 1)
	var m := maxf(maxf(luz.r, luz.g), maxf(luz.b, 0.01))
	var tom := Color.WHITE.lerp(Color(luz.r / m, luz.g / m, luz.b / m), 0.25)
	return [tinta, sombra * tom, base * tom, claro * tom, brilho]

static func material_tinta(cor: Color, luz: Color) -> ShaderMaterial:
	var k := cor.to_html() + luz.to_html()
	if _tintas.has(k): return _tintas[k]
	var m := ShaderMaterial.new(); m.shader = TINTA
	var r := rampa(cor, luz)
	for i in 5: m.set_shader_parameter("c%d" % i, r[i])
	_tintas[k] = m
	return m

## como tocar(), já com a paleta de quem gerou o efeito
static func tocar_tinta(pai: Node, nome: String, pos: Vector2, olhando: int, z: int, cor: Color, luz: Color) -> FxSprite:
	var s := tocar(pai, nome, pos, olhando, z)
	if s: s.sprite.material = material_tinta(cor, luz)
	return s


class FxSprite extends Node2D:
	signal acabou
	var a: Dictionary
	var t := 0.0
	var vel := 1.0
	var segurar := false     # sem loop: fica parado no último quadro em vez de sumir (ex.: pilar)
	var vida := -1.0         # > 0: some depois desse tempo
	var pivo: Node2D
	var sprite: Sprite2D
	var _q := -1

	func _init() -> void:
		pivo = Node2D.new(); add_child(pivo)
		sprite = Sprite2D.new(); sprite.centered = false
		sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		pivo.add_child(sprite)

	func configurar(anim_: Dictionary, olhando: int) -> void:
		a = anim_; pivo.scale.x = float(olhando)
		_mostrar()

	func _process(dt: float) -> void:
		if a.is_empty(): queue_free(); return
		t += dt * vel
		if vida > 0.0 and t >= vida:
			acabou.emit(); queue_free(); return
		var n: int = a["quadros"].size()
		var i := int(t * a.get("fps", 15.0))
		if not a["loop"] and i >= n and not segurar:
			acabou.emit(); queue_free(); return
		_mostrar()

	func _mostrar() -> void:
		if a.is_empty(): return
		var n: int = a["quadros"].size()
		var i := int(t * a.get("fps", 15.0))
		i = posmod(i, n) if a["loop"] else mini(i, n - 1)
		if i == _q: return
		_q = i
		sprite.texture = a["quadros"][i]["tex"]
		sprite.offset = Vector2(-a["quadros"][i]["origem"])

# ---------------------------------------------------------------------------------------------
# Substitutos desenhados por código (só enquanto assets/fx/fx.json não traz o efeito)
const SUBSTITUTOS := ["faisca_fraca", "faisca_forte", "faisca_defesa", "poeira_pouso", "poeira_queda",
	"lanca_runica", "lanca_runica_impacto", "raizes", "raizes_fim", "runa_lancamento", "aura_ko",
	# especiais dos personagens novos (enquanto o fx_<id>.json deles não chega)
	"frasco_lancamento", "frasco_voo", "frasco_estilhaco", "dobre_lancamento", "dobre_onda", "dobre_fim",
	"eclipse_lancamento", "eclipse_nuvem", "eclipse_fim", "brasa_lancamento", "brasa_rastro", "brasa_impacto",
	"geada_lancamento", "geada_pilar", "geada_fim", "engrenagem_lancamento", "engrenagem_voo", "engrenagem_fim",
	"penumbra_some", "penumbra_surge", "penumbra_rastro", "arpao_lancamento", "arpao_voo", "arpao_fim"]
## rampas (escuro -> claro) dos substitutos novos
const RAMPAS := {
	"frasco": [Color8(120, 52, 14), Color8(214, 120, 24), Color8(255, 186, 60), Color8(255, 240, 170)],
	"dobre": [Color8(40, 70, 110), Color8(90, 150, 200), Color8(160, 210, 250), Color8(235, 248, 255)],
	"eclipse": [Color8(70, 54, 120), Color8(150, 130, 190), Color8(214, 200, 236), Color8(255, 236, 250)],
	"brasa": [Color8(110, 26, 12), Color8(220, 80, 20), Color8(255, 160, 40), Color8(255, 236, 150)],
	"geada": [Color8(40, 80, 150), Color8(110, 170, 230), Color8(190, 230, 255), Color8(250, 254, 255)],
	"engrenagem": [Color8(96, 58, 20), Color8(176, 120, 44), Color8(232, 186, 90), Color8(255, 236, 180)],
	"penumbra": [Color8(10, 8, 22), Color8(34, 28, 60), Color8(70, 60, 104), Color8(255, 200, 90)],
	"arpao": [Color8(20, 70, 80), Color8(50, 150, 150), Color8(120, 230, 210), Color8(220, 255, 250)],
}
const CONTORNO := Color8(24, 12, 30)

static func _substituto(nome: String) -> Dictionary:
	var qs := []
	var loop := false
	match nome:
		"faisca_fraca":
			for k in 5:
				var im := _img(26, 26)
				var r: float = [4, 7, 9, 10, 9][k]
				_raios(im, Vector2(13, 13), 8, r * (0.0 if k < 2 else 0.5), r, [Color8(255, 250, 220), Color8(255, 205, 80), Color8(240, 120, 40)][mini(k, 2)], 2 if k < 3 else 1, 0.4)
				if k < 3: _disco(im, Vector2(13, 13), [3.0, 2.5, 1.5][k], Color8(255, 255, 240))
				qs.append(_quadro(im, Vector2i(13, 13)))
		"faisca_forte":
			for k in 6:
				var im := _img(40, 40)
				var r: float = [6, 10, 14, 16, 15, 12][k]
				var c: Color = [Color8(255, 255, 240), Color8(255, 230, 120), Color8(255, 190, 70), Color8(250, 140, 50), Color8(220, 90, 60), Color8(170, 70, 90)][k]
				_raios(im, Vector2(20, 20), 10, r * (0.0 if k < 2 else 0.45), r, c, 3 if k < 2 else (2 if k < 4 else 1), 1.1)
				if k < 3: _disco(im, Vector2(20, 20), [5.0, 4.0, 2.5][k], Color8(255, 255, 255))
				if k >= 1 and k <= 3: _anel(im, Vector2(20, 20), r * 0.8, 1.0, Color8(255, 240, 200))
				qs.append(_quadro(im, Vector2i(20, 20)))
		"faisca_defesa":
			for k in 5:
				var im := _img(30, 30)
				var r: float = [4, 7, 10, 12, 13][k]
				_arco(im, Vector2(15, 15), r, 2.0 if k < 3 else 1.0, PI * 0.5, PI * 1.5, [Color8(240, 250, 255), Color8(190, 225, 255), Color8(140, 190, 255), Color8(110, 150, 240), Color8(90, 110, 210)][k])
				if k < 2: _disco(im, Vector2(15, 15), 2.5 - k, Color8(255, 255, 255))
				qs.append(_quadro(im, Vector2i(15, 15)))
		"poeira_pouso", "poeira_queda":
			var grande := nome == "poeira_queda"
			var w := 76 if grande else 50
			var n := 7 if grande else 6
			for k in n:
				var im := _img(w, 22)
				var f := float(k) / (n - 1)
				var d := 4.0 + f * (w * 0.36)
				var r := (3.0 + 3.0 * sin(f * PI)) * (1.4 if grande else 1.0)
				var base := Color8(196, 172, 200).lerp(Color8(130, 110, 150), f)
				for s in [-1, 1]:
					_disco(im, Vector2(w / 2.0 + s * d, 19 - r * 0.6), r, base)
					_disco(im, Vector2(w / 2.0 + s * d * 0.6, 19 - r * 0.4), r * 0.7, base.lightened(0.15))
					if grande: _disco(im, Vector2(w / 2.0 + s * d * 0.3, 19 - r), r * 0.8, base.darkened(0.08))
				qs.append(_quadro(im, Vector2i(w / 2, 20)))
		"lanca_runica":
			loop = true
			for k in 3:
				var im := _img(44, 14)
				_linha(im, Vector2(6, 7), Vector2(34, 7), Color8(130, 70, 230), 4)
				_linha(im, Vector2(8, 7), Vector2(35, 7), Color8(200, 160, 255), 2)
				_linha(im, Vector2(10, 7), Vector2(36, 7), Color8(255, 245, 255), 1)
				_tri(im, Vector2(34, 2), Vector2(34, 12), Vector2(42, 7), Color8(190, 150, 255))
				_tri(im, Vector2(35, 5), Vector2(35, 9), Vector2(40, 7), Color8(255, 250, 255))
				for j in 3:
					var x := 2 + ((j * 5 + k * 3) % 9)
					_disco(im, Vector2(x, 7 + [-3, 3, 0][(j + k) % 3]), 1.0, Color8(170, 120, 255))
				qs.append(_quadro(im, Vector2i(22, 7)))
		"lanca_runica_impacto", "aura_ko":
			var ko := nome == "aura_ko"
			var tam := 64 if ko else 34
			for k in 6:
				var im := _img(tam, tam)
				var c := Vector2(tam / 2.0, tam / 2.0)
				var r := (3.0 + k * (tam * 0.075))
				var cor: Color = Color8(255, 255, 255) if ko else [Color8(255, 245, 255), Color8(220, 180, 255), Color8(170, 120, 255), Color8(130, 80, 230), Color8(100, 60, 190), Color8(80, 45, 150)][k]
				_anel(im, c, r, 2.0 if k < 4 else 1.0, cor)
				if k < 4: _raios(im, c, 6, r * 0.4, r * 1.25, cor, 1, 0.3)
				if k < 2: _disco(im, c, 3.0 - k, Color8(255, 255, 255))
				qs.append(_quadro(im, Vector2i(tam / 2, tam / 2)))
		"raizes", "raizes_fim":
			var fim := nome == "raizes_fim"
			loop = not fim
			for k in (5 if fim else 4):
				var im := _img(36, 34)
				var esc := (1.0 - k * 0.22) if fim else 1.0
				var alturas := [14.0, 24.0, 18.0, 28.0, 12.0]
				for j in 5:
					var bx := 4.0 + j * 7.0
					var h: float = alturas[(j + (0 if fim else k)) % 5] * esc * (0.85 + 0.15 * sin(k * 1.7 + j))
					if h < 2.0: continue
					_tri(im, Vector2(bx - 3, 33), Vector2(bx + 4, 33), Vector2(bx + 1 + (j % 2) * 2, 33 - h), Color8(96, 62, 38))
					_tri(im, Vector2(bx - 1, 33), Vector2(bx + 3, 33), Vector2(bx + 1 + (j % 2) * 2, 33 - h * 0.8), Color8(140, 96, 56))
					_disco(im, Vector2(bx + 1 + (j % 2) * 2, 33 - h + 2), 1.2, Color8(150, 255, 110))
				if fim:
					for j in 6:
						_disco(im, Vector2(4 + j * 6, 30 - k * 4 - (j % 3) * 3), 1.0, Color8(120, 240, 90))
				qs.append(_quadro(im, Vector2i(18, 33)))
		"runa_lancamento":
			for k in 6:
				var im := _img(28, 28)
				var c := Vector2(14, 14)
				var r := 3.0 + k * 1.8
				var cor: Color = [Color8(255, 240, 255), Color8(220, 180, 255), Color8(190, 140, 255), Color8(160, 110, 250), Color8(130, 80, 220), Color8(100, 60, 180)][k]
				_anel(im, c, r, 1.0, cor)
				for j in 4:
					var ang := j * PI * 0.5 + k * 0.4
					_disco(im, c + Vector2(cos(ang), sin(ang)) * r, 1.2, Color8(255, 250, 255))
				if k < 3: _disco(im, c, 2.0, Color8(255, 255, 255))
				qs.append(_quadro(im, Vector2i(14, 14)))
		_:
			return _substituto_novo(nome)
	return {"loop": loop, "quadros": qs, "fps": 15.0}

## substitutos dos FX dos especiais novos: mesma linguagem (contorno de 1 px, 3–4 tons, alfa binário)
static func _substituto_novo(nome: String) -> Dictionary:
	var partes := nome.split("_")
	if not RAMPAS.has(partes[0]): return {}
	var R: Array = RAMPAS[partes[0]]
	var qs := []
	var loop := false
	match nome:
		"frasco_voo":
			loop = true
			for k in 4:
				var im := _img(22, 22)
				var c := Vector2(11, 11)
				var ang := k * PI * 0.5 + 0.4
				var ax := Vector2(cos(ang), sin(ang))
				for j in 3: _disco(im, c - ax * (6 + j * 3) + Vector2(0, (j % 2) * 2 - 1), 1.5 - j * 0.4, R[2 - mini(j, 2)])
				_disco(im, c, 4.5, Color8(60, 90, 80))
				_disco(im, c + ax * 0.5, 3.5, R[2])
				_disco(im, c - ax * 1.0 + Vector2(-1, -1), 1.2, R[3])
				_linha(im, c + ax * 4, c + ax * 7, Color8(150, 110, 60), 2)
				_disco(im, c + ax * 7.5, 1.2, Color8(110, 70, 40))
				qs.append(_quadro(im, Vector2i(11, 11)))
		"dobre_onda":
			loop = true
			for k in 4:
				var im := _img(36, 88)
				var c := Vector2(6 + k, 44)
				for j in 3:
					var r := 22.0 + j * 7.0 + k * 1.5
					_arco_el(im, c, r * 0.55, r * 1.55, 2.0 if j == 0 else 1.0, -1.15, 1.15, R[3 - j])
				for j in 4:
					var yy := 10 + ((j * 23 + k * 9) % 68)
					_disco(im, Vector2(22 + (j % 2) * 5, yy), 1.0, R[3])
				qs.append(_quadro(im, Vector2i(18, 44)))
		"eclipse_nuvem":
			loop = true
			for k in 4:
				var im := _img(48, 30)
				var bolhas := [[12, 16, 7], [22, 12, 8], [33, 15, 7], [26, 19, 7], [16, 20, 5], [38, 19, 5]]
				for b in bolhas:
					var dy := sin(k * PI * 0.5 + b[0] * 0.3) * 1.2
					_disco(im, Vector2(b[0], b[1] + dy), b[2], R[1])
				for b in bolhas:
					var dy := sin(k * PI * 0.5 + b[0] * 0.3) * 1.2
					_disco(im, Vector2(b[0] - 1, b[1] - 2 + dy), b[2] * 0.6, R[2])
				for j in 7:
					var p := Vector2(6 + (j * 13 + k * 5) % 38, 6 + (j * 7 + k * 3) % 18)
					_px(im, int(p.x), int(p.y), R[3]); _px(im, int(p.x) + 1, int(p.y), R[3]); _px(im, int(p.x), int(p.y) - 1, R[3])
				qs.append(_quadro(im, Vector2i(24, 15)))
		"brasa_rastro":
			loop = true
			for k in 4:
				var im := _img(40, 50)
				for j in 9:
					var x := 36 - ((j * 11 + k * 7) % 34)
					var y := 46 - ((j * 17 + k * 5) % 40)
					var r := 2.2 - (36 - x) / 22.0
					_disco(im, Vector2(x, y), maxf(r, 0.8), R[3 - mini(3, (36 - x) / 10)])
				for j in 3:
					_linha(im, Vector2(38, 18 + j * 10 + k % 2), Vector2(26 - j * 3, 20 + j * 10), R[1], 1)
				qs.append(_quadro(im, Vector2i(38, 49)))
		"geada_pilar":
			for k in 7:
				var im := _img(34, 90)
				var h := minf(1.0, (k + 1) / 4.0)
				var picos := [[17, 82, 7], [9, 52, 5], [25, 60, 5], [13, 34, 3], [22, 40, 4]]
				for pz in picos:
					var alt: float = pz[1] * h
					var x: float = pz[0]
					_tri(im, Vector2(x - pz[2], 88), Vector2(x + pz[2], 88), Vector2(x, 88 - alt), R[1])
					_tri(im, Vector2(x - pz[2] * 0.3, 88), Vector2(x + pz[2] * 0.7, 88), Vector2(x, 88 - alt * 0.92), R[2])
					_linha(im, Vector2(x, 86), Vector2(x, 90 - alt * 0.85), R[3], 1)
				if k >= 4:
					for j in 4: _px(im, 8 + j * 6, 30 + (j * 13 + k * 7) % 50, R[3])
				qs.append(_quadro(im, Vector2i(17, 88)))
		"engrenagem_voo":
			loop = true
			for k in 4:
				var im := _img(26, 26)
				var c := Vector2(13, 13)
				for j in 8:
					var ang := j * TAU / 8.0 + k * TAU / 32.0
					_disco(im, c + Vector2(cos(ang), sin(ang)) * 9.5, 2.2, R[1])
				_disco(im, c, 9.0, R[1])
				_disco(im, c + Vector2(-1, -1), 7.0, R[2])
				_anel(im, c, 5.0, 1.0, R[0])
				_disco(im, c, 2.0, Color8(200, 40, 60))
				_px(im, 11, 9, R[3]); _px(im, 10, 10, R[3])
				qs.append(_quadro(im, Vector2i(13, 13)))
		"arpao_voo":
			loop = true
			for k in 3:
				var im := _img(40, 16)
				_linha(im, Vector2(4, 8), Vector2(30, 8), Color8(90, 90, 96), 2)
				_linha(im, Vector2(5, 7), Vector2(30, 7), Color8(170, 176, 180), 1)
				_tri(im, Vector2(29, 3), Vector2(29, 13), Vector2(38, 8), Color8(150, 156, 160))
				_tri(im, Vector2(30, 6), Vector2(30, 10), Vector2(36, 8), Color8(220, 226, 230))
				_tri(im, Vector2(25, 8), Vector2(29, 8), Vector2(27, 3), Color8(120, 126, 130))
				_tri(im, Vector2(25, 8), Vector2(29, 8), Vector2(27, 13), Color8(120, 126, 130))
				for j in 3: _disco(im, Vector2(2 + ((j * 4 + k * 3) % 10), 4 + ((j * 5 + k) % 8)), 1.0, R[2])
				qs.append(_quadro(im, Vector2i(20, 8)))
		"penumbra_some", "penumbra_surge":
			var n := 7
			for k in n:
				var f := float(k) / (n - 1)
				if nome == "penumbra_surge": f = 1.0 - f
				var im := _img(50, 70)
				# coluna de sombra que se fecha até virar uma poça (some) ou o contrário (surge)
				var h := lerpf(64.0, 6.0, f); var w := lerpf(14.0, 22.0, f)
				_disco(im, Vector2(25, 66), w, R[1])
				_tri(im, Vector2(25 - w * 0.7, 66), Vector2(25 + w * 0.7, 66), Vector2(25, 66 - h), R[0])
				_tri(im, Vector2(25 - w * 0.3, 66), Vector2(25 + w * 0.4, 66), Vector2(25 + 3, 66 - h * 0.8), R[1])
				for j in 5:
					var a := j * 1.3 + f * 4.0
					_linha(im, Vector2(25, 64 - h * 0.5), Vector2(25 + cos(a) * w * 1.1, 64 - h * 0.5 - absf(sin(a)) * h * 0.6), R[2], 1)
				if f < 0.6: _disco(im, Vector2(25 + 3, 66 - h * 0.85), 1.0, R[3]); _disco(im, Vector2(25 - 2, 66 - h * 0.85), 1.0, R[3])
				for y in range(66, 70):
					for x in 50: im.set_pixel(x, y, Color(0, 0, 0, 0))
				qs.append(_quadro(im, Vector2i(25, 66)))
		"penumbra_rastro":
			for k in 6:
				var im := _img(30, 30)
				for j in 4:
					var x := 6 + j * 6
					var h := (10.0 + (j % 2) * 8.0) * (1.0 - k / 6.0)
					if h < 1.5: continue
					for yy in int(h):
						_px(im, x + int(sin(yy * 0.5 + j + k) * 2.0), 28 - yy, R[1 if yy % 3 else 2])
				qs.append(_quadro(im, Vector2i(15, 28)))
		"geada_fim":
			# o pilar se parte: estilhaços caindo em volta da base (origem no chão)
			for k in 6:
				var im := _img(44, 80)
				var f := k / 5.0
				for j in 9:
					var x0 := 22.0 + (j - 4) * 3.0
					var y0 := 76.0 - (8 + (j * 23) % 56)
					var px := x0 + (j - 4) * f * 4.0
					var py := y0 + f * f * 70.0 + f * 6.0
					if py > 77.0: continue
					var t := 3.0 - f * 1.5
					_tri(im, Vector2(px - t, py), Vector2(px + t, py), Vector2(px + (j % 3 - 1), py - t * 2.2), R[1 + (j % 2)])
					_px(im, int(px), int(py - t), R[3])
				if k < 3:
					for j in 5: _disco(im, Vector2(10 + j * 6, 76 - (j % 2) * 2), 2.0 - k * 0.5, R[2])
				qs.append(_quadro(im, Vector2i(22, 77)))
		_:
			# lançamentos e fins: explosão de raios/anel/estilhaços na cor do personagem
			var fim := nome.ends_with("_fim") or nome.ends_with("_estilhaco") or nome.ends_with("_impacto")
			var chao := partes[0] in ["geada"] or nome == "brasa_impacto"
			var tam := 40 if fim else 30
			var n := 6 if fim else 5
			for k in n:
				var im := _img(tam, tam)
				var c := Vector2(tam / 2.0, tam - 4.0 if chao and not fim else tam / 2.0)
				var r := 3.0 + k * (tam * (0.08 if fim else 0.07))
				var cor: Color = R[3 - mini(3, k * 4 / n)]
				if partes[0] == "geada" and not fim:
					for j in 7:
						var x := c.x - 12 + j * 4
						_tri(im, Vector2(x - 2, c.y), Vector2(x + 2, c.y), Vector2(x, c.y - (3 + (j % 3) * 3) * minf(1.0, (k + 1) / 3.0)), R[2 - (j % 2)])
				else:
					_anel(im, c, r, 2.0 if k < 3 else 1.0, cor)
					_raios(im, c, 7 if fim else 5, r * 0.5, r * (1.4 if fim else 1.1), cor, 2 if k < 2 else 1, 0.3 + k * 0.2)
					if k < 2: _disco(im, c, 3.0 - k, R[3])
					if fim:
						for j in 6:
							var a := j * 1.05 + 0.4
							_disco(im, c + Vector2(cos(a), sin(a)) * r * 1.2, 1.2, R[2])
				qs.append(_quadro(im, Vector2i(int(c.x), int(c.y))))
	return {"loop": loop, "quadros": qs, "fps": 15.0}

## arco de elipse (raios rx, ry) entre os ângulos a0 e a1
static func _arco_el(im: Image, c: Vector2, rx: float, ry: float, larg: float, a0: float, a1: float, cor: Color) -> void:
	var passos := int((a1 - a0) * maxf(rx, ry) * 1.5) + 2
	for i in passos + 1:
		var a := lerpf(a0, a1, float(i) / passos)
		var p := c + Vector2(cos(a) * rx, sin(a) * ry)
		if larg <= 1.0: _px(im, int(p.x), int(p.y), cor)
		else: _disco(im, p, larg * 0.5 + 0.2, cor)

static func _img(w: int, h: int) -> Image:
	return Image.create(w, h, false, Image.FORMAT_RGBA8)

static func _quadro(im: Image, origem: Vector2i) -> Dictionary:
	_contornar(im)
	return {"tex": ImageTexture.create_from_image(im), "origem": origem}

static func _px(im: Image, x: int, y: int, c: Color) -> void:
	if x >= 0 and y >= 0 and x < im.get_width() and y < im.get_height(): im.set_pixel(x, y, c)

static func _disco(im: Image, c: Vector2, r: float, cor: Color) -> void:
	if r < 0.5: return
	for y in range(int(c.y - r) - 1, int(c.y + r) + 2):
		for x in range(int(c.x - r) - 1, int(c.x + r) + 2):
			if Vector2(x + 0.5, y + 0.5).distance_to(c) <= r: _px(im, x, y, cor)

static func _anel(im: Image, c: Vector2, r: float, larg: float, cor: Color) -> void:
	_arco(im, c, r, larg, 0.0, TAU, cor)

static func _arco(im: Image, c: Vector2, r: float, larg: float, a0: float, a1: float, cor: Color) -> void:
	for y in range(int(c.y - r - larg) - 1, int(c.y + r + larg) + 2):
		for x in range(int(c.x - r - larg) - 1, int(c.x + r + larg) + 2):
			var d := Vector2(x + 0.5, y + 0.5) - c
			if absf(d.length() - r) > larg * 0.5 + 0.25: continue
			var ang := fposmod(d.angle(), TAU)
			if (ang >= a0 and ang <= a1) or (ang + TAU >= a0 and ang + TAU <= a1): _px(im, x, y, cor)

static func _linha(im: Image, a: Vector2, b: Vector2, cor: Color, larg := 1) -> void:
	var n := int(maxf(absf(b.x - a.x), absf(b.y - a.y))) + 1
	for i in n + 1:
		var p := a.lerp(b, float(i) / n)
		if larg <= 1: _px(im, int(p.x), int(p.y), cor)
		else: _disco(im, p, larg * 0.5, cor)

static func _raios(im: Image, c: Vector2, n: int, r0: float, r1: float, cor: Color, larg: int, giro: float) -> void:
	for j in n:
		var ang := giro + j * TAU / n
		var l := r1 * (1.0 if j % 2 == 0 else 0.7)
		_linha(im, c + Vector2(cos(ang), sin(ang)) * r0, c + Vector2(cos(ang), sin(ang)) * l, cor, larg)

static func _tri(im: Image, a: Vector2, b: Vector2, c: Vector2, cor: Color) -> void:
	var x0 := int(minf(a.x, minf(b.x, c.x))); var x1 := int(maxf(a.x, maxf(b.x, c.x))) + 1
	var y0 := int(minf(a.y, minf(b.y, c.y))); var y1 := int(maxf(a.y, maxf(b.y, c.y))) + 1
	for y in range(y0, y1):
		for x in range(x0, x1):
			var p := Vector2(x + 0.5, y + 0.5)
			var d1 := (p - b).cross(a - b); var d2 := (p - c).cross(b - c); var d3 := (p - a).cross(c - a)
			var neg := d1 < 0 or d2 < 0 or d3 < 0; var pos := d1 > 0 or d2 > 0 or d3 > 0
			if not (neg and pos): _px(im, x, y, cor)

## contorno escuro de 1 px em volta de tudo que foi desenhado
static func _contornar(im: Image) -> void:
	var w := im.get_width(); var h := im.get_height()
	var borda := []
	for y in h:
		for x in w:
			if im.get_pixel(x, y).a > 0.5: continue
			for d in [Vector2i(1, 0), Vector2i(-1, 0), Vector2i(0, 1), Vector2i(0, -1)]:
				var q: Vector2i = Vector2i(x, y) + d
				if q.x >= 0 and q.y >= 0 and q.x < w and q.y < h and im.get_pixel(q.x, q.y).a > 0.5:
					borda.append(Vector2i(x, y)); break
	for p in borda: im.set_pixelv(p, CONTORNO)
