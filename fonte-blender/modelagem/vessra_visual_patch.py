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
    '_P = _P + (_hc - _P) * (0.035 * _hw * (1 - 0.6 * _fr))[:, None]   # (17/12) sem capuz: quase sem encolher')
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
# v2: o capuz vira TURBANTE justo, rosto aberto
rep('hood_sel = headish & ~(front & (ellp < 0.86))', 'hood_sel = headish & ~(front & (ellp < 1.0))   # (17/12) turbante: rosto inteiro aberto')
rep('off = 0.026 + 0.012 * top + 0.010 * back', 'off = 0.011 + 0.010 * top + 0.007 * back')
rep('rim = np.exp(-((ellh - 0.88) / 0.10) ** 2) * fr', 'rim = np.exp(-((ellh - 1.0) / 0.10) ** 2) * fr')
rep('newP[:, 1] -= 0.020 * rim', 'newP[:, 1] -= 0.005 * rim')
rep('''newP += w[:, None] * np.array([0.0, 0.025, -0.03]) + w2[:, None] * np.array([0.0, 0.015, -0.03])
newP[:, 0] = newP[:, 0] - (newP[:, 0] - hc[0]) * (0.3 * w + 0.4 * w2)''', '''# (17/12) turbante: sem bico; voltas de pano diagonais (degraus) em vez de dobras radiais
_wv = (d[:, 2] + 0.45 * np.abs(d[:, 0]) - 0.25 * d[:, 1]) / 0.024
_st = _wv - np.floor(_wv)
newP += Nh * (0.004 * _st)[:, None]
hood_wrap_edge = np.exp(-(_st / 0.14) ** 2)''')
rep('''hood_W = weights(hood); set_weights(hood, hood_W)''', '''hood_W = weights(hood); set_weights(hood, hood_W)
# (17/12) turbante: cor das voltas (borda de cada volta mais escura) e ponto do nó dos locs no alto-trás
_Ph = coords(hood); _dh = _Ph - hc
_wv = (_dh[:, 2] + 0.45 * np.abs(_dh[:, 0]) - 0.25 * _dh[:, 1]) / 0.024; _st = _wv - np.floor(_wv)
_v1 = fbm(_Ph, 30.0, 3, 33)
paint(hood, np.array([0.30, 0.26, 0.20]) * (0.85 + 0.3 * _v1[:, None]) * (1 - 0.45 * np.exp(-(_st / 0.14) ** 2))[:, None])
_dirk = np.array([0.0, 0.55, 0.84]); _dirk /= np.linalg.norm(_dirk)
LOC_TIE = _Ph[np.argmax(_dh @ _dirk)] + _dirk * 0.006
LOC_HC = hc.copy(); LOC_HOODP = _Ph.copy()''')
rep('z0c = z_top - 0.03; zend = 0.40', 'z0c = z_top - 0.03; zend = 0.16                  # (17/12) xale: cauda quase até o chão')
rep('        xx = u * (0.075 + 0.05 * t) + 0.03 * math.sin(t * 2.2)', '        xx = u * (0.095 + 0.09 * t) + 0.03 * math.sin(t * 2.2)')
rep('    base = 0.17 + 0.05 * c * c + 0.04 * (c < 0) * c * c', '    base = 0.12 + 0.05 * c * c + 0.05 * (c < 0) * c * c')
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
_hcen = np.array(LOC_HC); _tie = np.array(LOC_TIE)            # v2: locs saem do nó no alto-trás do turbante
_R = np.linalg.norm(_tie - _hcen) + 0.004
_rng = np.random.default_rng(11)
def _out(q, R):
    dq = q - _hcen; n_ = np.linalg.norm(dq)
    return _hcen + dq / n_ * max(n_, R) if q[2] > _hcen[2] - 0.10 else q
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
for k_ in range(40):                                         # rabo de locs: sobe do nó e cai pelas costas
    a_ = _rng.uniform(0, 2 * np.pi); rr_ = 0.016 * np.sqrt(_rng.uniform())
    p0 = _tie + np.array([np.cos(a_) * rr_, np.sin(a_) * rr_ * 0.5, 0.004])
    up = p0 + np.array([np.cos(a_) * 0.02, 0.025 + 0.01 * np.sin(a_), 0.018])
    end = p0 + np.array([np.cos(a_) * _rng.uniform(0.03, 0.09), _rng.uniform(0.03, 0.07), -_rng.uniform(0.22, 0.34)])
    pts = []
    for i in range(16):
        t = i / 15
        q = (1 - t) ** 2 * p0 + 2 * (1 - t) * t * up + t * t * end
        pts.append(_out(q, _R * (1.0 - 0.1 * t)))
    pts = np.array(pts)
    _tube(pts, np.linspace(0.0068, 0.0048, 16), [_wrow(p[2]) for p in pts])
