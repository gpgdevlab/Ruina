extends Node
## Som (autoload): efeitos, música e ambiente. Todo o áudio nasce de tools/gerar_sons.py (síntese, nada copiado).
## Dois volumes, MÚSICA e EFEITOS (o ambiente do palco vai junto dos efeitos), salvos em user://audio.cfg.
## Tudo é carregado uma vez no começo; tocar um efeito só pega um player livre da fila (sem alocar nada na luta).
##   Som.tocar("pouso", -6.0)          Som.golpe(atacante, forte, defendeu)
##   Som.musica("mus_luta")            Som.ambiente("campanario")      Som.abafar_musica(true)

const PASTA := "res://assets/som/"
const ARQ := "user://audio.cfg"
const NOMES := ["golpe_fraco_carne", "golpe_forte_carne", "golpe_fraco_metal", "golpe_forte_metal",
	"golpe_fraco_pedra", "golpe_forte_pedra", "golpe_fraco_cristal", "golpe_forte_cristal",
	"golpe_fraco_magia", "golpe_forte_magia", "defesa", "ar_fraco", "ar_forte", "pulo", "pouso", "queda",
	"especial", "explosao", "nocaute", "round", "lutem", "tempo", "perfeito",
	"menu_mover", "menu_ok", "menu_voltar", "menu_nao",
	"mus_luta", "mus_menu", "amb_santuario", "amb_jardins", "amb_vidraria", "amb_campanario", "amb_coracao",
	"amb_dunas", "amb_salao", "amb_tempestade", "amb_feixe", "amb_cidadela", "chegada_queda", "chegada_impacto",
	"amb_aurora", "amb_olimpo", "amb_canion", "amb_hangar", "chegada_salto", "amb_valmaris"]
## do que é feito o golpe de cada lutador (o som do acerto vem de quem bate)
const MATERIAL := {"YSOLDE": "magia", "MORROWEN": "carne", "CALYX": "carne", "GRAEL": "metal", "VESPERA": "metal",
	"OGRUM": "pedra", "CRYSSE": "cristal", "QUILLON": "cristal", "THALLOW": "pedra", "ODRANE": "magia", "SOLENNAR": "cristal", "VESSRA": "carne", "ISKRA": "magia", "VARKO": "metal", "TISNE": "magia", "ROMA": "metal", "LIMIAR": "metal", "HEXAGOR": "metal", "VAELOR": "pedra", "KESSA": "metal", "NYRA": "metal", "SAEL": "cristal", "CASSIO": "metal", "THOR": "metal"}
const VOZES := 14

static var vol_musica := 0.7
static var vol_efeitos := 0.8
var _sons := {}
var _fila: Array[AudioStreamPlayer] = []
var _prox := 0
var _mus: AudioStreamPlayer
var _amb: AudioStreamPlayer
var _mus_nome := ""
var _amb_nome := ""
var _tween: Tween
var _quadro_ult := {}   # mesmo som duas vezes no mesmo quadro vira um só (golpe duplo, KO duplo)
var bus_mus := 0
var bus_fx := 0

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	bus_mus = _bus("Musica"); bus_fx = _bus("Efeitos")
	_carregar_cfg(); aplicar_volumes()
	for n in NOMES:
		var p: String = PASTA + n + ".wav"
		if not ResourceLoader.exists(p): continue
		var s: AudioStream = load(p)
		if s is AudioStreamWAV and (n.begins_with("mus_") or n.begins_with("amb_")):
			s.loop_mode = AudioStreamWAV.LOOP_FORWARD; s.loop_begin = 0
			s.loop_end = int(round(s.get_length() * s.mix_rate))
		_sons[n] = s
	for i in VOZES:
		var a := AudioStreamPlayer.new(); a.bus = "Efeitos"; add_child(a); _fila.append(a)
	_mus = AudioStreamPlayer.new(); _mus.bus = "Musica"; add_child(_mus)
	_amb = AudioStreamPlayer.new(); _amb.bus = "Efeitos"; add_child(_amb)

func _bus(nome: String) -> int:
	var i := AudioServer.get_bus_index(nome)
	if i >= 0: return i
	AudioServer.add_bus(); i = AudioServer.bus_count - 1
	AudioServer.set_bus_name(i, nome); AudioServer.set_bus_send(i, "Master")
	return i

# ---------------------------------------------------------------- efeitos
func tocar(nome: String, db := 0.0, var_tom := 0.04) -> void:
	var s: AudioStream = _sons.get(nome)
	if s == null: return
	var q := Engine.get_process_frames()
	if _quadro_ult.get(nome, -1) == q: return
	_quadro_ult[nome] = q
	# pega a próxima voz; se todas estão ocupadas, rouba a mais antiga (a fila é circular)
	var a: AudioStreamPlayer = _fila[_prox]; _prox = (_prox + 1) % VOZES
	a.stream = s; a.volume_db = db
	a.pitch_scale = 1.0 + randf_range(-var_tom, var_tom)
	a.play()

func golpe(atacante, forte: bool, defendeu: bool) -> void:
	if defendeu:
		tocar("defesa", -3.0, 0.015); return
	var id: String = atacante.personagem if atacante != null and "personagem" in atacante else ""
	var mat: String = MATERIAL.get(id, "carne")
	# sons com nota (sino do metal, brilho do cristal) variam pouco de tom pra não sair de Ré menor da música;
	# os de baque (carne, pedra, magia) variam mais, pra não cansar
	var vt := 0.015 if mat in ["metal", "cristal"] else 0.05
	tocar("golpe_%s_%s" % ["forte" if forte else "fraco", mat], 0.0 if forte else -2.0, vt)

# ---------------------------------------------------------------- música e ambiente
func musica(nome: String) -> void:
	if nome == _mus_nome and _mus.playing:
		abafar_musica(false); return
	_mus_nome = nome
	var s: AudioStream = _sons.get(nome)
	if s == null: _mus.stop(); return
	_mus.stream = s; _mus.volume_db = -30.0; _mus.play()
	_fade(_mus, 0.0, 0.8)

func parar_musica(tempo := 0.6) -> void:
	_mus_nome = ""
	if _mus.playing: _fade(_mus, -40.0, tempo, true)

## no nocaute e no fim do round a música abaixa sem parar
func abafar_musica(sim: bool) -> void:
	if _mus.playing: _fade(_mus, -12.0 if sim else 0.0, 0.5)

func ambiente(id_palco: String) -> void:
	var nome := "amb_" + id_palco
	if nome == _amb_nome and _amb.playing: return
	_amb_nome = nome
	var s: AudioStream = _sons.get(nome)
	if s == null: _amb.stop(); return
	_amb.stream = s; _amb.volume_db = -10.0; _amb.play()

func parar_ambiente() -> void:
	_amb_nome = ""; _amb.stop()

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
	for a in _fila: a.stop(); a.stream = null
	_mus.stop(); _mus.stream = null; _amb.stop(); _amb.stream = null
	_sons.clear()
