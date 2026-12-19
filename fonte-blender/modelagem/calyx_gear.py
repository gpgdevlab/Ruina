"""Calyx, a Alquimista de Vidro: roupa e adereços modelados a partir da malha do corpo.
Lê out/calyx/body.blend, salva out/calyx/geo.blend (corpo + peças pesadas no rig, materiais procedurais).

Peças: capuz (com capa curta nos ombros), balaclava, respirador rebitado com dois filtros, óculos redondos de latão
com lentes âmbar acesas e tira, casaco de couro encerado (tronco + manga esquerda + saia até o joelho, aberta na
frente e em 3 abas atrás), corpete/cinto largo com fivelas, bandoleira diagonal com 6 frascos âmbar, luva esquerda,
BRAÇO DIREITO DE VIDRO facetado com veias âmbar e anéis de latão, botas altas com tiras e fivelas, frasco na mão
(osso extra "frasco", escala 0 quando escondido) e clarão da vitória (osso "brilho").
Ossos extras: frasco, brilho (filhos de hand_r), aba_c, aba_l, aba_r (filhos de pelvis, abas de trás do casaco).
"""
import sys, bpy, bmesh, math, json, heapq, random
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
import mh_loader as L
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
random.seed(7)
OUT = "/home/ruina/work/out/calyx/"
bpy.ops.wm.open_mainfile(filepath=OUT + "body.blend")
body = bpy.data.objects["Body"]; arm = bpy.data.objects["calyx"]
me = body.data
EY = json.load(open(OUT + "eyes.json"))
EYE_L, EYE_R = Vector(EY["eye_l"]), Vector(EY["eye_r"]); EYE = (EYE_L + EYE_R) / 2
B = {n: (b.head_local.copy(), b.tail_local.copy()) for n, b in arm.data.bones.items()}

# ------------------------------------------------------------------ dados do corpo
NV = len(me.vertices)
P = [v.co.copy() for v in me.vertices]
used = [False] * NV
for p in me.polygons:
    for i in p.vertices: used[i] = True
bmb = bmesh.new(); bmb.from_mesh(me)
bmesh.ops.delete(bmb, geom=[v for v in bmb.verts if not v.link_faces], context="VERTS")
bmb.normal_update(); TREE = BVHTree.FromBMesh(bmb); bmb.free()
bmn = bmesh.new(); bmn.from_mesh(me); bmn.normal_update(); bmn.verts.ensure_lookup_table()
N = [v.normal.copy() for v in bmn.verts]; bmn.free()
gidx = {vg.index: vg.name for vg in body.vertex_groups}
W = [dict() for _ in range(NV)]
for v in me.vertices:
    for g in v.groups:
        if g.weight > 0.001: W[v.index][gidx[g.group]] = g.weight
KD = KDTree(NV)
for i in range(NV):
    if used[i]: KD.insert(P[i], i)
KD.balance()


def dom_bone(vids):
    acc = {}
    for i in vids:
        for b, w in W[i].items(): acc[b] = acc.get(b, 0) + w
    return max(acc, key=acc.get) if acc else None


uvl = me.uv_layers.active.data
FACES = [dict(i=p.index, v=list(p.vertices), c=p.center.copy(), n=p.normal.copy(), dom=dom_bone(list(p.vertices)),
              uv=[uvl[li].uv.copy() for li in p.loop_indices]) for p in me.polygons]


def bone_frame(bname, front=Vector((0, -1, 0))):
    h, t = B[bname]; a = (t - h); ln = a.length; a = a / ln
    f = front - a * front.dot(a)
    if f.length < 1e-3: f = Vector((0, 0, 1)) - a * a.z
    f.normalize(); s = a.cross(f).normalized()
    return h, a, ln, f, s


def tpar(c, bname):
    h, a, ln, f, s = bone_frame(bname)
    return (c - h).dot(a) / ln


_hv = sorted({i for F in FACES if F["dom"] == "head" for i in F["v"]})
_mn = Vector([min(P[i][k] for i in _hv) for k in range(3)]); _mx = Vector([max(P[i][k] for i in _hv) for k in range(3)])
HEAD_C = (_mn + _mx) / 2
HEAD_TOP = _mx.z
hip_z = B["thigh_l"][0].z; waist_z = B["spine_02"][0].z; neck_base = B["neck_01"][0].z
PEL = B["pelvis"][0]
print("HEAD_C", HEAD_C, "EYE", EYE, "hip_z", hip_z, "waist", waist_z, "neck", neck_base)
FING = ("thumb", "index", "middle", "ring", "pinky")


def isfinger(d, s=None):
    return d and d.startswith(FING) and (s is None or d.endswith("_" + s))


# ------------------------------------------------------------------ materiais procedurais
MATS = {}


