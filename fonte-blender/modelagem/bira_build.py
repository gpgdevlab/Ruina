"""Bira, o capoeirista: geometria + rig + pesos. Gera out/bira_geo.blend"""
import sys, bpy, bmesh, math, random
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector, noise, Matrix
random.seed(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
 (T+"universal-male-young-averagemuscle-minweight.target.gz", 0.25),
 (T+"universal-male-young-maxmuscle-minweight.target.gz", 0.45),
 (T+"universal-male-young-maxmuscle-averageweight.target.gz", 0.30),
 (T+"african-male-young.target.gz", 0.9), (T+"caucasian-male-young.target.gz", 0.1),
 (T+"height/male-young-maxmuscle-averageweight-maxheight.target.gz", 0.05),
 (T+"proportions/male-young-maxmuscle-averageweight-idealproportions.target.gz", 1.0),
 ("torso/torso-vshape-incr.target.gz", 0.7), ("torso/torso-muscle-pectoral-incr.target.gz", 0.5),
 ("torso/torso-muscle-dorsi-incr.target.gz", 0.6), ("torso/measure-waist-circ-decr.target.gz", 0.4),
 ("torso/measure-napetowaist-dist-decr.target.gz", 0.5), ("torso/measure-shoulder-dist-incr.target.gz", 0.3),
 ("arms/l-upperarm-muscle-incr.target.gz", 0.7), ("arms/r-upperarm-muscle-incr.target.gz", 0.7),
 ("arms/l-lowerarm-muscle-incr.target.gz", 0.6), ("arms/r-lowerarm-muscle-incr.target.gz", 0.6),
 ("arms/l-upperarm-shoulder-muscle-incr.target.gz", 0.6), ("arms/r-upperarm-shoulder-muscle-incr.target.gz", 0.6),
 ("legs/l-lowerleg-muscle-incr.target.gz", 0.5), ("legs/r-lowerleg-muscle-incr.target.gz", 0.5),
 ("legs/l-upperleg-muscle-incr.target.gz", 0.6), ("legs/r-upperleg-muscle-incr.target.gz", 0.6),
 ("neck/measure-neck-circ-incr.target.gz", 0.5),
 ("head/head-square.target.gz", 0.35), ("head/head-age-decr.target.gz", 0.2),
])
# pés no chão
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0  # (y do MH vira z)

def jc(name): return L.joint_center(verts, faces, name)
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
for p in body.data.polygons: p.use_smooth = True

# ---------------- CALÇA (abadá) a partir do helper-tights ----------------
pelvis_z = jc("joint-pelvis").z
waist_z = pelvis_z + 0.075
ankle_z = jc("joint-l-ankle").z
knee_z = jc("joint-l-knee").z
hem_z = ankle_z + 0.05
pants = L.build_mesh("Pants", verts, uvs, faces, {"helper-tights"})
bm = bmesh.new(); bm.from_mesh(pants.data)
bm.verts.ensure_lookup_table()
orig_layer = bm.verts.layers.int.new("mh_index")
for v in bm.verts: v[orig_layer] = v.index
kill = [f for f in bm.faces if any(v.co.z > waist_z or v.co.z < hem_z for v in f.verts)]
bmesh.ops.delete(bm, geom=kill, context="FACES_ONLY")
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.normal_update()
def loose(z):
    # folga da calça por altura: justa no quadril, solta na canela
    t = max(0.0, min(1.0, (knee_z + 0.15 - z) / (knee_z + 0.15 - hem_z)))
    return 0.010 + 0.028 * (t ** 1.4) + (0.008 if z > knee_z + 0.12 else 0.0) * (1 - abs(z - (pelvis_z - 0.12)) / 0.2 if abs(z - (pelvis_z - 0.12)) < 0.2 else 0)
orig = {v: v.co.copy() for v in bm.verts}
for v in bm.verts:
    n = v.normal.copy(); n.z *= 0.3; n.normalize()
    v.co = orig[v] + n * loose(orig[v].z)
bm.to_mesh(pants.data); bm.free()
for p in pants.data.polygons: p.use_smooth = True
pants_map = {d.value: i for i, d in enumerate(pants.data.attributes["mh_index"].data)}

