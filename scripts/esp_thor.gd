extends RefCounted
class_name EspThor
## THOR, o deus do trovão. Grappler: lento e forte, com um especial de distância.
##   Mjolnir (thor_martelo): ↓ ↘ → + soco. Arremessa o martelo, que vai e volta para a mão. Acerta uma vez, na ida ou
##     na volta (pulou por cima? leva pelas costas). Fraco vai perto, forte vai longe. Sem martelo, sem novo arremesso.
##   Queda do Trovão (thor_queda): ← ↙ ↓ ↘ → + soco. Agarra colado, ergue o rival e o crava no chão com um raio.
##     Não se defende; errou, fica aberto.
## O corpo é dele (fonte-blender/animacao/novos_20_12/thor.py). O martelo arremessado é o mesmo do modelo, girando em 8 poses.

const RAIO := [Color8(36, 70, 190), Color8(100, 170, 255), Color8(196, 232, 255), Color8(255, 255, 255)]

const MAO := "hand_r"           # a mão do martelo
const MAO_LIVRE := "hand_l"     # a que agarra

## o martelo está voando (a mão fica vazia)
static func sem_martelo(l: Lutador) -> bool:
	return l.projetil != null and is_instance_valid(l.projetil) and l.projetil is Martelo

## Enquanto o martelo voa, o corpo usa uma segunda folha, desenhada sem ele (assets/thor/pixel/sem/, mesmo encaixe da
## normal; cada roupa tem a sua em skins/<roupa>/sem/). O punho vazio também alcança menos que o martelo.
const PUNHO := 0.143   # quanto o punho passa do osso da mão (m)
const DE_MARTELO := ["direto", "chute_alto", "rasteira", "soco_ar"]

static func mao_vazia(l: Lutador, vazia: bool) -> void:
	if l == null or not is_instance_valid(l) or l.boneco == null: return
	var b: Sprites.Boneco = l.boneco
	if vazia == l.has_meta("com_martelo"): return
	if vazia:
		var alem := {}
		for g in DE_MARTELO:
			var d: Dictionary = l.golpes[g]
			alem[g] = {}
			for k in ["osso", "base", "alem", "raio", "alcance"]: alem[g][k] = d[k]
			d["osso"] = MAO; d["base"] = Lutador.PAI_GOLPE[MAO]; d["alem"] = PUNHO; d["raio"] = 0.075
			var a := b.anim_de(d["anim"])
			d["alcance"] = l._alcance_px(a, Sprites.medir_golpe(a, [MAO]), d)
		l.set_meta("com_martelo", [b.folha, alem])
		b.folha = _folha_sem(b.folha)
	else:
		var m: Array = l.get_meta("com_martelo")
		l.remove_meta("com_martelo")
		b.folha = m[0]
		for g in m[1]:
			for k in m[1][g]: l.golpes[g][k] = m[1][g][k]
	b._anim = b.folha["anims"].get(b.nome, b.folha["anims"]["idle"])
	b._quadro = -1
	b._mostrar()

static func _folha_sem(base: Dictionary) -> Dictionary:
	var primeira: AtlasTexture = base["anims"]["idle"]["quadros"][0]["tex"]
	var chave := primeira.atlas.resource_path + "#sem_martelo"
	if Sprites._cache.has(chave): return Sprites._cache[chave]
	var r := {"ppm": base["ppm"], "fps": base["fps"], "anims": {}}
	var paginas := {}
	for nome in base["anims"]:
		var na: Dictionary = base["anims"][nome].duplicate()
		var qs := []
		for q in na["quadros"]:
			var at0: AtlasTexture = q["tex"]
			var rp := at0.atlas.resource_path
			if not paginas.has(rp):
				var p := rp.get_base_dir() + "/sem/" + rp.get_file()
				paginas[rp] = load(p) if ResourceLoader.exists(p) else at0.atlas
			var at := AtlasTexture.new()
			at.atlas = paginas[rp]; at.region = at0.region
			var nq: Dictionary = q.duplicate()
			nq["tex"] = at
			qs.append(nq)
		na["quadros"] = qs
		r["anims"][nome] = na
	Sprites._cache[chave] = r
	return r

