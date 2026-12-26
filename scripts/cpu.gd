extends Node
## Adversário controlado pelo computador (estilo fliperama). Decide planos curtos e reage com um atraso de
## "gente": anda, pula para dentro com chute aéreo, agacha, defende alto/baixo, usa rasteira, golpes em pé e
## o especial, e reage a projéteis (pula por cima ou defende). Fácil de vencer, mas não boba.
## O especial é usado conforme o tipo dele (_vale_especial): projéteis de longe, fisga e investida a média
## distância, pilar quando o oponente vai estar no ponto onde ele surge (inclusive pulando), frasco em arco
## quando a queda cai perto do oponente, teleporte de longe ou para escapar de um projétil, nuvem só contra
## quem está em pé. Contra a nuvem ele agacha (passa por baixo).
## Também segue um roteiro fixo para as capturas: -- --roteiro=aproxima,pulo,agacha,rasteira,especial
## Devolve a mesma entrada do teclado: {"x", "y", "jab", "direto", "chute", "chute_alto", "especial"}.

var ultima := {"x": 0.0, "y": 0.0}
var agressividade := 0.55
var reacao := 0.42          # chance de reagir (defender/pular) a cada ameaça
var ritmo := 1.0            # pressa (modo história: <1 mais lenta, >1 decide e golpeia mais depressa)
var rng := RandomNumberGenerator.new()

var plano := "esperar"
var tempo_plano := 0.0
var espera := 0.4           # intervalo mínimo entre golpes
var _ameaca_vista := ""   # última ameaça já rolada (uma rolagem por ameaça; outra quando muda de tipo)
var _viu_erro := false      # já rolou o castigo deste golpe no vazio
var _viu_contato := false   # já rolou a emenda deste golpe
var _apertou := false       # o golpe do plano já saiu
var _defesa_baixa := false
var _defesas_vistas := 0       # já rolou a chance de repelir neste golpe defendido
var _repele := false
var _caiu := false
var _quer_rolar := false       # decidido uma vez por queda
var _tentou_escapar := false   # já rolou a chance de escapar deste agarrão
var _op_defendeu := 0.0        # há quanto tempo o oponente defendeu (contra quem só defende: agarrão / golpe alto)

# (22/12) a CPU guarda o especial: depois de usar um, luta um bom tempo só com golpes e evita repetir o mesmo
const PAUSA_ESPECIAL := [9.0, 17.0]   # s entre um especial e a vontade de usar outro
var _pausa_esp := 0.0
static var _RITMO: float = 0.15 if "--esp_teste" in OS.get_cmdline_user_args() else 1.0   # só para medir acertos
var _esp_usado := -1        # último especial usado
var _esp_pedido := 0        # o que ela acabou de pedir
var _estado_ant := ""

var stats := {}             # contadores do --soak do main.gd (vazio = desligado; só contam, não decidem nada)
var _ultimo_botao := ""
var _seq := 0
var _ocioso := 0
var _parede := 0

var roteiro: Array = []     # passos forçados (capturas)
var modo_treino := ""       # modo treino: "parado", "defende", "defende_baixo", "agachado", "pula", "ataca" ("" = luta normal)
var _passo := -1
var _t_passo := 0.0

const PASSOS := {   # duração de cada passo do roteiro (s)
	"parado": 1.0, "andar": 1.0, "recuar": 0.8, "aproxima": 2.5, "pulo": 1.1, "pulo_parado": 1.0, "pulo_tras": 1.0,
	"pulo_soco": 1.1, "agacha": 1.3, "defesa": 1.3, "defesa_baixa": 1.3, "soco": 0.6, "direto": 0.8, "chute": 0.9,
	"chute_alto": 1.0, "soco_baixo": 0.7, "rasteira": 1.2, "gancho": 1.0, "repele": 1.3, "perfeita": 1.3, "rola": 3.0, "especial": 1.6, "especial1": 1.6, "especial2": 1.6,
}

var _esp_k := 0             # (18/12) qual dos dois especiais o plano "especial" solta
var _esp_forca := "forte"
var _forca_roteiro := "forte"
var _t_seguinte := 0.0
var _atraso_seguinte := 0.05

func _ready() -> void:
	rng.randomize()
	rng.seed = rng.seed ^ hash(get_instance_id())   # duas CPUs criadas no mesmo quadro não decidem igual
	_pausa_esp = rng.randf_range(3.0, 7.0) * _RITMO   # não abre a luta com especial

