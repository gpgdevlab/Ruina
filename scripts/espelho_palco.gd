class_name EspelhoPalco
extends Node2D
## O gelo que reflete com atraso (chave opcional "espelho" no layout.json): guarda o desenho dos dois lutadores a cada quadro e mostra o
## de "atraso" segundos atrás, nas placas em pé ("dentro" = a parte lisa delas) e no chão. É só enfeite: não acerta nem empurra ninguém.

const TINTA := preload("res://shaders/espelho.gdshader")

var pes: Array = []:              # quem está em cena (Lutador)
	set(v):
		pes = v; _montar()
var _cfg := {}
var _filas: Array = []            # por lutador: [[hora, textura, deslocamento, transformação no mundo, visível], ...]
var _placa: Array = []            # Sprite2D na placa
var _piso: Array = []             # Sprite2D no chão
var _mats: Array = []             # [material da placa, material do chão]
var _t := 0.0

func preparar(cfg: Dictionary, dentro: Texture2D, z_chao: int) -> void:
	_cfg = cfg
	for na_placa in [true, false]:
		var m := ShaderMaterial.new(); m.shader = TINTA
		m.set_shader_parameter("na_placa", na_placa); m.set_shader_parameter("forca", 1.0 if na_placa else 0.95)
		if na_placa: m.set_shader_parameter("dentro", dentro)
		_mats.append(m)
	_cfg["z_chao"] = z_chao

func _montar() -> void:
	for s in _placa + _piso: s.queue_free()
	_placa = []; _piso = []; _filas = []
	for l in pes:
		_filas.append([])
		for i in 2:
			var s := Sprite2D.new(); s.centered = false; s.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST; s.visible = false
			s.material = _mats[i]; s.z_index = int(_cfg["z"]) if i == 0 else int(_cfg["z_chao"])
			add_child(s); (_placa if i == 0 else _piso).append(s)

## off_x: quanto a câmera andou do centro
func atualizar(dt: float, off_x: float) -> void:
	_t += dt
	var f := float(_cfg["f"]); var anda := roundf(off_x * (1.0 - f)); var pos: Array = _cfg["pos"]
	_mats[0].set_shader_parameter("placa_pos", Vector2(float(pos[0]) + anda, float(pos[1])))
	for m in _mats: m.set_shader_parameter("t", floorf(_t * 8.0) / 8.0)
	var esc := float(_cfg["escala"]); var pe := float(_cfg["pe"])
	for i in pes.size():
		var l: Node2D = pes[i]
		if not is_instance_valid(l): continue
		var b: Sprites.Boneco = l.boneco; var fila: Array = _filas[i]
		if dt > 0.0:
			fila.append([_t, b.sprite.texture, b.sprite.offset, l.transform * b.transform * b.pivo.transform * b.sprite.transform, l.visible and b.visible])
		while fila.size() > 1 and float(fila[1][0]) <= _t - float(_cfg["atraso"]): fila.pop_front()
		if fila.is_empty(): continue
		var q: Array = fila[0]
		for s in [_placa[i], _piso[i]]:
			s.visible = q[4] and q[1] != null
			if s.texture != q[1]: s.texture = q[1]
			s.offset = q[2]
		var tr: Transform2D = q[3]
		# na placa: mais longe, então menor e andando menos que a câmera
		_placa[i].transform = Transform2D(0.0, Vector2(esc, esc), 0.0, Vector2(roundf(off_x * (1.0 - esc)), pe)) * tr
		_piso[i].transform = Transform2D(0.0, Vector2(1, -1), 0.0, Vector2.ZERO) * tr
