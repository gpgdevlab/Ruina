extends Node2D
## Monta a luta arcade em pixel art: cenário (CenarioPixel), câmera, os dois lutadores, projéteis, efeitos,
## a interface (hud.gd) e as regras dos rounds (melhor de 3, relógio de 99 s).
## Mundo em pixels da tela base 480x270: chão em y = 0, arena de -480 a +480; a câmera segue o meio dos
## lutadores em x (limitada a ±240), sem zoom, com o chão em y = 236 na tela.

const Lutador_ := preload("res://scripts/lutador.gd")
const CPU := preload("res://scripts/cpu.gd")
const HUD_ := preload("res://scripts/hud.gd")
const Projetil_ := preload("res://scripts/projetil.gd")
const ModoHistoria := preload("res://scripts/modo_historia.gd")
const CHAO := 0.0
const ARENA := 480.0
const CAM_LIMITE := 240.0
const CAM_Y := -117.0          # chão na linha 252 da tela (135 + 117): sobra espaço acima para pulos sem bater no HUD
const CAM_SUBIDA := 40.0       # (antigo) quanto a câmera subia acompanhando pulos
const HUD_BAIXO := 46.0        # primeira linha da tela livre do HUD (barras, nomes, gemas, relógio)
const CHAO_TELA_MAX := 263.0   # com alguém no chão, o chão não desce abaixo desta linha (pés sempre visíveis)
const CAM_Y_MIN := -141.0      # o quanto os palcos aguentam subir (testado nos 5 palcos)
const INICIO_X := 70.0         # cada lutador começa a 70 px do centro
const MEIA_LARGURA := 25.0     # meia largura do corpo para o empurrão entre os dois
const EMPURRA_MAX := 16.0      # quanto os dois se afastam por quadro, no máximo, quando se sobrepõem (px)
const ROUNDS_PRA_VENCER := 2
const ROUNDS_MAX := 5           # empates seguidos (tempo igual / KO duplo) não deixam a partida durar para sempre
const TEMPO_ROUND := 99.0
var tempo_round := TEMPO_ROUND   # teste: -- --relogio=10

var p1: Lutador
var p2: Lutador
var camera: Camera2D
var cenario: CenarioPixel
var painel: HUD_
var efeitos: Node2D
var particulas: Particulas
var _est_ant := ["", ""]   # pra notar o início de um especial
var projeteis: Array = []
var tempo := 99.0
var round_atual := 1
var vitorias := [0, 0]
var fim_de_partida := false
var estado := "intro"       # chegada, intro, luta, ko, tempo
static var _sem_chegada := "--sem-chegada" in OS.get_cmdline_user_args()
var t_estado := 0.0
var vencedor: Lutador = null
var perfeito := false
var aviso_atual := ""
var _passos_fim := 0
var _quadro_fim := -1         # quadro de física em que o round acabou (golpes do mesmo quadro ainda valem: KO duplo)
var _fim_travado := false     # depois do fim do round nada mais tira vida
var cam_x := 0.0
var cam_y := CAM_Y
var treino: Node = null      # modo treino (scripts/treino.gd)
var tremor := 0.0
var tremor_forca := 0
var lento := 0.0

# modo de captura (pra testar sem tela): -- --capturas=/pasta --tempos=1,2,3
var capturas := ""
var vida_teste := 0.0
var tempos_captura: Array = []
var _pausa_teste := false   # teste: -- --pausa-teste (abre a pausa aos 3.3 s)

## depois do fim do round os dois continuam invencíveis. Roda antes do P1 (prioridade -100) e de novo entre o P1
## e o P2 (mesma prioridade, posta entre os dois na árvore): o Lutador zera "invencivel" ao terminar de levantar,
## e sem a segunda passada o P1 levantava e o golpe/investida já armado do P2 acertava no mesmo quadro, após o TEMPO!
class TravaFim extends Node:
	var main: Node
	func _physics_process(_dt: float) -> void:
		if main._fim_travado:
			main.p1.invencivel = true; main.p2.invencivel = true

func _ready() -> void:
	process_physics_priority = 10   # depois dos lutadores (colisão, separação, projéteis)
	var trava := TravaFim.new(); trava.name = "TravaFim"; trava.main = self
	trava.process_physics_priority = -100
	add_child(trava)
	var args := OS.get_cmdline_user_args()
	var roteiro1 := []; var roteiro2 := []
	for a in args:
		if a.begins_with("--capturas="): capturas = a.split("=")[1]
		if a.begins_with("--vida="): vida_teste = float(a.split("=")[1])  # teste: rounds curtos
		if a.begins_with("--tempos="):
			for t in a.split("=")[1].split(","): tempos_captura.append(float(t))
		if a.begins_with("--relogio="): tempo_round = float(a.split("=")[1])
		if a.begins_with("--roteiro="): roteiro1 = Array(a.split("=")[1].split(","))
		if a.begins_with("--roteiro2="): roteiro2 = Array(a.split("=")[1].split(","))
	Lutador.debug_caixas = "--caixas" in args
	_pausa_teste = "--pausa-teste" in args
	if capturas != "" and not OS.has_feature("movie"): RenderingServer.render_loop_enabled = false   # só desenha os quadros que vai salvar: bem mais rápido sem placa de vídeo (gravando vídeo, desenha todos)
	_soak_ler_args(args)
	var demo := "--demo" in args or capturas != "" or soak > 0
	if demo:  # sem tela de título: CPU x CPU
		Personagens.p1 = "YSOLDE"; Personagens.p2 = "MORROWEN"
		Personagens.p1_humano = false; Personagens.p2_humano = false
		for a in args:  # teste: -- --demo --lutadores=YSOLDE,YSOLDE
			if a.begins_with("--lutadores="):
				var l := a.split("=")[1].split(",")
				Personagens.p1 = l[0]; Personagens.p2 = l[1] if l.size() > 1 else l[0]
		if soak > 0: _soak_escolher_par()
	_cenario()
	efeitos = Node2D.new(); efeitos.name = "Efeitos"; add_child(efeitos)
	particulas = Particulas.new(); efeitos.add_child(particulas)
	_lutadores(roteiro1, roteiro2)
	var trava2 := TravaFim.new(); trava2.name = "TravaFim2"; trava2.main = self
	add_child(trava2); move_child(trava2, p2.get_index())   # entre P1 e P2 (prioridade 0 = ordem da árvore)
	_preaquecer_fx()
	_camera()
	_interface()
	if ModoHistoria.ativo: ModoHistoria.preparar_luta(self)   # dificuldade, vida do chefe, placa "LUTA N DE 7"
	elif p1.ia == null and p2.ia and not Personagens.treino: Dificuldade.aplicar(p2.ia)   # versus contra a CPU
	for a in args:   # teste: -- --soak=20 --niveis=0,2 (CPU FÁCIL no P1 x DIFÍCIL no P2)
		if a.begins_with("--niveis=") and demo:
			var nv := a.split("=")[1].split(",")
			Dificuldade.aplicar(p1.ia, int(nv[0])); Dificuldade.aplicar(p2.ia, int(nv[-1]))
	if soak > 0: _soak_preparar()
	if "--treino" in args: Personagens.treino = true
	if Personagens.treino and soak == 0 and not ModoHistoria.ativo:
		treino = preload("res://scripts/treino.gd").new(); treino.name = "Treino"
		add_child(treino); treino.iniciar(self)
	_comecar_round()

# ---------------- montagem ----------------
func _cenario() -> void:
	cenario = CenarioPixel.new()
	var id_palco := Cenarios.para_luta()
	if ModoHistoria.ativo: id_palco = ModoHistoria.palco_da_luta()
	cenario.usar(id_palco)
	Som.ambiente(id_palco)
	cenario.name = "Cenario"
	add_child(cenario)
	Som.preparar([Personagens.p1.to_lower(), Personagens.p2.to_lower()])
	_musica_da_luta()

