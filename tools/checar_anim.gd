extends Node
# Checagem das animações de luta: acha os "trancos" que o olho vê no jogo, direto do JSON dos sprites.
# Feita para rodar depois de cada render no Blender (por gente ou por IA) e reprovar antes de chegar ao jogo.
# Correção dos membros e do chão: fonte-blender/animacao/remodelagem (juntas.py e assenta.py)
#
# Uso: godot --headless --path . res://tools/checar_anim.tscn [-- OGRUM,NYRA] [--so-falhas] [--json=arquivo.json]
#      (cena, e não -s, para os autoloads existirem). Sai com código 1 se houver FALHA.
#
# O que mede (distância média dos ossos em metros: mãos, pés, cabeça, peito, antebraços e canelas em relação à
# pélvis, mais a própria pélvis):
#   saida   pose em que o jogo CORTA o golpe (golpe["fim"]) x pose do idle (ou do agachado). O jogo troca de
#           animação sem transição: o que for diferente aparece como um tranco na volta à guarda.
#   entrada idle (ou agachado) x primeiro quadro do golpe: tranco no começo.
#   salto   maior diferença entre dois quadros seguidos, comparada à mediana da própria animação: um quadro
#           que "teleporta" o corpo no meio do movimento (falta quadro intermediário).
#   deslize a pélvis anda para os lados entre dois quadros: deslocamento gravado no desenho (deveria ficar
#           no lugar e o jogo mover o nó).
#   costura animação em loop: último quadro x primeiro.
# Golpes aéreos não têm saída (o jogo segura um quadro até o chão). Especiais e "intro/victory" só geram AVISO:
# podem ter teleporte de propósito.

const OSSOS := ["hand_l", "hand_r", "foot_l", "foot_r", "head", "spine_03", "lowerarm_l", "lowerarm_r", "calf_l", "calf_r"]
const PADRAO := ["idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "hit_high", "hit_low", "block",
	"knockdown", "getup", "victory", "intro", "crouch", "crouch_down", "crouch_block", "crouch_punch", "crouch_kick",
	"jump", "jump_kick", "jump_punch", "special"]
const AEREOS := ["soco_ar", "chute_ar", "salto_alto"]
const SO_AVISO := ["intro", "victory", "special"]   # mais as animações próprias dos especiais (nomes fora do PADRAO)
const LOCOMOCAO := ["walk_fwd", "walk_back", "jump", "knockdown", "getup", "jump_kick", "jump_punch"]

# limites [aviso, falha], calibrados nos 20 lutadores de 21/12 (mediana da saída = 0,001 m; o tranco do chute do
# OGRUM = 0,27 m; o salto do soco aéreo da NYRA = 0,33 m)
const LIM_SAIDA := [0.04, 0.08]
const LIM_ENTRADA := [0.04, 0.08]
const LIM_SALTO := [0.18, 0.22]          # e ao menos SALTO_X vezes a mediana da animação
const SALTO_X := [2.5, 3.5]
const LIM_DESLIZE := [0.10, 0.15]        # m de pélvis na horizontal entre dois quadros (fora da locomoção)
const LIM_COSTURA := [0.06, 0.10]

var _falhas := 0
var _avisos := 0
var _so_falhas := false
var _relatorio := []

func _ready() -> void:
	_rodar.call_deferred()

func _dif(a: Dictionary, b: Dictionary) -> float:
	var pa: Vector2 = a.get("pelvis", Vector2.ZERO)
	var pb: Vector2 = b.get("pelvis", Vector2.ZERO)
	var soma := (pa - pb).length()
	var n := 1
	for o in OSSOS:
		if a.has(o) and b.has(o):
			soma += ((a[o] - pa) - (b[o] - pb)).length()
			n += 1
	return soma / n

## 0 = ok, 1 = aviso, 2 = falha
func _nivel(v: float, lim: Array) -> int:
	return 2 if v > lim[1] else (1 if v > lim[0] else 0)

func _anotar(id: String, alvo: String, teste: String, nivel: int, valor: float, detalhe: String) -> void:
	if nivel == 0: return
	if nivel == 2: _falhas += 1
	else: _avisos += 1
	_relatorio.append({"id": id, "alvo": alvo, "teste": teste, "nivel": "FALHA" if nivel == 2 else "aviso",
		"valor": snappedf(valor, 0.001), "detalhe": detalhe})

