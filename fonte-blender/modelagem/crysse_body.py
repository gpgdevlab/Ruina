"""Crysse: corpo feminino alto e esguio (~1,78 m) + rig game_engine + pesos. Salva out/crysse/body.blend"""
import sys, bpy, json, os
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
mu = 0.35   # músculo leve: elegante, não atlética como a Ysolde
HW = float(os.environ.get("HW", "0.1"))
L.apply_targets(verts, [
 (T+"universal-female-young-averagemuscle-minweight.target.gz", (1 - mu) * 0.4),
 (T+"universal-female-young-averagemuscle-averageweight.target.gz", (1 - mu) * 0.6),
 (T+"universal-female-young-maxmuscle-averageweight.target.gz", mu),
 (T+"height/female-young-averagemuscle-averageweight-maxheight.target.gz", HW * (1 - mu)),
 (T+"height/female-young-maxmuscle-averageweight-maxheight.target.gz", HW * mu),
 (T+"proportions/female-young-averagemuscle-averageweight-idealproportions.target.gz", 1 - mu),
 (T+"proportions/female-young-maxmuscle-averageweight-idealproportions.target.gz", mu),
 ("breast/female-young-averagemuscle-averageweight-mincup-averagefirmness.target.gz", 0.5),
 ("torso/measure-waist-circ-decr.target.gz", 0.45),
 ("neck/measure-neck-height-incr.target.gz", 0.3),
 ("legs/measure-upperleg-height-incr.target.gz", 0.12),
 ("legs/measure-lowerleg-height-incr.target.gz", 0.1),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
for p in body.data.polygons: p.use_smooth = True
L.apply_weights(body, arm)
zs = [body.data.vertices[i].co.z for p in body.data.polygons for i in p.vertices]
print("HEIGHT", max(zs), "nverts", len(body.data.vertices), "npolys", len(body.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/crysse/body.blend")
J = {n: list(b.head_local) + list(b.tail_local) for n, b in arm.data.bones.items()}
json.dump(J, open("/home/ruina/work/out/crysse/bones.json", "w"))
