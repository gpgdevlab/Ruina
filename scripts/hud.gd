extends Control
## Placar da luta (tela base 480x270, coordenadas inteiras; peças em cartaz.gd): barras de vida
## na cor do pôr do sol, com um fio de luz em volta, retrato na cor do lado (pôr do sol = 1, cristal = 2), relógio numa placa de tinta
## e avisos numa faixa que corta a tela, com as letras partidas pelo golpe.
##
## API usada pelo main.gd:
##   configurar(d1, d2, skins)       dados de Personagens.dados ("nome", "titulo", "cor", "cor_escura", "sprites") e o id da roupa de cada um
##   definir_vida(lado, v)           v de 0 a 1
##   reiniciar_vida()
##   mostrar(texto, legenda := "")   "ROUND 1", "LUTEM!", "NOCAUTE!", "TEMPO!", "PERFEITO!", "YSOLDE VENCE"; "" apaga
##   definir_tempo(segundos)
##   definir_rounds(lado, vencidos)
##   definir_guarda(lado, v)         v de 0 a 1 (barra fina sob o nome; pisca quando está quase quebrando)
##   aviso_lado(lado, texto)          aviso pequeno do lado do lutador ("GUARDA QUEBRADA", "AGARRÃO"...)
##   definir_marcas(lado, marcas)     indicadores do especial: [{"tipo": "frascos", "n": 2, "max": 3}, ...]
## Compatibilidade com o main.gd antigo: propriedades tempo, vitorias, rounds_pra_vencer e aviso.text.

const CZ := preload("res://scripts/cartaz.gd")
const W := 480
const H := 270
const VAZIO := Color8(58, 24, 58)      # barra gasta
# posições (lado 1; o lado 2 é o espelho em x)
const RET := Vector2i(3, 3)            # retrato 24x24 com borda de 2
const BARRA := Rect2i(33, 6, 172, 11)  # vida; a ponta de dentro é inclinada
const FIO := CZ.FIO
const INC := 5                         # inclinação da ponta

var nomes := ["", ""]
var cores := [Color.WHITE, Color.WHITE]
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
# Retratos, marcas de round e nomes quase nunca mudam: ficam numa camada filha, redesenhada só quando algo dela muda.
var _fixo: Node2D
var _chave_fixo := []
var _alvo: CanvasItem = self # onde _r() desenha
var guarda := [1.0, 1.0]
var _aviso_lado := [["", -9.0], ["", -9.0]]
var _sequencia := [[0, "", -9.0], [0, "", -9.0]]   # [golpes, dano, quando]
var marcas := [[], []]
var _apagada := [0.0, 0.0]   # Vigia Oco: quanto falta para a barra deste lado voltar a aparecer
var _sumiu := [[[], 0.0], [[], 0.0]]   # [letras apagadas do nome, quanto falta para voltarem]
var recarga := [[], []]   # Lutador.recargas() de cada lado
var treino := ""             # modo treino: texto do painel de números (vazio = desligado)

func _ready() -> void:
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	aviso = Label.new(); aviso.visible = false; add_child(aviso)
	_fixo = Node2D.new(); _fixo.name = "Fixo"; add_child(_fixo)
	_fixo.draw.connect(_desenhar_fixo)
	for a in OS.get_cmdline_user_args():   # teste de desempenho: -- --medir=arquivo.json
		if a.begins_with("--medir="): _medir = a.split("=")[1]
	if _medir != "": RenderingServer.viewport_set_measure_render_time(get_viewport().get_viewport_rid(), true)

# ---------------------------------------------------------------- API
func configurar(d1: Dictionary, d2: Dictionary, skins := ["normal", "normal"]) -> void:
	var ds := [d1, d2]
	for i in 2:
		var d: Dictionary = ds[i]
		nomes[i] = String(d.get("nome", "???"))
		cores[i] = d.get("skins", {}).get(skins[i], {}).get("cor", d.get("cor", Color.WHITE))
		retratos[i] = carregar_retrato(String(d.get("arquivo", nomes[i])), 24, skins[i]); _apagada[i] = 0.0
	_chave_fixo = []   # força o redesenho da camada fixa

## Arquivo dos Sem-Nome e Vigia Oco: letras do nome somem e voltam sozinhas
func esquecer(lado: int, quantas := 1, seg := 2.4) -> void:
	if nomes[lado].length() < 2 or (_sumiu[lado][1] > 0.0 and quantas == 1): return
	var l := range(nomes[lado].length()); l.shuffle()
	_sumiu[lado] = [l.slice(0, quantas), seg]; _chave_fixo = []