# ---------------- OLHOS ----------------
eyes = []
for side in ("l", "r"):
    c = jc(f"joint-{side}-eye")
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=0.0122, location=c)
    e = bpy.context.object; e.name = f"Eye_{side}"
    e.rotation_euler = (math.radians(90), 0, 0)  # polo apontando pra frente (-Y)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    for p in e.data.polygons: p.use_smooth = True
    eyes.append(e)

# ---------------- CABELO: twists no alto da cabeça ----------------
head_c = jc("joint-head"); top = jc("joint-head-2")
hair_ids = sorted({i for g, vi, _ in faces if g == "helper-hair" for i in vi})
hp = [Vector(L.conv(*verts[i])) for i in hair_ids]
cen = sum(hp, Vector()) / len(hp)
hb = bmesh.new()
def twist(root, d, length, rad, outw=Vector((0,0,0))):
    segs, ring = 9, 8
    side = d.cross(Vector((0, 0, 1))); side = side.normalized() if side.length > 1e-3 else Vector((1, 0, 0))
    up = side.cross(d).normalized()
    pts = []
    p = root.copy(); dd = d.copy()
    for s in range(segs + 1):
        pts.append((p.copy(), dd.copy()))
        dd = (dd + (outw * 0.10 + Vector((0, 0.10, -0.06))) * (1.0 / segs)).normalized()  # cai pra fora e pra trás
        p = p + dd * (length / segs)
    rings = []
    ph = random.random() * 6.28
    for s, (pc, dc) in enumerate(pts):
        t = s / segs
        r = rad * (1.0 - 0.55 * t ** 2) * (1.0 + 0.15 * math.sin(t * 3.0))
        sd = dc.cross(up).normalized(); upd = sd.cross(dc).normalized()
        ringv = []
        for k in range(ring):
            a = k / ring * 2 * math.pi
            lobe = 1.0 + 0.30 * math.cos(2 * (a - ph - t * 9.0))
            off = (sd * math.cos(a) + upd * math.sin(a)) * r * lobe
            ringv.append(hb.verts.new(pc + off))
        rings.append(ringv)
    for s in range(segs):
        for k in range(ring):
            a, b = rings[s][k], rings[s][(k + 1) % ring]
            c, d2 = rings[s + 1][(k + 1) % ring], rings[s + 1][k]
            hb.faces.new((a, b, c, d2))
    tip = hb.verts.new(pts[-1][0] + pts[-1][1] * rad * 0.6)
    for k in range(ring):
        hb.faces.new((rings[-1][k], rings[-1][(k + 1) % ring], tip))
# pontos de raiz: amostra o couro cabeludo (vértices do corpo perto do topo)
bodyv = [body.data.vertices[i].co for i in range(len(verts))]
scalp = []
_eye = jc("joint-l-eye")
for g, vi, _ in faces:
    if g != "body": continue
    for i in vi:
        co = Vector(L.conv(*verts[i]))
        rel = co - head_c
        eye = _eye
        if rel.length < 0.2 and co.z > eye.z + 0.05 and (co.y > eye.y + 0.035 or co.z > eye.z + 0.088):
            scalp.append(i)
scalp = sorted(set(scalp))
random.shuffle(scalp)
roots = []
for i in scalp:
    co = Vector(L.conv(*verts[i]))
    if all((co - r).length > 0.0088 for r in roots): roots.append(co)
bme = bmesh.new(); bme.from_mesh(body.data); bme.verts.ensure_lookup_table(); bme.normal_update()
nrm = {}
for v in bme.verts: nrm[v.index] = v.normal.copy()
bme.free()
kd = __import__("mathutils").kdtree.KDTree(len(scalp))
for k, i in enumerate(scalp): kd.insert(Vector(L.conv(*verts[i])), i)
kd.balance()
for r in roots:
    _, i, _ = kd.find(r)
    n = nrm[i]
    rel = r - head_c
    d = (n * 0.45 + Vector((0, 0.12, 0.6))).normalized()
    hz = (r.z - head_c.z)
    ow = Vector((rel.x, rel.y, 0)); ow = ow.normalized() if ow.length > 1e-4 else Vector((0,0,0))
    length = 0.028 + 0.03 * min(1, max(0, (hz - 0.06) / 0.07)) + random.uniform(-0.004, 0.008)
    twist(r - n * 0.005, d, length, 0.0056 + random.uniform(-0.0006, 0.0008), ow)
