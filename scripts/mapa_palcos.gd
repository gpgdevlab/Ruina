extends Control
## Mapa de escolha de palco, em dois níveis: "sistema" (os planetas girando no espaço) e "planeta" (o globo de perto,
## com um pino em cada palco e uma janela mostrando o palco marcado ao vivo).
## A janela é um BURACO no desenho do espaço: o palco de verdade já fica desenhado atrás do menu (titulo.gd), então
## não precisa de outra tela nem de miniatura, e ao confirmar o buraco cresce até o palco tomar a tela toda.
## Quem lê as teclas é o titulo.gd; aqui ficam o estado do mapa e o desenho.

const HUD := preload("res://scripts/hud.gd")
const W := 480
const H := 270
const TINTA := Color8(14, 6, 24)
const OURO := Color8(242, 196, 92)
const OURO_ESC := Color8(146, 88, 42)
const LILAS := Color8(186, 160, 220)
const CREME := Color8(255, 240, 206)
const JANELA := Rect2(238, 64, 230, 126)   # onde o palco aparece no nível "planeta"
const GLOBO := Vector2(118, 138)           # centro do globo de perto
const PORTAL := Vector2(34, 164)           # ALEATÓRIO no mapa do espaço
const T_ZOOM := 0.45

var nivel := "sistema"
var cursor := 0            # 0 = ALEATÓRIO, 1.. = planetas
var local := []            # palco marcado em cada planeta (lembrado ao sair e voltar)
var planetas := []
var zoom := 0.0            # 0 = mapa do espaço, 1 = planeta de perto
var abre := 0.0            # 0 = janela normal, 1 = palco na tela toda (ao confirmar)
var origem := JANELA       # de onde o buraco cresce ao confirmar
var t := 0.0
var _giro := []            # longitude virada para a tela, em graus
var _t_troca := 9.0        # tempo desde a última troca de palco (a janela pisca)
var _globos := []
var _tex := []             # [mapa grande, mapa pequeno]
var _frente: Node2D
var _estrelas := []
var _ceu: Texture2D
var _f8: Font
var _fs: Font

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE; texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_f8 = HUD.fonte("res://assets/fontes/press-start-2p-400.woff2"); _fs = HUD.fonte("res://assets/fontes/silkscreen-400.woff2")
	_ceu = load("res://assets/ui/planetas/ceu.png")
	planetas = Planetas.todos()
	var sh: Shader = load("res://shaders/planeta.gdshader")
	for p in planetas:
		var base := "res://assets/ui/planetas/" + str(p["id"])
		_tex.append([load(base + ".png"), load(base + "_p.png")])
		var m := ShaderMaterial.new(); m.shader = sh
		m.set_shader_parameter("paleta", load(base + "_cores.png"))
		m.set_shader_parameter("inclina", deg_to_rad(p["inclina"])); m.set_shader_parameter("tomba", deg_to_rad(p["tomba"]))
		m.set_shader_parameter("ar", Color(p["ar"])); m.set_shader_parameter("oco", p.get("oco", false))
		if p.has("anel"): m.set_shader_parameter("anel", Vector2(p["anel"][0], p["anel"][1]))
		var g := ColorRect.new(); g.material = m; g.mouse_filter = Control.MOUSE_FILTER_IGNORE
		add_child(g); _globos.append(g); _giro.append(float(p["lugares"][0]["lon"])); local.append(0)
	_frente = Node2D.new(); add_child(_frente); _frente.draw.connect(_desenhar_frente)
	var rs := RandomNumberGenerator.new(); rs.seed = 3
	for i in 46: _estrelas.append([rs.randi_range(2, W - 3), rs.randi_range(40, 200), rs.randf() * TAU, rs.randf_range(1.2, 3.2)])
	_posicionar()

# ---------------------------------------------------------------- comandos (chamados pelo titulo.gd)
## volta para o mapa do espaço, sem animação (ao chegar da escolha de personagem)
func reiniciar() -> void:
	nivel = "sistema"; zoom = 0.0; abre = 0.0; origem = JANELA; _posicionar()

func andar(d: int) -> void:
	if nivel == "sistema": cursor = posmod(cursor + d, planetas.size() + 1)
	else:
		var i := cursor - 1
		local[i] = posmod(local[i] + d, planetas[i]["lugares"].size()); _t_troca = 0.0

