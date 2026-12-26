extends Node
## Som (autoload): efeitos, vozes, música e ambiente. Os arquivos de assets/som nascem em tools/sons (gerar.py):
##   golpes/           batidas, defesa, pulo, pouso por tipo de chão: valem para todos
##   lutadores/<id>/   arma, corte no ar, assinatura, cada momento dos especiais (<tipo do especial>_<fase>) e a voz:
##                     "voz" nos golpes, "dor" ao apanhar, "grito" nos especiais (sem grito, vale a voz), "ko". Sem voz = mudo
##   palcos/  musica/  telas/
## Variações: quem pede "fraco" recebe "fraco_1", "fraco_2"..., sem repetir a anterior. Roupa que é outro bicho (Varko,
## Hexagor) toca "<som>_<roupa>" quando existe. Som que não existe só não toca: nada na luta depende dele.
## Canais: Musica e Efeitos têm volume no menu; Luta (com o eco do palco) e Ambiente passam por Efeitos.

const PASTA := "res://assets/som/"
const ARQ := "user://audio.cfg"
const VOZES := 22
const CENTRO := 6.0   # o player 2D no meio da tela sai 6 dB mais baixo que o comum: compensa
const PES := ["chute", "chute_alto", "rasteira", "chute_ar", "salto_alto"]

## palco: [chão, música, eco (tamanho, abafa, quanto)]. Ossara luta sem música: lá só se ouve o deserto
const PALCOS := {
	"santuario": ["pedra", "ruina", 0.55, 0.5, 0.12], "jardins": ["mato", "ruina", 0.35, 0.7, 0.06], "coracao": ["cristal", "ruina", 0.75, 0.2, 0.2],
	"campanario": ["pedra", "ruina", 0.6, 0.5, 0.14], "vidraria": ["pedra", "ruina", 0.5, 0.35, 0.14], "arquivo": ["pedra", "ruina", 0.85, 0.55, 0.2],
	"dunas": ["areia", "", 0.2, 0.9, 0.04], "marpedra": ["pedra", "", 0.5, 0.75, 0.12], "salao": ["areia", "", 0.85, 0.4, 0.22], "tempestade": ["pedra", "", 0.45, 0.7, 0.08],
	"feixe": ["terra", "karvan", 0.4, 0.6, 0.08], "canion": ["terra", "karvan", 0.6, 0.5, 0.13], "hangar": ["metal", "karvan", 0.8, 0.25, 0.2], "forja": ["pedra", "karvan", 0.75, 0.35, 0.18],
	"aurora": ["mato", "selvara", 0.25, 0.8, 0.05], "bosque": ["mato", "selvara", 0.45, 0.6, 0.1], "planalto": ["mato", "selvara", 0.3, 0.7, 0.06],
	"valmaris": ["fundo", "selvara", 0.7, 0.8, 0.18], "praia": ["areia", "selvara", 0.25, 0.85, 0.05],
	"invertido": ["neve", "nocthera", 0.7, 0.3, 0.18], "cidadela": ["pedra", "nocthera", 0.7, 0.5, 0.18], "lago": ["cristal", "nocthera", 0.8, 0.2, 0.2],
	"orbe": ["pedra", "aureon", 0.75, 0.25, 0.18], "olimpo": ["pedra", "aureon", 0.6, 0.35, 0.14], "feira": ["pedra", "aureon", 0.35, 0.55, 0.08], "astrolabios": ["pedra", "aureon", 0.4, 0.5, 0.12]}
## do que é o corpo de quem apanha (sem nada aqui = gente) e com o que ele se defende (sem nada = a arma)
const CORPO := {"ROMA": "metal", "HEXAGOR": "metal", "COLOSSO": "metal", "GRAEL": "metal", "QUILLON": "metal", "LIMIAR": "metal", "VARKO": "metal", "VAELOR": "metal",
	"OGRUM": "pedra", "ORLO": "pedra", "SERPENTE": "pedra", "MORROWEN": "madeira", "MAE": "madeira", "SOLENNAR": "cristal", "CRYSSE": "cristal", "VIGIA": "madeira"}
