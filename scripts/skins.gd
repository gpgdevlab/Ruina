extends RefCounted
class_name Skins
## Roupas alternativas (skins) dos lutadores.
## Cada skin é só outra PÁGINA de atlas com o MESMO layout da folha normal:
##   res://assets/<id>/pixel/skins/<skin>/<id>_N.png   (rects, origens, ossos e eventos vêm do <id>.json normal)
## Por isso a skin não muda nada da luta (alcances, caixas, tempos) e só a página escolhida vai para a memória.
## Exceção: folhas próprias da skin, com os ossos e eventos copiados da normal (o golpe continua igual):
##   skins/<skin>/<id>_bicho.json   troca só as ações que tiver (VARKO vira outro animal em cada skin; HEXAGOR troca o robô inteiro; KOBAR, a roupa, o cabelo e a lança; ILVAR, a roupa, a máscara e o arco; CAMBARA, o elmo, a roupa e as pétalas; CRYSSE no degelo e antes do gelo, a roupa, o rosto e a glaive; NYRA e SAEL, a primeira roupa delas)
##   skins/<skin>/<nome>.json       no lugar de extra/<nome>.json, para quem pedir por extra()
## Índice 0 = roupa normal. A escolha é feita na tela de seleção (P1: K; P2: Num 2) e fica em Skins.p1 / Skins.p2.
## Teste pela linha de comando: -- --skins=1,2  (P1, P2; índice ou id da skin, ex. --skins=futurista,vitral)

const LISTA := {
	"YSOLDE": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["vitral", "VITRAL DO SANTUÁRIO"]],
	"MORROWEN": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["lua_fria", "BOSQUE DA LUA FRIA"]],
	"CALYX": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["elixir_rubro", "ELIXIR RUBRO"]],
	"GRAEL": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["trovao", "DOBRE DE TROVÃO"]],
	"VESPERA": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["aurora", "ASAS DA AURORA"]],
	"OGRUM": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["forja_apagada", "FORJA APAGADA"], ["marmore", "MÁRMORE E OURO"]],
	"CRYSSE": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["degelo", "DEGELO"], ["antes", "ANTES DO GELO"]],
	"QUILLON": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["ebano", "ÉBANO E MADREPÉROLA"]],
	"THALLOW": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["tesouro", "TESOURO ROUBADO"]],
	"ODRANE": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["fossa", "LUZ DA FOSSA"]],
	"VESSRA": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["noite_dunas", "NOITE NAS DUNAS"]],
	"ISKRA": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["veu_cinzas", "VÉU DE CINZAS"]],
	"VARKO": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "FERRO-VELHO"]],
	"TISNE": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "LUA NEGRA"]],
	"ROMA": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "LEGIÃO BRANCA"]],
	"LIMIAR": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "PORTA DE JADE"]],
	"VAELOR": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "ENXOFRE"]],
	"KESSA": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "AMBAR E MUSGO"]],
	"NYRA": [["normal", "NORMAL"], ["mensageira", "MENSAGEIRA"], ["futurista", "FUTURISTA"], ["propria", "TEMPESTADE"]],
	"SAEL": [["normal", "NORMAL"], ["sentinela", "SENTINELA"], ["futurista", "FUTURISTA"], ["propria", "CREPUSCULO"]],
	"CASSIO": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "CASO NOTURNO"]],
	"THOR": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["propria", "INVERNO LONGO"]],
	"KOBAR": [["normal", "NORMAL"], ["futurista", "FUTURISTA"], ["pescador", "ARPOADOR"], ["manto", "MANTO DO REINO"], ["gelo", "TRAVESSIA NO GELO"]],
	"ILVAR": [["normal", "NORMAL"], ["verao", "CAÇADOR DE VERÃO"], ["amanha", "O DE AMANHÃ"]],
	"ZAHRAK": [["normal", "NORMAL"], ["cheia", "GUARDIÃO DA CHEIA"], ["seco", "POÇO SECO"]],
	"ASTER": [["normal", "NORMAL"], ["papel", "RUA DE PAPEL"], ["ceu", "CARTA DO CÉU"]],
	"TILDE": [["normal", "NORMAL"], ["neon", "LETREIRO ACESO"], ["jovem", "PRIMEIRA PLACA"]],
	"CAMBARA": [["normal", "NORMAL"], ["noite", "FLOR DA NOITE"], ["chapa", "FLOR DE CHAPA"]],
	"HEXAGOR": [["normal", "NORMAL"], ["furtivo", "MODO FURTIVO"], ["fossil", "FÓSSIL"], ["enxame", "ENXAME"], ["mare", "MARÉ"], ["hidra", "HIDRA"]],
}

