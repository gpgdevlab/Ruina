"""A lança do Kobar à parte. uso: python kobar_lanca.py <kobar pronto.blend> <sem.blend> <lanca.blend>
sem.blend: o mesmo Kobar de mãos vazias (o jogo troca a folha enquanto a lança está longe). lanca.blend: só a lança: "voo" (do voo reto à queda, de 8 em 8 graus)
e "crava" (ponta no chão, a haste chicoteia até parar). Em "voo" a origem é o meio da haste; em "crava", a ponta."""
import bpy, json, math, sys, os
from mathutils import Matrix, Vector
ent, sem, lan = map(os.path.abspath, sys.argv[1:4]); O = lambda: bpy.data.objects
bpy.ops.wm.open_mainfile(filepath=ent); O().remove(O()["lanca"], do_unlink=True); bpy.ops.wm.save_as_mainfile(filepath=sem, compress=True)
bpy.ops.wm.open_mainfile(filepath=ent); m = O()["lanca"]; arm = m.parent; C = json.loads(arm["pano_cfg"])["lanca"]; d, pa = Vector(C["la"]).normalized(), Vector(C["pa"]); pa = (pa - d * pa.dot(d)).normalized(); b = arm.data.bones["lanca"]; cen = b.head_local.copy()
for o in list(O()):
    if o.type == "MESH" and o != m: O().remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
A = Matrix((d, pa, d.cross(pa))).transposed(); pb = arm.pose.bones["lanca"]; pb.rotation_mode = "QUATERNION"; arm.animation_data_create()
for x in arm.pose.bones: x.matrix_basis.identity()
def acao(nome, ang, ponta):
    act = bpy.data.actions.new(nome); arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    bpy.context.view_layer.update()
    for i, g in [(0, ang[0]), *enumerate(ang)]:      # a primeira pose vai duas vezes: a ação nova só vale depois da primeira conta
        r = math.radians(g); dw = Vector((0, -math.cos(r), math.sin(r))); lado = Vector((-1, 0, 0)); B = Matrix((dw, lado, dw.cross(lado))).transposed(); R = (B @ A.transposed()).to_4x4(); p = Vector((0, 0, 0)) - dw * (C["ponta"] - .10) if ponta else Vector((0, 0, 1))
        pb.matrix = Matrix.Translation(p) @ R @ Matrix.Translation(-cen) @ b.matrix_local; bpy.context.view_layer.update()
        for c in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(c, frame=1 + 2 * i)
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    act["chao"] = "livre"; act["origem_zero"] = 1; act.use_fake_user = True
acao("voo", [4, -4, -12, -20, -28, -36, -44, -52], False); acao("crava", [-52, -61, -45, -56, -50, -52], True); bpy.ops.wm.save_as_mainfile(filepath=lan, compress=True); print("LANCA SOLTA OK")