hm = bpy.data.meshes.new("Hair"); hb.to_mesh(hm); hb.free()
hair = bpy.data.objects.new("Hair", hm); bpy.context.scene.collection.objects.link(hair)
for p in hm.polygons: p.use_smooth = True
print("twists", len(roots))

# ---------------- CORDA (cinto trançado de 3 fios) ----------------
bmp = bmesh.new(); bmp.from_mesh(pants.data); bmp.verts.ensure_lookup_table()
topv = [v.co.copy() for v in bmp.verts if v.co.z > waist_z - 0.012]
bmp.free()
cz = sum(p.z for p in topv) / len(topv) - 0.02
cx = sum(p.x for p in topv) / len(topv); cy = sum(p.y for p in topv) / len(topv)
# raio por ângulo a partir dos vértices do topo da calça
def radius_at(a):
    best = []
    for p in topv:
        ang = math.atan2(p.y - cy, p.x - cx)
        dd = abs((ang - a + math.pi) % (2 * math.pi) - math.pi)
        if dd < 0.25: best.append(math.hypot(p.x - cx, p.y - cy))
    return (max(best) if best else 0.15) + 0.011
path = []
N = 64
for k in range(N + 1):
    a = k / N * 2 * math.pi
    r = radius_at(a)
    path.append(Vector((cx + r * math.cos(a), cy + r * math.sin(a), cz)))
# pontas penduradas do nó (do lado esquerdo-frente)
ka = -math.pi * 0.62
kr = radius_at(ka)
knot = Vector((cx + kr * math.cos(ka), cy + kr * math.sin(ka), cz))
def end_path(sgn, L):
    pts = []
    for k in range(14):
        t = k / 13
        pts.append(knot + Vector((sgn * 0.02 * t + 0.01 * math.sin(t * 3), -0.03 * math.sin(t * 1.6) - 0.012, -L * t)))
    return pts
rb = bmesh.new()
def rope(pts, rad, strands=3, closed=False, twist_turns=None):
    # cada fio é um tubo enrolado em hélice em volta do caminho
    total = sum((pts[i + 1] - pts[i]).length for i in range(len(pts) - 1))
    # reamostra
    dense = []
    step = 0.004
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        n = max(1, int((b - a).length / step))
        for j in range(n): dense.append(a.lerp(b, j / n))
    dense.append(pts[-1])
    acc = 0.0
    frames = []
    for i, p in enumerate(dense):
        t = (dense[min(i + 1, len(dense) - 1)] - dense[max(i - 1, 0)]).normalized()
        u = t.cross(Vector((0, 0, 1)));
        if u.length < 1e-3: u = t.cross(Vector((1, 0, 0)))
        u.normalize(); w = t.cross(u).normalized()
        if i: acc += (p - dense[i - 1]).length
        frames.append((p, t, u, w, acc))
    pitch = rad * 9.0
    sr = rad * 0.55
    for s in range(strands):
        rings = []
        for (p, t, u, w, acc) in frames:
            a0 = acc / pitch * 2 * math.pi + s * 2 * math.pi / strands
            c = p + (u * math.cos(a0) + w * math.sin(a0)) * rad * 0.5
            # anel do fio
            ring = []
            for k in range(6):
                b = k / 6 * 2 * math.pi
                ring.append(rb.verts.new(c + (u * math.cos(b) + w * math.sin(b)) * sr))
            rings.append(ring)
        for i in range(len(rings) - 1):
            for k in range(6):
                rb.faces.new((rings[i][k], rings[i][(k + 1) % 6], rings[i + 1][(k + 1) % 6], rings[i + 1][k]))
rope(path, 0.0085)
for sgn, Ln in ((1, 0.30), (-1, 0.26)):
    ep = end_path(sgn, Ln)
    rope(ep, 0.0080)
    # franja (fios soltos) na ponta
    tipp = ep[-1]
    for f in range(9):
        a = f / 9 * 2 * math.pi
        st = tipp + Vector((math.cos(a), math.sin(a), 0)) * 0.004
        fr = [st + Vector((math.cos(a) * 0.006 * t, math.sin(a) * 0.006 * t, -0.055 * t - random.uniform(0, 0.01) * t)) for t in (0, 0.33, 0.66, 1)]
        rope(fr, 0.0028, strands=1)
