extends RefCounted
## Especiais de LIMIAR, a porta dourada. O estado do especial em andamento fica em l.ef (zerado a cada uso).
##   Golpe Distante (limiar_distante): uma porta abre na frente do punho e o braço entra até o cotovelo (o shader
##     corpo_limiar corta o que passa do plano); outra porta abre perto do adversário, avisa, e dela sai o punho gigante.
##   Queda do Salto (limiar_queda): ele se desfaz em luz; no alto abre a porta do salto, com uma linha fina de mira no
##     chão; a mira segue, TRAVA um instante, e a luz cai como um disparo, vira coluna no impacto e ele sai de dentro dela.
## É a mesma luz que cai do céu na abertura do Feixe Caído (chegada.gd), em tamanho de golpe: cometa, coluna, anel de
## choque, poeira e faíscas, com a mesma paleta.

const CORPO := preload("res://shaders/corpo_limiar.gdshader")
const PUNHO := "res://assets/limiar/pixel/punho.png"
const PUNHO_V := "res://assets/limiar/pixel/punho_baixo.png"
# tinta + a paleta da luz do Feixe Caído (Chegada.COR de trás para a frente: brasa, cobre, laranja, ouro, ouro claro, creme)
const C := [Color8(30, 12, 26), Color8(154, 58, 20), Color8(200, 90, 28), Color8(236, 138, 44), Color8(255, 190, 88), Color8(255, 231, 160), Color8(255, 251, 232)]
const FUNDO := [Color8(18, 8, 28), Color8(46, 22, 34), Color8(84, 44, 30)]   # o "outro lado" da porta
const PORTA_RY := 27.0
const SAI := 80.0          # quanto do braço gigante sai da porta (px)
const RAIO_MEIO := 20.0    # meia largura da coluna
const T_CAI := 0.13        # s que a luz leva do céu ao chão

# ================================================================ entrada
static func iniciar(l: Lutador, _vel: float) -> void:
	var ef := l.ef
	if l.mat_flash.shader != CORPO: l.mat_flash.shader = CORPO   # mesmos uniforms do lutador.gdshader + corte e luz
	_corpo(l)
	ef["lado"] = Especiais._lado_op(l)
	if l.ia != null and l.forca_esp == "forte" and l.oponente:   # a CPU varia o lado de onde vem
		var d := absf(l.oponente.position.x - l.position.x)
		if l.esp["tipo"] == "limiar_distante": l.forca_esp = ["fraco", "fraco", "forte", "ambos"].pick_random()
		elif d < 120.0 and randf() < 0.6: l.forca_esp = "fraco"
	if l.esp["tipo"] == "limiar_distante":
		ef["fase"] = "abre"
		Especiais._anim(l, "special", 0.82)
	else:
		ef["fase"] = "recolhe"
		Especiais._anim(l, "limiar_recolhe", 1.3)

## 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	return _distante(l, dt) if l.esp["tipo"] == "limiar_distante" else _queda(l, dt)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(l: Lutador) -> void:
	_corpo(l)
	# apanhou no meio: as portas não somem de uma vez, estalam (os nós em ef.fx são apagados por Especiais._matar_fx)
	for k in ["porta", "saida", "ceu"]:
		var f = l.ef.get(k)
		if f != null and is_instance_valid(f) and l.estado == "especial" and not f.p.get("fecha", false):
			Especiais._fx(l, "limiar_estalo", f.position, 0.22, {})
	l.boneco.vel = 1.0

static func _corpo(l: Lutador, luz := 0.0, corte := 9999.0, cy := 0.0) -> void:
	l.mat_flash.set_shader_parameter("luz", luz)
	l.mat_flash.set_shader_parameter("corte_x", corte)
	l.mat_flash.set_shader_parameter("corte_y", cy)
	l.mat_flash.set_shader_parameter("corte_ry", PORTA_RY + 3.0)

## efeito do especial que fica preso em l.ef (some junto se for interrompido)
static func _no(l: Lutador, nome: String, pos: Vector2, vida: float, p: Dictionary, z := 21, olhando := 0) -> FxEsp.EfeitoCod:
	var f := FxEsp.tocar(Especiais._pai(l), nome, pos, olhando if olhando != 0 else l.olhando, vida, p, z)
	if f: (l.ef.get_or_add("fx", []) as Array).append(f)
	return f

static func _fechar(f, dur := 0.16) -> void:
	if f != null and is_instance_valid(f) and not f.p.get("fecha", false):
		f.p["fecha"] = true; f.p["t_fecha"] = f.t; f.p["dur"] = dur; f.vida = f.t + dur

static func _tremer(l: Lutador, t: float, forca: int) -> void:
	var m = l.main_ref
	if m != null and "tremor" in m:
		m.tremor = maxf(m.tremor, t); m.tremor_forca = maxi(m.tremor_forca, forca)

