extends RefCounted
class_name EspOgrum
## (18/12) Os dois especiais do Ogrum, refeitos pelo plano (docs/especiais_reimaginados.txt) e pelos GIFs
## de conceito, julgados na câmera lateral do jogo a 480x270 (lutador com ~110 px).
##   Três Golpes de Forja: a bigorna de pedra sobe do chão até a cintura de quem foi agarrado, três marteladas
##     de cima para baixo com faíscas no topo da bigorna, e a têmpera: jato de vapor que arremessa longe.
##   Pele de Basalto: a pedra sobe dos pés à cabeça (rede de placas com veios de magma que segue o desenho),
##     o golpe bate na pedra, as placas da frente explodem em lascas e ele revida com a cruz de brasa.
## Sem animação nova: as poses saem de quadros que já existem (cross, special, block), segurados com t_max.
## Leve: um nó por efeito, no máximo ~20 pedaços desenhados por efeito, tudo some sozinho.

const MARTELO_T := [0.06, 0.28, 0.50]   # início de cada martelada (s depois de agarrar)
const TEMPERA_T := 0.80                 # têmpera (o jato de vapor)
const BIG_DX := 46.0                    # centro da bigorna, à frente do Ogrum (o oponente fica a 50)
const BIG_ALT := 50.0                   # topo da bigorna: cintura de um lutador de ~110 px
const COR_CALOR := Color(1.0, 0.56, 0.18)
## roupas que trocam a pedra e a lava dos efeitos (as que não estão aqui usam as cores normais)
const PAL_ROUPA := {
	"marmore": {   # mármore de sombra anil emendado com ouro, como o Orbe Remendado
		"basalto": [Color8(53, 61, 98), Color8(107, 115, 153), Color8(158, 164, 196), Color8(210, 212, 232), Color8(255, 255, 255)],
		"magma": [Color8(65, 42, 9), Color8(137, 102, 32), Color8(216, 173, 69), Color8(247, 212, 94), Color8(255, 255, 177)]},
	"forja_apagada": {   # brasa fria
		"magma": [Color8(12, 26, 78), Color8(26, 56, 146), Color8(62, 112, 214), Color8(130, 180, 255), Color8(214, 234, 255)]},
}
static var _cores := {}   # cores da roupa do efeito que está sendo desenhado

# ------------------------------------------------------------------ ajudantes
static func _pai(l: Lutador) -> Node:
	return l.camada_fx if l.camada_fx else l.get_parent()

static func _roupa(l: Lutador) -> String:
	return Skins.opcoes(l.personagem)[Skins.de(l.jogador, l.personagem)][0]

static func tocar(l: Lutador, nome: String, pos: Vector2, vida: float, p: Dictionary = {}, olhando := 0) -> FxOgrum:
	var pai := _pai(l)
	if pai == null: return null
	var e := FxOgrum.new()
	e.nome = nome; e.vida = vida; e.p = p; p["roupa"] = _roupa(l)
	e.position = pos.round(); e.z_index = 21
	e.scale.x = 1.0 if (olhando if olhando != 0 else l.olhando) >= 0 else -1.0
	e.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	pai.add_child(e)
	return e

## segura um quadro de uma ação (quadro i, a 15 qps)
static func _quadro(l: Lutador, acao: String, i: float) -> void:
	var nome := acao if l.boneco.tem(acao) else "special"
	if l.boneco.nome != nome: l.tocar(nome, 1.0, true)
	var t := (i + 0.5) / l.boneco.fps
	l.boneco.t = t; l.boneco.t_max = t

static func _calor(op: Lutador, ligado: bool) -> void:
	if op and op.mat_flash: op.mat_flash.set_shader_parameter("cor", COR_CALOR if ligado else Color(1, 1, 1))

static func _tremer(l: Lutador, t: float, f: int) -> void:
	if l.main_ref:
		l.main_ref.tremor = maxf(l.main_ref.tremor, t); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, f)

