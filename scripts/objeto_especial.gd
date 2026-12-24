extends Projetil
class_name ObjEsp
## (18/12) Objetos dos especiais novos que ficam no mundo (docs/especiais_reimaginados.txt). Herdam de Projetil
## para o main.gd tratar todos do mesmo jeito (anular, barreira, acerto genérico). Os desenhos são por código
## (FxEsp). Famílias:
##   voador     anda reto: selo (Ysolde), agulha e catalisador (Calyx), cacos (revide do Espelho), joia (Crysse),
##              palavra (Iskra), devolvido (o que o Bolso do Thallow cospe de volta)
##   ancora     arpão com corrente de elos ovais (Odrane): o movimento e o puxão são os da "fisga" do Projetil
##   grade      barreira que desce do alto (Ysolde)          semente   armadilha no chão (Morrowen)
##   raizes     antiaéreo à frente (Morrowen)                cupula    silêncio em volta (Grael)
##   sino_onda  ondas rente ao chão (Grael)                  lanterna  armadilha no ar (Vespera)
##   inverno    gelo que corre no chão e prende (Crysse)     duna      onda sob a areia + Devorador (Vessra)
##   bolso      engole projétil e devolve (Thallow)
## Os que acertam de jeito próprio (armadilhas, áreas) chamam _bater(); os voadores usam o acerto do main.

const TIPOS := {
	"selo": "voador", "agulha": "voador", "catalisador": "voador", "cacos": "voador", "joia": "voador",
	"palavra": "voador", "devolvido": "voador", "ancora": "ancora",
	"grade": "grade", "semente": "semente", "raizes": "raizes", "cupula": "cupula", "sino_onda": "sino_onda",
	"lanterna": "lanterna", "inverno": "inverno", "duna": "duna", "bolso": "bolso",
}
const _EspOdrane := preload("res://scripts/esp_odrane.gd")   # âncora, corrente e ecos do Odrane
const EspCalyx = preload("res://scripts/esp_calyx.gd")
const ROUBAVEIS := ["selo", "agulha", "catalisador", "joia", "palavra", "cacos"]
const EspYsolde := preload("res://scripts/esp_ysolde.gd")

var familia := "voador"
var desenho := ""
var p := {}                 # parâmetros do desenho (FxEsp)
var acertou_ja := false
var n_acertos := 0
var x_ini := 0.0
var alvo_x := 0.0
var flash := 0.0
var engoliu := false        # bolso: pegou um projétil
var roubado := {}
var resolvido := false      # raizes: já pegou ou empurrou alguém
var pegou := false          # raizes: pegou alguém no ar
var _ref: Node2D = null     # efeito preso ao alvo
var _visual_base: Node2D = null