# ================================================================ GOLPE DISTANTE
static func _distante(l: Lutador, _dt: float) -> int:
	var ef := l.ef
	var T := l.tempo_estado
	var op := l.oponente
	if not ef.has("plano"):   # a porta fica no cotovelo do braço esticado (medido na própria tira)
		var a := l.boneco.anim_de("special")
		var co := Sprites.osso(a, 7.0 / 15.0, l.boneco.fps, "lowerarm_l") * l.ppm
		var pu := Sprites.osso(a, 7.0 / 15.0, l.boneco.fps, "hand_l") * l.ppm
		ef["plano"] = Vector2(roundf(co.x + 4.0), roundf(-(co.y + pu.y) * 0.5))
	var pl: Vector2 = ef["plano"]
	if not ef.has("porta") and T >= 0.06:
		ef["porta"] = _no(l, "limiar_porta", l.position + Vector2(l.olhando * pl.x, pl.y), 9.0, {"ry": PORTA_RY, "rx": 8.0}, 9)
		Som.tocar("ar_forte", -8.0, 0.0)
	if not ef.has("saida") and T >= 0.14: _abrir_saida(l)
	# o braço atravessa o plano: o resto dele some de verdade
	if l.boneco.t >= 3.6 / 15.0: _corpo(l, 0.0, pl.x, pl.y)
	if l.boneco.t >= 5.0 / 15.0 and not ef.get("entrou", false):
		ef["entrou"] = true
		_no(l, "limiar_anel", l.position + Vector2(l.olhando * pl.x, pl.y), 0.25, {"ry": PORTA_RY}, 21)
	match ef["fase"]:
		"abre":
			if l.boneco.t >= 8.0 / 15.0: l.boneco.t_max = 8.0 / 15.0   # braço lá dentro, parado
			if ef.has("saida") and T >= float(ef["t_soco"]):
				ef["fase"] = "soco"; l.ja_acertou = false
				Som.tocar("chegada_salto", -8.0, 0.05)
				_tremer(l, 0.1, 1)
		"soco":
			var s := T - float(ef["t_soco"])
			l.boneco.t_max = 9.5 / 15.0
			var e: float
			if s < 0.08: e = 1.0 - pow(1.0 - s / 0.08, 3.0)
			elif s < 0.26: e = 1.0
			else: e = 1.0 - pow(clampf((s - 0.26) / 0.16, 0.0, 1.0), 2.0)
			if ef.has("e_max") and s < 0.26: e = minf(e, float(ef["e_max"]))   # encostou: para na superfície do corpo
			ef["e"] = e
			var sa = ef["saida"]
			if is_instance_valid(sa): sa.p["e"] = e * SAI
			if s < 0.24 and not l.ja_acertou: _bater_punho(l, e * SAI)
			if s >= 0.42:
				_fechar(sa); _fechar(ef.get("porta"), 0.3)
				ef["fase"] = "volta"; Especiais._solta(l); l.boneco.vel = 0.85
		"volta":
			if l.boneco.t >= 13.0 / 15.0: _corpo(l)
			if Especiais._anim_acabou(l): return 1
	if op == null: return 1
	return 0

## o punho gigante na cor da roupa que ele está usando
static func _punho(l: Lutador, caminho: String) -> Texture2D:
	var roupa := Skins.de(l.jogador, l.personagem)
	if roupa > 0:
		var p := caminho.replace("pixel/", "pixel/skins/%s/" % Skins.opcoes(l.personagem)[roupa][0])
		if ResourceLoader.exists(p): return load(p)
	return load(caminho)

## escolhe de onde o punho sai e TRAVA o lugar: o aviso é a própria porta aberta antes do soco
static func _abrir_saida(l: Lutador) -> void:
	var ef := l.ef
	var op := l.oponente
	var lado: int = ef["lado"]
	var fraco: bool = l.forca_esp == "fraco"
	var alc := float(l.esp["alcance_fraco"] if fraco else l.esp["alcance"])
	var ox := l.position.x + lado * clampf((op.position.x - l.position.x) * lado, 40.0, alc)
	var modo := "frente" if fraco else ("cima" if l.forca_esp == "ambos" else "tras")
	if modo == "tras" and absf(ox + lado * 78.0) > l.limite_x + 12.0: modo = "cima"   # não há espaço atrás dele
	if modo == "frente" and absf(ox - l.position.x) < 136.0: modo = "cima"            # colado: não cabem duas portas no meio
	var y := clampf(op.posicao_osso("spine_03").y + 2.0, -150.0, -40.0)
	var pos: Vector2; var dir: Vector2
	match modo:
		"frente": pos = Vector2(ox - lado * 78.0, y); dir = Vector2(lado, 0)
		"tras": pos = Vector2(ox + lado * 78.0, y); dir = Vector2(-lado, 0)
		_: pos = Vector2(ox, clampf(op.posicao_osso("head").y - 50.0, -182.0, -100.0)); dir = Vector2.DOWN
	ef["pos"] = pos.round(); ef["dir"] = dir; ef["modo"] = modo
	ef["t_soco"] = l.tempo_estado + float(l.esp["aviso_fraco"] if fraco else l.esp["aviso"])
	var p := {"rx": 10.0, "ry": 33.0, "punho": _punho(l, PUNHO), "e": 0.0, "avisa": float(ef["t_soco"]) - l.tempo_estado}
	if modo == "cima": p = {"rx": 34.0, "ry": 9.0, "punho": _punho(l, PUNHO_V), "e": 0.0, "cima": true, "avisa": p["avisa"]}
	ef["saida"] = _no(l, "limiar_saida", pos, 9.0, p, 21, 1 if modo == "cima" else int(dir.x))
	Som.tocar("especial", -9.0, 0.1)

