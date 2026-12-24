extends RefCounted
class_name ArmaSolta
## Quem arremessa a própria arma (o martelo do Thor, a lança do Kobar) luta de mãos vazias até ela voltar.
## O corpo usa uma segunda folha, desenhada sem a arma (sem/ ao lado de cada folha, mesmo encaixe dela; cada roupa tem a sua).
## Dois jeitos de bater sem ela:
##   de_arma                os mesmos golpes, só que quem acerta é a mão, que alcança menos (Thor, que chama o martelo num instante)
##   "golpes_sem" no dados  ele tem guarda e golpes só de punho (Kobar): as ações de sem/<folha>_punho.json entram no lugar das outras
##                          e a tabela inteira de golpes é medida de novo nelas

const PUNHO := 0.143   # quanto o punho passa do osso da mão (m)

## largou a arma e está lutando só com os punhos (muda o som do golpe)
static func de_punho(l: Lutador) -> bool: return l.has_meta("com_arma") and l.dados.has("golpes_sem")

## vazia: true = largou a arma, false = pegou de volta. de_arma: {golpe: osso da mão que bate no lugar da arma}
static func mao_vazia(l: Lutador, vazia: bool, de_arma := {}) -> void:
	if l == null or not is_instance_valid(l) or l.boneco == null: return
	var b: Sprites.Boneco = l.boneco
	if vazia == l.has_meta("com_arma"): return
	if vazia:
		l.set_meta("com_arma", [b.folha, l.golpes])
		b.folha = _folha_sem(b.folha)
		if l.dados.has("golpes_sem"):
			var passa := l._alcance_de(l.personagem).duplicate(); passa["rasteira"] = passa.get("chute", 0.1)
			for g in ["jab", "direto", "soco_baixo", "soco_ar", "gancho"]: passa[g] = PUNHO
			l.golpes = l._montar_golpes(l.dados["golpes_sem"], passa)
		else:
			l.golpes = l.golpes.duplicate()
			for g in de_arma:
				var d: Dictionary = l.golpes[g].duplicate(); var mao: String = de_arma[g]; l.golpes[g] = d
				d["osso"] = mao; d["base"] = Lutador.PAI_GOLPE[mao]; d["alem"] = PUNHO; d["raio"] = 0.075
				d["alcance"] = l._alcance_px(b.anim_de(d["anim"]), Sprites.medir_golpe(b.anim_de(d["anim"]), [mao]), d)
	else:
		var m: Array = l.get_meta("com_arma")
		l.remove_meta("com_arma")
		b.folha = m[0]; l.golpes = m[1]
	b._anim = b.folha["anims"].get(b.nome, b.folha["anims"]["idle"])
	b._quadro = -1
	b._mostrar()

## monta a folha de mãos vazias antes da luta, para não travar no primeiro arremesso
static func preparar(b: Sprites.Boneco) -> void:
	var p: String = b.folha["anims"]["idle"]["quadros"][0]["tex"].atlas.resource_path
	if ResourceLoader.exists(_sem(p)): _folha_sem(b.folha)

static func _sem(p: String) -> String: return p.get_base_dir() + "/sem/" + p.get_file()

static func _folha_sem(base: Dictionary) -> Dictionary:
	var primeira: AtlasTexture = base["anims"]["idle"]["quadros"][0]["tex"]
	var chave := primeira.atlas.resource_path + "#sem_arma"
	if Sprites._cache.has(chave): return Sprites._cache[chave]
	var r := {"ppm": base["ppm"], "fps": base["fps"], "anims": {}}
	var paginas := {}
	for nome in base["anims"]:
		var na: Dictionary = base["anims"][nome].duplicate()
		var qs := []
		for q in na["quadros"]:
			var at0: AtlasTexture = q["tex"]
			var rp := at0.atlas.resource_path
			if not paginas.has(rp): paginas[rp] = load(_sem(rp)) if ResourceLoader.exists(_sem(rp)) else at0.atlas
			var at := AtlasTexture.new()
			at.atlas = paginas[rp]; at.region = at0.region
			var nq: Dictionary = q.duplicate()
			nq["tex"] = at
			qs.append(nq)
		na["quadros"] = qs
		r["anims"][nome] = na
	var fp := _sem(primeira.atlas.resource_path); fp = fp.substr(0, fp.rfind("_")) + "_punho.json"      # guarda e golpes só de punho
	if ResourceLoader.exists(fp): r["anims"].merge(Sprites.carregar(fp)["anims"], true)
	Sprites._cache[chave] = r
	return r
