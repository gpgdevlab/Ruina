"""Retratos pixel da CALYX (24/32 = cabeça, 64/96 = busto) com o MESMO estilo dos sprites (passes AOV do
pixel_render.py + estilo cel do pixelB_style.py com as rampas do pxchar_calyx.py), em 3/4 olhando para a direita.
uso: /home/ruina/bvenv/bin/python calyx_retrato.py -- [acao frame]
Saída: /home/ruina/pdm/assets/retratos/calyx_{24,32,64,96}.png e prévia em out/calyx/retratos.png"""
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
import pixel_render as PR
import pixelB_style as ST

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ACAO = a[0] if a else "special"
FRAME = int(a[1]) if len(a) > 1 else 11
OUT = "/home/ruina/pdm/assets/retratos/"
TMP = "/home/ruina/work/out/calyx/retrato_tmp/"
os.makedirs(TMP, exist_ok=True)
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/calyx/anim.blend")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for o in bpy.data.objects:
    if o.type == "MESH" and o.parent == arm: o.hide_render = False
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm]
S.CAM_YAW = 36.0; S.CAM_PITCH = 4.0
opt = dict(ss=4, threads=2)
cam, fo, matnames, luz = PR.setup_scene(opt, meshes)
fo.directory = TMP
sc = bpy.context.scene
act = bpy.data.actions[ACAO]
arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
sc.frame_set(FRAME)
d, right, up = S.view_dirs()
P = arm.pose.bones
head = arm.matrix_world @ P["head"].head
cfg = ST.config("calyx")
from PIL import Image
res = {}
for n, H, du, dr in ((96, 0.80, -0.13, -0.02), (64, 0.80, -0.13, -0.02), (32, 0.36, 0.05, -0.01), (24, 0.36, 0.05, -0.01)):
    cen = head + up * du + right * dr
    cam.data.ortho_scale = H
    cam.location = cen - d * 15
    sc.render.resolution_x = sc.render.resolution_y = n * 4
    sc.render.use_border = False
    for fn in os.listdir(TMP): os.remove(TMP + fn)
    fo.file_name = "r_"
    bpy.ops.render.render(write_still=False)
    Pp = {}
    for nm, st, _ in PR.PASSES:
        fn = [x for x in os.listdir(TMP) if nm in x][0]
        Pp[nm] = S.load_exr(TMP + fn, 4)
    raw = dict(alpha=(Pp["rgba"][..., 3] > 0.5), z=Pp["zdep"][..., 0].astype(np.float32),
               alb=Pp["albd"][..., :3].astype(np.float16), emi=Pp["emis"][..., :3].astype(np.float16),
               nrm=Pp["nrmx"][..., :3].astype(np.float16), mat=np.rint(Pp["matx"][..., 0]).astype(np.uint8),
               ss=np.int32(4), matnames=np.array(matnames), luz=__import__("json").dumps(luz),
               org=np.array([0, 0], np.int32))
    rgba = ST.stylize(raw, cfg)
    # contorno fica aberto na borda de baixo (o busto continua para fora do quadro)
    Image.fromarray(rgba, "RGBA").save(OUT + "calyx_%d.png" % n)
    res[n] = rgba
    print("RETRATO", n)
W = sum(n * 4 for n in res) + 50
im = Image.new("RGBA", (W, 96 * 4), (60, 50, 80, 255)); x = 0
for n in (96, 64, 32, 24):
    t = Image.fromarray(res[n], "RGBA").resize((n * 4, n * 4), Image.NEAREST)
    im.alpha_composite(t, (x, 0)); x += n * 4 + 10
im.save("/home/ruina/work/out/calyx/retratos.png")
print("RETRATOS OK")