static func _bater_punho(l: Lutador, e: float) -> void:
	if e < 10.0 or not Especiais._op_ok(l): return
	var op := l.oponente
	var pos: Vector2 = l.ef["pos"]; var dir: Vector2 = l.ef["dir"]
	var r := 15.0
	var ct := op.contato_seg(pos + dir * 4.0, pos + dir * maxf(5.0, e - r), r)
	if ct["folga"] >= 0.0: return
	l.ja_acertou = true
	l.ef["e_max"] = clampf((e + 4.0) / SAI, 0.3, 1.0)
	var g := Especiais._g(l)
	if l.ef["modo"] == "cima": g["empurra"] = 90.0
	var de_x := pos.x if l.ef["modo"] != "cima" else l.position.x   # defende-se do lado de onde o punho vem
	var ponto: Vector2 = pos + dir * e
	op.levar(l, g, ponto.lerp(ct["ponto"], 0.5), de_x, "")
	Especiais._fx(l, "limiar_choque", ponto, 0.3, {"dir": dir.angle()}, 1)

# ================================================================ QUEDA DO SALTO
static func _topo(l: Lutador) -> float:
	var m = l.main_ref   # a porta abre logo abaixo do HUD
	if m != null and "camera" in m and m.camera: return clampf(m.camera.position.y - 135.0 + 60.0, -215.0, -160.0)
	return -190.0

static func _alvo(l: Lutador) -> float:
	var ef := l.ef
	var alc := float(l.esp["alcance_fraco"] if l.forca_esp == "fraco" else l.esp["alcance"])
	var x: float = l.oponente.position.x - float(ef["lado"]) * 24.0   # um pouco para o lado de onde ele veio: é onde ele pousa
	x = clampf(x, float(ef["x0"]) - alc, float(ef["x0"]) + alc)
	return clampf(x, -l.limite_x, l.limite_x)