func decidir(eu: Lutador) -> Dictionary:
	var e := {"x": 0.0, "y": 0.0, "jab": false, "direto": false, "chute": false, "chute_alto": false, "especial": false}
	var op := eu.oponente
	if op == null or not eu.controle:
		ultima = e
		return e
	var dt := eu.get_physics_process_delta_time()
	var frente := 1.0 if op.position.x > eu.position.x else -1.0
	var dist := absf(op.position.x - eu.position.x)
	if modo_treino != "":
		e = _boneco_treino(eu, op, e, frente, dist)
		ultima = e
		return e
	# (18/12) Saudação, Reverência, Golpe: o especial pede mais um soco; aperta no ritmo (às vezes atrasa)
	if eu.quer_seguinte():
		_t_seguinte += dt
		if _t_seguinte > _atraso_seguinte:
			e["jab"] = true; _t_seguinte = 0.0
			_atraso_seguinte = rng.randf_range(0.02, 0.12) if rng.randf() < 0.8 else 0.6
		ultima = e
		return e
	_t_seguinte = 0.0
	if not roteiro.is_empty():
		e = _roteiro(eu, op, e, frente, dist, dt)
		ultima = e
		return e
	espera -= dt; tempo_plano -= dt; _pausa_esp -= dt
	if eu.estado == "especial" and _estado_ant != "especial":
		_pausa_esp = _RITMO * rng.randf_range(PAUSA_ESPECIAL[0], PAUSA_ESPECIAL[1]) / clampf(ritmo, 0.8, 1.4); _esp_usado = _esp_pedido
	_estado_ant = eu.estado
	# emenda: o golpe fraco encostou; às vezes continua com jab/direto ou solta um especial (uma rolagem por golpe)
	if eu.estado == "golpe" and eu.contato_golpe != "":
		if not _viu_contato:
			_viu_contato = true
			var pegou: bool = eu.contato_golpe == "acertou"
			if eu._levantou:   # o rival subiu: pula atrás (o toque para cima fica guardado durante o congelamento)
				if rng.randf() < 0.25 + reacao * 0.8:
					e["y"] = -1.0; plano = "pulo_frente"; _apertou = true; tempo_plano = 0.9
					ultima = e
					return e
			elif rng.randf() < (0.3 + reacao * 0.8 if pegou else reacao * 0.55):   # acertou: quase sempre continua a sequência
				var fecha := _fecha_com_especial(eu) if pegou and _pausa_esp <= 3.0 and rng.randf() < 0.6 else -1
				var ek := [1.0, fecha] if fecha >= 0 else _escolher(eu, op, dist, "")
				if fecha >= 0: _esp_pedido = fecha; _esp_forca = "forte"
				if fecha >= 0 or eu.golpe.get("forca", "") == "fraco" and float(ek[0]) >= 0.35 and (eu.emendas().is_empty() or rng.randf() < 0.4):
					e["especial" if ek[1] == 0 else "especial2"] = true; e["forca"] = _esp_forca
				else: _emenda(eu, e, pegou)
				if not stats.is_empty(): _contar(eu, e)
				ultima = e
				return e
	else: _viu_contato = false
	# agarrado: às vezes repete o comando (→ + soco forte) a tempo de escapar
	if eu.estado == "agarrado":
		if not _tentou_escapar:
			_tentou_escapar = true
			if rng.randf() < reacao * 0.8: e["direto"] = true; e["x"] = frente
		ultima = e
		return e
	_tentou_escapar = false
	if eu.estado == "caido":   # às vezes levanta rápido, às vezes demora, às vezes rola para trás (senão o rival decora o tempo)
		if not _caiu: _caiu = true; _quer_rolar = rng.randf() < (0.4 if dist < 110.0 else 0.15)
		e["rapido"] = int(eu._relogio * 0.7 + eu.jogador) % 2 == 0
		if _quer_rolar: e["x"] = -frente
		ultima = e
		return e
	_caiu = false
	# defendeu: às vezes repele, mais se está sendo encurralada ou com a guarda no fim
	if eu.estado != "defendendo": _repele = false
	elif eu.defesas != _defesas_vistas:
		_defesas_vistas = eu.defesas
		var aperto := 2.0 if absf(eu.position.x) > eu.limite_x - 60.0 or eu.guarda < 65.0 else 1.0
		if eu.guarda >= Lutador.REPELIR_CUSTO and dist < 120.0 and op.estado == "golpe" and rng.randf() < reacao * 0.22 * aperto: _repele = true
	if _repele:   # segura o comando até sair: no congelamento da defesa ele ainda não vale
		e["x"] = frente; e["direto"] = true; ultima = e
		return e
	_op_defendeu = 0.0 if op.estado == "defendendo" else _op_defendeu + dt
	# ----- reações (uma rolagem por ameaça) -----
	var ameaca := _ameaca(eu, op, dist)
	if ameaca != "" and ameaca != _ameaca_vista:
		_ameaca_vista = ameaca
		eu.cpu_perfeita = rng.randf() < reacao * 0.16
		# (18/12) um especial que responde a esta ameaça (bolso/espelho/armadura contra projétil e golpe,
		# raízes/cúpula/grade contra pulo, mergulho/passo por baixo do projétil)
		var resp := _escolher(eu, op, dist, ameaca)
		if Lutador._dbg_esp: print("[cpu] ", eu.personagem, " ameaca=", ameaca, " resp=", resp, " estado=", eu.estado)
		if rng.randf() < reacao * 1.3 and float(resp[0]) >= 0.5 and eu.estado in ["parado", "andando", "agachado"]:
			plano = "especial"; _esp_k = resp[1]; tempo_plano = 0.3; _apertou = false
		elif rng.randf() < minf(0.9, reacao * (1.0 + _da_para_ver(op))) * _jeito(eu, "defesa") and plano not in ["pulo_frente"]:
			match ameaca:
				"projetil_longe":
					plano = "pulo_frente" if rng.randf() < 0.45 else "defender"
					_defesa_baixa = _projetil_baixo(op)
					if _projetil_tipo(op) == "nuvem":
						plano = "defender"; _defesa_baixa = true
				"projetil":
					plano = "defender"; _defesa_baixa = _projetil_baixo(op)
				"ar":
					plano = "antiaereo" if rng.randf() < 0.35 and dist < 110 else "defender"
					_defesa_baixa = false
					if eu.esp.get("tipo", "") == "pilar" and _pausa_esp <= 3.0 and _vale_especial(eu, op, dist) > 0.6 and rng.randf() < 0.6:
						plano = "especial"; _esp_k = 0; _esp_pedido = 0
				_:
					plano = "defender"
					_defesa_baixa = op.altura_golpe() == "baixo" or (op.altura_golpe() == "medio" and rng.randf() < 0.3)
			tempo_plano = 0.45; _apertou = false
	elif ameaca == "":
		_ameaca_vista = ""
	# o rival errou o golpe no vazio e ainda está recolhendo: castiga com um forte (ou chega arrancando)
	var errou: bool = op.estado == "golpe" and op.contato_golpe != "acertou" and not op.golpe.is_empty() and op.boneco.t > float(op.golpe["ativo"][1])
	if errou and not _viu_erro and eu.estado in ["parado", "andando", "agachado"]:
		_viu_erro = true
		if rng.randf() < reacao:
			var cg := _castigo(eu, op)
			if cg != "":
				e[BOTAO[cg][0]] = true; e["y"] = float(BOTAO[cg][1]); ultima = e; return e
			if _algum_alcanca(eu): plano = "atacar"; espera = 0.0; _apertou = false; tempo_plano = 0.3
			elif dist < 200.0: e["arranque"] = 1; plano = "atacar"; espera = 0.0; _apertou = false; tempo_plano = 0.45
	elif not errou: _viu_erro = false
	# ----- planos -----
	if tempo_plano <= 0.0 and eu.estado in ["parado", "andando", "agachado"]:
		_novo_plano(eu, op, dist)
	match plano:
		"aproximar", "recuar":
			var vai := 1 if plano == "aproximar" else -1
			e["x"] = frente * vai
			if not _apertou:   # uma vez por plano: talvez arranque em vez de só andar
				_apertou = true
				if eu.estado in ["parado", "andando"] and rng.randf() < (0.4 if vai > 0 and dist > 110.0 else (0.35 if vai < 0 else 0.0)): e["arranque"] = vai
		"agachar": e["y"] = 1.0
		"esperar": pass
		"defender":
			e["x"] = -frente
			if _defesa_baixa: e["y"] = 1.0
		"pulo_frente", "pulo_parado", "pulo_tras":
			if not _apertou and eu.estado in ["parado", "andando", "agachado"]:
				e["y"] = -1.0
				e["x"] = {"pulo_frente": frente, "pulo_parado": 0.0, "pulo_tras": -frente}[plano]
				_apertou = true
			elif eu.estado == "pulo" and eu.golpe.is_empty() and plano != "pulo_tras":
				# chuta/soca na descida quando está perto
				var dx := absf(op.position.x - eu.position.x)
				if (op.estado == "queda" and eu.tempo_estado > 0.2 and dx < 78.0) or (eu.vel.y > -60.0 and dx < 78.0):
					e["chute" if rng.randf() < 0.65 else "jab"] = true
		"antiaereo":
			if not _apertou:
				if eu.boneco.tem("gancho"):   # espera ele chegar na altura do gancho
					if op.vel.y > -40.0 and absf(op.position.x - eu.position.x) < 62.0: e["direto"] = true; e["y"] = 1.0; _apertou = true
				else: e["chute_alto" if rng.randf() < 0.5 else "direto"] = true; _apertou = true
		"atacar":
			if not _apertou and espera <= 0.0:
				if _atacar(eu, op, e, frente):
					_apertou = true; espera = rng.randf_range(0.35, 0.9) / ritmo
					tempo_plano = minf(tempo_plano, 0.3)
				else: e["x"] = frente   # nada alcança ainda: chega mais perto
			elif not _algum_alcanca(eu, 4.0): e["x"] = frente
		"especial":
			if not _apertou:
				e["especial" if _esp_k == 0 else "especial2"] = true; _apertou = true
				e["forca"] = _esp_forca
		"agarrar":   # anda colado e agarra (contra quem fica defendendo)
			if not _apertou:
				var kf := _k_tipo(eu, "forja")
				if kf >= 0 and _pausa_esp <= 0.0 and eu.pode_especial(kf) and dist <= float(eu.especiais[kf].get("alcance", 72.0)) - 4.0 \
						and eu.estado in ["parado", "andando"] and rng.randf() < 0.35:
					e["especial" if kf == 0 else "especial2"] = true; e["forca"] = "forte"; _apertou = true; _esp_pedido = kf   # Três Golpes de Forja
				elif dist <= Lutador.AGARRAO_DIST - 4.0 and eu.estado in ["parado", "andando"]:
					e["direto"] = true; e["x"] = frente; _apertou = true
				else: e["x"] = frente
	if not stats.is_empty(): _contar(eu, e)
	ultima = e
	return e