func _lutadores(roteiro1: Array, roteiro2: Array) -> void:
	Memoria.manter_so([Personagens.p1, Personagens.p2])
	for id: String in [Personagens.p1, Personagens.p2]: FolhaEsp.preparar(id)
	p1 = Lutador_.new(); p1.jogador = 1; p1.name = "P1"; p1.personagem = Personagens.p1
	p2 = Lutador_.new(); p2.jogador = 2; p2.name = "P2"; p2.personagem = Personagens.p2
	# mesmo personagem E mesma roupa dos dois lados: P2 com outro tom
	p2.tom_alt = Personagens.p1 == Personagens.p2 and Skins.de(1, Personagens.p1) == Skins.de(2, Personagens.p2)
	if not Personagens.p1_humano:
		p1.ia = CPU.new(); p1.add_child(p1.ia); p1.ia.agressividade = 0.6
		p1.ia.roteiro = roteiro1
	if not Personagens.p2_humano:
		p2.ia = CPU.new(); p2.add_child(p2.ia)
		p2.ia.roteiro = roteiro2
	for p in [p1, p2]:
		p.camada_fx = efeitos
		p.main_ref = self
		p.z_index = 10
		p.limite_x = ARENA - 16.0
		p.distancia_max = 400.0
		add_child(p)
		LuzPropria.preparar(p.boneco)
		p.acertou.connect(_ao_acertar)
		p.nocauteado.connect(_ao_nocaute)
		p.pousou.connect(_ao_pousar)
		p.caiu_no_chao.connect(_ao_cair)
		p.lancou.connect(_ao_lancar)
		p.aviso_luta.connect(_ao_aviso)
		p.arrancou.connect(_ao_arrancar)
		var ra := RastroGolpe.new(); ra.dono = p; ra.z_index = 9
		ra.cor = Skins.cor(p); add_child(ra)
	p1.oponente = p2; p2.oponente = p1

## monta (e guarda no cache do FX) as animações de efeito que a luta vai usar, para o primeiro acerto da
## partida não travar o quadro gerando faíscas/poeira por código (medido: ~8 ms no primeiro golpe)
func _preaquecer_fx() -> void:
	var nomes := ["faisca_fraca", "faisca_forte", "faisca_defesa", "poeira_pouso", "poeira_queda", "aura_ko"]
	for p in [p1, p2]:
		for e in p.especiais + [p.esp]:
			for k in ["fx_lancar", "fx_voo", "fx_fim", "fx_surge", "fx_rastro", "fx_corrente"]:
				var n: String = e.get(k, "")
				if n != "": nomes.append(n)
		var v: String = p.dados.get("fx_vitoria", "")
		if v != "": nomes.append(v)
	for n in nomes: FX.anim(n)

func _camera() -> void:
	camera = Camera2D.new()
	camera.position = Vector2(0, CAM_Y)
	add_child(camera)
	camera.make_current()
	cenario.configurar(camera)
	if cenario:   # tom da luz do palco nos lutadores (integra o boneco ao cenário)
		for p in [p1, p2]:
			if p:
				p.modulate = cenario.luz()
				if p.mat_flash: p.mat_flash.set_shader_parameter("luz_recorte", cenario.luz().lightened(0.35))
				var rf: Array = REFLEXOS.get(str(cenario.id_palco), [])
				if not rf.is_empty() and not Particulas.desligado: p.ligar_reflexo(rf[0], rf[1])
		if cenario.espelho: cenario.espelho.pes = [p1, p2]   # lago: o gelo mostra os dois de instantes atrás
		if cenario.mare:   # praia: a água passa pelos pés dos dois
			cenario.mare.pes = [p1, p2]
			cenario.mare.onda.connect(func(f: float): Som.tocar("palcos/onda", -7.0 if f > 0.9 else -15.0, 0.06))

func _interface() -> void:
	LuzEfeitos.ligar(self, efeitos)   # halo dos especiais, por baixo da vinheta e do HUD
	# vinheta em pixel (cantos escurecidos com pontilhado): centra o olhar na luta; textura pronta, custo zero
	var vin := CanvasLayer.new(); vin.layer = 1; add_child(vin)
	var vs := Sprite2D.new(); vs.texture = vinheta(); vs.centered = false; vin.add_child(vs)
	painel = HUD_.new()
	var camada := CanvasLayer.new(); camada.layer = 10; add_child(camada)
	camada.add_child(painel)
	painel.configurar(p1.dados, p2.dados, [Skins.id_de(1, Personagens.p1), Skins.id_de(2, Personagens.p2)])

func _mostrar(texto: String, legenda := "") -> void:
	aviso_atual = texto
	painel.mostrar(texto, legenda)
	# anúncios com som (o texto já diz qual é)
	if texto.begins_with("ROUND"): Som.tela("round_final" if texto == "ROUND FINAL" else "round")
	elif texto == "LUTEM!": Som.tela("lutem"); Som.abafar_musica(false)
	elif texto == "TEMPO!": Som.tela("tempo"); Som.abafar_musica(true)
	elif texto == "PERFEITO!": Som.tela("perfeito")
	elif texto.ends_with(" VENCE"): Som.musica("fim_derrota" if ModoHistoria.ativo and _vencedor_partida() == p2 else "fim_vitoria")

# ---------------- rounds ----------------
func _comecar_round() -> void:
	for pr in projeteis:
		if is_instance_valid(pr): pr.queue_free()
	projeteis.clear()
	# efeitos do round anterior (a nevasca da vitória dura 3,5 s e entrava no "ROUND 2"; projéteis, faíscas...)
	for n in efeitos.get_children():
		if n != particulas: n.queue_free()
	particulas.limpar()
	for p in [p1, p2]:
		if vida_teste > 0.0: p.vida_max = vida_teste
		p.controle = false
	p1.position.x = -INICIO_X; p2.position.x = INICIO_X
	p1.reiniciar(-INICIO_X); p2.reiniciar(INICIO_X)
	tempo = tempo_round; estado = "intro"; t_estado = 0.0; vencedor = null; perfeito = false; _passos_fim = 0
	_quadro_fim = -1; _fim_travado = false
	Engine.time_scale = 1.0; lento = 0.0
	painel.reiniciar_vida()
	painel.definir_vida(0, 1.0); painel.definir_vida(1, 1.0)
	painel.definir_tempo(int(tempo_round))
	painel.definir_rounds(0, vitorias[0]); painel.definir_rounds(1, vitorias[1])
	var final: bool = vitorias[0] == ROUNDS_PRA_VENCER - 1 and vitorias[1] == ROUNDS_PRA_VENCER - 1
	cam_x = 0.0; cam_y = CAM_Y
	_atualizar_camera(0.0, true)
	if _cortina: _cobrir(0.0, 0.22)
	# palco com abertura própria (scripts/chegada.gd): só no 1º round de cada partida, fora do soak e do treino
	if round_atual == 1 and vitorias == [0, 0] and soak == 0 and not Personagens.treino and not _sem_chegada \
			and not cenario.dados_chegada().is_empty():
		estado = "chegada"; _mostrar("")
		# "tipo" na chave "chegada": "salto" = naves chegando (chegada_salto.gd); sem tipo = a luz que cai (chegada.gd)
		var tipo_ch := str(cenario.dados_chegada().get("tipo", ""))
		var roteiro_ch: GDScript = preload("res://scripts/chegada_salto.gd") if tipo_ch == "salto" else preload("res://scripts/chegada.gd")
		var ch = roteiro_ch.new(); ch.name = "Chegada"
		cenario.add_child(ch); ch.iniciar(self, cenario)
		for l in ChegadaHexagor.quem(p1, p2): l.boneco.visible = false; l.sombra.visible = false   # ainda não chegou
		return
	if _transformar(): return
	_mostrar("ROUND FINAL" if final else "ROUND %d" % round_atual)

