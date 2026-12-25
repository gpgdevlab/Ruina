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
const CZ := preload("res://scripts/cartaz.gd")
const W := 480
const H := 270
const LETRAS_POR_S := 42.0
const REI := Color(0.62, 0.5, 0.86)   # escurece a noite para o Rei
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
var _cache_linhas := {}

var captura := ""
var t_captura := 2.0

func _ready() -> void:
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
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
	Som.parar_ambiente()
	if MH.etapa != "continuar": Som.musica("final" if MH.etapa == "final" else "historia")   # no CONTINUAR? só o sino da contagem, por cima do fim da vinheta de derrota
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
	modulador.color = Color(0.46, 0.42, 0.42)

func _ajustar_tom() -> void:
	var c := Color(0.46, 0.42, 0.42)
	if estado == "continuar": c = Color(0.26, 0.14, 0.2)
	elif not paginas.is_empty() and paginas[pag].has("tom"): c = paginas[pag]["tom"]
	modulador.color = c

# ---------------------------------------------------------------- montagem das sequências
func _nome(id: String) -> String:
	if not Personagens.DADOS.has(id): return id
	return String(Personagens.dados(id).get("nome", id))

func _titulo_de(id: String) -> String:
	if id == MH.CHEFE: return String(MH.texto().get("solennar", {}).get("titulo", "O Rei Sem Coroa"))
	return Skins.titulo(id, _roupa(id))

func _montar_prologo() -> void:
	var tx := MH.texto()
	var pr: Array = tx.get("prologo", [])
	for i in pr.size():
		paginas.append({"tipo": "narra", "titulo": "PRÓLOGO", "texto": pr[i], "sub": "%d DE %d" % [i + 1, pr.size()]})
	var j := MH.jogador
	paginas.append({"tipo": "narra", "titulo": _nome(j), "sub": _titulo_de(j).to_upper(),
		"texto": MH.dados_lutador(j, _roupa(j)).get("motivo", ""), "retrato": j})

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
		if s.get("motivo", "") != "": paginas.append({"tipo": "fala", "quem": op, "texto": s["motivo"], "esq": j, "dir": op, "titulo": cab, "tom": tom})
		var para: String = s.get("para", {}).get(j, "")
		if para != "": paginas.append({"tipo": "fala", "quem": op, "texto": para, "esq": j, "dir": op, "titulo": cab, "tom": tom})
		var resp: String = MH.dados_lutador(j).get("resposta_ao_rei", "")
		if resp != "": paginas.append({"tipo": "fala", "quem": j, "texto": resp, "esq": j, "dir": op, "titulo": cab, "tom": tom})
		return
	var onde := MH.parada()   # chegada no mundo: um sinal do Eco de lá, sem explicar
	if onde.get("sinal", "") != "":
		paginas.append({"tipo": "narra", "titulo": onde["mundo"], "sub": Cenarios.nome(onde["palco"]), "texto": onde["sinal"]})
	if op in MH.secundarios():   # chefe secundário: quem ele é, a fala dele e a resposta fica para a luta
		var tom2 := Color(0.34, 0.28, 0.48); cab = "%s  ·  %s" % [cab, _nome(op)]
		for d in MH.dados_lutador(op).get("encontro", []): paginas.append({"tipo": "narra", "titulo": _nome(op), "sub": _titulo_de(op).to_upper(), "texto": d, "tom": tom2})
		paginas.append({"tipo": "fala", "quem": op, "texto": MH.dados_lutador(op).get("provocacao", "..."), "esq": j, "dir": op, "titulo": cab, "tom": tom2})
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
	var fin: Array = MH.dados_lutador(j, _roupa(j)).get("final", [])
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
	Som.tela("pagina")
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
	Som.musica("fim_derrota")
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
		if int((t_cont + dt) / 1.1) != int(t_cont / 1.1): Som.tela("conta")   # um toque por número da contagem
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
func _quebrar(txt: String, largura: int) -> PackedStringArray:
	var k := "%d|%s" % [largura, txt]
	if _cache_linhas.has(k): return _cache_linhas[k]
	var linhas := PackedStringArray()
	var atual := ""
	for palavra in txt.split(" ", false):
		var tenta := palavra if atual == "" else atual + " " + palavra
		if CZ.larg(CZ.M, tenta) <= largura:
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
func _escrever(linhas: PackedStringArray, x: int, y: int, passo: int, n: int) -> void:
	var resta := n
	for i in linhas.size():
		if resta <= 0: break
		CZ.txt(ui, CZ.M, x, y + i * passo, linhas[i].substr(0, resta), CZ.OSSO)
		resta -= linhas[i].length() + 1

