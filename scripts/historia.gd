extends Node2D
## Telas de texto do modo HISTÓRIA (prólogo, motivo do lutador, falas antes de cada luta, despertar do Rei,
## final do personagem, CONTINUAR? e FIM), em pixel art sobre o cenário da luta escurecido.
## O texto aparece aos poucos; ENTER / J / Espaço (ou X/A no controle) completa a página ou avança;
## ESC (ou Start) pula a sequência inteira. A etapa vem de ModoHistoria (scripts/modo_historia.gd).
##
## Testes (rodar esta cena direto: `godot --path . res://scenes/historia.tscn -- ...`):
##   --hist-teste=prologo|luta|chefe|final|continuar   monta o estado sem passar pelo título
##   --hist-jogador=CALYX  --hist-luta=3  --hist-semente=7
##   --hist-pagina=N       começa na página N da sequência
##   --hist-captura=arq.png --hist-t=2.0   salva a tela (3x) depois de t segundos e sai
##   --hist-direto          vai direto para a luta (junto com --capturas/--tempos/--lutadores do main.gd)

const MH := preload("res://scripts/modo_historia.gd")
const HUD := preload("res://scripts/hud.gd")
const W := 480
const H := 270
const TINTA := Color8(14, 6, 24)
const CREME := Color8(255, 240, 206)
const OURO := Color8(242, 196, 92)
const OURO_ESC := Color8(146, 88, 42)
const LILAS := Color8(186, 160, 220)
const PAINEL := Color8(24, 10, 38)
const COR_CHEFE := Color8(186, 130, 255)
const LETRAS_POR_S := 42.0
const TRAVA := 0.22               # s sem aceitar tecla ao trocar de página (evita pular duas sem querer)

var paginas: Array = []
var pag := 0
var t := 0.0
var t_pag := 0.0
var letras := 0.0
var estado := "texto"             # texto, continuar, fim_de_jogo, saindo
var escuro := 1.0                 # cortina preta (entra clareando, sai escurecendo)
var _saindo_para := ""
var t_cont := 0.0                 # contagem do CONTINUAR?

var cenario: Node2D
var camera: Camera2D
var modulador: CanvasModulate
var ui: Control
var f8: Font
var fs: Font
var tex_grande: Texture2D = preload("res://assets/ui/moldura_grande.png")
var _cache_linhas := {}

var captura := ""
var t_captura := 2.0

func _ready() -> void:
	Som.musica("mus_menu"); Som.parar_ambiente()
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	f8 = HUD.fonte("res://assets/fontes/press-start-2p-400.woff2")
	fs = HUD.fonte("res://assets/fontes/silkscreen-400.woff2")
	var pagina_ini := 0
	var direto := false
	var teste := ""
	var jog := "YSOLDE"; var luta_t := 0; var semente := 7
	for a in OS.get_cmdline_user_args():
		var v := a.split("=")[1] if "=" in a else ""
		if a.begins_with("--hist-teste="): teste = v
		elif a.begins_with("--hist-jogador="): jog = v
		elif a.begins_with("--hist-luta="): luta_t = int(v)
		elif a.begins_with("--hist-semente="): semente = int(v)
		elif a.begins_with("--hist-pagina="): pagina_ini = int(v)
		elif a.begins_with("--hist-captura="): captura = v
		elif a.begins_with("--hist-t="): t_captura = float(v)
		elif a == "--hist-direto": direto = true
	if teste != "":
		MH.iniciar(jog, semente)
		MH.luta = clampi(luta_t, 0, MH.total() - 1)
		match teste:
			"chefe": MH.luta = MH.total() - 1; MH.etapa = "luta"
			"final": MH.luta = MH.total(); MH.etapa = "final"
			"continuar": MH.etapa = "continuar"
			"luta": MH.etapa = "luta"
			_: MH.etapa = "prologo"
	if not MH.ativo:   # aberta sem estado (não deveria acontecer): volta ao título
		get_tree().change_scene_to_file.call_deferred("res://scenes/titulo.tscn"); return
	_cena()
	var cl := CanvasLayer.new(); cl.layer = 5; add_child(cl)
	ui = Control.new(); ui.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	ui.mouse_filter = Control.MOUSE_FILTER_IGNORE; ui.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	ui.draw.connect(_desenhar)
	cl.add_child(ui)
	if direto:
		_lutar(); return
	match MH.etapa:
		"prologo": _montar_prologo(); _montar_pre_luta()
		"luta": _montar_pre_luta()
		"final": _montar_final()
		"continuar": estado = "continuar"
	pag = clampi(pagina_ini, 0, maxi(0, paginas.size() - 1))
	_ajustar_tom()

