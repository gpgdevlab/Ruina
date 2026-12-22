extends Node2D
## Cena de teste do placar: os dois lutadores parados e a HUD passando por
## valores e avisos. Com -- --captura-hud=DIR salva capturas (ampliadas 3x, nearest) e sai.

const HUD := preload("res://scripts/hud.gd")
var hud: Control
var t := 0.0
var dir_captura := ""
var passo := 0
var bonecos := []

func _ready() -> void:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--captura-hud="): dir_captura = a.split("=")[1]
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	var fundo := ColorRect.new(); fundo.color = Color8(70, 92, 110); fundo.size = Vector2(480, 270); add_child(fundo)
	var ids := ["ysolde", "morrowen"]
	for i in 2:
		var p := "res://assets/%s/pixel/%s.json" % [ids[i], ids[i]]
		var b := Sprites.Boneco.new(p)
		b.sprite.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		b.position = Vector2(180 if i == 0 else 300, 236)
		b.olhando = 1 if i == 0 else -1
		b.tocar("idle"); add_child(b); bonecos.append(b)
	var cl := CanvasLayer.new(); cl.layer = 10; add_child(cl)
	hud = Control.new(); hud.set_script(HUD); cl.add_child(hud)
	hud.configurar(Personagens.dados("YSOLDE"), Personagens.dados("MORROWEN"))
	hud.definir_tempo(99)
	hud.mostrar("ROUND 1")

func _process(dt: float) -> void:
	t += dt
	for b in bonecos: b.avancar(dt)
	hud.definir_tempo(maxi(0, 99 - int(t * 4.0)))
	var roteiro := [
		[0.30, "cap", "a_round"],
		[1.20, "mostrar", "LUTEM!"],
		[1.50, "cap", "b_lutem"],
		[2.00, "vida", null],
		[2.35, "cap", "c_dano"],
		[3.00, "nocaute", null],
		[3.55, "cap", "d_nocaute"],
		[4.20, "vence", null],
		[5.00, "cap", "e_vence"],
		[5.40, "mostrar", "PERFEITO!"],
		[6.10, "cap", "f_perfeito"],
		[6.20, "fim", null],
	]
	while passo < roteiro.size() and t >= roteiro[passo][0]:
		var r: Array = roteiro[passo]; passo += 1
		match r[1]:
			"cap": _captura(r[2])
			"mostrar": hud.mostrar(r[2])
			"vida":
				hud.mostrar("")
				hud.aviso_lado(0, "5 GOLPES  182"); hud.aviso_lado(1, "GUARDA QUEBRADA"); hud.definir_guarda(1, 0.2)
				hud.definir_marcas(0, [{"tipo": "frascos", "n": 2, "max": 3}, {"tipo": "selo", "texto": "FÚRIA", "cor": Color8(255, 120, 60)}])
				hud.definir_treino("SOCO FORTE\nPREPARAÇÃO 9   ATIVO 3   RECUPERAÇÃO 14\nVANTAGEM  +2 / -5")
				hud.definir_vida(0, 0.64); hud.definir_vida(1, 0.21); hud.definir_rounds(0, 1)
			"nocaute":
				hud.definir_vida(1, 0.0); hud.mostrar("NOCAUTE!")
			"vence":
				hud.definir_rounds(0, 2); hud.mostrar("YSOLDE VENCE", "melhor de 3")
			"fim":
				if dir_captura != "": get_tree().quit()

func _captura(nome: String) -> void:
	if dir_captura == "": return
	var img := get_viewport().get_texture().get_image()
	img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png("%s/hud_%s.png" % [dir_captura, nome])