func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
	super.iniciar(dono_, esp_, dir_)
	familia = TIPOS.get(tipo, "voador")
	desenho = {"joia": "floco"}.get(tipo, tipo)
	x_ini = position.x
	fase = "voo"; t_fase = 0.0
	z_index = 20
	var forca: String = esp.get("_forca", "forte")
	match tipo:
		"selo":
			vel = float(esp.get("vel_fraco" if forca == "fraco" else "vel_forte", 200.0))
			p["rapido"] = forca != "fraco"
		"devolvido":
			p["base"] = esp.get("_base_desenho", "")
			var fxv: String = esp.get("_base_fx", "")
			if fxv != "" and FX.tem(fxv):
				_visual_base = FX.criar(fxv, dir)
				_visual_base.modulate = Color(0.55, 0.42, 0.75)
				add_child(_visual_base)
				p["tem_sprite"] = true
			preload("res://scripts/esp_thallow.gd").tingir_devolvido(self, _visual_base)   # volta em ouro e branco
		"ancora":
			tipo = "fisga"   # movimento, volta e puxão da fisga
			if alcance <= 0.0: alcance = 176.0
			osso_corrente = esp.get("_osso", "hand_l")
			var s = esp.get("saida", [6, 0])
			saida_corrente = Vector2(s[0], s[1])
			_EspOdrane.respingo_lancar(self)
		"grade":
			fase = "desce"; p["alt"] = 96.0
		"semente":
			fase = "plantada"
			FxForca.trilha.call_deferred(dono_.get_parent() if dono_.camada_fx == null else dono_.camada_fx, dono_.position.x + dir * 22.0, position.x)
		"lanterna":
			fase = "sobe"
			var op := _alvo()
			var meio := position.x + dir * 90.0
			if op: meio = (dono.position.x + op.position.x) * 0.5
			if (meio - dono.position.x) * dir < 50.0: meio = dono.position.x + dir * 50.0
			alvo_x = clampf(meio, -440.0, 440.0)
			p["restam"] = 9
		"inverno":
			fase = "corre"; p["comp"] = 4.0
		"duna":
			fase = "onda"
			var op2 := _alvo()
			var mx := float(esp.get("alcance_fraco" if forca == "fraco" else "alcance_forte", 200.0))
			var d := (op2.position.x - dono.position.x) * dir if op2 else 120.0
			alvo_x = dono.position.x + dir * clampf(d, 40.0, mx)
			z_index = 9; p["dir"] = dir   # o Devorador fica atrás dos lutadores (o oponente aparece na boca dele)
		"cupula":
			fase = "ativa"; p["raio"] = float(esp.get("raio", 54.0))
		"sino_onda":
			fase = "ativa"; p["max"] = float(esp.get("raio", 86.0)); p["raio"] = 8.0
		"raizes":
			fase = "ativa"; p["k"] = 0.0
		"bolso":
			fase = "aberto"; p["k"] = 0.0
		"palavra":
			p["dur"] = alcance / maxf(vel, 1.0)   # a onda some no fim do alcance (esp_iskra.gd)
		"agulha", "catalisador", "cacos":
			EspCalyx.obj_iniciar(self)
	queue_redraw()

func _alvo() -> Lutador:
	if not is_instance_valid(dono): return null
	return dono.oponente

func _main() -> Node:
	return dono.main_ref if is_instance_valid(dono) else null

## o round vale e o alvo pode ser atingido: então chama receber (o mesmo que o main faz para os projéteis)
func _bater(g: Dictionary, ponto: Vector2, de_x := INF) -> bool:
	var a := _alvo()
	if a == null or not _round_valendo() or a.invencivel or a.estado == "nocaute": return false
	var m := _main()
	if m and m.estado != "luta": return false
	return a.receber(dono, g, ponto, origem_x(a) if de_x == INF else de_x)

## o retângulo r (mundo) encosta no corpo do alvo?
func _encosta(r: Rect2) -> bool:
	var a := _alvo()
	if a == null: return false
	for am in a.amostras_corpo():
		var c: Vector2 = am[0]
		var perto := Vector2(clampf(c.x, r.position.x, r.end.x), clampf(c.y, r.position.y, r.end.y))
		if perto.distance_to(c) < am[1]: return true
	return false

func _fx(nome: String, pos: Vector2, vida: float, pp: Dictionary = {}) -> FxEsp.EfeitoCod:
	return FxEsp.tocar(get_parent(), nome, pos, dir, vida, pp)

func _golpe(extra: Dictionary) -> Dictionary:
	var g := golpe.duplicate()
	g.merge(extra, true)
	return g

# ---------------------------------------------------------------- consultas do main
func ativo() -> bool:
	if not vivo or not _round_valendo(): return false
	match familia:
		"voador": return fase == "voo"
		"ancora": return fase == "voo"
		"grade": return not acertou_ja and (fase == "desce" and t_fase > 0.02 or fase == "pe" and t_fase < 0.06)
	return false

func pode_anular() -> bool:
	if familia == "lanterna": return vivo and fase in ["sobe", "paira"] and _round_valendo()
	if familia in ["voador", "ancora"]: return ativo() and anula
	return false

func e_barreira() -> bool:
	if not vivo: return false
	match familia:
		"grade": return fase in ["desce", "pe"]
		"cupula": return fase == "ativa"
		"bolso": return fase == "aberto" and p.get("k", 0.0) > 0.5
	return false

