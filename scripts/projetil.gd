extends Node2D
class_name Projetil
## Projétil do golpe especial, dirigido pelos dados do especial (Personagens.DADOS[id]["especial"]):
##   reto      voa reto (a posição é o centro)               rasteiro  anda rente ao chão (posição no chão)
##   arco      sobe e cai com gravidade; estoura no chão     onda      lenta, cresce, some no fim do alcance
##   nuvem     lenta na altura da cabeça; não acerta agachado
##   pilar     surge do chão num ponto fixo depois de um atraso (posição no chão)
##   quique    quica no chão avançando                        fisga     arpão rápido que volta e puxa o oponente
## (investida e teleporte não têm projétil: o Lutador cuida.)
## O main.gd cuida das colisões (com o oponente e com o projétil do outro): pergunta ativo(), retangulo(),
## nao_acerta(alvo) e chama apos_acerto(alvo) / explodir().

const ATRITO := 900.0      # desaceleração do empurrão no chão (igual à do Lutador)

var dono: Node2D           # Lutador
var tipo := "reto"
var esp := {}
var dir := 1
var vel := 200.0
var v := Vector2.ZERO      # arco / quique
var golpe := {}            # dados de dano no formato de Lutador.receber
var caixa := Rect2()       # caixa de acerto relativa à posição (pixels, olhando para a direita)
var caixa_base := Rect2()
var vivo := true
var congelado := 0.0
var tempo := 0.0
var t_fase := 0.0
var fase := "voo"          # espera (pilar), voo, estouro (arco), volta (fisga)
var x0 := 0.0
var alcance := 0.0         # 0 = sem limite (sai da tela)
var duracao := 0.0
var anula := true
var quiques := 0
var visual: FX.FxSprite
var osso_corrente := "hand_l"
var saida_corrente := Vector2.ZERO
var _cores_corrente := [Color8(40, 34, 44), Color8(120, 130, 132)]

## monta os dados de dano do especial (usado também pela investida/teleporte do Lutador)
## extras que passam do especial para o golpe (Lutador.receber trata cada um)
const EXTRAS := ["prende", "prende_pose", "prende_def", "lanca", "sem_especial", "lenta", "esp_id", "puxa"]

static func golpe_de(e: Dictionary, de_projetil: bool) -> Dictionary:
	var t: String = e.get("tipo", "reto")
	var g := {"nome": "especial", "dano": float(e.get("dano", 100.0)), "atordoa": float(e.get("atordoa", 0.55)),
		"defesa": float(e.get("defesa", 0.36)), "empurra": float(e.get("empurra", 40.0 if t == "fisga" else 120.0)),
		"altura": e.get("altura", "medio"), "hitstop": float(e.get("hitstop", 0.11)), "forca": "especial",
		"chip": float(e.get("chip", 14.0)), "som": t, "projetil": de_projetil, "derruba": bool(e.get("derruba", false))}
	for k in EXTRAS:
		if e.has(k): g[k] = e[k]
	return g

const CAIXAS := {
	"reto": Rect2(-14, -6, 38, 12), "rasteiro": Rect2(-12, -28, 34, 28), "arco": Rect2(-7, -7, 14, 14),
	"onda": Rect2(-12, -40, 24, 80), "nuvem": Rect2(-20, -12, 40, 24), "pilar": Rect2(-14, -84, 28, 84),
	"quique": Rect2(-10, -10, 20, 20), "fisga": Rect2(-10, -5, 22, 10),
}

## a posição do nó já deve estar definida (ponto de saída) antes de chamar
func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
	dono = dono_; esp = esp_; dir = dir_
	tipo = esp.get("tipo", "reto")
	vel = float(esp.get("vel", 200.0))
	golpe = golpe_de(esp, true)
	var c = esp.get("caixa", null)
	caixa_base = Rect2(c[0], c[1], c[2], c[3]) if c is Array and c.size() == 4 else CAIXAS.get(tipo, CAIXAS["reto"])
	caixa = caixa_base
	alcance = float(esp.get("alcance", 0.0))
	duracao = float(esp.get("duracao", 0.0))
	anula = bool(esp.get("anula", true))
	x0 = position.x
	z_index = 20
	match tipo:
		"arco":
			v = Vector2(dir * vel, -float(esp.get("vy", 230.0)))
		"quique":
			v = Vector2(dir * vel, float(esp.get("vy", -60.0)))
		"onda":
			if alcance <= 0.0: alcance = 180.0
		"nuvem":
			if alcance <= 0.0 and duracao <= 0.0: alcance = 230.0
		"pilar":
			fase = "espera"
			if duracao <= 0.0: duracao = 0.5
		"fisga":
			if alcance <= 0.0: alcance = 150.0
			osso_corrente = esp.get("_osso", "hand_l")
			var s = esp.get("saida", [6, 0])
			saida_corrente = Vector2(s[0], s[1])
			var cc = esp.get("cor_corrente", null)
			if cc is Array and cc.size() == 2: _cores_corrente = cc
	if fase != "espera": _criar_visual()
	if tipo == "onda": _crescer(0.0)