## o golpe mais forte que alcança e sai antes de o rival terminar de recolher o dele ("" = nenhum)
func _castigo(eu: Lutador, op: Lutador) -> String:
	var resta: float = (float(op.golpe["fim"]) - op.boneco.t) / maxf(0.1, float(op.golpe["vel"]) * float(op.golpe["volta"]))
	var melhor := ""; var dano := 0.0
	for g in BOTAO:
		var d: Dictionary = eu.golpes[g]
		if g == "gancho" and not eu.boneco.tem("gancho"): continue
		if float(d["ativo"][0]) / (float(d["vel"]) * float(d["acel"])) > resta or not eu.golpe_alcanca(g, FOLGA_CPU): continue
		if op.agachado and d.get("so_em_pe", false): continue
		if float(d["dano"]) > dano: dano = float(d["dano"]); melhor = g
	return melhor

## jeito de lutar do estilo (Estilos "cpu"): multiplicador de "agarra", "pulo", "recuo" ou "defesa"
func _jeito(eu: Lutador, k: String) -> float:
	return float(eu.estilo.get("cpu", {}).get(k, 1.0))

## continua a sequência do estilo: prefere o que levanta o rival quando já dá
func _emenda(eu: Lutador, e: Dictionary, pegou := true) -> void:
	var op := eu.emendas()
	# passo do estilo: Kali gruda depois do golpe, Esgrima sai quando o rival defende
	var ps := int(eu.estilo.get("passo", 0))
	if (ps == 1 and rng.randf() < (0.3 if op.size() > 0 else 0.7)) or (ps == -1 and not pegou and rng.randf() < 0.75):
		e["arranque"] = ps
		if ps == 1: plano = "atacar"; espera = 0.0; _apertou = false; tempo_plano = 0.35
		return
	if eu.estilo.get("pula", false) and eu.golpe.get("forca", "") == "fraco" and rng.randf() < 0.35:
		e["y"] = -1.0; plano = "pulo_frente"; _apertou = true; tempo_plano = 0.9; return
	if op.is_empty(): return
	var g: String = op[rng.randi() % op.size()]
	for o in op:
		if eu.corrente + 1 >= int(eu.golpes[o].get("levanta_min", 99)) and rng.randf() < 0.6: g = o
	e[BOTAO[g][0]] = true
	if g == "rasteira": e["chute"] = true
	e["y"] = float(BOTAO[g][1])

