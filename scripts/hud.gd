extends Control
## HUD da luta em PIXEL ART (tela base 480x270, coordenadas inteiras).
## Molduras de bronze com runas (assets/ui), retratinhos pixel 24x24 (assets/retratos), barra de vida com faixa de
## dano atrasada, relógio de 99 num brasão octogonal, gemas de round e avisos centrais com letras-arte que caem.
##
## API usada pelo main.gd:
##   configurar(d1, d2)              dados de Personagens.dados ("nome", "titulo", "cor", "cor_escura", "sprites")
##   definir_vida(lado, v)           v de 0 a 1
##   reiniciar_vida()
##   mostrar(texto, legenda := "")   "ROUND 1", "LUTEM!", "NOCAUTE!", "TEMPO!", "PERFEITO!", "YSOLDE VENCE"; "" apaga
##   definir_tempo(segundos)
##   definir_rounds(lado, vencidos)
##   definir_guarda(lado, v)         v de 0 a 1 (barra fina sob o nome; pisca quando está quase quebrando)
##   aviso_lado(lado, texto)          aviso pequeno do lado do lutador ("GUARDA QUEBRADA", "AGARRÃO"...)
##   definir_marcas(lado, marcas)     indicadores do especial: [{"tipo": "frascos", "n": 2, "max": 3}, ...]
## Compatibilidade com o main.gd antigo: propriedades tempo, vitorias, rounds_pra_vencer e aviso.text.
## Funções estáticas de texto (usadas também pela tela de título): fonte(), texto_px(), largura_arte(), desenhar_arte().

const W := 480
const H := 270
const TINTA := Color8(14, 6, 24)
const CREME := Color8(255, 240, 206)
const BRASA := Color8(255, 132, 52)
const BRASA_ESC := Color8(178, 52, 30)
const VAZIO := Color8(30, 8, 22)
const VAZIO_ESC := Color8(20, 4, 14)

# posições (lado 1; o lado 2 é o espelho em x)
const RET := Vector2i(2, 3)          # moldura do retrato (30x33)
const BARRA := Vector2i(25, 5)       # moldura da barra (188x20)
const JAN := Rect2i(31, 10, 172, 9)  # janela da vida
const RELOGIO := Vector2i(212, 0)    # moldura do relógio (56x40), janela 38x24 em +9,+9

const CHARS := "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!?.,-:ÁÂÃÉÊÍÓÔÕÚÇ"
const CEL := Vector2i(50, 41)
const CEL_COLS := 16
const ESPACO := 10

static var _atlas := {}
static var _fontes := {}

var tex_barra: Texture2D = preload("res://assets/ui/moldura_barra.png")
var tex_retrato: Texture2D = preload("res://assets/ui/moldura_retrato.png")
var tex_relogio: Texture2D = preload("res://assets/ui/moldura_relogio.png")
var tex_num: Texture2D = preload("res://assets/ui/fonte_relogio.png")
var tex_num_vermelho: Texture2D = preload("res://assets/ui/fonte_relogio_sangue.png")
var f8: Font

var nomes := ["", ""]
var cores := [Color.WHITE, Color.WHITE]
var cores_esc := [Color.BLACK, Color.BLACK]
var retratos: Array = [null, null]
var vida := [1.0, 1.0]       # mostrada
var rastro := [1.0, 1.0]     # faixa de dano (desce devagar)
var alvo := [1.0, 1.0]
var espera := [0.0, 0.0]     # tempo até a faixa de dano começar a descer
var flash := [0.0, 0.0]      # brilho branco na ponta da barra ao levar dano
var vitorias := [0, 0]
var rounds_pra_vencer := 2
var tempo := 99
var t := 0.0
var aviso: Label             # guarda o texto atual (o main.gd antigo lê aviso.text); não é desenhado
var legenda := ""
var mostrado := ""            # texto desenhado no aviso central
var t_aviso := 0.0
var estilo_aviso := "ouro"
var _faixa: Texture2D
var _num_ext := []           # [esq, dir] de cada dígito no atlas do relógio
# Retratos, gemas de round e nomes quase nunca mudam: ficam numa camada filha que só é redesenhada quando algo
# dela muda (antes eram refeitos todo quadro: cada nome são 10 draw_string por causa do contorno).
var _fixo: Node2D
var _chave_fixo := []
var _alvo: CanvasItem = self # onde _r() desenha
var _larg_nome := [0, 0]
var guarda := [1.0, 1.0]
var _aviso_lado := [["", -9.0], ["", -9.0]]
var _sequencia := [[0, "", -9.0], [0, "", -9.0]]   # [golpes, dano, quando]
var marcas := [[], []]
var treino := ""             # modo treino: texto do painel de números (vazio = desligado)

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	f8 = fonte("res://assets/fontes/press-start-2p-400.woff2")
	aviso = Label.new(); aviso.visible = false; add_child(aviso)
	_fixo = Node2D.new(); _fixo.name = "Fixo"; add_child(_fixo)
	_fixo.draw.connect(_desenhar_fixo)
	_faixa = _criar_faixa()
	_num_ext = _extensoes(tex_num.get_image(), Vector2i(22, 24), 10, 10)
	for a in OS.get_cmdline_user_args():   # teste de desempenho: -- --medir=arquivo.json
		if a.begins_with("--medir="): _medir = a.split("=")[1]
	if _medir != "": RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