# ================================================================== TRÊS GOLPES DE FORJA
## (o começo é o de antes, em Especiais.iniciar: animação special até o quadro do "lancar" = 0,1 s)
static func forja(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var op := l.oponente
	match ef["fase"]:
		"pega":
			if l.boneco.t < l.t_lancar: Especiais.avanca(l, dt, 0.1)
			else:
				var d := absf(op.position.x - l.position.x) if op else 999.0
				var pode: bool = op != null and Especiais._op_ok(l) and d <= float(l.esp.get("alcance", 63.0)) and not op.oculto \
					and op.position.y > -6.0 and op.estado in ["parado", "andando", "agachado", "golpe", "pouso", "defendendo", "atordoado", "preso", "especial"]
				if pode:
					op._ser_agarrado(l)
					op.position.x = l.position.x + l.olhando * 50.0; op._limitar()
					op.tocar("hit_low", 1.0, true); op.boneco.t_max = 0.12   # curvado por cima da bigorna
					_calor(op, true)
					ef["fase"] = "martela"; ef["t_m"] = l.tempo_estado; ef["n"] = 0; ef["sub"] = -1
					ef["bigorna"] = tocar(l, "bigorna", Vector2(l.position.x + l.olhando * BIG_DX, 0), 0.0, {"calor": 0.0, "t_bate": -9.0})
					_tremer(l, 0.1, 1)
				else:
					ef["fase"] = "errou"
					l.boneco.t_max = l.boneco.t
					Especiais._fim(l, float(l.esp.get("parado", 0.6)))
		"martela":
			var tm := l.tempo_estado - float(ef["t_m"])
			var n: int = ef["n"]
			if op == null or op.estado != "agarrado":
				_soltar_bigorna(l); _calor(op, false)
				Especiais._fim(l, 0.2); return 0
			op.position.x = l.position.x + l.olhando * 50.0; op._limitar()
			if n < 3:
				var t0: float = MARTELO_T[n]
				# ergue (cross 6: punho com o bloco acima da cabeça), desce em diagonal (cross 7) e bate (special 9)
				var sub := 0 if tm < t0 + 0.05 else (1 if tm < t0 + 0.09 else 2)
				if tm >= t0 - 0.06 and sub != int(ef["sub"]):
					ef["sub"] = sub
					match sub:
						0: _quadro(l, "special", 6)   # (v3) punho-bigorna acima da cabeça
						1: _quadro(l, "special", 7)   # (v3) desce em diagonal
						2: _martelada(l, op, n)
				if op.estado == "nocaute": _soltar_bigorna(l); _calor(op, false); Especiais._fim(l, 0.3); return 0
			elif tm >= TEMPERA_T - 0.08 and not ef.has("puxou"):
				ef["puxou"] = true
				_quadro(l, "special", 4)   # recua as mãos e baixa a base
			elif tm >= TEMPERA_T:
				_tempera(l, op)
	return 0

static func _martelada(l: Lutador, op: Lutador, n: int) -> void:
	var ef := l.ef
	ef["n"] = n + 1; ef["sub"] = -1
	_quadro(l, "special", 9)
	var topo := Vector2(l.position.x + l.olhando * (BIG_DX + 6.0), -BIG_ALT)
	op.dano_direto(l, 30.0, topo, l.esp.get("esp_id", ""))
	if op.estado == "agarrado":
		op.tocar("hit_low", 1.0, true); op.boneco.t = 0.0; op.boneco.t_max = 0.12
	tocar(l, "faisca_bigorna", topo, 0.42, {"n": n})
	var b = ef.get("bigorna")
	if b != null and is_instance_valid(b):
		b.p["calor"] = float(n + 1); b.p["t_bate"] = b.t
	Som.esp(l, "forja_batida_%d" % (n + 1), 0.0, 0.0)
	_tremer(l, 0.08 + n * 0.03, 1 + int(n == 2))

static func _tempera(l: Lutador, op: Lutador) -> void:
	var ef := l.ef
	ef["n"] = 4
	_calor(op, false)
	op.estado = "parado"; op.agarrado_por = null; op.boneco.t_max = -1.0
	var lado := float(l.olhando)
	var g := Especiais._g(l, {"dano": float(l.esp.get("dano", 150.0)) - 90.0, "derruba": true, "empurra": 160.0, "altura": "medio", "chip": 0.0})
	op.position.y = -4.0   # sai do chão: a queda é um arco (arremesso), não um tombo no lugar
	if not op.receber(l, g, op.posicao_osso("spine_03"), l.position.x): op.position.y = 0.0
	if op.estado == "queda": op.vel = Vector2(lado * 280.0, -260.0)
	var topo := Vector2(l.position.x + l.olhando * BIG_DX, -BIG_ALT)
	tocar(l, "vapor_tempera", topo, 1.15, {})
	var b = ef.get("bigorna")
	if b != null and is_instance_valid(b):
		b.p["calor"] = 4.0; b.p["t_bate"] = b.t; b.p["temperada"] = true
		b.vida = b.t + 1.25   # fica até ela cair longe e então afunda
	ef.erase("bigorna")
	# empurra com as duas mãos (special 6) e segue o special até voltar à guarda (quadros 6-14 quase iguais:
	# o empurrão fica no ar ~0,2 s; 18-22 é a volta). 16 quadros em 0,42 s.
	_quadro(l, "special", 12)   # (v3) empurrão com as duas mãos (12-16)
	l.boneco.t_max = -1.0; l.boneco.vel = 2.5
	Som.esp(l, "forja_solta")
	_tremer(l, 0.18, 2)
	Especiais._fim(l, 0.42)

static func _soltar_bigorna(l: Lutador) -> void:
	var b = l.ef.get("bigorna")
	if b != null and is_instance_valid(b): b.vida = b.t + 0.35
	l.ef.erase("bigorna")

# ================================================================== PELE DE BASALTO
static func armadura_iniciar(l: Lutador) -> void:
	# pisada: base baixa (quadros 0-4 do special) e fica nela, em guarda
	l.tocar("special" if l.boneco.tem("special") else "block", 1.7, true)
	l.boneco.t_max = 4.5 / l.boneco.fps
	l.ef["fase"] = "janela"
	var pele := PeleBasalto.new()
	pele.lutador = l
	pele.pintar(PAL_ROUPA.get(_roupa(l), {}))
	l.boneco.pivo.add_child(pele); LuzEfeitos.acender(pele)
	(l.ef.get_or_add("fx", []) as Array).append(pele)
	l.ef["pele"] = pele
	tocar(l, "pisada", Vector2(l.position.x, 0), 0.45, {})
	_tremer(l, 0.08, 1)

static func armadura(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var pele = ef.get("pele")
	if pele != null and not is_instance_valid(pele): pele = null
	match ef["fase"]:
		"janela":
			if pele: pele.subida = clampf(l.tempo_estado / 0.22, 0.0, 1.0)
			if ef.has("revide"):
				var at: Lutador = ef["revide"]; ef.erase("revide")
				ef["fase"] = "revide"; ef["t_rev"] = l.tempo_estado
				var pt: Vector2 = ef.get("ponto", l.posicao_osso("spine_03") + Vector2(l.olhando * 14, 0))
				if pele: pele.quebrar()
				tocar(l, "baque", pt, 0.2, {})
				tocar(l, "lascas_basalto", Vector2(l.position.x + l.olhando * 10.0, 0), 1.3, {"y0": pt.y})
				# revide na hora: o direto já começa descendo do alto (cross 7) e estica (8-10)
				Especiais._solta(l); l.tocar("cross", 1.0, true); l.boneco.t = 7.0 / l.boneco.fps
				l.ja_acertou = false
				ef["alvo"] = at
			elif l.tempo_estado >= float(l.esp.get("janela", 1.0)):
				if pele: pele.apagar()
				Especiais._fim(l, 0.3)
		"revide":
			var tr := l.tempo_estado - float(ef["t_rev"])
			var op := l.oponente
			# passo curto para o soco alcançar quem chutou de longe
			if tr < 0.07 and op:
				var gap := absf(op.position.x - l.position.x) - 70.0
				if gap > 0.0: l.position.x += l.olhando * minf(gap, 260.0 * dt); l._limitar()
			if tr > 0.06 and tr < 0.27 and Especiais._op_ok(l):
				var g := Especiais._g(l, {"dano": float(l.esp.get("dano", 110.0)), "atordoa": 0.6, "empurra": 230.0, "hitstop": 0.2, "lanca": true})
				if Especiais._bater(l, g, ["hand_r"], 14.0):
					tocar(l, "cruz_forja", l.oponente.posicao_osso("spine_03"), 0.34, {"seguir": l.oponente, "osso": "spine_03"})
					_tremer(l, 0.16, 2)
					ef["joga"] = true
			# o acerto entra no passo do oponente: no quadro seguinte ele já está no ar e é jogado longe
			if ef.get("joga", false) and op and op.estado == "queda":
				ef["joga"] = false
				op.vel = Vector2(float(l.olhando) * 260.0, -250.0)
			if tr >= 0.5: Especiais._fim(l, 0.1)
	return 0

## limpeza (fim, golpe recebido, round novo): tira o calor do oponente; bigorna que ainda segurava alguém afunda
static func limpar(l: Lutador, ef: Dictionary) -> void:
	if l.esp.get("tipo", "") == "forja":
		_calor(l.oponente, false)
		var b = ef.get("bigorna")
		if b != null and is_instance_valid(b): b.vida = b.t + 0.35

# ================================================================== nós
## pele de pedra por cima do quadro atual do Ogrum (mesma textura, mesmo lugar)
class PeleBasalto extends Sprite2D:
	const SH := preload("res://shaders/esp_ogrum_basalto.gdshader")
	var lutador: Lutador
	var subida := 0.0
	var _quebra := -1.0
	var _apaga := -1.0
	var _flash := 0.0
	var _mat: ShaderMaterial
	func _init() -> void:
		centered = false
		texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		_mat = ShaderMaterial.new(); _mat.shader = SH
		material = _mat
	func pintar(cores: Dictionary) -> void:
		var b: Array = cores.get("basalto", []); var m: Array = cores.get("magma", [])
		if b:
			_mat.set_shader_parameter("tinta", b[0].darkened(0.4))
			for i in 4: _mat.set_shader_parameter("pedra%d" % i, b[i + 1])
		if m:
			for i in 4: _mat.set_shader_parameter("magma%d" % i, m[i + 1])
	func quebrar() -> void:
		_quebra = 0.0; _flash = 1.0
	func apagar() -> void:
		_apaga = 0.0
	func _process(dt: float) -> void:
		if lutador == null or not is_instance_valid(lutador): queue_free(); return
		var sp := lutador.boneco.sprite
		if texture != sp.texture:
			texture = sp.texture
			var at := sp.texture as AtlasTexture
			if at:
				var tam := at.atlas.get_size()
				_mat.set_shader_parameter("regiao", Vector4(at.region.position.x / tam.x, at.region.position.y / tam.y,
					(at.region.end.x - 0.5) / tam.x, (at.region.end.y - 0.5) / tam.y))
		offset = sp.offset
		_flash = maxf(0.0, _flash - dt * 10.0)
		_mat.set_shader_parameter("subida", subida)
		_mat.set_shader_parameter("flash", _flash)
		if _quebra >= 0.0:
			_quebra += dt / 0.22
			_mat.set_shader_parameter("quebra", minf(_quebra, 1.0))
			if _quebra >= 1.0: queue_free()
		if _apaga >= 0.0:
			_apaga += dt / 0.25
			_mat.set_shader_parameter("some", minf(_apaga, 1.0))
			if _apaga >= 1.0: queue_free()

## efeito desenhado por código (pixel art), some depois de "vida" s (vida 0 = até alguém mudar)
class FxOgrum extends Node2D:
	var nome := ""
	var t := 0.0
	var vida := 0.5
	var p := {}
	func _process(dt: float) -> void:
		t += dt
		if vida > 0.0 and t >= vida:
			queue_free(); return
		if vida <= 0.0 and t > 4.0:   # segurança: nada fica para sempre
			queue_free(); return
		var s = p.get("seguir")
		if s != null:
			if is_instance_valid(s): position = (s.posicao_osso(p.get("osso", "spine_03")) as Vector2).round()
			else: p.erase("seguir")
		queue_redraw()
	func _draw() -> void:
		EspOgrum.desenhar(self, nome, t, p, vida)

# ================================================================== desenho
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, vida: float) -> void:
	_cores = PAL_ROUPA.get(p.get("roupa", ""), {})
	match nome:
		"bigorna": _bigorna(ci, t, p, vida)
		"faisca_bigorna": _faisca(ci, t, p)
		"vapor_tempera": _vapor(ci, t)
		"pisada": _pisada(ci, t)
		"baque": _baque(ci, t)
		"lascas_basalto": _lascas(ci, t, p)
		"cruz_forja": _cruz(ci, t)

static func _pal(n: String) -> Array:
	return _cores.get(n, FxEsp.PAL[n])

## a bigorna (folha de efeitos, uma por roupa): sobe e afunda cortada na linha do chão; a face vai da pedra ao amarelo com as marteladas
static func _bigorna(ci: CanvasItem, t: float, p: Dictionary, vida: float) -> void:
	var b := _pal("basalto"); var m := _pal("magma")
	var T := FxEsp.T
	var sobe := 1.0 - pow(1.0 - clampf(t / 0.12, 0.0, 1.0), 3.0)
	var afunda := clampf((t - (vida - 0.32)) / 0.32, 0.0, 1.0) if vida > 0.0 else 0.0
	var oy := (1.0 - sobe + afunda * afunda) * (BIG_ALT + 6.0)
	var calor := float(p.get("calor", 0.0))
	var tb := t - float(p.get("t_bate", -9.0))
	var bate := clampf(1.0 - tb / 0.18, 0.0, 1.0)
	# esquenta a cada martelada e esfria devagar; a têmpera apaga
	var aq := clampf(1.0 - tb / 0.5, 0.0, 1.0) if p.get("temperada", false) else clampf(calor / 3.0, 0.0, 1.0) * (0.55 + 0.45 * bate)
	var nome := "bigorna_" + str(p.get("roupa", ""))
	FolhaEsp.quadro(ci, "ogrum", nome if FolhaEsp.tem("ogrum", nome) else "bigorna", roundi(aq * 4.0), Vector2(0, oy), Color.WHITE, -INF, 0.0)
	# calor acima da face logo depois da martelada
	if bate > 0.0 and not p.get("temperada", false):
		for i in 5: FxEsp.px(ci, -14 + i * 7 + int(t * 30.0 + i) % 3, -BIG_ALT + oy - 3 - int(bate * 5.0 * FxEsp.h(i)), m[3])
	# subindo: terra e pedras que saltam e a rachadura no chão
	if t < 0.45:
		var k := t / 0.45
		for i in 8:
			var lado := -1.0 if i % 2 == 0 else 1.0
			var vx := lado * (30.0 + FxEsp.h(i) * 60.0)
			var vy := -(90.0 + FxEsp.h(i + 9) * 90.0)
			var x := lado * 16.0 + vx * t
			var y := minf(0.0, vy * t + 520.0 * t * t)
			var s := 2.0 + float(i % 3)
			FxEsp.r(ci, x - s * 0.5 - 1, y - s - 1, s + 2, s + 2, T)
			FxEsp.r(ci, x - s * 0.5, y - s, s, s, b[3] if i % 3 else b[2])
		for lado in [-1, 1]:
			var a := float(lado) * (20.0 + k * 22.0)
			FxEsp.lin(ci, Vector2(lado * 18, 0), Vector2(a, 1), Color(m[2], 1.0 - k))
			FxEsp.lin(ci, Vector2(a * 0.7, 0), Vector2(a * 0.85, -2), Color(m[3], 1.0 - k))
	# poeira na base enquanto afunda
	if afunda > 0.0:
		for i in 6:
			FxEsp.pontilhado(ci, int(-24 + i * 8), int(-3 - FxEsp.h(i) * 3.0 * afunda), 6, 3, Color(b[3], 1.0 - afunda), i)

## faíscas da martelada no topo da bigorna: estrela, anel e fagulhas em arco que caem
static func _faisca(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var m := _pal("magma")
	var T := FxEsp.T
	var n := int(p.get("n", 0))
	var forte := 1.0 + n * 0.2
	if t < 0.1:
		var s := (10.0 + (1.0 - t / 0.1) * 8.0) * forte
		# estrela de 8 pontas em pixels (contorno de tinta para destacar)
		for d in [Vector2(1, 0), Vector2(0, 1), Vector2(0.7, 0.7), Vector2(0.7, -0.7)]:
			var a: Vector2 = d * s * (1.0 if d.x == 0.0 or d.y == 0.0 else 0.6)
			FxEsp.lin(ci, -a, a, T, 3)
		for d in [Vector2(1, 0), Vector2(0, 1), Vector2(0.7, 0.7), Vector2(0.7, -0.7)]:
			var a: Vector2 = d * s * (1.0 if d.x == 0.0 or d.y == 0.0 else 0.6)
			FxEsp.lin(ci, -a, a, m[3])
		FxEsp.r(ci, -2, -2, 5, 5, m[4]); FxEsp.px(ci, 0, 0, Color.WHITE)
	if t < 0.18:
		FxEsp.anel(ci, Vector2.ZERO, 5.0 + t * 90.0, (5.0 + t * 90.0) * 0.45, 10, m[2] if t < 0.09 else m[1])
	# fagulhas: 16 riscos balísticos, para cima e para os lados, que esfriam (amarelo -> laranja -> vermelho)
	for i in 16:
		var ang := -PI * 0.5 + (FxEsp.h(i + n * 17) - 0.5) * 2.9
		var v := (120.0 + FxEsp.h(i + 31 + n) * 170.0) * forte
		var vel := Vector2(cos(ang), sin(ang)) * v
		var g := 420.0
		var tt := t - FxEsp.h(i + 5) * 0.04
		if tt <= 0.0: continue
		var vida_i := 0.22 + FxEsp.h(i + 11) * 0.2
		if tt > vida_i: continue
		var a := vel * tt + Vector2(0, 0.5 * g * tt * tt)
		var t2 := maxf(0.0, tt - 0.05)
		var b := vel * t2 + Vector2(0, 0.5 * g * t2 * t2)
		var kk := tt / vida_i
		var c: Color = m[4] if kk < 0.3 else (m[3] if kk < 0.65 else m[1])
		FxEsp.lin(ci, b, a, c)
		if i % 4 == 0 and kk < 0.5: FxEsp.px(ci, a.x, a.y - 1, Color.WHITE)

## têmpera: clarão branco, jato de vapor para cima e para a frente e cinco nuvens grandes que sobem e somem
static func _vapor(ci: CanvasItem, t: float) -> void:
	var v := _pal("vapor"); var m := _pal("magma")
	var T := FxEsp.T
	if t < 0.12:
		var s := 22.0 * (1.0 - t / 0.12) + 6.0
		for d in [Vector2(1, 0), Vector2(0, 1), Vector2(0.7, 0.7), Vector2(0.7, -0.7)]:
			var a: Vector2 = d * s * (1.0 if d.x == 0.0 or d.y == 0.0 else 0.65)
			FxEsp.lin(ci, -a, a, T, 3)
			FxEsp.lin(ci, -a, a, v[4], 1)
		FxEsp.r(ci, -4, -4, 9, 9, Color.WHITE)
		FxEsp.anel(ci, Vector2.ZERO, s * 1.3, s * 0.6, 12, m[3], 0.0, 2)
	# jato: riscos brancos saindo do topo para cima e para a frente
	if t < 0.3:
		for i in 6:
			var ang := deg_to_rad(-62.0 + (FxEsp.h(i) - 0.5) * 50.0)
			var d := Vector2(cos(ang), sin(ang))
			var a := d * (8.0 + t * 260.0 * (0.7 + FxEsp.h(i + 3) * 0.5))
			var b := a - d * (14.0 + i * 2.0)
			FxEsp.lin(ci, b, a, v[4] if i % 2 else v[3], 2)
	if t < 1.12: FolhaEsp.quadro(ci, "ogrum", "vapor", int(t / 1.15 * 14.0), Vector2.ZERO, Color(1, 1, 1, 0.82))      # a baforada (folha de efeitos)
	# gotas de água quente que caem e brilham
	for i in 6:
		var tt := t - 0.05
		if tt <= 0.0 or tt > 0.6: continue
		var x := (FxEsp.h(i + 40) - 0.3) * 50.0 * tt * 3.0
		var y := -40.0 * tt * (1.0 + FxEsp.h(i)) + 300.0 * tt * tt
		FxEsp.px(ci, x, y, v[4] if i % 2 else m[3])

## pisada: a pedra racha no chão em volta dos pés e salta poeira (início da Pele de Basalto)
static func _pisada(ci: CanvasItem, t: float) -> void:
	var b := _pal("basalto"); var m := _pal("magma")
	var k := t / 0.45
	var a := clampf(1.0 - k, 0.0, 1.0)
	for lado in [-1, 1]:
		var x1 := float(lado) * (14.0 + k * 34.0)
		FxEsp.lin(ci, Vector2(lado * 8, 0), Vector2(x1, 0), Color(m[2], a))
		FxEsp.lin(ci, Vector2(x1 * 0.6, 0), Vector2(x1 * 0.75, -2), Color(m[3], a))
		FxEsp.lin(ci, Vector2(x1 * 0.8, 0), Vector2(x1 * 0.95, 1), Color(m[1], a))
	for i in 8:
		var lado := -1.0 if i % 2 == 0 else 1.0
		var x := lado * (8.0 + (40.0 + FxEsp.h(i) * 40.0) * t)
		var y := minf(0.0, -(60.0 + FxEsp.h(i + 3) * 70.0) * t + 480.0 * t * t)
		FxEsp.r(ci, x - 1, y - 2, 3, 3, FxEsp.T)
		FxEsp.r(ci, x, y - 1, 2, 2, b[3] if i % 2 else m[2])
	if k < 0.6:
		FxEsp.pontilhado(ci, -26, -4, 52, 4, Color(b[3], a * 0.8), int(t * 20.0) % 2)

## o golpe bate na pedra: clarão amarelo no ponto do impacto
static func _baque(ci: CanvasItem, t: float) -> void:
	var m := _pal("magma")
	var k := t / 0.2
	var s := 10.0 + k * 8.0
	for i in 8:
		var a := TAU * i / 8.0 + 0.2
		var d := Vector2(cos(a), sin(a))
		FxEsp.lin(ci, d * s * 0.3, d * s * (1.0 if i % 2 == 0 else 0.6), FxEsp.T, 3)
		FxEsp.lin(ci, d * s * 0.3, d * s * (1.0 if i % 2 == 0 else 0.6), m[4] if k < 0.5 else m[3])
	if k < 0.5:
		FxEsp.r(ci, -3, -3, 7, 7, m[4]); FxEsp.r(ci, -1, -1, 3, 3, Color.WHITE)

## as placas da frente explodem: lascas grandes de pedra com borda de brasa voam para a frente e ficam no chão
static func _lascas(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var b := _pal("basalto"); var m := _pal("magma"); var c2 := _pal("casca")
	var y0 := float(p.get("y0", -60.0))
	var a := clampf(1.0 - (t - 1.0) / 0.3, 0.0, 1.0)
	for i in 14:
		var x := 4.0 + FxEsp.h(i) * 10.0
		var y := minf(y0 + (FxEsp.h(i + 1) - 0.5) * 60.0, -6.0)
		var vx := 60.0 + FxEsp.h(i + 2) * 170.0
		var vy := -60.0 - FxEsp.h(i + 3) * 150.0
		var g := 700.0
		var rot := 6.0 + FxEsp.h(i + 4) * 8.0
		var px_ := x + vx * t
		var py := y + vy * t + 0.5 * g * t * t
		var gira := t * rot
		if py >= 0.0:
			# já no chão: escorrega um pouco e fica deitada
			var tc := (-vy + sqrt(maxf(0.0, vy * vy - 2.0 * g * y))) / g
			px_ = x + vx * tc + vx * 0.25 * minf(t - tc, 0.15)
			py = -1.0
			gira = tc * rot
		var s := 4.5 + FxEsp.h(i + 6) * 3.5
		# lasca triangular (pedra por fora, brasa na face quebrada)
		var pts := PackedVector2Array()
		for j in 3:
			var aj := gira + TAU * j / 3.0 + FxEsp.h(i * 4 + j) * 0.8
			var rj := s * (0.7 + FxEsp.h(i * 3 + j + 50) * 0.5)
			pts.append(Vector2(px_ + cos(aj) * rj, py + sin(aj) * rj * 0.8))
		var cor: Color = c2[3] if i % 3 == 0 else (c2[4] if i % 3 == 1 else b[3])
		cor.a = a
		var brasa: Color = m[2] if i % 2 else m[3]
		brasa.a = a
		FxEsp.poli(ci, pts, cor, Color(FxEsp.T, a))
		FxEsp.lin(ci, pts[0], pts[1], brasa)
		FxEsp.px(ci, (pts[0].x + pts[1].x + pts[2].x) / 3.0, (pts[0].y + pts[1].y + pts[2].y) / 3.0, Color(m[1], a))

## cruz de brasa do revide (só do Ogrum): duas barras de metal em brasa cruzadas, que esfriam
static func _cruz(ci: CanvasItem, t: float) -> void:
	var m := _pal("magma")
	var T := FxEsp.T
	var k := clampf(t / 0.34, 0.0, 1.0)
	var s := 7.0 + minf(1.0, t / 0.05) * 6.0
	var nucleo: Color = Color.WHITE if k < 0.15 else (m[4] if k < 0.4 else m[3])
	var corpo: Color = m[3] if k < 0.3 else (m[2] if k < 0.7 else m[1])
	var a := 1.0 if k < 0.7 else (1.0 - k) / 0.3
	for d in [Vector2(1, 1), Vector2(1, -1)]:
		FxEsp.lin(ci, -d * s, d * s, Color(T, a), 6)
		FxEsp.lin(ci, -d * s, d * s, Color(corpo, a), 4)
		FxEsp.lin(ci, -d * (s - 2), d * (s - 2), Color(nucleo, a), 2)
		# pontas marteladas (cabeça de rebite em losango)
		for e in [-1.0, 1.0]:
			var c: Vector2 = d * s * e
			FxEsp.poli(ci, PackedVector2Array([c + Vector2(0, -3), c + Vector2(3, 0), c + Vector2(0, 3), c + Vector2(-3, 0)]), Color(corpo, a), Color(T, a))
	if k < 0.2:
		FxEsp.r(ci, -3, -3, 7, 7, Color(m[4], 1.0)); FxEsp.r(ci, -1, -1, 3, 3, Color.WHITE)
		FxEsp.anel(ci, Vector2.ZERO, s * 1.5, s * 1.5, 10, m[3], 0.3, 1)
	# brasas que sobem
	for i in 8:
		var ang := TAU * i / 8.0 + 0.4
		var d := (s + 2.0) + t * (40.0 + FxEsp.h(i) * 30.0)
		var q := Vector2(cos(ang) * d, sin(ang) * d * 0.7 - t * 30.0)
		FxEsp.r(ci, q.x, q.y, 2, 2, Color(m[3] if i % 2 else m[4], a))