def mat(name, base, rough=0.6, metal=0.0, nscale=18.0, namt=0.25, dark=0.55, emis=None, estr=0.0, veins=False,
        scuff=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; bs = nt.nodes["Principled BSDF"]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = nscale
    nz.inputs["Detail"].default_value = 6.0; nz.inputs["Roughness"].default_value = 0.62
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.5 - namt; mr.inputs[2].default_value = 0.5 + namt
    nt.links.new(nz.outputs["Fac"], mr.inputs[0])
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    nt.links.new(mr.outputs[0], mx.inputs["Factor"])
    b = Vector(base)
    mx.inputs[6].default_value = (*(b * dark), 1); mx.inputs[7].default_value = (*b, 1)
    out = mx.outputs[2]
    if scuff:   # desgaste: manchas claras (couro gasto / latão polido nas arestas)
        n2 = nt.nodes.new("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = nscale * 2.7
        n2.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], n2.inputs["Vector"])
        m2 = nt.nodes.new("ShaderNodeMapRange"); m2.inputs[1].default_value = 0.60; m2.inputs[2].default_value = 0.70
        nt.links.new(n2.outputs["Fac"], m2.inputs[0])
        mx2 = nt.nodes.new("ShaderNodeMix"); mx2.data_type = "RGBA"
        nt.links.new(m2.outputs[0], mx2.inputs["Factor"]); nt.links.new(out, mx2.inputs[6])
        mx2.inputs[7].default_value = (*scuff, 1); out = mx2.outputs[2]
    nt.links.new(out, bs.inputs["Base Color"])
    bs.inputs["Roughness"].default_value = rough; bs.inputs["Metallic"].default_value = metal
    if emis:
        bs.inputs["Emission Color"].default_value = (*emis, 1)
        if veins:
            vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"
            vo.inputs["Scale"].default_value = 6.0
            nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
            m3 = nt.nodes.new("ShaderNodeMapRange"); m3.inputs[1].default_value = 0.007; m3.inputs[2].default_value = 0.0
            nt.links.new(vo.outputs["Distance"], m3.inputs[0])
            n4 = nt.nodes.new("ShaderNodeTexNoise"); n4.inputs["Scale"].default_value = 3.0
            nt.links.new(tc.outputs["Object"], n4.inputs["Vector"])
            m4 = nt.nodes.new("ShaderNodeMapRange"); m4.inputs[1].default_value = 0.50; m4.inputs[2].default_value = 0.58
            nt.links.new(n4.outputs["Fac"], m4.inputs[0])
            mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
            nt.links.new(m3.outputs[0], mul.inputs[0]); nt.links.new(m4.outputs[0], mul.inputs[1])
            mul2 = nt.nodes.new("ShaderNodeMath"); mul2.operation = "MULTIPLY"; mul2.inputs[1].default_value = estr
            nt.links.new(mul.outputs[0], mul2.inputs[0])
            nt.links.new(mul2.outputs[0], bs.inputs["Emission Strength"])
        else:
            bs.inputs["Emission Strength"].default_value = estr
    MATS[name] = m
    return m


M_TRAJE = mat("calyx_traje", (0.030, 0.028, 0.034), rough=0.8, nscale=40, namt=0.3, dark=0.6)
M_COURO = mat("calyx_couro", (0.022, 0.080, 0.082), rough=0.45, nscale=11, namt=0.3, dark=0.5, scuff=(0.05, 0.13, 0.12))
M_COURO2 = mat("calyx_couro2", (0.050, 0.030, 0.020), rough=0.5, nscale=16, namt=0.3, dark=0.5, scuff=(0.10, 0.065, 0.04))
M_LATAO = mat("calyx_latao", (0.55, 0.36, 0.11), rough=0.3, metal=1.0, nscale=30, namt=0.3, dark=0.55, scuff=(0.80, 0.62, 0.30))
M_VIDRO = mat("calyx_vidro", (0.10, 0.24, 0.16), rough=0.08, nscale=7, namt=0.35, dark=0.55,
              emis=(1.0, 0.45, 0.05), estr=6.0, veins=True)
M_AMBAR = mat("calyx_ambar", (1.0, 0.55, 0.10), rough=0.1, emis=(1.0, 0.50, 0.08), estr=3.0, nscale=20, namt=0.2, dark=0.8)
M_FRASCO = mat("calyx_frasco_vidro", (0.10, 0.16, 0.12), rough=0.05, nscale=20, namt=0.1, dark=0.8)
body.data.materials.clear(); body.data.materials.append(M_TRAJE)

BONES = [b.name for b in arm.data.bones]


# ------------------------------------------------------------------ utilidades
def taubin(pos, nbrs, it, lam=0.55, mu=-0.58):
    for k in range(it):
        for f_ in (lam, mu):
            new = list(pos)
            for i, ns in enumerate(nbrs):
                if not ns: continue
                avg = sum((pos[j] for j in ns), Vector()) / len(ns)
                new[i] = pos[i] + (avg - pos[i]) * f_
            pos = new
    return pos


def pushout(pos, gap):
    for i in range(len(pos)):
        loc_, nn, _, _ = TREE.find_nearest(pos[i])
        if loc_ is None: continue
        d = (pos[i] - loc_).dot(nn)
        if d < gap: pos[i] = pos[i] + nn * (gap - d)
    return pos


def weights_near(p, k=6):
    acc = {}
    for co, i, d in KD.find_n(p, k):
        for b, w in W[i].items(): acc[b] = acc.get(b, 0) + w
    tot = sum(acc.values())
    items = sorted(acc.items(), key=lambda x: -x[1])[:4]
    t2 = sum(w for _, w in items)
    return {b: w / t2 for b, w in items}


def new_obj(name, bm, mats, weights=None):
    """weights: lista de dicts por vértice (ordem de bm.verts) ou dict único (rígido)."""
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    ob = bpy.data.objects.new(name, m); bpy.context.scene.collection.objects.link(ob)
    for mt in mats: m.materials.append(mt)
    if weights is not None:
        groups = {}
        def g(bn):
            if bn not in groups: groups[bn] = ob.vertex_groups.get(bn) or ob.vertex_groups.new(name=bn)
            return groups[bn]
        if isinstance(weights, dict):
            for bn, w in weights.items(): g(bn).add(list(range(len(m.vertices))), w, "REPLACE")
        else:
            for i, wd in enumerate(weights):
                for bn, w in wd.items():
                    if w > 1e-4: g(bn).add([i], w, "REPLACE")
    mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm; ob.parent = arm
    return ob


def solidify(ob, th, rim_mat=None, offset=-1):
    so = ob.modifiers.new("sol", "SOLIDIFY"); so.thickness = th; so.offset = offset; so.use_rim = True
    so.use_even_offset = False; so.use_quality_normals = True
    if rim_mat is not None: so.material_offset_rim = rim_mat
    bpy.context.view_layer.objects.active = ob
    # o modificador de armadura precisa ficar por último
    bpy.ops.object.modifier_move_to_index(modifier="sol", index=0)
    bpy.ops.object.modifier_apply(modifier="sol")


def smooth_all(ob, flat=False):
    for p in ob.data.polygons: p.use_smooth = not flat