## Vigia Oco: por "seg" segundos a barra deste lado fica em branco (a vida continua valendo por baixo)
func apagar_vida(lado: int, seg: float) -> void:
	_apagada[lado] = maxf(_apagada[lado], seg)

func definir_vida(lado: int, v: float) -> void:
	v = clampf(v, 0.0, 1.0)
	if v < alvo[lado] - 0.0001:
		espera[lado] = 0.55; flash[lado] = 0.12
	alvo[lado] = v

func reiniciar_vida() -> void:
	vida = [1.0, 1.0]; rastro = [1.0, 1.0]; alvo = [1.0, 1.0]; espera = [0.0, 0.0]; _apagada = [0.0, 0.0]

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

## retrato pixel do personagem (assets/retratos/<id>_<n>.png; com skin, <id>_<skin>_<n>.png); se ainda não existir, um recorte da cabeça
## do sprite parado (o substituto), ou null
static func carregar_retrato(nome: String, n: int, skin := "normal") -> Texture2D:
	var ps := "res://assets/retratos/%s_%s_%d.png" % [nome.to_lower(), skin, n]
	if skin != "normal" and ResourceLoader.exists(ps): return load(ps)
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
		_apagada[i] = maxf(0.0, _apagada[i] - dt)
		if _sumiu[i][1] > 0.0:
			_sumiu[i][1] -= dt
			if _sumiu[i][1] <= 0.0: _sumiu[i][0] = []; _chave_fixo = []
		if rastro[i] < vida[i]: rastro[i] = vida[i]
		elif espera[i] <= 0.0: rastro[i] = move_toward(rastro[i], vida[i], dt * 0.32)
	queue_redraw()
	# camada fixa: só quando muda round ganho ou derrota (retrato apagado)
	var chave := [vitorias[0], vitorias[1], rounds_pra_vencer, vida[0] <= 0.0 and alvo[0] <= 0.0, vida[1] <= 0.0 and alvo[1] <= 0.0]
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

## camada fixa (filha, desenhada por cima das barras; nada dela se sobrepõe ao relógio ou ao aviso)
func _desenhar_fixo() -> void:
	_alvo = _fixo
	for lado in 2:
		if lado == 1: _fixo.draw_set_transform(Vector2(W, 0), 0.0, Vector2(-1, 1))
		_retrato(lado)
		_marcas_de_round(lado)
		_fixo.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		_nome(lado)
	_alvo = self

func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	if w > 0 and h > 0: _alvo.draw_rect(Rect2(x, y, w, h), c)

## pedaço da barra de x0 a x1 (em pixels de vida), com as pontas inclinadas
func _pedaco(x0: int, x1: int, y: int, h: int, c: Color) -> void:
	for k in h:
		var d := INC - int(round(float(INC) * (y + k) / BARRA.size.y))
		_r(BARRA.position.x + x0 + d, BARRA.position.y + y + k, x1 - x0, 1, c)

func _barra(lado: int) -> void:
	var L := BARRA.size.x; var A := BARRA.size.y
	# tinta com um fio claro por dentro
	for m in [[3, CZ.TINTA, 0], [2, FIO, 0], [1, CZ.TINTA, 0]]:
		for k in range(-m[0] + m[2] * 2, A + m[0]):
			var d := INC - int(round(float(INC) * clampi(k, 0, A) / A))
			_r(BARRA.position.x - 6, BARRA.position.y + k, L + d + 6 + m[0], 1, m[1])
	var wv := int(round(L * vida[lado])); var wr := int(round(L * rastro[lado]))
	_pedaco(0, L, 0, A, VAZIO)
	# faixa de dano: papel (o golpe rasga o cartaz), que desce devagar
	if wr > wv: _pedaco(wv, wr, 0, A, CZ.OSSO)
	if wv > 0:
		var c := CZ.AMA; var esc := Color8(232, 138, 112)
		if vida[lado] < 0.25 and int(t * 6.0) % 2 == 0: c = Color8(255, 110, 70); esc = CZ.VERM   # vida crítica
		_pedaco(0, wv, 0, A, c); _pedaco(0, wv, A - 3, 3, esc); _pedaco(0, wv, 0, 1, c.lightened(0.55))
		if flash[lado] > 0.0: _pedaco(maxi(0, wv - 5), wv, 0, A, Color.WHITE)
	if _apagada[lado] > 0.0: _em_branco(lado, L, A)
	for q in [1, 2, 3]: _pedaco(int(L * q / 4.0), int(L * q / 4.0) + 1, A - 2, 2, CZ.TINTA)

