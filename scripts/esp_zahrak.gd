extends RefCounted
class_name EspZahrak
## ZAHRAK, o guardião do poço.
##   Poço Aberto (zahrak_poco): ↓ ↘ → + soco. O balde bate no chão e abre um poço: no fraco, ali mesmo; no forte, a água corre por
##     baixo da areia e ele abre longe. Fica uns segundos esperando. Quem pisa ouve a água subir (0,24 s para sair) e leva a coluna.
##   Roda da Corrente (zahrak_roda): ↓ ↙ ← + soco. Gira a corrente em volta de si: uma volta no fraco, duas no forte. Acerta dos
##     dois lados e quebra o projétil que encostar no círculo.

const COR := [Color8(16, 50, 66), Color8(44, 134, 156), Color8(92, 204, 214), Color8(232, 252, 250)]
const PEDRA := [Color8(96, 84, 82), Color8(168, 152, 138), Color8(232, 218, 194)]
const BARRO := [Color8(52, 34, 24), Color8(150, 112, 72), Color8(214, 178, 120)]

static func cor(l: Lutador) -> Color: return Skins.cor(l, COR[2])
## na roupa Poço Seco o que sai do chão é areia, e o som acompanha
static func som(l: Lutador, nome: String, x: float) -> void:
	Som.esp(l, nome + ("_seco" if Skins.id_de(l.jogador, l.personagem) == "seco" else ""), 0.0, 0.03, x)