# ---------------------------------------------------------------- fundo: o cenário da luta escurecido
func _cena() -> void:
	cenario = load("res://scripts/cenario_pixel.gd").new()
	if MH.ativo and MH.etapa != "prologo": cenario.usar(MH.palco_da_luta())
	add_child(cenario)
	camera = Camera2D.new(); camera.position = Vector2(0, -101); add_child(camera); camera.make_current()
	if cenario.has_method("configurar"): cenario.configurar(camera)
	modulador = CanvasModulate.new(); add_child(modulador)
	modulador.color = Color(0.34, 0.28, 0.44)

func _ajustar_tom() -> void:
	var c := Color(0.34, 0.28, 0.44)
	if estado == "continuar": c = Color(0.26, 0.14, 0.2)
	elif not paginas.is_empty() and paginas[pag].has("tom"): c = paginas[pag]["tom"]
	modulador.color = c

# ---------------------------------------------------------------- montagem das sequências
func _nome(id: String) -> String:
	if not Personagens.DADOS.has(id): return id
	return String(Personagens.dados(id).get("nome", id))

func _titulo_de(id: String) -> String:
	if id == MH.CHEFE: return String(MH.texto().get("solennar", {}).get("titulo", "O Rei Sem Coroa"))
	return String(Personagens.dados(id).get("titulo", ""))

func _montar_prologo() -> void:
	var tx := MH.texto()
	var pr: Array = tx.get("prologo", [])
	for i in pr.size():
		paginas.append({"tipo": "narra", "titulo": "PRÓLOGO", "texto": pr[i], "sub": "%d DE %d" % [i + 1, pr.size()]})
	var j := MH.jogador
	paginas.append({"tipo": "narra", "titulo": _nome(j), "sub": _titulo_de(j).to_upper(),
		"texto": MH.dados_lutador(j).get("motivo", ""), "retrato": j})

func _montar_pre_luta() -> void:
	var j := MH.jogador
	var op := MH.adversario()
	var cab := "LUTA %d DE %d" % [MH.luta + 1, MH.total()]
	if op == MH.CHEFE:
		var s: Dictionary = MH.texto().get("solennar", {})
		var tom := Color(0.24, 0.18, 0.4)
		for d in s.get("despertar", []):
			paginas.append({"tipo": "narra", "titulo": "O REI SEM COROA", "texto": d, "tom": tom})
		cab = "LUTA FINAL"
		paginas.append({"tipo": "fala", "quem": op, "texto": s.get("fala", ""), "esq": j, "dir": op, "titulo": cab, "tom": tom})
		var para: String = s.get("para", {}).get(j, "")
		if para != "": paginas.append({"tipo": "fala", "quem": op, "texto": para, "esq": j, "dir": op, "titulo": cab, "tom": tom})
		var resp: String = MH.dados_lutador(j).get("resposta_ao_rei", "")
		if resp != "": paginas.append({"tipo": "fala", "quem": j, "texto": resp, "esq": j, "dir": op, "titulo": cab, "tom": tom})
		return
	var riv := MH.rivalidade(j, op)
	if riv.size() == 4:
		paginas.append({"tipo": "fala", "quem": riv[0], "texto": riv[1], "esq": j, "dir": op, "titulo": cab})
		paginas.append({"tipo": "fala", "quem": riv[2], "texto": riv[3], "esq": j, "dir": op, "titulo": cab})
	else:
		paginas.append({"tipo": "fala", "quem": op, "texto": MH.dados_lutador(op).get("provocacao", "..."),
			"esq": j, "dir": op, "titulo": cab})