const GUARDA := {"MORROWEN": "madeira", "MAE": "madeira", "VIGIA": "madeira", "PEREGRINO": "madeira", "ISKRA": "madeira", "KOBAR": "madeira", "OGRUM": "pedra", "ORLO": "pedra", "SERPENTE": "pedra", "SOLENNAR": "cristal", "CALYX": "cristal", "CRYSSE": "cristal", "SAEL": "cristal", "TISNE": "corpo",
	"CASSIO": "corpo", "NYRA": "corpo", "VESPERA": "corpo", "KESSA": "corpo", "THALLOW": "corpo"}

static var vol_musica := 0.7
static var vol_efeitos := 0.8
var _sons := {}              # caminho -> AudioStream (null = não existe)
var _quantos := {}           # caminho -> quantas variações
var _ultima := {}            # caminho -> variação que tocou por último
var _planos: Array[AudioStreamPlayer] = []    # telas e avisos
var _lados: Array[AudioStreamPlayer2D] = []   # luta: o som sai do lado da tela onde aconteceu
var _pp := 0
var _pl := 0
var _mus: AudioStreamPlayer
var _amb: Array[AudioStreamPlayer] = []       # leito do palco e os acontecimentos por cima
var _mus_nome := ""
var _amb_nome := ""
var _tween: Tween
var _quadro_ult := {}   # mesmo som duas vezes no mesmo quadro vira um só (golpe duplo, KO duplo)
var _calado := {}       # lutador -> até quando (ms) ele não fala de novo
var _ac := RandomNumberGenerator.new()   # sorteio só do som: não mexe no acaso da luta
var _log := "--som-log" in OS.get_cmdline_user_args()
## sem tela (laboratório, torneio) não há quem ouça. E com o jogo acelerado o Godot pode cair: ele apaga a lista de canais
## de cada som 2D dois quadros depois, com a linha de áudio ainda lendo (a 60 quadros por segundo sobram 33 ms)
var _mudo := DisplayServer.get_name() == "headless"
var piso := "pedra"
var bus_mus := 0
var bus_fx := 0
var _bus_luta := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	_ac.randomize()
	bus_mus = _bus("Musica", "Master"); bus_fx = _bus("Efeitos", "Master")
	_bus_luta = _bus("Luta", "Efeitos"); _bus("Ambiente", "Efeitos")
	AudioServer.set_bus_volume_db(_bus_luta, -1.5)   # a luta inteira fica uns 5 dB acima da música
	_efeitos_de_canal(); _carregar_cfg(); aplicar_volumes()
	for i in 6:
		var a := AudioStreamPlayer.new(); a.bus = "Efeitos"; add_child(a); _planos.append(a)
	for i in VOZES:
		var b := AudioStreamPlayer2D.new(); b.bus = "Luta"; b.max_distance = 1e6; b.attenuation = 0.01; b.panning_strength = 0.55
		add_child(b); _lados.append(b)
	_mus = AudioStreamPlayer.new(); _mus.bus = "Musica"; add_child(_mus)
	for i in 2:
		var c := AudioStreamPlayer.new(); c.bus = "Ambiente"; add_child(c); _amb.append(c)

func _bus(nome: String, para: String) -> int:
	var i := AudioServer.get_bus_index(nome)
	if i >= 0: return i
	AudioServer.add_bus(); i = AudioServer.bus_count - 1
	AudioServer.set_bus_name(i, nome); AudioServer.set_bus_send(i, para)
	return i

## Luta: abafador (só debaixo d'água) e eco do palco. Musica: recua uns 5 dB por um instante a cada golpe, senão a guitarra encobre a pancada. Master: nunca estoura.
func _efeitos_de_canal() -> void:
	if AudioServer.get_bus_effect_count(_bus_luta) == 0:
		var f := AudioEffectLowPassFilter.new(); f.cutoff_hz = 2400.0; f.resonance = 0.4
		AudioServer.add_bus_effect(_bus_luta, f); AudioServer.set_bus_effect_enabled(_bus_luta, 0, false)
		var e := AudioEffectReverb.new(); e.predelay_msec = 22.0; e.predelay_feedback = 0.1; e.hipass = 0.25
		AudioServer.add_bus_effect(_bus_luta, e)
	if AudioServer.get_bus_effect_count(bus_mus) == 0:
		var c := AudioEffectCompressor.new(); c.sidechain = "Luta"; c.threshold = -18.0; c.ratio = 1.6; c.attack_us = 2000.0; c.release_ms = 100.0
		AudioServer.add_bus_effect(bus_mus, c)
	if AudioServer.get_bus_effect_count(0) == 0:
		var m := AudioEffectHardLimiter.new(); m.ceiling_db = -0.5; m.release = 0.12
		AudioServer.add_bus_effect(0, m)

