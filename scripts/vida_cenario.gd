class_name VidaCenario
extends Node2D
## Vida extra dos palcos, desenhada em pixel num nó só (sem nós por partícula):
## modo "longe": bandos de criaturas aladas cruzando o céu (e relâmpagos no campanário);
## modo "perto": partículas do ambiente (cinzas, pétalas, fagulhas, chuva, lascas de cristal, neve, bolhas)
## e pedrinhas caindo do alto quando um golpe forte acerta.

var modo := "perto"
var palco := "cenario_pixel"
var cen: Node2D            # CenarioPixel (dá o centro da câmera)
var tom := Color8(40, 30, 60)
var _rnd := RandomNumberGenerator.new()
var _c_ant := Vector2.INF
var _amb: Array = []       # [x, y, fase, vel]  (coordenadas de tela)
var _queda: Array = []     # [x, y, vy, vida]
var _bandos: Array = []    # {x, y, vx, n, offs}
var _prox_bando := 2.0
var _relampago := 0.0
var _prox_relampago := 6.0
var _t := 0.0

const F_PERTO := 0.9   # paralaxe das partículas de ambiente
const F_LONGE := 0.12
const AMB := {
	"cenario_pixel": {"n": 38, "tipo": "sobe", "cores": [Color8(255, 220, 140), Color8(190, 150, 240), Color8(120, 90, 170)]},
	"jardins": {"n": 46, "tipo": "petala", "cores": [Color8(255, 236, 242), Color8(250, 176, 200), Color8(214, 110, 150)]},
	"vidraria": {"n": 42, "tipo": "fagulha", "cores": [Color8(255, 246, 180), Color8(255, 176, 60), Color8(214, 90, 30)]},
	"campanario": {"n": 80, "tipo": "chuva", "cores": [Color8(190, 214, 255), Color8(130, 156, 214), Color8(90, 108, 170)]},
	"coracao": {"n": 34, "tipo": "cristal", "cores": [Color8(250, 230, 255), Color8(200, 140, 255), Color8(120, 70, 200)]},
	"dunas": {"n": 44, "tipo": "areia", "vento": 92.0, "cores": [Color8(255, 232, 186), Color8(236, 180, 124), Color8(176, 100, 62)]},
	"marpedra": {"n": 34, "tipo": "polen", "cores": [Color8(255, 248, 220), Color8(196, 226, 206), Color8(150, 176, 160)]},
	"arquivo": {"n": 26, "tipo": "petala", "sem_bando": true, "cores": [Color8(255, 246, 224), Color8(214, 194, 180), Color8(138, 116, 136)]},
	"salao": {"n": 36, "tipo": "sobe", "cores": [Color8(255, 240, 206), Color8(216, 180, 136), Color8(134, 112, 94)]},
	"feixe": {"n": 40, "tipo": "sobe", "cores": [Color8(255, 226, 150), Color8(240, 150, 70), Color8(150, 66, 34)]},
	"tempestade": {"n": 78, "tipo": "areia", "vento": 230.0, "cores": [Color8(240, 168, 96), Color8(170, 96, 58), Color8(110, 56, 44)]},
	"cidadela": {"n": 70, "tipo": "neve", "cores": [Color8(238, 248, 244), Color8(184, 206, 198), Color8(120, 150, 138)]},
	"lago": {"n": 40, "tipo": "neve", "cores": [Color8(236, 246, 252), Color8(150, 182, 210), Color8(86, 116, 156)]},
	"aurora": {"n": 34, "tipo": "polen", "cores": [Color8(236, 222, 255), Color8(176, 126, 246), Color8(108, 62, 184)]},
	"olimpo": {"n": 40, "tipo": "petala", "bando": Color8(250, 244, 232), "cores": [Color8(255, 226, 130), Color8(232, 176, 70), Color8(176, 118, 50)]},
	"canion": {"n": 58, "tipo": "folha", "vento": 62.0, "cores": [Color8(255, 230, 160), Color8(226, 156, 78), Color8(150, 84, 46)]},
	"hangar": {"n": 46, "tipo": "poeira", "sem_bando": true, "cores": [Color8(190, 236, 246), Color8(96, 150, 186), Color8(52, 84, 126)]},
	"invertido": {"n": 30, "tipo": "poeira", "sem_bando": true, "cores": [Color8(120, 140, 150), Color8(80, 96, 106), Color8(50, 60, 68)]},
	"planalto": {"n": 30, "tipo": "neve", "cores": [Color8(250, 252, 255), Color8(214, 220, 228), Color8(170, 178, 190)]},
	"bosque": {"n": 44, "tipo": "petala", "sem_bando": true, "cores": [Color8(255, 236, 140), Color8(236, 182, 60), Color8(176, 124, 34)]},
	"valmaris": {"n": 40, "tipo": "bolha", "sem_bando": true, "cores": [Color8(214, 240, 228), Color8(134, 198, 202), Color8(70, 154, 178)]},
	"forja": {"n": 54, "tipo": "fagulha", "sem_bando": true, "cores": [Color8(255, 236, 150), Color8(248, 140, 40), Color8(168, 50, 18)]},
	"feira": {"n": 30, "tipo": "polen", "sem_bando": true, "cores": [Color8(255, 240, 200), Color8(248, 200, 92), Color8(170, 122, 200)]},
	"astrolabios": {"n": 24, "tipo": "polen", "sem_bando": true, "cores": [Color8(255, 236, 170), Color8(214, 236, 232), Color8(150, 196, 170)]},
	"praia": {"n": 26, "tipo": "folha", "vento": 34.0, "sem_bando": true, "cores": [Color8(255, 240, 168), Color8(228, 184, 64), Color8(160, 108, 28)]},
	"orbe": {"n": 34, "tipo": "polen", "sem_bando": true, "cores": [Color8(255, 246, 204), Color8(242, 204, 92), Color8(200, 144, 42)]},
}
## relâmpago ao longe: cor do clarão por palco
const RELAMPAGO := {"campanario": Color(0.8, 0.86, 1.0), "cidadela": Color(0.72, 1.0, 0.8)}