# ================================================================ o martelo arremessado
class Martelo extends Projetil:
	var acertou := false
	var giro := 0.0
	var pagina: Texture2D = null   # martelo na cor da roupa escolhida
	var poses: Array = []      # 8 desenhos do martelo, 45 graus cada, no sentido da ida

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		tipo = "reto"   # voador: barreiras seguram e projéteis se chocam com ele
		var folha := Sprites.carregar("res://assets/thor/pixel/extra/martelo.json")
		poses = folha["anims"]["giro"]["quadros"] if folha["anims"].has("giro") else []
		var l := dono_ as Lutador
		var roupa := Skins.de(l.jogador, l.personagem)
		if roupa > 0:
			var p := "res://assets/thor/pixel/skins/%s/extra/martelo_0.png" % Skins.opcoes(l.personagem)[roupa][0]
			if ResourceLoader.exists(p): pagina = load(p)
		EspThor.mao_vazia(l, true)

	## pegou de volta, round acabou, luta fechou: por qualquer caminho o martelo reaparece na mão
	func _exit_tree() -> void:
		if is_instance_valid(dono): EspThor.mao_vazia(dono as Lutador, false)

	func ativo() -> bool:
		return vivo and not acertou and fase in ["voo", "volta"] and _round_valendo()

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0:
			congelado -= dt; return
		if not _round_valendo():
			vivo = false; queue_free(); return
		tempo += dt; t_fase += dt
		giro += dt * 22.0
		if fase == "voo":
			# perde velocidade perto do fim do alcance, como um bumerangue
			var resto := 1.0 - clampf(absf(position.x - x0) / alcance, 0.0, 1.0)
			position.x += dir * vel * maxf(0.3, resto) * dt
			if absf(position.x - x0) >= alcance - 1.0: _voltar()
		else:
			var mao: Vector2 = dono.posicao_osso(EspThor.MAO)
			var d := mao - position
			var passo := float(esp.get("vel_volta", 330.0)) * minf(1.0, 0.4 + t_fase * 2.0) * dt
			if d.length() <= passo + 4.0:
				vivo = false; queue_free()
				Som.tocar("golpe_fraco_metal", -8.0, 0.03)
				return
			position += d.normalized() * passo
		queue_redraw()

	func apos_acerto(alvo: Node2D) -> void:
		acertou = true
		FxEsp.tocar(get_parent(), "thor_faisca", position, dir, 0.25, {})
		if alvo.has_method("posicao_osso"): FxEsp.seguir(get_parent(), "thor_choque", alvo, "spine_03", 0.3)
		if fase == "voo": _voltar()

	## bateu num projétil ou saiu da tela: volta para a mão em vez de sumir
	func explodir(com_fx := true) -> void:
		if not vivo: return
		if _round_valendo():
			if fase == "voo":
				if com_fx: FxEsp.tocar(get_parent(), "thor_faisca", position, dir, 0.2, {})
				_voltar()
			return
		vivo = false; queue_free()

	func origem_x(alvo: Node2D) -> float:
		if fase == "volta":   # voltando vem do lado em que está: pode pegar pelas costas
			return alvo.position.x + (20.0 if position.x > alvo.position.x else -20.0)
		return super.origem_x(alvo)

	func _draw() -> void:
		var sentido := dir if fase == "voo" else -dir
		for s in 2:      # dois arcos do giro em volta do martelo
			for i in 16:
				var a := giro * dir + s * PI - i * 0.13 * dir
				var q0 := Vector2(cos(a), sin(a)) * (17.0 - i * 0.25)
				FxEsp.r(self, q0.x, q0.y, 3 if i < 5 else (2 if i < 10 else 1), 3 if i < 5 else (2 if i < 10 else 1), RAIO[3] if i < 3 else (RAIO[2] if i < 7 else (RAIO[1] if i < 12 else RAIO[0])))
		for i in 3:      # raios que ficam no caminho
			EspThor.raio(self, Vector2(-sentido * (10.0 + i * 15.0), (FxEsp.h(i + int(tempo * 24.0)) - 0.5) * 12.0), Vector2(-sentido * (24.0 + i * 15.0), (FxEsp.h(i + 4 + int(tempo * 24.0)) - 0.5) * 16.0), i * 9 + int(tempo * 30.0), 8.0, 2 if i == 0 else 1, 0, 1.0 - i * 0.25)
		if fase == "volta" and is_instance_valid(dono):      # a mão chama o martelo de volta
			EspThor.raio(self, Vector2.ZERO, dono.posicao_osso(EspThor.MAO) - position, int(tempo * 24.0) * 7, 14.0, 1, 1, 0.8, int(tempo * 30.0))
		if not poses.is_empty():
			var qd: Dictionary = poses[posmod(int(giro / (PI / 4.0)), poses.size())]
			var at: AtlasTexture = qd["tex"]
			draw_set_transform(Vector2.ZERO, 0.0, Vector2(dir, 1))
			draw_texture_rect_region(pagina if pagina else at.atlas, Rect2(-Vector2(qd["origem"]), at.region.size), at.region)
			draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		# estalos em volta da cabeça do martelo
		var q := int(tempo * 30.0)
		for j in 2:
			if FxEsp.h(q + j * 9) < 0.4: continue
			var e := Vector2((FxEsp.h(q * 2 + j) - 0.5) * 18.0, (FxEsp.h(q * 2 + j + 7) - 0.5) * 18.0)
			EspThor.raio(self, e * 0.35, e, q * 5 + j, 4.0, 1, 0, 0.8)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	l.ef["fraco"] = l.forca_esp == "fraco"
	if l.esp["tipo"] == "thor_martelo":
		l.ef["fase"] = "mira"
		Especiais._anim(l, "special", vel)
	else:
		l.ef["fase"] = "pega"
		Especiais._anim(l, "agarra", 1.6)
		Som.tocar("ar_forte", -6.0, 0.05)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	return _martelo(l) if l.esp["tipo"] == "thor_martelo" else _queda(l)

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