func voador() -> bool:
	return familia in ["voador", "ancora"]

func ameaca() -> bool:
	return familia in ["voador", "ancora", "inverno", "duna"]

func retangulo() -> Rect2:
	match familia:
		"grade":
			var alt := float(p.get("alt", 96.0))
			var oy := EspYsolde.grade_oy(p)   # o portão inteiro (40 px, dentro do desenho de 48)
			return Rect2(position.x - 20, position.y - alt + oy, 40, alt)
		"cupula":
			return EspGrael.ret_cupula(self)
		"bolso":   # (2ª passada) do tamanho do desenho novo (disco de ~30x56 px)
			return Rect2(position.x - 15, position.y - 28, 30, 56)
		"lanterna":
			return Rect2(position.x - 10, position.y - 14, 20, 28)   # (18/12) gaiola nova da Vespera (20x28)
	return super.retangulo()

func origem_x(alvo: Node2D) -> float:
	if familia in ["cupula", "sino_onda", "duna", "semente", "inverno", "lanterna"] and is_instance_valid(dono):
		return dono.position.x if familia in ["cupula", "sino_onda"] else position.x - signf(alvo.position.x - position.x) * 20.0
	return super.origem_x(alvo)

func absorver(pr: Projetil) -> void:
	match familia:
		"grade":
			pr.explodir(); flash = 1.0
		"cupula":   # o projétil vira pó ao entrar
			FxEsp.tocar(get_parent(), "runas_soltas", pr.position, dir, 0.4, {"pal": "espectro"})
			pr.explodir(false)
		"bolso":
			if engoliu: pr.explodir(false); return
			engoliu = true
			roubado = {"golpe": pr.golpe.duplicate(), "vel": pr.vel, "y": pr.position.y,
				"desenho": (pr as ObjEsp).desenho if pr is ObjEsp else "", "fx": pr.esp.get("fx_voo", ""),
				"caixa": pr.caixa_base}
			pr.explodir(false)
			fase = "engoliu"; t_fase = 0.0

func apos_acerto(alvo: Node2D) -> void:
	congelado = 0.0
	match tipo:
		"agulha":
			if alvo.estado != "defendendo" and is_instance_valid(dono):
				dono.frascos = mini(3, dono.frascos + 1)
				EspCalyx.gota_volta(self, alvo)
			explodir()
		"cacos":      # o revide do Espelho também colhe uma amostra
			if alvo.estado != "defendendo" and is_instance_valid(dono): dono.frascos = mini(3, dono.frascos + 1)
			explodir()
		"catalisador":
			EspCalyx.catalisador_acertou(self)
			return
		"joia":
			if alvo.estado == "preso":
				var prj := float(esp.get("prende", 0.7))
				FxEsp.seguir(get_parent(), "joia_gelo", alvo, "", prj + 0.4, {"alt": _crysse_altura(alvo, 16.0), "prende": prj})
			explodir()
		"palavra":
			if alvo.estado == "preso":
				EspIskra.prender_fx(get_parent(), alvo)
			explodir()
		"fisga":
			super.apos_acerto(alvo)
			if alvo.estado != "defendendo" and is_instance_valid(dono):
				dono.ef["chute_em"] = 0.2
				p["eco_t"] = 0.0
		_:
			if familia == "grade":
				acertou_ja = true; EspYsolde.grade_acertou(self, alvo); return
			explodir()

