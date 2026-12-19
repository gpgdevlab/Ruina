"""Calyx: corpo feminino magro e ágil (~1,70 m) + rig game_engine + pesos. Salva out/calyx/body.blend"""
import sys, bpy, json, os
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
OUT = "/home/ruina/work/out/calyx/"
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
mu = 0.35   # magra, definida
L.apply_targets(verts, [
 (T+"universal-female-young-averagemuscle-minweight.target.gz", 1 - mu),
 (T+"universal-female-young-maxmuscle-minweight.target.gz", mu),
 (T+"proportions/female-young-averagemuscle-averageweight-idealproportions.target.gz", 1.0),
 ("breast/female-young-averagemuscle-averageweight-mincup-averagefirmness.target.gz", 0.5),
 ("torso/measure-waist-circ-decr.target.gz", 0.4),
 ("legs/l-upperleg-muscle-incr.target.gz", 0.25), ("legs/r-upperleg-muscle-incr.target.gz", 0.25),
 ("legs/l-lowerleg-muscle-incr.target.gz", 0.25), ("legs/r-lowerleg-muscle-incr.target.gz", 0.25),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.70 / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "calyx"; arm.data.name = "calyx"
for p in body.data.polygons: p.use_smooth = True
L.apply_weights(body, arm)
zs = [body.data.vertices[i].co.z for p in body.data.polygons for i in p.vertices]
print("HEIGHT", max(zs), "SC", SC)
eL = L.joint_center(verts, faces, "joint-l-eye"); eR = L.joint_center(verts, faces, "joint-r-eye")
json.dump({"eye_l": list(eL), "eye_r": list(eR)}, open(OUT + "eyes.json", "w"))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "body.blend")