func _montar_final() -> void:
	var j := MH.jogador
	var s: Dictionary = MH.texto().get("solennar", {})
	var tom := Color(0.4, 0.32, 0.5)
	paginas.append({"tipo": "fala", "quem": MH.CHEFE, "texto": s.get("derrota", ""), "esq": j, "dir": MH.CHEFE,
		"titulo": "VITÓRIA", "tom": Color(0.24, 0.18, 0.4)})
	var fin: Array = MH.dados_lutador(j).get("final", [])
	for i in fin.size():
		paginas.append({"tipo": "narra", "titulo": "FINAL DE " + _nome(j), "texto": fin[i], "retrato": j, "tom": tom,
			"sub": _titulo_de(j).to_upper()})
	paginas.append({"tipo": "fim", "tom": Color(0.5, 0.42, 0.58)})

# ---------------------------------------------------------------- entrada e fluxo
func _unhandled_input(ev: InputEvent) -> void:
	if estado == "saindo": return
	if ev is InputEventKey and ev.echo: return
	if not ev.is_pressed(): return
	var avanca := ev.is_action_pressed("p1_jab") or ev.is_action_pressed("p1_direto") \
		or ev.is_action_pressed("p1_chute") or ev.is_action_pressed("p1_chute_alto")
	if ev is InputEventKey and ev.physical_keycode in [KEY_ENTER, KEY_KP_ENTER, KEY_SPACE]: avanca = true
	var pula := ev.is_action_pressed("pausa")
	if not (avanca or pula): return
	get_viewport().set_input_as_handled()
	match estado:
		"texto":
			if pula: _fim_da_sequencia()
			elif t_pag < TRAVA: return
			elif letras < _total_letras(): letras = 9999.0
			else: _proxima()
		"continuar":
			if t < 0.6: return   # quem ainda está apertando botões do fim da luta não continua sem querer
			if pula: _game_over()
			else: _lutar()
		"fim_de_jogo":
			if t_pag > 0.6: _sair("res://scenes/titulo.tscn")

func _proxima() -> void:
	if pag + 1 >= paginas.size():
		_fim_da_sequencia(); return
	pag += 1; t_pag = 0.0; letras = 0.0
	_ajustar_tom()

func _fim_da_sequencia() -> void:
	match MH.etapa:
		"final":
			if paginas.is_empty() or paginas[pag]["tipo"] == "fim" or pag + 1 >= paginas.size():
				MH.ativo = false
				_sair("res://scenes/titulo.tscn")
			else:   # ESC no final: vai para a tela FIM
				pag = paginas.size() - 1; t_pag = 0.0; letras = 0.0; _ajustar_tom()
		_:
			_lutar()

func _lutar() -> void:
	Personagens.p1 = MH.jogador
	Personagens.p2 = MH.adversario()
	Personagens.p1_humano = true
	Personagens.p2_humano = false
	_sair("res://scenes/main.tscn")

func _game_over() -> void:
	estado = "fim_de_jogo"; t_pag = 0.0
	MH.ativo = false

func _sair(cena: String) -> void:
	estado = "saindo"; _saindo_para = cena

func _process(dt: float) -> void:
	t += dt; t_pag += dt
	if camera:   # a câmera passeia devagar pelo cenário
		camera.position = Vector2(roundf(sin(t * 0.07) * 150.0), -101)
	if estado == "texto":
		letras += dt * LETRAS_POR_S
	elif estado == "continuar":
		t_cont += dt
		if t_cont >= 11.0: _game_over()
	elif estado == "fim_de_jogo" and t_pag > 4.0:
		_sair("res://scenes/titulo.tscn")
	if estado == "saindo":
		escuro = minf(1.0, escuro + dt * 3.0)
		if escuro >= 1.0 and _saindo_para != "":
			var c := _saindo_para; _saindo_para = ""
			if captura == "": get_tree().change_scene_to_file(c)
	else:
		escuro = maxf(0.0, escuro - dt * 2.5)
	if ui: ui.queue_redraw()
	_capturar()