func preparar(cenario: Node2D, id: String, modo_: String, fundo: Color) -> void:
	cen = cenario; palco = id if AMB.has(id) else "cenario_pixel"; modo = modo_
	tom = fundo.darkened(0.72); tom.a = 1.0
	_rnd.seed = hash(id + modo_)
	z_index = -94 if modo == "longe" else -30
	texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	if modo == "perto":
		for i in int(AMB[palco]["n"]):
			_amb.append([_rnd.randf_range(0, 480), _rnd.randf_range(0, 270), _rnd.randf() * TAU, _rnd.randf_range(0.6, 1.4)])

## palco fechado: sem bandos no céu. Tem que ser aqui e não no preparar(): ao entrar na árvore o Godot religa o
## _process de todo nó que tem um, e o desligamento feito antes disso se perdia
func _ready() -> void:
	if modo == "longe" and AMB[palco].get("sem_bando", false): set_process(false)

## golpe forte: pedrinhas/poeira caem do alto da tela
func agitar(forca: float) -> void:
	if modo != "perto" or forca < 0.9: return
	for i in int(clampf(forca * 4.0, 3.0, 9.0)):
		_queda.append([_rnd.randf_range(20, 460), _rnd.randf_range(-12, 0), _rnd.randf_range(0, 30), _rnd.randf_range(1.0, 1.6)])

func _centro() -> Vector2:
	return cen._centro() if cen and cen.has_method("_centro") else Vector2(0, -117)