# nó: um "bolo" de voltas
for k in range(3):
    a = k * 2.1
    loop = [knot + Vector((0.017 * math.cos(a + j / 10 * 6.28), -0.012, 0.017 * math.sin(a + j / 10 * 6.28) * 0.7)) for j in range(11)]
    rope(loop, 0.0075)
cm = bpy.data.meshes.new("Corda"); rb.to_mesh(cm); rb.free()
corda = bpy.data.objects.new("Corda", cm); bpy.context.scene.collection.objects.link(corda)
for p in cm.polygons: p.use_smooth = True


# ---------------- BARRA ENROLADA + COS DA CALÇA ----------------
bmp = bmesh.new(); bmp.from_mesh(pants.data); bmp.verts.ensure_lookup_table()
bnd = [v.co.copy() for v in bmp.verts if v.is_boundary]
bmp.free()
def loop_path(pts, close=True):
    c = sum(pts, Vector()) / len(pts)
    pts = sorted(pts, key=lambda p: math.atan2(p.y - c.y, p.x - c.x))
    return pts + ([pts[0]] if close else []), c
rb = bmesh.new()
hem_l = [p for p in bnd if p.z < hem_z + 0.03 and p.x > 0]
hem_r = [p for p in bnd if p.z < hem_z + 0.03 and p.x < 0]
for hem in (hem_l, hem_r):
    pth, c = loop_path(hem)
    pth = [c + (p - c) * 1.06 + Vector((0, 0, 0.004)) for p in pth]
    rope(pth, 0.017, strands=2)   # barra dobrada (2 "rolos")
top = [p for p in bnd if p.z > waist_z - 0.03]
pth, c = loop_path(top)
pth = [c + (p - c) * 1.02 for p in pth]
rope(pth, 0.019, strands=2)
cm2 = bpy.data.meshes.new("PantsTrim"); rb.to_mesh(cm2); rb.free()
trim = bpy.data.objects.new("PantsTrim", cm2); bpy.context.scene.collection.objects.link(trim)
for p in cm2.polygons: p.use_smooth = True

# ---------------- GUIA (colar de contas) ----------------
neck = jc("joint-neck"); sp4 = jc("joint-spine-1") if False else jc("joint-spine-3")
bb = bmesh.new()
bead_l = bb.verts.layers.float.new("bead")
nb = 84
for k in range(nb):
    a = k / nb * 2 * math.pi - math.pi / 2  # começa na frente
    # anel em volta da base do pescoço, caindo em "U" no peito
    front = max(0.0, -math.sin(a + math.pi))  # 1 na frente (y negativo)
    fy = math.sin(a)
    r = 0.075
    p = Vector((neck.x + r * 1.05 * math.cos(a), neck.y + r * 1.0 * math.sin(a) + 0.005, neck.z - 0.055))
    drop = max(0.0, -math.sin(a)) ** 2.2
    p.z -= drop * 0.10
    p.y -= drop * 0.035
    col = 0 if k % 6 in (0, 1, 2, 3) else 1
    rr = 0.0055 if col == 0 else 0.0062
    res = bmesh.ops.create_icosphere(bb, subdivisions=2, radius=rr, matrix=Matrix.Translation(p))
    for v in res["verts"]: v[bead_l] = col
from mathutils.bvhtree import BVHTree
_bmb = bmesh.new(); _bmb.from_mesh(body.data); _tree = BVHTree.FromBMesh(_bmb)
bb.verts.ensure_lookup_table()
# agrupa por conta (cada icosfera tem 42 verts) e empurra pra fora da pele
for k in range(0, len(bb.verts), 42):
    vs = bb.verts[k:k+42]
    c = sum((v.co for v in vs), Vector()) / 42
    loc, nrm_, _, _ = _tree.find_nearest(c)
    target = loc + nrm_ * 0.0065
    for v in vs: v.co += target - c
_bmb.free()
gm = bpy.data.meshes.new("Guia"); bb.to_mesh(gm); bb.free()
guia = bpy.data.objects.new("Guia", gm); bpy.context.scene.collection.objects.link(guia)
for p in gm.polygons: p.use_smooth = True