# ---------------------------------------------------------------- arquivos
func _pega(nome: String) -> AudioStream:
	if _sons.has(nome): return _sons[nome]
	var s: AudioStream = null
	for fim in [".wav", ".ogg"]:
		if ResourceLoader.exists(PASTA + nome + fim): s = load(PASTA + nome + fim); break
	_sons[nome] = s
	return s

## o próprio som ou uma das variações dele ("fraco" -> "fraco_2")
func _escolhe(nome: String) -> String:
	if not _quantos.has(nome):
		var n := 0
		while _pega("%s_%d" % [nome, n + 1]) != null: n += 1
		_quantos[nome] = n
	var k: int = _quantos[nome]
	if k == 0: return nome if _pega(nome) != null else ""
	var i := _ac.randi_range(1, k)
	if k > 1 and i == int(_ultima.get(nome, 0)): i = i % k + 1
	_ultima[nome] = i
	return "%s_%d" % [nome, i]

## antes da luta: deixa na memória os sons dos dois e solta os de quem saiu (nada é lido do disco no meio do golpe)
func preparar(ids: Array) -> void:
	for n in _sons.keys():
		if String(n).begins_with("lutadores/") and not String(n).get_slice("/", 1) in ids: _sons.erase(n)
	_quantos.clear()
	for p in ["golpes"] + ids.map(func(i): return "lutadores/" + i):
		for f in ResourceLoader.list_directory(PASTA + p): if f.ends_with(".wav"): _pega("%s/%s" % [p, f.get_basename()])

# ---------------------------------------------------------------- efeitos
## db = volume, var_tom = quanto o tom varia, x = onde aconteceu no palco (sem x = no meio, sem eco)
func tocar(nome: String, db := 0.0, var_tom := 0.04, x := NAN) -> bool:
	var qual := _escolhe(nome)
	if _log: print("SOM %8.3f %-44s %s" % [Engine.get_physics_frames() / 60.0, nome, "" if qual != "" else "FALTA"])
	if qual == "" or _mudo: return qual != ""
	var q := Engine.get_process_frames()
	if _quadro_ult.get(nome, -1) == q: return true
	_quadro_ult[nome] = q
	var tom := 1.0 + _ac.randf_range(-var_tom, var_tom)
	if is_nan(x):
		var a := _planos[_pp]; _pp = (_pp + 1) % _planos.size()
		a.stream = _sons[qual]; a.volume_db = db; a.pitch_scale = tom; a.play()
	else:
		var b := _lados[_pl]   # próxima voz livre; se todas estão ocupadas, a mais antiga (a fila é circular)
		for i in VOZES:
			var c := _lados[(_pl + i) % VOZES]
			if not c.playing: b = c; _pl = (_pl + i) % VOZES; break
		_pl = (_pl + 1) % VOZES
		b.stream = _sons[qual]; b.volume_db = db + CENTRO; b.pitch_scale = tom; b.position = Vector2(x, 0.0); b.play()
	return true

func tela(nome: String, db := 0.0) -> void: tocar("telas/" + nome, db, 0.0)

## a assinatura de um lutador nas telas (escolha, VS), do lado dele; espera em segundos
func apresenta(id: String, roupa: String, lado: int, db := 0.0, espera := 0.0) -> void:
	if id == "": return
	if espera > 0.0: await get_tree().create_timer(espera).timeout
	var n := pasta(id) + "/assinatura"
	if roupa != "normal" and _pega(n + "_" + roupa) != null: n += "_" + roupa
	var v := get_viewport()   # o meio da tela, esteja a câmera onde estiver
	tocar(n, db, 0.0, (v.get_canvas_transform().affine_inverse() * (v.get_visible_rect().size / 2.0)).x + (-110.0 if lado == 0 else 110.0))

static func pasta(personagem: String) -> String: return "lutadores/" + personagem.to_lower()