## confirma: "" = entrou no planeta; senão, o id do palco escolhido
func confirmar() -> String:
	if nivel == "sistema" and cursor > 0:
		nivel = "planeta"; _t_troca = 0.0; return ""
	var id := ""
	if nivel == "planeta":
		id = palco_marcado(); origem = _janela()
	else:
		var ids := Cenarios.ids(); id = ids[randi() % ids.size()]; origem = Rect2(PORTAL, Vector2.ZERO)
	abre = 0.001
	return id

## sai do planeta para o espaço; falso = já estava no espaço (o titulo volta para a escolha de personagem)
func voltar() -> bool:
	if nivel == "sistema": return false
	nivel = "sistema"; return true

func palco_marcado() -> String:
	return "" if cursor == 0 else str(_lugar()["id"])

## o fundo com o palco vivo só precisa ser desenhado quando a janela está aberta
func mostra_palco() -> bool:
	return abre > 0.0 or _janela().size.y > 0.0

## onde o centro da câmera do palco cai na tela
func centro_palco() -> Vector2:
	return (buraco() if abre > 0.0 else JANELA).get_center().round()

func _lugar() -> Dictionary:
	return planetas[cursor - 1]["lugares"][local[cursor - 1]]

# ---------------------------------------------------------------- movimento
static func _suave(k: float) -> float:
	return k * k * (3.0 - 2.0 * k)

func _process(dt: float) -> void:
	if not is_visible_in_tree(): return
	t += dt; _t_troca += dt
	zoom = move_toward(zoom, 1.0 if nivel == "planeta" else 0.0, dt / T_ZOOM)
	if abre > 0.0: abre = minf(1.0, abre + dt / 0.4)
	for i in planetas.size():
		if i == cursor - 1 and nivel == "planeta":   # gira pelo lado mais curto até o palco marcado
			var alvo: float = planetas[i]["lugares"][local[i]]["lon"] + sin(t * 0.7) * 4.0
			_giro[i] += wrapf(alvo - _giro[i], -180.0, 180.0) * (1.0 - exp(-7.0 * dt))
		else: _giro[i] = wrapf(_giro[i] - float(planetas[i]["giro"]) * dt, -180.0, 180.0)
	_posicionar()
	queue_redraw(); _frente.queue_redraw()

func _centro(i: int) -> Vector2:
	var m := Vector2(planetas[i]["mapa"][0], planetas[i]["mapa"][1])
	if cursor == 0: return m
	var foco := Vector2(planetas[cursor - 1]["mapa"][0], planetas[cursor - 1]["mapa"][1])
	var k := _suave(zoom)
	return (foco.lerp(GLOBO, k) + (m - foco) * lerpf(1.0, 3.6, k)).round()   # os outros se afastam, como num zoom

func _raio(i: int) -> float:
	var p: Dictionary = planetas[i]; var k := _suave(zoom); var r := float(p["raio"])
	if i == cursor - 1: return roundf(lerpf(r + 2.0, float(p["raio_grande"]), k))
	return roundf(r * lerpf(1.0, 2.2, k))

func _posicionar() -> void:
	for i in planetas.size():
		var g: ColorRect = _globos[i]; var r := _raio(i); var c := _centro(i)
		var folga := 1.26
		if planetas[i].has("anel"): folga = float(planetas[i]["anel"][1]) + 0.04
		var lado := ceilf(r * folga) * 2.0
		g.size = Vector2(lado, lado); g.position = c - g.size / 2.0
		var a := 1.0 - clampf(abre * 3.0, 0.0, 1.0)
		if i != cursor - 1: a *= clampf(1.0 - zoom * 2.0, 0.0, 1.0)
		g.visible = a > 0.0; g.color = Color(1, 1, 1, a)
		var m: ShaderMaterial = g.material
		m.set_shader_parameter("mapa", _tex[i][0 if r > 38.0 else 1])
		m.set_shader_parameter("lado", lado); m.set_shader_parameter("raio", r)
		m.set_shader_parameter("lon", deg_to_rad(_giro[i]))
		m.set_shader_parameter("lon_nuvem", deg_to_rad(_giro[i] - t * float(planetas[i].get("nuvens", 2.5))))
		m.set_shader_parameter("brilho", 0.5 + 0.5 * sin(t * 2.2 + i))

