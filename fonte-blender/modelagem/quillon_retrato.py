"""Retratos pixel do QUILLON no mesmo estilo dos sprites (passes AOV + pixelB_style com pxchar_quillon), enquadramento
igual aos de ysolde/morrowen: 96/64 = busto 3/4 olhando para a direita, 32/24 = cabeça.
uso: /home/ruina/bvenv/bin/python quillon_retrato.py [-- acao frame]"""
import sys, os, json
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
import pixel_render as PR
import pixelB_style as ST
import pxchar_quillon as QX
a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
acao = a[0] if a else "idle"; frame = int(a[1]) if len(a) > 1 else 1
OUT = "/home/ruina/pdm/assets/retratos/"; TMP = "/home/ruina/work/out/quillon/retrato/"
os.makedirs(TMP, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/quillon/anim.blend")
arm = bpy.data.objects["quillon"]; QX.prep(arm, S)
S.CAM_YAW = 32.0; S.CAM_PITCH = 4.0
meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.parent == arm]
opt = dict(ss=4, threads=2)
cam, fo, matnames, luz = PR.setup_scene(opt, meshes)
sc = bpy.context.scene
sc.render.use_border = False
act = bpy.data.actions[acao]; arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
sc.frame_set(frame)
from mathutils import Matrix
import math
# só para o retrato: a cabeça vira ~28° para a câmera (rosto em 3/4, como nos retratos existentes)
pbh = arm.pose.bones["head"]; hh = pbh.head.copy()
arm.animation_data.action = None
pbh.matrix = Matrix.Translation(hh) @ Matrix.Rotation(math.radians(-28), 4, "Z") @ Matrix.Translation(-hh) @ pbh.matrix
bpy.context.view_layer.update()
d, right, up = S.view_dirs()
P = arm.pose.bones
head = arm.matrix_world @ P["head"].head
cfg = ST.config("quillon")
fo.directory = TMP + "tmp/"; os.makedirs(fo.directory, exist_ok=True)
for n, side, cen in ((96, 0.72, head + up * -0.08 + right * 0.02), (64, 0.72, head + up * -0.08 + right * 0.02),
                     (32, 0.40, head + up * 0.075 + right * -0.01), (24, 0.40, head + up * 0.075 + right * -0.01)):
    cam.data.ortho_scale = side
    cam.location = cen - d * 15
    sc.render.resolution_x = sc.render.resolution_y = n * 4
    for f in os.listdir(fo.directory): os.remove(fo.directory + f)
    fo.file_name = "r_"
    bpy.ops.render.render(write_still=False)
    Pp = {}
    for nm, st, _ in PR.PASSES:
        fn = [x for x in os.listdir(fo.directory) if nm in x][0]
        Pp[nm] = S.load_exr(fo.directory + fn, 4)
    raw = dict(alpha=(Pp["rgba"][..., 3] > 0.5), z=Pp["zdep"][..., 0].astype(np.float32),
               alb=Pp["albd"][..., :3].astype(np.float16), emi=Pp["emis"][..., :3].astype(np.float16),
               nrm=Pp["nrmx"][..., :3].astype(np.float16), mat=np.rint(Pp["matx"][..., 0]).astype(np.uint8),
               ss=np.int32(4), matnames=np.array(matnames), luz=json.dumps(luz), org=np.array([0, 0], np.int32))
    rgba = ST.stylize(raw, cfg)
    # borda de baixo do recorte fica aberta (sem contorno), como nos retratos existentes
    ST.save_png(OUT + "quillon_%d.png" % n, rgba)
    print("RETRATO", n, rgba.shape)