# ---------------------------------------------------------------- API
func configurar(d1: Dictionary, d2: Dictionary) -> void:
	var ds := [d1, d2]
	for i in 2:
		var d: Dictionary = ds[i]
		nomes[i] = String(d.get("nome", "???"))
		cores[i] = d.get("cor", Color.WHITE)
		cores_esc[i] = d.get("cor_escura", Color.BLACK)
		retratos[i] = carregar_retrato(nomes[i], 24)
		_larg_nome[i] = 0   # recalculada no próximo desenho
	_chave_fixo = []   # força o redesenho da camada fixa

func definir_vida(lado: int, v: float) -> void:
	v = clampf(v, 0.0, 1.0)
	if v < alvo[lado] - 0.0001:
		espera[lado] = 0.55; flash[lado] = 0.12
	alvo[lado] = v

func reiniciar_vida() -> void:
	vida = [1.0, 1.0]; rastro = [1.0, 1.0]; alvo = [1.0, 1.0]; espera = [0.0, 0.0]

func definir_guarda(lado: int, v: float) -> void:
	guarda[lado] = clampf(v, 0.0, 1.0)

func aviso_lado(lado: int, texto: String) -> void:
	var p := texto.split(" GOLPES  ")
	if p.size() == 2 and p[0].is_valid_int():   # sequência: número grande do lado de quem bate
		_sequencia[lado] = [int(p[0]), p[1], t]
		return
	_aviso_lado[lado] = [texto, t]

func definir_treino(texto: String) -> void:
	treino = texto

func definir_marcas(lado: int, m: Array) -> void:
	marcas[lado] = m

func definir_tempo(segundos: int) -> void:
	tempo = clampi(segundos, 0, 99)

func definir_rounds(lado: int, vencidos: int) -> void:
	vitorias[lado] = vencidos

func mostrar(texto: String, leg := "") -> void:
	aviso.text = texto                # o texto original fica guardado (o main.gd antigo compara aviso.text)
	texto = texto.to_upper()
	if texto == "LUTE!": texto = "LUTEM!"
	if texto == "VITÓRIA": texto = "VITÓRIA!"
	mostrado = texto; legenda = leg; t_aviso = 0.0
	var u := texto
	if u.begins_with("NOCAUTE") or u == "K.O." or u.begins_with("LUTE"): estilo_aviso = "sangue"
	elif u.begins_with("PERFEITO") or u.begins_with("EMPATE"): estilo_aviso = "runa"
	else: estilo_aviso = "ouro"

## retrato pixel do personagem (assets/retratos/<id>_<n>.png); se ainda não existir, um recorte da cabeça
## do sprite parado (o substituto), ou null
static func carregar_retrato(nome: String, n: int) -> Texture2D:
	var p := "res://assets/retratos/%s_%d.png" % [nome.to_lower(), n]
	if ResourceLoader.exists(p): return load(p)
	return retrato_substituto(nome, n)

static var _ret_sub := {}