## ponto do globo na tela (z > 0 = do lado de cá); a conta inversa da que o shader faz
func _na_tela(i: int, lugar: Dictionary) -> Vector3:
	var p: Dictionary = planetas[i]
	var lo := deg_to_rad(lugar["lon"] - _giro[i]); var la := deg_to_rad(lugar["lat"])
	var inc := deg_to_rad(p["inclina"]); var tom := deg_to_rad(p["tomba"])
	var y0 := sin(la); var z0 := cos(la) * cos(lo)
	var e := Vector2(cos(la) * sin(lo), y0 * cos(inc) - z0 * sin(inc))
	var q := Vector2(e.x * cos(tom) + e.y * sin(tom), -e.x * sin(tom) + e.y * cos(tom)) * float(lugar["altura"]) * _raio(i)
	var c := _centro(i)
	return Vector3(roundf(c.x + q.x), roundf(c.y - q.y), y0 * sin(inc) + z0 * cos(inc))

# ---------------------------------------------------------------- a janela
## abre na vertical, no fim da aproximação
func _janela() -> Rect2:
	var h := roundf(JANELA.size.y * _suave(clampf((zoom - 0.65) / 0.35, 0.0, 1.0)) / 2.0) * 2.0
	return Rect2(JANELA.position.x, JANELA.get_center().y - h / 2.0, JANELA.size.x, h)

func buraco() -> Rect2:
	if abre <= 0.0: return _janela()
	var k := _suave(abre)
	var a := origem.position.lerp(Vector2.ZERO, k).floor(); var b := origem.end.lerp(Vector2(W, H), k).ceil()
	return Rect2(a, b - a)

# ---------------------------------------------------------------- desenho
func _r(ci: CanvasItem, x: float, y: float, w: float, h: float, c: Color) -> void:
	if w > 0 and h > 0: ci.draw_rect(Rect2(x, y, w, h), c)

