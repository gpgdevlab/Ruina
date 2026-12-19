"""(17/12) Aplica o visual novo da Vessra (nômade do deserto, rosto à mostra, locs, macacão com nervuras, xale longo)
sobre vessra_body.py.orig e grava vessra_body.py. uso: python vessra_visual_patch.py"""
D = "C:/home/ruina/work/scripts/"
s = open(D + "vessra_body.py.orig", encoding="utf-8").read()


def rep(a, b):
    global s
    assert s.count(a) == 1, (s.count(a), a[:80])
    s = s.replace(a, b)


rep('OUT = "/home/ruina/work/out/vessra/"',
    'OUT = os.environ.get("VESSRA_OUT", "/home/ruina/work/out/vessra/")   # (17/12) pasta alternativa para testes')
rep('_P = _P + (_hc - _P) * (0.07 * _hw * (1 - 0.6 * _fr))[:, None]',
    '_P = _P + (_hc - _P) * (0.02 * _hw * (1 - 0.6 * _fr))[:, None]   # (17/12) sem capuz: quase sem encolher')
# óculos e respirador saem (do "lens_V" até o loop de pesos do metal que vem DEPOIS dele)
i0 = s.index("lens_V, lens_F = [], []\nfor e in (eL, eR):")
i1 = s.index("for ob, Wm_ in zip(metal_parts, metal_W):", i0)
s = s[:i0] + "# (17/12) visual novo: sem óculos e sem respirador (rosto à mostra)\n" + s[i1:]
rep('''paint(lens, np.tile([[0.55, 0.30, 0.05]], (len(lens.data.vertices), 1)))
paint(lens, np.full((len(lens.data.vertices), 3), 0.6), "emi")
set_weights(lens, np.repeat(onehot("head")[None, :], len(lens.data.vertices), 0))
lens.data.materials.append(mask.data.materials[1])
for p_ in lens.data.polygons: p_.use_smooth = True; p_.material_index = 0
mask = join([mask, lens], "Vessra_Mascara")''', '''# (17/12) a máscara de pano também sai: o objeto só servia de apoio aos óculos
bpy.data.objects.remove(mask, do_unlink=True); mask = None''')
rep('''sombra = join([hood, mantle, tail, tend], "Vessra_Lenco")''',
    '''bpy.data.objects.remove(hood, do_unlink=True)          # (17/12) sem capuz: cabeça e cabelo à mostra
sombra = join([mantle, tail, tend], "Vessra_Lenco")''')
rep('z0c = z_top - 0.03; zend = 0.40', 'z0c = z_top - 0.03; zend = 0.16                  # (17/12) xale: cauda quase até o chão')
rep('        xx = u * (0.075 + 0.05 * t) + 0.03 * math.sin(t * 2.2)', '        xx = u * (0.095 + 0.09 * t) + 0.03 * math.sin(t * 2.2)')
rep('    base = 0.17 + 0.05 * c * c + 0.04 * (c < 0) * c * c', '    base = 0.20 + 0.07 * c * c + 0.04 * (c < 0) * c * c')
rep('''col = col * (1 - 0.40 * quilt[:, None]) * (1 - 0.45 * seam[:, None])''',
    '''# (17/12) macacão com nervuras horizontais no tronco, antebraços e coxas (placas de traje do deserto)
arms_w = g("lowerarm_l", "lowerarm_r") + g("thigh_l", "thigh_r") * 0.6
rib = np.exp(-((np.modf(np.abs(P[:, 2]) / 0.032)[0] - 0.5) / 0.09) ** 2)
ribs = rib * np.clip(torso_w + arms_w, 0, 1) * (P[:, 2] > belt_z + 0.02)
quilt = np.maximum(quilt * 0.4, ribs)
col = col * (1 - 0.40 * quilt[:, None]) * (1 - 0.45 * seam[:, None])''')
rep('''paint(body, col)
_bm = bmesh.new(); _bm.from_mesh(body.data); _bm.faces.ensure_lookup_table()''', '''paint(body, col)
body.data.materials.clear()
body.data.materials.append(bpy.data.materials.new("tmp_tecido")); body.data.materials.append(bpy.data.materials.new("tmp_pele"))
_head_i = {BI["head"], BI["neck_01"]}
for p_ in body.data.polygons: p_.material_index = 1 if DOMB[p_.index] in _head_i else 0
_bm = bmesh.new(); _bm.from_mesh(body.data); _bm.faces.ensure_lookup_table()''')
rep('''# ================================================================ materiais
def make_mat(''', '''# ================================================================ (17/12) CABELO em locs presos no alto de trás da cabeça
_hP = PB_[np.argmax(WB, 1) == BI["head"]]
_hcen = np.array(BH["head"]) + np.array([0, 0.012, 0.075])
_tie = _hcen + np.array([0.0, 0.065, 0.055])                    # nó dos locs: alto, atrás
_rng = np.random.default_rng(11)
_scalp = _hP[(_hP[:, 2] > EC[2] + 0.025 * FS) & ~((_hP[:, 1] < EC[1] + 0.02) & (_hP[:, 2] < EC[2] + 0.07 * FS))]
_roots = _scalp[_rng.choice(len(_scalp), 46, replace=False)]
loc_V, loc_F, loc_W = [], [], []
def _tube(pts, rads, wrows, ns=5):
    b0 = sum(len(v) for v in loc_V); V_ = []
    n = len(pts)
    for i in range(n):
        tg = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; tg = tg / (np.linalg.norm(tg) + 1e-9)
        a_ = np.cross(tg, [0.0, 0.0, 1.0])
        if np.linalg.norm(a_) < 1e-3: a_ = np.cross(tg, [1.0, 0, 0])
        a_ = a_ / np.linalg.norm(a_); b_ = np.cross(tg, a_)
        for k in range(ns):
            ph = 2 * np.pi * k / ns
            V_.append(pts[i] + (a_ * np.cos(ph) + b_ * np.sin(ph)) * rads[i])
    F_ = [(b0 + i * ns + k, b0 + i * ns + (k + 1) % ns, b0 + (i + 1) * ns + (k + 1) % ns, b0 + (i + 1) * ns + k)
          for i in range(n - 1) for k in range(ns)]
    loc_V.append(np.array(V_)); loc_F.extend(F_)
    loc_W.append(np.repeat(np.array(wrows), ns, 0))
def _wrow(z):
    w = np.zeros(len(BONES), np.float32)
    t = float(smoothstep(neck_z + 0.03, neck_z - 0.08, z))
    w[BI["head"]] = 1 - t; w[BI["neck_01"]] = t * 0.5; w[BI["spine_03"]] = t * 0.5
    return w
for k_, r0 in enumerate(_roots):
    d0 = r0 - _hcen; d0 = d0 / np.linalg.norm(d0)
    p0 = r0 + d0 * 0.006
    end = _tie + np.array([_rng.uniform(-0.07, 0.07), _rng.uniform(0.02, 0.06), -_rng.uniform(0.16, 0.26)])
    pts = []
    rr0 = np.linalg.norm(r0 - _hcen) + 0.008
    for i in range(10):                                      # raiz -> nó (rente ao couro cabeludo)
        t = i / 9; q = p0 + (_tie - p0) * t
        dq = q - _hcen; q = _hcen + dq / np.linalg.norm(dq) * max(np.linalg.norm(dq), rr0)
        pts.append(q)
    for i in range(1, 9):                                    # nó -> pontas, caindo até o pescoço/ombro
        t = i / 8
        pts.append(_tie + (end - _tie) * t + np.array([0, 0.025 * np.sin(np.pi * t), 0]))
    pts = np.array(pts)
    rads = np.concatenate([np.full(10, 0.0055), np.linspace(0.0075, 0.005, 8)])
    _tube(pts, rads, [_wrow(p[2]) for p in pts])
cabelo = mesh_from("Vessra_Cabelo", np.concatenate(loc_V, 0), loc_F)
set_weights(cabelo, np.concatenate(loc_W, 0))
paint(cabelo, np.tile([[0.05, 0.035, 0.03]], (len(cabelo.data.vertices), 1)))


# ================================================================ materiais
def make_mat(''')
rep('''M_cobre = make_mat("vessra_cobre", 0.35, metal_=1.0)
for ob, mats in ((body, [M_tecido]), (tiras, [M_couro]), (sombra, [M_lenco]), (metal, [M_cobre])):
    ob.data.materials.clear()
    for mm in mats: ob.data.materials.append(mm)
    for p in ob.data.polygons: p.material_index = 0
idx = [p.material_index for p in mask.data.polygons]
mask.data.materials.clear(); mask.data.materials.append(M_veu); mask.data.materials.append(M_ambar)
for p, i in zip(mask.data.polygons, idx): p.material_index = i''', '''M_cobre = make_mat("vessra_cobre", 0.35, metal_=1.0)
M_pele = make_mat("vessra_pele", 0.6, spec=0.3)
M_cabelo = make_mat("vessra_cabelo", 0.5, spec=0.3)
_bidx = [p.material_index for p in body.data.polygons]
for ob, mats in ((body, [M_tecido, M_pele]), (tiras, [M_couro]), (sombra, [M_lenco]), (metal, [M_cobre]), (cabelo, [M_cabelo])):
    ob.data.materials.clear()
    for mm in mats: ob.data.materials.append(mm)
    for p in ob.data.polygons: p.material_index = 0
for p, i in zip(body.data.polygons, _bidx): p.material_index = i''')
rep('''for ob in (body, tiras, sombra, mask, metal):''', '''for ob in (body, tiras, sombra, metal, cabelo):''')
open(D + "vessra_body.py", "w", encoding="utf-8").write(s)
print("ok")
