"""Quillon (autômato de corda): corpo MakeHuman masculino esguio (base das juntas de metal escuro) + rig + pesos.
Salva out/quillon/body.blend e bones.json. Só lê dados do MakeHuman (mh_loader)."""
import sys, bpy, json, os
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
OUT = "/home/ruina/work/out/quillon/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
 (T + "universal-male-young-averagemuscle-minweight.target.gz", 0.55),
 (T + "universal-male-young-maxmuscle-minweight.target.gz", 0.45),
 (T + "proportions/male-young-averagemuscle-minweight-idealproportions.target.gz", 1.0),
 ("torso/torso-vshape-incr.target.gz", 0.6), ("torso/measure-waist-circ-decr.target.gz", 0.8),
 ("torso/measure-shoulder-dist-incr.target.gz", 0.35), ("torso/torso-muscle-pectoral-incr.target.gz", 0.3),
 ("torso/measure-hips-circ-decr.target.gz", 0.3),
 ("head/head-oval.target.gz", 0.6), ("head/head-scale-horiz-decr.target.gz", 0.15),
 ("neck/neck-scale-horiz-decr.target.gz", 0.4) if os.path.exists(L.DATA + "/targets/neck/neck-scale-horiz-decr.target.gz") else ("head/head-oval.target.gz", 0.0),
 ("legs/l-upperleg-muscle-incr.target.gz", 0.2), ("legs/r-upperleg-muscle-incr.target.gz", 0.2),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.76 / maxz          # + máscara/crista => ~1,80 m sem a crista
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "quillon"
for p in body.data.polygons: p.use_smooth = True
L.apply_weights(body, arm)
zs = [body.data.vertices[i].co.z for p in body.data.polygons for i in p.vertices]
print("HEIGHT", max(zs), "nverts", len(body.data.vertices), "npolys", len(body.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=OUT + "body.blend")
J = {n: list(b.head_local) + list(b.tail_local) for n, b in arm.data.bones.items()}
json.dump(J, open(OUT + "bones.json", "w"))