## abertura do lutador (hoje só o HEXAGOR se transforma): uma vez por partida, fora do soak e do treino
const ChegadaHexagor := preload("res://scripts/chegada_hexagor.gd")
var _transformou := false
func _transformar() -> bool:
	if round_atual != 1 or vitorias != [0, 0]: _transformou = false; return false
	if _transformou or soak != 0 or Personagens.treino or _sem_chegada: return false
	var quem := ChegadaHexagor.quem(p1, p2)
	if quem.is_empty(): return false
	_transformou = true
	estado = "chegada"; _mostrar("")
	var ch := ChegadaHexagor.new(); ch.name = "Transformacao"
	add_child(ch); ch.iniciar(self, quem)
	return true

## a abertura do palco terminou (ou foi pulada): começa o "ROUND 1" normal
func fim_chegada() -> void:
	if _transformar(): return
	estado = "intro"; t_estado = 0.0
	_atualizar_camera(0.0, true)
	_mostrar("ROUND %d" % round_atual)

func _physics_process(dt: float) -> void:
	t_estado += dt
	match estado:
		"intro":
			if t_estado > 1.3 and aviso_atual != "LUTEM!": _mostrar("LUTEM!")
			if t_estado > 2.1:
				estado = "luta"; t_estado = 0.0; _mostrar("")
				p1.controle = true; p2.controle = true
				cenario.pulsar_runas(1.0)
		"luta":
			tempo = maxf(0.0, tempo - dt)
		"ko", "tempo":
			_sequencia_fim()
	if _fim_travado: p1.invencivel = true; p2.invencivel = true   # (o P2 pode ter levantado neste quadro)
	_projeteis()
	# o relógio só fecha depois dos projéteis: um nocaute no mesmo quadro em que o tempo zera vale como nocaute
	if estado == "luta" and tempo <= 0.0: _fim_por_tempo()
	if estado in ["ko", "tempo"] and not _fim_travado: _travar_fim()
	_separar()
	# início de especial: brasas subindo do peito de quem soltou
	for i in 2:
		var lp: Lutador = p1 if i == 0 else p2
		if lp.estado == "especial" and _est_ant[i] != "especial": particulas.brasas(lp.posicao_osso("spine_03"), 10)
		_est_ant[i] = lp.estado
	# quem está golpeando fica na frente
	p1.z_index = 11 if p1.atacando() else 10
	p2.z_index = 11 if (p2.atacando() and not p1.atacando()) else 10
	painel.definir_vida(0, p1.vida / p1.vida_max)
	painel.definir_vida(1, p2.vida / p2.vida_max)
	painel.definir_tempo(int(ceil(tempo)))
	painel.definir_guarda(0, p1.guarda / Lutador_.GUARDA_MAX)
	painel.definir_guarda(1, p2.guarda / Lutador_.GUARDA_MAX)
	painel.recarga[0] = p1.recargas(); painel.recarga[1] = p2.recargas()
	painel.definir_marcas(0, p1.marcas())
	painel.definir_marcas(1, p2.marcas())
	if soak > 0: _soak_quadro(dt)

func _process(dt: float) -> void:
	if lento > 0.0:
		lento -= dt / maxf(Engine.time_scale, 0.01)
		if lento <= 0.0: Engine.time_scale = 1.0
	if estado == "chegada":   # a abertura cuida da câmera e o Start/Esc só pula a abertura
		_capturar(); return
	if (Input.is_action_just_pressed("pausa") and capturas == "") or (_pausa_teste and _t_total > 3.3):
		_pausa_teste = false
		add_child(preload("res://scripts/pausa.gd").new()); return
	if estado in ["ko", "tempo"] and Input.is_action_just_pressed("reiniciar"): _proximo_round()
	_atualizar_camera(dt)
	_capturar()

## aviso pequeno do lado de quem fez/sofreu (agarrão, escapou, guarda quebrada)
static var _avisos_soak := {}
func _ao_aviso(quem: Lutador, texto: String) -> void:
	if soak > 0: _avisos_soak[texto] = _avisos_soak.get(texto, 0) + 1
	painel.aviso_lado(0 if quem == p1 else 1, texto)
	if texto == "GUARDA QUEBRADA":
		particulas.brasas(quem.posicao_osso("spine_03"), 14, "frio", 18.0)
		Som.tocar("golpes/guarda_quebrada", 0.0, 0.0, quem.position.x)
		tremor = maxf(tremor, 0.2); tremor_forca = maxi(tremor_forca, 2)
	elif texto == "REPELIR":
		particulas.brasas(quem.posicao_osso("spine_03"), 8, "frio", 14.0)
		Som.tocar("golpes/repelir", 0.0, 0.0, quem.position.x)

func _ao_nocaute(quem: Lutador) -> void:
	if estado == "ko" and quem == vencedor and Engine.get_physics_frames() == _quadro_fim:
		_ko_duplo(); return
	if estado in ["ko", "tempo"]: return
	estado = "ko"; t_estado = 0.0; _quadro_fim = Engine.get_physics_frames()
	vencedor = p2 if quem == p1 else p1
	perfeito = vencedor.vida >= vencedor.vida_max
	p1.controle = false; p2.controle = false
	_mostrar("NOCAUTE!")
	Som.tela("nocaute"); Som.voz(quem, "ko"); Som.abafar_musica(true)
	Engine.time_scale = 0.4; lento = 0.9   # câmera lenta curtinha no golpe final
	FX.tocar_tinta(efeitos, "aura_ko", quem.posicao_osso("spine_03"), 1, 21, _cor_fx(quem), _luz_fx())
	particulas.estouro(quem.posicao_osso("spine_03"))
	tremor = 0.35; tremor_forca = 3
	cenario.pulsar_runas(2.0)
	_marcar_vitoria(vencedor)

## o round acabou por nocaute NESTE quadro? (golpes do mesmo quadro ainda valem: KO duplo)
func ko_neste_quadro() -> bool:
	return estado == "ko" and Engine.get_physics_frames() == _quadro_fim

## os dois caíram no mesmo quadro (troca de golpe com projétil): ninguém ganha o round
func _ko_duplo() -> void:
	var i := 0 if vencedor == p1 else 1
	if vitorias[i] > 0: vitorias[i] -= 1
	painel.definir_rounds(i, vitorias[i])
	fim_de_partida = vitorias[0] >= ROUNDS_PRA_VENCER or vitorias[1] >= ROUNDS_PRA_VENCER
	vencedor = null; perfeito = false
	_mostrar("NOCAUTE!", "KO DUPLO")

## fim do round: o que ainda está no ar some e ninguém mais leva dano até o próximo round
## (antes, um projétil ou golpe já em andamento acertava depois do TEMPO!/NOCAUTE! e podia deixar o
## vencedor com menos vida que o perdedor, ou nocauteado)
func _travar_fim() -> void:
	_fim_travado = true
	for pr in projeteis:
		if is_instance_valid(pr) and pr.vivo: pr.explodir()
	p1.invencivel = true; p2.invencivel = true
	_checar_limite_rounds()

## ROUNDS_MAX rounds sem campeão (empates): termina com quem tem mais rounds (ou empate)
func _checar_limite_rounds() -> void:
	if not fim_de_partida and round_atual >= ROUNDS_MAX: fim_de_partida = true

## quem venceu a partida (null = empate)
func _vencedor_partida() -> Lutador:
	if vitorias[0] > vitorias[1]: return p1
	if vitorias[1] > vitorias[0]: return p2
	return null

func _fim_por_tempo() -> void:
	estado = "tempo"; t_estado = 0.0; _quadro_fim = Engine.get_physics_frames()
	p1.controle = false; p2.controle = false
	_mostrar("TEMPO!")
	if is_equal_approx(p1.vida, p2.vida):
		vencedor = null
	else:
		vencedor = p1 if p1.vida > p2.vida else p2
		perfeito = vencedor.vida >= vencedor.vida_max
		_marcar_vitoria(vencedor)