# ================================================================ o poço
class Poco extends Projetil:
	const CORRE := 0.16        # a água correndo até o lugar (só no forte)
	const ABRE := 0.2
	const COLUNA := 0.52
	const PISA := 17.0         # px do meio do poço
	var longe := 0.0
	var k := 0.0               # quanto está aberto
	var pegou := false         # a coluna acerta uma vez e continua subindo
	var c: Color

	func iniciar(dono_: Node2D, esp_: Dictionary, dir_: int) -> void:
		super.iniciar(dono_, esp_, dir_)
		var l := dono_ as Lutador; fase = "corre"; z_index = 3; c = EspZahrak.cor(l)
		longe = 0.0 if esp.get("_forca", "forte") == "fraco" else float(esp["longe_forte"]) - float(esp["longe_fraco"])
		var x := clampf(position.x + dir * longe, -l.limite_x, l.limite_x); longe = absf(x - position.x); position.x = roundf(x)

	func ativo() -> bool: return vivo and fase == "sobe" and not pegou and t_fase < 0.2 and _round_valendo()
	func pode_anular() -> bool: return false
	func voador() -> bool: return false
	func ameaca() -> bool: return fase in ["aviso", "sobe"]
	## a coluna sobe por baixo: o golpe vem do meio do poço, não de quem o abriu
	func origem_x(alvo: Node2D) -> float:
		var d := alvo.position.x - position.x
		return position.x if absf(d) > 5.0 else super.origem_x(alvo)

	func _muda(f: String) -> void: fase = f; t_fase = 0.0

	func _pisou() -> bool:
		var op := (dono as Lutador).oponente
		return op != null and op.position.y > -2.0 and absf(op.position.x - position.x) < PISA and not op.invencivel and not op.estado in ["queda", "caido", "levantando", "rolando", "nocaute", "agarrado"]

	func _physics_process(dt: float) -> void:
		if not vivo: return
		if congelado > 0.0: congelado -= dt; return
		t_fase += dt; tempo = 0.0
		if fase != "seca" and (not _round_valendo() or (_dono_golpeado() and fase != "sobe")): _seca()
		match fase:
			"corre":
				if t_fase >= (CORRE if longe > 4.0 else 0.0): _muda("abre"); EspZahrak.som(dono, "zahrak_poco_abre", position.x)
			"abre":
				k = clampf(t_fase / ABRE, 0.0, 1.0)
				if k >= 1.0: _muda("espera_pe")
			"espera_pe":
				if _pisou(): _muda("aviso"); EspZahrak.som(dono, "zahrak_poco_aviso", position.x)
				elif t_fase >= float(esp["dura"]): _seca()
			"aviso":
				if t_fase >= float(esp["aviso"]):
					_muda("sobe"); z_index = 12; EspZahrak.som(dono, "zahrak_poco_sobe", position.x)
					var m = (dono as Lutador).main_ref
					if m: m.tremor = maxf(m.tremor, 0.16); m.tremor_forca = maxi(m.tremor_forca, 1)
			"sobe":
				if t_fase >= COLUNA: z_index = 3; _seca()
			"seca":
				k = 1.0 - clampf(t_fase / 0.25, 0.0, 1.0)
				if k <= 0.0: vivo = false; queue_free(); return
		queue_redraw()

	func _seca() -> void:
		if fase == "seca": return
		var estava := fase; _muda("seca")
		if estava != "sobe": EspZahrak.som(dono, "zahrak_poco_fim", position.x)

	func apos_acerto(_alvo: Node2D) -> void: pegou = true
	func explodir(_com_fx := true) -> void: _seca()

	func _draw() -> void:
		var claro := c.lightened(0.7); var esc: Color = c.darkened(0.72)
		if fase == "corre":      # a areia molhada avança em linha até o lugar
			var kk := clampf(t_fase / CORRE, 0.0, 1.0); var x0_ := -dir * longe
			for i in 9:
				var x := x0_ + dir * longe * clampf(kk - i * 0.05, 0.0, 1.0); FxEsp.r(self, x, -1.0 - (i % 2), 4.0 - i * 0.3, 1.0, claro if i < 2 else (c if i < 5 else esc))
			return
		var rx := roundf(19.0 * sqrt(k)); var ry := maxf(1.0, roundf(5.0 * k))
		if rx < 2.0: return
		_elipse(Vector2(0, 2), rx + 5.0, ry + 3.0, BARRO[0]); _elipse(Vector2(0, 1), rx + 4.0, ry + 2.0, BARRO[1]); _elipse(Vector2(0, 0), rx + 3.0, ry + 2.0, PEDRA[1]); _elipse(Vector2(0, -1), rx + 2.0, ry + 1.0, PEDRA[2])      # a boca de pedra clara: tem que aparecer até embaixo da sombra de quem pisa
		_elipse(Vector2(0, 0), rx, ry, esc)
		var cheio := 0.35 if fase in ["abre", "espera_pe", "seca"] else 1.0
		_elipse(Vector2(0, 1), rx - 2.0, ry * (0.45 + 0.4 * cheio), c.darkened(0.3 if cheio < 1.0 else 0.0))
		for i in 7:              # emendas das pedras da boca
			var a := PI * (0.06 + 0.147 * i); FxEsp.r(self, cos(a) * (rx + 2.0), sin(a) * (ry + 1.0), 1.0, 3.0, PEDRA[0])
		var q := floorf(t_fase * 12.0)
		if fase == "espera_pe":  # um reflexo passeia na água; perto do fim ele pisca
			if t_fase < float(esp["dura"]) - 0.8 or int(t_fase * 10.0) % 2 == 0:
				var x := fposmod(q * 1.5, 18.0) - 9.0; FxEsp.r(self, x, 1.0, 4.0, 1.0, c); FxEsp.r(self, -x * 0.6, 3.0, 2.0, 1.0, claro)
		elif fase == "aviso":
			for i in 7:
				var kk := fposmod(t_fase * 5.0 + FxEsp.h(i), 1.0); FxEsp.r(self, (FxEsp.h(i + 9) - 0.5) * 26.0, -kk * 13.0, 2.0, 2.0, claro if i % 2 else c)
			_elipse(Vector2(0, -1), rx - 4.0, 3.0, c); FxEsp.r(self, -5.0, -2.0, 10.0, 1.0, claro)
		elif fase == "sobe": _coluna(claro)

	func _elipse(o: Vector2, rx: float, ry: float, cr: Color) -> void:
		for y in range(-int(ry), int(ry) + 1):
			var w := roundf(rx * sqrt(maxf(0.0, 1.0 - (y / (ry + 0.5)) * (y / (ry + 0.5))))); FxEsp.r(self, o.x - w, o.y + y, w * 2.0, 1.0, cr)

	## o jorro: sete jatos pontudos que se abrem em leque, cada um com a sua altura e a sua hora de cair
	func _coluna(claro: Color) -> void:
		var kk := t_fase / COLUNA; var q := int(t_fase * 24.0); var fundo := c.darkened(0.42); var brilho := claro.lightened(0.5)
		for passo_ in 3:         # contorno escuro, água e veio claro, nessa ordem, para os jatos virarem uma massa só
			for i in 7:
				var lado := (i - 3) / 3.0; var forca := 1.0 - 0.5 * absf(lado) + 0.16 * FxEsp.h(i + 60); var fim := 1.0 - 0.18 * absf(lado)
				var alto := 112.0 * forca * (sqrt(clampf(kk / 0.24, 0.0, 1.0)) if kk < 0.42 else maxf(0.0, 1.0 - pow((kk - 0.42) / (fim - 0.42), 1.5)))
				var y := 0.0
				while y < alto:
					var f := y / alto; var x := lado * (9.0 + 30.0 * f * f) + roundf(1.5 * sin(y * 0.13 - q * 1.1 + i)); var w := roundf(lerpf(7.0, 1.0, f * f))
					if passo_ == 0: FxEsp.r(self, x - w - 1.0, -y - 4.0, w * 2.0 + 2.0, 4.0, fundo)
					elif passo_ == 1: FxEsp.r(self, x - w, -y - 3.0, w * 2.0, 3.0, c if f < 0.7 else claro)
					elif int(y / 3.0 - q * 2 + i * 2) % 6 in [0, 1, 2]: FxEsp.r(self, x - w * 0.5, -y - 3.0, 2.0, 3.0, brilho if i % 2 else claro)
					y += 3.0
		for i in 9:              # espuma rasteira em volta da boca
			var d := (FxEsp.h(i + 80) - 0.5) * 2.0; FxEsp.r(self, d * (16.0 + 22.0 * minf(1.0, kk * 2.0)) - 2.0, -2.0 - 5.0 * FxEsp.h(i + q % 5), 4.0, 2.0, brilho if i % 2 else claro)
		for i in 12:
			var vx := (FxEsp.h(i + 20) - 0.5) * 150.0; var vy := 150.0 + 130.0 * FxEsp.h(i + 40); var yy := -vy * t_fase * 1.4 + 520.0 * t_fase * t_fase
			if yy < 2.0: FxEsp.r(self, vx * t_fase, yy, 2.0, 2.0, claro if i % 3 else brilho)