## estatística para o --soak: tempo parada, empurrando a parede, sequência do mesmo botão
func _contar(eu: Lutador, e: Dictionary) -> void:
	stats["quadros"] = stats.get("quadros", 0) + 1
	var botao := ""
	for b in ["especial", "chute_alto", "direto", "chute", "jab"]:
		if e.get(b, false):
			botao = ("rasteira" if b == "chute" else "soco_baixo") if e["y"] > 0.5 and b in ["chute", "jab"] else b
			break
	var nada: bool = botao == "" and e["x"] == 0.0 and e["y"] == 0.0
	if nada and eu.estado == "parado": stats["parado"] = stats.get("parado", 0) + 1
	_ocioso = _ocioso + 1 if nada and eu.estado == "parado" else 0
	stats["ocioso_max"] = maxi(stats.get("ocioso_max", 0), _ocioso)
	var na_parede: bool = absf(eu.position.x) >= eu.limite_x - 1.0 and e["x"] != 0.0 and signf(e["x"]) == signf(eu.position.x)
	_parede = _parede + 1 if na_parede else 0
	stats["parede_max"] = maxi(stats.get("parede_max", 0), _parede)
	if botao != "":
		var bs: Dictionary = stats.get("botoes", {})
		bs[botao] = bs.get(botao, 0) + 1; stats["botoes"] = bs
		_seq = _seq + 1 if botao == _ultimo_botao else 1
		_ultimo_botao = botao
		stats["seq_max"] = maxi(stats.get("seq_max", 0), _seq)