func _musica_da_luta() -> void: Som.musica_luta(str(cenario.id_palco), "SOLENNAR" in [Personagens.p1, Personagens.p2])

func _marcar_vitoria(v: Lutador) -> void:
	var i := 0 if v == p1 else 1
	vitorias[i] += 1
	painel.definir_rounds(i, vitorias[i])
	if vitorias[i] >= ROUNDS_PRA_VENCER: fim_de_partida = true

## NOCAUTE!/TEMPO! → (PERFEITO!) → vencedor comemora → <NOME> VENCE → próximo round
func _sequencia_fim() -> void:
	if _passos_fim == 0 and t_estado > 1.8:
		_passos_fim = 1
		if vencedor:
			vencedor.comemorar()
			if perfeito: _mostrar("PERFEITO!")
			else: _mostrar("")
		else:
			_mostrar("EMPATE")
	if _passos_fim == 1 and t_estado > 3.2:
		_passos_fim = 2
		var campeao := _vencedor_partida()
		if fim_de_partida and campeao: _mostrar("%s VENCE" % campeao.dados["nome"])
		elif fim_de_partida: _mostrar("EMPATE")
		elif vencedor: _mostrar("")
	if t_estado > (7.0 if fim_de_partida else 4.6) and (_passos_fim == 3 or not Passinho.segurando(vencedor)):   # já apagando: a dança não segura
		if soak > 0: _proximo_round(); return
		if _passos_fim < 3: _passos_fim = 3; _cobrir(1.0, 0.14)
		elif _cortina.color.a > 0.99: _proximo_round()

var _cortina: ColorRect
var _tw_cortina: Tween
## apaga e acende o palco na troca de round (a barra de vida continua acesa). Sem isso quem estava caído aparecia de pé
## no lugar inicial num quadro só
func _cobrir(alvo: float, dur: float) -> void:
	if _cortina == null:
		var c := CanvasLayer.new(); c.layer = 9; add_child(c)
		_cortina = ColorRect.new(); _cortina.size = Vector2(480, 270); _cortina.color = Color(0.03, 0.02, 0.06, 0.0)
		_cortina.mouse_filter = Control.MOUSE_FILTER_IGNORE; c.add_child(_cortina)
	if _tw_cortina: _tw_cortina.kill()
	_tw_cortina = create_tween(); _tw_cortina.tween_property(_cortina, "color:a", alvo, dur)

func _proximo_round() -> void:
	if soak > 0 and _soak_round_fim(): return
	if fim_de_partida:
		if ModoHistoria.ativo and capturas == "":
			Engine.time_scale = 1.0
			ModoHistoria.fim_de_luta(vencedor == p1)
			get_tree().change_scene_to_file(ModoHistoria.CENA); return
		if capturas == "" and not "--demo" in OS.get_cmdline_user_args():
			Engine.time_scale = 1.0
			get_tree().change_scene_to_file("res://scenes/titulo.tscn"); return
		vitorias = [0, 0]; round_atual = 0; fim_de_partida = false
		_musica_da_luta()   # a vinheta de vitória parou a música
	round_atual += 1
	_comecar_round()

# ---------------- colisões ----------------
func _separar() -> void:
	# um não atravessa o outro (a não ser pulando por cima)
	if absf(p1.position.y - p2.position.y) > 62.0: return
	if p1.oculto or p2.oculto: return
	if (p1.estado == "queda" and p2.no_ar()) or (p2.estado == "queda" and p1.no_ar()): return   # perseguição no ar: chega perto
	var d := p2.position.x - p1.position.x
	var minimo := MEIA_LARGURA * 2.0
	if absf(d) >= minimo: return
	var s := signf(d) if absf(d) > 0.5 else float(p1.olhando)
	var falta := (minimo - absf(d))
	var l := p1.limite_x
	var a := 0.5; var b := 0.5
	if p1.position.x - s * falta * 0.5 < -l or p1.position.x - s * falta * 0.5 > l: a = 0.0; b = 1.0
	if p2.position.x + s * falta * 0.5 < -l or p2.position.x + s * falta * 0.5 > l: a = 1.0; b = 0.0
	# quem cai em cima do outro escorrega para o lado em uns quadros; antes os dois pulavam até 25 px de uma vez
	falta = minf(falta, EMPURRA_MAX if a == 0.5 else EMPURRA_MAX * 0.75)
	p1.position.x = clampf(p1.position.x - s * falta * a, -l, l)
	p2.position.x = clampf(p2.position.x + s * falta * b, -l, l)

func _ao_lancar(quem: Lutador, _tipo: String, pos: Vector2) -> void:
	# o FX de lançamento é do Lutador (ele sabe o osso e o momento); aqui só nasce o projétil
	var pr := criar_objeto(quem, quem.esp, pos)
	if soak > 0: pr.set_meta("soak", {"x0": quem.position.x, "dist": absf(quem.oponente.position.x - quem.position.x), "y0": pr.position.y})
	cenario.pulsar_runas(0.6)

## (18/12) cria o objeto de um especial (projétil antigo ou ObjEsp: grade, semente, cúpula...) e cuida do "slot":
## "projetil" = um por lado na tela; "armadilha" = um por vez (o novo substitui o velho)
func criar_objeto(quem: Lutador, e: Dictionary, pos: Vector2, dir := 0) -> Projetil:
	var esp: Dictionary = e.duplicate()
	esp["_osso"] = quem.osso_lancar
	esp["_forca"] = quem.forca_esp
	var pr: Projetil = esp["classe"].new() if esp.has("classe") else (ObjEsp.new() if ObjEsp.TIPOS.has(esp.get("tipo", "")) else Projetil_.new())
	pr.position = pos.round()
	pr.iniciar(quem, esp, dir if dir != 0 else quem.olhando)
	efeitos.add_child(pr)
	projeteis.append(pr)
	Som.esp(quem, String(e.get("tipo", "")) + "_solta", 0.0, 0.03, pos.x)
	if pr.voador(): FxForca.luz(pr, quem)
	var slot: String = esp.get("slot", "projetil" if not (pr is ObjEsp) else "")
	if slot == "projetil": quem.projetil = pr
	elif slot == "armadilha":
		if quem.armadilha and is_instance_valid(quem.armadilha) and quem.armadilha != pr and quem.armadilha.has_method("explodir"):
			quem.armadilha.explodir()
		quem.armadilha = pr
	return pr

func _projeteis() -> void:
	p1.ameaca_projetil = false; p2.ameaca_projetil = false
	var vivos := []
	for pr in projeteis:
		if is_instance_valid(pr) and pr.vivo: vivos.append(pr)
	projeteis = vivos
	# barreiras (Grade, Cúpula, Bolso) seguram os projéteis de voo do outro lado
	for b in projeteis:
		if not b.vivo or not b.e_barreira(): continue
		for pr in projeteis:
			if pr == b or not pr.vivo or pr.dono == b.dono or not pr.voador() or not (pr.ativo() or pr.pode_anular()): continue
			if b.retangulo().intersects(pr.retangulo()):
				b.absorver(pr)
	# dois projéteis se anulam
	for i in projeteis.size():
		for j in range(i + 1, projeteis.size()):
			var a: Projetil = projeteis[i]; var b: Projetil = projeteis[j]
			if a.vivo and b.vivo and a.pode_anular() and b.pode_anular() and a.dono != b.dono and a.retangulo().grow(2).intersects(b.retangulo()):
				a.explodir(); b.explodir()
				tremor = 0.15; tremor_forca = 1
	for pr in projeteis:
		if not pr.vivo: continue
		var alvo: Lutador = p2 if pr.dono == p1 else p1
		# saiu da tela / da arena
		if absf(pr.position.x - cam_x) > 270.0 or absf(pr.position.x) > ARENA + 30.0 or pr.tempo > 6.0:
			pr.explodir(false); continue
		var dx: float = (alvo.position.x - pr.position.x) * pr.dir
		if dx > -10.0 and dx < 170.0 and (pr.ativo() or pr.fase == "espera") and pr.ameaca(): alvo.ameaca_projetil = true
		if not pr.ativo() or alvo.invencivel or alvo.estado == "nocaute" or pr.nao_acerta(alvo): continue
		if estado != "luta" and not (estado == "ko" and Engine.get_physics_frames() == _quadro_fim): continue
		var r: Rect2 = pr.retangulo()
		for am in alvo.amostras_corpo():
			var c: Vector2 = am[0]
			var perto := Vector2(clampf(c.x, r.position.x, r.end.x), clampf(c.y, r.position.y, r.end.y))
			if perto.distance_to(c) < am[1]:
				if alvo.receber(pr.dono, pr.golpe, perto, pr.origem_x(alvo)):
					if OS.has_environment("DEBUG_ESPECIAL"): print("[especial] %s %s acertou (%s)" % [pr.dono.personagem, pr.tipo, alvo.estado])
					pr.apos_acerto(alvo)
				break