# ================================================================ o rastro da roda: a água que o balde vai soltando
class Rastro extends Node2D:
	var l: Lutador
	var pts: Array = []        # [posição, lado: 1 = perto da câmera, -1 = atrás dele]
	var atras := false         # são dois rastros: a metade de trás da volta passa por trás do corpo
	var gotas: Array = []
	var n := 0
	func _ready() -> void: z_index = 8 if atras else 12
	func _process(dt: float) -> void:
		var gira: bool = is_instance_valid(l) and l.estado == "especial" and l.ef.get("fase", "") == "gira"
		if gira and l.congelado <= 0.0:
			var p := l.posicao_osso("arma"); n += 1
			pts.push_front([p, -sin(deg_to_rad(205.0 + 60.0 * (l.boneco.t * l.boneco.fps - 3.0)))])
			if n % 3 == 0 and not atras: gotas.append([p, Vector2((p.x - l.position.x) * 1.6, -20.0), 0.0])
		if pts.size() > (15 if gira else 0) and not pts.is_empty(): pts.pop_back()
		for g in gotas: g[2] += dt; g[1].y += 420.0 * dt; g[0] += g[1] * dt
		gotas = gotas.filter(func(g): return g[2] < 0.5 and g[0].y < 0.0)
		if not gira and pts.is_empty() and gotas.is_empty(): queue_free(); return
		queue_redraw()
	func _draw() -> void:
		var c := EspZahrak.cor(l) if is_instance_valid(l) else EspZahrak.COR[2]; var claro := c.lightened(0.7)
		for i in pts.size() - 1:      # a volta vista um pouco de cima: perto da câmera ela desce, atrás ela sobe. Junto do balde a curva ainda está fechada
			var lado: float = pts[i][1]
			if (lado < 0.0) != atras: continue
			var a := (pts[i][0] as Vector2) + Vector2(0, lado * 15.0 * minf(1.0, i / 4.0)); var b := (pts[i + 1][0] as Vector2) + Vector2(0, float(pts[i + 1][1]) * 15.0 * minf(1.0, (i + 1) / 4.0))
			FxEsp.lin(self, a, b, Color(c if i > 2 else claro, 0.85 - i * 0.045), 4 if i < 4 else (3 if i < 9 else 1))
		for g in gotas: FxEsp.r(self, g[0].x, g[0].y, 2.0, 2.0, claro if g[2] < 0.2 else c)