## a barra vira folha em branco: ninguém sabe quanto resta. Nos 0,6 s finais o papel se rasga e a vida reaparece
func _em_branco(lado: int, L: int, A: int) -> void:
	var some := clampf(1.0 - _apagada[lado] / 0.6, 0.0, 1.0)
	for i in 43:
		var h := FxEsp.h(i + 7)
		if h < some: continue
		_pedaco(i * 4, mini(L, i * 4 + 4), 0, A, CZ.OSSO if i % 9 else CZ.OSSO.darkened(0.12)); _pedaco(i * 4, mini(L, i * 4 + 4), A - 2, 2, CZ.OSSO.darkened(0.28))
	for i in 9:     # restos do que estava escrito
		if FxEsp.h(i + 7) >= some: _pedaco(8 + i * 18, 8 + i * 18 + 5 + (i * 5) % 7, 4 + (i % 2) * 3, 1, CZ.OSSO.darkened(0.3))

func _retrato(lado: int) -> void:
	var p := RET + Vector2i(2, 2)
	_r(RET.x - 1, RET.y - 1, 30, 31, CZ.TINTA); _r(RET.x, RET.y, 28, 28, FIO); _r(RET.x + 1, RET.y + 1, 26, 26, CZ.TINTA)
	var perdeu: bool = vida[lado] <= 0.0 and alvo[lado] <= 0.0
	_r(p.x, p.y, 24, 24, CZ.TINTA2 if perdeu else CZ.LADO[lado]); _r(p.x, p.y + 16, 24, 8, CZ.TINTA if perdeu else CZ.LADO_ESC[lado])
	var tx: Texture2D = retratos[lado]
	if tx: _alvo.draw_texture(tx, Vector2(p), Color(0.45, 0.42, 0.42) if perdeu else Color.WHITE)
	else: CZ.txt(_alvo, CZ.G, p.x + 12, p.y + 20, nomes[lado].substr(0, 1), CZ.OSSO, 0)
	if perdeu:   # riscado de vermelho
		for k in 24:
			_r(p.x + k, p.y + clampi(k - 1, 0, 21), 1, 3, CZ.VERM); _r(p.x + 23 - k, p.y + clampi(k - 1, 0, 21), 1, 3, CZ.VERM)

## um quadradinho inclinado por round; ganho = cor de destaque
func _marcas_de_round(lado: int) -> void:
	for i in rounds_pra_vencer:
		var x := 194 - i * 14; var ganho: bool = vitorias[lado] > i
		for k in 9:
			var d := 3 - k / 3
			_r(x + d - 1, 23 + k, 12, 1, CZ.TINTA)
			if k > 0 and k < 8: _r(x + d, 23 + k, 10, 1, FIO)
			if k > 1 and k < 7: _r(x + d + 1, 23 + k, 8, 1, CZ.AMA if ganho else CZ.TINTA2)

func _nome(lado: int) -> void:
	var nome: String = nomes[lado]
	if nome == "": return
	var w := CZ.larg(CZ.M, nome) + 12
	CZ.faixa(_alvo, 32 if lado == 0 else W - 32 - w, 20, w, 14, CZ.TINTA, 4 if lado == 0 else -4)
	var fora: Array = _sumiu[lado][0]
	if fora.is_empty(): CZ.txt(_alvo, CZ.M, 38 if lado == 0 else W - 38, 32, nome, CZ.OSSO, -1 if lado == 0 else 1); return
	var x := 38 if lado == 0 else W - 38 - CZ.larg(CZ.M, nome)   # as outras letras não saem do lugar
	for i in nome.length():
		if not i in fora: CZ.txt(_alvo, CZ.M, x + CZ.larg(CZ.M, nome.substr(0, i + 1)), 32, nome[i], CZ.OSSO, 1)