func _criar_visual() -> void:
	var nome: String = esp.get("fx_voo", "")
	if nome == "" or not FX.tem(nome): return
	visual = FX.criar(nome, dir)
	if tipo == "pilar": visual.segurar = bool(esp.get("segura_visual", true))
	add_child(visual)

## pode anular (e ser anulado por) um projétil do outro lado
func pode_anular() -> bool:
	return ativo() and anula

## barreira que segura projéteis do outro (Grade, Cúpula, Bolso): ver ObjEsp
func e_barreira() -> bool:
	return false

func absorver(_pr: Projetil) -> void:
	pass

## o alvo deve se preocupar (segurar trás mostra a defesa; a CPU reage)
func ameaca() -> bool:
	return true

## projétil "de voo", que uma barreira segura (e que o Bolso Sem Fundo do Thallow rouba)
func voador() -> bool:
	return tipo in ["reto", "rasteiro", "arco", "onda", "nuvem", "quique", "fisga"]

## a caixa de acerto vale agora?
func ativo() -> bool:
	return vivo and fase in ["voo", "estouro"] and _round_valendo()

## o round ainda vale para este projétil: o lançador existe, não foi nocauteado e o round não acabou
## (no fim do round, por nocaute ou por tempo, o main tira o controle dos dois). Sem isso um projétil já
## no ar acertava o vencedor depois do NOCAUTE! ou mudava a vida depois do TEMPO!.
func _round_valendo() -> bool:
	return is_instance_valid(dono) and dono.controle and dono.estado != "nocaute"

## o lançador está apanhando (a corrente da fisga solta)
func _dono_golpeado() -> bool:
	return not is_instance_valid(dono) or dono.estado in ["atordoado", "queda", "caido", "nocaute"]

## "nuvem" (ou so_em_pe): passa por cima de quem está agachado
func nao_acerta(alvo: Node2D) -> bool:
	var so_em_pe: bool = esp.get("so_em_pe", tipo == "nuvem")
	if not so_em_pe: return false
	return alvo.agachado or (alvo.ultima.get("y", 0.0) > 0.5 and not alvo.no_ar())

func _physics_process(dt: float) -> void:
	if not vivo: return
	if congelado > 0.0:
		congelado -= dt
		if visual: visual.vel = 0.0
		return
	if visual: visual.vel = 1.0
	if fase != "volta" and not _round_valendo():
		explodir(); return
	tempo += dt; t_fase += dt
	match tipo:
		"arco": _arco(dt)
		"quique": _quique(dt)
		"pilar": _pilar()
		"fisga": _fisga(dt)
		"onda":
			position.x += dir * vel * dt
			_crescer(absf(position.x - x0) / alcance)
		_:
			position.x += dir * vel * dt
	if not vivo: return
	if fase == "voo" and tipo != "pilar":
		if alcance > 0.0 and absf(position.x - x0) >= alcance:
			if tipo == "fisga": _voltar()
			else: explodir()
		elif duracao > 0.0 and tempo >= duracao:
			explodir()
	if tipo == "fisga": queue_redraw()

func _crescer(k: float) -> void:
	k = clampf(k, 0.0, 1.0)
	var s := lerpf(float(esp.get("cresce", 0.55)), 1.0, k)
	caixa = Rect2(caixa_base.position * s, caixa_base.size * s)
	var ev = esp.get("escala_visual", null)
	if visual and ev is Array and ev.size() == 2:
		var e := lerpf(float(ev[0]), float(ev[1]), k)
		visual.scale = Vector2(e, e)

func _arco(dt: float) -> void:
	if fase == "estouro":
		if t_fase > 0.07: vivo = false; queue_free()
		return
	v.y += float(esp.get("gravidade", 520.0)) * dt
	position += v * dt
	if visual and esp.get("giro", false):
		visual.rotation = atan2(v.y, v.x) if dir > 0 else atan2(-v.y, -v.x)
	if position.y >= 0.0 and v.y > 0.0:
		_estourar()

## o frasco toca o chão: área de estouro por um instante (acerta quem estiver perto) e o FX de fim
func _estourar() -> void:
	position.y = 0.0
	fase = "estouro"; t_fase = 0.0
	var r := float(esp.get("raio_estouro", 20.0))
	caixa = Rect2(-r, -r * 1.5, r * 2.0, r * 1.5)
	if visual: visual.visible = false
	_fx_fim(position)

func _quique(dt: float) -> void:
	v.y += float(esp.get("gravidade", 620.0)) * dt
	position += v * dt
	var r := float(esp.get("raio", 10.0))
	if position.y >= -r and v.y > 0.0:
		position.y = -r
		quiques += 1
		if quiques > int(esp.get("quiques", 4)):
			explodir(); return
		v.y = -float(esp.get("quique", 210.0))
		if get_parent(): FX.tocar(get_parent(), "poeira_pouso", Vector2(position.x, 0), dir, 9)

func _pilar() -> void:
	if fase == "espera":
		if t_fase >= float(esp.get("atraso", 0.18)):
			fase = "voo"; t_fase = 0.0
			_criar_visual()
		return
	if t_fase >= duracao: explodir()