# ------------------------------------------------------------------ casca derivada do corpo
def shell(name, Fs, off, it=10, gap=None, deform=None, mats=(M_COURO,), rim=0.0, rim_ext=0.0, th=0.003,
          rim_mat_idx=0, wmode="copy", rivets=0.0, rivet_r=0.006, flat=False, deform_after=None, relax_bnd=0,
          chull=None, chull_relax=20):
    vids = sorted({i for F in Fs for i in F["v"]})
    loc = {g: k for k, g in enumerate(vids)}; n = len(vids)
    ecount = {}
    for F in Fs:
        vv = [loc[i] for i in F["v"]]
        for a, b in zip(vv, vv[1:] + vv[:1]):
            e = (min(a, b), max(a, b)); ecount[e] = ecount.get(e, 0) + 1
    bedges = [e for e, c in ecount.items() if c == 1]
    bverts = {i for e in bedges for i in e}
    nbrs = [[] for _ in range(n)]
    for (a, b), c in ecount.items():
        if a not in bverts or c == 1: nbrs[a].append(b)
        if b not in bverts or c == 1: nbrs[b].append(a)
    gap = off * 0.7 if gap is None else gap
    pos = [P[g] + N[g] * off for g in vids]
    if chull is not None:   # projeta na casca convexa (some com olhos, nariz, boca)
        pos = convex_proj(pos, nbrs, chull, chull_relax)
    if deform: pos = [deform(p) for p in pos]
    rounds = 3
    for rd in range(rounds):
        pos = taubin(pos, nbrs, max(1, it // rounds))
        if off > 0: pos = pushout(pos, gap)
    if deform_after: pos = [deform_after(p) for p in pos]
    bm = bmesh.new()
    BV = [bm.verts.new(p) for p in pos]
    uvL = bm.loops.layers.uv.new("UVMap")
    for F in Fs:
        try: f = bm.faces.new([BV[loc[i]] for i in F["v"]])
        except ValueError: continue
        for lp, uv in zip(f.loops, F["uv"]): lp[uvL].uv = uv
    bm.normal_update()
    wl = []
    for g in vids:
        if wmode == "copy": wl.append(dict(W[g]))
        else: wl.append({wmode: 1.0})
    # borda enrolada (extrusão do contorno para fora + para cima da normal)
    rim_faces = []; riv = []
    if rim > 0:
        bnd = [e for e in bm.edges if e.is_boundary]
        tout = {}
        for e in bnd:
            f = e.link_faces[0]; a, b = e.verts
            t = (b.co - a.co).normalized().cross(f.normal).normalized()
            if t.dot(f.calc_center_median() - (a.co + b.co) / 2) > 0: t = -t
            for v in (a, b): tout[v] = tout.get(v, Vector()) + t
        nrm0 = {v: v.normal.copy() for v in tout}
        base_co = {v: v.co.copy() for v in tout}
        steps = ([(rim_ext * 0.5, 0.0), (rim_ext, -0.001)] if rim_ext > 0 else []) + \
                [(rim * 0.55, rim * 0.25), (rim * 0.75, rim * 0.65), (rim * 0.45, rim * 0.95)]
        cur = bnd
        vidx = {v: k for k, v in enumerate(BV)}
        for si, (dt, dn) in enumerate(steps):
            prev = {v for e in cur for v in e.verts}
            res = bmesh.ops.extrude_edge_only(bm, edges=cur)
            newv = [x for x in res["geom"] if isinstance(x, bmesh.types.BMVert)]
            newe = [x for x in res["geom"] if isinstance(x, bmesh.types.BMEdge)]
            newf = [x for x in res["geom"] if isinstance(x, bmesh.types.BMFace)]
            for v in newv:
                src = None
                for e in v.link_edges:
                    o = e.other_vert(v)
                    if o in prev: src = o; break
                if src is None: continue
                t = tout.get(src, Vector()); t = t.normalized() if t.length > 0 else Vector()
                nn = nrm0.get(src, Vector((0, 0, 1)))
                v.co = base_co[src] + t * dt + nn * dn
                tout[v] = tout.get(src); nrm0[v] = nn; base_co[v] = base_co[src]
                vidx[v] = len(wl); wl.append(dict(wl[vidx[src]]))
            if si >= len(steps) - 3: rim_faces += newf
            cur = [e for e in newe if e.is_boundary]
        if rivets > 0:
            chosen = []
            orig = [v for v in BV if v in tout]; random.shuffle(orig)
            for v in orig:
                p = base_co[v]
                if all((p - q).length > rivets for q, _, _, _ in chosen):
                    chosen.append((p, tout[v].normalized(), nrm0[v], vidx[v]))
            riv = [(p - t * 0.006 + nn * 0.001, nn, wl[k]) for p, t, nn, k in chosen]
        # reordena pesos pela ordem final dos vértices
        bm.verts.index_update()
        wl = [wl[vidx[v]] if v in vidx else {} for v in bm.verts]
    for f in bm.faces: f.material_index = 0
    for f in rim_faces: f.material_index = rim_mat_idx
    ob = new_obj(name, bm, list(mats), wl)
    smooth_all(ob, flat)
    if th > 0: solidify(ob, th)
    if riv: add_rivets(name + "_rebites", riv, rivet_r)
    return ob


def convex_proj(pos, nbrs, center, relax):
    bmh = bmesh.new()
    for p in pos: bmh.verts.new(p)
    r = bmesh.ops.convex_hull(bmh, input=list(bmh.verts))
    bmesh.ops.delete(bmh, geom=list({g for g in r["geom_interior"] + r["geom_unused"] if isinstance(g, bmesh.types.BMVert)}), context="VERTS")
    th_ = BVHTree.FromBMesh(bmh)
    def proj(p):
        d = p - center
        if d.length < 1e-5: return p
        d.normalize(); hit = th_.ray_cast(center + d * 1.0, -d, 2.0)
        return hit[0] if hit[0] is not None else p
    pos = [proj(p) for p in pos]
    for it in range(relax):
        new = list(pos)
        for i, ns in enumerate(nbrs):
            if ns: new[i] = proj(pos[i].lerp(sum((pos[j] for j in ns), Vector()) / len(ns), 0.7))
        pos = new
    bmh.free()
    return pos


def add_rivets(name, riv, r):
    bm = bmesh.new(); wl = []
    for p, nn, wd in riv:
        rot = nn.to_track_quat("Z", "Y").to_matrix().to_4x4()
        M = Matrix.Translation(p) @ rot @ Matrix.Diagonal((1, 1, 0.55, 1))
        res = bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=5, radius=r, matrix=M)
        wl += [wd] * len(res["verts"])
    ob = new_obj(name, bm, [M_LATAO], wl); smooth_all(ob)
    return ob


# ------------------------------------------------------------------ geometria de revolução (frascos, lentes, filtros)
def lathe(bm, prof, axis_m, seg=12, wd=None, wl=None, mat_of=None, cap=True):
    """prof: [(raio, altura, mat_idx)] de baixo para cima no eixo Z local; axis_m: Matrix 4x4."""
    rings = []
    for r, z, mi in prof:
        ring = []
        for k in range(seg):
            a = 2 * math.pi * k / seg
            ring.append(bm.verts.new(axis_m @ Vector((r * math.cos(a), r * math.sin(a), z))))
            if wl is not None: wl.append(wd)
        rings.append((ring, mi))
    for (r0, m0), (r1, m1) in zip(rings, rings[1:]):
        for k in range(seg):
            f = bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k])); f.material_index = m1
    if cap:
        for ring, mi in (rings[0], rings[-1]):
            if len(ring) >= 3:
                try:
                    f = bm.faces.new(ring if ring is rings[-1][0] else ring[::-1]); f.material_index = mi
                except ValueError: pass