## som do lutador l (na roupa dele, se ela tiver o seu); toca de onde ele está
func esp(l, nome: String, db := 0.0, var_tom := 0.03, x := NAN) -> bool:
	if l == null or not is_instance_valid(l): return false
	var p: String = pasta(l.personagem) + "/"; var onde: float = l.position.x if is_nan(x) else x
	var r: String = Skins.id_de(l.jogador, l.personagem)
	if r != "normal" and _escolhe(p + nome + "_" + r) != "": return tocar(p + nome + "_" + r, db, var_tom, onde)
	return tocar(p + nome, db, var_tom, onde)

## o especial mudou de fase: o lutador (ef.fase) e os objetos dele (fase) tocam "<tipo>_<fase>", se houver
func fase(l, tipo: String, f: String, x := NAN) -> void:
	if f != "" and tipo != "": esp(l, "%s_%s" % [tipo, f], 0.0, 0.02, x)

## acerto: a arma (ou o pé) de quem bateu + o corpo de quem levou; na defesa, a guarda
func golpe(atacante, defensor, dano: float, defendeu: bool, x: float) -> void:
	var id: String = atacante.personagem if atacante != null else ""
	var alvo: String = defensor.personagem if defensor != null else ""
	var contra: bool = defensor != null and defensor.foi_contra
	var forte := dano >= 80.0 or contra
	if defendeu:
		tocar("golpes/defesa_" + GUARDA.get(alvo, "arma"), 0.0 if forte else -2.5, 0.03, x); return
	var especial: bool = defensor != null and defensor.veio_especial
	var feito := false
	if especial: _acertou_em = Engine.get_physics_frames()
	if especial and atacante != null: feito = esp(atacante, String(defensor.som_golpe) + "_acerta", 0.0, 0.03, x)
	if not feito:
		var como := "forte" if forte else "fraco"
		if atacante == null or (not especial and (atacante.golpe_nome in PES or ArmaSolta.de_punho(atacante))): tocar("golpes/chute_" + como, 0.0, 0.05, x)
		else: esp(atacante, como, 0.0, 0.03, x)
	if CORPO.has(alvo): tocar("golpes/corpo_" + CORPO[alvo], -5.0 if forte else -9.0, 0.06, x)
	if contra: tocar("golpes/contra", -2.0, 0.0, x)
	if defensor != null and defensor.vida > 0.0: voz(defensor, "dor", 0.75 if forte else 0.35)

## projétil ou objeto que acabou: se foi no corpo de alguém, o acerto já tocou neste quadro
var _acertou_em := -1
func fim_objeto(dono, tipo: String, x: float) -> void:
	if _acertou_em == Engine.get_physics_frames(): return
	if not esp(dono, tipo + "_acaba", 0.0, 0.05, x): tocar("golpes/explosao", -4.0, 0.05, x)

## corpo caindo: o chão do palco e o peso de quem caiu
func queda(quem) -> void:
	tocar("golpes/queda_" + piso, 0.0, 0.05, quem.position.x)
	if CORPO.has(quem.personagem): tocar("golpes/corpo_" + CORPO[quem.personagem], -7.0, 0.08, quem.position.x)

## voz curta (voz, dor, grito, ko); chance de 0 a 1 e um descanso, para ninguém falar sem parar
func voz(l, tipo: String, chance := 1.0) -> void:
	var agora := Time.get_ticks_msec()
	if tipo != "ko" and (agora < int(_calado.get(l.get_instance_id(), 0)) or _ac.randf() > chance): return
	if tipo == "grito" and not _fala(l, tipo): tipo = "voz"
	if _fala(l, tipo) and esp(l, tipo, 0.0, 0.04): _calado[l.get_instance_id()] = agora + (1500 if tipo == "grito" else 650)

## o lutador tem essa voz? (o Limiar não tem nenhuma)
func _fala(l, tipo: String) -> bool:
	var n := pasta(l.personagem) + "/" + tipo
	return _pega(n + "_1") != null or _pega(n) != null

# ---------------------------------------------------------------- música e ambiente
func musica(nome: String) -> void:
	if nome == "": parar_musica(); return
	if nome == _mus_nome and _mus.playing:
		abafar_musica(false); return
	_mus_nome = nome
	var s := _pega("musica/" + nome)
	if _log: print("MUSICA %s %s" % [nome, "" if s else "FALTA"])
	if s == null: _mus.stop(); return
	if _mudo: return
	if s is AudioStreamOggVorbis: s.loop = not nome.begins_with("fim_")
	_mus.stream = s; _mus.volume_db = -30.0; _mus.play()
	_fade(_mus, 0.0, 0.5)

