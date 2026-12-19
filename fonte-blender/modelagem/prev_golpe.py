"""Prévia rápida (Workbench) de uma ação em vários quadros e 2 vistas: jogo (lado -X) e 3/4 de cima.
uso: blender -b --python prev_golpe.py -- <blend> <acao> <f1,f2,...> <saida.png>"""
import sys, bpy, math, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]
blend, acao, frames, out = a[0], a[1], [int(x) for x in a[2].split(",")], a[3]
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.animation_data.action = bpy.data.actions[acao]
if arm.animation_data.action.slots: arm.animation_data.action_slot = arm.animation_data.action.slots[0]
sc.render.engine = "BLENDER_WORKBENCH"
sh = sc.display.shading; sh.light = "STUDIO"; sh.color_type = "MATERIAL"; sh.show_object_outline = True; sh.show_cavity = True
sc.render.resolution_x = 360; sc.render.resolution_y = 420; sc.render.film_transparent = False
cam = bpy.data.objects.new("pc", bpy.data.cameras.new("pc")); sc.collection.objects.link(cam); sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2.3
vistas = {"jogo": Vector((-6, 0, 0)), "cima34": Vector((-4, -3.5, 3.0))}
import tempfile
tiles = []
for v, d in vistas.items():
    for f in frames:
        sc.frame_set(f)
        alvo = Vector((0, -0.35, 0.95))
        cam.location = alvo + d
        cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
        p = os.path.join(tempfile.gettempdir(), f"pg_{v}_{f}.png"); sc.render.filepath = p
        bpy.ops.render.render(write_still=True); tiles.append((v, f, p))
# monta a grade com o próprio Blender (imagens)
W, H = 360, 420; cols = len(frames)
import numpy as np
grid = np.zeros((H * 2, W * cols, 4), dtype=np.float32)
for k, (v, f, p) in enumerate(tiles):
    im = bpy.data.images.load(p); px = np.array(im.pixels[:], dtype=np.float32).reshape(H, W, 4)
    r = k // cols; c = k % cols
    grid[(1 - r) * H:(2 - r) * H, c * W:(c + 1) * W] = px
img = bpy.data.images.new("grade", W * cols, H * 2, alpha=True); img.pixels = grid.ravel()
img.filepath_raw = out; img.file_format = "PNG"; img.save()
print("PREVIA", out)