## escolha de cada jogador (índice em opcoes(personagem))
static var p1 := 0
static var p2 := 0

## skins que existem de fato para o personagem (as que ainda não têm página ficam de fora)
static func opcoes(personagem: String) -> Array:
	var r := []
	var lista: Array = LISTA.get(personagem, [["normal", "NORMAL"]])
	var folha: String = Personagens.dados(personagem).get("sprites", "")
	for s in lista:
		if s[0] == "normal" or _existe(_pagina(folha, s[0])) or _existe(_bicho(folha, s[0])): r.append(s)
	return r

static func quantas(personagem: String) -> int:
	return opcoes(personagem).size()

static func nome(personagem: String, i: int) -> String:
	var o := opcoes(personagem)
	return o[posmod(i, o.size())][1]

## índice escolhido pelo jogador (1 ou 2); --skins=a,b na linha de comando tem prioridade
static func de(jogador: int, personagem: String) -> int:
	for a in OS.get_cmdline_user_args():
		if a.begins_with("--skins="):
			var l := a.split("=")[1].split(",")
			var v := l[mini(jogador - 1, l.size() - 1)]
			if v.is_valid_int(): return clampi(int(v), 0, quantas(personagem) - 1)
			var o := opcoes(personagem)
			for i in o.size():
				if o[i][0] == v: return i
			return 0
	return clampi(p1 if jogador == 1 else p2, 0, quantas(personagem) - 1)

## id da roupa do jogador ("normal", "futurista"...)
static func id_de(jogador: int, personagem: String) -> String:
	return opcoes(personagem)[de(jogador, personagem)][0]

## textos que mudam com a roupa: "skins" nos dados do personagem ({id da roupa: {"titulo", "cor", "especiais": {tipo: nome}}})
static func _textos(personagem: String, sid: String) -> Dictionary:
	return Personagens.dados(personagem).get("skins", {}).get(sid, {})

static func titulo(personagem: String, sid: String) -> String:
	return String(_textos(personagem, sid).get("titulo", Personagens.dados(personagem).get("titulo", "")))

## nome do especial para mostrar na tela (a contagem de golpes continua pelo nome normal)
static func nome_especial(personagem: String, sid: String, esp: Dictionary) -> String:
	return String(_textos(personagem, sid).get("especiais", {}).get(esp.get("tipo", ""), esp.get("nome", "especial")))

## cor da energia (rastro do golpe, faísca, carga, luz do projétil): a da roupa, se ela tiver uma
static func cor(l: Lutador, padrao := Color.WHITE) -> Color:
	return _textos(l.personagem, id_de(l.jogador, l.personagem)).get("cor", l.dados.get("cor", padrao))

## uma skin ao acaso (CPU/arcade): metade das vezes a normal
static func sortear(personagem: String) -> int:
	var n := quantas(personagem)
	return 0 if n <= 1 or randf() < 0.5 else randi_range(1, n - 1)

## Veste um boneco já criado com a roupa do jogador (chamar logo depois de Sprites.Boneco.new, antes de tocar).
## fo = Personagens.folha(personagem); a folha substituta (personagem sem sprites) fica sem skin.
static func vestir(boneco: Sprites.Boneco, personagem: String, jogador: int, fo: Dictionary) -> void:
	if fo.get("substituto", false): return
	var i := de(jogador, personagem)
	if i <= 0: return
	boneco.folha = Sprites.carregar(caminho(fo["caminho"], personagem, i))
	# o Boneco pode guardar a anim() atual (otimização de outro patch): renova e redesenha com a folha nova
	if "_anim" in boneco:
		boneco.set("_anim", boneco.folha["anims"].get(boneco.nome, boneco.folha["anims"].get("idle", {})))
	boneco._quadro = -1
	boneco._mostrar()