# ---------------- efeitos ----------------
var _luz_cache := Color(-1, 0, 0)
func _luz_fx() -> Color:
	if _luz_cache.r < 0.0:
		_luz_cache = cenario.luz() if cenario else Color.WHITE
	return _luz_cache

## cor de destaque do lutador (a mesma da HUD e das runas dele)
func _cor_fx(l: Lutador) -> Color:
	if l == null or Particulas.desligado: return Color(1.0, 0.7, 0.2)
	return Skins.cor(l, Color(1.0, 0.7, 0.2))

## poeira: pedra do chão, puxada pra luz do palco
func _cor_poeira() -> Color:
	return Color(0.62, 0.55, 0.5)
func _ao_acertar(atacante: Lutador, defensor: Lutador, dano: float, ponto: Vector2, defendeu: bool) -> void:
	if soak > 0: _soak_acerto(atacante, defensor, dano, defendeu)
	var dir := 1 if defensor.position.x >= (atacante.position.x if atacante else ponto.x) else -1
	var nome := "faisca_defesa"
	if not defendeu:
		nome = "faisca_forte" if (dano >= 80.0 or defensor.foi_contra) else "faisca_fraca"
	# cor do efeito: de quem bateu (na defesa, do escudo de quem defendeu), sob a luz do palco
	var dono: Lutador = defensor if defendeu or atacante == null else atacante
	var cor_fx := _cor_fx(dono)
	if defendeu and defensor.foi_perfeita: _defesa_perfeita(defensor, ponto, dir, cor_fx); return
	var fx_acerto := FX.tocar_tinta(efeitos, nome, ponto, -dir, 21, cor_fx, _luz_fx())
	if fx_acerto and not defendeu:   # (18/12) faísca menor e translúcida: o golpe e a reação aparecem por baixo
		fx_acerto.scale = Vector2.ONE * (0.75 if nome == "faisca_forte" else 0.65); fx_acerto.modulate.a = 0.8
	Som.golpe(atacante, defensor, dano, defendeu, ponto.x)
	var pal := particulas.paleta(cor_fx, _luz_fx())
	if defendeu: particulas.defesa(ponto, Vector2(defensor.position.x, 0), dir)
	else: particulas.impacto(ponto, dir, clampf((dano - 30.0) / 70.0, 0.0, 1.0) if not defensor.foi_contra else 1.0, pal)
	tremor = 0.12 if defendeu else (0.22 if dano >= 80.0 else 0.14)
	tremor_forca = 1 if defendeu else (3 if dano >= 80.0 else 2)
	_tremor_dir = float(dir)
	if not defendeu and defensor.foi_contra: tremor = 0.28; tremor_forca = 4
	if not defendeu and defensor.bateu_parede:   # costas na parede: poeira na altura do corpo e baque
		particulas.queda(Vector2(defensor.position.x, 0)); particulas.poeira(Vector2(defensor.position.x + dir * 10.0, -50), 6)
		Som.tocar("golpes/parede", 0.0, 0.08, defensor.position.x); tremor = 0.28
	if not defendeu and defensor.veio_especial: FxForca.impacto(efeitos, atacante, defensor, ponto, dano, dir)
	if cenario:
		cenario.impacto(ponto, dano, defendeu)
		if not defendeu and dano >= 60.0 and (cenario.esquece() or (atacante and atacante.dados.get("apaga_nome", false))): painel.esquecer(0 if defensor == p1 else 1)

## defesa perfeita: som limpo, um aro que abre na frente da guarda e nada de tremor (é quem bateu que para)
func _defesa_perfeita(quem: Lutador, ponto: Vector2, dir: int, cor: Color) -> void:
	Som.tocar("golpes/defesa_perfeita", 0.0, 0.0, quem.position.x)
	var onde := Vector2(quem.position.x - dir * 16.0, clampf(ponto.y, -86.0, -26.0))
	FxEsp.tocar(efeitos, "defesa_perfeita", onde, -dir, 0.34, {"cor": cor}, 22)
	if cenario: cenario.impacto(onde, 0.0, true)

func _ao_arrancar(quem: Lutador, dir: int) -> void:
	var pe := Vector2(quem.position.x - quem.olhando * dir * 12.0, 0)
	FX.tocar_tinta(efeitos, "poeira_pouso", pe, quem.olhando * dir, 9, _cor_poeira(), _luz_fx())
	particulas.poeira(pe, 3)

func _ao_pousar(quem: Lutador) -> void:
	FX.tocar_tinta(efeitos, "poeira_pouso", Vector2(quem.position.x, 0), quem.olhando, 9, _cor_poeira(), _luz_fx())
	particulas.poeira(Vector2(quem.position.x, 0), 4)
	Som.tocar("golpes/pouso_" + Som.piso, 0.0, 0.06, quem.position.x)

func _ao_cair(quem: Lutador) -> void:
	var pel := quem.posicao_osso("pelvis")
	FX.tocar_tinta(efeitos, "poeira_queda", Vector2(pel.x, 0), quem.olhando, 9, _cor_poeira(), _luz_fx())
	particulas.queda(Vector2(pel.x, 0))
	Som.queda(quem)
	tremor = maxf(tremor, 0.16); tremor_forca = maxi(tremor_forca, 2)
	if cenario: cenario.impacto(Vector2(pel.x, 0), 60.0, false)

# ---------------- câmera ----------------
# teste: -- --medir_camera  conta quadros com lutador sob o HUD ou com os pés fora da tela (impresso no fim do soak)
var _medir_cam := "--medir_camera" in OS.get_cmdline_user_args()
static var cam_stats := {"quadros": 0, "sob_hud": 0, "pes_fora": 0, "pior_topo": 999.0}
func _medir_camera() -> void:
	cam_stats["quadros"] += 1
	var topo_tela := minf(_topo(p1), _topo(p2)) - camera.position.y + 135.0
	cam_stats["pior_topo"] = minf(cam_stats["pior_topo"], topo_tela)
	if topo_tela < HUD_BAIXO - 2.0: cam_stats["sob_hud"] += 1
	for p in [p1, p2]:
		if p.position.y - camera.position.y + 135.0 > 269.0: cam_stats["pes_fora"] += 1

## y (mundo) do pixel mais alto do quadro atual do lutador
func _topo(p: Lutador) -> float:
	if p == null or p.boneco == null or p.boneco.sprite == null: return -120.0
	var sp: Sprite2D = p.boneco.sprite
	var r := sp.get_rect()
	var g := sp.get_global_transform()
	return minf((g * r.position).y, (g * (r.position + r.size)).y)