func _rodar() -> void:
	var ids: Array = Personagens.ORDEM.duplicate()
	var json_saida := ""
	for a in OS.get_cmdline_user_args():
		if a == "--so-falhas": _so_falhas = true
		elif a.begins_with("--json="): json_saida = a.split("=", true, 1)[1]
		elif not a.begins_with("--"): ids = Array(a.to_upper().split(","))
	for id in ids:
		_checar(id)
	_imprimir()
	if json_saida != "":
		var f := FileAccess.open(json_saida, FileAccess.WRITE)
		f.store_string(JSON.stringify({"falhas": _falhas, "avisos": _avisos, "itens": _relatorio}, "\t"))
		f.close()
	get_tree().quit(1 if _falhas > 0 else 0)

func _checar(id: String) -> void:
	var l: Lutador = load("res://scripts/lutador.gd").new()
	l.personagem = id
	add_child(l)
	var folha: Dictionary = l.boneco.folha
	var anims: Dictionary = folha["anims"]
	var fps: float = l.boneco.fps
	for ac in PADRAO:
		if not anims.has(ac):
			_anotar(id, ac, "falta", 1, 0.0, "sem animação, usa %s" % Sprites.resolver(folha, ac))
	var idle0: Dictionary = l.boneco.anim_de("idle")["quadros"][0]["ossos"]
	var agachado: Dictionary = l.boneco.anim_de("crouch")["quadros"][-1]["ossos"]

	# golpes: entrada e saída, como o jogo toca (corte em golpe["fim"])
	for g in l.golpes:
		if g in AEREOS: continue
		var d: Dictionary = l.golpes[g]
		var a: Dictionary = l.boneco.anim_de(d["anim"])
		if a.is_empty(): continue
		var qs: Array = a["quadros"]
		var base: Dictionary = agachado if d.get("agachado", false) else idle0
		var nome_base := "agachado" if d.get("agachado", false) else "idle"
		var do_chao: bool = g == "gancho"   # sai agachado e termina em pé
		var e := _dif(agachado if do_chao else base, qs[0]["ossos"])
		_anotar(id, g, "entrada", _nivel(e, LIM_ENTRADA), e, "%s -> quadro 0 de %s" % ["agachado" if do_chao else nome_base, a["nome"]])
		var i_fim := Sprites.indice(a, d["fim"], fps)
		var s := _dif(qs[i_fim]["ossos"], base)
		_anotar(id, g, "saida", _nivel(s, LIM_SAIDA), s,
			"o jogo corta %s no quadro %d de %d e volta ao %s" % [a["nome"], i_fim, qs.size(), nome_base])

	# cada animação: salto entre quadros, deslize da pélvis, costura do loop
	for nome in anims:
		var a: Dictionary = anims[nome]
		var qs: Array = a["quadros"]
		if qs.size() < 3: continue
		var so_aviso: bool = nome in SO_AVISO or not nome in PADRAO
		var difs := []
		var maior := 0.0
		var em := 0
		var desl := 0.0
		var em_desl := 0
		for i in qs.size() - 1:
			var o0: Dictionary = qs[i]["ossos"]
			var o1: Dictionary = qs[i + 1]["ossos"]
			var dd := _dif(o0, o1)
			difs.append(dd)
			if dd > maior: maior = dd; em = i
			var px := absf((o1.get("pelvis", Vector2.ZERO) as Vector2).x - (o0.get("pelvis", Vector2.ZERO) as Vector2).x)
			if px > desl: desl = px; em_desl = i
		difs.sort()
		var mediana: float = maxf(difs[difs.size() / 2], 0.01)
		var nv := mini(_nivel(maior, LIM_SALTO), 2 if maior / mediana >= SALTO_X[1] else (1 if maior / mediana >= SALTO_X[0] else 0))
		if so_aviso: nv = mini(nv, 1)
		_anotar(id, nome, "salto", nv, maior, "quadros %d-%d de %d (%.1fx a mediana): falta quadro intermediário" % [em, em + 1, qs.size(), maior / mediana])
		if not nome in LOCOMOCAO:
			var nd := _nivel(desl, LIM_DESLIZE)
			if so_aviso: nd = mini(nd, 1)
			_anotar(id, nome, "deslize", nd, desl, "pélvis anda %.2f m entre os quadros %d-%d: deslocamento gravado no desenho" % [desl, em_desl, em_desl + 1])
		if a["loop"]:
			var c := _dif(qs[-1]["ossos"], qs[0]["ossos"])
			_anotar(id, nome, "costura", _nivel(c, LIM_COSTURA), c, "último quadro x primeiro (loop)")
	l.queue_free()

func _imprimir() -> void:
	var atual := ""
	for r in _relatorio:
		if _so_falhas and r["nivel"] != "FALHA": continue
		if r["id"] != atual:
			atual = r["id"]
			print("== ", atual)
		print("  %-5s %-13s %-8s %.3f  %s" % [r["nivel"], r["alvo"], r["teste"], r["valor"], r["detalhe"]])
	print("RESUMO: %d falha(s), %d aviso(s)" % [_falhas, _avisos])