# ---------------------------------------------------------------- desenho
func _r(x: int, y: int, w: int, h: int, c: Color) -> void:
	if w > 0 and h > 0: ui.draw_rect(Rect2(x, y, w, h), c)

## painel onde o texto aparece
func _folha(x: int, y: int, w: int, h: int) -> void:
	CZ.painel(ui, x, y, w, h)

## título em letras cortadas numa tira de céu que atravessa a tela: pôr do sol, ou a noite roxa do Rei
func _cabecalho(y: int, s: String, rei := false) -> void:
	CZ.tira(ui, y + 4, y - 6, 36, 1 if rei else 0, REI if rei else Color.WHITE, 60.0 - y if rei else 110.0 - y)
	CZ.letras_c(ui, W / 2, y + 3, s, CZ.OSSO if rei else CZ.TINTA, CZ.TINTA if rei else Color(0, 0, 0, 0))

## cor de quem aparece: o jogador é o pôr do sol, os rivais são o cristal e o Rei é o roxo escuro
func _cor(id: String) -> Color:
	if id == MH.CHEFE or id in MH.secundarios(): return CZ.ROXO
	return CZ.SOL if id == MH.jogador else CZ.CRISTAL

## id da roupa que ele veste nesta história (a mesma da luta)
func _roupa(id: String) -> String:
	return Skins.id_de(1 if id == MH.jogador else 2, id)

## retrato 96 contra o céu do lado dele; espelhado quando olha para a esquerda; apagado quando não fala
func _retrato_grande(id: String, x: int, y: int, espelhar: bool, aceso: bool) -> void:
	CZ.painel(ui, x, y, 102, 102, CZ.LUZ if aceso else CZ.FIO)
	var tom := REI if id == MH.CHEFE else Color.WHITE
	if not aceso: tom = tom * Color(0.4, 0.36, 0.46)
	var p := Vector2(x + 2, y + 2)
	CZ.ceu(ui, PackedVector2Array([p, p + Vector2(98, 0), p + Vector2(98, 98), p + Vector2(0, 98)]), 0 if id == MH.jogador else 1, tom, 60.0 - y)
	CZ.retrato(ui, MH.retrato(id, 96, _roupa(id)), x + 3, y + 4, Rect2(0, 0, 96, 96), 1, espelhar, Color.WHITE if aceso else Color(0.45, 0.42, 0.5), 0)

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

## (x, y) = canto de baixo à direita da folha
func _dica(completo: bool, x: int, y: int) -> void:
	CZ.dica(ui, "ENTER  AVANÇA    ESC  PULA")
	if completo and fmod(t, 0.7) < 0.45:   # setinha de "continua" no canto da folha
		for i in 5: _r(x - 16 + i, y - 9 + i, 9 - i * 2, 1, CZ.AMA)

func _desenhar_narra(p: Dictionary) -> void:
	var rid: String = p.get("retrato", "")
	var bx := 22; var bw := W - 44
	if rid != "":
		bx = 126; bw = W - bx - 16
	var linhas := _quebrar(p.get("texto", ""), bw - 28)
	var passo := 15 if linhas.size() <= 9 else 13
	var alto := linhas.size() * passo
	# a folha cresce com o texto (o cenário escurecido continua aparecendo em volta)
	var bh := maxi(alto + 26, 106 if rid != "" else 0)
	var by := clampi(156 - bh / 2, 66, 252 - bh)
	if rid != "": _retrato_grande(rid, 14, clampi(by, 66, 146), false, true)
	_folha(bx, by, bw, bh)
	_escrever(linhas, bx + 14, by + bh / 2 - alto / 2 + 12, passo, int(letras))
	var tit: String = p.get("titulo", "")
	var rei := tit == "O REI SEM COROA"
	if tit != "": _cabecalho(10, tit, rei)
	var sub: String = p.get("sub", "")
	if sub != "": CZ.etiqueta(ui, CZ.P, W / 2, 48, sub, CZ.AMA, CZ.TINTA, 0, 8)
	_dica(letras >= _total_letras(), bx + bw, by + bh)