## barra de guarda (fina, sob a faixa do nome), indicadores do especial e aviso pequeno do lado
func _guarda_e_marcas(lado: int) -> void:
	var L := 64
	var x := 30 if lado == 0 else W - 30 - L
	var y := 37
	var g: float = guarda[lado]
	var cor := CZ.OSSO
	if g < 0.3: cor = CZ.VERM if int(t * 8.0) % 2 == 0 else CZ.AMA
	_r(x - 1, y - 1, L + 2, 5, CZ.TINTA)
	_r(x, y, L, 3, CZ.TINTA2)
	var w := int(round(L * g))
	if lado == 0: _r(x, y, w, 3, cor)
	else: _r(x + L - w, y, w, 3, cor)
	var corte := roundi(L * 0.4)   # até aqui dá para repelir (Lutador.REPELIR_CUSTO)
	_r(x + corte if lado == 0 else x + L - corte - 1, y, 1, 3, CZ.TINTA)
	# indicadores do especial (frascos, bônus, bloqueio de especial)
	var mx := x if lado == 0 else x + L
	# recarga: uma ficha por especial, na ordem da lista de golpes. Cheia = pronto; vermelha = pediu antes da hora
	for r in recarga[lado]:
		var rx := mx if lado == 0 else mx - 14
		_r(rx, y + 5, 14, 5, CZ.TINTA); _r(rx + 1, y + 6, 12, 3, CZ.TINTA2)
		var cheio := int(float(r[0]) * 12.0)
		_r(rx + 1 if lado == 0 else rx + 13 - cheio, y + 6, cheio, 3, CZ.VERM if r[1] else (CZ.AMA if r[0] >= 1.0 else FIO))
		mx += 15 * (1 if lado == 0 else -1)
	if not recarga[lado].is_empty(): mx += 3 * (1 if lado == 0 else -1)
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
				var lw := CZ.larg(CZ.P, txt)
				var cx := mx if lado == 0 else mx - lw - 6
				var c: Color = m.get("cor", cores[lado])
				if m.get("pisca", false) and int(t * 6.0) % 2 == 1: c = c.lightened(0.5)
				_r(cx, y + 5, lw + 6, 10, CZ.TINTA)
				_r(cx, y + 5, 2, 10, c)
				CZ.txt(self, CZ.P, cx + 4, y + 12, txt, c.lightened(0.45))
				mx += (lw + 9) * (1 if lado == 0 else -1)
	var av: Array = _aviso_lado[lado]
	var idade: float = t - float(av[1])
	if av[0] != "" and idade < 1.3:   # etiqueta que entra da beirada
		var fora := int(maxf(0.0, 1.0 - idade / 0.12) * 90.0) * (1 if lado == 0 else -1)
		var pisca := idade < 0.4 and int(t * 10.0) % 2 == 1
		CZ.etiqueta(self, CZ.M, (28 if lado == 0 else W - 28) - fora, 54, av[0], CZ.TINTA, CZ.OSSO if pisca else CZ.AMA, -1 if lado == 0 else 1)
	# contador da sequência: número grande que salta a cada golpe
	var sq: Array = _sequencia[lado]
	var id_s: float = t - float(sq[2])
	if int(sq[0]) >= 2 and id_s < 1.4:
		var n := str(sq[0])
		var salto := int(maxf(0.0, 1.0 - id_s / 0.12) * 5.0)
		var cn: Color = Color.WHITE if id_s < 0.06 else (CZ.VERM if int(sq[0]) >= 5 else CZ.AMA)
		var ln := CZ.larg(CZ.X, n)
		var lg := maxi(CZ.larg(CZ.M, "GOLPES"), CZ.larg(CZ.P, "DANO " + str(sq[1])) + 6)
		var sx := 14 if lado == 0 else W - 14 - ln - 5 - lg
		CZ.txt(self, CZ.X, sx, 104 - salto, n, cn, -1, CZ.TINTA, 2)
		CZ.txt(self, CZ.M, sx + ln + 5, 91, "GOLPES", CZ.OSSO, -1, CZ.TINTA, 1)
		_r(sx + ln + 3, 95, CZ.larg(CZ.P, "DANO " + str(sq[1])) + 6, 9, CZ.TINTA)
		CZ.txt(self, CZ.P, sx + ln + 6, 102, "DANO " + str(sq[1]), cn)

## (18/12, correção) cada frasco da Calyx com a cor do seu estouro no Catalisador: laranja, verde, roxo (piscam cheios)
const FRASCO_CORES := [Color8(255, 150, 40), Color8(110, 220, 80), Color8(170, 120, 255)]
## frasco 7x9 (Calyx): vidro escuro vazio ou cheio da cor dela
func _frasco(x: int, y: int, cheio: bool, c: Color) -> void:
	_r(x + 2, y, 3, 2, CZ.TINTA); _r(x + 3, y, 1, 1, Color8(196, 150, 90))
	_r(x, y + 2, 7, 7, CZ.TINTA)
	_r(x + 1, y + 3, 5, 5, Color8(40, 30, 56))
	if cheio:
		_r(x + 1, y + 4, 5, 4, c); _r(x + 1, y + 4, 2, 1, c.lightened(0.6))
	_r(x + 4, y + 3, 1, 2, Color(1, 1, 1, 0.5))