def frame_axis(p, z_dir, x_hint=Vector((1, 0, 0))):
    z = z_dir.normalized(); x = (x_hint - z * x_hint.dot(z))
    if x.length < 1e-4: x = Vector((0, 1, 0)) - z * z.y
    x.normalize(); y = z.cross(x)
    M = Matrix((x, y, z)).transposed().to_4x4(); M.translation = p
    return M


def surf_front(p, d=Vector((0, -1, 0)), maxd=0.5):
    """ponto na superfície do corpo vindo da direção d (de fora para dentro)."""
    o = p + d * maxd
    hit = TREE.ray_cast(o, -d, maxd * 2)
    return hit[0], hit[1]


# ================================================================== CABEÇA
headF = [F for F in FACES if F["dom"] in ("head", "neck_01")]
# balaclava (tecido) cobrindo cabeça e pescoço inteiros
cowl = shell("balaclava", headF, 0.006, it=20, gap=0.004, mats=(M_TRAJE,), th=0.0, chull=HEAD_C + Vector((0, 0, -0.02)))
bmc = bmesh.new(); bmc.from_mesh(cowl.data); COWL = BVHTree.FromBMesh(bmc); bmc.free()


def in_face_window(c):
    return c.y < HEAD_C.y - 0.035 and abs(c.x) < 0.072 and EYE.z - 0.115 < c.z < EYE.z + 0.040


def d_hood(p):
    # capuz: volume maior em cima/atrás e uma ponta caída atrás
    r = p - HEAD_C
    up = max(0.0, r.z) / 0.12; back = max(0.0, r.y) / 0.11
    q = HEAD_C + r * (1.0 + 0.10 * up + 0.06 * back)
    tip = max(0.0, r.normalized().dot(Vector((0, 0.75, 0.66)).normalized())) ** 6
    q += Vector((0, 0.045, 0.020)) * tip
    # aba da frente avança um pouco sobre a testa
    fr = max(0.0, -r.y / 0.1) * max(0.0, r.z / 0.08)
    q += Vector((0, -0.012, 0.004)) * fr
    return q


hoodF = [F for F in FACES if (F["dom"] in ("head", "neck_01") and not in_face_window(F["c"]) and
                              not (F["dom"] == "neck_01" and F["c"].y < HEAD_C.y - 0.02 and F["c"].z > neck_base + 0.05))
         or (F["dom"] in ("spine_03", "clavicle_l", "clavicle_r") and F["c"].z > neck_base - 0.065
             and abs(F["c"].x) < 0.17)]
hood = shell("capuz", hoodF, 0.028, it=45, gap=0.026, deform=d_hood, mats=(M_COURO, M_COURO2), rim=0.006, rim_ext=0.006,
             th=0.004, rim_mat_idx=1, rivets=0.0)

# respirador (meia-máscara) rebitado
maskF = [F for F in FACES if F["dom"] in ("head", "neck_01") and F["c"].y < HEAD_C.y - 0.03 and abs(F["c"].x) < 0.078
         and EYE.z - 0.125 < F["c"].z < EYE.z - 0.028]
MOUTH = Vector((0, min(F["c"].y for F in maskF), EYE.z - 0.075))


def d_mask(p):
    r = p - MOUTH
    w = math.exp(-(r.x ** 2 / 0.0016 + r.z ** 2 / 0.0012))
    return p + Vector((0, -0.024 * w, -0.004 * w))


mask = shell("respirador", maskF, 0.014, it=14, gap=0.013, chull=HEAD_C + Vector((0, 0.02, -0.02)), deform_after=d_mask, mats=(M_COURO2, M_LATAO), rim=0.004,
             rim_ext=0.003, th=0.004, rim_mat_idx=1, rivets=0.022, rivet_r=0.0045)
# filtros do respirador: dois cilindros com anéis, inclinados para baixo e para os lados
bm = bmesh.new(); wl = []
for sx in (1, -1):
    base = Vector((sx * 0.040, MOUTH.y + 0.018, MOUTH.z - 0.010))
    hit, nn = surf_front(base + Vector((sx * 0.03, 0, 0)), Vector((sx * 0.7, -0.7, -0.1)).normalized(), 0.2)
    pb = (hit if hit else base) + Vector((sx * 0.004, -0.010, 0))
    ax = Vector((sx * 0.55, -0.55, -0.62)).normalized()
    prof = [(0.009, -0.004, 1), (0.016, 0.0, 1), (0.017, 0.006, 1), (0.015, 0.008, 0), (0.017, 0.012, 1),
            (0.015, 0.016, 0), (0.017, 0.020, 1), (0.016, 0.026, 1), (0.010, 0.029, 1), (0.004, 0.030, 1)]
    lathe(bm, prof, frame_axis(pb, ax), seg=10, wd={"head": 1.0}, wl=wl)