func _novo_plano(eu: Lutador, op: Lutador, dist: float) -> void:
	var r := rng.randf()
	_apertou = false
	tempo_plano = rng.randf_range(0.3, 0.75) / ritmo
	var ch := _escolher(eu, op, dist, "")
	if rng.randf() < float(ch[0]) * 0.45:
		plano = "especial"; _esp_k = ch[1]; return
	# o oponente defendeu há pouco (ou está agachado esperando): às vezes vai colado para o agarrão
	if dist < 140.0 and (_op_defendeu < 1.2 or op.estado == "agachado") and rng.randf() < 0.3 * agressividade / 0.55 * _jeito(eu, "agarra"):
		plano = "agarrar"; tempo_plano = 0.9 / ritmo; return
	var longe := _maior_alcance(eu, op)   # até onde o golpe mais comprido dele pega o corpo do oponente
	# lutar recuando só serve para quem alcança de longe: a Iskra tem bastão curto e apanhava sem encostar em ninguém
	var pj := _jeito(eu, "pulo"); var rc := lerpf(minf(1.0, _jeito(eu, "recuo")), _jeito(eu, "recuo"), clampf((longe - 85.0) / 50.0, 0.0, 1.0))
	if dist > longe + 110.0:
		if r < 0.75 - 0.2 * pj: plano = "aproximar"
		elif r < 0.75: plano = "pulo_frente"
		else: plano = "esperar"
	elif dist > longe + 8.0:
		if r < 0.62 - 0.2 * pj: plano = "aproximar"
		elif r < 0.62: plano = "pulo_frente"
		elif r < 0.62 + 0.14 * rc: plano = "recuar"
		elif r < 0.76 + 0.14 * rc: plano = "agachar"
		else: plano = "esperar"
	else:
		if r < agressividade: plano = "atacar"
		elif r < agressividade + 0.12 * rc: plano = "recuar"
		elif r < agressividade + 0.22: plano = "agachar"
		elif r < agressividade + 0.3: plano = "pulo_tras" if rng.randf() < 0.5 else "pulo_parado"
		else: plano = "esperar"

func _livre_especial(eu: Lutador) -> bool:
	return eu.projetil == null or not is_instance_valid(eu.projetil)

## (18/12) escolhe entre os especiais do lutador: [valor 0..1, índice]; "reage" = ameaça vista agora
## (projetil, projetil_longe, ar, golpe). Também decide a força (_esp_forca) pela distância.
func _escolher(eu: Lutador, op: Lutador, dist: float, reage: String) -> Array:
	var melhor := [0.0, 0]
	# responder a uma ameaça (projétil, pulo) pode vir um pouco antes do fim da pausa
	if _pausa_esp > (3.0 if reage != "" else 0.0): return melhor
	for k in eu.especiais.size():
		if not eu.pode_especial(k): continue
		var e: Dictionary = eu.especiais[k]
		if e.has("catalisador") and eu.frascos >= 3: e = e["catalisador"]
		var v := _vale_um(eu, op, dist, e, reage) * rng.randf_range(0.7, 1.3)   # sorteio: os dois especiais aparecem
		if k == _esp_usado: v *= 0.55
		if v > float(melhor[0]): melhor = [minf(v, 1.0), k]
	if float(melhor[0]) > 0.0:
		_esp_pedido = melhor[1]
		var e2: Dictionary = eu.especiais[melhor[1]]
		_esp_forca = "forte"
		match e2.get("tipo", ""):
			"semente": _esp_forca = "fraco" if dist < 80.0 else ("ambos" if dist < 120.0 else "forte")
			"grade": _esp_forca = "fraco" if dist < 105.0 else "forte"
			"selo": _esp_forca = "fraco" if rng.randf() < 0.4 else "forte"
			"mola": _esp_forca = "fraco" if dist < 105.0 else "forte"
			"duna": _esp_forca = "fraco" if dist < 125.0 else "forte"
	return melhor

## o especial de mais dano que ainda liga neste golpe (-1 = nenhum)
func _fecha_com_especial(eu: Lutador) -> int:
	var melhor := -1; var dano := 0.0
	for k in eu.especiais.size():
		if eu.especial_liga(k) and float(eu.especiais[k].get("dano", 60.0)) * (0.6 if k == _esp_usado else 1.0) > dano:
			melhor = k; dano = float(eu.especiais[k].get("dano", 60.0)) * (0.6 if k == _esp_usado else 1.0)
	return melhor

func _k_tipo(eu: Lutador, tipo: String) -> int:
	for k in eu.especiais.size():
		if eu.especiais[k].get("tipo", "") == tipo: return k
	return -1

