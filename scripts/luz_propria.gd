extends RefCounted
class_name LuzPropria
## Luz própria dos lutadores: o que acende neles, na luta e nas telas. É o único lugar que mexe nisso.
##   vestir(boneco, dados)   troca o material do lutador pelo de shaders/lutador.gdshader e liga a luz
##   quadro(boneco, q)       a cada desenho novo, entrega ao shader a região, o mapa de luz e a arma daquele quadro
## Lutador novo não precisa de código: basta a paleta dizer o que acende (fonte-blender/modelagem/pxchar_<id>.py)
## e rodar fonte-blender/pipeline/luz.py, que grava em assets/<id>/pixel/luz/ o mapa de cada folha e, se a arma tem
## energia viva (a espada de fogo do Vaelor, o martelo elétrico do Thor), o arma.json com o jeito e as cores dela.

const CORPO := preload("res://shaders/lutador.gdshader")
const TIPO_ARMA := {"raio": 4, "chama": 6}      # os mesmos números de shaders/luz.gdshaderinc
const GIRO_MAX := 9.0                           # quanto a energia fica para trás num golpe rápido (px na ponta)

static var _mapas := {}     # caminho da folha -> mapa de luz (ou null)
static var _armas := {}     # caminho da folha -> {"tipo", "cores"} da arma viva ({} = não tem)

## dados = Personagens.dados(id): quem tem "contorno" (Tisne) ganha o contorno aceso, só na roupa normal
static func vestir(b: Sprites.Boneco, dados := {}, roupa := 0) -> ShaderMaterial:
	var m := ShaderMaterial.new(); m.shader = CORPO
	if dados.has("contorno") and roupa == 0:
		m.set_shader_parameter("tinta", dados["contorno"]); m.set_shader_parameter("contorno_luz", 1.0)
		m.set_shader_parameter("forca_contorno", float(dados.get("contorno_forca", 0.78)))
	b.sprite.material = m; b.aceso = true; b._quadro = -1
	return m

## uma cópia do lutador que segue o mesmo desenho (o reflexo no chão): recebe tudo o que o material dele receber
static func copia(b: Sprites.Boneco, shader: Shader) -> ShaderMaterial:
	var m: ShaderMaterial = b.sprite.material.duplicate(); m.shader = shader
	b.copias.append(m); b.pagina = null; b._quadro = -1
	return m

## mapa de luz de uma folha: o da própria roupa, se ela tiver desenho próprio; senão o da folha normal, que tem o mesmo encaixe
static func mapa(folha: Texture2D) -> Texture2D:
	var p := folha.resource_path
	if not _mapas.has(p):
		_mapas[p] = null
		var nome := p.get_file(); var pasta := p.get_base_dir(); var lugares := [pasta]
		var i := pasta.find("/skins/")
		if i >= 0:
			var base := pasta.substr(0, i); var resto := pasta.substr(i + 7); var f := resto.find("/")
			lugares.append_array([base + (resto.substr(f) if f >= 0 else ""), base + "/extra"])
		for l in lugares:
			var c := "%s/luz/%s" % [l, nome]
			if ResourceLoader.exists(c): _mapas[p] = load(c); break
	return _mapas[p]

## lê antes da luta os mapas de todas as páginas do lutador: a leitura no primeiro uso travava um quadro no meio do golpe
static func preparar(b: Sprites.Boneco) -> void:
	for a in b.folha["anims"].values():
		for q in a["quadros"]: mapa(q["tex"].atlas)

## a energia da arma que o lutador tem na mão agora: {"tipo", "cores"}, ou {} se a arma dele não é de energia
static func arma_viva(b: Sprites.Boneco) -> Dictionary:
	return _arma(b.pagina) if b.pagina != null else {}

## a arma viva do dono da folha, já com as cores da roupa. Folha em "sem/" é a de mãos vazias
static func _arma(folha: Texture2D) -> Dictionary:
	var p := folha.resource_path
	if not _armas.has(p):
		_armas[p] = {}
		var i := p.find("/pixel/"); var js := p.substr(0, i) + "/pixel/luz/arma.json"
		if i >= 0 and not "/sem/" in p and ResourceLoader.exists(js):
			var d: Dictionary = (load(js) as JSON).data; var s := p.find("/skins/"); var cores := PackedVector3Array()
			for h in d["cores"].get(p.substr(s + 7).get_slice("/", 0) if s >= 0 else "normal", d["cores"]["normal"]):
				var c := Color(h); cores.append(Vector3(c.r, c.g, c.b))
			_armas[p] = {"tipo": TIPO_ARMA[d["tipo"]], "cores": cores}
	return _armas[p]

static func _por(b: Sprites.Boneco, nome: String, valor: Variant) -> void:
	(b.sprite.material as ShaderMaterial).set_shader_parameter(nome, valor)
	for m in b.copias: m.set_shader_parameter(nome, valor)

## o boneco mudou de desenho: atualiza o material dele
static func quadro(b: Sprites.Boneco, q: Dictionary) -> void:
	var at: AtlasTexture = q["tex"]
	var tam := at.atlas.get_size(); var r := at.region
	_por(b, "regiao", Vector4(r.position.x / tam.x, r.position.y / tam.y, (r.end.x - 0.5) / tam.x, (r.end.y - 0.5) / tam.y))
	var arma := _arma(at.atlas)
	if b.pagina != at.atlas:
		b.pagina = at.atlas
		_por(b, "mapa_luz", mapa(at.atlas)); _por(b, "arma_tipo", arma.get("tipo", 0))
		if not arma.is_empty(): _por(b, "arma_cor", arma["cores"])
	if arma.is_empty() or not (q.has("lamina") or q["ossos"].has("arma")): return
	# cabo e ponta em pixels da folha: medidos na própria lâmina ("lamina" no json) ou tirados dos ossos
	var o := Vector2(q["origem"]); var mao: Vector2 = q["ossos"]["hand_r"]; var bate: Vector2 = q["ossos"].get("arma", mao)
	var a: Vector4 = q["lamina"] if q.has("lamina") else Vector4(o.x + mao.x * b.ppm, o.y - mao.y * b.ppm, o.x + bate.x * b.ppm, o.y - bate.y * b.ppm)
	_por(b, "arma", a + Vector4(r.position.x, r.position.y, r.position.x, r.position.y))
	_por(b, "arma_frente", q.get("a_vista", 1.0) > 0.45)
	var eixo := Vector2(a.z - a.x, a.w - a.y)
	var giro := b.eixo_arma.angle_to(eixo) if b.eixo_arma != Vector2.ZERO else 0.0
	b.giro_arma = lerpf(b.giro_arma, clampf(-giro * 14.0, -GIRO_MAX, GIRO_MAX), 0.6); b.eixo_arma = eixo
	_por(b, "arma_giro", b.giro_arma)