func _desenhar_fala(p: Dictionary) -> void:
	var esq: String = p["esq"]; var dir: String = p["dir"]; var quem: String = p["quem"]
	_escada()
	CZ.etiqueta(ui, CZ.M, W / 2, 35, p.get("titulo", ""), CZ.TINTA, CZ.AMA, 0, 12)
	# os dois retratos, um de frente para o outro, e o VS no meio
	_retrato_grande(esq, 14, 48, false, quem == esq)
	_retrato_grande(dir, W - 14 - 102, 48, true, quem == dir)
	CZ.letras(ui, W / 2 - CZ.larg_letras("VS"), 82, "VS", CZ.OSSO, CZ.TINTA, 1.0, PackedInt32Array(), 2)
	for lado in 2:
		var id := esq if lado == 0 else dir
		var x := 14 if lado == 0 else W - 14; var anc := -1 if lado == 0 else 1
		var nome := _nome(id)
		CZ.faixa(ui, 0 if lado == 0 else W - 24 - CZ.larg(CZ.G, nome), 156, CZ.larg(CZ.G, nome) + 24, 33, CZ.TINTA, 9 if lado == 0 else -9)
		CZ.txt(ui, CZ.G, x, 175, nome, CZ.OSSO if quem == id else CZ.CINZA, anc)
		CZ.txt(ui, CZ.P, x, 185, _titulo_de(id).to_upper(), CZ.AMA if quem == id else CZ.CINZA, anc, CZ.TINTA, 2)
	# folha da fala com a etiqueta de quem fala, do lado dele
	var linhas := _quebrar("\u201c" + String(p.get("texto", "")) + "\u201d", W - 20 - 28)
	var by := 201; var bh := 54
	_folha(10, by, W - 24, bh)
	CZ.etiqueta(ui, CZ.M, 20 if quem == esq else W - 24, by - 9, _nome(quem), CZ.TINTA if quem == MH.jogador else CZ.OSSO, _cor(quem), -1 if quem == esq else 1, 6)
	_escrever(linhas, 24, by + (24 if linhas.size() < 3 else 21), 14, int(letras))
	_dica(letras >= _total_letras(), W - 14, by + bh)

## escada do arcade: os 7 adversários; vencidos riscados, o atual em amarelo, o Rei escondido até chegar
func _escada() -> void:
	var n := MH.total()
	var cel := 24; var passo := 28
	var x0 := W / 2 - (n * passo - (passo - cel)) / 2
	var y := 5
	_r(0, 0, W, 34, CZ.TINTA)
	for i in n:
		var id: String = MH.rivais[i]
		var x := x0 + i * passo
		var atual := i == MH.luta
		var oculto := id == MH.CHEFE and i > MH.luta
		if atual: _r(x - 2, y - 2, cel + 4, cel + 4, CZ.AMA if fmod(t, 0.5) < 0.33 else CZ.OSSO)
		_r(x, y, cel, cel, (_cor(id) if id != MH.jogador else CZ.CRISTAL) if atual or oculto else CZ.TINTA2)
		var mod := Color.WHITE
		if i < MH.luta: mod = Color(0.4, 0.38, 0.38)
		elif i > MH.luta: mod = Color(0.75, 0.72, 0.72)
		var rt := MH.retrato(id, 24, _roupa(id))
		if oculto: CZ.txt(ui, CZ.G, x + cel / 2, y + 19, "?", CZ.OSSO, 0)
		elif rt: ui.draw_texture(rt, Vector2(x, y), mod)
		if i < MH.luta:   # riscado: vencido
			for k in cel: _r(x + k, y + clampi(k - 1, 0, cel - 3), 1, 3, CZ.VERM); _r(x + cel - 1 - k, y + clampi(k - 1, 0, cel - 3), 1, 3, CZ.VERM)