## recorta cabeça e ombros do primeiro quadro do "idle" (com o tom do substituto, se for o caso)
static func retrato_substituto(nome: String, n: int) -> Texture2D:
	var k := "%s_%d" % [nome, n]
	if _ret_sub.has(k): return _ret_sub[k]
	_ret_sub[k] = null
	if not Personagens.DADOS.has(nome): return null
	var fo := Personagens.folha(nome)
	var folha := Sprites.carregar(fo["caminho"])
	var a: Dictionary = folha["anims"].get("idle", {})
	if a.is_empty(): return null
	var q: Dictionary = a["quadros"][0]
	var at: AtlasTexture = q["tex"]
	if at.atlas == null: return null
	var img_atlas := at.atlas.get_image()
	if img_atlas == null: return null
	if img_atlas.is_compressed(): img_atlas.decompress()
	var reg := Rect2i(at.region)
	var quadro := img_atlas.get_region(reg)
	var ppm: float = folha["ppm"]
	var cab: Vector2 = q["ossos"].get("head", Vector2(0.05, 1.6))
	var org: Vector2 = Vector2(q["origem"])
	var lado := int(ppm * 0.66)
	if n >= 48:   # retratos grandes: ampliação inteira (pixels iguais)
		lado = n / maxi(1, roundi(n / (ppm * 0.72)))
	var cx := int(org.x + cab.x * ppm + ppm * 0.04)
	var topo := int(org.y - cab.y * ppm - ppm * 0.2)
	var rec := Image.create(lado, lado, false, Image.FORMAT_RGBA8)
	rec.blit_rect(quadro, Rect2i(cx - lado / 2, topo, lado, lado), Vector2i.ZERO)
	rec.resize(n, n, Image.INTERPOLATE_NEAREST)
	var tom: Color = fo["tom"]
	if tom != Color.WHITE:
		for y in n:
			for x in n:
				var c := rec.get_pixel(x, y)
				if c.a > 0.5: rec.set_pixel(x, y, Color(c.r * tom.r, c.g * tom.g, c.b * tom.b, 1.0))
	var tex := ImageTexture.create_from_image(rec)
	_ret_sub[k] = tex
	return tex

func _process(dt: float) -> void:
	t += dt; t_aviso += dt
	for i in 2:
		# a vida mostrada vai ao alvo em poucos quadros; a faixa de dano espera e desce devagar
		vida[i] = move_toward(vida[i], alvo[i], dt * 2.5)
		if alvo[i] > vida[i]: vida[i] = alvo[i]
		espera[i] = maxf(0.0, espera[i] - dt)
		flash[i] = maxf(0.0, flash[i] - dt)
		if rastro[i] < vida[i]: rastro[i] = vida[i]
		elif espera[i] <= 0.0: rastro[i] = move_toward(rastro[i], vida[i], dt * 0.32)
	queue_redraw()
	# camada fixa: só quando muda round ganho, derrota (retrato apagado) ou a fase do brilho das gemas acesas
	var fase := int(t * 2.0) % 4 if (vitorias[0] > 0 or vitorias[1] > 0) else -1
	var chave := [vitorias[0], vitorias[1], rounds_pra_vencer, vida[0] <= 0.0 and alvo[0] <= 0.0,
		vida[1] <= 0.0 and alvo[1] <= 0.0, fase]
	if chave != _chave_fixo:
		_chave_fixo = chave
		_fixo.queue_redraw()
	if _medir != "": _medir_quadro()

# ---------------------------------------------------------------- desenho
func _draw() -> void:
	_alvo = self
	for lado in 2:
		if lado == 1: draw_set_transform(Vector2(W, 0), 0.0, Vector2(-1, 1))
		_barra(lado)
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_relogio()
	for lado in 2: _guarda_e_marcas(lado)
	if treino != "": _painel_treino()
	_aviso()

## camada fixa (filha, desenhada por cima das barras, como antes; nada dela se sobrepõe ao relógio ou ao aviso)
func _desenhar_fixo() -> void:
	_alvo = _fixo
	for lado in 2:
		if lado == 1: _fixo.draw_set_transform(Vector2(W, 0), 0.0, Vector2(-1, 1))
		_retrato(lado)
		_gemas(lado)
		_fixo.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		_nome(lado)
	_alvo = self

func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	if w > 0 and h > 0: _alvo.draw_rect(Rect2(x, y, w, h), c)