func _process(dt: float) -> void:
	_t += dt
	var c := _centro()
	var dc := Vector2.ZERO if _c_ant == Vector2.INF else c - _c_ant
	_c_ant = c
	if modo == "perto":
		var tipo: String = AMB[palco]["tipo"]
		for a in _amb:
			a[0] -= dc.x * F_PERTO * float(a[3]) * 0.6
			a[1] -= dc.y * F_PERTO * 0.6
			match tipo:
				"sobe": a[0] += sin(_t * 0.9 + a[2]) * 6.0 * dt; a[1] -= 7.0 * a[3] * dt
				"petala": a[0] += (sin(_t * 1.6 + a[2]) * 22.0 - 8.0) * dt; a[1] += 16.0 * a[3] * dt
				"fagulha": a[0] += sin(_t * 3.0 + a[2]) * 10.0 * dt; a[1] -= 26.0 * a[3] * dt
				"chuva": a[0] -= 60.0 * a[3] * dt; a[1] += 230.0 * a[3] * dt
				"areia": a[0] += float(AMB[palco]["vento"]) * a[3] * dt; a[1] += (sin(_t * 1.7 + a[2]) * 14.0 + 5.0) * dt
				"cristal": a[0] += sin(_t * 0.7 + a[2]) * 5.0 * dt; a[1] -= 9.0 * a[3] * dt
				"neve": a[0] += (sin(_t * 0.8 + a[2]) * 12.0 - 16.0) * dt; a[1] += 20.0 * a[3] * dt
				"polen": a[0] += (sin(_t * 0.5 + a[2]) * 9.0 + 3.0) * dt; a[1] += (sin(_t * 0.7 + a[2] * 1.7) * 6.0 - 2.5 * a[3]) * dt
				"folha": a[0] += (float(AMB[palco]["vento"]) * a[3] + sin(_t * 2.3 + a[2]) * 14.0) * dt; a[1] += (sin(_t * 1.3 + a[2] * 2.0) * 18.0 + 3.0) * dt
				"bolha": a[0] += sin(_t * 2.2 + a[2]) * 9.0 * dt; a[1] -= 19.0 * a[3] * a[3] * dt   # as maiores sobem mais depressa
				"poeira": a[0] += sin(_t * 0.45 + a[2]) * 4.0 * dt; a[1] += (sin(_t * 0.33 + a[2] * 1.7) * 3.0 + 1.2) * a[3] * dt
			a[0] = fposmod(a[0] + 10.0, 500.0) - 10.0
			a[1] = fposmod(a[1] + 10.0, 290.0) - 10.0
		var i := _queda.size() - 1
		while i >= 0:
			var q: Array = _queda[i]
			q[2] += 420.0 * dt; q[1] += q[2] * dt; q[0] -= dc.x; q[3] -= dt
			if q[3] <= 0.0 or q[1] > 262.0: _queda.remove_at(i)
			i -= 1
	else:
		_prox_bando -= dt
		if _prox_bando <= 0.0 and _bandos.size() < 2:
			_prox_bando = _rnd.randf_range(7.0, 14.0)
			var dir := 1.0 if _rnd.randf() < 0.5 else -1.0
			var offs := []
			for k in _rnd.randi_range(3, 7):   # formação em V solta
				offs.append(Vector2(-dir * (k * 7 + _rnd.randf_range(-2, 2)), (k % 2) * 4.0 * float(k) * 0.5 + _rnd.randf_range(-2, 2)))
			_bandos.append({"x": -30.0 if dir > 0 else 510.0, "y": _rnd.randf_range(24, 80), "vx": dir * _rnd.randf_range(26, 42), "offs": offs, "f": _rnd.randf() * 3.0})
		var j := _bandos.size() - 1
		while j >= 0:
			var b: Dictionary = _bandos[j]
			b["x"] += b["vx"] * dt - dc.x * F_LONGE
			if palco == "canion": b["x"] += b["vx"] * dt * 1.6   # no cânion o bando é de naves pequenas: bem mais rápidas
			b["y"] += sin(_t * 0.8 + b["f"]) * 3.0 * dt
			if b["x"] < -80.0 or b["x"] > 560.0: _bandos.remove_at(j)
			j -= 1
		if RELAMPAGO.has(palco):
			_relampago = maxf(0.0, _relampago - dt)
			_prox_relampago -= dt
			if _prox_relampago <= 0.0:
				_relampago = 0.22; _prox_relampago = _rnd.randf_range(7.0, 15.0)
	queue_redraw()