## solta quem estava preso no agarrão (apanhou no meio, round acabou...)
static func limpar(l: Lutador) -> void:
	var op := l.oponente
	if l.esp.get("tipo", "") == "thor_queda" and op and op.estado == "agarrado" and op.agarrado_por == l:
		op.agarrado_por = null; op.boneco.t_max = -1.0
		op.position.y = 0.0
		op.estado = "atordoado"; op.tempo_estado = 0.0; op.duracao_estado = 0.2
		op.tocar("hit_low", 1.0, true)

static func _martelo(l: Lutador) -> int:
	var ativo: float = float(l.boneco.anim_de("special").get("evento", {}).get("lancar", 6)) / l.boneco.fps
	if l.ef["fase"] == "mira" and l.boneco.t >= ativo and l.main_ref:
		l.ef["fase"] = "solta"
		var e: Dictionary = l.esp.duplicate()
		e["classe"] = Martelo
		e["vel"] = float(e["vel_fraco" if l.ef["fraco"] else "vel_forte"])
		e["alcance"] = float(e["alcance_fraco" if l.ef["fraco"] else "alcance_forte"])
		l.main_ref.criar_objeto(l, e, l.posicao_osso(MAO) + Vector2(l.olhando * 8.0, 0.0))
		Som.tocar("ar_forte", -4.0, 0.05); Som.tocar("golpe_fraco_magia", -8.0, 0.05)
	return 1 if Especiais._anim_acabou(l) else 0