func _barra(lado: int) -> void:
	draw_texture(tex_barra, Vector2(BARRA))
	var c: Color = cores[lado]
	var claro := c.lightened(0.42); var brilho := c.lightened(0.72)
	var esc: Color = cores_esc[lado].lerp(c, 0.35); var mais_esc: Color = cores_esc[lado]
	if vida[lado] < 0.25 and vida[lado] > 0.0 and int(t * 6.0) % 2 == 0:
		# vida crítica: a barra pisca clara (contrasta com a faixa de dano laranja)
		esc = c; c = claro; claro = brilho; brilho = Color.WHITE
	var x0 := JAN.position.x; var y0 := JAN.position.y; var L := JAN.size.x
	var wv := int(round(L * vida[lado]))
	var wr := int(round(L * rastro[lado]))
	# vazio
	_r(x0, y0, L, 2, VAZIO_ESC); _r(x0, y0 + 2, L, 7, VAZIO)
	# faixa de dano
	if wr > wv:
		_r(x0 + wv, y0, wr - wv, 3, Color8(255, 214, 150))
		_r(x0 + wv, y0 + 3, wr - wv, 4, BRASA)
		_r(x0 + wv, y0 + 7, wr - wv, 2, BRASA_ESC)
	# vida (faixas de cor de cima para baixo)
	if wv > 0:
		_r(x0, y0, wv, 1, brilho)
		_r(x0, y0 + 1, wv, 2, claro)
		_r(x0, y0 + 3, wv, 3, c)
		_r(x0, y0 + 6, wv, 2, esc)
		_r(x0, y0 + 8, wv, 1, mais_esc)
		# veios de energia correndo (pixels claros que andam pela barra)
		var k := 0
		while k < wv - 3:
			var x := x0 + (k + int(t * 24.0)) % maxi(1, wv - 2)
			_r(x, y0 + 4, 2, 1, claro)
			_r(x + 1, y0 + 2, 1, 1, brilho)
			k += 23
		# ponta acesa
		_r(x0 + wv - 1, y0, 1, 9, brilho if flash[lado] <= 0.0 else Color.WHITE)
		if flash[lado] > 0.0: _r(x0 + wv - 4, y0, 3, 9, Color.WHITE)
	# marcas de 25% por cima (gravadas)
	for q in [1, 2, 3]:
		var xm := x0 + int(round(L * q / 4.0))
		_r(xm, y0 + 7, 1, 2, TINTA)

func _retrato(lado: int) -> void:
	var p := RET + Vector2i(3, 3)
	var c: Color = cores[lado]; var esc: Color = cores_esc[lado]
	# fundo do retrato: céu da cor do lutador em faixas
	_r(p.x, p.y, 24, 24, esc.darkened(0.45))
	_r(p.x, p.y + 12, 24, 6, esc.darkened(0.2))
	_r(p.x, p.y + 18, 24, 6, esc.lerp(c, 0.25))
	var tx: Texture2D = retratos[lado]
	if tx: _alvo.draw_texture(tx, Vector2(p))
	else: _alvo.draw_string(f8, Vector2(p.x + 8, p.y + 16), nomes[lado].substr(0, 1), HORIZONTAL_ALIGNMENT_LEFT, -1, 8, CREME)
	if vida[lado] <= 0.0 and alvo[lado] <= 0.0:
		# derrotado: retrato apagado com risco
		for yy in range(0, 24, 2): _r(p.x, p.y + yy, 24, 1, Color(0.05, 0.02, 0.08, 0.55))
	_alvo.draw_texture(tex_retrato, Vector2(RET))

func _gemas(lado: int) -> void:
	for i in rounds_pra_vencer:
		var cx := 196 - i * 12
		var cy := 31
		var acesa: bool = vitorias[lado] > i
		var c: Color = cores[lado]
		# losango 9x9 com engaste
		for dy in range(-4, 5):
			var m := 4 - absi(dy)
			_r(cx - m - 1, cy + dy, 2 * m + 3, 1, TINTA)
		for dy in range(-3, 4):
			var m := 3 - absi(dy)
			_r(cx - m, cy + dy, 2 * m + 1, 1, Color8(146, 88, 42))
		for dy in range(-2, 3):
			var m := 2 - absi(dy)
			var cor := (c if dy >= 0 else c.lightened(0.4)) if acesa else (Color8(34, 18, 40) if dy >= 0 else Color8(56, 34, 62))
			_r(cx - m, cy + dy, 2 * m + 1, 1, cor)
		if acesa:
			_r(cx - 1, cy - 1, 1, 1, Color.WHITE)
			if int(t * 2.0 + i) % 4 == 0: _r(cx, cy - 4, 1, 9, c.lightened(0.6)); _r(cx - 4, cy, 9, 1, c.lightened(0.6))

