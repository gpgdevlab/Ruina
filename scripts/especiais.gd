extends RefCounted
class_name Especiais
## (18/12) Os 24 especiais reimaginados (docs/especiais_reimaginados.txt). O Lutador entra no estado "especial" e,
## para estes tipos, chama Especiais.iniciar / passo / interceptar / limpar. O estado próprio de cada especial
## fica em l.ef (dicionário zerado a cada uso). Objetos que ficam no mundo (grade, semente, cúpula, raízes...)
## são ObjEsp criados por main.criar_objeto; os efeitos desenhados por código são FxEsp.
## Poses: só as animações que já existem no atlas (special, jab, cross, kick_front, kick_round, jump, jump_kick,
## block, crouch...), seguradas com boneco.t_max quando o especial precisa parar numa pose.

## soltam um objeto no quadro "lancar" da animação special
const LANCADORES := ["grade", "semente", "lanterna", "inverno", "duna", "selo", "agulha", "catalisador", "joia", "palavra", "ancora"]
const _EspOdrane := preload("res://scripts/esp_odrane.gd")   # Mergulho e Âncora do Odrane
const EspCalyx = preload("res://scripts/esp_calyx.gd")
const EspYsolde := preload("res://scripts/esp_ysolde.gd")
const CORPO := ["espelho", "armadura", "cupula", "sino", "voo", "forja", "duelo", "mola", "passo", "bolso",
	"mergulho", "nado", "geracoes", "muralha"]

## (20/12) lutadores novos: tipo "<id>_<golpe>" -> scripts/esp_<id>.gd (iniciar, passo, interceptar, limpar, desenhar, vale)
const NOVOS := ["varko", "tisne", "roma", "limiar", "vaelor", "kessa", "nyra", "sael", "cassio", "thor", "hexagor", "kobar", "ilvar", "zahrak", "aster", "tilde", "cambara", "vigia", "colosso", "peregrino", "porteiro", "serpente", "mae"]
static var _esp_novos := {}

static func novo(t: String) -> GDScript:
	var id := t.get_slice("_", 0)
	if not id in NOVOS: return null
	if not _esp_novos.has(id): _esp_novos[id] = load("res://scripts/esp_%s.gd" % id)
	return _esp_novos[id]

static func proprio(e: Dictionary) -> bool:
	var t: String = e.get("tipo", "")
	return t in LANCADORES or t in CORPO or novo(t) != null

# ------------------------------------------------------------------ ajudantes
static func _anim(l: Lutador, nome: String, vel := 1.0) -> void:
	l.tocar(nome if l.boneco.tem(nome) else "special", vel, true)

static func _segura(l: Lutador, nome: String, t: float) -> void:
	_anim(l, nome, 1.0)
	l.boneco.t = t; l.boneco.t_max = t

static func _solta(l: Lutador) -> void:
	l.boneco.t_max = -1.0

static func _pai(l: Lutador) -> Node:
	return l.camada_fx if l.camada_fx else l.get_parent()

static func _fx(l: Lutador, nome: String, pos: Vector2, vida: float, p: Dictionary = {}, olhando := 0) -> FxEsp.EfeitoCod:
	return FxEsp.tocar(_pai(l), nome, pos, olhando if olhando != 0 else l.olhando, vida, p)

static func _seguir(l: Lutador, nome: String, quem: Node2D, osso: String, vida: float, p: Dictionary = {}, desl := Vector2.ZERO) -> FxEsp.EfeitoCod:
	var f := FxEsp.seguir(_pai(l), nome, quem, osso, vida, p, desl)
	if f: (l.ef.get_or_add("fx", []) as Array).append(f)
	return f

static func _g(l: Lutador, extra: Dictionary = {}) -> Dictionary:
	var g := Projetil.golpe_de(l.esp, false)
	g["raio"] = 0.22
	g["hitstop"] = float(l.esp.get("hitstop", 0.16))
	g.merge(extra, true)
	return g

## agarrão de comando: avança até "passo" px enquanto estica o braço, sem entrar no rival. "dura" = tempo até a mão fechar
static func avanca(l: Lutador, dt: float, dura: float) -> void:
	if not l.oponente or absf(l.oponente.position.x - l.position.x) < 46.0: return
	l.position.x += l.olhando * float(l.esp.get("passo", 0.0)) * dt / maxf(dura, 0.02); l._limitar()

static func _op_ok(l: Lutador) -> bool:
	var o := l.oponente
	return o != null and not o.invencivel and o.estado != "nocaute" and l.controle

## acerta com círculos em ossos (uma vez; zere l.ja_acertou para o próximo)
static func _bater(l: Lutador, g: Dictionary, ossos: Array, raio_px := 14.0) -> bool:
	if l.ja_acertou: return false
	var circ := []
	for o in ossos: circ.append([l.posicao_osso(o), raio_px])
	l._acertar_com(g, circ)
	if l.ja_acertou: l.ef["t_acerto"] = l.tempo_estado
	return l.ja_acertou