filt = new_obj("filtros", bm, [M_COURO2, M_LATAO], wl); smooth_all(filt)

# óculos redondos de latão com lentes âmbar
bm = bmesh.new(); wl = []
LENS = []
for e in (EYE_L, EYE_R):
    hit = COWL.ray_cast(Vector((e.x, e.y - 0.3, e.z)), Vector((0, 1, 0)), 0.6)[0]
    c = (hit if hit else e) + Vector((0, -0.010, 0.002))
    dirv = Vector((math.copysign(0.22, e.x), -1, 0.05)).normalized()
    M = frame_axis(c, dirv)
    # copo + aro serrilhado (perfil de revolução)
    prof = [(0.016, -0.016, 1), (0.021, -0.010, 1), (0.023, -0.002, 1), (0.026, 0.000, 1), (0.026, 0.004, 1),
            (0.022, 0.0055, 1), (0.019, 0.0045, 0), (0.0, 0.0035, 0)]
    prof = [(r * 1.18, z * 1.1, m) for r, z, m in prof]
    lathe(bm, prof, M, seg=16, wd={"head": 1.0}, wl=wl, cap=False)
    LENS.append((c, dirv))
# ponte entre as lentes
c0, c1 = LENS[0][0], LENS[1][0]
mid = (c0 + c1) / 2 + Vector((0, -0.006, 0.004))
for a, b in ((c0, mid), (mid, c1)):
    d = b - a; ln = d.length
    lathe(bm, [(0.0035, 0.0, 1), (0.0035, ln, 1)], frame_axis(a, d), seg=6, wd={"head": 1.0}, wl=wl)
gog = new_obj("oculos", bm, [M_AMBAR, M_LATAO], wl); smooth_all(gog)
# tira dos óculos por cima do capuz
strapF = [F for F in FACES if F["dom"] == "head" and abs(F["c"].z - (EYE.z + 0.005 + 0.06 * max(0, F["c"].y - HEAD_C.y) / 0.1)) < 0.014
          and not in_face_window(F["c"]) and F["c"].y > HEAD_C.y - 0.045]
gstrap = shell("tira_oculos", strapF, 0.034, it=10, gap=0.03, deform=d_hood, mats=(M_COURO2,), th=0.003)

# ================================================================== CASACO (tronco + manga esquerda)
def is_torso(F):
    d = F["dom"]; c = F["c"]
    if d in ("spine_01", "spine_02", "spine_03", "clavicle_l", "clavicle_r"): return c.z < neck_base + 0.02
    if d == "pelvis": return c.z > hip_z - 0.05
    if d == "upperarm_l": return True
    if d == "lowerarm_l": return tpar(c, "lowerarm_l") < 0.93
    if d == "upperarm_r": return tpar(c, "upperarm_r") < 0.22
    if d in ("thigh_l", "thigh_r"): return c.z > hip_z - 0.02
    return False


coatF = [F for F in FACES if is_torso(F)]


def d_coat(p):
    # achata o busto, engrossa ombros (couro grosso), gola alta
    q = p.copy()
    if p.y < -0.02 and 1.15 < p.z < 1.33:
        q.y += 0.012 * math.exp(-((p.z - 1.24) / 0.05) ** 2)
    return q


coat = shell("casaco", coatF, 0.012, it=30, gap=0.011, deform=d_coat, mats=(M_COURO, M_COURO2), rim=0.005, rim_ext=0.004,
             th=0.004, rim_mat_idx=0)
# gola alta (anel do pescoço) — couro, aberta na frente
colF = [F for F in FACES if F["dom"] in ("neck_01", "spine_03", "clavicle_l", "clavicle_r") and neck_base - 0.04 < F["c"].z < neck_base + 0.055
        and not (F["c"].y < -0.02 and abs(F["c"].x) < 0.03)]


def d_col(p):
    r = Vector((p.x, p.y - B["neck_01"][0].y, 0))
    k = max(0.0, p.z - (neck_base - 0.04)) / 0.09
    return p + r.normalized() * 0.022 * k if r.length > 1e-4 else p


collar = shell("gola", colF, 0.030, it=12, gap=0.026, deform_after=d_col, mats=(M_COURO, M_COURO2), rim=0.005, th=0.004,
               rim_mat_idx=1)
# punho da manga esquerda (dobra larga)
cuffF = [F for F in FACES if F["dom"] == "lowerarm_l" and 0.70 < tpar(F["c"], "lowerarm_l") < 0.93]
h_, a_, ln_, _, _ = bone_frame("lowerarm_l")
cuff = shell("punho", cuffF, 0.022, it=8, gap=0.02, mats=(M_COURO, M_LATAO), rim=0.004, rim_ext=0.006, th=0.004,
             rim_mat_idx=0, rivets=0.03, rivet_r=0.005,
             deform_after=lambda p: p + (p - (h_ + a_ * (p - h_).dot(a_))).normalized() * 0.010 * max(0, ((p - h_).dot(a_) / ln_ - 0.7) / 0.23))

# ================================================================== CORPETE / CINTO LARGO + FIVELAS
WL0, WL1 = hip_z + 0.06, waist_z + 0.075
beltF = [F for F in FACES if F["dom"] in ("spine_01", "spine_02", "pelvis", "spine_03") and WL0 < F["c"].z < WL1]
belt = shell("corpete", beltF, 0.026, it=16, gap=0.024, mats=(M_COURO2, M_LATAO), rim=0.004, rim_ext=0.003, th=0.005,
             rim_mat_idx=0, rivets=0.035, rivet_r=0.0055)


def buckle(bm, wl, c, nrm, up, w, h, t, wd):
    """fivela retangular de cantos arredondados (anel varrido) + pino."""
    x = up.cross(nrm).normalized(); y = up.normalized()
    pts = []
    for k in range(28):
        a = 2 * math.pi * k / 28
        px, py = math.cos(a), math.sin(a)
        px = math.copysign(abs(px) ** 0.45, px); py = math.copysign(abs(py) ** 0.45, py)
        pts.append(c + x * px * w * 0.5 + y * py * h * 0.5)
    ring_tube(bm, pts, t, nrm, wl, wd, closed=True)
    ring_tube(bm, [c - x * w * 0.45, c + x * w * 0.05], t * 0.7, nrm, wl, wd, closed=False)