func _nome(lado: int) -> void:
	var nome: String = nomes[lado]
	if _larg_nome[lado] == 0 and nome != "": _larg_nome[lado] = int(f8.get_string_size(nome, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
	var largura: int = _larg_nome[lado]
	var x := 34 if lado == 0 else W - 34 - largura
	# faixa de nome: fita escura com fio na cor do lutador e ponta cortada em degraus (lado de dentro)
	if largura > 0:
		var c: Color = cores[lado]
		var x0 := x - 4; var w := largura + 8
		var fundo := Color(0.06, 0.03, 0.1, 0.82)
		_r(x0, 26, w, 11, fundo)
		_r(x0, 25, w, 1, c.darkened(0.15)); _r(x0, 37, w, 1, TINTA)
		for d in 4:
			var xp := x0 + w + d if lado == 0 else x0 - 1 - d
			_r(xp, 26 + d * 2, 1, 11 - d * 2 - (1 if d > 0 else 0), fundo)
			_r(xp, 25 + d * 2, 1, 1, c.darkened(0.15))
		_r(x0 if lado == 0 else x0 + w - 1, 26, 1, 11, c.darkened(0.45))
	texto_px(_alvo, f8, Vector2(x, 34), nome, 8, CREME, TINTA)

## barra de guarda (fina, sob a faixa do nome), indicadores do especial e aviso pequeno do lado
func _guarda_e_marcas(lado: int) -> void:
	var L := 64
	var x := 30 if lado == 0 else W - 30 - L
	var y := 39
	var g: float = guarda[lado]
	var cor := Color8(150, 200, 255)
	if g < 0.3: cor = Color8(255, 120, 90) if int(t * 8.0) % 2 == 0 else Color8(255, 220, 160)
	_r(x - 1, y - 1, L + 2, 4, TINTA)
	_r(x, y, L, 2, Color8(30, 22, 48))
	var w := int(round(L * g))
	if lado == 0: _r(x, y, w, 2, cor)
	else: _r(x + L - w, y, w, 2, cor)
	# indicadores do especial (frascos, bônus, bloqueio de especial)
	var mx := x if lado == 0 else x + L
	for m in marcas[lado]:
		match m.get("tipo", ""):
			"frascos":
				for i in int(m.get("max", 3)):
					var cheio: bool = i < int(m.get("n", 0))
					var fx := mx + (i * 9 if lado == 0 else -9 - i * 9)
					_frasco(fx, y + 5, cheio, FRASCO_CORES[i % 3] if int(m.get("n", 0)) < 3 or int(t * 6.0) % 2 == 0 else Color.WHITE)
				mx += (int(m.get("max", 3)) * 9 + 3) * (1 if lado == 0 else -1)
			"selo":
				var txt: String = m.get("texto", "")
				var lw := int(f8.get_string_size(txt, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
				var cx := mx if lado == 0 else mx - lw - 6
				var c: Color = m.get("cor", cores[lado])
				if m.get("pisca", false) and int(t * 6.0) % 2 == 1: c = c.lightened(0.5)
				_r(cx, y + 5, lw + 6, 11, Color(0.06, 0.03, 0.1, 0.85))
				_r(cx, y + 5, lw + 6, 1, c)
				texto_px(self, f8, Vector2(cx + 3, y + 14), txt, 8, c.lightened(0.3), TINTA, false)
				mx += (lw + 9) * (1 if lado == 0 else -1)
	var av: Array = _aviso_lado[lado]
	var idade: float = t - float(av[1])
	if av[0] != "" and idade < 1.3:
		var tw := int(f8.get_string_size(av[0], HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
		var ax := 30 if lado == 0 else W - 30 - tw
		var ay := 66 - int(minf(idade, 0.15) / 0.15 * 6.0)
		var c2 := Color8(255, 214, 120) if int(t * 10.0) % 2 == 0 or idade > 0.4 else Color.WHITE
		texto_px(self, f8, Vector2(ax, ay), av[0], 8, c2, TINTA, true)
	# contador da sequência: número grande que salta a cada golpe
	var sq: Array = _sequencia[lado]
	var id_s: float = t - float(sq[2])
	if int(sq[0]) >= 2 and id_s < 1.4:
		var n := str(sq[0])
		var salto := int(maxf(0.0, 1.0 - id_s / 0.12) * 5.0)
		var cn := Color.WHITE if id_s < 0.06 else (Color8(255, 120, 70) if int(sq[0]) >= 5 else Color8(255, 206, 96))
		var ln := int(f8.get_string_size(n, HORIZONTAL_ALIGNMENT_LEFT, -1, 24).x)
		var lg := maxi(int(f8.get_string_size("GOLPES", HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x), int(f8.get_string_size("DANO " + str(sq[1]), HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x))
		var sx := 14 if lado == 0 else W - 14 - ln - 4 - lg
		texto_px(self, f8, Vector2(sx, 98 - salto), n, 24, cn, TINTA, true)
		texto_px(self, f8, Vector2(sx + ln + 4, 87), "GOLPES", 8, CREME, TINTA, true)
		texto_px(self, f8, Vector2(sx + ln + 4, 98), "DANO " + str(sq[1]), 8, cn, TINTA, true)

## (18/12, correção) cada frasco da Calyx com a cor do seu estouro no Catalisador: laranja, verde, roxo (piscam cheios)
const FRASCO_CORES := [Color8(255, 150, 40), Color8(110, 220, 80), Color8(170, 120, 255)]
## frasco 7x9 (Calyx): vidro escuro vazio ou cheio da cor dela
func _frasco(x: int, y: int, cheio: bool, c: Color) -> void:
	_r(x + 2, y, 3, 2, TINTA); _r(x + 3, y, 1, 1, Color8(196, 150, 90))
	_r(x, y + 2, 7, 7, TINTA)
	_r(x + 1, y + 3, 5, 5, Color8(40, 30, 56))
	if cheio:
		_r(x + 1, y + 4, 5, 4, c); _r(x + 1, y + 4, 2, 1, c.lightened(0.6))
	_r(x + 4, y + 3, 1, 2, Color(1, 1, 1, 0.5))

## modo treino: painel com os números do último golpe (preparação, ativo, recuperação, vantagem)
var _fs: Font
func _painel_treino() -> void:
	if not _fs: _fs = fonte("res://assets/fontes/silkscreen-400.woff2")
	var linhas := treino.split("\n")
	var y := H - 4 - linhas.size() * 11 + 9
	var w := 0
	for l in linhas: w = maxi(w, int(_fs.get_string_size(l, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x))
	_r(6, y - 9, w + 10, linhas.size() * 11 + 5, Color(0.04, 0.02, 0.08, 0.8))
	_r(6, y - 9, w + 10, 1, Color8(242, 196, 92))
	for i in linhas.size():
		texto_px(self, _fs, Vector2(11, y + i * 11), linhas[i], 8, CREME if i > 0 else Color8(242, 196, 92), TINTA, false)

func _relogio() -> void:
	draw_texture(tex_relogio, Vector2(RELOGIO))
	var s := "%02d" % clampi(tempo, 0, 99)
	var tex := tex_num
	if tempo <= 10 and int(t * 4.0) % 2 == 0: tex = tex_num_vermelho
	var larg := 0
	for ch in s:
		var e: Array = _num_ext[int(ch)]
		larg += e[1] - e[0] + 1 - 1
	larg += 1
	var x := RELOGIO.x + 28 - larg / 2
	for ch in s:
		var d := int(ch)
		var e: Array = _num_ext[d]
		var w: int = e[1] - e[0] + 1
		draw_texture_rect_region(tex, Rect2(x, RELOGIO.y + 9, w, 24), Rect2(d * 22 + e[0], 0, w, 24))
		x += w - 1

# ---------------------------------------------------------------- aviso central
func _criar_faixa() -> Texture2D:
	# faixa escura de 480x46 com borda dourada e bordas pontilhadas (alfa só 0/1)
	var img := Image.create(W, 46, false, Image.FORMAT_RGBA8)
	var esc := Color8(22, 8, 36); var ouro := Color8(214, 140, 44); var ouro2 := Color8(120, 58, 26)
	for y in 46:
		for x in W:
			var c := Color(0, 0, 0, 0)
			if y >= 6 and y <= 39: c = esc
			elif y == 5 or y == 40: c = ouro
			elif y == 4 or y == 41: c = ouro2
			elif y == 3 or y == 42: c = esc
			elif (y == 2 or y == 43) and (x + y) % 2 == 0: c = esc
			elif (y == 0 or y == 45) and x % 4 == 0: c = esc
			if (y == 7 or y == 38) and x % 12 < 2: c = Color8(80, 36, 160)
			img.set_pixel(x, y, c)
	return ImageTexture.create_from_image(img)

func _aviso() -> void:
	var txt := mostrado
	if txt == "": return
	var ta := t_aviso
	# faixa abre do centro para os lados
	var meia := mini(W / 2, int(ta * 1400.0))
	var fy := 98
	draw_texture_rect_region(_faixa, Rect2(W / 2 - meia, fy, meia * 2, 46), Rect2(W / 2 - meia, 0, meia * 2, 46))
	# letras caem uma a uma com quique e clarão branco ao pousar
	var larg := largura_arte(txt, estilo_aviso)
	var x0 := W / 2 - larg / 2
	var desl := PackedInt32Array(); var branco := []
	var n := txt.length()
	for i in n:
		var lt := ta - 0.08 - i * 0.035
		var dy := 0
		var b := false
		if lt < 0.0: dy = -999
		elif lt < 0.16:
			var p := lt / 0.16
			dy = int(round(-48.0 * (1.0 - p * p)))
		elif lt < 0.28:
			dy = int(round(-4.0 * sin(PI * (lt - 0.16) / 0.12)))
			b = lt < 0.21
		desl.append(dy); branco.append(b)
	var tremor := 0
	if estilo_aviso == "sangue" and txt.begins_with("NOCAUTE") and ta < 0.7: tremor = (int(ta * 30.0) % 3) - 1
	desenhar_arte(self, x0 + tremor, fy + 2, txt, estilo_aviso, desl, branco)
	if legenda != "" and ta > 0.35:
		var lw := int(f8.get_string_size(legenda.to_upper(), HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)
		# plaquinha escura pendurada embaixo da faixa
		var px := W / 2 - lw / 2 - 8
		_r(px, fy + 44, lw + 16, 15, TINTA)
		_r(px + 1, fy + 44, lw + 14, 14, Color8(22, 8, 36))
		_r(px + 1, fy + 57, lw + 14, 1, Color8(120, 58, 26))
		texto_px(self, f8, Vector2(W / 2 - lw / 2, fy + 55), legenda.to_upper(), 8, CREME, TINTA, false)

# ---------------------------------------------------------------- texto (estático; também usado pelo título)
## fonte pixel sem suavização (Press Start 2P, Silkscreen)
static func fonte(caminho: String) -> Font:
	if _fontes.has(caminho): return _fontes[caminho]
	var f: FontFile = load(caminho)
	f.antialiasing = TextServer.FONT_ANTIALIASING_NONE
	f.hinting = TextServer.HINTING_NONE
	f.subpixel_positioning = TextServer.SUBPIXEL_POSITIONING_DISABLED
	f.generate_mipmaps = false
	f.force_autohinter = false
	_fontes[caminho] = f
	return f

## texto com contorno de 1 px (8 vizinhos) em posição inteira; pos = linha de base à esquerda
static func texto_px(ci: CanvasItem, f: Font, pos: Vector2, txt: String, tam: int, cor: Color, contorno := Color(0, 0, 0, 0), sombra := true) -> void:
	pos = pos.round()
	if contorno.a > 0.0:
		if sombra: ci.draw_string(f, pos + Vector2(1, 2), txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, contorno)
		for o in [Vector2(-1, 0), Vector2(1, 0), Vector2(0, -1), Vector2(0, 1), Vector2(-1, -1), Vector2(1, -1), Vector2(-1, 1), Vector2(1, 1)]:
			ci.draw_string(f, pos + o, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, contorno)
	ci.draw_string(f, pos, txt, HORIZONTAL_ALIGNMENT_LEFT, -1, tam, cor)

## Na Press Start 2P a maiúscula com acento vem encolhida (o Í parece um i): aqui vai a letra inteira sem acento e o
## acento desenhado por cima, em pixels. Só para textos em maiúsculas de 8 px; precisa de 3 px livres acima da linha.
const _ACENTOS := {"Á": "A/", "É": "E/", "Í": "I/", "Ó": "O/", "Ú": "U/", "À": "A\\", "Â": "A^", "Ê": "E^", "Ô": "O^", "Ã": "A~", "Õ": "O~", "Ç": "C,"}
const _TRACOS := {"/": [[4, -9], [3, -8]], "\\": [[2, -9], [3, -8]], "^": [[3, -9], [2, -8], [4, -8]], "~": [[2, -9], [5, -9], [1, -8], [3, -8], [4, -8]],
	",": [[3, 1], [2, 2], [3, 2]]}
static func texto_nome(ci: CanvasItem, f: Font, pos: Vector2, txt: String, cor: Color, contorno: Color) -> void:
	var limpo := ""; var marcas := []
	pos = pos.round()
	for i in txt.length():
		var a: String = _ACENTOS.get(txt[i], "")
		limpo += a[0] if a != "" else txt[i]
		if a != "":
			for d in _TRACOS[a[1]]: marcas.append(pos + Vector2(i * 8 + d[0], d[1]))
	for m in marcas: ci.draw_rect(Rect2(m - Vector2(1, 1), Vector2(3, 3)), contorno)
	texto_px(ci, f, pos, limpo, 8, cor, contorno, true)
	for m in marcas: ci.draw_rect(Rect2(m, Vector2(1, 1)), cor)

static func _extensoes(img: Image, cel: Vector2i, cols: int, n: int) -> Array:
	var r := []
	for i in n:
		var cx := (i % cols) * cel.x; var cy := (i / cols) * cel.y
		var e0 := cel.x; var e1 := -1
		for x in cel.x:
			for y in cel.y:
				if img.get_pixel(cx + x, cy + y).a > 0.5:
					e0 = mini(e0, x); e1 = maxi(e1, x); break
		if e1 < 0:
			e0 = 0; e1 = 0
		r.append([e0, e1])
	return r

## atlas das letras-arte dos avisos: "ouro", "sangue" ou "runa"
static func atlas_arte(estilo: String) -> Dictionary:
	if _atlas.has(estilo): return _atlas[estilo]
	var tex: Texture2D = load("res://assets/ui/fonte_aviso_%s.png" % estilo)
	var d := {"tex": tex, "ext": _extensoes(tex.get_image(), CEL, CEL_COLS, CHARS.length())}
	_atlas[estilo] = d
	return d

static func largura_arte(txt: String, estilo := "ouro") -> int:
	var a := atlas_arte(estilo)
	var x := 0
	for ch in txt:
		var i := CHARS.find(ch)
		if i < 0:
			x += ESPACO; continue
		var e: Array = a["ext"][i]
		x += e[1] - e[0] + 1 - 2
	return x + 2

## desenha o texto em letras-arte; y = topo da célula (as maiúsculas vão de y+11 a y+30)
static func desenhar_arte(ci: CanvasItem, x: int, y: int, txt: String, estilo := "ouro", desl := PackedInt32Array(), branco := []) -> void:
	var a := atlas_arte(estilo)
	var tex: Texture2D = a["tex"]
	var k := 0
	for ch in txt:
		var i := CHARS.find(ch)
		if i < 0:
			x += ESPACO; k += 1; continue
		var e: Array = a["ext"][i]
		var w: int = e[1] - e[0] + 1
		var dy := desl[k] if k < desl.size() else 0
		if dy > -900:
			var src := Rect2((i % CEL_COLS) * CEL.x + e[0], (i / CEL_COLS) * CEL.y, w, CEL.y)
			var mod := Color(4, 4, 4) if (k < branco.size() and branco[k]) else Color.WHITE
			ci.draw_texture_rect_region(tex, Rect2(x, y + dy, w, CEL.y), src, mod)
		x += w - 2
		k += 1

# ---------------------------------------------------------------- medição de desempenho (só com -- --medir=)
var _medir := ""
var _amostras := []
var _us_ant := 0
func _medir_quadro() -> void:
	var agora := Time.get_ticks_usec()
	if _us_ant > 0 and t > 2.0:
		var vp := get_viewport().get_viewport_rid()
		_amostras.append([(agora - _us_ant) / 1000.0, Performance.get_monitor(Performance.TIME_PROCESS) * 1000.0,
			Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS) * 1000.0,
			Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME),
			Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME),
			Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
			RenderingServer.viewport_get_measured_render_time_cpu(vp) + RenderingServer.get_frame_setup_time_cpu(),
			Performance.get_monitor(Performance.OBJECT_COUNT), t])
	_us_ant = agora

func _exit_tree() -> void:
	if _medir != "" and not _amostras.is_empty(): _salvar_medidas()

func _salvar_medidas() -> void:
	var nomes := ["quadro_ms", "process_ms", "physics_ms", "draw_calls", "objetos", "nos", "render_cpu_ms", "objects"]
	var r := {"quadros": _amostras.size()}
	for k in nomes.size():
		var v := []
		for a in _amostras: v.append(a[k])
		v.sort()
		var soma := 0.0
		for x in v: soma += x
		r[nomes[k]] = {"media": soma / v.size(), "p99": v[int(v.size() * 0.99)], "max": v[-1], "ultimo": _amostras[-1][k]}
	var trechos := []   # nós em cena ao longo do tempo (10 trechos): mostra se algo vaza
	for i in 10:
		var a: Array = _amostras[mini(_amostras.size() - 1, int(_amostras.size() * (i + 0.5) / 10.0))]
		trechos.append(a[5])
	r["nos_ao_longo"] = trechos
	var piores := _amostras.duplicate()   # os 8 quadros mais lentos: [segundo da luta, ms]
	piores.sort_custom(func(a, b): return a[0] > b[0])
	r["piores"] = piores.slice(0, 8).map(func(a): return [snappedf(a[8], 0.01), snappedf(a[0], 0.01)])
	var f := FileAccess.open(_medir, FileAccess.WRITE)
	if f: f.store_string(JSON.stringify(r, "  "))