func explodir(com_fx := true) -> void:
	if not vivo: return
	if com_fx and familia == "voador":
		var pal := {"selo": "runa", "palavra": "po_ouro", "joia": "gelo", "agulha": "ambar", "catalisador": "ambar", "cacos": "vidro", "devolvido": "ouro"}
		if tipo == "catalisador": _fx("explosao_ambar", position, 0.35)
		elif tipo in ["agulha", "cacos"]: _fx("cacos", position, 0.22, {"impacto": true})   # vidro que se parte (Calyx)
		elif tipo == "selo": _fx("selo_impacto", position, 0.42)
		elif tipo == "joia": _fx("estilhaco_gelo", position, 0.4)
		else: FxEsp.tocar(get_parent(), "runas_soltas", position, dir, 0.35, {"pal": pal.get(tipo, "runa")})
		Som.fim_objeto(dono, tipo, position.x)
	elif com_fx and familia == "semente":
		EspMorrowen.murchar(get_parent(), position)
	elif com_fx and familia == "lanterna":   # (18/12) Vespera: anel que cresce e estoura numa estrela
		EspVespera.tocar(get_parent(), "fim_lanterna", position + Vector2(0, roundf(sin(tempo * 3.0) * 1.5)), 1, 0.65, {"restam": int(p.get("restam", 0))})
	vivo = false
	queue_free()

# ---------------------------------------------------------------- andamento
func _physics_process(dt: float) -> void:
	if not vivo: return
	if congelado > 0.0:
		congelado -= dt; return
	if familia == "ancora":
		super._physics_process(dt)
		if p.has("eco_t"): p["eco_t"] = float(p["eco_t"]) + dt
		if vivo: _EspOdrane.ancora_fisgada(self)
		return
	if not _round_valendo() and familia != "bolso":
		explodir(false); return
	tempo += dt; t_fase += dt
	flash = maxf(0.0, flash - dt * 4.0)
	match familia:
		"voador": _voador(dt)
		"grade": _grade(dt)
		"semente": _semente(dt)
		"raizes": _raizes(dt)
		"cupula": _cupula(dt)
		"sino_onda": _sino_onda(dt)
		"lanterna": _lanterna(dt)
		"inverno": _inverno(dt)
		"duna": _duna(dt)
		"bolso": _bolso(dt)
	if fase != _fase_som: _fase_som = fase; Som.fase(dono, tipo, fase, position.x)
	queue_redraw()

var _fase_som := ""   # cada fase do objeto tem o seu som (som.gd)

func _voador(dt: float) -> void:
	if tipo == "catalisador":   # (18/12, correção) arco e cadeia próprios: esp_calyx.gd
		EspCalyx.catalisador_voo(self, dt); return
	if fase == "cadeia":   # Catalisador: os frascos estouram em cadeia (mais dois acertos)
		if t_fase >= 0.13 * n_acertos:
			var a := _alvo()
			if a and absf(a.position.x - position.x) < 70.0:
				_bater(_golpe({"dano": 53.0, "atordoa": 0.35}), a.posicao_osso("spine_03"))
			_fx("explosao_ambar", position + Vector2(dir * 6 * n_acertos, -4 + n_acertos * 4), 0.3)
			n_acertos += 1
			if n_acertos >= int(esp.get("acertos", 3)): explodir(false)
		return
	position.x += dir * vel * dt
	if tipo == "selo": EspYsolde.passo_selo(self, dt)
	if alcance > 0.0 and absf(position.x - x_ini) >= alcance: explodir()

func _grade(dt: float) -> void:
	var dur := float(esp.get("duracao", 1.2))
	match fase:
		"desce":
			p["k"] = clampf(t_fase / 0.15, 0.0, 1.0)
			if t_fase >= 0.15:
				fase = "pe"; t_fase = 0.0; p["k"] = 1.0
				if get_parent(): FX.tocar(get_parent(), "poeira_pouso", Vector2(position.x, 0), dir, 9)
		"pe":
			_empurrar_da_grade()
			if t_fase >= dur: fase = "some"; t_fase = 0.0
		"some":
			p["k"] = clampf(t_fase / 0.25, 0.0, 1.0)
			if t_fase >= 0.25: vivo = false; queue_free()
	p["fase"] = fase; p["flash"] = flash
	EspYsolde.passo_grade(self, dt)