# ================================================================ entrada
static func iniciar(l: Lutador, vel: float) -> void:
	var d := absf(l.oponente.position.x - l.position.x) if l.oponente else 100.0
	if l.esp["tipo"] == "zahrak_roda":
		if l.ia: l.forca_esp = "fraco" if d < 60.0 else "forte"
		l.ef["fase"] = "sobe"; l.ef["volta"] = 0; Especiais._anim(l, "zahrak_roda", 1.45); return
	if l.ia: l.forca_esp = "fraco" if d < 95.0 else "forte"
	l.ef["fase"] = "ergue"; Especiais._anim(l, "special", vel)

## 1 = acabou
static func passo(l: Lutador, _dt: float) -> int:
	var ef := l.ef; var q: float = l.boneco.t * l.boneco.fps
	if l.esp["tipo"] == "zahrak_poco":
		if ef["fase"] == "ergue" and q >= 7.0:
			ef["fase"] = "bateu"; l.lancado = true; var x := l.position.x + l.olhando * float(l.esp["longe_fraco"])
			FxEsp.tocar(Especiais._pai(l), "zahrak_baque", Vector2(x, 0.0), l.olhando, 0.34, {"cor": cor(l)}, 9); Som.esp(l, "zahrak_poco_bate", 0.0, 0.03, x)
			if l.main_ref:
				var e: Dictionary = l.esp.duplicate(); e["classe"] = Poco; l.main_ref.criar_objeto(l, e, Vector2(x, 0.0))
				l.main_ref.tremor = maxf(l.main_ref.tremor, 0.1); l.main_ref.tremor_forca = maxi(l.main_ref.tremor_forca, 1)
		return 1 if Especiais._anim_acabou(l) else 0
	if ef["fase"] == "sobe" and q >= 2.6:
		ef["fase"] = "gira"; l.lancado = true; 
		for lado in [false, true]: var r := Rastro.new(); r.l = l; r.atras = lado; Especiais._pai(l).add_child(r)
	if ef["fase"] == "gira":
		var volta := int((q - 3.0) / 6.0); var fim := 9.0 if l.forca_esp == "fraco" else 15.0
		if volta != int(ef["volta"]) and q < fim: ef["volta"] = volta; l.ja_acertou = false; som(l, "zahrak_roda_volta", l.position.x)
		if q >= fim:
			ef["fase"] = "guarda"; l.boneco.t = 15.4 / l.boneco.fps
		else:
			_quebra(l)
			var ult := volta == (0 if l.forca_esp == "fraco" else 1); var m := l.posicao_osso("hand_r"); var b := l.posicao_osso("arma"); var circ := [[b, 12.0], [m.lerp(b, 0.7), 7.0], [m.lerp(b, 0.45), 6.0]]
			if q >= 3.0 and not l.ja_acertou:
				var g := Especiais._g(l, {"derruba": ult, "empurra": float(l.esp["empurra"]) if ult else 20.0}); l._acertar_com(g, circ)
	return 1 if Especiais._anim_acabou(l) else 0