## a música da luta é a do planeta do palco; o chefe tem a dele
func musica_luta(id_palco: String, chefe := false) -> void:
	musica("chefe" if chefe else String(PALCOS.get(id_palco, ["", "ruina"])[1]))

func parar_musica(tempo := 0.6) -> void:
	_mus_nome = ""
	if _mus.playing: _fade(_mus, -40.0, tempo, true)

## no nocaute e no fim do round a música abaixa sem parar
func abafar_musica(sim: bool) -> void:
	if _mus.playing: _fade(_mus, -12.0 if sim else 0.0, 0.5)

## leito do palco em volta contínua + acontecimentos (outra duração, para a volta não ficar igual) + eco e chão dele
func ambiente(id_palco: String, db := -4.0) -> void:
	var d: Array = PALCOS.get(id_palco, ["pedra", "ruina", 0.5, 0.5, 0.1])
	piso = d[0]
	if d[1] == "" and db < 0.0: db += 6.0   # luta sem música: o palco fala mais alto
	var e: AudioEffectReverb = AudioServer.get_bus_effect(_bus_luta, 1)
	e.room_size = d[2]; e.damping = d[3]; e.wet = d[4]
	AudioServer.set_bus_effect_enabled(_bus_luta, 0, piso == "fundo")
	if _mudo: return
	if id_palco == _amb_nome and _amb[0].playing: _sobe_ambiente(db); return
	_amb_nome = id_palco
	for i in 2:
		var s := _pega("palcos/%s%s" % [id_palco, ["", "_vida"][i]])
		if s is AudioStreamOggVorbis: s.loop = true
		_amb[i].stream = s
		if s: _amb[i].volume_db = -50.0; _amb[i].play()
	_sobe_ambiente(db)

## entra subindo: o som dá a volta sem emenda, então o começo dele não é silêncio
var _tween_amb: Tween
func _sobe_ambiente(db: float) -> void:
	if _tween_amb and _tween_amb.is_valid(): _tween_amb.kill()
	_tween_amb = create_tween().set_parallel(true).set_ignore_time_scale(true)
	for a in _amb: _tween_amb.tween_property(a, "volume_db", db, 0.5).set_ease(Tween.EASE_OUT).set_trans(Tween.TRANS_QUART)

func parar_ambiente() -> void:
	_amb_nome = ""
	for a in _amb: a.stop()

func _fade(p: AudioStreamPlayer, alvo: float, tempo: float, parar := false) -> void:
	if _tween and _tween.is_valid(): _tween.kill()
	_tween = create_tween(); _tween.set_ignore_time_scale(true)
	_tween.tween_property(p, "volume_db", alvo, tempo)
	if parar: _tween.tween_callback(p.stop)

# ---------------------------------------------------------------- volume
func definir_volume(qual: String, v: float) -> void:
	v = clampf(snappedf(v, 0.1), 0.0, 1.0)
	if qual == "musica": vol_musica = v
	else: vol_efeitos = v
	aplicar_volumes(); _salvar_cfg()

func aplicar_volumes() -> void:
	for par in [[bus_mus, vol_musica], [bus_fx, vol_efeitos]]:
		AudioServer.set_bus_mute(par[0], par[1] <= 0.001)
		AudioServer.set_bus_volume_db(par[0], linear_to_db(maxf(par[1], 0.001)))

func _salvar_cfg() -> void:
	var c := ConfigFile.new()
	c.set_value("volume", "musica", vol_musica); c.set_value("volume", "efeitos", vol_efeitos)
	c.save(ARQ)

func _carregar_cfg() -> void:
	var c := ConfigFile.new()
	if c.load(ARQ) != OK: return
	vol_musica = clampf(float(c.get_value("volume", "musica", vol_musica)), 0.0, 1.0)
	vol_efeitos = clampf(float(c.get_value("volume", "efeitos", vol_efeitos)), 0.0, 1.0)

func _exit_tree() -> void:
	for a in _planos: a.stop(); a.stream = null
	for a in _lados: a.stop(); a.stream = null
	for a in _amb: a.stop(); a.stream = null
	_mus.stop(); _mus.stream = null
	_sons.clear()