const SAI_DA_GRADE := 8.0   # px por quadro
## de pé, a grade empurra quem encosta e não deixa ninguém (nem a Ysolde) atravessar. Quem já estava dentro quando ela
## fechou, ou cai do pulo em cima dela, escorrega para fora em alguns quadros (antes ia parar 33 px ao lado de uma vez)
func _empurrar_da_grade() -> void:
	for l in [_alvo(), dono]:
		if l == null or not is_instance_valid(l) or l.oculto or l.position.y < -70.0: continue
		var d: float = l.position.x - position.x
		var lado := signf(d)
		if lado == 0.0: lado = -float(dir) if l == dono else float(dir)
		if absf(d) < 33.0:   # meia largura do portão (24) + corpo
			var falta := 33.0 - absf(d)
			l.position.x += lado * (minf(falta, SAI_DA_GRADE) if t_fase < 0.12 or l.no_ar() else falta)
			l._limitar()
			if l == _alvo() and l.estado in ["parado", "andando", "agachado", "defendendo", "pouso"]: l.empurrao = lado * 140.0

func _semente(dt: float) -> void:
	if EspMorrowen.semente_obj(self, dt): return
	var a := _alvo()
	match fase:
		"plantada":
			p["armada"] = t_fase > 0.2
			if t_fase >= float(esp.get("espera", 3.0)):
				explodir(); return
			if a == null: return
			# um golpe baixo do oponente perto destrói a semente
			if a.estado == "golpe" and a.golpe.get("altura", "") == "baixo" and a.golpe.has("ativo"):
				var gt: float = a.boneco.t
				if gt >= a.golpe["ativo"][0] and gt <= a.golpe["ativo"][1] + 0.05:
					var ponta: Vector2 = a._ponto_golpe()
					if absf(ponta.x - position.x) < 16.0 and ponta.y > -26.0:
						explodir(); return
			if p["armada"] and a.position.y > -6.0 and absf(a.position.x - position.x) < 20.0:
				fase = "brota"; t_fase = 0.0
		"brota":
			if t_fase >= 0.1:
				var pe := Vector2(a.position.x, -8.0) if a else position
				if a and a.position.y > -10.0 and _bater(golpe, pe):
					if a.estado == "preso":
						FxEsp.seguir(get_parent(), "costura", a, "", float(esp.get("prende", 0.6)), {})
						var d := position.x - a.position.x
						if absf(d) > 3.0: a.empurrao = signf(d) * sqrt(2.0 * ATRITO * minf(absf(d), float(esp.get("puxa", 22.0))))
				_fx("lascas", position + Vector2(0, -4), 0.3)
				vivo = false; queue_free()

func _raizes(dt: float) -> void:
	if EspMorrowen.raizes(self, dt): return
	p["k"] = clampf(t_fase / 0.09, 0.0, 1.0)
	var a := _alvo()
	if not resolvido and a and t_fase >= 0.03 and t_fase <= 0.3:
		var zona := Rect2(position.x + (12.0 if dir > 0 else -84.0), -128.0, 72.0, 128.0)
		if _encosta(zona):
			resolvido = true
			var no_alto: bool = a.no_ar() or a.position.y < -8.0
			if no_alto:
				var g := _golpe({"dano": float(esp.get("dano", 90.0)), "prende": float(esp.get("prende", 0.4)), "prende_pose": "raiz_ar"})
				if _bater(g, a.posicao_osso("pelvis")):
					pegou = true
					a.vel = Vector2.ZERO
					Som.esp(dono, "muralha_prende", 0.0, 0.0, position.x)
			elif absf(a.position.x - position.x) < 70.0:
				var g2 := _golpe({"dano": float(esp.get("dano_chao", 40.0)), "empurra": 260.0, "atordoa": 0.75, "prende": 0.0})
				_bater(g2, a.posicao_osso("spine_01"))
	if pegou and a: p["pega"] = true; p["alvo"] = (a.posicao_osso("pelvis") - position) * Vector2(dir, 1)
	if t_fase >= (0.62 if pegou else 0.4):
		vivo = false; queue_free()

func _cupula(dt: float) -> void:
	EspGrael.obj_cupula(self, dt)

func _sino_onda(dt: float) -> void:
	EspGrael.obj_sino_onda(self, dt)