func _desenhar_fim(_p: Dictionary) -> void:
	var tx: Dictionary = MH.texto().get("telas", {})
	var j := MH.jogador
	CZ.tira(ui, 74, 50, 104, 0, Color.WHITE, 20.0)
	var des := CZ.desenho(j, "fim", _roupa(j))   # sem desenho, usa o retrato ampliado
	if des: ui.draw_texture(des, Vector2.ZERO)
	else: CZ.retrato(ui, MH.retrato(j, 96, _roupa(j)), 24, 4, Rect2(0, 0, 96, 80), 2)
	var fim := String(tx.get("fim", "FIM"))
	CZ.letras(ui, 338 - CZ.larg_letras(fim), 82, fim, CZ.TINTA, Color(0, 0, 0, 0), 1.0, PackedInt32Array(), 2)
	CZ.chao(ui, 196)
	CZ.txt(ui, CZ.G, W / 2, 212, String(tx.get("agradecimento", "OBRIGADO POR JOGAR")), CZ.OSSO, 0)
	CZ.txt(ui, CZ.P, W / 2, 228, "%s VENCEU O REI SEM COROA" % _nome(j), CZ.AMA, 0)
	var cont := "SEM USAR CONTINUAÇÕES!" if MH.continuacoes == 0 else "CONTINUAÇÕES USADAS: %d" % MH.continuacoes
	CZ.txt(ui, CZ.P, W / 2, 240, cont, CZ.CINZA, 0)
	if fmod(t, 1.0) < 0.7: CZ.txt(ui, CZ.P, W / 2, 258, "ENTER  VOLTA AO TÍTULO", CZ.OSSO, 0)

func _desenhar_continuar() -> void:
	var tx: Dictionary = MH.texto().get("telas", {})
	_cabecalho(12, String(tx.get("continuar", "CONTINUAR?")))
	var j := MH.jogador; var op := MH.adversario()
	_retrato_grande(j, 40, 66, false, fmod(t, 1.0) < 0.5)
	_retrato_grande(op, W - 40 - 102, 66, true, true)
	# contagem regressiva gigante, que salta a cada segundo
	var n := clampi(9 - int(t_cont / 1.1), 0, 9)
	var salta := int(6.0 * maxf(0.0, 1.0 - fmod(t_cont, 1.1) / 0.12))
	var s := str(n)
	CZ.letras(ui, W / 2 - CZ.larg_letras(s) * 3 / 2, 76 - salta, s, CZ.AMA if n > 3 else CZ.VERM, CZ.TINTA, 1.0, PackedInt32Array(), 3)
	CZ.etiqueta(ui, CZ.M, W / 2, 180, "CONTRA " + _nome(op), CZ.OSSO, CZ.TINTA, 0, 10)
	CZ.faixa(ui, 114 + 3, 211, 244, 20, CZ.TINTA, 8); CZ.faixa(ui, 114, 208, 244, 20, CZ.AMA, 8)
	CZ.txt(ui, CZ.M, W / 2, 223, "ENTER  LUTAR DE NOVO", CZ.TINTA, 0)
	CZ.dica(ui, "ESC  DESISTIR")

func _desenhar_fim_de_jogo() -> void:
	var tx: Dictionary = MH.texto().get("telas", {})
	_cabecalho(112, String(tx.get("fim_de_jogo", "FIM DE JOGO")))
	CZ.etiqueta(ui, CZ.P, W / 2, 158, "O REI SEM COROA CONTINUA DORMINDO... POR ENQUANTO.", CZ.AMA, CZ.TINTA, 0, 8)

# ---------------------------------------------------------------- captura (teste)
func _capturar() -> void:
	if captura == "" or t < t_captura: return
	var img := get_viewport().get_texture().get_image()
	if img.get_width() <= 480: img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
	img.save_png(captura)
	captura = ""
	get_tree().quit()