for sx in (1, -1):                                          # mechas soltas na frente das orelhas, emoldurando o rosto
    for k_ in range(3):
        tgt = _hcen + np.array([sx * (0.070 + 0.006 * k_), -0.035 + 0.012 * k_, 0.005 - 0.01 * k_])
        p0 = LOC_HOODP[np.argmin(np.linalg.norm(LOC_HOODP - tgt, axis=1))]
        end = p0 + np.array([sx * 0.012, -0.010 + 0.01 * k_, -0.13 - 0.03 * k_])
        pts = np.array([_out(p0 + (end - p0) * (i / 9) + np.array([sx * 0.012 * np.sin(np.pi * i / 9), 0, 0]), 0.0) for i in range(10)])
        _tube(pts, np.linspace(0.0060, 0.0045, 10), [_wrow(p[2]) for p in pts])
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
# v2: tiras de couro viram PLACAS do traje (mesma família de cor, nervuradas)
i0 = s.index("# bandoleira: ombro esquerdo"); i1 = s.index("for s in \"lr\":", i0)
s = s[:i0] + "# (17/12) sem bandoleira (A/Bp ficam para a fivela do peito); peitoral nervurado\nA = np.array(BT[\"clavicle_l\"]) + np.array([-0.03, 0, 0.04]); Bp = np.array(BH[\"thigh_r\"]) + np.array([-0.06, 0, 0.02])\nbands.append(band_plane((0, 0, chest_z - 0.02), (0, 0.10, 1), 0.075, list(TORSO), 0.010, \"peitoral\", extra=(CB[:, 2] > belt_z + 0.05)))\n" + s[i1:]
rep("""    bands.append(band_bone("thigh_" + s, 0.30, 0.013, (0, -0.25, 0), 0.006, "th1"))
    bands.append(band_bone("thigh_" + s, 0.58, 0.011, (0, 0.20, 0), 0.006, "th2"))
    bands.append(band_bone("upperarm_" + s, 0.30, 0.009, (0, 0.3, 0), 0.005, "ua2"))
    bands.append(band_bone("upperarm_" + s, 0.58, 0.011, (0, 0, 0), 0.005, "ua"))
    for k, t0 in enumerate((0.52, 0.60, 0.68, 0.76, 0.84)):
        bands.append(band_bone("calf_" + s, t0, 0.006, (0, 0.35 * (1 if k % 2 else -1), 0), 0.0135, "shin"))""",
"""    # (17/12) placas: coxal, ombreira, joelheira e caneleira
    bands.append(band_bone("thigh_" + s, 0.42, 0.080, (0, 0, 0), 0.009, "coxal"))
    bands.append(band_bone("upperarm_" + s, 0.16, 0.055, (0, 0, 0), 0.011, "ombreira", allow_doms=["clavicle_" + s]))
    bands.append(band_bone("calf_" + s, 0.05, 0.040, (0, 0, 0), 0.014, "joelho", allow_doms=["thigh_" + s]))
    bands.append(band_bone("calf_" + s, 0.55, 0.095, (0, 0, 0), 0.012, "caneleira"))""")
rep("""col = np.array([0.20, 0.095, 0.035]) * (0.75 + 0.5 * v1[:, None]) * (0.9 + 0.2 * v2[:, None])
paint(tiras, col)""", """# (17/12) placas cor de areia mais escura, com nervuras horizontais
_rib = np.exp(-((np.modf(np.abs(Pt_[:, 2]) / 0.020)[0] - 0.5) / 0.13) ** 2)
col = np.array([0.30, 0.25, 0.18]) * (0.8 + 0.4 * v1[:, None]) * (0.92 + 0.16 * v2[:, None]) * (1 - 0.40 * _rib)[:, None]
paint(tiras, col)""")
open(D + "vessra_body.py", "w", encoding="utf-8").write(s)
print("ok")