func _lanterna(dt: float) -> void:
	var a := _alvo()
	match fase:
		"sobe":
			var k := clampf(t_fase / 0.5, 0.0, 1.0)
			var y_alvo := float(esp.get("y", -74.0))
			position.x = lerpf(x_ini, alvo_x, 1.0 - pow(1.0 - k, 2.0))
			position.y = lerpf(position.y, y_alvo, minf(1.0, dt * 8.0))
			if k >= 1.0: fase = "paira"; t_fase = 0.0
		"paira":
			if tempo >= float(esp.get("duracao", 3.0)):
				explodir(); return
			if a:
				var c: Vector2 = a.posicao_osso("spine_03")
				if c.distance_to(position) < float(esp.get("raio", 40.0)) + 14.0 or absf(a.position.x - position.x) < 22.0 and a.position.y < -20.0:
					fase = "mergulho"; t_fase = 0.0; n_acertos = 0
		"mergulho":
			var total := int(esp.get("acertos", 6))
			var mer := []
			for i in total:
				var t0 := i * 0.11
				if t_fase >= t0 and t_fase < t0 + 0.16 and a:
					var kk := (t_fase - t0) / 0.16
					# (18/12) o desenho da lanterna não espelha: sem "* dir" (com dir = -1 as mariposas voavam para longe)
					var alvo_l: Vector2 = a.posicao_osso("spine_03" if i % 2 else "head") - position
					var ang := (tempo - t_fase + t0) * 2.4 + TAU * (8 - i) / 9.0   # a mariposa que sai da órbita
					mer.append([Vector2(cos(ang) * 24.0, sin(ang) * 11.0 - 2.0), alvo_l, kk])
			p["mergulho"] = mer
			p["restam"] = 9 - mini(total, int(t_fase / 0.11) + 1)   # (18/12) as que não mergulham ficam até o estouro
			while n_acertos < total and t_fase >= n_acertos * 0.11 + 0.12:
				n_acertos += 1
				if a and a.posicao_osso("spine_03").distance_to(position) < 90.0:
					_bater(_golpe({"atordoa": 0.24, "hitstop": 0.05, "empurra": 40.0, "chip": 2.0, "defesa": 0.2}), a.posicao_osso("spine_03"))
			if t_fase >= total * 0.11 + 0.2: explodir()

func _inverno(dt: float) -> void:
	var a := _alvo()
	match fase:
		"corre":
			var comp := float(p.get("comp", 4.0)) + vel * dt
			p["comp"] = comp
			var frente := position.x + dir * comp
			if a and not acertou_ja and absf(a.position.x - frente) < 14.0:
				if a.position.y > -8.0:
					acertou_ja = true
					if _bater(golpe, Vector2(a.position.x, -6.0)) and a.estado == "preso":
						_ref = FxEsp.seguir(get_parent(), "bloco_gelo", a, "", float(esp.get("prende", 0.7)), {"alt": _crysse_altura(a, 0.0)})
						a.boneco.modulate = _crysse_geada(0.0)   # a geada sobe aos poucos (antes o corpo ficava azul de uma vez)
						_fx("neve", Vector2(a.position.x, 0.0), 2.4)
						fase = "preso"; t_fase = 0.0
						return
					fase = "some"; t_fase = 0.0; return
			if comp >= float(esp.get("alcance", 230.0)) or absf(frente) > 470.0: fase = "some"; t_fase = 0.0
		"preso":   # no fim o bloco estilhaça
			var prende := float(esp.get("prende", 0.7))
			var segue_preso: bool = a != null and a.estado == "preso" and a.preso_tipo == "gelo_pes"
			if segue_preso: a.boneco.modulate = _crysse_geada(t_fase / (prende * 0.8))
			elif is_instance_valid(_ref):   # saiu do gelo antes (levou outro golpe): o bloco some junto
				_ref.queue_free(); _ref = null
			if t_fase >= prende - 0.08:
				if segue_preso:
					# (18/12) o plano: o estilhaço joga o oponente no ar e ele cai deitado (antes só cambaleava)
					var g := _golpe({"dano": float(esp.get("dano_fim", 60.0)), "prende": 0.0, "empurra": 120.0, "atordoa": 0.4, "chip": 0.0,
						"altura": "medio", "lanca": true})
					g.erase("prende")
					a.estado = "atordoado"   # sai do gelo para levar o estilhaço (receber decide o resto)
					_fx("cacos_gelo", Vector2(a.position.x, 0.0), 0.65)
					_bater(g, a.posicao_osso("pelvis"))
				fase = "some"; t_fase = 0.0
		"some":
			p["some"] = clampf(t_fase / 0.5, 0.0, 1.0)
			if t_fase >= 0.5: vivo = false; queue_free()