static func _queda(l: Lutador) -> int:
	var ef := l.ef
	var op := l.oponente
	match ef["fase"]:
		"pega":
			if l.tempo_estado < 0.1: return 0
			var d := absf(op.position.x - l.position.x) if op else 999.0
			var pode: bool = op != null and Especiais._op_ok(l) and d <= float(l.esp.get("alcance", 70.0)) and not op.oculto \
				and op.position.y > -6.0 and op.estado in ["parado", "andando", "agachado", "golpe", "pouso", "defendendo", "atordoado", "preso", "especial"]
			if pode:
				op._ser_agarrado(l)
				ef["fase"] = "ergue"; ef["t"] = l.tempo_estado
				Especiais._seguir(l, "thor_choque", op, "spine_03", 0.45)
				Especiais._anim(l, "ergue", 1.45)
				Som.tocar("golpe_forte_carne", -4.0, 0.0)
			elif l.tempo_estado >= 0.18:   # errou: braço esticado no vento, aberto para punição
				var parado := float(l.esp.get("parado", 0.45))
				l.boneco.vel = maxf(0.5, (l.boneco.duracao() - l.boneco.t) / parado)   # recolhe o braço dentro do tempo aberto
				Especiais._fim(l, parado)
		"ergue":
			if op == null or op.estado != "agarrado":
				Especiais._fim(l, 0.2); return 0
			var k := clampf((l.tempo_estado - float(ef["t"])) / 0.42, 0.0, 1.0)
			if k >= 0.66 and not ef.has("desce"):   # o martelo começa a cair antes: o dano sai quando ele chega
				ef["desce"] = true
				Especiais._anim(l, "crava", 1.6)
			# o rival vai pendurado na mão que agarrou: sobe e desce com ela
			var mao := l.posicao_osso(MAO_LIVRE)
			var peito := op.posicao_osso("spine_03").y - op.position.y
			var alvo := clampf(mao.y - peito, -64.0, 0.0)
			op.position = Vector2(l.position.x + l.olhando * 34.0, lerpf(op.position.y, alvo, 0.45))
			op._limitar()
			op.tocar("hit_high", 1.0, true); op.boneco.t_max = 0.08
			if int(l.tempo_estado * 30.0) % 4 == 0:
				Especiais._fx(l, "thor_faisca", l.posicao_osso(MAO) + Vector2(l.olhando * 4.0, -14), 0.15, {})
			if k >= 1.0: _cravar(l, op)
	return 0

static func _cravar(l: Lutador, op: Lutador) -> void:
	op.estado = "parado"; op.agarrado_por = null; op.boneco.t_max = -1.0
	var g := Especiais._g(l, {"dano": float(l.esp.get("dano", 170.0)), "derruba": true, "altura": "agarrao",
		"empurra": 120.0, "chip": 0.0, "hitstop": 0.2})
	var x := op.position.x
	if op.receber(l, g, op.posicao_osso("spine_03"), l.position.x):
		op.vel = Vector2(l.olhando * 40.0, 520.0)   # cravado: desce reto em vez de cair em arco
	else:
		op.position.y = 0.0
	Especiais._fx(l, "thor_raio", Vector2(x, 0.0), 0.7, {})
	FxEsp.seguir(Especiais._pai(l), "thor_choque", op, "spine_03", 0.6)   # fica eletrificado
	if not l.ef.has("desce"): Especiais._anim(l, "crava", 1.6)
	Som.tocar("nocaute", -6.0, 0.0); Som.tocar("queda", -1.0, 0.0)
	if l.main_ref:
		l.main_ref.tremor = maxf(l.main_ref.tremor, 0.3); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 3)
	Especiais._fim(l, 0.35)