func _vale_um(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	var tipo: String = e.get("tipo", "reto")
	var alc := float(e.get("alcance", 0.0))
	var chao := not op.no_ar() and op.position.y > -10.0
	var nv := Especiais.novo(tipo)
	if nv: return nv.vale(eu, op, dist, e, reage)
	match tipo:
		"selo", "agulha", "joia", "catalisador":
			if reage != "": return 0.0
			if alc > 0.0 and dist > alc + 30.0: return 0.1
			return 0.7 if dist > 140.0 else (0.35 if dist > 95.0 else 0.05)
		"palavra":
			if reage != "": return 0.0
			return 0.6 if dist > 70.0 and dist < alc + 10.0 else 0.05
		"ancora":
			if reage != "": return 0.0
			return 0.65 if dist > 60.0 and dist < alc + 25.0 else 0.05
		"grade":
			if reage == "ar" and dist < 130.0: return 0.55
			if reage != "": return 0.0
			return 0.35 if dist > 60.0 and dist < 150.0 else 0.05
		"semente":
			if reage != "": return 0.0
			return 0.35 if dist > 40.0 and dist < 150.0 else 0.05
		"lanterna":
			if reage != "": return 0.0
			return 0.4 if dist > 100.0 else 0.08
		"inverno":
			if reage != "" or not chao: return 0.0
			return 0.45 if dist > 60.0 and dist < alc else 0.05
		"duna":
			if reage != "" or not chao: return 0.0
			return 0.45 if dist > 60.0 and dist < 300.0 else 0.05
		"muralha":
			if reage == "ar" and dist < 110.0: return 0.9
			return 0.0
		"cupula":
			if reage in ["ar", "golpe"] and dist < 80.0: return 0.6
			if reage == "projetil": return 0.5
			if reage != "": return 0.0
			return 0.42 if dist < float(e.get("raio", 54.0)) + 18.0 else 0.0
		"sino":
			if reage != "": return 0.0
			return 0.4 if dist < 95.0 and chao else 0.03
		"voo":
			if reage != "": return 0.0
			return 0.4 if dist > 80.0 and dist < 210.0 else 0.05
		"forja":
			if reage != "" or not chao or op.estado in ["caido", "levantando", "rolando", "queda"]: return 0.0
			if dist <= float(e.get("alcance", 72.0)) - 4.0: return 0.9 if op.estado == "defendendo" else 0.6
			return 0.0
		"armadura":
			if reage == "golpe" and dist < 95.0: return 0.55
			if reage == "projetil": return 0.45
			return 0.0
		"espelho":
			if reage in ["golpe", "projetil"]: return 0.6
			return 0.0
		"bolso":
			if reage in ["projetil", "projetil_longe"]: return 0.85
			return 0.0
		"duelo":
			if reage != "": return 0.0
			return 0.45 if dist < 100.0 else 0.03   # (18/12) a estocada alcança ~114 px
		"mola":
			if reage != "": return 0.0
			return 0.4 if dist > 60.0 and dist < 145.0 else 0.03
		"passo":
			if reage == "projetil_longe": return 0.6
			if reage != "": return 0.0
			return 0.45 if dist > 120.0 else 0.05
		"mergulho", "nado":
			if reage == "projetil_longe" and dist < alc + 10.0: return 0.55
			if reage != "" or not chao: return 0.0
			return 0.55 if dist > 70.0 and dist < alc + 20.0 else 0.04
		"geracoes":
			if reage != "": return 0.0
			return 0.45 if dist > 45.0 and dist < 120.0 else 0.04
	if reage != "": return 0.0
	return _vale_especial(eu, op, dist)

func _projetil_tipo(op: Lutador) -> String:
	if op.projetil == null or not is_instance_valid(op.projetil): return ""
	return op.projetil.tipo

## Quanto vale soltar o especial agora (0 = nada, 1 = ótimo), pelo tipo e pelos números dele.
func _vale_especial(eu: Lutador, op: Lutador, dist: float) -> float:
	if not _livre_especial(eu): return 0.0
	var e: Dictionary = eu.esp
	var tipo: String = e.get("tipo", "reto")
	var alc := float(e.get("alcance", 0.0))
	match tipo:
		"reto", "quique":
			if alc > 0.0 and dist > alc + 30.0: return 0.1
			return 0.7 if dist > 140.0 else (0.35 if dist > 95.0 else 0.05)
		"rasteiro":
			if op.no_ar(): return 0.0
			return 0.7 if dist > 140.0 else (0.35 if dist > 95.0 else 0.05)
		"onda":
			if dist > alc + 30.0: return 0.15
			return 0.65 if dist > 90.0 else 0.1
		"nuvem":
			if op.agachado: return 0.05
			if dist > alc + 30.0: return 0.15
			return 0.6 if dist > 100.0 else 0.15
		"arco":
			# onde o frasco cai (saindo na altura do peito)
			var g := float(e.get("gravidade", 520.0)); var vy := float(e.get("vy", 230.0)); var y0 := 60.0
			var tv := (vy + sqrt(vy * vy + 2.0 * g * y0)) / g
			var queda := float(e.get("vel", 150.0)) * tv + 20.0
			if absf(dist - queda) < 40.0: return 0.75
			return 0.25 if dist > 90.0 else 0.05
		"fisga":
			if dist > 60.0 and dist < alc + 25.0: return 0.7
			return 0.05
		"investida":
			var d := float(e.get("distancia", 95.0))
			if dist > 50.0 and dist < d + 45.0: return 0.6
			return 0.05
		"pilar":
			# onde o oponente vai estar quando o pilar surgir
			var d := float(e.get("dist", 100.0))
			var demora := eu.t_lancar / float(e.get("vel_anim", 1.2)) + float(e.get("atraso", 0.18))
			var vx: float = op.vel.x if op.no_ar() else 0.0
			var futuro: float = absf(op.position.x + vx * demora - eu.position.x)
			if absf(futuro - d) < 30.0: return 0.9 if op.no_ar() else 0.5
			return 0.03
		"teleporte":
			if dist > 130.0: return 0.45
			return 0.1 if dist > 70.0 else 0.03
	return 0.3

const FOLGA_CPU := 9.0   # px: a estimativa de alcance é um pouco otimista (perna é mais fina que o tronco)
const BOTAO := {"jab": ["jab", 0.0], "direto": ["direto", 0.0], "chute": ["chute", 0.0], "chute_alto": ["chute_alto", 0.0],
	"soco_baixo": ["jab", 1.0], "rasteira": ["chute", 1.0], "gancho": ["direto", 1.0]}

func _maior_alcance(eu: Lutador, op: Lutador) -> float:
	var mx := 0.0
	for g in BOTAO: mx = maxf(mx, float(eu.golpes[g].get("alcance", 60.0)))
	return mx + op.frente_corpo() - FOLGA_CPU

func _algum_alcanca(eu: Lutador, extra := 0.0) -> bool:
	for g in BOTAO:
		if eu.golpe_alcanca(g, FOLGA_CPU + extra): return true
	return false

## escolhe um golpe que alcança de verdade (ponta do desenho vs corpo do oponente). Devolve false se nenhum pega.
func _atacar(eu: Lutador, op: Lutador, e: Dictionary, frente: float) -> bool:
	var dist := absf(op.position.x - eu.position.x)
	# contra quem fica só defendendo: agarrão colado, golpe alto (pula a guarda baixa) ou golpe baixo (pega a alta)
	if _op_defendeu < 0.8 and rng.randf() < 0.55:
		if dist <= Lutador.AGARRAO_DIST - 4.0 and rng.randf() < 0.6:
			e["direto"] = true; e["x"] = frente; return true
		if op.agachado and dist < 120.0:
			e["chute_alto"] = true; e["x"] = frente; return true
		if not op.agachado and eu.golpe_alcanca("rasteira", FOLGA_CPU):
			e["chute"] = true; e["y"] = 1.0; return true
	var opcoes := []
	var pesos: Dictionary = eu.estilo.get("cpu", {}).get("pesos", {"jab": 1.2, "direto": 1.0, "chute": 1.0, "chute_alto": 0.6, "soco_baixo": 0.8, "rasteira": 0.9})
	for g in BOTAO:
		if g == "chute_alto" and op.agachado: continue   # passa por cima de quem está agachado
		if g == "gancho" and not eu.boneco.tem("gancho"): continue
		if eu.golpe_alcanca(g, FOLGA_CPU): opcoes.append(g)
	if opcoes.is_empty(): return false
	var total := 0.0
	for g in opcoes: total += float(pesos.get(g, 0.2))
	var r := rng.randf() * total
	var escolhido: String = opcoes[-1]
	for g in opcoes:
		r -= float(pesos.get(g, 0.2))
		if r <= 0.0: escolhido = g; break
	e[BOTAO[escolhido][0]] = true
	if BOTAO[escolhido][1] > 0.0: e["y"] = 1.0
	return true

## golpe lento que vem de longe dá tempo de ver e defender, como para uma pessoa (0 = não dá, 1 = dá de sobra)
func _da_para_ver(op: Lutador) -> float:
	if op.estado != "golpe" or op.golpe.is_empty(): return 0.0
	var sai := float(op.golpe["ativo"][0]) / maxf(0.1, float(op.golpe["vel"]) * float(op.golpe.get("acel", 1.0))) * 60.0
	return clampf((sai - 12.0) / 10.0, 0.0, 1.0) * clampf((float(op.golpe.get("alcance", 0.0)) - 110.0) / 40.0, 0.0, 1.0)

## que perigo está vindo: "" (nenhum), "golpe", "ar", "projetil" (perto), "projetil_longe"
func _ameaca(eu: Lutador, op: Lutador, dist: float) -> String:
	if op.projetil and is_instance_valid(op.projetil):
		var pr: Node2D = op.projetil
		var dxp: float = (eu.position.x - pr.position.x) * pr.dir
		if dxp > 0.0 and dxp < 170.0:
			return "projetil" if dxp < 80.0 else "projetil_longe"
	# arma comprida ameaça de mais longe: sem isto ninguém defendia um golpe que chega a 160 px
	if op.atacando() and dist < maxf(125.0, float(op.golpe.get("alcance", 0.0)) + eu.frente_corpo() + 6.0):
		return "ar" if op.no_ar() else "golpe"
	if op.estado == "pulo" and dist < 140.0 and op.vel.y > -100.0: return "ar"
	return ""

func _projetil_baixo(op: Lutador) -> bool:
	if op.projetil == null or not is_instance_valid(op.projetil): return false
	return op.projetil.golpe.get("altura", "") == "baixo" or op.projetil.tipo == "nuvem"

# ---------------- roteiro (capturas) ----------------
func _duracao_passo(passo: String) -> float:
	var partes := passo.split(":")
	if partes.size() > 1: return float(partes[1])
	return PASSOS.get(passo, 1.0)

func _roteiro(eu: Lutador, op: Lutador, e: Dictionary, frente: float, dist: float, dt: float) -> Dictionary:
	_t_passo += dt
	# um passo pode trazer a duração: "parado:0.4"
	if _passo < 0 or _t_passo >= _duracao_passo(roteiro[_passo]):
		_passo = (_passo + 1) % roteiro.size()
		_t_passo = 0.0; _apertou = false
	var p: String = String(roteiro[_passo]).split(":")[0]
	var livre := eu.estado in ["parado", "andando", "agachado"]
	match p:
		"andar": e["x"] = frente
		"recuar": e["x"] = -frente
		"aproxima":
			if dist > 62.0: e["x"] = frente
			else: _t_passo = 99.0
		"agacha": e["y"] = 1.0
		"defesa": e["x"] = -frente
		"defesa_baixa": e["x"] = -frente; e["y"] = 1.0
		"pulo", "pulo_parado", "pulo_tras", "pulo_soco":
			if not _apertou and livre:
				e["y"] = -1.0; _apertou = true
				e["x"] = frente if p in ["pulo", "pulo_soco"] else (-frente if p == "pulo_tras" else 0.0)
			elif eu.estado == "pulo" and eu.golpe.is_empty() and eu.vel.y > -80.0 and p != "pulo_tras":
				e["jab" if p == "pulo_soco" else "chute"] = true
		"plana":    # pula e segura para cima e para a frente até o chão (Cambara)
			e["y"] = -1.0 if eu.estado == "pulo" or not _apertou else 0.0; e["x"] = frente
			if livre: _apertou = true
		"soco", "direto", "chute", "chute_alto":
			if not _apertou and livre:
				e[{"soco": "jab"}.get(p, p)] = true; _apertou = true
		"soco_baixo", "rasteira", "gancho":
			e["y"] = 1.0
			if not _apertou and livre and _t_passo > 0.1:
				e[{"soco_baixo": "jab", "rasteira": "chute", "gancho": "direto"}[p]] = true; _apertou = true
		"repele":   # defende e, no meio da defesa, → + soco forte
			if op.atacando(): e["x"] = -frente
			if eu.estado == "defendendo": e["x"] = frente; e["direto"] = true
		"perfeita": e["x"] = -frente if op.atacando() else 0.0; eu.cpu_perfeita = true
		"rola": e["x"] = -frente if eu.estado in ["caido", "queda"] else 0.0
		"especial", "especial1":
			if not _apertou and livre: e["especial"] = true; _apertou = true; e["forca"] = _forca_roteiro
		"especial2":
			if not _apertou and livre: e["especial2"] = true; _apertou = true; e["forca"] = _forca_roteiro
	return e

const ATAQUES_TREINO := ["direto", "jab", "direto", "chute"]
var _t_ataque := 0.0
var _n_ataque := 0
## boneco do modo treino: só defende quando vem golpe (segurar trás sem ameaça faria ele andar para longe)
func _boneco_treino(eu: Lutador, op: Lutador, e: Dictionary, frente: float, dist: float) -> Dictionary:
	var vem := _ameaca(eu, op, dist) != ""
	match modo_treino:
		"defende":
			if vem: e["x"] = -frente
		"defende_baixo":
			e["y"] = 1.0
			if vem: e["x"] = -frente
		"agachado": e["y"] = 1.0
		"pula":
			if eu.estado in ["parado", "andando", "agachado"]: e["y"] = -1.0
		"ataca":   # para treinar a defesa perfeita: chega perto e bate sempre no mesmo ritmo, um golpe de cada vez
			_t_ataque += eu.get_physics_process_delta_time()
			if eu.estado in ["parado", "andando"]:
				var g: String = ATAQUES_TREINO[_n_ataque % ATAQUES_TREINO.size()]
				if op.estado in ["caido", "levantando", "rolando", "queda"]: _t_ataque = 0.4
				elif not eu.golpe_alcanca(g, -6.0): e["x"] = frente
				elif _t_ataque > 1.4: e[g] = true; _t_ataque = 0.0; _n_ataque += 1
	return e