## (18/12) Crysse: altura do topo da cabeça do alvo (a joia e a geada cobrem o corpo todo, também de quem é alto)
func _crysse_altura(a: Node2D, folga: float) -> float:
	return clampf(a.position.y - a.posicao_osso("head").y + 12.0 + folga, 92.0, 175.0)

## (18/12) Crysse: tom da geada subindo (k 0..1): do normal até gelo translúcido
func _crysse_geada(k: float) -> Color:
	k = clampf(k, 0.0, 1.0)
	return Color.WHITE.lerp(Color(0.62, 0.84, 1.3, 0.72), 1.0 - (1.0 - k) * (1.0 - k))

func _duna(dt: float) -> void:
	var a := _alvo()
	match fase:
		"onda":
			var passo := vel * dt
			var falta := alvo_x - position.x
			if absf(falta) <= passo:
				position.x = alvo_x; fase = "funil"; t_fase = 0.0
			else: position.x += signf(falta) * passo
		"funil":
			p["fase"] = "funil"; p["k"] = clampf(t_fase / float(esp.get("aviso", 0.28)), 0.0, 1.0)
			if t_fase >= float(esp.get("aviso", 0.28)):
				fase = "sobe"; t_fase = 0.0
				if a and a.position.y > -16.0 and absf(a.position.x - position.x) < 30.0:
					_bater(golpe, a.posicao_osso("pelvis"))
					p["boca"] = a.estado == "queda"
				var m := _main()
				if m: m.tremor = maxf(m.tremor, 0.2); m.tremor_forca = maxi(m.tremor_forca, 2)
		"sobe":
			p["fase"] = "sobe"; p["k"] = clampf(t_fase / 0.24, 0.0, 1.0)
			preload("res://scripts/esp_vessra.gd").duna_carrega(self, a)
			if t_fase >= 0.42: fase = "desce"; t_fase = 0.0
		"desce":
			p["fase"] = "desce"; p["k"] = clampf(t_fase / 0.3, 0.0, 1.0)
			if t_fase >= 0.3: vivo = false; queue_free()

func _bolso(dt: float) -> void:
	match fase:
		"aberto":
			p["k"] = clampf(t_fase / 0.06, 0.0, 1.0)
			if t_fase >= float(esp.get("janela", 0.5)): fase = "fecha"; t_fase = 0.0
			# (2ª passada) o Thallow apanhou antes de pegar algo: o bolso fecha junto (não fica de barreira sozinho)
			elif not is_instance_valid(dono) or dono.estado != "especial": fase = "fecha"; t_fase = 0.0
		"engoliu":
			p["incha"] = clampf(t_fase / 0.2, 0.0, 1.0)
			if t_fase >= 0.22:
				_cuspir()
				fase = "fecha"; t_fase = 0.0
		"fecha":
			p["incha"] = 0.0
			p["k"] = 1.0 - clampf(t_fase / 0.12, 0.0, 1.0)
			if t_fase >= 0.12: vivo = false; queue_free()