var _tremor_dir := 1.0
func _atualizar_camera(dt: float, imediato := false) -> void:
	var meio := (p1.position.x + p2.position.x) * 0.5
	var alvo_x := clampf(meio, -CAM_LIMITE, CAM_LIMITE)
	# enquadramento vertical: a cabeça mais alta fica abaixo do HUD; quem está no chão nunca perde os pés
	var topo := minf(_topo(p1), _topo(p2))
	var alvo_y := minf(CAM_Y, topo + 135.0 - HUD_BAIXO)
	var piso := CAM_Y_MIN if (p1.no_ar() and p2.no_ar()) else 135.0 - CHAO_TELA_MAX
	alvo_y = maxf(alvo_y, piso)
	if imediato:
		cam_x = alvo_x; cam_y = alvo_y
	else:
		cam_x = lerpf(cam_x, alvo_x, minf(1.0, dt * 12.0))
		cam_y = lerpf(cam_y, alvo_y, minf(1.0, dt * 5.0))
		# limite duro: a suavização não pode deixar ninguém entrar no HUD nem os pés sumirem
		cam_y = clampf(cam_y, piso, maxf(piso, topo + 135.0 - HUD_BAIXO + 4.0))
	camera.position = Vector2(roundf(cam_x), roundf(cam_y))
	if _medir_cam: _medir_camera()
	tremor = maxf(0.0, tremor - dt)
	if tremor > 0.0 and tremor_forca > 0:
		# o tranco vai na direção do golpe, volta e morre; o vertical é só um tremidinho
		var f := float(tremor_forca) * minf(1.0, tremor / 0.12)
		var ida := _tremor_dir if (Engine.get_physics_frames() / 2) % 2 == 0 else -_tremor_dir * 0.6
		camera.offset = Vector2(roundf(f * ida), randi_range(-1, 1) if tremor_forca > 1 else 0)
	else:
		camera.offset = Vector2.ZERO

# ---------------- capturas ----------------
var _t_total := 0.0
func _capturar() -> void:
	if capturas == "": return
	_t_total += get_process_delta_time()
	if tempos_captura.size() > 0 and _t_total >= tempos_captura[0]:
		var t: float = tempos_captura.pop_front()
		if not RenderingServer.render_loop_enabled: RenderingServer.force_draw(false)
		var img := get_viewport().get_texture().get_image()
		# a tela base (480x270) ampliada 3x sem filtro
		if img.get_width() <= 480:
			img.resize(img.get_width() * 3, img.get_height() * 3, Image.INTERPOLATE_NEAREST)
		img.save_png("%s/cap_%06.2f.png" % [capturas, t])
		if tempos_captura.is_empty():
			Engine.time_scale = 1.0
			get_tree().quit()

# ---------------- soak (teste sem tela) ----------------
# Partidas CPU x CPU seguidas, sem tela, com um relatório por partida. Não muda nada no jogo normal.
#   godot --headless --fixed-fps 60 --path . res://scenes/main.tscn -- --soak=55 --todas
#   --soak=N        N partidas (cada partida recarrega a cena, como o jogo faz ao voltar do título)
#   --todas         percorre as 55 combinações (10 lutadores, espelhos incluídos); sem ela usa --lutadores=A,B
#   --soak-cena     todas as partidas na MESMA cena (como o --demo), para achar vazamento entre partidas/rounds
#   --soak-rapido   (padrão em --soak) liga Engine.max_fps = 0; use com --fixed-fps 60 para rodar acelerado
var soak := 0
var _soak_cena := false
var _acerto_proj := false
var _sm := {}          # medidas da partida atual
var _sr := {}          # medidas do round atual
var _soak_estados := ["", ""]
var _relogios := []
static var _pico_nos := 0
static var _pico_obj := 0

## marca o começo/fim do passo de física e de processo de todos os nós (prioridade -1000 / +1000)
class RelogioSoak extends Node:
	var main: Node
	var fim := false
	var t0 := 0
	var t0p := 0
	func _physics_process(_dt: float) -> void:
		if fim: main._soak_tempo("fis", Time.get_ticks_usec() - main._relogios[0].t0)
		else: t0 = Time.get_ticks_usec()
	func _process(_dt: float) -> void:
		if fim: main._soak_tempo("proc", Time.get_ticks_usec() - main._relogios[0].t0p)
		else: t0p = Time.get_ticks_usec()

class RegistroSoak extends Logger:
	var trava := Mutex.new()
	var erros := 0
	var avisos := 0
	var ultimos: Array = []
	func _guardar(txt: String) -> void:
		ultimos.append(txt)
		if ultimos.size() > 12: ultimos.pop_front()
	func _log_error(funcao: String, arquivo: String, linha: int, codigo: String, motivo: String, _ed: bool, tipo: int, _bt: Array) -> void:
		trava.lock()
		if tipo == 1: avisos += 1
		else: erros += 1
		_guardar("%s %s:%d %s %s" % [["ERRO", "AVISO", "SCRIPT", "SHADER"][clampi(tipo, 0, 3)], arquivo.get_file(), linha, funcao, motivo if motivo != "" else codigo])
		trava.unlock()
	func _log_message(msg: String, erro: bool) -> void:
		if not erro: return
		trava.lock(); erros += 1; _guardar(msg.strip_edges()); trava.unlock()

func _soak_ler_args(args: PackedStringArray) -> void:
	for a in args:
		if a.begins_with("--soak="): soak = int(a.split("=")[1])
	if soak <= 0: return
	_soak_cena = "--soak-cena" in args
	if not Engine.has_meta("soak"):
		var pares := []
		if "--todas" in args:
			var ids: Array = Personagens.ORDEM
			for i in ids.size():
				for j in range(i, ids.size()): pares.append([ids[i], ids[j]])
		for a in args:   # --com=CALYX: só as combinações com esse lutador (nos dois lados)
			if a.begins_with("--com=") and not pares.is_empty():
				var id := a.split("=")[1]
				pares = pares.filter(func(par): return id in par)
				for par in pares.duplicate(): if par[0] != par[1]: pares.append([par[1], par[0]])
		var reg := RegistroSoak.new()
		OS.add_logger(reg)
		Engine.set_meta("soak", {"total": soak, "feitas": 0, "pares": pares, "reg": reg, "linhas": [],
			"t0": Time.get_ticks_msec(), "nos0": -1, "problemas": []})
	Engine.max_fps = 0

func _soak_escolher_par() -> void:
	var st: Dictionary = Engine.get_meta("soak")
	var pares: Array = st["pares"]
	if pares.is_empty(): return
	var par: Array = pares[st["feitas"] % pares.size()]
	Personagens.p1 = par[0]; Personagens.p2 = par[1]

func _soak_preparar() -> void:
	for k in 2:
		var r := RelogioSoak.new(); r.main = self; r.fim = k == 1; r.name = "RelogioSoak%d" % k
		r.process_priority = 1000 if r.fim else -1000
		r.process_physics_priority = 1000 if r.fim else -1000
		add_child(r); _relogios.append(r)
	for p in [p1, p2]:
		if p.ia and "stats" in p.ia: p.ia.stats = {"ativo": true}
	_soak_nova_partida()

func _soak_nova_partida() -> void:
	var st: Dictionary = Engine.get_meta("soak")
	var reg: RegistroSoak = st["reg"]
	_sm = {"t_sim": 0.0, "quadros": 0, "proc": 0, "proc_max": 0, "proc_n": 0, "fis": 0, "fis_max": 0, "fis_n": 0,
		"picos": 0, "mon_proc": 0.0, "mon_fis": 0.0,
		"nos_max": 0, "rounds": [], "erros0": reg.erros, "avisos0": reg.avisos, "problemas": [],
		"esp": [{"usos": 0, "acertos": 0, "defendidos": 0, "fora": 0}, {"usos": 0, "acertos": 0, "defendidos": 0, "fora": 0}],
		"acertos": [0, 0], "t_real0": Time.get_ticks_msec()}
	_sr = {"t": 0.0, "checado": false}
	for p in [p1, p2]:
		if p.ia and "stats" in p.ia: p.ia.stats = {"ativo": true}

