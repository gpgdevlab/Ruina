"""A gaveta do Vigia Oco à parte, girando em 8 poses (o especial Gavetas Soltas). uso: python vigia_gaveta.py <vigia.blend> <gaveta.blend>
Depois: pipeline/pixel_render.py --blend gaveta.blend --actions giro --nopack 1, e python vigia_gaveta.py folha <render> <saída gaveta.json>."""
import sys, os, math, json
if sys.argv[1] == "folha":      # python vigia_gaveta.py folha <pasta do render com raw/meta/frames> <saída gaveta.json>
    import shutil
    from PIL import Image
    r, sai = sys.argv[2:4]; m = json.load(open(r + "/meta/giro.json")); ims = [Image.open(f"{r}/frames/{f}").convert("RGBA") for f in sorted(os.listdir(r + "/frames"))][:8]
    W = max(i.width for i in ims); H = max(i.height for i in ims); Q = []; bb = [i.getbbox() for i in ims]; x = 0
    fo = Image.new("RGBA", (sum(b[2] - b[0] + 2 for b in bb), max(b[3] - b[1] for b in bb) + 2))
    for i, b in zip(ims, bb):
        w, h = b[2] - b[0], b[3] - b[1]; fo.paste(i.crop(b), (x + 1, 1)); Q.append({"pagina": 0, "rect": [x + 1, 1, w, h], "origem": [w // 2, h // 2], "ossos": {}}); x += w + 2
    fo.save(sai[:-5] + "_0.png"); json.dump({"px_por_metro": 63, "fps": 15, "animacoes": {"giro": {"loop": True, "quadros": Q, "chao": "livre"}}}, open(sai, "w"), separators=(",", ":")); print("GAVETA FOLHA OK", fo.size); sys.exit()
import bpy
from mathutils import Matrix, Vector
ent, sai = map(os.path.abspath, sys.argv[1:3]); O = lambda: bpy.data.objects; bpy.ops.wm.open_mainfile(filepath=ent); m = O()["gaveta"]; arm = m.find_armature() or m.parent; cen, fr, up = (Vector(m[k]) for k in ("centro", "eixo", "cima")); la = fr.cross(up)
for o in list(O()):
    if o.type == "MESH" and o != m: O().remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for x in arm.pose.bones: x.matrix_basis.identity(); [x.constraints.remove(c) for c in list(x.constraints)]
A = Matrix((fr, la, up)).transposed(); B0 = Matrix((Vector((0, -1, 0)), Vector((-1, 0, 0)), Vector((0, 0, 1)))).transposed(); b = arm.data.bones["gaveta"]
act = bpy.data.actions.new("giro"); arm.animation_data_create(); arm.animation_data.action = act; pb = arm.pose.bones["gaveta"]; pb.rotation_mode = "QUATERNION"; vira = Matrix.Rotation(math.radians(-34), 3, "Y") @ Matrix.Rotation(math.radians(20), 3, "Z")      # tombada para a câmera: aparecem as folhas de dentro
for i in range(9):
    R = (vira @ Matrix.Rotation(math.radians(45 * i), 3, "X") @ B0 @ A.transposed()).to_4x4(); pb.matrix = Matrix.Translation((0, 0, 1)) @ R @ Matrix.Translation(-cen) @ b.matrix_local; bpy.context.view_layer.update(); pb.scale = (1, 1, 1)
    for p in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(p, frame=1 + 2 * i)
if act.slots: arm.animation_data.action_slot = act.slots[0]
act["chao"] = "livre"; act["origem_zero"] = 1; act.use_fake_user = True; bpy.ops.wm.save_as_mainfile(filepath=sai, compress=True); print("GAVETA OK")