def ring_tube(bm, pts, r, nrm, wl, wd, closed=True, seg=6):
    n = len(pts); rings = []
    for i in range(n):
        a = pts[(i + 1) % n] if (closed or i < n - 1) else pts[i]
        b = pts[i - 1] if (closed or i > 0) else pts[i]
        t = (a - b).normalized()
        u = nrm - t * nrm.dot(t); u.normalize(); v = t.cross(u)
        ring = []
        for k in range(seg):
            ang = 2 * math.pi * k / seg
            ring.append(bm.verts.new(pts[i] + (u * math.cos(ang) + v * math.sin(ang)) * r)); wl.append(wd)
        rings.append(ring)
    rng = range(n) if closed else range(n - 1)
    for i in rng:
        r0, r1 = rings[i], rings[(i + 1) % n]
        for k in range(seg):
            bm.faces.new((r0[k], r0[(k + 1) % seg], r1[(k + 1) % seg], r1[k]))
    if not closed:
        bm.faces.new(rings[0][::-1]); bm.faces.new(rings[-1])


bm = bmesh.new(); wl = []
for zz, xx in ((WL0 + 0.035, -0.035), (WL1 - 0.035, -0.040), ((WL0 + WL1) / 2, 0.035)):
    hit, nn = surf_front(Vector((xx, 0, zz)), Vector((0, -1, 0)))
    if hit is None: continue
    c = hit + nn * 0.034
    buckle(bm, wl, c, nn, Vector((0, 0, 1)), 0.040, 0.030, 0.0042, weights_near(hit))
bk = new_obj("fivelas", bm, [M_LATAO], wl); smooth_all(bk)

# ================================================================== BANDOLEIRA + 6 FRASCOS
# caminho: ombro esquerdo (longe) -> quadril direito (perto da câmera), pela frente do peito
SH = Vector((0.13, 0.0, 1.37)); HP = Vector((-0.16, 0.0, WL1 - 0.01))
path = []; NPS = 40
for k in range(NPS + 1):
    t = k / NPS
    q = SH.lerp(HP, t)
    hit, nn = surf_front(Vector((q.x, 0, q.z)), Vector((0.05 * (1 if q.x < 0 else -1), -1, 0)).normalized())
    if hit is None: continue
    path.append((hit + nn * 0.030, nn, weights_near(hit)))
# continua pelas costas (só para fechar visualmente o ombro)
bm = bmesh.new(); wl = []
WB = 0.040
rows = []
for i, (p, nn, wd) in enumerate(path):
    a = path[min(i + 1, len(path) - 1)][0]; b = path[max(i - 1, 0)][0]
    t = (a - b).normalized(); side = t.cross(nn).normalized()
    row = []
    for s, o in ((-1, 0.0), (1, 0.0), (1, 0.005), (-1, 0.005)):
        row.append(bm.verts.new(p + side * s * WB * 0.5 + nn * o)); wl.append(wd)
    rows.append(row)
for r0, r1 in zip(rows, rows[1:]):
    for k in range(4):
        bm.faces.new((r0[k], r0[(k + 1) % 4], r1[(k + 1) % 4], r1[k]))
band = new_obj("bandoleira", bm, [M_COURO2], wl); smooth_all(band)
# frascos: vidro com líquido âmbar aceso, tampa/colar de latão, alça de couro
bm = bmesh.new(); wl = []
VIAL = [(0.009, 0.000, 2), (0.015, 0.004, 2), (0.016, 0.012, 1), (0.016, 0.044, 1), (0.014, 0.050, 2),
        (0.008, 0.056, 2), (0.007, 0.064, 2), (0.010, 0.066, 3), (0.010, 0.074, 3), (0.006, 0.078, 3), (0.0, 0.079, 3)]
VMATS = [M_COURO2, M_AMBAR, M_FRASCO, M_LATAO]
for k in range(6):
    t = 0.18 + 0.12 * k
    i = int(t * (len(path) - 1))
    p, nn, wd = path[i]
    a = path[min(i + 1, len(path) - 1)][0]; b = path[max(i - 1, 0)][0]
    tg = (a - b).normalized(); side = tg.cross(nn).normalized()
    up = side if side.z > 0 else -side
    c = p + nn * 0.016 - up * 0.034
    lathe(bm, VIAL, frame_axis(c, up, nn), seg=10, wd=wd, wl=wl)
    # alça (passante) em volta do frasco
    loop = [c + up * 0.030 + (nn * math.cos(2 * math.pi * j / 12) + tg * math.sin(2 * math.pi * j / 12)) * 0.019 for j in range(12)]
    ring_tube(bm, loop, 0.0045, up, wl, wd)
vials = new_obj("frascos", bm, VMATS, wl); smooth_all(vials)
# os passantes (últimos vértices de cada frasco) ficam couro: material 0 já é couro2 nos faces sem índice
for p in vials.data.polygons:
    pass

# ================================================================== SAIA DO CASACO (loft) com 3 abas atrás
pel = B["pelvis"][0]; cy = pel.y
BVT = np.array([tuple(P[i]) for i in range(NV) if used[i]])
ZT = hip_z + 0.075; ZH = B["calf_l"][0].z + 0.02


def hull(z, nang=96, slab=0.014):
    sel = BVT[np.abs(BVT[:, 2] - z) < slab]
    sel = sel[np.abs(sel[:, 0]) < 0.30]
    ang = np.arctan2(sel[:, 0], -(sel[:, 1] - cy)); rad = np.hypot(sel[:, 0], sel[:, 1] - cy)
    out = np.zeros(nang)
    for i in range(nang):
        a = -math.pi + 2 * math.pi * i / nang
        dd = np.abs((ang - a + math.pi) % (2 * math.pi) - math.pi)
        m = dd < 0.20
        out[i] = rad[m].max() if m.any() else 0.12
    k = np.array([0.25, 0.5, 0.25])
    for _ in range(3): out = np.convolve(np.r_[out[-1], out, out[0]], k, "valid")
    return out


