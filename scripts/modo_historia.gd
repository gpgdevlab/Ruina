extends RefCounted
## Modo HISTÓRIA (arcade): estado que atravessa as cenas título → historia → main → historia ...
## O jogador escolhe um lutador e enfrenta 6 rivais sorteados sem repetir, um em cada planeta (a CPU fica mais forte a
## cada luta; numa delas o lugar do rival é de um chefe secundário) e, no fim, SOLENNAR, o Rei Sem Coroa (não jogável). Perdeu: tela de CONTINUAR? e revanche na mesma luta.
## Os textos (prólogo, motivos, falas, finais) vêm de res://data/historia.json.
##
## Uso pelos arquivos existentes (diffs pequenos; carregado com preload, sem class_name):
##   titulo.gd  ModoHistoria.ativo = false no _ready; ModoHistoria.iniciar(id) e troca para CENA.
##   main.gd    ModoHistoria.preparar_luta(self) antes do 1º round (dificuldade, vida do chefe, placa da luta);
##              no fim da partida ModoHistoria.fim_de_luta(venceu) e troca para CENA.
##   cpu.gd     var ritmo (multiplica a pressa entre decisões e golpes).
## O id do chefe é "SOLENNAR" (chave de Personagens.DADOS; arquivos em minúsculas: assets/solennar/...).
## Se a folha dele ainda não existir, Personagens.folha usa uma folha tingida; o retrato tem um substituto
## desenhado aqui (retrato()).

const CHEFE := "SOLENNAR"
const N_RIVAIS := 6
const CENA := "res://scenes/historia.tscn"
const ARQ_TEXTO := "res://data/historia.json"
const VIDA_CHEFE := 1400.0
const ULTIMO_MUNDO := "ruina"      # a viagem termina nas ruínas, onde está o Rei
const PALCO_CHEFE := "coracao"

static var ativo := false
static var jogador := "YSOLDE"
static var rivais: Array = []      # 6 ids sorteados + CHEFE no fim
static var viagem: Array = []      # por luta: {"mundo", "palco", "sinal"} (sem o chefe)
static var luta := 0               # índice da luta atual em rivais
static var etapa := "prologo"      # prologo, luta (falas antes da luta), continuar, final
static var continuacoes := 0
static var _txt := {}