# ================================================================ DESENHO (olhando para a direita)
## raio torto de "a" até "b": halo azul-escuro, corpo claro e miolo branco, com galhos. "sem" fixa o caminho;
## "sem_galho" muda a cada dois quadros para os galhos tremularem. forca < 0.7 desenha o raio apagando.
static func raio(ci: CanvasItem, a: Vector2, b: Vector2, sem: int, desvio: float, larg := 3, galhos := 0,
		forca := 1.0, sem_galho := 0) -> void:
	var pts := _trilha(a, b, sem, desvio)
	_tracar(ci, pts, larg, forca)
	var dirp := (b - a).normalized()
	var comp_total := a.distance_to(b)
	for g in galhos:
		var sg := sem_galho * 37 + g * 13
		var i := 1 + int(FxEsp.h(sg + 50) * (pts.size() - 2))
		if i >= pts.size() - 1: continue
		var lado := 1.0 if FxEsp.h(sg + 60) > 0.5 else -1.0
		var comp := comp_total * (0.1 + FxEsp.h(sg + 70) * 0.16)
		var ponta := pts[i] + dirp.rotated(lado * (0.5 + FxEsp.h(sg + 80) * 0.7)) * comp
		_tracar(ci, _trilha(pts[i], ponta, sg + 100, desvio * 0.5), maxi(1, larg - 2), forca * 0.75)

## pontos do raio: segmentos de ~9 px com desvio para o lado (menor nas pontas)
static func _trilha(a: Vector2, b: Vector2, sem: int, desvio: float) -> PackedVector2Array:
	var n := maxi(2, int(a.distance_to(b) / 9.0))
	var lado := (b - a).normalized().orthogonal()
	var pts := PackedVector2Array()
	for i in n + 1:
		var f := float(i) / n
		var off := 0.0 if i == 0 or i == n else (FxEsp.h(sem + i * 7) - 0.5) * desvio * minf(1.0, 4.0 * f * (1.0 - f) + 0.3)
		pts.append(a.lerp(b, f) + lado * off)
	return pts

static func _tracar(ci: CanvasItem, pts: PackedVector2Array, larg: int, forca: float) -> void:
	var camadas := [[RAIO[0], larg + 2], [RAIO[2], larg], [RAIO[3], maxi(1, larg - 2)]] if forca >= 0.7 \
		else [[RAIO[0], larg], [RAIO[1], maxi(1, larg - 2)]]
	for c in camadas:
		for i in pts.size() - 1: FxEsp.lin(ci, pts[i], pts[i + 1], c[0], c[1])

