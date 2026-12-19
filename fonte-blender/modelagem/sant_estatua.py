"""Estátua guardiã de pedra a partir da malha MakeHuman (CC0): figura encapuzada de manto, mãos
apoiadas no pomo de uma espada fincada no chão. Sem rosto (capuz escuro com olhos de brilho arcano)."""
import bpy, bmesh, math, random, sys
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as Lm
from mathutils import Vector, Matrix, noise

def _corpo():
    verts, uvs, faces = Lm.read_obj()
    T = "macrodetails/"
    Lm.apply_targets(verts, [
        (T + "universal-male-young-maxmuscle-averageweight.target.gz", 0.6),
        (T + "universal-male-young-averagemuscle-averageweight.target.gz", 0.4),
        (T + "proportions/male-young-maxmuscle-averageweight-idealproportions.target.gz", 1.0),
        ("torso/torso-vshape-incr.target.gz", 0.5), ("torso/measure-shoulder-dist-incr.target.gz", 0.4)])
    minz = min(Lm.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
    for v in verts: v[1] -= minz * 10.0
    return verts, uvs, faces

def construir(nome, variante=0, seed=1):
    rnd = random.Random(seed)
    sc = bpy.context.scene
    verts, uvs, faces = _corpo()
    jc = lambda n: Lm.joint_center(verts, faces, n)
    body = Lm.build_mesh(nome + "_body", verts, uvs, faces, {"body"})
    saia = Lm.build_mesh(nome + "_saia", verts, uvs, faces, {"helper-skirt"})
    arm = Lm.build_rig(verts, faces)
    Lm.apply_weights(body, arm); Lm.apply_weights(saia, arm)
    neck_z = jc("joint-neck").z if any(g == "joint-neck" for g, _, _ in faces) else jc("joint-head").z - 0.05
    head = jc("joint-head"); top = jc("joint-head-2")
    sh_l = jc("joint-l-shoulder"); sh_r = jc("joint-r-shoulder")
    pelvis = jc("joint-pelvis")
    # mãos no pomo da espada, à frente da barriga
    pomo = Vector((0.0, -0.3, pelvis.z + 0.12))
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode="POSE")
    for side, sx in (("l", 1), ("r", -1)):
        tgt = bpy.data.objects.new("ik_" + side, None); sc.collection.objects.link(tgt)
        sh = sh_l if side == "l" else sh_r
        tgt.location = pomo + Vector((0.045 * (1 if sh.x > 0 else -1), 0.0, 0.03 if side == "l" else -0.05))
        pole = bpy.data.objects.new("pole_" + side, None); sc.collection.objects.link(pole)
        pole.location = Vector((sh.x * 2.6, 0.35, sh.z - 0.35))
        c = arm.pose.bones["lowerarm_" + side].constraints.new("IK")
        c.target = tgt; c.pole_target = pole; c.chain_count = 2; c.pole_angle = math.radians(-90)
        # mão segue alinhada pra baixo/frente
        hb = arm.pose.bones["hand_" + side]; hb.rotation_mode = "XYZ"
        for f in ("index", "middle", "ring", "pinky"):
            for k in ("01", "02", "03"):
                pb = arm.pose.bones[f"{f}_{k}_{side}"]; pb.rotation_mode = "XYZ"; pb.rotation_euler = (math.radians(70), 0, 0)
    # cabeça levemente baixa, em vigília
    hb = arm.pose.bones["head"]; hb.rotation_mode = "XYZ"; hb.rotation_euler = (math.radians(14), 0, 0)
    bpy.ops.object.mode_set(mode="OBJECT")
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    bm = bmesh.new()
    for ob in (body,):
        bm.from_object(ob, dg)
    # tira cabeça (vai sob o capuz) e pés/pernas (sob o manto)
    hz = head.z - 0.04
    kill = [f for f in bm.faces if f.calc_center_median().z > hz or f.calc_center_median().z < pelvis.z - 0.05]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    # roupa: tronco vira uma couraça lisa, braços ganham mangas (suaviza e infla)
    tronco = [v for v in bm.verts if pelvis.z - 0.05 < v.co.z < neck_z and abs(v.co.x) < abs(sh_l.x) * 0.85]
    for _ in range(8):
        bmesh.ops.smooth_vert(bm, verts=tronco, factor=0.6, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * (0.035 if v in set(tronco) else 0.016)
    # manto (saia) alargado até o chão
    bs = bmesh.new(); bs.from_object(saia, dg)
    zs = [v.co.z for v in bs.verts]; ztop, zbot = max(zs), min(zs)
    for v in bs.verts:
        t = (ztop - v.co.z) / max(1e-4, ztop - zbot)
        rad = Vector((v.co.x, v.co.y - 0.0, 0))
        dirr = rad.normalized() if rad.length > 1e-5 else Vector((1, 0, 0))
        ang = math.atan2(v.co.x, v.co.y)
        dobra = 0.025 * math.sin(ang * 9 + t * 1.5) * t
        v.co += dirr * (0.02 + 0.16 * t ** 1.6 + dobra)
        if t > 0.6: v.co.z = v.co.z - (v.co.z - 0.0) * ((t - 0.6) / 0.4) ** 1.2  # escorre até o chão
    me = bpy.data.meshes.new("tmp"); bs.to_mesh(me); bs.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    # capuz: casca da cabeça pra fora, alongada atrás, abertura na frente
    bh = bmesh.new(); bh.from_object(body, dg)
    bmesh.ops.delete(bh, geom=[f for f in bh.faces if f.calc_center_median().z < neck_z - 0.04], context="FACES")
    bmesh.ops.delete(bh, geom=[v for v in bh.verts if not v.link_faces], context="VERTS")
    bh.normal_update()
    hc = sum((v.co for v in bh.verts), Vector()) / len(bh.verts)
    for v in bh.verts:
        d = v.co - hc
        out = 0.045 + max(0.0, d.y) * 0.6 + max(0.0, d.z) * 0.15
        v.co += v.normal * out
        if v.co.z < neck_z + 0.02: v.co += Vector((d.x, 0, 0)).normalized() * 0.05 if abs(d.x) > 1e-4 else Vector()
    face_kill = [f for f in bh.faces if f.normal.y < -0.45 and hc.z - 0.11 < f.calc_center_median().z < hc.z + 0.07]
    bmesh.ops.delete(bh, geom=face_kill, context="FACES")
    me = bpy.data.meshes.new("tmp"); bh.to_mesh(me); bh.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    # escuro dentro do capuz (objeto à parte, material próprio)
    bi = bmesh.new()
    bmesh.ops.create_uvsphere(bi, u_segments=16, v_segments=10, radius=0.1,
                              matrix=Matrix.Translation(hc + Vector((0, 0.02, -0.01))) @ Matrix.Diagonal((0.95, 1.0, 1.15, 1)))
    mi = bpy.data.meshes.new(nome + "_oco"); bi.to_mesh(mi); bi.free()
    oco = bpy.data.objects.new(nome + "_oco", mi); sc.collection.objects.link(oco)
    # ombreiras (cascas sobre os ombros)
    bo = bmesh.new(); bo.from_object(body, dg); bo.normal_update()
    for side in (sh_l, sh_r):
        pass
    bmesh.ops.delete(bo, geom=[v for v in bo.verts if min((v.co - sh_l).length, (v.co - sh_r).length) > 0.16], context="VERTS")
    for v in bo.verts: v.co += v.normal * 0.05
    me = bpy.data.meshes.new("tmp"); bo.to_mesh(me); bo.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    # espada: pomo, cabo, guarda curva e lâmina fincada
    def lathe(prof, seg=12, z0=0.0, cx=0.0, cy=0.0):
        rings = []
        for r, z in prof:
            rings.append([bm.verts.new((cx + r * math.cos(2 * math.pi * i / seg), cy + r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
        for a, b in zip(rings, rings[1:]):
            for i in range(seg):
                j = (i + 1) % seg; bm.faces.new((a[i], a[j], b[j], b[i]))
    px, py, pz = pomo.x, pomo.y - 0.02, pomo.z
    lathe([(0.001, pz + 0.07), (0.035, pz + 0.05), (0.04, pz + 0.02), (0.02, pz - 0.0), (0.017, pz - 0.18), (0.022, pz - 0.2)], 12, cx=px, cy=py)
    gz = pz - 0.2
    bg_ = bmesh.new(); bmesh.ops.create_cube(bg_, size=1.0)
    bmesh.ops.subdivide_edges(bg_, edges=bg_.edges[:], cuts=6, use_grid_fill=True)
    for v in bg_.verts:
        x = v.co.x * 0.36
        v.co = Vector((px + x, py + v.co.y * 0.05, gz + v.co.z * 0.035 + 1.2 * x * x))
    me = bpy.data.meshes.new("tmp"); bg_.to_mesh(me); bg_.free(); bm.from_mesh(me); bpy.data.meshes.remove(me)
    # capa atrás, dos ombros ao chão, com dobras
    cols, rows = 14, 12; grid = []
    for j in range(rows + 1):
        t = j / rows; row = []
        for i in range(cols + 1):
            u = i / cols - 0.5
            wd = 0.42 + 0.45 * t
            x = u * wd
            y = 0.12 + 0.28 * t + 0.035 * math.sin(u * 22 + 1.3) * t + 0.08 * (u * 2) ** 2 * (1 - t)
            z = (sh_l.z + 0.02) * (1 - t) + 0.0 * t
            row.append(bm.verts.new((x, y, z)))
        grid.append(row)
    for j in range(rows):
        for i in range(cols):
            bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i]))
    # lâmina losangular afinando até a ponta no chão
    seg_b = 8; ring = []
    for i in range(seg_b + 1):
        t = i / seg_b; z = gz - 0.01 - t * (gz - 0.01 + 0.05)
        w = 0.05 * (1 - t) ** 0.6 + 0.004; th = 0.012 * (1 - t) + 0.002
        ring.append([bm.verts.new((px + dx, py + dy, z)) for dx, dy in ((w, 0), (0, th), (-w, 0), (0, -th))])
    for a, b in zip(ring, ring[1:]):
        for k in range(4):
            j = (k + 1) % 4; bm.faces.new((a[k], a[j], b[j], b[k]))
    # desgaste: ruído ao longo da normal, lascas
    bm.normal_update()
    off = Vector((seed * 3.1, seed * 1.7, 0))
    for v in bm.verts:
        n = v.normal
        d = 0.006 * noise.noise(v.co * 18 + off) + 0.01 * max(0.0, noise.noise(v.co * 5 + off) - 0.35)
        v.co -= n * d
    me = bpy.data.meshes.new(nome); bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    est = bpy.data.objects.new(nome, me); sc.collection.objects.link(est)
    # olhos arcanos (pontinhos emissivos no fundo do capuz)
    olhos = []
    for s in (-1, 1):
        bo2 = bmesh.new(); bmesh.ops.create_uvsphere(bo2, u_segments=8, v_segments=6, radius=0.007,
                                                       matrix=Matrix.Translation(hc + Vector((s * 0.033, -0.085, 0.0))))
        m2 = bpy.data.meshes.new(nome + "_olho"); bo2.to_mesh(m2); bo2.free()
        o = bpy.data.objects.new(nome + "_olho", m2); sc.collection.objects.link(o); olhos.append(o)
    olhos.append(oco)
    # limpa rig e auxiliares
    for ob in (body, saia, arm):
        bpy.data.objects.remove(ob, do_unlink=True)
    for o in list(bpy.data.objects):
        if o.name.startswith(("ik_", "pole_")): bpy.data.objects.remove(o, do_unlink=True)
    return est, olhos

if __name__ == "__main__":
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    est, olhos = construir("Estatua", 0, 1)
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam")); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = (0.9, -4.2, 1.2); cam.rotation_euler = (math.radians(88), 0, math.radians(12))
    sun = bpy.data.objects.new("Sol", bpy.data.lights.new("Sol", "SUN")); sc.collection.objects.link(sun)
    sun.rotation_euler = Vector((0.452, 0.645, -0.616)).to_track_quat("-Z", "Y").to_euler(); sun.data.energy = 4
    w = bpy.data.worlds.new("W"); sc.world = w; w.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.4
    sc.render.engine = "CYCLES"; sc.cycles.samples = 8; sc.render.threads_mode = "FIXED"; sc.render.threads = 2
    sc.render.resolution_x = 500; sc.render.resolution_y = 700
    sc.render.filepath = "/home/ruina/work/out/santuario/estatua_prev.png"
    bpy.ops.render.render(write_still=True)
