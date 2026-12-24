extends Node
## Modo treino: vida volta sozinha, relógio parado, caixas de golpe e de corpo visíveis (F1 liga/desliga) e um
## painel com os números do último golpe (preparação, ativo, recuperação e vantagem em quadros de 60 fps).
## O boneco do outro lado muda de comportamento com TAB: parado, defende em pé, defende agachado, agachado,
## pula, ataca sem parar (para treinar a defesa perfeita) ou luta (CPU). F4 põe os dois de volta no meio da arena.

const MODOS := ["parado", "defende", "defende_baixo", "agachado", "pula", "ataca", "cpu"]
const NOMES := {"parado": "PARADO", "defende": "DEFENDE EM PÉ", "defende_baixo": "DEFENDE AGACHADO",
	"agachado": "AGACHADO", "pula": "PULA", "ataca": "ATACA", "cpu": "LUTA (CPU)"}

var main: Node
var modo := 0
var ultimo := ""       # linhas do último golpe para o painel
var _f1 := false; var _tab := false; var _f4 := false
var _t_sem_apanhar := [9.0, 9.0]

func iniciar(m: Node) -> void:
	main = m
	Lutador.debug_caixas = true
	main.p1.acertou.connect(_ao_acertar)
	main.p2.acertou.connect(_ao_acertar)
	_aplicar_modo()

func _aplicar_modo() -> void:
	var ia = main.p2.ia
	if ia: ia.modo_treino = "" if MODOS[modo] == "cpu" else MODOS[modo]

func _physics_process(dt: float) -> void:
	if not main or not main.p1: return
	main.tempo = main.tempo_round   # relógio parado
	# vida: volta cheia quando o lutador fica um tempo sem apanhar ou desce de 35%
	for i in 2:
		var l: Lutador = main.p1 if i == 0 else main.p2
		_t_sem_apanhar[i] += dt
		if l.estado in ["parado", "andando", "agachado"] and (_t_sem_apanhar[i] > 1.2 or l.vida < l.vida_max * 0.35):
			l.vida = l.vida_max
	_teclas()
	main.painel.definir_treino(_texto())

func _teclas() -> void:
	var f1 := Input.is_key_pressed(KEY_F1); var tab := Input.is_key_pressed(KEY_TAB); var f4 := Input.is_key_pressed(KEY_F4)
	if f1 and not _f1:
		Lutador.debug_caixas = not Lutador.debug_caixas
		for l in [main.p1, main.p2]: l.caixas.queue_redraw()
	if tab and not _tab:
		modo = (modo + 1) % MODOS.size(); _aplicar_modo(); Som.tela("mover")
	if f4 and not _f4:
		main.p1.reiniciar(-60.0); main.p2.reiniciar(60.0)
		main.p1.controle = true; main.p2.controle = true
	_f1 = f1; _tab = tab; _f4 = f4

func _texto() -> String:
	var t := "TREINO   BONECO: %s (TAB)   CAIXAS F1   MEIO F4" % NOMES[MODOS[modo]]
	if ultimo != "": t += "\n" + ultimo
	return t

## números do golpe que acabou de encostar (de qualquer lado)
func _ao_acertar(atacante: Lutador, defensor: Lutador, dano: float, _p: Vector2, defendeu: bool) -> void:
	_t_sem_apanhar[0 if defensor == main.p1 else 1] = 0.0
	if not atacante: return
	if defendeu and defensor == main.p1 and not defensor.ia:   # quando ele começou a segurar "trás", comparado com a janela
		var antes := roundi((defensor._relogio - defensor._tras_desde) * 60.0)
		var janela := roundi(float(defensor.estilo.get("perfeita", Lutador.PERFEITA)) * 60.0)
		if defensor.foi_perfeita: ultimo = "DEFESA PERFEITA!   VOCÊ SEGUROU %d QUADRO%s ANTES DO GOLPE" % [antes, "" if antes == 1 else "S"]
		elif antes <= janela: ultimo = "DEFESA NORMAL: SOLTE \"TRÁS\" POR UM INSTANTE ANTES DE TENTAR DE NOVO"
		else: ultimo = "DEFESA NORMAL: CEDO DEMAIS, %s ANTES   (A PERFEITA PEDE ATÉ %d)" % ["%d QUADROS" % antes if antes < 60 else "MAIS DE 1 SEGUNDO", janela]
		return
	var g: Dictionary = atacante.golpe
	var quem := "VOCÊ" if atacante == main.p1 else "BONECO"
	if g.is_empty() or not g.has("ativo"):
		ultimo = "%s: %s   DANO %d%s" % [quem, atacante.golpe_nome.to_upper() if atacante.golpe_nome != "" else "ESPECIAL", roundi(dano), "   (DEFENDEU)" if defendeu else ""]
		return
	var v: float = g["vel"]
	var prep := roundi(g["ativo"][0] / (v * g["acel"]) * 60.0)
	var ativo := roundi((g["ativo"][1] - g["ativo"][0]) / v * 60.0)
	var recup := roundi((g["fim"] - g["ativo"][1]) / v * 60.0)
	# vantagem: quanto o defensor ainda fica preso menos quanto falta para o atacante voltar a agir
	var falta := maxf(0.0, (g["fim"] - atacante.boneco.t) / v)
	var vant := roundi((defensor.duracao_estado - falta) * 60.0)
	var vtxt := ("+%d" % vant) if vant > 0 else str(vant)
	if defensor.estado in ["queda", "caido", "nocaute"]: vtxt = "DERRUBA"   # queda = no ar; caido = rasteira
	ultimo = "%s: %s   PREP %d  ATIVO %d  RECUP %d   DANO %d   VANTAGEM %s%s" % [quem, String(g["nome"]).to_upper().replace("_", " "),
		prep, ativo, recup, roundi(dano), vtxt, "   (DEFENDEU)" if defendeu else ""]