func _draw() -> void:
	var o := _centro() - Vector2(240, 135)
	if modo == "perto":
		var cores: Array = AMB[palco]["cores"]
		var tipo: String = AMB[palco]["tipo"]
		for k in _amb.size():
			var a: Array = _amb[k]
			var p := (o + Vector2(a[0], a[1])).round()
			var cor: Color = cores[k % 3]
			match tipo:
				"chuva":
					draw_line(p, p + Vector2(-1, 4), cor, 1.0)
				"areia":   # grão riscado pelo vento
					draw_rect(Rect2(p, Vector2(2 + int(float(AMB[palco]["vento"]) * a[3] / 70.0), 1)), cor)
				"petala":   # pétala gira: alterna deitada/em pé
					var fr := int(_t * 5.0 + a[2] * 3.0) % 3
					draw_rect(Rect2(p, Vector2(2, 1) if fr == 0 else (Vector2(1, 2) if fr == 1 else Vector2.ONE)), cor)
				"cristal":
					if int(_t * 6.0 + a[2] * 4.0) % 5 == 0: cor = cores[0]
					draw_rect(Rect2(p, Vector2(1, 2)), cor)
				"neve":   # floco: os maiores (mais perto) têm 2 px e cor mais clara
					if a[3] > 1.2: draw_rect(Rect2(p, Vector2(2, 2) if int(_t * 2.0 + a[2]) % 4 != 0 else Vector2(2, 1)), cores[0])
					else: draw_rect(Rect2(p, Vector2.ONE), cor)
				"bolha":   # 1 em 3 é uma bolha de verdade (anel com brilho); o resto são bolhinhas e grãos em suspensão
					if k % 3 == 0 and a[3] > 0.9:
						for d in [Vector2(1, 0), Vector2(0, 1), Vector2(2, 1), Vector2(1, 2)]: draw_rect(Rect2(p + d, Vector2.ONE), cores[1])
						draw_rect(Rect2(p, Vector2.ONE), Color(cores[0], 0.6))
					else: draw_rect(Rect2(p, Vector2.ONE), cor)
				"fagulha":
					if int(_t * 18.0 + a[2] * 5.0) % 4 != 0: draw_rect(Rect2(p, Vector2.ONE), cor)
				"polen":   # pólen luminoso: acende e apaga devagar; os mais perto ganham um halo em cruz
					var ph := fmod(_t * 0.35 * float(a[3]) + a[2], 1.0)
					if ph < 0.55:
						draw_rect(Rect2(p, Vector2.ONE), cores[0] if ph < 0.3 else cor)
						if a[3] > 1.15 and ph < 0.3:
							var h := Color(cores[1], 0.55)
							draw_rect(Rect2(p + Vector2(-1, 0), Vector2.ONE), h); draw_rect(Rect2(p + Vector2(1, 0), Vector2.ONE), h)
							draw_rect(Rect2(p + Vector2(0, -1), Vector2.ONE), h); draw_rect(Rect2(p + Vector2(0, 1), Vector2.ONE), h)
				"folha":   # capim seco e folhinhas rodopiando contra o sol (1 em 3 é só um grão de poeira)
					if k % 3 == 2: draw_rect(Rect2(p, Vector2.ONE), cores[2])
					else:
						var fq := int(_t * 7.0 + a[2] * 3.0) % 4
						draw_rect(Rect2(p, [Vector2(2, 1), Vector2.ONE, Vector2(1, 2), Vector2.ONE][fq]), cor)
				_:
					if int(_t * 3.0 + a[2] * 2.0) % 6 != 0: draw_rect(Rect2(p, Vector2.ONE), cor)
		for q in _queda:
			var p2 := (o + Vector2(q[0], q[1])).round()
			draw_rect(Rect2(p2, Vector2(2, 2)), tom.lightened(0.25))
			draw_rect(Rect2(p2 + Vector2(0, -2), Vector2(1, 2)), Color(tom.lightened(0.4), 0.5))
	else:
		if _relampago > 0.0:
			var al := 0.32 if _relampago > 0.14 else (0.0 if _relampago > 0.08 else 0.2)
			if al > 0.0: draw_rect(Rect2(o, Vector2(480, 270)), Color(RELAMPAGO[palco], al))
		for b in _bandos:
			for k in (b["offs"] as Array).size():
				var p := (o + Vector2(b["x"], b["y"]) + (b["offs"][k] as Vector2)).round()
				_criatura(p, int(_t * 7.0 + float(k) * 1.7) % 4, signf(b["vx"]))

## criatura alada original (corpo de 3 px, cauda bifurcada, asas que batem em 4 quadros)
func _criatura(p: Vector2, q: int, dir: float) -> void:
	if palco == "canion": _nave_pequena(p, q, dir); return
	var c := tom
	if palco == "coracao": c = Color8(170, 110, 230)
	elif AMB[palco].has("bando"): c = AMB[palco]["bando"]   # cor própria dos bandos (ex.: pombas brancas no olimpo)
	draw_rect(Rect2(p + Vector2(-1, 0), Vector2(3, 1)), c)                   # corpo
	draw_rect(Rect2(p + Vector2(2 * dir if dir > 0 else -2, -1), Vector2(1, 1)), c)  # cabeça
	draw_rect(Rect2(p + Vector2(-2 * dir if dir > 0 else 2, 1), Vector2(1, 1)), c)   # cauda
	var dy: int = [-2, -1, 1, 0][q]
	for s in [-1, 1]:   # asa: dois pixels saindo pro lado e pra cima/baixo
		draw_rect(Rect2(p + Vector2(0, dy if dy < 0 else 1), Vector2(1, absi(dy) + 1)), c)
		draw_rect(Rect2(p + Vector2(s, dy), Vector2(1, 1)), c)

## no cânion: caça pequena inventada (casco em seta, asas recuadas, motor âmbar piscando) no lugar das criaturas
func _nave_pequena(p: Vector2, q: int, dir: float) -> void:
	var c := tom.lightened(0.18)
	var d := 1.0 if dir > 0 else -1.0
	draw_rect(Rect2(p + Vector2(-2, 0), Vector2(5, 1)), c)                    # casco
	draw_rect(Rect2(p + Vector2(3 * d if d > 0 else -3, 0), Vector2(1, 1)), tom.lightened(0.5))   # bico pega o sol
	draw_rect(Rect2(p + Vector2(-d, -1), Vector2(1, 1)), c)                   # cabine
	draw_rect(Rect2(p + Vector2(-2 * d, 1), Vector2(1, 1)), c)                # asa
	draw_rect(Rect2(p + Vector2(-3 * d, 2), Vector2(1, 1)), c)
	draw_rect(Rect2(p + Vector2(-3 * d if d > 0 else 3, 0), Vector2(1, 1)), Color8(255, 196, 90) if q % 2 == 0 else Color8(214, 120, 40))