## devolve o projétil roubado: mesmo golpe +20%, mais rápido, tingido de sombra e ouro
func _cuspir() -> void:
	var m := _main()
	if m == null or not is_instance_valid(dono) or roubado.is_empty(): return
	var g: Dictionary = roubado["golpe"]
	var a := _alvo()
	var d := dir
	if a: d = 1 if a.position.x > position.x else -1
	var e := {"nome": dono.esp.get("nome", "Bolso Sem Fundo"), "tipo": "devolvido", "slot": "projetil",
		"altura": g.get("altura", "medio"), "dano": float(g.get("dano", 80.0)) * float(esp.get("mult", 1.2)),
		"vel": maxf(float(roubado["vel"]) * 1.5, 260.0), "anula": true,
		"atordoa": g.get("atordoa", 0.5), "defesa": g.get("defesa", 0.36), "empurra": g.get("empurra", 120.0),
		"esp_id": esp.get("esp_id", ""), "_base_desenho": roubado.get("desenho", ""), "_base_fx": roubado.get("fx", "")}
	for k in ["prende", "prende_pose", "prende_def", "lanca", "derruba", "lenta"]:
		if g.has(k): e[k] = g[k]
	if float(e["dano"]) <= 0.0 and not e.has("prende"): e["dano"] = 40.0
	var c: Rect2 = roubado.get("caixa", Rect2(-12, -8, 24, 16))
	e["caixa"] = [c.position.x, c.position.y, c.size.x, c.size.y]
	# (2ª passada) sai da boca na altura em que o projétil entrou (o bolso é alto; sem isto passaria por cima de quem agacha)
	var y_saida := clampf(float(roubado.get("y", position.y)), position.y - 22.0, position.y + 22.0)
	var pr = m.criar_objeto(dono, e, Vector2(position.x + d * 10, y_saida), d)
	if pr: Som.esp(dono, "bolso_devolve", 0.0, 0.03, position.x)

# ---------------------------------------------------------------- desenho
func _draw() -> void:
	match familia:
		"ancora": _desenhar_ancora()
		"voador":
			if fase == "cadeia" and tipo != "catalisador": return
			FxEsp.desenhar(self, desenho, tempo, p)
		"grade", "semente", "lanterna", "cupula", "sino_onda", "bolso":
			FxEsp.desenhar(self, desenho if familia != "semente" or fase == "plantada" else "semente", tempo, p)
		"raizes": FxEsp.desenhar(self, "raizes", tempo, p)
		"inverno":
			if fase == "corre" or fase == "some" or fase == "preso": FxEsp.desenhar(self, "inverno", tempo, p)
		"duna":
			if fase == "onda": FxEsp.desenhar(self, "duna_onda", tempo, p)
			else: FxEsp.desenhar(self, "devorador", tempo, p)

## corrente de elos ovais entre a mão do Odrane e a âncora, com ecos verde-água correndo nela
func _desenhar_ancora() -> void:
	if not is_instance_valid(dono): return
	_EspOdrane.corrente(self); return   # (correção 18/12) âncora de ferro grande, elos ovais e ecos: esp_odrane.gd
	var de := (_ponta_corrente() - position).round()
	var ate := Vector2(-dir * 12.0, 0)
	var dist := de.distance_to(ate)
	var cor_a: Array = FxEsp.PAL["basalto"]; var ab: Array = FxEsp.PAL["abismo"]
	if (de - ate).x * dir < 0.0:
		var n := int(dist / 5.0)
		var eco := float(p.get("eco_t", -1.0))
		for i in n:
			var q := ate.lerp(de, float(i) / maxf(1.0, n)).round()
			var c: Color = cor_a[3]
			if eco >= 0.0 and eco < 0.4 and absf(float(i) / maxf(1.0, n) - eco / 0.4) < 0.12: c = ab[4]
			if i % 2 == 0:   # elo oval deitado
				draw_rect(Rect2(q.x - 3, q.y - 2, 6, 1), FxEsp.T); draw_rect(Rect2(q.x - 3, q.y + 1, 6, 1), FxEsp.T)
				draw_rect(Rect2(q.x - 2, q.y - 1, 4, 1), c); draw_rect(Rect2(q.x - 2, q.y, 1, 1), c); draw_rect(Rect2(q.x + 1, q.y, 1, 1), c)
			else:            # elo de pé (de perfil)
				draw_rect(Rect2(q.x - 1, q.y - 2, 2, 4), FxEsp.T); draw_rect(Rect2(q.x, q.y - 1, 1, 2), c)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
	FxEsp.desenhar(self, "ancora", tempo, p)
	draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