# ---------------- FITAS no pulso ----------------
fb = bmesh.new()
for side, n_f in (("l", 3), ("r", 1)):
    hc = jc(f"joint-{side}-hand"); ec = jc(f"joint-{side}-elbow")
    axis = (hc - ec).normalized()
    u = axis.cross(Vector((0, 1, 0))).normalized(); w = axis.cross(u).normalized()
    for k in range(n_f):
        c = hc - axis * (0.035 + k * 0.012)
        rad = 0.030 + 0.0015 * k
        pts = [c + (u * math.cos(t / 24 * 6.283) + w * math.sin(t / 24 * 6.283) * 0.82) * rad for t in range(25)]
        ring = []
        for i, p in enumerate(pts[:-1]):
            q = [fb.verts.new(p - axis * 0.0035), fb.verts.new(p + axis * 0.0035)]
            ring.append(q)
        for i in range(len(ring)):
            a, b = ring[i], ring[(i + 1) % len(ring)]
            fb.faces.new((a[0], b[0], b[1], a[1]))
fm = bpy.data.meshes.new("Fitas"); fb.to_mesh(fm); fb.free()
fitas = bpy.data.objects.new("Fitas", fm); bpy.context.scene.collection.objects.link(fitas)
sol = fitas.modifiers.new("s", "SOLIDIFY"); sol.thickness = 0.0015
bpy.context.view_layer.objects.active = fitas; bpy.ops.object.modifier_apply(modifier="s")

# ---------------- PESOS ----------------
L.apply_weights(body, arm); L.apply_weights(pants, arm, index_map=pants_map)
for ob, bone in ((hair, "head"), (eyes[0], "head"), (eyes[1], "head")):
    vg = ob.vertex_groups.new(name=bone); vg.add(list(range(len(ob.data.vertices))), 1.0, "REPLACE")
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = arm; ob.parent = arm
def transfer(ob, src, mapping="NEAREST"):
    dt = ob.modifiers.new("dt", "DATA_TRANSFER"); dt.object = src
    dt.use_vert_data = True; dt.data_types_verts = {"VGROUP_WEIGHTS"}; dt.vert_mapping = mapping
    dt.layers_vgroup_select_src = "ALL"; dt.layers_vgroup_select_dst = "NAME"
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.datalayout_transfer(modifier="dt")
    bpy.ops.object.modifier_apply(modifier="dt")
    m = ob.modifiers.new("Armature", "ARMATURE"); m.object = arm; ob.parent = arm
transfer(corda, pants); transfer(trim, pants)
transfer(guia, body, "POLYINTERP_NEAREST"); transfer(fitas, body, "POLYINTERP_NEAREST")
# colar: suaviza pra não esticar conta por conta
# ---------------- DOBRAS DA CALÇA ----------------
bpy.context.view_layer.objects.active = pants
sub = pants.modifiers.new("Sub", "SUBSURF"); sub.levels = 2
pants.modifiers.move(len(pants.modifiers) - 1, 0)
bpy.ops.object.modifier_apply(modifier="Sub")
bm = bmesh.new(); bm.from_mesh(pants.data); bm.normal_update()
for v in bm.verts:
    p = v.co; lx = 0.11 if p.x > 0 else -0.11
    th = math.atan2(p.y, p.x - lx)
    t_low = max(0.0, min(1.0, (knee_z + 0.05 - p.z) / (knee_z + 0.05 - hem_z)))
    knee = math.exp(-((p.z - knee_z) / 0.05) ** 2) * (1 if p.y > 0 else 0.5)
    crotch = math.exp(-((p.z - (pelvis_z - 0.14)) / 0.06) ** 2)
    n1 = noise.noise(Vector((p.x * 25, p.y * 25, p.z * 6)))
    vert_folds = math.sin(th * 6 + n1 * 2.5 + p.z * 8) * (0.003 + 0.006 * t_low)
    bunch = math.sin(p.z * 140 + n1 * 3 + th) * 0.0035 * max(0, t_low - 0.55) / 0.45
    knee_c = math.sin(p.z * 160 + th * 2) * 0.0025 * knee
    cr = math.sin(th * 3 + p.z * 60) * 0.003 * crotch
    v.co = p + v.normal * (vert_folds + bunch + knee_c + cr)
bm.to_mesh(pants.data); bm.free()
# remove vértices soltos do corpo (helpers)
for ob in (body,):
    bm = bmesh.new(); bm.from_mesh(ob.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.to_mesh(ob.data); bm.free()
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/bira_geo.blend")
print("OK", {o.name: len(o.data.polygons) for o in bpy.data.objects if o.type == "MESH"})