NZ = 26; NA = 96
ZL = np.linspace(ZT, ZH, NZ)
HULL = np.array([hull(z) for z in ZL])
for i in range(1, NZ): HULL[i] = np.maximum(HULL[i], HULL[i - 1] * 0.995)


def hull_r(a, zi):
    fi = (a + math.pi) / (2 * math.pi) * NA
    i0 = int(math.floor(fi)) % NA; i1 = (i0 + 1) % NA; ft = fi - math.floor(fi)
    return HULL[zi, i0] * (1 - ft) + HULL[zi, i1] * ft


SLIT1, SLIT2 = 1.78, 2.62     # |ângulo| das fendas (0 = frente, pi = costas)
H_SLIT = 0.22


def tab_hem(a):
    """quanto a barra desce além do fundo (m) — abas com ponta arredondada"""
    aa = abs(a)
    if aa > SLIT2: u = (math.pi - aa) / (math.pi - SLIT2); return 0.045 * (1 - u ** 2) + 0.02
    if aa > SLIT1: u = abs((aa - (SLIT1 + SLIT2) / 2) / ((SLIT2 - SLIT1) / 2)); return 0.035 * (1 - u ** 2)
    return -0.02 * max(0.0, (SLIT1 - aa) / SLIT1) ** 0.5   # frente um pouco mais curta


bm = bmesh.new(); wl = []
uvL = bm.loops.layers.uv.new("UVMap")
grid = []
for zi in range(NZ):
    h = zi / (NZ - 1)
    a_open = 0.17 + 0.30 * h ** 1.3
    row = []
    for k in range(NA + 1):
        s = k / NA
        a = a_open + s * (2 * math.pi - 2 * a_open)    # da frente-esquerda, pelas costas, até a frente-direita
        if a > math.pi: a -= 2 * math.pi
        r = hull_r(a, zi) + 0.016 + 0.032 * h ** 1.5
        fold = (0.006 + 0.010 * h) * math.sin(a * 13 + 1.7 * math.sin(a * 3)) * (0.3 + 0.7 * h)
        r += fold
        z = ZL[zi] - tab_hem(a) * h ** 3
        p = Vector((r * math.sin(a), cy - r * math.cos(a), z))
        v = bm.verts.new(p)
        side = "l" if a > 0 else "r"
        aa = abs(a)
        wpel = 1.0
        wd = {}
        if aa < SLIT1:
            wt = 0.80 * h ** 1.3 * (1 - 0.5 * max(0, (aa - 1.2)) / (SLIT1 - 1.2) if aa > 1.2 else 1)
            wd["thigh_" + side] = wt
        elif aa < SLIT2:
            wa = max(0.0, (h - 0.12) / 0.88) * 0.85; wd["aba_" + side] = wa; wd["thigh_" + side] = 0.12 * h
        else:
            wa = max(0.0, (h - 0.12) / 0.88) * 0.9; wd["aba_c"] = wa
        rest = max(0.0, 1.0 - sum(wd.values()))
        wd["pelvis"] = rest * 0.8; wd["spine_01"] = rest * 0.2
        wl.append(wd); row.append((v, a, s, h))
    grid.append(row)
for zi in range(NZ - 1):
    for k in range(NA):
        q = (grid[zi][k], grid[zi][k + 1], grid[zi + 1][k + 1], grid[zi + 1][k])
        am = (q[0][1] + q[1][1]) / 2; hm = (q[0][3] + q[2][3]) / 2
        if hm > H_SLIT and any(abs(abs(am) - sl) < 0.040 for sl in (SLIT1, SLIT2)): continue
        f = bm.faces.new([x[0] for x in q])
        for lp, x in zip(f.loops, q): lp[uvL].uv = (x[2], x[3])
bm.normal_update()
# normais para fora
for f in bm.faces:
    c = f.calc_center_median()
    if f.normal.dot(Vector((c.x, c.y - cy, 0))) < 0: f.normal_flip()
skirt = new_obj("saia", bm, [M_COURO], wl); smooth_all(skirt)
solidify(skirt, 0.005, offset=1)
# barra da saia em couro2: costura grossa (anel na última linha) — tira fina por cima da barra
bm = bmesh.new(); wl2 = []
for k0 in range(NA):
    pass

# ================================================================== LUVA ESQUERDA
gloveF = [F for F in FACES if F["dom"] == "hand_l" or isfinger(F["dom"], "l")]
glove = shell("luva", gloveF, 0.0035, it=4, gap=0.003, mats=(M_COURO2,), th=0.002)

# ================================================================== BRAÇO DIREITO DE VIDRO
def glass_sel(F):
    d = F["dom"]; c = F["c"]
    if d == "upperarm_r": return tpar(c, "upperarm_r") >= 0.16
    return d in ("lowerarm_r", "hand_r")


gF = [F for F in FACES if glass_sel(F)]
gfF = [F for F in FACES if isfinger(F["dom"], "r")]
# esconde a pele do braço direito por baixo (o vidro fica por cima)
glass = shell("braco_vidro", gF, 0.004, it=6, gap=0.003, mats=(M_VIDRO,), th=0.0)
dm = glass.modifiers.new("dec", "DECIMATE"); dm.ratio = 0.22; dm.use_collapse_triangulate = True
bpy.context.view_layer.objects.active = glass
bpy.ops.object.modifier_move_to_index(modifier="dec", index=0); bpy.ops.object.modifier_apply(modifier="dec")
# facetas: empurra vértices aleatoriamente (cristal lascado)
for v in glass.data.vertices:
    v.co += v.normal * random.uniform(-0.002, 0.006)
smooth_all(glass, flat=True)
solidify(glass, 0.003)
gfing = shell("dedos_vidro", gfF, 0.003, it=3, gap=0.002, mats=(M_VIDRO,), th=0.0, flat=True)
# anéis de latão ao longo do braço de vidro
for nm, bn, t0, t1, off, rim in (("anel_ombro", "upperarm_r", 0.10, 0.30, 0.020, 0.006),
                                 ("anel_braco", "upperarm_r", 0.62, 0.70, 0.012, 0.003),
                                 ("anel_cotovelo", "lowerarm_r", -0.02, 0.10, 0.012, 0.003),
                                 ("anel_pulso", "lowerarm_r", 0.86, 0.97, 0.010, 0.003)):
    rf = [F for F in FACES if F["dom"] in (bn, "upperarm_r" if bn == "lowerarm_r" else bn) and t0 < tpar(F["c"], bn) < t1]
    shell(nm, rf, off, it=6, gap=off * 0.8, mats=(M_LATAO,), rim=rim, th=0.003, rivets=0.025 if nm == "anel_ombro" else 0,
          rivet_r=0.005)