## começa uma partida nova do modo história com o lutador escolhido
static func iniciar(id: String, semente := -1) -> void:
	ativo = true
	jogador = id
	luta = 0
	continuacoes = 0
	etapa = "prologo"
	Skins.p2 = 0   # rival de roupa normal: a skin que sobrou do versus não passa para os sete
	var rng := RandomNumberGenerator.new()
	if semente >= 0: rng.seed = semente
	else: rng.randomize()
	var pool: Array = []
	for k in Personagens.ORDEM:
		if k != id: pool.append(k)
	# embaralha (Fisher-Yates com o rng próprio, para o teste com semente ser reproduzível)
	for i in range(pool.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp = pool[i]; pool[i] = pool[j]; pool[j] = tmp
	rivais = pool.slice(0, N_RIVAIS)
	_tracar_viagem(rng)
	_por_secundario(rng)
	rivais.append(CHEFE)

## Chefes secundários: quem tem "chefe_em" (o palco dele) em Personagens.DADOS. São só adversários; ver dados_vigia.gd
static func secundarios() -> Array:
	return Personagens.DADOS.keys().filter(func(k): return Personagens.DADOS[k].get("chefe_em", "") != "")

static func eh_secundario() -> bool:
	return adversario() in secundarios()

## um deles, sorteado, toma a luta do planeta onde mora: a viagem continua com sete lutas
static func _por_secundario(rng: RandomNumberGenerator) -> void:
	var l := secundarios()
	if l.is_empty() or viagem.is_empty(): return
	var quem: String = l[rng.randi_range(0, l.size() - 1)]; var palco: String = Personagens.DADOS[quem]["chefe_em"]
	var mundo := Planetas.nome_do(palco)
	for i in viagem.size():
		if viagem[i]["mundo"] != mundo: continue
		rivais[i] = quem; viagem[i]["palco"] = palco
		var sinais: Array = texto().get("sinais", {}).get(palco, [])
		if not sinais.is_empty(): viagem[i]["sinal"] = sinais[rng.randi_range(0, sinais.size() - 1)]

## um planeta por luta, com as ruínas por último. Quem tem "casa" na história luta lá; os outros caem onde sobrar
static func _tracar_viagem(rng: RandomNumberGenerator) -> void:
	viagem = []
	var mundos: Array = Planetas.todos().filter(func(m): return _palcos_de(m).size() > 0)
	if mundos.size() < N_RIVAIS: return   # faltou planeta: palco_da_luta gira pela lista
	for i in range(mundos.size() - 1, 0, -1):
		var j := rng.randi_range(0, i)
		var tmp = mundos[i]; mundos[i] = mundos[j]; mundos[j] = tmp
	var fim: Array = mundos.filter(func(m): return m["id"] == ULTIMO_MUNDO)
	mundos = (mundos.filter(func(m): return m["id"] != ULTIMO_MUNDO)).slice(0, N_RIVAIS - fim.size()) + fim
	var soltos := rivais.duplicate()
	var ordem := []
	for m in mundos:   # primeiro quem é de lá
		var palcos := _palcos_de(m)
		var dono := ""
		for r in soltos:
			if dados_lutador(r).get("casa", "") in palcos: dono = r; break
		soltos.erase(dono); ordem.append(dono)
		var palco: String = dados_lutador(dono).get("casa", "") if dono != "" else palcos[rng.randi_range(0, palcos.size() - 1)]
		var tx: Dictionary = texto().get("sinais", {})   # o do palco, se ele tiver o seu; senão um dos do planeta
		var sinais: Array = tx.get(palco, tx.get(m["id"], []))
		viagem.append({"mundo": m["nome"], "palco": palco,
			"sinal": sinais[rng.randi_range(0, sinais.size() - 1)] if not sinais.is_empty() else ""})
	for i in ordem.size():
		if ordem[i] == "": ordem[i] = soltos.pop_front()
	rivais = ordem

static func _palcos_de(mundo: Dictionary) -> Array:
	return mundo["lugares"].map(func(l): return l["id"]).filter(func(id): return id != PALCO_CHEFE)

## mundo, palco e sinal da luta atual ({} no chefe)
static func parada() -> Dictionary:
	return viagem[luta] if luta < viagem.size() and not eh_chefe() else {}

static func total() -> int:
	return rivais.size()

static func adversario() -> String:
	if rivais.is_empty(): return CHEFE
	return rivais[clampi(luta, 0, rivais.size() - 1)]

## Palco da luta atual: o chefe sempre no Coração do Cristal (se existir); as outras seguem a viagem, que não muda na
## revanche. Sem viagem (faltou planeta no arquivo), giram pela lista de palcos.
static func palco_da_luta() -> String:
	var l: Array = Cenarios.ids()
	if l.is_empty(): return "santuario"
	if eh_chefe(): return PALCO_CHEFE if PALCO_CHEFE in l else "santuario"
	if luta < viagem.size(): return viagem[luta]["palco"]
	l.erase(PALCO_CHEFE)
	if l.is_empty(): return "santuario"
	var semente := 0
	for c in jogador: semente += c.unicode_at(0)
	return l[(luta + semente) % l.size()]

static func eh_chefe() -> bool:
	return adversario() == CHEFE

## 0 na primeira luta, 1 na última (o chefe)
static func nivel() -> float:
	return clampf(float(luta) / float(maxi(1, total() - 1)), 0.0, 1.0)

## o main chama no fim da partida (melhor de 3)
static func fim_de_luta(venceu: bool) -> void:
	if venceu:
		luta += 1
		etapa = "final" if luta >= total() else "luta"
	else:
		continuacoes += 1
		etapa = "continuar"

static func texto() -> Dictionary:
	if _txt.is_empty():
		var s := FileAccess.get_file_as_string(ARQ_TEXTO)
		var d = JSON.parse_string(s) if s != "" else null
		_txt = d if d is Dictionary else {}
		if _txt.is_empty(): push_error("ModoHistoria: não consegui ler " + ARQ_TEXTO)
	return _txt

## textos do lutador; "skins" troca só os que mudam com a roupa (o animal do VARKO)
static func dados_lutador(id: String, roupa := "normal") -> Dictionary:
	var d: Dictionary = texto().get("lutadores", {}).get(id, {})
	return d.merged(d.get("skins", {}).get(roupa, {}), true)

## fala de rivalidade entre os dois (ordem [quem fala primeiro, fala, quem responde, fala]) ou []
static func rivalidade(a: String, b: String) -> Array:
	for r in texto().get("rivalidades", []):
		if r["a"] == a and r["b"] == b: return [a, r["fala_a"], b, r["fala_b"]]
		if r["a"] == b and r["b"] == a: return [b, r["fala_a"], a, r["fala_b"]]
	return []

# ---------------------------------------------------------------- luta
## Dificuldade da CPU pela luta: 1ª luta lenta e pouco reativa; chefe agressivo e rápido.
static func dificuldade(ia: Object, chefe: bool) -> void:
	if ia == null: return
	var n := nivel()
	var ag := lerpf(0.38, 0.74, n); var re := lerpf(0.2, 0.66, n); var ri := lerpf(0.78, 1.4, n)
	if chefe:
		ag = 0.82; re = 0.78; ri = 1.55
	ia.set("agressividade", ag)
	ia.set("reacao", re)
	if "ritmo" in ia: ia.set("ritmo", ri)

## chamado pelo main.gd depois de montar os lutadores e antes do 1º round
static func preparar_luta(main: Node) -> void:
	if not ativo: return
	var p2 = main.get("p2")
	var chefe := eh_chefe()
	if p2:
		dificuldade(p2.get("ia"), chefe)
		if chefe: p2.set("vida_max", VIDA_CHEFE)
		elif eh_secundario():   # um degrau acima do rival daquela altura da viagem; no começo ele também tem menos vida
			var ia = p2.get("ia"); p2.set("vida_max", roundf(float(p2.get("vida_max")) * lerpf(0.85, 1.0, nivel())))
			if ia: ia.set("agressividade", ia.agressividade + 0.05); ia.set("reacao", ia.reacao + 0.08); ia.set("ritmo", ia.ritmo + 0.08)
	var cl := CanvasLayer.new(); cl.layer = 11; cl.name = "PlacaHistoria"
	main.add_child(cl)
	var placa := Placa.new()
	placa.texto = "REI SEM COROA" if chefe else "LUTA %d DE %d" % [luta + 1, total()]
	placa.chefe = chefe or eh_secundario()
	cl.add_child(placa)

## plaquinha sob o relógio: "LUTA 3 DE 7" (ou "REI SEM COROA" na luta final)
class Placa extends Control:
	const CZ := preload("res://scripts/cartaz.gd")
	var texto := ""
	var chefe := false
	func _ready() -> void:
		set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	func _draw() -> void:
		CZ.etiqueta(self, CZ.P, 239, 44, texto, CZ.OSSO if chefe else CZ.TINTA, CZ.ROXO if chefe else CZ.AMA, 0, 5)

# ---------------------------------------------------------------- retratos
static var _ret := {}

## retrato do lutador (assets/retratos ou o substituto da HUD); o do chefe, enquanto o arquivo dele não existe,
## é desenhado aqui: busto de obsidiana rachada, máscara lisa e a coroa de estilhaços com o vão no meio.
static func retrato(id: String, n: int, skin := "normal") -> Texture2D:
	var k := "%s_%s_%d" % [id, skin, n]
	if _ret.has(k): return _ret[k]
	var p := "res://assets/retratos/%s_%d.png" % [id.to_lower(), n]
	var tex: Texture2D = null
	if skin == "normal" and ResourceLoader.exists(p): tex = load(p)
	elif id == CHEFE: tex = ImageTexture.create_from_image(_busto_chefe(n))
	else: tex = load("res://scripts/hud.gd").carregar_retrato(id, n, skin)
	_ret[k] = tex
	return tex

static func _busto_chefe(n: int) -> Image:
	var s := 48
	var img := Image.create(s, s, false, Image.FORMAT_RGBA8)
	var tinta := Color8(8, 6, 16); var obs := Color8(20, 20, 38); var obs2 := Color8(34, 34, 60)
	var obs3 := Color8(56, 54, 92); var vio := Color8(150, 90, 255); var vio2 := Color8(226, 196, 255)
	var ouro := Color8(150, 112, 44)
	# manto (ombros largos que descem em fumaça petrificada)
	for y in range(30, s):
		var meia := 14 + (y - 30) * 2 / 3
		for x in range(24 - meia, 24 + meia):
			if x < 0 or x >= s: continue
			var c := obs if (x + y / 3) % 7 != 0 else tinta
			if x == 24 - meia or x == 24 + meia - 1: c = tinta
			img.set_pixel(x, y, c)
	# fio dourado velho no manto
	for y in range(34, s):
		var x := 15 - (y - 34) / 3
		if x >= 0: img.set_pixel(x, y, ouro)
	# pescoço e máscara lisa sem rosto (oval)
	for y in range(26, 32):
		for x in range(20, 28): img.set_pixel(x, y, obs)
	for y in range(9, 30):
		for x in range(14, 34):
			var dx := (x - 23.5) / 9.5; var dy := (y - 19.5) / 10.5
			var d := dx * dx + dy * dy
			if d <= 1.0:
				var c := obs2
				if d > 0.82: c = tinta
				elif dx < -0.25 and dy < 0.1: c = obs3        # luz na face da máscara
				img.set_pixel(x, y, c)
	# rachaduras com luz violeta escorrendo (linhas contínuas que se ramificam)
	var rachas := [
		[[22, 9], [23, 12], [22, 14], [24, 17], [23, 20], [25, 23], [24, 27]],     # atravessa a máscara
		[[24, 17], [27, 18], [29, 21]],                                            # ramo da máscara
		[[19, 33], [21, 36], [20, 39], [23, 42], [22, 46], [23, 47]],              # peito
		[[21, 36], [17, 38], [15, 41]],
		[[29, 32], [30, 35], [33, 37], [32, 41], [34, 44], [34, 47]],
	]
	for r in rachas:
		for i in range(r.size() - 1):
			var a: Vector2 = Vector2(r[i][0], r[i][1]); var b: Vector2 = Vector2(r[i + 1][0], r[i + 1][1])
			var passos := int(maxf(absf(b.x - a.x), absf(b.y - a.y)))
			for k in passos + 1:
				var p := a.lerp(b, float(k) / maxf(1.0, passos)).round()
				img.set_pixel(int(p.x), int(p.y), vio)
				if p.x + 1 < s and img.get_pixel(int(p.x) + 1, int(p.y)) != vio:
					img.set_pixel(int(p.x) + 1, int(p.y), vio.darkened(0.55))   # luz escorrendo para o lado
	for q in [[23, 20], [24, 17], [21, 36], [30, 35]]: img.set_pixel(q[0], q[1], vio2)
	# coroa QUEBRADA: estilhaços flutuando em arco, faltando a peça do meio
	var cacos := [[11, 9, 3], [15, 4, 4], [32, 4, 4], [36, 9, 3], [8, 15, 2], [39, 15, 2]]
	for c in cacos:
		var cx: int = c[0]; var cy: int = c[1]; var h: int = c[2]
		for i in range(-h, h + 1):
			var w := h - absi(i)
			for x in range(cx - w / 2, cx + w / 2 + 1):
				if x >= 0 and x < s and cy + i >= 0 and cy + i < s:
					img.set_pixel(x, cy + i, vio2 if (i < 0 and x <= cx) else vio)
	# brilho fraco no vão onde faltaria a peça central
	img.set_pixel(24, 2, Color8(90, 60, 150)); img.set_pixel(23, 3, Color8(70, 46, 120)); img.set_pixel(24, 4, Color8(70, 46, 120))
	img.resize(n, n, Image.INTERPOLATE_NEAREST)
	return img

# ---------------------------------------------------------------- tela de escolha (lado direito)
## Desenha, no lado direito da tela de escolha, o Rei escondido (só a silhueta respira) e o resumo do modo. Usado por
## titulo.gd, que já pintou o fundo roxo e a fita de tinta (nas mesmas posições do painel do lado 2).
static func desenhar_escolha(ui: CanvasItem, t: float) -> void:
	var CZ = load("res://scripts/cartaz.gd")
	var pulso := 0.35 + 0.2 * sin(t * 2.4)
	CZ.retrato(ui, retrato(CHEFE, 96), 316, 42, Rect2(0, 0, 96, 96), 1, true, Color(pulso * 0.6, pulso * 0.5, pulso, 1.0), 0)
	CZ.txt(ui, CZ.X, 475, 34, "???", CZ.OSSO, 1, CZ.TINTA, 1)
	CZ.etiqueta(ui, CZ.P, 475, 42, "ESPERA NO FIM DA ESCADA", CZ.AMA, CZ.TINTA, 1, 4)
	var linhas := ["6 RIVAIS SORTEADOS, SEM REPETIR", "A CPU FICA MAIS FORTE A CADA LUTA", "PERDEU? CONTINUE NA MESMA LUTA", "NO FIM, O REI SEM COROA"]
	for i in linhas.size():
		CZ.txt(ui, CZ.P, 475, 149 + i * 10, linhas[i], CZ.AMA if i == 3 and fmod(t, 1.2) < 0.8 else CZ.OSSO, 1)