func _txt_centro(f: Font, cx: float, y: float, s: String, cor: Color) -> void:
	var lw := int(f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
	var pos := Vector2(int(cx) - lw / 2, y)
	if f == _f8: HUD.texto_nome(_frente, f, pos, s, cor, TINTA)
	else: HUD.texto_px(_frente, f, pos, s, 8, cor, TINTA, true)

## o espaço, em volta do buraco da janela
func _draw() -> void:
	var b := buraco()
	var partes := [Rect2(0, 0, W, H)]
	if b.size.y > 0.0: partes = [Rect2(0, 0, W, b.position.y), Rect2(0, b.end.y, W, H - b.end.y),
		Rect2(0, b.position.y, b.position.x, b.size.y), Rect2(b.end.x, b.position.y, W - b.end.x, b.size.y)]
	for p in partes:
		if p.size.x > 0.0 and p.size.y > 0.0: draw_texture_rect_region(_ceu, p, p)
	for e in _estrelas:
		if b.has_point(Vector2(e[0], e[1])): continue
		var k := 0.5 + 0.5 * sin(t * e[3] + e[2])
		if k > 0.55: _r(self, e[0], e[1], 1, 1, Color8(236, 226, 255))
		if k > 0.93:
			_r(self, e[0] - 1, e[1], 3, 1, Color8(170, 140, 230)); _r(self, e[0], e[1] - 1, 1, 3, Color8(170, 140, 230))
			_r(self, e[0], e[1], 1, 1, Color.WHITE)
	if abre <= 0.0 and zoom < 0.5: _rota()

## caminho pontilhado que liga os mundos, com uma luz correndo por ele
func _rota() -> void:
	var a := PORTAL if cursor == 0 or zoom <= 0.0 else PORTAL + (_centro(cursor - 1) - Vector2(planetas[cursor - 1]["mapa"][0], planetas[cursor - 1]["mapa"][1]))
	var n := 0
	for i in planetas.size():
		var c := _centro(i); var passos := int(a.distance_to(c) / 5.0)
		for k in passos:
			var u := (k + 0.5) / passos
			var pt := a.lerp(c, u) + Vector2(0, -7.0 * sin(u * PI)); n += 1
			var viva := posmod(n - int(t * 16.0), 26) < 3
			_r(self, int(pt.x), int(pt.y), 2, 2, Color(OURO if viva else Color8(128, 100, 186), 1.0 - zoom * 2.0))
		a = c

func _desenhar_frente() -> void:
	if abre > 0.0:
		if abre < 1.0: _moldura(buraco())
		return
	if zoom < 0.5: _frente_sistema(1.0 - zoom * 2.0)
	if nivel == "planeta" or zoom > 0.65: _frente_planeta()

func _frente_sistema(alfa: float) -> void:
	_frente.modulate.a = alfa
	_portal()
	for i in planetas.size():
		var c := _centro(i); var sel := i == cursor - 1; var r := _raio(i)
		_txt_centro(_fs, c.x, c.y + float(planetas[i]["raio"]) + 16, planetas[i]["nome"], OURO if sel else Color8(136, 116, 172))
		if sel: _cantos(c, r + 6.0)
	var nome := "ALEATÓRIO"; var frase := "UM PALCO QUALQUER, EM QUALQUER MUNDO"
	if cursor > 0:
		var p: Dictionary = planetas[cursor - 1]; var n: int = p["lugares"].size()
		nome = p["nome"]; frase = "%s  ·  %d %s" % [p["frase"], n, "PALCO" if n == 1 else "PALCOS"]
	_txt_centro(_f8, W / 2, 230, nome, OURO if cursor > 0 else LILAS)
	_txt_centro(_fs, W / 2, 243, frase, CREME)
	if fmod(t, 0.8) < 0.55:
		var lw := int(_f8.get_string_size(nome, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
		_seta(W / 2 - lw / 2 - 14, 226, -1); _seta(W / 2 + lw / 2 + 12, 226, 1)

func _seta(x: int, y: int, d: int) -> void:
	for k in 4: _r(_frente, x + (k if d < 0 else -k), y - k, 1, k * 2 + 1, OURO)

func _cantos(c: Vector2, r: float) -> void:
	r += 1.0 if fmod(t, 0.7) < 0.35 else 0.0
	for sx in [-1, 1]:
		for sy in [-1, 1]:
			var p := c + Vector2(sx, sy) * r
			_r(_frente, p.x if sx < 0 else p.x - 6, p.y, 7, 1, OURO); _r(_frente, p.x, p.y if sy < 0 else p.y - 6, 1, 7, OURO)

## redemoinho do ALEATÓRIO
func _portal() -> void:
	var c := PORTAL if cursor == 0 or zoom <= 0.0 else PORTAL + (_centro(cursor - 1) - Vector2(planetas[cursor - 1]["mapa"][0], planetas[cursor - 1]["mapa"][1]))
	var sel := cursor == 0
	var cores := [Color8(236, 214, 255), Color8(180, 120, 248), Color8(116, 66, 200), Color8(66, 36, 128)]
	for b in 4:
		for k in 22:
			var u := k / 21.0; var a := b * TAU / 4.0 + u * 4.2 - t * 1.5
			var p := c + Vector2(cos(a), sin(a) * 0.86) * (4.0 + u * 13.0)
			_r(_frente, int(p.x), int(p.y), 2 if u < 0.7 else 1, 2 if u < 0.7 else 1, cores[mini(3, int(u * 4.0))])
	_txt_centro(_f8, c.x, c.y + 4, "?", OURO if sel else CREME)
	_txt_centro(_fs, c.x, c.y + 32, "ALEATÓRIO", OURO if sel else Color8(136, 116, 172))
	if sel: _cantos(c, 21.0)

func _frente_planeta() -> void:
	_frente.modulate.a = clampf((zoom - 0.55) / 0.3, 0.0, 1.0)
	var i := cursor - 1
	if i < 0: return
	var p: Dictionary = planetas[i]; var jan := _janela()
	var marcado := _na_tela(i, _lugar())
	# linha do pino até a janela, por baixo dos pinos
	if zoom >= 1.0:
		var ini := Vector2(marcado.x + 5, marcado.y - 9); var fim := Vector2(JANELA.position.x - 4, JANELA.position.y + 12)
		var dobra := Vector2(fim.x - absf(fim.y - ini.y), ini.y)
		if dobra.x < ini.x: dobra.x = ini.x
		for par in [[ini, dobra], [dobra, fim]]:
			var n := int(maxf(absf(par[1].x - par[0].x), absf(par[1].y - par[0].y)))
			for k in n + 1:
				var pt: Vector2 = par[0].lerp(par[1], float(k) / maxi(1, n)).round()
				_r(_frente, pt.x, pt.y + 1, 1, 1, TINTA); _r(_frente, pt.x, pt.y, 1, 1, OURO if posmod(int(pt.x) - int(t * 14.0), 12) < 3 else OURO_ESC)
	for l in p["lugares"]:
		if l["id"] == _lugar()["id"]: continue
		var q := _na_tela(i, l)
		if q.z > 0.12 or l["altura"] > 1.0 and q.z > -0.4: _pino(q, false, l)
	_pino(marcado, true, _lugar())
	_txt_centro(_f8, GLOBO.x, 228, p["nome"], OURO)
	_txt_centro(_fs, GLOBO.x, 240, p["frase"], LILAS)
	if jan.size.y <= 0.0: return
	if _t_troca < 0.22 + T_ZOOM:   # a imagem "sintoniza" ao trocar de palco
		var a := clampf(1.0 - _t_troca / 0.22, 0.0, 1.0) if zoom >= 1.0 else 1.0 - zoom
		_r(_frente, jan.position.x, jan.position.y, jan.size.x, jan.size.y, Color(TINTA, a))
	_moldura(jan)
	if zoom < 1.0: return
	var cx := JANELA.get_center().x; var nome: String = _lugar()["nome"]
	_txt_centro(_f8, cx, 210, nome, OURO)
	var n: int = p["lugares"].size()
	for k in n:
		var x := int(cx) - n * 5 + k * 10 + 2
		_r(_frente, x - 1, 217, 6, 6, TINTA); _r(_frente, x, 218, 4, 4, OURO if k == local[i] else Color8(90, 70, 120))

func _moldura(b: Rect2) -> void:
	for m in [[3, TINTA], [2, OURO_ESC], [1, OURO]]:
		var e := b.grow(m[0])
		_r(_frente, e.position.x, e.position.y, e.size.x, 1, m[1]); _r(_frente, e.position.x, e.end.y - 1, e.size.x, 1, m[1])
		_r(_frente, e.position.x, e.position.y, 1, e.size.y, m[1]); _r(_frente, e.end.x - 1, e.position.y, 1, e.size.y, m[1])

## pino de cristal espetado no lugar do palco; em órbita, uma navezinha
func _pino(q: Vector3, sel: bool, lugar: Dictionary) -> void:
	var x := q.x; var y := q.y
	if lugar["altura"] > 1.0:
		for l in [[-9, 0, 19, 2], [-6, -2, 12, 6], [-2, -5, 5, 4]]: _r(_frente, x + l[0] - 1, y + l[1] - 1, l[2] + 2, l[3] + 2, TINTA)
		_r(_frente, x - 9, y, 19, 2, Color8(74, 84, 120)); _r(_frente, x - 6, y - 2, 12, 2, Color8(140, 152, 186)); _r(_frente, x - 6, y + 2, 12, 2, Color8(46, 50, 84))
		_r(_frente, x - 2, y - 5, 5, 3, Color8(176, 188, 214)); _r(_frente, x - 9, y, 2, 1, Color8(110, 236, 255)); _r(_frente, x + 1, y + 1, 5, 1, Color8(110, 236, 255))
		y -= 5
	if sel:   # onda na superfície
		var k := fmod(t, 1.1) / 1.1
		for a in 20:
			var v := Vector2(cos(a * TAU / 20.0), sin(a * TAU / 20.0) * 0.55) * (2.0 + k * 9.0)
			_r(_frente, roundf(x + v.x), roundf(y + v.y), 1, 1, Color(CREME, 1.0 - k))
	var topo := y - (10 if sel else 6) - (1 if sel and fmod(t, 0.9) < 0.45 else 0)
	_r(_frente, x - 1, topo, 3, y - topo + 1, TINTA); _r(_frente, x, topo, 1, y - topo, CREME if sel else LILAS)
	var m := 4 if sel else 2
	for k in range(-m - 1, m + 2): _r(_frente, x - (m + 1 - absi(k)), topo + k, (m + 1 - absi(k)) * 2 + 1, 1, TINTA)
	var claro := OURO if sel else Color8(176, 132, 240); var escuro := OURO_ESC if sel else Color8(98, 62, 170)
	for k in range(-m, m + 1):
		var w := m - absi(k)
		_r(_frente, x - w, topo + k, w * 2 + 1, 1, escuro); _r(_frente, x - w, topo + k, w + 1, 1, claro)
	_r(_frente, x - 1, topo - 1, 1, 1, Color.WHITE)