## Caminho de folha para Sprites.Boneco.new() / Sprites.carregar(). Com skin, monta uma cópia da folha normal
## com as AtlasTextures das páginas <id>_N.png trocadas pelas da skin e guarda no cache do Sprites com a chave
## "<json>#<skin>". Animações que outros scripts anexarem depois à folha normal (com atlas próprios) entram na
## cópia na próxima chamada, com as texturas delas intactas.
static func caminho(caminho_json: String, personagem: String, i: int) -> String:
	if i <= 0: return caminho_json
	var o := opcoes(personagem)
	if i >= o.size(): return caminho_json
	var sid: String = o[i][0]
	var chave := caminho_json + "#" + sid
	var base := Sprites.carregar(caminho_json)
	var r: Dictionary = Sprites._cache.get(chave, {"ppm": base["ppm"], "fps": base["fps"], "anims": {}})
	var id := caminho_json.get_file().get_basename()
	var pasta := caminho_json.get_base_dir()
	var bicho := _bicho(caminho_json, sid)
	if _existe(bicho): r["anims"].merge(Sprites.carregar(bicho)["anims"])
	for nome_a in base["anims"]:
		if r["anims"].has(nome_a): continue
		var a: Dictionary = base["anims"][nome_a]
		var na := a.duplicate()
		var qs := []
		for q in a["quadros"]:
			var at0: AtlasTexture = q["tex"]
			var nova: Texture2D = _trocar(at0.atlas, pasta, id, sid)
			var nq: Dictionary = q.duplicate()
			if nova != at0.atlas:
				var at := AtlasTexture.new()
				at.atlas = nova; at.region = at0.region
				nq["tex"] = at
			qs.append(nq)
		na["quadros"] = qs
		r["anims"][nome_a] = na
	Sprites._cache[chave] = r
	return chave

## folha avulsa (projétil, invocação) na versão da roupa do jogador; sem versão própria, a normal
static func extra(caminho_json: String, personagem: String, jogador: int) -> String:
	var p := "%s/skins/%s/%s" % [caminho_json.get_base_dir().get_base_dir(), id_de(jogador, personagem), caminho_json.get_file()]
	return p if _existe(p) else caminho_json

static var _paginas := {}

## página da skin que substitui uma página da folha normal (<pasta>/<id>_N.png); outras texturas ficam iguais
static func _trocar(tex: Texture2D, pasta: String, id: String, sid: String) -> Texture2D:
	var rp := tex.resource_path
	# folha extra do passinho, do gancho e da rolada (extra/<id>_<ação>_N.png): a skin tem a sua em skins/<sid>/ (tools/skin_passinho.py)
	if rp.get_base_dir() == pasta + "/extra" and (rp.get_file().begins_with(id + "_passinho_") or rp.get_file().begins_with(id + "_gancho_") or rp.get_file().begins_with(id + "_rola_")):
		var pe := "%s/skins/%s/%s" % [pasta, sid, rp.get_file()]
		if not _paginas.has(pe): _paginas[pe] = load(pe) if _existe(pe) else null
		return _paginas[pe] if _paginas[pe] != null else tex
	if rp.get_base_dir() != pasta: return tex
	var f := rp.get_file().get_basename()
	if not f.begins_with(id + "_") or not f.substr(id.length() + 1).is_valid_int(): return tex
	var p := _pagina(pasta + "/" + id + ".json", sid, int(f.substr(id.length() + 1)))
	if not _paginas.has(p): _paginas[p] = load(p) if _existe(p) else null
	return _paginas[p] if _paginas[p] != null else tex

static func _pagina(caminho_json: String, sid: String, n := 0) -> String:
	var id := caminho_json.get_file().get_basename()
	return "%s/skins/%s/%s_%d.png" % [caminho_json.get_base_dir(), sid, id, n]

static func _bicho(caminho_json: String, sid: String) -> String:
	return "%s/skins/%s/%s_bicho.json" % [caminho_json.get_base_dir(), sid, caminho_json.get_file().get_basename()]

static func _existe(p: String) -> bool:
	return p != "" and ResourceLoader.exists(p)
