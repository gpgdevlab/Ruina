"""Ysolde: corpo feminino atlético + rig game_engine + pesos. Salva out/ysolde/body.blend"""
import sys, bpy, json, os
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
mu = 0.6  # músculo médio-alto: mistura average/max
HW = float(os.environ.get("HW", "0.2"))
L.apply_targets(verts, [
 (T+"universal-female-young-averagemuscle-averageweight.target.gz", 1 - mu),
 (T+"universal-female-young-maxmuscle-averageweight.target.gz", mu),
 (T+"height/female-young-averagemuscle-averageweight-maxheight.target.gz", HW * (1 - mu)),
 (T+"height/female-young-maxmuscle-averageweight-maxheight.target.gz", HW * mu),
 (T+"proportions/female-young-averagemuscle-averageweight-idealproportions.target.gz", 1 - mu),
 (T+"proportions/female-young-maxmuscle-averageweight-idealproportions.target.gz", mu),
 ("breast/female-young-maxmuscle-averageweight-mincup-averagefirmness.target.gz", 0.6),
 ("torso/measure-shoulder-dist-incr.target.gz", 0.35), ("torso/torso-vshape-incr.target.gz", 0.3),
 ("torso/measure-waist-circ-decr.target.gz", 0.3),
 ("arms/l-upperarm-muscle-incr.target.gz", 0.3), ("arms/r-upperarm-muscle-incr.target.gz", 0.3),
 ("legs/l-upperleg-muscle-incr.target.gz", 0.3), ("legs/r-upperleg-muscle-incr.target.gz", 0.3),
 ("neck/measure-neck-circ-incr.target.gz", 0.2),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
for p in body.data.polygons: p.use_smooth = True
L.apply_weights(body, arm)
zs = [body.data.vertices[i].co.z for p in body.data.polygons for i in p.vertices]
print("HEIGHT", max(zs), "nverts", len(body.data.vertices), "npolys", len(body.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/ysolde/body.blend")
# junta pra outros scripts
J = {n: list(b.head_local) + list(b.tail_local) for n, b in arm.data.bones.items()}
json.dump(J, open("/home/ruina/work/out/ysolde/bones.json", "w"))