static func desenhar(ci: CanvasItem, nome: String, t: float, _p: Dictionary, k: float, _vida: float) -> void:
	var q := int(t * 30.0)   # muda a cada dois quadros: o raio tremula
	match nome:
		"thor_faisca":   # estalo: galhos de raio que saem do ponto e somem
			for i in 4:
				var a := TAU * i / 4.0 + FxEsp.h(i + q * 5) * 1.2
				var ponta := Vector2(cos(a), sin(a)) * (5.0 + k * 12.0)
				raio(ci, Vector2.ZERO, ponta, 300 + i * 17 + q * 3, 5.0, 1, i % 2, 1.0 - k, q + i)
			if k < 0.35:
				FxEsp.brilho(ci, Vector2.ZERO, 5, RAIO[2], RAIO[3]); FxEsp.r(ci, -1, -1, 3, 3, RAIO[3])
		"thor_choque":   # arcos correndo pelo corpo de quem tomou o raio (segue o osso do peito)
			for j in 3:
				if FxEsp.h(q * 3 + j + 200) < 0.3: continue
				var a := Vector2((FxEsp.h(q * 3 + j) - 0.5) * 26.0, (FxEsp.h(q * 3 + j + 40) - 0.5) * 44.0)
				var ang := FxEsp.h(q * 3 + j + 80) * TAU
				var b := a + Vector2(cos(ang), sin(ang)) * (8.0 + FxEsp.h(q + j + 9) * 10.0)
				raio(ci, a, b, q * 11 + j * 5, 6.0, 1, 0, 1.0 if k < 0.6 else 0.5)
			if k < 0.5 and q % 3 == 0:
				FxEsp.brilho(ci, Vector2((FxEsp.h(q) - 0.5) * 20.0, (FxEsp.h(q + 5) - 0.5) * 30.0), 3, RAIO[1], RAIO[3])
		"thor_raio":     # o raio que cai do céu: líder, dois golpes com clarão, faíscas, onda e marca queimada
			var topo := Vector2(0, -260)
			if t < 0.05:   # o líder desce torto e fraco
				raio(ci, topo, Vector2(0, lerpf(-260.0, 0.0, t / 0.05)), 11, 26.0, 1, 2, 0.4, q)
			else:
				var golpe1 := t < 0.16
				var golpe2 := t >= 0.22 and t < 0.3
				if golpe1 or golpe2:
					raio(ci, topo, Vector2.ZERO, 11 if golpe1 else 29, 30.0, 5, 5, 1.0, q)
				elif t < 0.44 and q % 2 == 0:   # resto que apaga piscando
					raio(ci, topo, Vector2.ZERO, 29, 30.0, 2, 0, 0.4)
				# clarão na tela inteira nos dois golpes (um retângulo só, sem empilhar transparência)
				if t < 0.09 or (t >= 0.22 and t < 0.25):
					FxEsp.r(ci, -700, -420, 1400, 440, Color(0.78, 0.9, 1.0, 0.3))
				var tt := t - 0.05
				# marca queimada no chão (some em xadrez)
				if t < 0.65:
					FxEsp.pontilhado(ci, -20, -1, 40, 3, Color8(18, 14, 28), 0 if t < 0.5 else q % 2)
					for c in 4:
						var ang := PI * (0.15 + 0.7 * c / 3.0)
						FxEsp.lin(ci, Vector2(0, 0), Vector2(-cos(ang) * 22.0, 1.0), Color8(18, 14, 28), 1)
				# estouro branco no ponto
				if tt < 0.08:
					FxEsp.r(ci, -14, -8, 28, 8, RAIO[3]); FxEsp.r(ci, -8, -14, 16, 6, RAIO[2])
				# onda de choque rente ao chão
				var kk := clampf(tt / 0.35, 0.0, 1.0)
				if kk < 1.0:
					var rr := 8.0 + kk * 64.0
					FxEsp.anel(ci, Vector2(0, -2), rr, rr * 0.2, 16, RAIO[1] if kk < 0.6 else RAIO[0], 0.0, 2 if kk < 0.4 else 1)
				# arcos que correm pelo chão
				if t < 0.45:
					for j in 5:
						if (q + j) % 3 == 0: continue
						var lado := 1.0 if j % 2 == 0 else -1.0
						var ponta := Vector2(lado * (18.0 + FxEsp.h(j + q * 7) * 42.0), -1.0 - FxEsp.h(j + q) * 5.0)
						raio(ci, Vector2(0, -1), ponta, q * 9 + j * 31, 8.0, 1, 0, 1.0 if t < 0.3 else 0.5)
				# faíscas que voam e caem (gravidade)
				for j in 14:
					var ang := PI + 0.15 + FxEsp.h(j + 3) * (PI - 0.3)
					var v := 90.0 + FxEsp.h(j + 17) * 150.0
					var pos := Vector2(cos(ang) * v * tt, sin(ang) * v * tt + 420.0 * tt * tt)
					if pos.y > 0.0 or tt > 0.6: continue
					FxEsp.r(ci, pos.x, pos.y, 2, 1, RAIO[3] if tt < 0.2 else (RAIO[2] if tt < 0.4 else RAIO[1]))

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if e.get("tipo", "") == "thor_martelo":
		if sem_martelo(eu): return 0.0
		if reage == "projetil_longe": return 0.45
		if reage != "" or op.estado in ["caido", "levantando"]: return 0.0
		return 0.3 if dist > 110.0 and dist < float(e.get("alcance_forte", 210.0)) + 40.0 else 0.04
	# agarrão: só colado, com o rival no chão e sem estar reagindo a nada
	if reage != "" or op.no_ar() or op.estado in ["caido", "levantando", "queda", "nocaute"]: return 0.0
	return 0.55 if dist <= float(e.get("alcance", 70.0)) - 6.0 else 0.0