## modo treino: faixa rente à borda de baixo, para não cobrir os pés. 1ª linha: teclas; 2ª: números do último golpe
func _painel_treino() -> void:
	var linhas := treino.split("\n")
	var alto := linhas.size() * 9
	var y := H - alto
	_r(0, y, W, alto, CZ.TINTA); _r(0, y, 3, alto, CZ.VERM)
	for i in linhas.size():
		CZ.txt(self, CZ.P, 10, y + 7 + i * 9, linhas[i], CZ.OSSO if i > 0 else CZ.AMA)

func _relogio() -> void:
	var fim := tempo <= 10 and int(t * 4.0) % 2 == 0
	CZ.faixa(self, 211, 0, 55, 37, CZ.TINTA, 0)
	draw_colored_polygon(PackedVector2Array([Vector2(211, 37), Vector2(266, 37), Vector2(259, 42), Vector2(218, 42)]), CZ.TINTA)
	draw_colored_polygon(PackedVector2Array([Vector2(213, 0), Vector2(264, 0), Vector2(264, 36), Vector2(258, 40), Vector2(219, 40), Vector2(213, 36)]), FIO)
	draw_colored_polygon(PackedVector2Array([Vector2(214, 0), Vector2(263, 0), Vector2(263, 35), Vector2(258, 39), Vector2(219, 39), Vector2(214, 35)]), CZ.VERM if fim else CZ.TINTA)
	var s := "%02d" % clampi(tempo, 0, 99)
	CZ.letras(self, 239 - CZ.larg_letras(s) / 2, 6, s, CZ.OSSO, Color(0, 0, 0, 0), 0.0)

# ---------------------------------------------------------------- aviso central
## cores de cada tipo de aviso: [faixa, retícula, letra, sombra]
const AVISOS := {"ouro": [CZ.AMA, Color8(240, 160, 110), CZ.TINTA, Color8(216, 122, 96)], "sangue": [CZ.VERM, CZ.VERM_ESC, CZ.OSSO, CZ.TINTA],
	"runa": [CZ.CRISTAL, CZ.CRISTAL_ESC, CZ.OSSO, CZ.TINTA]}

func _aviso() -> void:
	var txt := mostrado
	if txt == "": return
	var ta := t_aviso
	var cores_av: Array = AVISOS[estilo_aviso]
	# a faixa rasga a tela da esquerda para a direita, subindo como o corte do logotipo
	var x1 := minf(W, ta * 4200.0)
	const Y0 := 104.0; const ALTO := 44.0; const SOBE := 0.03
	for f in [[-3.0, ALTO + 6.0, CZ.TINTA], [-1.0, ALTO + 2.0, CZ.LUZ], [0.0, ALTO, cores_av[0]]]:
		var pol := PackedVector2Array([Vector2(0, Y0 + f[0]), Vector2(x1, Y0 + f[0] - x1 * SOBE), Vector2(x1, Y0 + f[0] + f[1] - x1 * SOBE), Vector2(0, Y0 + f[0] + f[1])])
		draw_colored_polygon(pol, f[2])
		if f[0] == 0.0: CZ.reticula_pol(self, pol, cores_av[1], 60.0)
	# as letras batem uma a uma e depois levam o golpe
	var larg := CZ.larg_letras(txt)
	var desl := PackedInt32Array()
	for i in txt.length():
		var lt := ta - 0.06 - i * 0.025
		desl.append(-999 if lt < 0.0 else int(-34.0 * pow(maxf(0.0, 1.0 - lt / 0.09), 2.0)))
	var g := clampf((ta - 0.16 - txt.length() * 0.025) / 0.08, 0.0, 1.0)
	var tremor := 0
	if estilo_aviso == "sangue" and txt.begins_with("NOCAUTE") and ta < 0.7: tremor = (int(ta * 30.0) % 3) - 1
	CZ.letras(self, W / 2 - larg / 2 + tremor, 106, txt, cores_av[2], cores_av[3], g, desl)
	if legenda != "" and ta > 0.35: CZ.etiqueta(self, CZ.M, W / 2, 145, legenda.to_upper(), CZ.OSSO, CZ.TINTA, 0, 10)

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