func _fisga(dt: float) -> void:
	if fase == "voo":
		# lançador golpeado com o arpão no ar: a corrente solta e o arpão some (não acerta nem puxa)
		if _dono_golpeado():
			vivo = false; queue_free(); return
		position.x += dir * vel * dt
	elif fase == "volta":
		var alvo := _ponta_corrente()
		var d := alvo - position
		var passo := float(esp.get("vel_volta", vel * 1.2)) * dt
		if d.length() <= passo + 2.0 or _dono_golpeado():
			vivo = false; queue_free(); return
		position += d.normalized() * passo

func _ponta_corrente() -> Vector2:
	if not is_instance_valid(dono): return position
	var p: Vector2 = dono.posicao_osso(osso_corrente)
	return p + Vector2(dono.olhando * saida_corrente.x, saida_corrente.y)

func _voltar() -> void:
	fase = "volta"; t_fase = 0.0

func _draw() -> void:
	if tipo != "fisga" or not esp.get("corrente", true) or not is_instance_valid(dono): return
	# corrente entre o lançador e a cauda do arpão: ladrilhos do FX "fx_corrente" (se houver) ou elos de pixel
	var de := (_ponta_corrente() - position).round()
	var ate := Vector2(-dir * float(esp.get("corrente_de", 8.0)), 0)
	if (de - ate).x * dir > 0.0: return   # o arpão ainda não passou do lançador
	var nome_fx: String = esp.get("fx_corrente", "")
	var a := FX.anim(nome_fx) if nome_fx != "" else {}
	if not a.is_empty():
		var q: Dictionary = a["quadros"][0]
		var tex: Texture2D = q["tex"]
		var w := maxf(2.0, tex.get_width())
		var n := int(ceil(de.distance_to(ate) / w))
		for i in n:
			var p := ate.lerp(de, float(i) / maxf(1.0, n)).round()
			# ladrilho olhando para a direita: espelha junto com o arpão
			draw_set_transform(p, 0.0, Vector2(dir, 1))
			draw_texture(tex, -Vector2(q["origem"]))
		draw_set_transform(Vector2.ZERO, 0.0, Vector2.ONE)
		return
	var n2 := int(de.distance_to(ate) / 3.0)
	for i in n2:
		var p := ate.lerp(de, float(i) / maxf(1.0, n2)).round()
		draw_rect(Rect2(p.x - 1, p.y - 1, 3, 3), Color8(14, 10, 20))
		draw_rect(Rect2(p.x, p.y, 1 + (i % 2), 1), _cores_corrente[1] if i % 2 == 0 else _cores_corrente[0])

## caixa de acerto no mundo
func retangulo() -> Rect2:
	var r := caixa
	if dir < 0: r.position.x = -r.position.x - r.size.x
	r.position += position
	return r

## de que lado o golpe vem, para a defesa e o empurrão (o "de_x" de Lutador.receber): sempre do lado de onde o
## projétil veio. Usar a posição do projétil errava quando o centro dele já estava além do centro do alvo (pilar
## que surge entre o alvo e a Crysse, frasco que estoura atrás): segurar trás não defendia e o empurrão puxava o
## alvo para o lançador. Precisa do main.gd chamar receber(..., pr.origem_x(alvo)).
func origem_x(alvo: Node2D) -> float:
	return alvo.position.x - dir * 20.0

## chamado pelo main depois que o projétil pegou o alvo (defendido ou não)
func apos_acerto(alvo: Node2D) -> void:
	congelado = 0.0
	if tipo == "fisga":
		_fx_fim(position)
		if alvo.estado != "defendendo" and not _dono_golpeado(): _puxar(alvo)
		_voltar()
		return
	if tipo == "arco" and fase == "estouro":
		vivo = false; queue_free(); return
	explodir()

## arpão: arrasta o oponente até "puxar_ate" px de quem lançou
func _puxar(alvo: Node2D) -> void:
	var destino: float = dono.position.x + dono.olhando * float(esp.get("puxar_ate", 48.0))
	var d: float = destino - alvo.position.x
	if absf(d) < 4.0 or signf(d) != -float(dir): return
	if alvo.estado == "queda":
		alvo.vel.x = signf(d) * minf(absf(d) * 2.2, 320.0)
	else:
		alvo.empurrao = signf(d) * sqrt(2.0 * ATRITO * absf(d))

func _fx_fim(p: Vector2) -> void:
	var nome: String = esp.get("fx_fim", "")
	if nome == "" or get_parent() == null: return
	FX.tocar(get_parent(), nome, p, dir, 21)

func explodir(com_fx := true) -> void:
	if not vivo: return
	vivo = false
	if com_fx and fase != "espera": Som.fim_objeto(dono, String(esp.get("tipo", tipo)), position.x)
	if com_fx and fase != "espera":
		var p := position
		match tipo:
			"rasteiro", "pilar": p = Vector2(position.x + (dir * 6 if tipo == "rasteiro" else 0), 0)
			"reto": p = position + Vector2(dir * 10, 0)
		_fx_fim(p)
	queue_free()