static func _queda(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var T := l.tempo_estado
	if l.oponente == null: return 1
	match ef["fase"]:
		"recolhe":
			_corpo(l, clampf((T - 0.16) / 0.24, 0.0, 1.0))
			if T >= 0.2 and not ef.has("foi"):
				ef["foi"] = true
				Especiais._fx(l, "limiar_partida", Vector2(l.position.x, 0.0), 0.42, {"alt": -_topo(l)})
				Som.tocar("chegada_salto", -10.0, 0.0)
			if T >= 0.4:
				Especiais._sumir(l)
				l.boneco.t_max = l.boneco.t
				ef["fase"] = "mira"; ef["t_f"] = T; ef["x0"] = l.position.x
				ef["alt"] = -_topo(l)
				ef["x"] = _alvo(l)
				ef["ceu"] = _no(l, "limiar_ceu", Vector2(ef["x"], -float(ef["alt"])), 9.0, {"alt": ef["alt"], "trava": -1.0}, 21, 1)
				Som.tocar("especial", -8.0, 0.1)
		"mira":
			var v := (170.0 if l.forca_esp == "fraco" else 330.0) * dt
			ef["x"] = move_toward(float(ef["x"]), _alvo(l), v)
			l.position.x = ef["x"]   # escondido: a câmera e o olhar do adversário já vão para lá
			if is_instance_valid(ef["ceu"]): ef["ceu"].position.x = roundf(ef["x"])
			if T - float(ef["t_f"]) >= float(l.esp["mira_fraco"] if l.forca_esp == "fraco" else l.esp["mira"]):
				ef["fase"] = "trava"; ef["t_f"] = T
				if is_instance_valid(ef["ceu"]): ef["ceu"].p["trava"] = ef["ceu"].t; ef["ceu"].p["dur_t"] = float(l.esp["trava"])
				Som.tocar("menu_mover", -6.0, 0.0)
		"trava":
			if T - float(ef["t_f"]) >= float(l.esp["trava"]):
				ef["fase"] = "raio"; ef["t_f"] = T; l.ja_acertou = false
				ef["cometa"] = _no(l, "limiar_cometa", Vector2(ef["x"], 0.0), T_CAI + 0.02, {"alt": ef["alt"]}, 22, 1)
				if is_instance_valid(ef["ceu"]): ef["ceu"].p["raio"] = true
				Som.tocar("ar_forte", -2.0, 0.0)
		"raio":
			var s := T - float(ef["t_f"]) - T_CAI
			if s < 0.0: return 0
			if not ef.get("chao", false):   # a luz bate: coluna, tremor, anel de choque, poeira
				ef["chao"] = true
				var x := Vector2(ef["x"], 0.0)
				_no(l, "limiar_raio_fundo", x, 0.42, {"alt": ef["alt"]}, 9, 1)
				_no(l, "limiar_raio_frente", x, 0.42, {"alt": ef["alt"]}, 22, 1)
				Especiais._fx(l, "limiar_onda", x, 0.5, {}, 1).z_index = 8
				Especiais._fx(l, "limiar_impacto", x, 0.6, {}, 1)
				Som.tocar("chegada_impacto", -7.0, 0.0); Som.tocar("explosao", -6.0, 0.0)
				_tremer(l, 0.28, 4)
				var m = l.main_ref
				if m != null and m.cenario and m.cenario.has_method("pulsar_runas"): m.cenario.pulsar_runas(1.0)
			_bater_raio(l)
			if l.oculto: _chegar(l)
			var q := clampf(s / 0.12, 0.0, 1.0)
			l.position = Vector2(lerpf(ef["x"], ef["xp"], q), lerpf(-64.0, 0.0, q * q))
			_corpo(l, lerpf(0.75, 0.3, q))
			if q >= 1.0: _pousar(l)
		"pouso":
			_corpo(l, maxf(0.0, 0.3 - (T - float(ef["t_f"])) * 3.0))
			if T - float(ef["t_f"]) >= 0.12: _fechar(ef.get("ceu"), 0.25)
			if Especiais._anim_acabou(l): return 1
	return 0

## o raio acerta quem estiver embaixo (vem de cima, mas "de lado" para a defesa é o lado de onde o Limiar veio)
static func _bater_raio(l: Lutador) -> void:
	if l.ja_acertou or not Especiais._op_ok(l): return
	var op := l.oponente
	var x: float = l.ef["x"]
	var ct := op.contato_seg(Vector2(x, -float(l.ef["alt"])), Vector2(x, -6.0), RAIO_MEIO - 2.0)
	if ct["folga"] >= 0.0: return
	l.ja_acertou = true
	var g := Especiais._g(l, {"projetil": true})   # é um disparo: não congela quem soltou
	op.levar(l, g, ct["ponto"], x if absf(op.position.x - x) > 3.0 else x - float(l.ef["lado"]) * 8.0, "")

## dentro da coluna: reaparece a meia altura, já do lado livre do adversário (nunca em cima dele nem fora da arena)
static func _chegar(l: Lutador) -> void:
	var ef := l.ef
	var op := l.oponente
	var x: float = ef["x"]
	var xp := x
	if absf(op.position.x - x) < 52.0:
		var s := signf(x - op.position.x)
		if s == 0.0: s = -float(ef["lado"])
		xp = op.position.x + s * 52.0
		if absf(xp) > l.limite_x: xp = op.position.x - s * 52.0
	ef["xp"] = clampf(xp, -l.limite_x, l.limite_x)
	Especiais._aparecer(l)
	l.invencivel = true   # só até tocar o chão (limpar() também desfaz)
	l.position = Vector2(x, -64.0)
	Especiais._virar(l)
	Especiais._anim(l, "limiar_queda", 1.0)

static func _pousar(l: Lutador) -> void:
	var ef := l.ef
	ef["fase"] = "pouso"; ef["t_f"] = l.tempo_estado
	l.position = Vector2(ef["xp"], 0.0); l.vel = Vector2.ZERO
	l.invencivel = false
	Especiais._virar(l)
	Especiais._anim(l, "limiar_pouso", 1.15)
	l.pousou.emit(l)
	Som.tocar("queda", -3.0, 0.0)

# ================================================================ CPU
static func vale(_eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if op.estado in ["caido", "levantando", "queda", "nocaute"]: return 0.0
	if e["tipo"] == "limiar_distante":
		if reage != "": return 0.0
		return 0.55 if dist > 100.0 and dist < 280.0 else 0.06
	if reage == "projetil_longe": return 0.75
	if reage != "": return 0.0
	return 0.5 if dist > 115.0 else 0.05

# ================================================================ desenho (nomes "limiar_<efeito>")
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	match nome:
		"limiar_porta": _porta(ci, float(p["rx"]), float(p["ry"]), _abertura(t, p), t)
		"limiar_saida": _saida(ci, t, p)
		"limiar_ceu": _ceu(ci, t, p)
		"limiar_raio_fundo": _raio(ci, t, p, k, false)
		"limiar_raio_frente": _raio(ci, t, p, k, true)
		"limiar_cometa": _cometa(ci, t, p)
		"limiar_onda": _onda(ci, k)
		"limiar_partida": _partida(ci, p, k)
		"limiar_impacto": _impacto(ci, k)
		"limiar_choque": _choque(ci, k, float(p.get("dir", 0.0)))
		"limiar_anel": _losango(ci, Vector2.ZERO, 10.0 + 22.0 * k, 0.5, C[5] if k < 0.4 else C[3], 1)
		"limiar_estalo":
			_losango(ci, Vector2.ZERO, 6.0 + 26.0 * k, 1.0, C[5] if k < 0.4 else C[3], 1)
			for i in 10: _faisca(ci, i, k, 34.0)

## 0..1 com estalo: risco fino primeiro, depois abre; fecha ao contrário
static func _abertura(t: float, p: Dictionary) -> float:
	if p.get("fecha", false): return 1.0 - clampf((t - float(p["t_fecha"])) / maxf(0.01, float(p["dur"])), 0.0, 1.0)
	return clampf(t / 0.14, 0.0, 1.0)

static func _elipse(ci: CanvasItem, rx: float, ry: float, c: Color, dx := 0.0, dy := 0.0) -> void:
	if rx < 0.5 or ry < 0.5: return
	for y in range(-int(ry), int(ry) + 1):
		var w := roundf(rx * sqrt(maxf(0.0, 1.0 - pow(float(y) / (ry + 0.5), 2.0))))
		ci.draw_rect(Rect2(roundf(dx) - w, roundf(dy) + y, w * 2.0 + 1.0, 1.0), c)

## a porta: aro de ouro em degraus em volta de um fundo escuro que gira, com riscos de luz saindo do aro
static func _porta(ci: CanvasItem, rx0: float, ry0: float, a: float, t: float) -> void:
	if a <= 0.0: return
	var deitada := rx0 > ry0
	var f1 := minf(1.0, a * 1.8); var f2 := clampf((a - 0.3) / 0.7, 0.0, 1.0)   # estica o risco, depois abre
	var rx := maxf(1.0, rx0 * (f1 if deitada else f2)); var ry := maxf(1.0, ry0 * (f2 if deitada else f1))
	var pulsa := 1.0 if int(t * 12.0) % 2 == 0 else 0.0
	_elipse(ci, rx + 4.0, ry + 4.0, C[0])
	_elipse(ci, rx + 3.0, ry + 3.0, C[2])
	_elipse(ci, rx + 2.0, ry + 2.0, C[3] if pulsa == 0.0 else C[4])
	_elipse(ci, rx + 1.0, ry + 1.0, C[5])
	_elipse(ci, rx - 1.0, ry - 1.0, C[3])
	_elipse(ci, rx - 2.0, ry - 2.0, FUNDO[2])
	_elipse(ci, rx - 3.0 - pulsa, ry - 3.0 - pulsa, FUNDO[1])
	_elipse(ci, rx * 0.62 - 1.0, ry * 0.7 - 1.0, FUNDO[0])
	if a > 0.6:
		for i in 14:   # pó de luz sugado para o meio, em espiral
			var q := fposmod(FxEsp.h(i) + t * 1.5, 1.0)
			var an := TAU * FxEsp.h(i + 40) + t * 2.5 + q * 2.0
			FxEsp.px(ci, cos(an) * (rx - 2.0) * (1.0 - q), sin(an) * (ry - 2.0) * (1.0 - q), C[5] if i % 3 == 0 else C[3])
	for i in 12:       # riscos saindo do aro, como as cruzes da chegada
		var an := TAU * i / 12.0 + floorf(t * 8.0) * 0.21
		var n := Vector2(cos(an) * (rx + 4.0), sin(an) * (ry + 4.0))
		var d := Vector2(cos(an), sin(an))
		var ln := 2.0 + 6.0 * FxEsp.h(i * 7 + int(t * 10.0))
		FxEsp.lin(ci, n, n + d * ln * a, C[4] if i % 2 == 0 else C[3])

## a porta de saída com o punho gigante: só o que já passou do plano da porta é desenhado
static func _saida(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var a := _abertura(t, p)
	_porta(ci, float(p["rx"]), float(p["ry"]), a, t)
	var e := roundf(float(p.get("e", 0.0)))
	var cima: bool = p.get("cima", false)
	var av := float(p.get("avisa", 0.4))
	if e <= 0.0 and t < av and a >= 1.0:   # aviso: o brilho cresce no meio da porta e uma linha aponta para onde o punho vai
		var q := t / av
		FxEsp.brilho(ci, Vector2.ZERO, 2 + int(q * 8.0), C[4], C[6])
		var ln := int(q * 46.0)
		for i in range(int(t * 60.0) % 4, ln, 4):
			if cima: FxEsp.r(ci, 0, 12 + i, 1, 2, C[4])
			else: FxEsp.r(ci, 12 + i, 0, 2, 1, C[4])
	if e > 0.0:
		var tex: Texture2D = p["punho"]
		var tw := float(tex.get_width()); var th := float(tex.get_height())
		if cima:   # punho para baixo: aparece a parte de baixo da textura
			var v := minf(e, th)
			var x0 := -roundf(tw * 0.5)
			ci.draw_texture_rect_region(tex, Rect2(x0, 0, tw, v), Rect2(0, th - v, tw, v))
			_brilho_corte(ci, true)
		else:
			var v := minf(e, tw)
			var y0 := -roundf(th * 0.5)
			ci.draw_texture_rect_region(tex, Rect2(0, y0, v, th), Rect2(tw - v, 0, v, th))
			_brilho_corte(ci, false)
		if e > 30.0:   # riscos de velocidade
			for i in 5:
				var s := (i - 2) * 15.0 + 4.0
				var l0 := 10.0 + 14.0 * FxEsp.h(i + int(t * 20.0))
				if cima: FxEsp.r(ci, s, l0, 1, e * 0.4, C[4 if i % 2 == 0 else 5])
				else: FxEsp.r(ci, l0, s, e * 0.4, 1, C[4 if i % 2 == 0 else 5])

## a boca da porta por onde o braço passa: filete de luz na frente do corte
static func _brilho_corte(ci: CanvasItem, deitado: bool) -> void:
	var n := 26 if deitado else 25
	for i in range(-n, n + 1):
		var b := 4.0 * sqrt(1.0 - pow(float(i) / (n + 1.0), 2.0))
		if deitado: FxEsp.r(ci, i, roundf(b) - 3.0, 1, 2, C[5]); FxEsp.px(ci, i, roundf(b) - 1.0, C[3])
		else: FxEsp.r(ci, -roundf(b) + 2.0, i, 2, 1, C[5]); FxEsp.px(ci, -roundf(b) + 4.0, i, C[3])

## losango em pixels soltos (|dx| + |dy| = raio), como o clarão da chegada das naves
static func _losango(ci: CanvasItem, c: Vector2, raio: float, ach: float, cor: Color, pula := 0) -> void:
	var n := int(raio * 3.0) + 8
	for j in n:
		if pula > 0 and j % 3 == 0: continue
		var v := Vector2.from_angle(TAU * j / n)
		var d := absf(v.x) + absf(v.y)
		FxEsp.px(ci, c.x + v.x / d * raio, c.y + v.y / d * raio * ach, cor)

static func _faisca(ci: CanvasItem, i: int, k: float, dist: float) -> void:
	var an := TAU * FxEsp.h(i * 3 + 1)
	var d := dist * (0.4 + 0.6 * FxEsp.h(i + 9)) * (1.0 - pow(1.0 - k, 2.0))
	if k > 0.5 + 0.5 * FxEsp.h(i + 60): return
	FxEsp.r(ci, cos(an) * d, sin(an) * d, 2 if k < 0.4 else 1, 2 if k < 0.4 else 1, C[6 if k < 0.3 else (4 if k < 0.65 else 2)])

## porta deitada no céu + linha de mira até o chão; travada, a linha engrossa e os losangos se fecham no ponto
static func _ceu(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var alt := float(p["alt"])
	var a := _abertura(t, p)
	var raio: bool = p.get("raio", false)
	if not raio:
		var tr := float(p.get("trava", -1.0))
		var ln := int(minf(1.0, t / 0.1) * alt)
		if tr < 0.0:
			for y in range(int(t * 90.0) % 6, ln, 6): FxEsp.r(ci, -1, y, 3, 4, C[0]); FxEsp.r(ci, 0, y, 1, 4, C[4])
			_losango(ci, Vector2(0, alt - 1.0), 20.0, 0.28, C[4], 1)
			_losango(ci, Vector2(0, alt - 1.0), 7.0, 0.28, C[5])
		else:
			var q := clampf((t - tr) / maxf(0.01, float(p.get("dur_t", 0.4))), 0.0, 1.0)
			var pisca := int(t * 24.0) % 2 == 0
			FxEsp.r(ci, -1, 0, 3, alt, C[2])
			FxEsp.r(ci, 0, 0, 1, alt, C[6] if pisca else C[4])
			for s in [-1.0, 1.0]:   # as bordas do raio: mostram a largura do que vai cair
				for y in range(int(t * 120.0) % 8, int(alt), 8): FxEsp.r(ci, s * RAIO_MEIO - 1, y, 3, 4, C[0]); FxEsp.r(ci, s * RAIO_MEIO, y, 1, 4, C[4])
			_losango(ci, Vector2(0, alt - 1.0), lerpf(40.0, RAIO_MEIO, q), 0.28, C[5] if pisca else C[4])
			_losango(ci, Vector2(0, alt - 1.0), lerpf(26.0, 8.0, q), 0.28, C[4])
			FxEsp.brilho(ci, Vector2(0, alt - 2.0), 3 + int(q * 5.0), C[4], C[6])
	_porta(ci, 44.0, 9.0, a, t)
	if raio and a > 0.5: _elipse(ci, 30.0, 5.0, C[5])

## o disparo: a mesma luz que cai no Feixe Caído (cabeça branca com coroa pontilhada, cruz e rastro que afina)
static func _cometa(ci: CanvasItem, t: float, p: Dictionary) -> void:
	var alt := float(p["alt"])
	var k := clampf(t / T_CAI, 0.0, 1.0)
	var y := -alt * (1.0 - pow(k, 1.5)) - 6.0
	var r := 7.0 + 4.0 * k
	var rastro := minf(alt + y, 40.0 + 130.0 * k)
	var j := 0.0
	while j < rastro:
		var u := j / maxf(rastro, 1.0)
		var w := lerpf(r, 0.5, pow(u, 0.7))
		var yy := y - j
		FxEsp.r(ci, -w - 2.0, yy, w * 2.0 + 5.0, 2, C[1])
		FxEsp.r(ci, -w, yy, w * 2.0 + 1.0, 2, C[3])
		FxEsp.r(ci, -w * 0.7, yy, w * 1.4 + 1.0, 2, C[4 if u > 0.5 else 5])
		FxEsp.r(ci, -w * 0.35, yy, w * 0.7 + 1.0, 2, C[6])
		if int(j) % 4 == 0 and u < 0.6:
			for s in [-1.0, 1.0]: FxEsp.r(ci, s * (w + 4.0 + 3.0 * FxEsp.h(int(j))), yy, 1, 2, C[3])
		j += 2.0
	_elipse(ci, r + 3.0, r + 3.0, C[1], 0.0, y)
	_elipse(ci, r + 1.0, r + 1.0, C[3], 0.0, y)
	_elipse(ci, r - 1.0, r - 1.0, C[5], 0.0, y)
	_elipse(ci, r * 0.6, r * 0.6, C[6], 0.0, y)
	for s in range(int(r) + 4, int(r) + 16):
		if s % 3 != 0: FxEsp.px(ci, s, y, C[4]); FxEsp.px(ci, -s, y, C[4])

## a coluna do impacto: abre larga e clara e afina até virar um fio; borda de brasa para destacar de fundo claro
static func _raio(ci: CanvasItem, t: float, p: Dictionary, k: float, frente: bool) -> void:
	var alt := float(p["alt"])
	var larg := RAIO_MEIO + 8.0 * maxf(0.0, 1.0 - t / 0.06)
	if k > 0.45: larg *= 1.0 - pow((k - 0.45) / 0.55, 1.4)
	var seed_ := int(t * 30.0)
	if frente:   # na frente dos corpos só riscos finos, para ele aparecer lá dentro
		for i in 7:
			var x := (i - 3) * larg / 3.4 + FxEsp.h(i) * 3.0
			var c := fposmod(FxEsp.h(i + 20) + t * 5.0, 1.0)
			var yy := -alt + c * alt
			if k < 0.85 and larg > 3.0: FxEsp.r(ci, x, yy, 1, minf(34.0, -yy), C[6 if i % 2 == 0 else 4])
		return
	var y := -alt + 4.0
	while y < 0.0:
		var j := int(y / 3.0)
		var w := larg + (2.0 * FxEsp.h(j + seed_) - 1.0)
		if w >= 0.8:
			if (j + seed_) % 2 == 0: FxEsp.r(ci, -w - 5.0, y, 2.0 * w + 11.0, 1, C[2])
			FxEsp.r(ci, -w - 2.0, y, 2.0 * w + 5.0, 3, C[1])
			FxEsp.r(ci, -w, y, 2.0 * w + 1.0, 3, C[3])
			FxEsp.r(ci, -w * 0.84, y, 1.68 * w + 1.0, 3, C[4])
			FxEsp.r(ci, -w * 0.64, y, 1.28 * w + 1.0, 3, C[5])
			if w > 4.0: FxEsp.r(ci, -w * 0.36, y, 0.72 * w + 1.0, 3, C[6])
		y += 3.0

## anel de choque que corre pelo chão (como na abertura do Feixe), por baixo dos lutadores, com poeira na frente da onda
static func _onda(ci: CanvasItem, k: float) -> void:
	var rx := 120.0 * (1.0 - pow(1.0 - k, 2.2)) + 10.0
	var ci_ := clampi(6 - int(k * 6.0), 1, 6)
	var n := int(rx * 2.4)
	for i in n:
		var v := Vector2.from_angle(TAU * i / n)
		FxEsp.r(ci, v.x * rx, v.y * rx * 0.13, 2, 1, C[ci_])
		if i % 2 == 0: FxEsp.px(ci, v.x * rx * 0.82, v.y * rx * 0.107, C[maxi(ci_ - 1, 1)])
		if i % 5 == 0: FxEsp.px(ci, v.x * rx, v.y * rx * 0.13 - 2.0 - 8.0 * k * FxEsp.h(i), C[maxi(ci_ - 2, 1)])

## ele vai embora: o corpo já virou luz; uma coluna sobe, estica e afina (o risco do salto, na vertical)
static func _partida(ci: CanvasItem, p: Dictionary, k: float) -> void:
	var alt := float(p["alt"])
	var sobe := 1.0 - pow(1.0 - clampf(k / 0.6, 0.0, 1.0), 2.0)
	var y0 := -lerpf(60.0, alt + 20.0, sobe)                       # ponta de cima
	var y1 := -lerpf(0.0, alt * 0.9, clampf((k - 0.35) / 0.6, 0.0, 1.0))   # a cauda solta do chão depois
	var w := lerpf(13.0, 1.0, pow(k, 0.6))
	var y := y0
	while y < y1:
		var u := (y - y0) / maxf(1.0, y1 - y0)
		var ww := w * (0.35 + 0.65 * sin(PI * clampf(u * 0.8 + 0.2, 0.0, 1.0)))
		FxEsp.r(ci, -ww - 1.0, y, ww * 2.0 + 3.0, 3, C[3])
		FxEsp.r(ci, -ww * 0.6, y, ww * 1.2 + 1.0, 3, C[5])
		if ww > 3.0: FxEsp.r(ci, -ww * 0.25, y, ww * 0.5 + 1.0, 3, C[6])
		y += 3.0
	for i in 18:   # pedaços do corpo subindo
		var x := (FxEsp.h(i) - 0.5) * 44.0 * (1.0 - k * 0.7)
		var yy := -FxEsp.h(i + 30) * 100.0 - k * (60.0 + 90.0 * FxEsp.h(i + 70))
		if k < 0.5 + 0.5 * FxEsp.h(i + 11): FxEsp.r(ci, x, yy, 2 if i % 3 == 0 else 1, 3, C[4 if i % 2 == 0 else 5])
	_losango(ci, Vector2(0, -1), 8.0 + 30.0 * k, 0.28, C[4] if k < 0.5 else C[2], 1)

## chegada: clarão em losango, cruz de luz, poeira rasteira para os dois lados e estilhaços que sobem e caem
static func _impacto(ci: CanvasItem, k: float) -> void:
	var q := 1.0 - pow(1.0 - k, 2.0)
	if k < 0.3:
		var lr := int(90.0 * (1.0 - k / 0.3))
		FxEsp.r(ci, -lr, -2, lr * 2 + 1, 1, C[5]); FxEsp.r(ci, -lr * 0.6, -3, lr * 1.2 + 1, 3, C[6])
	for i in 14:   # poeira: blocos que correm rente ao chão e murcham
		var s := -1.0 if i % 2 == 0 else 1.0
		var x := s * (12.0 + q * (34.0 + 46.0 * FxEsp.h(i)))
		var tam := (3.0 + 6.0 * FxEsp.h(i + 5)) * sin(PI * clampf(k * 0.85 + 0.15, 0.0, 1.0))
		if tam < 1.0: continue
		var yy := -tam - q * 8.0 * FxEsp.h(i + 8)
		_elipse(ci, tam, tam * 0.6, Color8(112, 78, 56), x, yy)
		_elipse(ci, tam - 1.5, tam * 0.6 - 1.0, Color8(186, 146, 98), x - 0.5, yy - 1.0)
	for i in 16:   # estilhaços de luz
		var s := (FxEsp.h(i + 100) - 0.5) * 2.0
		var vy := 90.0 + 90.0 * FxEsp.h(i + 120)
		var tt := k * 0.6
		var pos := Vector2(s * (14.0 + 150.0 * tt), -vy * tt + 210.0 * tt * tt - 2.0)
		if pos.y > 0.0 or k > 0.95: continue
		var h_ := 4.0 if i % 3 == 0 else 2.0
		FxEsp.lin(ci, pos, pos + Vector2(s * 2.0, h_), C[6 if k < 0.3 else (4 if k < 0.6 else 3)], 2 if i % 4 == 0 and k < 0.5 else 1)
	for s in [-1.0, 1.0]:   # rachaduras acesas no chão
		if k < 0.8:
			var a0 := Vector2(s * 4.0, 1.0)
			var c: Color = C[5] if k < 0.35 else C[2]
			FxEsp.lin(ci, a0, a0 + Vector2(s * 14.0, 2.0), c)
			FxEsp.lin(ci, a0 + Vector2(s * 14.0, 2.0), a0 + Vector2(s * 26.0, 0.0), c)

static func _choque(ci: CanvasItem, k: float, dir: float) -> void:
	if k < 0.35: FxEsp.brilho(ci, Vector2.ZERO, int(20.0 * (1.0 - k / 0.35)), C[5], C[6])
	var r := 8.0 + 26.0 * (1.0 - pow(1.0 - k, 2.0))
	_losango(ci, Vector2.ZERO, r, 1.3, C[6] if k < 0.25 else (C[4] if k < 0.6 else C[2]), 1)
	for i in 12:
		var an := dir + (FxEsp.h(i) - 0.5) * 2.2
		var d := 6.0 + 34.0 * k * (0.5 + FxEsp.h(i + 30))
		if k < 0.6 + 0.4 * FxEsp.h(i + 50): FxEsp.lin(ci, Vector2.from_angle(an) * d, Vector2.from_angle(an) * (d + 5.0 * (1.0 - k)), C[5 if k < 0.4 else 3])