# ================================================================== BOTAS ALTAS
def d_boot(s):
    # bico arredondado: some com os dedos, achata e alonga a ponta
    by = B["ball_" + s][0]
    def f(p):
        if p.z > 0.09: return p
        u = max(0.0, (by.y - p.y) / 0.08)
        q = p.copy()
        q.x = by.x + (p.x - by.x) * (1 - 0.15 * min(1, u))
        q.z = max(p.z, 0.004) + 0.012 * min(1, u) * max(0, 1 - p.z / 0.05)
        return q
    return f

for s in "lr":
    bootF = [F for F in FACES if (F["dom"] == "calf_" + s and tpar(F["c"], "calf_" + s) > 0.14) or F["dom"] in ("foot_" + s, "ball_" + s)]
    shell("bota_" + s, bootF, 0.009, it=45, gap=0.008, deform=d_boot(s), mats=(M_COURO2, M_COURO), rim=0.006, rim_ext=0.010, th=0.004,
          rim_mat_idx=1)
    soleF = [F for F in FACES if F["dom"] in ("foot_" + s, "ball_" + s) and F["c"].z < 0.03]
    shell("sola_" + s, soleF, 0.013, it=4, gap=0.012, mats=(M_COURO2,), th=0.006)
    for t0, t1 in ((0.30, 0.38), (0.58, 0.66)):
        stF = [F for F in FACES if F["dom"] == "calf_" + s and t0 < tpar(F["c"], "calf_" + s) < t1]
        shell("tira_bota_%s_%d" % (s, int(t0 * 100)), stF, 0.014, it=6, gap=0.012, mats=(M_COURO2,), rim=0.0025, th=0.003)
    # fivelas das botas (lado de fora)
    bm = bmesh.new(); wl = []
    h_, a_, ln_, f_, s_ = bone_frame("calf_" + s)
    outdir = Vector((1 if s == "l" else -1, -0.35, 0)).normalized()
    for tt in (0.34, 0.62):
        q = h_ + a_ * ln_ * tt
        hit, nn = surf_front(q, outdir, 0.3)
        if hit is None: continue
        buckle(bm, wl, hit + nn * 0.020, nn, a_, 0.026, 0.020, 0.0032, weights_near(hit))
    new_obj("fivelas_bota_" + s, bm, [M_LATAO], wl)

# ================================================================== OSSOS EXTRAS (frasco, brilho, abas)
bpy.context.view_layer.objects.active = arm
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones
hr = eb["hand_r"]
hc = (B["hand_r"][0] + B["middle_01_r"][0]) / 2
hdir = (B["middle_01_r"][0] - B["hand_r"][0]).normalized()
across = (B["index_01_r"][0] - B["pinky_01_r"][0]).normalized()
pn = across.cross(hdir).normalized()
if pn.dot(B["thumb_01_r"][0] - hc) < 0: pn = -pn
VC = B["middle_01_r"][0] + hdir * 0.025 + pn * 0.028        # centro do frasco segurado (punho fechado)
fb = eb.new("frasco"); fb.head = VC; fb.tail = VC + across * 0.08; fb.parent = eb["middle_01_r"]
fb2 = eb.new("brilho"); fb2.head = VC; fb2.tail = VC + pn * 0.06; fb2.parent = fb
for nm, aa in (("aba_c", math.pi), ("aba_l", (SLIT1 + SLIT2) / 2), ("aba_r", -(SLIT1 + SLIT2) / 2)):
    zi = int(H_SLIT * (NZ - 1)); r = hull_r(aa, zi) + 0.02
    hd = Vector((r * math.sin(aa), cy - r * math.cos(aa), ZL[zi]))
    b_ = eb.new(nm); b_.head = hd; b_.tail = Vector((hd.x * 1.05, cy + (hd.y - cy) * 1.05, ZH - 0.04)); b_.parent = eb["pelvis"]
bpy.ops.object.mode_set(mode="OBJECT")
print("frasco no punho", VC)

# frasco da mão (preso ao osso "frasco")
bm = bmesh.new(); wl = []
lathe(bm, [(r * 1.15, z - 0.040, m) for r, z, m in VIAL], frame_axis(VC, across, pn), seg=10, wd={"frasco": 1.0}, wl=wl)
held = new_obj("frasco_mao", bm, VMATS, wl); smooth_all(held)
# clarão da vitória: estrela de raios âmbar em volta do frasco (osso "brilho")
bm = bmesh.new(); wl = []
rr = random.Random(5)
for k in range(14):
    d = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))).normalized()
    ln = rr.uniform(0.07, 0.16)
    lathe(bm, [(0.014, 0.0, 0), (0.010, ln * 0.4, 0), (0.0, ln, 0)], frame_axis(VC, d), seg=5, wd={"brilho": 1.0}, wl=wl)
res = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=0.035, matrix=Matrix.Translation(VC))
wl += [{"brilho": 1.0}] * len(res["verts"])
flare = new_obj("clarao", bm, [M_AMBAR], wl)

# ------------------------------------------------------------------ esconde a pele sob o vidro (faces do corpo)
bmB = bmesh.new(); bmB.from_mesh(me); bmB.faces.ensure_lookup_table()
kill = {F["i"] for F in gF} | {F["i"] for F in gfF}
bmesh.ops.delete(bmB, geom=[bmB.faces[i] for i in kill], context="FACES_ONLY")
bmB.to_mesh(me); bmB.free()

for o in bpy.data.objects:
    if o.type == "MESH":
        o.data.update()
print("PECAS", sorted(o.name for o in bpy.data.objects if o.type == "MESH"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "geo.blend")
print("GEAR OK")