## alguns quadros depois de acertar: o oponente defendeu? (o acerto no P2 pode entrar no quadro dele)
static func _defendeu(l: Lutador) -> bool:
	return l.oponente != null and l.oponente.estado == "defendendo"

static func _lado_op(l: Lutador) -> int:
	if l.oponente == null: return l.olhando
	var d := l.oponente.position.x - l.position.x
	return l.olhando if absf(d) < 1.0 else (1 if d > 0.0 else -1)

static func _virar(l: Lutador) -> void:
	var n := _lado_op(l)
	if n != l.olhando: l.olhando = n; l.boneco.olhando = n

static func _forca(l: Lutador, fraco, forte, ambos = null):
	if l.forca_esp == "fraco": return fraco
	if l.forca_esp == "ambos" and ambos != null: return ambos
	return forte

## anda no ar com gravidade; devolve true quando toca o chão
static func _fisica_ar(l: Lutador, dt: float, g := 1.0) -> bool:
	l.vel.y += Lutador.GRAVIDADE * g * dt
	l.position += l.vel * dt
	l._limitar()
	if l.position.y >= 0.0 and l.vel.y > 0.0:
		l.position.y = 0.0; l.vel = Vector2.ZERO
		return true
	return false

static func _sumir(l: Lutador) -> void:
	l.oculto = true; l.invencivel = true
	l.boneco.visible = false; l.sombra.visible = false

static func _aparecer(l: Lutador) -> void:
	l.oculto = false; l.invencivel = false
	l.boneco.visible = true; l.sombra.visible = true

static func _fim(l: Lutador, depois: float) -> void:
	l.ef["fase"] = "fim"; l.ef["t_fim"] = l.tempo_estado + depois

# ------------------------------------------------------------------ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var t: String = l.esp.get("tipo", "")
	l.ef["t0"] = 0.0
	l.vel = Vector2.ZERO
	FxForca.carga(l)
	var nv := novo(t)
	if nv: nv.iniciar(l, vel); return
	if t in ["cupula", "sino"]: EspGrael.iniciar(l, t, vel); return
	if t in LANCADORES:
		l.tocar("special", vel, true)
		if l.esp.has("anim"): l.tocar(l.esp["anim"], vel, true)   # (18/12, correção) Amostra Viva: braço estica (jab)
		if t in ["selo", "grade"]: EspYsolde.iniciar(l, vel)
		if l.esp.get("fx_lancar_quando", "lancar") == "inicio": l._fx_lancar()
		l.ef["fase"] = "lanca"
		return
	match t:
		"espelho":
			_segura(l, "block", 0.12)
			l.ef["fase"] = "janela"
			_seguir(l, "vidro", l, "hand_r", float(l.esp.get("janela", 0.5)) + 0.1, {"k": 0.0})   # pende do braço de vidro
		"armadura":
			EspOgrum.armadura_iniciar(l)   # (18/12) Pele de Basalto refeita: scripts/esp_ogrum.gd
		"cupula", "muralha":
			l.tocar("special", vel, true)
			l.ef["fase"] = "lanca"
		"voo":
			EspVespera.voo_iniciar(l)   # (18/12) scripts/esp_vespera.gd
		"forja":
			l.tocar("special", vel, true)
			l.ef["fase"] = "pega"
		"duelo": EspQuillon.iniciar_duelo(l)   # (18/12) florete rubi, mostrador e estocada: scripts/esp_quillon.gd
		"mola": EspQuillon.iniciar_mola(l)
		"passo":
			l.tocar("special", vel, true)
			l.ef["fase"] = "entra"
		"bolso":
			_segura(l, "cross", BOLSO_T_MAO)   # mão estendida (pico do direto), não a defesa
			l.ef["fase"] = "janela"
			var e := {"nome": l.esp.get("nome", ""), "tipo": "bolso", "janela": l.esp.get("janela", 0.5), "mult": l.esp.get("mult", 1.2),
				"esp_id": l.esp.get("esp_id", ""), "dano": 0.0, "anula": false}
			l.ef["obj"] = l.main_ref.criar_objeto(l, e, l.position + Vector2(l.olhando * BOLSO_POS.x, BOLSO_POS.y)) if l.main_ref else null
		"mergulho", "nado":
			if t == "mergulho": _EspOdrane.iniciar(l); return   # Odrane: poça, mãos sob o oponente (esp_odrane.gd)
			_segura(l, "crouch", 0.15)
			l.ef["fase"] = "afunda"
			l.ef["x0"] = l.position.x
			if t == "mergulho": _fx(l, "maos_abismo", Vector2(l.position.x, 0), 0.35, {})
			else: preload("res://scripts/esp_vessra.gd").nado_entra(l)
		"geracoes":
			EspIskra.passo_iniciar(l)   # (18/12) entrada, avanço com ecos e os quatro golpes: scripts/esp_iskra.gd

