extends Node
class_name Passinho
## Easter egg de Recife: o PASSINHO (homenagem ao passo do brega funk recifense, "dois pra lá, dois pra cá",
## com as mãos acompanhando os pés).
## Depois de vencer um round, o jogador HUMANO que venceu tem 5 s (a partir da pose de vitória) para fazer:
##     ← → ← →  e  chute (fraco ou forte)        (ou → ← → ← e chute; vale começar por qualquer lado)
## Teclado P1: A D A D + U (ou I). P2: ← → ← → + numpad 4 (ou 5). Controle: direcional + A (ou B).
## O lutador troca a pose de vitória pelo passinho em loop; enquanto ele dança (ou enquanto a sequência está
## sendo digitada dentro da janela) o main segura a passagem para o próximo round (Passinho.segurando).
## As folhas ficam em res://assets/<id>/pixel/extra/<id>_passinho.json (+ páginas): se não existir, nada acontece.
## Teste sem tela: -- --passinho_teste  (o vencedor, mesmo CPU, dança sozinho logo depois de vencer);
##                 -- --passinho_teste=entrada  (aperta de verdade ← → ← → + chute no InputMap do vencedor).

const CONTROLES := preload("res://scripts/controles.gd")
const JANELA := 5.0          # segundos para digitar a sequência
const TOQUES := 4            # toques alternados para os lados antes do chute
const LOOPS := 2             # quantas vezes o passinho toca antes de liberar o próximo round
const ACAO := "passinho"

var lut: Lutador
var t := 0.0
var etapa := 0               # toques alternados já feitos
var _lado := 0               # lado do último toque (-1, 1)
var _x_ant := 0
var dancando := false
var t_danca := 0.0
var _dur := 2.7
var _teste := ""

## junta uma animação extra ("passinho", "gancho") na folha do lutador (chamado uma vez, logo depois de carregar a folha)
static func anexar(folha: Dictionary, caminho: String, acao := ACAO) -> void:
	if folha.get("anims", {}).has(acao): return
	var cid := _id(caminho)
	if cid == "": return
	var p := "res://assets/%s/pixel/extra/%s_%s.json" % [cid, cid, acao]
	if not (ResourceLoader.exists(p) or FileAccess.file_exists(p)): return
	var extra := Sprites.carregar(p)
	if extra["anims"].has(acao):
		folha["anims"][acao] = extra["anims"][acao]

## id do personagem pela pasta: res://assets/<id>/pixel/... (vale também para folhas em subpastas)
static func _id(caminho: String) -> String:
	var partes := caminho.split("/")
	var i := partes.find("assets")
	return partes[i + 1] if i >= 0 and i + 1 < partes.size() else ""

## começa a observar a sequência do vencedor (chamado quando ele entra no estado "vitoria")
static func observar(l: Lutador) -> void:
	if not l.boneco.tem(ACAO): return
	var teste := ""
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--passinho_teste"): teste = "entrada" if a.ends_with("=entrada") else "auto"
	if l.ia and teste == "": return            # só para quem está jogando de verdade
	for c in l.get_children():
		if c is Passinho: c.queue_free()
	var p := Passinho.new()
	p.lut = l; p._teste = teste
	l.add_child(p)

## o main pergunta antes de ir para o próximo round
static func segurando(v: Lutador) -> bool:
	if v == null: return false
	for c in v.get_children():
		if c is Passinho and not c.is_queued_for_deletion(): return c._segurar()
	return false

func _segurar() -> bool:
	if dancando: return t_danca < _dur * LOOPS
	return etapa > 0 and t < JANELA

func _physics_process(dt: float) -> void:
	if lut == null or lut.estado != "vitoria":
		queue_free(); return
	if dancando:
		t_danca += dt
		return
	t += dt
	if t > JANELA:
		set_physics_process(false); return
	if _teste == "auto":
		if t > 0.4: _dancar()
		return
	if _teste == "entrada": _apertar_teste()
	var e: Dictionary = CONTROLES.ler(lut.jogador)
	var x: float = e.get("x", 0.0)
	var d := 1 if x > 0.5 else (-1 if x < -0.5 else 0)
	if d != 0 and d != _x_ant:                 # um toque novo para um lado
		if etapa > 0 and d == _lado: etapa = 1  # repetiu o lado: recomeça contando este toque
		else: etapa = mini(etapa + 1, TOQUES)
		_lado = d
	_x_ant = d
	if e.get("chute", false) or e.get("chute_alto", false):
		if etapa >= TOQUES: _dancar()
		else: etapa = 0
	elif e.get("jab", false) or e.get("direto", false):
		etapa = 0

func _dancar() -> void:
	dancando = true; t_danca = 0.0
	lut.tocar(ACAO, 1.0, true)
	_dur = maxf(0.5, lut.boneco.duracao())
	if _teste != "": print("PASSINHO: %s dançando (%.2f s por volta)" % [lut.personagem, _dur])

## teste: aperta e solta as ações do vencedor no InputMap (← → ← → e chute), 0,15 s cada
func _apertar_teste() -> void:
	var p := "p%d_" % lut.jogador
	var seq := [p + "esq", p + "dir", p + "esq", p + "dir", p + "chute"]
	var i := int(floorf((t - 0.3) / 0.15))
	var agora: String = seq[i / 2] if i >= 0 and i % 2 == 0 and i / 2 < seq.size() else ""
	for acao in [p + "esq", p + "dir", p + "chute"]:
		if acao == agora and not Input.is_action_pressed(acao): Input.action_press(acao)
		elif acao != agora and Input.is_action_pressed(acao): Input.action_release(acao)