func _soak_problema(txt: String) -> void:
	if (_sm["problemas"] as Array).size() < 20: _sm["problemas"].append("R%d %s" % [round_atual, txt])

func _soak_quadro(dt: float) -> void:
	_sm["t_sim"] += dt; _sm["quadros"] += 1; _sr["t"] += dt
	# o monitor do Godot é o máximo do último segundo REAL (com --fixed-fps cobre milhares de quadros)
	_sm["mon_proc"] = maxf(_sm["mon_proc"], Performance.get_monitor(Performance.TIME_PROCESS))
	_sm["mon_fis"] = maxf(_sm["mon_fis"], Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS))
	_sm["nos_max"] = maxi(_sm["nos_max"], int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)))
	_pico_nos = maxi(_pico_nos, int(Performance.get_monitor(Performance.OBJECT_NODE_COUNT)))
	_pico_obj = maxi(_pico_obj, efeitos.get_child_count())
	var dc := int(Performance.get_monitor(Performance.RENDER_TOTAL_DRAW_CALLS_IN_FRAME))
	if dc > 0:   # só com tela (sem --headless)
		_sm["dc"] = _sm.get("dc", 0) + dc; _sm["dc_n"] = _sm.get("dc_n", 0) + 1; _sm["dc_max"] = maxi(_sm.get("dc_max", 0), dc)
		_sm["obj_max"] = maxi(_sm.get("obj_max", 0), int(Performance.get_monitor(Performance.RENDER_TOTAL_OBJECTS_IN_FRAME)))
	# entrada no especial (para medir uso e se a CPU respeita o tipo dele)
	for i in 2:
		var eu: Lutador = [p1, p2][i]; var op: Lutador = [p2, p1][i]
		if eu.estado == "especial" and _soak_estados[i] != "especial":
			_sm["esp"][i]["usos"] += 1
			if not _soak_especial_faz_sentido(eu, op): _sm["esp"][i]["fora"] += 1
		_soak_estados[i] = eu.estado
	# frasco em arco: onde caiu em relação a quem lançou e ao alvo (a CPU estima a queda em _vale_especial)
	for pr in projeteis:
		if is_instance_valid(pr) and pr.tipo == "arco" and pr.fase == "estouro" and pr.has_meta("soak") and not pr.has_meta("soak_ok"):
			pr.set_meta("soak_ok", true)
			var m: Dictionary = pr.get_meta("soak")
			var alvo: Lutador = p2 if pr.dono == p1 else p1
			_sm.get_or_add("arco", []).append([absf(pr.position.x - m["x0"]), m["dist"], absf(pr.position.x - alvo.position.x), m["y0"]])
	# reinício do round: meio segundo depois, nada do round anterior pode ter sobrado
	if estado == "intro" and not _sr["checado"] and t_estado > 0.5:
		_sr["checado"] = true
		var sobras := []
		for n in efeitos.get_children():
			if n is Projetil or (n is FX.FxSprite and (n as FX.FxSprite).a.get("loop", false)): sobras.append(n.name)
		if not sobras.is_empty(): _soak_problema("sobrou do round anterior em Efeitos: %s" % [sobras])
		for p in [p1, p2]:
			var ruim := []
			if p.vida != p.vida_max: ruim.append("vida=%.0f" % p.vida)
			if p.oculto or not p.boneco.visible: ruim.append("oculto")
			if p.invencivel: ruim.append("invencivel")
			if p.estado != "parado": ruim.append("estado=%s" % p.estado)
			if p.position.y != 0.0: ruim.append("y=%.1f" % p.position.y)
			if absf(absf(p.position.x) - INICIO_X) > 1.0: ruim.append("x=%.1f" % p.position.x)
			if p.projetil != null and is_instance_valid(p.projetil): ruim.append("projetil vivo")
			if not ruim.is_empty(): _soak_problema("%s não reiniciou: %s" % [p.name, ruim])
	# vigia: round que não acaba
	if _sr["t"] > tempo_round + 25.0 and not _sr.get("travou", false):
		_sr["travou"] = true
		_soak_problema("round passou de %.0f s (estado=%s p1=%s p2=%s)" % [_sr["t"], estado, p1.estado, p2.estado])
		_proximo_round_forcado()

func _soak_tempo(qual: String, us: int) -> void:
	if _sm.is_empty(): return
	_sm[qual] += us; _sm[qual + "_n"] += 1
	if us > _sm[qual + "_max"]:
		_sm[qual + "_max"] = us; _sm[qual + "_max_em"] = "%.1fs R%d %s" % [_sm["t_sim"], round_atual, estado]
	if us > 2000:   # passo de mais de 2 ms (1/8 do quadro de 60 Hz)
		_sm["picos"] += 1
		if OS.has_environment("SOAK_PICOS"):
			var tipos := []
			for pr in projeteis: if is_instance_valid(pr): tipos.append("%s/%s" % [pr.tipo, pr.fase])
			print("  pico %s %.2f ms t=%.2f R%d %s | p1 %s %s | p2 %s %s | proj %s | efeitos %d" % [qual, us / 1000.0, _sm["t_sim"],
				round_atual, estado, p1.estado, p1.boneco.nome, p2.estado, p2.boneco.nome, tipos, efeitos.get_child_count()])

func _proximo_round_forcado() -> void:
	fim_de_partida = true
	_proximo_round()

func _soak_especial_faz_sentido(eu: Lutador, op: Lutador) -> bool:
	var e: Dictionary = eu.esp
	var dist := absf(op.position.x - eu.position.x)
	match e.get("tipo", "reto"):
		"rasteiro": return not op.no_ar()
		"nuvem": return not op.agachado
		"fisga": return dist < float(e.get("alcance", 150.0)) + 30.0
		"investida": return dist < float(e.get("distancia", 95.0)) + 60.0
		"teleporte": return dist > 60.0 or (op.projetil != null and is_instance_valid(op.projetil))
		"reto", "quique", "onda": return dist > 70.0
		"arco": return dist > 90.0   # a CPU quase não lança abaixo disso (0.05)
	return true

func _soak_acerto(atacante: Lutador, defensor: Lutador, dano: float, defendeu: bool) -> void:
	if estado in ["ko", "tempo"] and (Engine.get_physics_frames() != _quadro_fim or estado == "tempo"):
		_soak_problema("acerto depois do fim do round (%s, %s levou %.0f%s, vida %.0f, estado %s, atacante %s)" % [estado,
			defensor.name, dano, " defendendo" if defendeu else "", defensor.vida, defensor.estado, atacante.estado if atacante else "-"])
	if atacante == null: return
	var i := 0 if atacante == p1 else 1
	if _acerto_proj or atacante.golpe_nome == "especial":
		if defendeu: _sm["esp"][i]["defendidos"] += 1
		else: _sm["esp"][i]["acertos"] += 1
	elif not defendeu:
		_sm["acertos"][i] += 1

## fim de um round (chamado em _proximo_round). Devolve true se o soak tomou conta do fluxo.
func _soak_round_fim() -> bool:
	var tipo := estado
	if estado == "ko" and p1.vida <= 0.0 and p2.vida <= 0.0: tipo = "ko_duplo"
	elif estado == "tempo" and vencedor == null: tipo = "empate"
	(_sm["rounds"] as Array).append("%s:%s(%.0fs %d/%d)" % [tipo, ("P1" if vencedor == p1 else ("P2" if vencedor == p2 else "-")),
		_sr["t"], int(p1.vida), int(p2.vida)])
	if vencedor and vencedor.vida <= 0.0: _soak_problema("vencedor do round com vida 0 (%s)" % tipo)
	_sr = {"t": 0.0, "checado": false}
	if (_sm["rounds"] as Array).size() > 9 and not fim_de_partida:
		_soak_problema("partida passou de 9 rounds")
		fim_de_partida = true
	if not fim_de_partida: return false
	_soak_fim_partida()
	return true