# ---------------------------------------------------------------- texto
func _quebrar(f: Font, txt: String, largura: int) -> PackedStringArray:
	var k := "%d|%d|%s" % [f.get_instance_id(), largura, txt]
	if _cache_linhas.has(k): return _cache_linhas[k]
	var linhas := PackedStringArray()
	var atual := ""
	for palavra in txt.split(" ", false):
		var tenta := palavra if atual == "" else atual + " " + palavra
		if f.get_string_size(tenta, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x <= largura:
			atual = tenta
		else:
			if atual != "": linhas.append(atual)
			atual = palavra
	if atual != "": linhas.append(atual)
	_cache_linhas[k] = linhas
	return linhas

func _total_letras() -> int:
	if paginas.is_empty(): return 0
	var p: Dictionary = paginas[pag]
	return String(p.get("texto", "")).length() + (2 if p["tipo"] == "fala" else 0)

## escreve as linhas mostrando só as primeiras `n` letras (máquina de escrever)
func _escrever(linhas: PackedStringArray, x: int, y: int, passo: int, n: int, cor: Color) -> Vector2i:
	var resta := n
	var fim := Vector2i(x, y)
	for i in linhas.size():
		if resta <= 0: break
		var l: String = linhas[i]
		var parte := l.substr(0, resta)
		HUD.texto_px(ui, f8, Vector2(x, y + i * passo), parte, 8, cor, TINTA, false)
		fim = Vector2i(x + int(f8.get_string_size(parte, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x), y + i * passo)
		resta -= l.length() + 1
	return fim

# ---------------------------------------------------------------- desenho
func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	if w > 0 and h > 0: ui.draw_rect(Rect2(x, y, w, h), c)

func _txt(f: Font, x: int, y: int, s: String, cor: Color, sombra := true) -> void:
	HUD.texto_px(ui, f, Vector2(x, y), s, 8, cor, TINTA, sombra)

func _larg(f: Font, s: String) -> int:
	return int(f.get_string_size(s, HORIZONTAL_ALIGNMENT_LEFT, -1, 8).x)

func _txt_c(f: Font, cx: int, y: int, s: String, cor: Color, sombra := true) -> void:
	_txt(f, cx - _larg(f, s) / 2, y, s, cor, sombra)

func _arte_c(cx: int, y: int, s: String, estilo := "ouro") -> void:
	HUD.desenhar_arte(ui, cx - HUD.largura_arte(s, estilo) / 2, y, s, estilo)

## caixa de pedra-runa: tinta, fundo escuro, aresta de bronze em cima e cantos marcados
func _caixa(x: int, y: int, w: int, h: int) -> void:
	_r(x, y, w, h, TINTA)
	_r(x + 1, y + 1, w - 2, h - 2, Color(PAINEL, 0.84))
	_r(x + 1, y + 1, w - 2, 1, OURO_ESC)
	_r(x + 1, y + h - 2, w - 2, 1, Color8(60, 28, 46))
	for c in [Vector2i(x + 2, y + 3), Vector2i(x + w - 4, y + 3), Vector2i(x + 2, y + h - 5), Vector2i(x + w - 4, y + h - 5)]:
		_r(c.x, c.y, 2, 2, OURO)
	# fio de runas pontilhado na borda de baixo
	for k in range(x + 8, x + w - 8, 6):
		_r(k, y + h - 4, 2, 1, Color8(80, 36, 160) if (k / 6 + int(t * 4.0)) % 5 != 0 else Color8(186, 140, 255))

func _cor(id: String) -> Color:
	if id == MH.CHEFE: return COR_CHEFE
	return Personagens.dados(id).get("cor", CREME)

## retrato 96 na moldura grande; espelhado quando olha para a esquerda; apagado quando não fala
func _retrato_grande(id: String, x: int, y: int, espelhar: bool, aceso: bool) -> void:
	var d := Personagens.dados(id)
	var c: Color = _cor(id); var ce: Color = d.get("cor_escura", Color8(20, 10, 30)) if id != MH.CHEFE else Color8(10, 10, 24)
	if espelhar: ui.draw_set_transform(Vector2(2 * x + 102, 0), 0.0, Vector2(-1, 1))
	_r(x + 3, y + 3, 96, 96, ce.darkened(0.5))
	_r(x + 3, y + 3 + 48, 96, 24, ce.darkened(0.25))
	_r(x + 3, y + 3 + 72, 96, 24, ce.lerp(c, 0.3).darkened(0.1))
	var rt := MH.retrato(id, 96)
	var mod := Color.WHITE if aceso else Color(0.42, 0.38, 0.5)
	if rt: ui.draw_texture(rt, Vector2(x + 3, y + 3), mod)
	ui.draw_texture(tex_grande, Vector2(x, y), Color.WHITE if aceso else Color(0.6, 0.55, 0.65))
	ui.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)

func _desenhar() -> void:
	match estado:
		"continuar": _desenhar_continuar()
		"fim_de_jogo": _desenhar_fim_de_jogo()
		_:
			if not paginas.is_empty():
				var p: Dictionary = paginas[pag]
				match p["tipo"]:
					"narra": _desenhar_narra(p)
					"fala": _desenhar_fala(p)
					"fim": _desenhar_fim(p)
	if escuro > 0.0: _r(0, 0, W, H, Color(0, 0, 0, escuro))

func _dica(completo: bool) -> void:
	var s := "ENTER AVANÇA    ESC PULA"
	_txt(fs, W - 8 - _larg(fs, s), 265, s, Color8(170, 150, 200), false)
	if completo and fmod(t, 0.7) < 0.45:
		# setinha de "continua" no canto da caixa
		var x := W - 22; var y := 248
		for i in 4: _r(x - 3 + i, y + i, 7 - i * 2, 1, OURO)

func _desenhar_narra(p: Dictionary) -> void:
	var tit: String = p.get("titulo", "")
	if tit != "": _arte_c(W / 2, -4, tit, "ouro")
	var sub: String = p.get("sub", "")
	if sub != "": _txt_c(fs, W / 2, 40, sub, LILAS)
	var rid: String = p.get("retrato", "")
	var bx := 22; var bw := W - 44
	if rid != "":
		_retrato_grande(rid, 14, 104, false, true)
		bx = 124; bw = W - bx - 12
	var linhas := _quebrar(f8, p.get("texto", ""), bw - 24)
	var passo := 14 if linhas.size() <= 9 else 12
	var alto := linhas.size() * passo
	# a caixa cresce com o texto (o cenário escurecido continua aparecendo em volta)
	var bh := maxi(alto + 34, 110 if rid != "" else 0)
	var by := clampi(156 - bh / 2, 50, 250 - bh)
	_caixa(bx, by, bw, bh)
	var ty := by + bh / 2 - alto / 2 + 9
	_escrever(linhas, bx + 12, ty, passo, int(letras), CREME)
	_dica(letras >= _total_letras())

func _desenhar_fala(p: Dictionary) -> void:
	var esq: String = p["esq"]; var dir: String = p["dir"]; var quem: String = p["quem"]
	_escada()
	_arte_c(W / 2, 25, p.get("titulo", ""), "ouro")
	# os dois retratos, um de frente para o outro, e o VS no meio
	_retrato_grande(esq, 14, 58, false, quem == esq)
	_retrato_grande(dir, W - 14 - 102, 58, true, quem == dir)
	_arte_c(W / 2, 84, "VS", "sangue")
	for lado in 2:
		var id := esq if lado == 0 else dir
		var nome := _nome(id); var tit := _titulo_de(id).to_upper()
		var nx := 16 if lado == 0 else W - 16 - _larg(f8, nome)
		_txt(f8, nx, 172, nome, _cor(id).lightened(0.45))
		var tx := 16 if lado == 0 else W - 16 - _larg(fs, tit)
		_txt(fs, tx, 181, tit, Color8(220, 200, 180))
	# caixa de fala com a etiqueta de quem fala, do lado dele
	var bx := 10; var by := 205; var bw := W - 20; var bh := 51
	_caixa(bx, by, bw, bh)
	var nome_q := _nome(quem)
	var lq := _larg(f8, nome_q) + 12
	var ex := bx + 10 if quem == esq else bx + bw - 10 - lq
	_r(ex, by - 9, lq, 11, TINTA); _r(ex + 1, by - 8, lq - 2, 9, _cor(quem).darkened(0.55))
	_txt(f8, ex + 6, by, nome_q, _cor(quem).lightened(0.5), false)
	var linhas := _quebrar(f8, "\u201c" + String(p.get("texto", "")) + "\u201d", bw - 24)
	_escrever(linhas, bx + 12, by + 18, 13, int(letras), CREME)
	_dica(letras >= _total_letras())

## escada do arcade: os 7 adversários; vencidos apagados com um X, o atual piscando, o Rei escondido até chegar
func _escada() -> void:
	var n := MH.total()
	var cel := 22; var passo := 26
	var x0 := W / 2 - (n * passo - (passo - cel)) / 2
	var y := 4
	for i in n:
		var id: String = MH.rivais[i]
		var x := x0 + i * passo
		var atual := i == MH.luta
		_r(x, y, cel, cel, TINTA)
		_r(x + 1, y + 1, cel - 2, cel - 2, OURO if atual else OURO_ESC)
		_r(x + 2, y + 2, cel - 4, cel - 4, Color8(30, 14, 40))
		var rt := MH.retrato(id, 24)
		var mod := Color.WHITE
		if i < MH.luta: mod = Color(0.35, 0.3, 0.4)
		elif i > MH.luta: mod = Color(0.6, 0.55, 0.7)
		if id == MH.CHEFE and i > MH.luta: mod = Color(0.08, 0.05, 0.14)
		if rt: ui.draw_texture_rect_region(rt, Rect2(x + 2, y + 2, cel - 4, cel - 4), Rect2(3, 1, 18, 18), mod)
		if id == MH.CHEFE and i > MH.luta: _txt_c(f8, x + cel / 2, y + 16, "?", COR_CHEFE, false)
		if i < MH.luta:   # X de vencido
			for k in range(3, cel - 3):
				_r(x + k, y + k, 1, 1, Color8(220, 60, 50)); _r(x + cel - 1 - k, y + k, 1, 1, Color8(220, 60, 50))
		if atual and fmod(t, 0.5) < 0.33:
			_r(x - 2, y - 2, cel + 4, 1, CREME); _r(x - 2, y + cel + 1, cel + 4, 1, CREME)
			_r(x - 2, y - 2, 1, cel + 4, CREME); _r(x + cel + 1, y - 2, 1, cel + 4, CREME)

func _desenhar_fim(_p: Dictionary) -> void:
	var tx: Dictionary = MH.texto().get("telas", {})
	_arte_c(W / 2, 70, String(tx.get("fim", "FIM")), "runa")
	var j := MH.jogador
	var r := MH.retrato(j, 64)
	if r: ui.draw_texture(r, Vector2(W / 2 - 32, 114))
	_txt_c(f8, W / 2, 196, String(tx.get("agradecimento", "OBRIGADO POR JOGAR")), OURO)
	_txt_c(fs, W / 2, 210, "%s VENCEU O REI SEM COROA" % _nome(j), LILAS)
	var cont := "SEM USAR CONTINUAÇÕES!" if MH.continuacoes == 0 else "CONTINUAÇÕES USADAS: %d" % MH.continuacoes
	_txt_c(fs, W / 2, 221, cont, Color8(170, 150, 200))
	if fmod(t, 1.0) < 0.7: _txt_c(fs, W / 2, 262, "ENTER VOLTA AO TÍTULO", Color8(170, 150, 200), false)

func _desenhar_continuar() -> void:
	var tx: Dictionary = MH.texto().get("telas", {})
	_arte_c(W / 2, 6, String(tx.get("continuar", "CONTINUAR?")), "sangue")
	var j := MH.jogador; var op := MH.adversario()
	_retrato_grande(j, 40, 62, false, fmod(t, 1.0) < 0.5)
	_retrato_grande(op, W - 40 - 102, 62, true, true)
	# contagem regressiva grande (letras-arte ampliadas 2x)
	var n := clampi(9 - int(t_cont / 1.1), 0, 9)
	var s := str(n)
	var lw := HUD.largura_arte(s, "ouro")
	ui.draw_set_transform(Vector2(W / 2 - lw, 52), 0.0, Vector2(2, 2))
	HUD.desenhar_arte(ui, 0, 0, s, "ouro")
	ui.draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
	_txt_c(f8, W / 2, 190, "CONTRA " + _nome(op), _cor(op).lightened(0.4))
	_caixa(60, 204, W - 120, 40)
	_txt_c(f8, W / 2, 222, "ENTER  LUTAR DE NOVO", OURO, false)
	_txt_c(fs, W / 2, 236, "ESC  DESISTIR", LILAS, false)

func _desenhar_fim_de_jogo() -> void:
	var tx: Dictionary = MH.texto().get("telas", {})
	_arte_c(W / 2, 100, String(tx.get("fim_de_jogo", "FIM DE JOGO")), "sangue")
	_txt_c(fs, W / 2, 160, "O REI SEM COROA CONTINUA DORMINDO... POR ENQUANTO.", LILAS)

# ---------------------------------------------------------------- captura (teste)
func _capturar() -> void:
	if captura == "" or t < t_captura: return
	var img := get_viewport().get_texture().get_image()
	if img.get_width() <= 480: img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(captura)
	captura = ""
	get_tree().quit()