# ------------------------------------------------------------------ andamento: 1 = acabou
static func passo(l: Lutador, dt: float) -> int:
	var t: String = l.esp.get("tipo", "")
	var ef := l.ef
	if ef.get("fase", "") == "fim":
		# recuperação (punível): segura a última pose até o tempo acabar e, no ar, cai até o chão
		if l.position.y < 0.0 or l.vel.y < 0.0:
			_fisica_ar(l, dt)
			return 0
		return 1 if l.tempo_estado >= float(ef.get("t_fim", 0.0)) else 0
	var nv := novo(t)
	if nv: return nv.passo(l, dt)
	if t == "semente": return EspMorrowen.semente(l, dt)
	if t in LANCADORES: return _lancador(l, dt)
	match t:
		"espelho": return EspCalyx.espelho_passo(l, dt)
		"armadura": return EspOgrum.armadura(l, dt)
		"cupula": return _cupula(l, dt)
		"muralha": return EspMorrowen.muralha(l, dt)
		"sino": return _sino(l, dt)
		"voo": return _voo(l, dt)
		"forja": return EspOgrum.forja(l, dt)
		"duelo": return _duelo(l, dt)
		"mola": return _mola(l, dt)
		"passo": return _passo_ladrao(l, dt)
		"bolso": return _bolso(l, dt)
		"mergulho", "nado": return _subterraneo(l, dt)
		"geracoes": return EspIskra.passo(l, dt)
	return 1

static func _anim_acabou(l: Lutador) -> bool:
	return l.boneco.t >= l.boneco.duracao() or not l.boneco.tocando()

# --- lançadores (Selo, Grade, Semente, Agulha, Catalisador, Lanterna, Joia, Inverno, Âncora, Duna, Palavra)
static func _lancador(l: Lutador, dt: float) -> int:
	var ef := l.ef
	if l.esp.get("tipo", "") == "duna" and preload("res://scripts/esp_vessra.gd").batidas(l, dt): return 0   # Vessra: três batidas antes da onda
	if not l.lancado and l.boneco.t >= l.t_lancar:
		l.lancado = true
		if l.esp.get("fx_lancar_quando", "lancar") == "lancar": l._fx_lancar()
		l.lancou.emit(l, l.esp.get("tipo", ""), l.ponto_saida())
		if l.esp.get("tipo", "") in ["selo", "grade"]: EspYsolde.ao_lancar(l)
	if l.esp.get("tipo", "") == "agulha": EspCalyx.agulha_pose(l)
	# Âncora de Ecos: puxou o oponente? chuta quando ele chega
	if ef.has("chute_em"):
		ef["chute_em"] = float(ef["chute_em"]) - dt
		if float(ef["chute_em"]) <= 0.0:
			ef.erase("chute_em")
			ef["chute"] = true; l.ja_acertou = false
			_solta(l)
			_anim(l, "kick_front", 1.5)
			ef["t_chute"] = l.tempo_estado
	if ef.get("chute", false):
		var tc := l.tempo_estado - float(ef["t_chute"])
		if tc > 0.08 and tc < 0.32 and _op_ok(l):
			var g := _g(l, {"dano": float(l.esp.get("dano_chute", 40.0)), "atordoa": 0.45, "empurra": 170.0, "projetil": false,
				"derruba": bool(l.esp.get("chute_derruba", false))})
			if _bater(l, g, ["foot_r", "foot_l"], 13.0):
				_fx(l, "od_impacto", l.oponente.posicao_osso("spine_03"), 0.36, _EspOdrane.da_roupa(l))
		if tc >= 0.5 or _anim_acabou(l):
			_fim(l, 0.05)
		return 0
	if l.lancado and (_anim_acabou(l) or l.boneco.t >= l.boneco.duracao() - 0.02):
		var obj = l.projetil if l.esp.get("tipo", "") == "ancora" else null
		# a âncora ainda está fora: segura a pose final até ela voltar (ou acertar)
		if obj != null and is_instance_valid(obj) and obj.vivo and obj.fase == "voo" and l.tempo_estado < 1.4:
			l.boneco.t_max = l.boneco.duracao() - 0.01
			return 0
		if ef.has("chute_em"): return 0
		_fim(l, float(l.esp.get("recup_extra", 0.0)))
	return 0