func _soak_fim_partida() -> void:
	var st: Dictionary = Engine.get_meta("soak")
	var reg: RegistroSoak = st["reg"]
	st["feitas"] += 1
	var nos := get_tree().get_node_count()
	if st["nos0"] < 0: st["nos0"] = nos
	var venc := "EMPATE"
	if vitorias[0] > vitorias[1]: venc = p1.personagem + "(P1)"
	elif vitorias[1] > vitorias[0]: venc = p2.personagem + "(P2)"
	var cpu := []
	for i in 2:
		var p: Lutador = [p1, p2][i]
		var s: Dictionary = p.ia.stats if p.ia and "stats" in p.ia else {}
		var e: Dictionary = _sm["esp"][i]
		cpu.append("%s esp=%d(ac %d def %d fora %d) ac=%d parado=%.0f%% parede=%.1fs maxsemacao=%.1fs maxseq=%d %s" % [
			["P1", "P2"][i], e["usos"], e["acertos"], e["defendidos"], e["fora"], _sm["acertos"][i],
			100.0 * s.get("parado", 0) / maxf(1.0, s.get("quadros", 0)), s.get("parede_max", 0) / 60.0,
			s.get("ocioso_max", 0) / 60.0, s.get("seq_max", 0), s.get("botoes", {})])
	var linha := "SOAK %3d/%d %s x %s | vence %s %d-%d | %s | sim %.0fs real %.1fs | nos %d (max %d, efeitos %d, orfaos %d) obj %d mem %.1fMB | fis %.3f/%.2f ms proc %.3f/%.2f ms (med/max) picos>2ms %d mon %.1f/%.1f ms max-fis em %s | erros %d avisos %d" % [
		st["feitas"], st["total"], p1.personagem, p2.personagem, venc, vitorias[0], vitorias[1], " ".join(_sm["rounds"]),
		_sm["t_sim"], (Time.get_ticks_msec() - _sm["t_real0"]) / 1000.0, nos, _sm["nos_max"], efeitos.get_child_count(),
		int(Performance.get_monitor(Performance.OBJECT_ORPHAN_NODE_COUNT)), int(Performance.get_monitor(Performance.OBJECT_COUNT)),
		Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0,
		_sm["fis"] / 1000.0 / maxi(1, _sm["fis_n"]), _sm["fis_max"] / 1000.0, _sm["proc"] / 1000.0 / maxi(1, _sm["proc_n"]),
		_sm["proc_max"] / 1000.0, _sm["picos"], 1000.0 * _sm["mon_fis"], 1000.0 * _sm["mon_proc"], _sm.get("fis_max_em", "-"),
		reg.erros - _sm["erros0"], reg.avisos - _sm["avisos0"]]
	print(linha)
	if _sm.has("dc"):
		print("      RENDER draw calls por quadro med %.0f max %d, objetos max %d, quadros %d, fps %d" % [float(_sm["dc"]) / _sm["dc_n"],
			_sm["dc_max"], _sm["obj_max"], _sm["dc_n"], Engine.get_frames_per_second()])
	if _sm.has("arco"):
		var a: Array = _sm["arco"]; var q := 0.0; var er := 0.0; var y0 := 0.0; var perto := 0
		for x in a:
			q += x[0]; er += x[2]; y0 += x[3]
			if x[2] < 30.0: perto += 1
		print("      ARCO (frascos que chegaram ao chao) n=%d queda media %.0f px (saida y %.0f), distancia media ao alvo %.0f px, a <30px %d" % [a.size(), q / a.size(), y0 / a.size(), er / a.size(), perto])
	for c in cpu: print("      CPU ", c)
	for pb in _sm["problemas"]:
		print("      PROBLEMA ", pb); st["problemas"].append("%s x %s: %s" % [p1.personagem, p2.personagem, pb])
	if reg.erros - _sm["erros0"] > 0 or reg.avisos - _sm["avisos0"] > 0:
		for m in reg.ultimos: print("      LOG ", m)
	if st["feitas"] >= st["total"]:
		print("SOAK AVISOS DE LUTA: ", _avisos_soak)
		_soak_imprimir_especiais()
		print("SOAK FIM: %d partidas em %.1fs reais, %d problemas, erros %d, avisos %d, nos %d -> %d, memoria %.1f MB" % [
			st["feitas"], (Time.get_ticks_msec() - st["t0"]) / 1000.0, (st["problemas"] as Array).size(), reg.erros, reg.avisos,
			st["nos0"], nos, Performance.get_monitor(Performance.MEMORY_STATIC) / 1048576.0])
		Engine.time_scale = 1.0
		if _medir_cam: print("CAMERA: ", cam_stats)
		get_tree().quit(); return
	if _soak_cena:
		vitorias = [0, 0]; round_atual = 1; fim_de_partida = false
		_soak_nova_partida()
		_comecar_round()
		return
	Engine.time_scale = 1.0
	get_tree().change_scene_to_file("res://scenes/main.tscn")

## (18/12) contador de cada especial do documento: usos, acertos e defesas, e os que não saíram/não acertaram
func _soak_imprimir_especiais() -> void:
	var c: Dictionary = Lutador_.contagem_esp
	print("SOAK ESPECIAIS (usos / acertos / defendidos):")
	var faltam := []
	for id in Personagens.ORDEM:
		for e in Personagens.lista_especiais(id):
			var nomes := [e.get("nome", "?")]
			if e.has("catalisador"): nomes.append(e["catalisador"].get("nome", "?"))
			for nm in nomes:
				var k := "%s:%s" % [id, nm]
				var v: Dictionary = c.get(k, {"usos": 0, "acertos": 0, "defendidos": 0})
				print("  %-40s usos %4d  acertos %4d  defendidos %4d" % [k, v["usos"], v["acertos"], v["defendidos"]])
				if v["usos"] == 0 or v["acertos"] == 0: faltam.append(k)
	print("SOAK ESPECIAIS SEM USO OU SEM ACERTO: ", faltam)
	print("SOAK PICO DE NOS: %d, PICO DE PARTICULAS: %d, PICO DE OBJETOS DE ESPECIAL: %d" % [_pico_nos, Particulas.pico, _pico_obj])

## palcos com piso que reflete: [força, tom do reflexo]
const REFLEXOS := {"vidraria": [0.5, Color(0.75, 0.6, 0.5)], "coracao": [0.55, Color(0.6, 0.55, 0.95)], "salao": [0.34, Color(0.7, 0.6, 0.5)],
	"campanario": [0.42, Color(0.5, 0.55, 0.7)], "santuario": [0.3, Color(0.6, 0.5, 0.7)]}
static var _vinheta: Texture2D
## cantos escuros com pontilhado Bayer 4x4 (4 níveis de alfa, nada de degradê liso)
static func vinheta() -> Texture2D:
	if _vinheta: return _vinheta
	var img := Image.create(480, 270, false, Image.FORMAT_RGBA8)
	var bayer := [0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5]
	for y in 270:
		for x in 480:
			var dx := (x - 240.0) / 240.0; var dy := (y - 150.0) / 150.0
			var d := sqrt(dx * dx * 0.85 + dy * dy * 0.55)
			var k := clampf((d - 0.62) / 0.5, 0.0, 1.0)
			k = k * k * 4.0
			var n := int(k); var resto := k - n
			if resto * 16.0 > bayer[(y % 4) * 4 + x % 4]: n += 1
			if n > 0: img.set_pixel(x, y, Color(0.05, 0.02, 0.09, minf(n, 4) * 0.11))
	_vinheta = ImageTexture.create_from_image(img)
	return _vinheta
