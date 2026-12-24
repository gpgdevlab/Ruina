extends RefCounted
class_name ArmaSolta
## Quem arremessa a própria arma (o martelo do Thor, a lança do Kobar) luta de mãos vazias até ela voltar.
## O corpo usa uma segunda folha, desenhada sem a arma (assets/<id>/pixel/sem/, mesmo encaixe da normal; cada roupa tem a sua
## em skins/<roupa>/sem/), e os golpes que eram da arma passam a acertar com o punho, que alcança menos.

const PUNHO := 0.143   # quanto o punho passa do osso da mão (m)
const VOLTA := ["osso", "base", "alem", "raio", "alcance"]

## vazia: true = largou a arma, false = pegou de volta. de_arma: {golpe: osso da mão que bate no lugar da arma}
static func mao_vazia(l: Lutador, vazia: bool, de_arma := {}) -> void:
	if l == null or not is_instance_valid(l) or l.boneco == null: return
	var b: Sprites.Boneco = l.boneco
	if vazia == l.has_meta("com_arma"): return
	if vazia:
		var antes := {}
		for g in de_arma:
			var d: Dictionary = l.golpes[g]; var mao: String = de_arma[g]
			antes[g] = {}
			for k in VOLTA: antes[g][k] = d[k]
			d["osso"] = mao; d["base"] = Lutador.PAI_GOLPE[mao]; d["alem"] = PUNHO; d["raio"] = 0.075
			d["alcance"] = l._alcance_px(b.anim_de(d["anim"]), Sprites.medir_golpe(b.anim_de(d["anim"]), [mao]), d)
		l.set_meta("com_arma", [b.folha, antes])
		b.folha = _folha_sem(b.folha)
	else:
		var m: Array = l.get_meta("com_arma")
		l.remove_meta("com_arma")
		b.folha = m[0]
		for g in m[1]:
			for k in m[1][g]: l.golpes[g][k] = m[1][g][k]
	b._anim = b.folha["anims"].get(b.nome, b.folha["anims"]["idle"])
	b._quadro = -1
	b._mostrar()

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
			if not paginas.has(rp):
				var p := rp.get_base_dir() + "/sem/" + rp.get_file()
				paginas[rp] = load(p) if ResourceLoader.exists(p) else at0.atlas
			var at := AtlasTexture.new()
			at.atlas = paginas[rp]; at.region = at0.region
			var nq: Dictionary = q.duplicate()
			nq["tex"] = at
			qs.append(nq)
		na["quadros"] = qs
		r["anims"][nome] = na
	Sprites._cache[chave] = r
	return r