## o projétil do outro que entra no círculo da corrente se parte
static func _quebra(l: Lutador) -> void:
	if l.main_ref == null: return
	var area := Rect2(l.position.x - 72.0, l.position.y - 122.0, 144.0, 116.0)
	for pr in l.main_ref.projeteis:
		if not is_instance_valid(pr) or not pr.vivo or pr.dono == l or not pr.voador() or not (pr.ativo() or pr.pode_anular()): continue
		if not area.intersects(pr.retangulo()): continue
		FxEsp.tocar(Especiais._pai(l), "zahrak_quebra", pr.position, l.olhando, 0.3, {"cor": cor(l)}); Som.esp(l, "zahrak_roda_quebra", 0.0, 0.03, pr.position.x)
		pr.explodir()

static func interceptar(_l: Lutador, _at: Lutador, _g: Dictionary, _ponto: Vector2, _de_x: float) -> int:
	return 0

static func limpar(_l: Lutador) -> void: pass

# ================================================================ DESENHO (olhando para a direita)
static func desenhar(ci: CanvasItem, nome: String, t: float, p: Dictionary, k: float, _vida: float) -> void:
	var c: Color = p.get("cor", COR[2]); var claro := c.lightened(0.7)
	match nome:
		"zahrak_baque":    # o fundo do balde no chão: areia para os lados e respingo
			var r := 8.0 + 26.0 * sqrt(k)
			if k < 0.7: FxEsp.anel_tracejado(ci, Vector2(0, 0), r, r * 0.22, 16, BARRO[2] if k < 0.35 else BARRO[1], 0.2)
			for i in 12:
				var vx := (FxEsp.h(i) - 0.5) * 190.0; var y := -(60.0 + 90.0 * FxEsp.h(i + 5)) * t + 420.0 * t * t
				if y < 0.0: FxEsp.r(ci, vx * t, y, 2.0, 2.0, claro if i % 3 == 0 else BARRO[1 + i % 2])
		"zahrak_quebra":   # o elo corta o projétil: estrela curta e lascas
			FxEsp.brilho(ci, Vector2.ZERO, int(12.0 * (1.0 - k)), c, claro.lightened(0.5))
			for i in 8:
				var d := Vector2.from_angle(i * 0.785 + 0.2); FxEsp.lin(ci, d * (4.0 + 18.0 * k), d * (4.0 + 18.0 * k + 5.0 * (1.0 - k)), claro if i % 2 else c, 1)

# ================================================================ CPU
static func vale(eu: Lutador, op: Lutador, dist: float, e: Dictionary, reage: String) -> float:
	if e.get("tipo", "") == "zahrak_roda":
		if reage == "projetil": return 0.65
		if reage != "" or op.estado in ["caido", "levantando", "rolando", "queda", "nocaute"]: return 0.0
		return 0.3 if dist < 78.0 else 0.0
	if reage != "" or op.estado == "nocaute": return 0.0
	if is_instance_valid(eu.armadilha): return 0.02
	if op.estado in ["caido", "queda"]: return 0.5 if dist > 40.0 and dist < 150.0 else 0.0      # rival no chão: hora de armar
	return 0.34 if dist > 105.0 and dist < 185.0 else 0.04
