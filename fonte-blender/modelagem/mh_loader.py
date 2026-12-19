"""Loader próprio da base MakeHuman (só lê arquivos de dados: base.obj, targets, rig/weights json)."""
import bpy, gzip, json, os
from mathutils import Vector, Matrix, Euler

DATA = "/home/ruina/src/mpfb2/src/mpfb/data"

def conv(x, y, z):
    # MakeHuman: Y-up, decímetros -> Blender: Z-up, metros
    return (x * 0.1, -z * 0.1, y * 0.1)

def read_obj():
    verts, uvs, faces = [], [], []
    group = None
    with open(os.path.join(DATA, "3dobjs/base.obj")) as f:
        for line in f:
            if line.startswith("v "):
                _, x, y, z = line.split()[:4]
                verts.append([float(x), float(y), float(z)])
            elif line.startswith("vt "):
                p = line.split(); uvs.append((float(p[1]), float(p[2])))
            elif line.startswith("g "):
                group = line.split()[1]
            elif line.startswith("f "):
                vi, ti = [], []
                for tok in line.split()[1:]:
                    a = tok.split("/")
                    vi.append(int(a[0]) - 1)
                    ti.append(int(a[1]) - 1 if len(a) > 1 and a[1] else -1)
                faces.append((group, vi, ti))
    return verts, uvs, faces

def apply_targets(verts, targets):
    for rel, w in targets:
        with gzip.open(os.path.join(DATA, "targets", rel), "rt") as f:
            for line in f:
                p = line.split()
                if len(p) < 4: continue
                i = int(p[0]); v = verts[i]
                v[0] += float(p[1]) * w; v[1] += float(p[2]) * w; v[2] += float(p[3]) * w

def joint_center(verts, faces, cube):
    ids = set()
    for g, vi, _ in faces:
        if g == cube: ids.update(vi)
    acc = Vector()
    for i in ids: acc += Vector(conv(*verts[i]))
    return acc / len(ids)

def build_mesh(name, verts, uvs, faces, groups):
    """Cria objeto com TODOS os vértices (índices iguais ao obj) e só as faces dos grupos pedidos."""
    sel = [(vi, ti) for g, vi, ti in faces if g in groups]
    me = bpy.data.meshes.new(name)
    me.from_pydata([conv(*v) for v in verts], [], [vi for vi, _ in sel])
    uvl = me.uv_layers.new(name="UVMap")
    k = 0
    for poly, (vi, ti) in zip(me.polygons, sel):
        for li, t in zip(poly.loop_indices, ti):
            if t >= 0: uvl.data[li].uv = uvs[t]
    me.update()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return ob

def build_rig(verts, faces, rig_name="game_engine", tpose=True):
    rig = json.load(open(os.path.join(DATA, f"rigs/standard/rig.{rig_name}.json")))
    vv = [Vector(conv(*v)) for v in verts]
    def pos(spec):
        if spec["strategy"] == "CUBE":
            return joint_center(verts, faces, spec["cube_name"])
        ids = spec["vertex_indices"]
        return sum((vv[i] for i in ids), Vector()) / len(ids)
    arm = bpy.data.armatures.new("Armature")
    ob = bpy.data.objects.new("Armature", arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for bname, b in rig.items():
        eb = arm.edit_bones.new(bname)
        eb.head = pos(b["head"]); eb.tail = pos(b["tail"])
        if (eb.tail - eb.head).length < 1e-4: eb.tail = eb.head + Vector((0, 0, 0.02))
        eb.roll = b.get("roll", 0)
    for bname, b in rig.items():
        if b.get("parent"):
            arm.edit_bones[bname].parent = arm.edit_bones[b["parent"]]
            arm.edit_bones[bname].use_connect = b.get("use_connect", False)
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob

def apply_weights(mesh_ob, arm_ob, rig_name="game_engine", index_map=None):
    """index_map: índice original do MH -> índice no mesh (quando vértices foram apagados)."""
    w = json.load(open(os.path.join(DATA, f"rigs/standard/weights.{rig_name}.json")))["weights"]
    for bname, lst in w.items():
        vg = mesh_ob.vertex_groups.new(name=bname)
        for vi, wt in lst:
            if index_map is not None:
                vi = index_map.get(vi)
                if vi is None: continue
            vg.add([vi], wt, "REPLACE")
    mod = mesh_ob.modifiers.new("Armature", "ARMATURE"); mod.object = arm_ob
    mesh_ob.parent = arm_ob

def tpose_as_rest(arm_ob, meshes, rig_name="game_engine"):
    p = json.load(open(os.path.join(DATA, f"poses/{rig_name}_fk/t-pose.json")))
    for bname, rot in p["bone_rotations"].items():
        pb = arm_ob.pose.bones[bname]; pb.rotation_mode = "XYZ"; pb.rotation_euler = rot
    bpy.context.view_layer.update()
    # aplica pose nos meshes e vira rest pose
    for m in meshes:
        bpy.context.view_layer.objects.active = m
        for mod in m.modifiers:
            if mod.type == "ARMATURE":
                name = mod.name
                bpy.ops.object.modifier_apply_as_shapekey if False else None
                bpy.ops.object.modifier_copy(modifier=name)
                bpy.ops.object.modifier_apply(modifier=name)
                break
    bpy.context.view_layer.objects.active = arm_ob
    bpy.ops.object.mode_set(mode="POSE")
    bpy.ops.pose.armature_apply(selected=False)
    bpy.ops.object.mode_set(mode="OBJECT")