# --- Espelho do Braço (Calyx): vidro na frente; golpe que bate nele volta como cacos (ou revide de perto)
static func _espelho(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var jan := float(l.esp.get("janela", 0.5))
	match ef["fase"]:
		"janela":
			for f in ef.get("fx", []):
				if is_instance_valid(f) and f.nome == "vidro": f.p["k"] = clampf(l.tempo_estado / 0.08, 0.0, 1.0)
			if ef.has("revide"):
				_revide_espelho(l)
			elif l.tempo_estado >= jan:
				_matar_fx(l)
				_fim(l, float(l.esp.get("parado", 0.4)))
		"revide":
			if l.tempo_estado - float(ef["t_rev"]) >= 0.45: _fim(l, 0.1)
	return 0

static func _revide_espelho(l: Lutador) -> void:
	var ef := l.ef
	var at: Lutador = ef["revide"]; ef.erase("revide")
	ef["fase"] = "revide"; ef["t_rev"] = l.tempo_estado
	for f in ef.get("fx", []):
		if is_instance_valid(f) and f.nome == "vidro": f.p["racha"] = true; f.vida = minf(f.vida, f.t + 0.25)
	_solta(l)
	_anim(l, "cross", 1.6)
	var de := l.posicao_osso("spine_03") + Vector2(l.olhando * 16, -4)
	if ef.get("rev_proj", false) or at == null or absf(at.position.x - l.position.x) > 90.0:
		# os cacos voam de volta
		var e := {"nome": l.esp.get("nome", ""), "tipo": "cacos", "slot": "", "altura": "medio", "dano": float(l.esp.get("dano", 100.0)) * 0.8,
			"vel": 300.0, "anula": true, "caixa": [-12, -10, 24, 20], "esp_id": l.esp.get("esp_id", ""), "atordoa": 0.5, "empurra": 150.0}
		if l.main_ref: l.main_ref.criar_objeto(l, e, de, _lado_op(l))
	elif _op_ok(l):
		var g := _g(l, {"dano": float(l.esp.get("dano", 100.0)), "atordoa": 0.55, "empurra": 190.0, "hitstop": 0.18})
		at.levar(l, g, at.posicao_osso("spine_03"), l.position.x, "")
		_fx(l, "cacos", at.posicao_osso("spine_03"), 0.35, {})
	Som.esp(l, "espelho_quebra")

# --- Pele de Basalto (Ogrum): placas de pedra; o primeiro golpe tira metade e ele revida
static func _armadura(l: Lutador, dt: float) -> int:
	var ef := l.ef
	match ef["fase"]:
		"janela":
			for f in ef.get("fx", []):
				if is_instance_valid(f) and f.nome == "basalto": f.p["k"] = clampf(l.tempo_estado / 0.1, 0.0, 1.0)
			if ef.has("revide"):
				var at: Lutador = ef["revide"]; ef.erase("revide")
				ef["fase"] = "revide"; ef["t_rev"] = l.tempo_estado
				_matar_fx(l)
				_fx(l, "lascas", l.posicao_osso("spine_03"), 0.4, {})
				_solta(l); _anim(l, "cross", 1.4); l.ja_acertou = false
			elif l.tempo_estado >= float(l.esp.get("janela", 1.0)):
				_matar_fx(l)
				_fim(l, 0.3)
		"revide":
			var tr := l.tempo_estado - float(ef["t_rev"])
			if tr > 0.06 and tr < 0.3 and _op_ok(l):
				var g := _g(l, {"dano": float(l.esp.get("dano", 110.0)), "atordoa": 0.6, "empurra": 230.0, "hitstop": 0.2})
				if _bater(l, g, ["hand_r", "hand_l"], 16.0):
					_fx(l, "faisca_forja", l.oponente.posicao_osso("spine_03"), 0.3, {})
			if tr >= 0.5: _fim(l, 0.1)
	return 0

static func _pontos_basalto(l: Lutador) -> Array:
	var pts := []
	var rng := RandomNumberGenerator.new(); rng.seed = 77
	for i in 10:
		pts.append(Vector2(rng.randf_range(-16, 18), -lerpf(14.0, 84.0, (i + rng.randf()) / 10.0)))
	return pts

# --- Badalada do Silêncio (Grael): cúpula em volta; quem está dentro é empurrado e fica sem especial
static func _cupula(l: Lutador, dt: float) -> int:
	return EspGrael.cupula(l, dt)

# --- Muralha de Raízes (Morrowen): raízes sobem à frente; pegam quem está no ar
static func _muralha(l: Lutador, dt: float) -> int:
	if not l.lancado and l.boneco.t >= l.t_lancar:
		l.lancado = true
		var e: Dictionary = l.esp.duplicate(); e["tipo"] = "raizes"
		if l.main_ref: l.main_ref.criar_objeto(l, e, Vector2(l.position.x, 0))
		Som.esp(l, "muralha_sobe", 0.0, 0.0)
	if l.lancado and _anim_acabou(l):
		_fim(l, float(l.esp.get("recup_extra", 0.0)))
	return 0

# --- Sino Emborcado (Grael): pulinho, o sino cai em volta dele (invulnerável na descida) e a onda corre no chão
static func _sino(l: Lutador, dt: float) -> int:
	return EspGrael.sino(l, dt)

# --- Voo para a Chama (Vespera): sobe, volta no ar, mergulha em diagonal; acertando, ricocheteia (scripts/esp_vespera.gd)
static func _voo(l: Lutador, dt: float) -> int:
	return EspVespera.voo(l, dt)

# --- Três Golpes de Forja (Ogrum): agarra de perto e martela três vezes na bigorna de brasa
static func _forja(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var op := l.oponente
	match ef["fase"]:
		"pega":
			if l.boneco.t >= l.t_lancar:
				var d := absf(op.position.x - l.position.x) if op else 999.0
				var pode: bool = op != null and _op_ok(l) and d <= float(l.esp.get("alcance", 72.0)) and not op.oculto \
					and op.position.y > -6.0 and op.estado in ["parado", "andando", "agachado", "golpe", "pouso", "defendendo", "atordoado", "preso", "especial"]
				if pode:
					op._ser_agarrado(l)
					op.position.x = l.position.x + l.olhando * 50.0; op._limitar()
					ef["fase"] = "martela"; ef["t_m"] = l.tempo_estado; ef["n"] = 0
					_fx(l, "bigorna", Vector2(l.position.x + l.olhando * 34, 0), 1.05, {})
				else:
					ef["fase"] = "errou"
					l.boneco.t_max = l.boneco.t
					_fim(l, float(l.esp.get("parado", 0.6)))
		"martela":
			var tm := l.tempo_estado - float(ef["t_m"])
			var n: int = ef["n"]
			if op == null or op.estado != "agarrado":
				_fim(l, 0.2); return 0
			op.position.x = l.position.x + l.olhando * 50.0; op._limitar()
			if n < 3 and tm >= 0.14 + n * 0.2:
				ef["n"] = n + 1
				_anim(l, "cross" if n % 2 == 0 else "jab", 1.8)
				var pt := op.posicao_osso("spine_03" if n < 2 else "head")
				op.dano_direto(l, 30.0, pt, l.esp.get("esp_id", ""))
				op.tocar("hit_high", 1.0, true); op.boneco.t_max = 0.1
				_fx(l, "faisca_forja", pt, 0.3, {})
				Som.esp(l, "forja_batida_1")
				if op.estado == "nocaute": _fim(l, 0.3); return 0
			elif n >= 3 and tm >= 0.78:
				_anim(l, "kick_front", 1.4)
				op.estado = "parado"; op.agarrado_por = null; op.boneco.t_max = -1.0
				var g := _g(l, {"dano": float(l.esp.get("dano", 150.0)) - 90.0, "derruba": true, "empurra": 160.0, "altura": "medio", "chip": 0.0})
				op.receber(l, g, op.posicao_osso("spine_03"), l.position.x)
				_fx(l, "vapor", op.posicao_osso("spine_03"), 0.5, {})
				Som.esp(l, "forja_solta")
				_fim(l, 0.35)
	return 0

# --- Saudação, Reverência, Golpe (Quillon): três tempos de esgrima, cada um pede mais um soco
static func _duelo(l: Lutador, dt: float) -> int:
	return EspQuillon.duelo(l, dt)

static func _trocar_fase(l: Lutador, f: String) -> void:
	l.ef["fase"] = f; l.ef["t_f"] = l.tempo_estado; l.ef["marca"] = l._relogio; l.ef["pede"] = false

# --- Mola Real (Quillon): a mola ergue e lança; ele desce com o florete rubi (alto: defenda em pé)
static func _mola(l: Lutador, dt: float) -> int:
	return EspQuillon.mola(l, dt)

# --- Passo do Ladrão (Thallow): vira sombra no chão, surge nas costas e golpeia; acertando, rouba o brilho
static func _passo_ladrao(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var op := l.oponente
	match ef["fase"]:
		"entra":
			_thallow_tentaculos(l)
			if l.boneco.t >= l.t_lancar:
				_sumir(l)
				l.boneco.t_max = maxf(l.t_lancar, l.t_reaparece - 0.02)
				ef["fase"] = "sombra"
				ef["sombra"] = _thallow_sombra(l)
				var lado := float(_lado_op(l))
				var atras := float(l.esp.get("atras", 46.0))
				var x := op.position.x + lado * atras if op else l.position.x + lado * 120.0
				if absf(x) > l.limite_x - 2.0: x = op.position.x - lado * atras
				ef["alvo"] = x
		"sombra":
			var x: float = ef["alvo"]
			var passo := float(l.esp.get("vel_sombra", 300.0)) * dt
			# o oponente pode pisar na sombra com um golpe baixo
			if op and op.estado == "golpe" and op.golpe.get("altura", "") == "baixo" and op.golpe.has("ativo") and not op.ja_acertou:
				var gt: float = op.boneco.t
				if gt >= op.golpe["ativo"][0] and gt <= op.golpe["ativo"][1] and absf(op._ponto_golpe().x - l.position.x) < 22.0:
					op.ja_acertou = true
					_matar_fx(l); _aparecer(l); _solta(l)
					var g := {"nome": op.golpe_nome, "dano": float(op.golpe.get("dano", 50.0)), "atordoa": 0.5, "defesa": 0.3, "empurra": 110.0,
						"altura": "baixo", "hitstop": 0.12, "forca": "forte", "chip": 0.0}
					l.estado = "atordoado"   # sai do especial pelo receber
					l.receber(op, g, l.posicao_osso("pelvis"), op.position.x)
					return 0
			if absf(x - l.position.x) <= passo:
				l.position.x = x
				_matar_fx(l); _aparecer(l)
				_virar(l)
				_solta(l)
				l.boneco.t = l.t_reaparece
				l.ja_acertou = false
				ef["fase"] = "golpe"
				l._fx(l.esp.get("fx_surge", ""), Vector2(l.position.x, 0.0))
			else:
				l.position.x += signf(x - l.position.x) * passo
				l.position.x = clampf(l.position.x, -l.limite_x, l.limite_x)
		"golpe":
			var jan: Array = l.janela_esp
			if l.boneco.t >= jan[0] and l.boneco.t <= jan[1] + 0.05 and _op_ok(l):
				var g := _g(l, {"atordoa": float(l.esp.get("atordoa", 0.5)), "empurra": 140.0})
				_bater(l, g, [l.golpe_esp.get("osso", "hand_r"), "hand_l"], 14.0)
			if l.ja_acertou and not ef.get("checou", false) and l.tempo_estado - float(ef.get("t_acerto", 0.0)) >= 0.034:
				ef["checou"] = true
				if op and op.estado != "defendendo":
					l.bonus_roubo = true
					var de := op.posicao_osso("spine_03")
					var ate := l.posicao_osso("spine_03")
					var f := FxEsp.tocar(_pai(l), "brilho_roubo", de, 1, 0.5, {"ate": ate - de})
					if f: f.scale.x = 1.0
					_thallow_aura(l)
			if _anim_acabou(l): _fim(l, 0.05)
	return 0

# --- Bolso Sem Fundo (Thallow): abre um bolso de sombra; o projétil que cair nele volta mais forte
static func _bolso(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var obj = ef.get("obj")
	var vivo: bool = obj != null and is_instance_valid(obj) and obj.vivo
	var pegou: bool = vivo and obj.engoliu or ef.get("pegou", false)
	if pegou and not ef.get("pegou", false):
		ef["pegou"] = true
		_thallow_bolso_pega(l)
	if ef.get("pegou", false) and not ef.get("empurrou", false) and (not vivo or obj.fase == "fecha"):
		ef["empurrou"] = true
		_thallow_bolso_empurra(l)
	if not vivo:
		_fim(l, 0.12 if ef.get("pegou", false) else float(l.esp.get("parado", 0.4)))
	return 0

# --- (2ª passada) ajudantes do Thallow
const BOLSO_T_MAO := 0.3                   # quadro 4 do "cross": braço da frente estendido à altura do peito
const BOLSO_POS := Vector2(60.0, -64.0)    # o bolso cola na mão estendida (a mão fica a ~55 px à frente, 72 px de altura)

## tentáculos de sombra fechando sobre ele no ponto de partida (um quadro antes do "lancar", como o fx pede)
static func _thallow_tentaculos(l: Lutador) -> void:
	if l.ef.get("tentaculos", false) or l.boneco.t < l.t_lancar - 0.1: return
	l.ef["tentaculos"] = true
	l._fx(l.esp.get("fx_lancar", ""), Vector2(l.position.x, 0.0))

## a sombra que corre presa a ele, desenhada abaixo dos lutadores (passa por baixo dos pés do oponente)
static func _thallow_sombra(l: Lutador) -> FxEsp.EfeitoCod:
	var f := FxEsp.seguir(_pai(l), "sombra_ladrao", l, "", 2.0, {}, Vector2.ZERO, 9)
	if f: (l.ef.get_or_add("fx", []) as Array).append(f)
	return f

## contorno dourado enquanto guarda o brilho (liga quando a centelha chega nele)
static func _thallow_aura(l: Lutador) -> void:
	preload("res://scripts/esp_thallow.gd").ligar_aura(l, 0.4)

## pegou o projétil: recolhe um pouco a mão (quadro 2 do direto) enquanto o bolso incha
static func _thallow_bolso_pega(l: Lutador) -> void:
	l.boneco.t = 0.17; l.boneco.t_max = 0.17

## o bolso cospe: a mão empurra de novo e o direto termina rápido, dentro da recuperação de antes
static func _thallow_bolso_empurra(l: Lutador) -> void:
	l.boneco.t = 0.27; l.boneco.t_max = -1.0
	l.boneco.vel = 1.9

# --- Mergulho no Abismo (Odrane) e Nado na Areia (Vessra): some no chão, anda por baixo e sai jogando para o alto
static func _subterraneo(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var op := l.oponente
	var areia: bool = l.esp.get("tipo", "") == "nado"
	if not areia: return _EspOdrane.passo(l, dt)   # Odrane (esp_odrane.gd); daqui para baixo é só a Vessra
	match ef["fase"]:
		"afunda":
			if areia: preload("res://scripts/esp_vessra.gd").nado_afunda(l)
			if l.tempo_estado >= 0.16:
				_sumir(l)
				ef["fase"] = "viaja"
				var lado := float(_lado_op(l))
				var mx := float(l.esp.get("alcance", 170.0))
				var d := absf(op.position.x - l.position.x) if op else mx
				# para logo antes do oponente (sai colado nele, não dentro dele)
				ef["alvo"] = clampf(l.position.x + lado * clampf(d - 34.0, 0.0, mx), -l.limite_x, l.limite_x)
				ef["rastro"] = _seguir(l, "monte_areia" if areia else "brilho_abismo", l, "", 2.0, {})
		"viaja":
			# segue o oponente por baixo do chão até o alcance total
			var mx2 := float(l.esp.get("alcance", 170.0))
			var anda := absf(l.position.x - float(ef["x0"]))
			if op and op.position.y > -30.0 and anda < mx2:
				var lado2 := 1.0 if op.position.x > l.position.x else -1.0
				var resto := mx2 - anda
				ef["alvo"] = clampf(l.position.x + lado2 * clampf(absf(op.position.x - l.position.x) - 34.0, 0.0, resto), -l.limite_x, l.limite_x)
			var x: float = ef["alvo"]
			var passo := float(l.esp.get("vel", 270.0)) * dt
			if absf(x - l.position.x) <= passo:
				l.position.x = x
				_matar_fx(l); _aparecer(l); _virar(l)
				ef["fase"] = "sai"; ef["t_s"] = l.tempo_estado
				l.ja_acertou = false
				_anim(l, "kick_front" if not areia else "cross", 1.3)
				_fx(l, "leque_areia" if areia else "maos_abismo", Vector2(l.position.x, 0), 0.45, {})
				if areia: preload("res://scripts/esp_vessra.gd").nado_sai(l)   # Vessra sai chutando, não com soco
			else:
				l.position.x += signf(x - l.position.x) * passo
		"sai":
			var ts := l.tempo_estado - float(ef["t_s"])
			if areia: preload("res://scripts/esp_vessra.gd").nado_ar(l, dt)
			if Lutador._dbg_esp and ts < 0.02: print("[sub] d=%.0f op=%s y=%.0f ok=%s" % [absf(op.position.x - l.position.x), op.estado, op.position.y, _op_ok(l)])
			if ts < 0.22 and _op_ok(l) and op.position.y > -40.0 and absf(op.position.x - l.position.x) < 60.0:
				var g := _g(l, {"lanca": true, "hitstop": 0.15, "empurra": 120.0})
				if not l.ja_acertou:
					l.ja_acertou = true
					op.levar(l, g, op.posicao_osso("pelvis"), l.position.x - l.olhando * 30.0, "")
			if ts >= 0.3:
				_segura(l, "crouch", 0.15)
				_fim(l, float(l.esp.get("vulneravel", 0.35)))
	return 0

# --- Passo das Gerações (Iskra): avança e emenda quatro golpes; para se o primeiro não pegar
const GER_ANIMS := ["jab", "cross", "kick_front", "kick_round"]
const GER_OSSOS := [["hand_r", "hand_l"], ["hand_r", "hand_l"], ["foot_r", "foot_l"], ["foot_r", "foot_l"]]

static func _geracoes(l: Lutador, dt: float) -> int:
	var ef := l.ef
	var danos: Array = l.esp.get("danos", [30, 25, 30, 45])
	if ef["fase"] == "corre":
		var k := clampf(l.tempo_estado / 0.16, 0.0, 1.0)
		l.position.x = float(ef["x0"]) + l.olhando * float(l.esp.get("dist", 70.0)) * (1.0 - pow(1.0 - k, 2.0))
		l._limitar()
		if k >= 1.0: _ger_proximo(l)
		return 0
	var i: int = ef["i"]
	var t := l.tempo_estado - float(ef["t_i"])
	var dur := maxf(0.12, l.boneco.duracao() / 1.7)
	if t > dur * 0.15 and t < dur * 0.7 and _op_ok(l):
		var ultimo := i == 3
		var g := _g(l, {"dano": float(danos[i]), "atordoa": 0.42, "empurra": 60.0 if not ultimo else 210.0, "hitstop": 0.09 if not ultimo else 0.18, "derruba": ultimo, "chip": 4.0})
		if _bater(l, g, GER_OSSOS[i], 14.0):
			var pt := l.oponente.posicao_osso("spine_03")
			_fx(l, "batida", pt, 0.25, {})
			FxEsp.seguir(_pai(l), "ancestrais", l, "", 0.3, {"alt": 70.0 + i * 4}, Vector2(-l.olhando * (14 + i * 6), 0))
	if t >= dur * 0.85:
		var pegou: bool = l.ja_acertou and not _defendeu(l)
		if i >= 3 or not pegou: _fim(l, 0.2 if not pegou else 0.12)
		else: _ger_proximo(l)
	return 0

static func _ger_proximo(l: Lutador) -> void:
	var ef := l.ef
	var i: int = int(ef["i"]) + 1
	ef["fase"] = "golpes"
	ef["i"] = i; ef["t_i"] = l.tempo_estado
	l.ja_acertou = false
	_solta(l)
	_anim(l, GER_ANIMS[i], 1.7)
	if i > 0 and l.oponente and absf(l.oponente.position.x - l.position.x) > 52.0:
		l.position.x += l.olhando * 8.0; l._limitar()

# ------------------------------------------------------------------ golpes que chegam durante o especial
## 0 = segue normal; 1 = golpe absorvido (receber devolve true); 2 = esquivou (receber devolve false)
static func interceptar(l: Lutador, at: Lutador, g: Dictionary, ponto: Vector2, de_x: float) -> int:
	var nv := novo(l.esp.get("tipo", ""))
	if nv: return nv.interceptar(l, at, g, ponto, de_x)
	var ef := l.ef
	match l.esp.get("tipo", ""):
		"espelho":
			if ef.get("fase", "") == "janela" and not ef.has("revide") and g.get("altura", "medio") != "baixo":   # não segura golpe baixo
				ef["revide"] = at; ef["rev_proj"] = g.get("projetil", false)
				l.congelado = 0.1
				_fx(l, "cacos", l.posicao_osso("hand_r") + Vector2(l.olhando * 10, 30), 0.22, {"impacto": true})
				return 1
		"armadura":
			if ef.get("fase", "") == "janela" and not ef.has("revide"):
				ef["revide"] = at; ef["ponto"] = ponto
				l.dano_direto(at, float(g.get("dano", 60.0)) * 0.5, ponto, "")
				l.congelado = 0.08
				Som.esp(l, "armadura_aguenta", 0.0, 0.05)
				return 1 if l.vida > 0.0 else 0
		"duelo":
			if ef.get("fase", "") == "reverencia" and g.get("altura", "medio") != "baixo" and not g.get("projetil", false):
				return 2
		"mola":
			if ef.get("fase", "") == "salto" and g.get("altura", "medio") == "baixo": return 2
	return 0

# ------------------------------------------------------------------ limpeza (fim, golpe recebido, round novo)
static func limpar(l: Lutador) -> void:
	var nv := novo(l.esp.get("tipo", ""))
	if nv: nv.limpar(l)
	if l.esp.get("tipo", "") == "mergulho": _EspOdrane.limpar(l)
	_matar_fx(l)
	var ef := l.ef
	l.boneco.t_max = -1.0
	if l.estado == "especial": l.invencivel = false
	if l.oculto: _aparecer(l)
	# a forja solta quem estava preso nela
	if l.esp.get("tipo", "") == "forja" and l.oponente and l.oponente.estado == "agarrado" and l.oponente.agarrado_por == l:
		var op := l.oponente
		op.agarrado_por = null; op.boneco.t_max = -1.0
		op.estado = "atordoado"; op.tempo_estado = 0.0; op.duracao_estado = 0.2
		op.tocar("hit_low", 1.0, true)
	if l.boneco.sprite.rotation != 0.0: EspVespera.limpar(l)   # Vespera: desfaz o giro da volta no ar
	if l.esp.get("tipo", "") == "forja": EspOgrum.limpar(l, ef)
	EspGrael.limpar(ef)
	l.ef = {"no_ar": ef.get("no_ar", false)}

static func _matar_fx(l: Lutador) -> void:
	for f in l.ef.get("fx", []):
		if is_instance_valid(f): f.queue_free()
	l.ef["fx"] = []
