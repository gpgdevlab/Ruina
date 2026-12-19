extends Node
## Cena de teste do CenarioPixel: SubViewport 480x270 (nearest), câmera passeando de -240 a 240 como no jogo
## (centro y = -101, sobe nos pulos), um quadro de idle da Ysolde e do Morrowen para comparar a escala, e capturas.
## Uso: godot --path . res://scenes/teste_cenario_pixel.tscn -- --saida=/pasta [--cenario=<id>]   (sem --saida só passeia em laço)

var sv: SubViewport
var mundo: Node2D
var cam: Camera2D
var cen: CenarioPixel
var lutadores: Array[Node2D] = []
var saida := ""
var palco := ""   # --cenario=<id> (vazio = santuário)

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--saida="): saida = a.split("=")[1]
		if a.begins_with("--cenario="): palco = a.split("=")[1]
	sv = SubViewport.new()
	sv.size = Vector2i(480, 270)
	sv.canvas_item_default_texture_filter = Viewport.DEFAULT_CANVAS_ITEM_TEXTURE_FILTER_NEAREST
	sv.snap_2d_transforms_to_pixel = true
	sv.render_target_update_mode = SubViewport.UPDATE_ALWAYS
	add_child(sv)
	mundo = Node2D.new(); sv.add_child(mundo)
	cen = CenarioPixel.new(); cen.usar(palco); mundo.add_child(cen)
	lutadores.append(_personagem("ysolde", false))
	lutadores.append(_personagem("morrowen", true))
	cam = Camera2D.new(); mundo.add_child(cam); cam.make_current()
	cen.configurar(cam)
	var tr := TextureRect.new(); tr.texture = sv.get_texture()
	tr.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	tr.stretch_mode = TextureRect.STRETCH_SCALE
	tr.size = Vector2(1440, 810)
	add_child(tr)
	_rodar()

func _personagem(id: String, espelha: bool) -> Node2D:
	var raiz := Node2D.new(); raiz.z_index = 10; mundo.add_child(raiz)
	var jp := "res://assets/%s/pixel/%s.json" % [id, id]
	if not FileAccess.file_exists(jp): return raiz
	var d: Dictionary = JSON.parse_string(FileAccess.get_file_as_string(jp))
	var q: Dictionary = d["animacoes"]["idle"]["quadros"][0]
	var tex := load("res://assets/%s/pixel/%s_%d.png" % [id, id, int(q["pagina"])]) as Texture2D
	var at := AtlasTexture.new(); at.atlas = tex
	at.region = Rect2(q["rect"][0], q["rect"][1], q["rect"][2], q["rect"][3])
	var s := Sprite2D.new(); s.texture = at; s.centered = false
	s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	s.offset = -Vector2(q["origem"][0], q["origem"][1])
	if espelha:
		s.flip_h = true; s.offset.x = -(float(q["rect"][2]) - float(q["origem"][0]))
	# sombra simples no chão (elipse escura de pixels)
	var sombra := Polygon2D.new(); sombra.color = Color(0.08, 0.04, 0.12, 1.0)
	var pts := PackedVector2Array()
	for k in 16: pts.append(Vector2(cos(k * TAU / 16) * 18, sin(k * TAU / 16) * 3))
	sombra.polygon = pts
	raiz.add_child(sombra); raiz.add_child(s)
	return raiz

func _pos_camera(x: float, y: float, sep := 200.0) -> void:
	cam.position = Vector2(roundf(clampf(x, -240, 240)), roundf(y))
	lutadores[0].position = Vector2(roundf(cam.position.x - sep * 0.5), 0)
	lutadores[1].position = Vector2(roundf(cam.position.x + sep * 0.5), 0)

func _salvar(nome: String) -> void:
	await RenderingServer.frame_post_draw
	if saida == "": return
	var img := sv.get_texture().get_image()
	img.save_png("%s/%s_1x.png" % [saida, nome])
	img.resize(1440, 810, Image.INTERPOLATE_NEAREST)
	img.save_png("%s/%s.png" % [saida, nome])
	print("captura ", nome, " cam=", cam.position)

func _esperar(s: float) -> void:
	await get_tree().create_timer(s).timeout

func _rodar() -> void:
	await get_tree().process_frame
	# 1) passeio da câmera de -240 a 240
	var i := 0
	for x in [-240.0, -120.0, 0.0, 120.0, 240.0]:
		_pos_camera(x, -101)
		await _esperar(0.4)
		await _salvar("palco_x%d" % int(x))
		i += 1
	# 2) pulo (câmera sobe 40 px) nas pontas
	_pos_camera(-240, -141); await _esperar(0.3); await _salvar("palco_pulo_esq")
	_pos_camera(240, -141); await _esperar(0.3); await _salvar("palco_pulo_dir")
	# 3) impacto: runas e fantasmas reagem
	_pos_camera(0, -101); await _esperar(0.2)
	cen.impacto(Vector2(0, -60), 40.0, false)
	await _esperar(0.12); await _salvar("palco_impacto")
	# 4) sequência de quadros (animações vivas) e passeio contínuo para checar tremor
	for k in 8:
		_pos_camera(-60.0 + k * 7.0, -101)
		await _esperar(0.09)
		await _salvar("anim_%02d" % k)
	if saida != "":
		get_tree().quit()
	else:
		while true:
			for k in 480:
				_pos_camera(-240 + k, -101); await get_tree().process_frame
			for k in 480:
				_pos_camera(240 - k, -101); await get_tree().process_frame
