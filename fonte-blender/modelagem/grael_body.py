"""GRAEL, o Sentinela do Sino: corpo MakeHuman (masculino magro e alto, pernas longas) + rig game_engine + pesos.
Sem alvos de etnia. Salva out/grael/g_body.blend (Armature "Grael", Body subdividido 1x) e out/grael/joints.json."""
import sys, bpy, bmesh, json, os
sys.path.insert(0, "/home/ruina/work/scripts")
import mh_loader as L
OUT = "/home/ruina/work/out/grael/"
os.makedirs(OUT, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
verts, uvs, faces = L.read_obj()
T = "macrodetails/"
L.apply_targets(verts, [
    (T + "universal-male-young-averagemuscle-minweight.target.gz", 0.55),
    (T + "universal-male-young-maxmuscle-minweight.target.gz", 0.45),
    (T + "height/male-young-averagemuscle-minweight-maxheight.target.gz", 0.55),
    (T + "height/male-young-maxmuscle-minweight-maxheight.target.gz", 0.45),
    (T + "proportions/male-young-averagemuscle-minweight-idealproportions.target.gz", 0.6),
    ("legs/upperlegs-height-incr.target.gz", 0.7), ("legs/lowerlegs-height-incr.target.gz", 0.7),
    ("legs/measure-thigh-circ-decr.target.gz", 0.3),
    ("arms/measure-upperarm-length-incr.target.gz", 0.6), ("arms/measure-lowerarm-length-incr.target.gz", 0.8),
    ("torso/measure-shoulder-dist-incr.target.gz", 0.55), ("torso/measure-waist-circ-decr.target.gz", 0.5),
    ("torso/torso-vshape-incr.target.gz", 0.4), ("torso/torso-scale-depth-decr.target.gz", 0.2),
    ("neck/measure-neck-height-incr.target.gz", 0.5),
    ("hands/l-hand-scale-incr.target.gz", 0.6), ("hands/r-hand-scale-incr.target.gz", 0.6),
])
minz = min(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
for v in verts: v[1] -= minz * 10.0
maxz = max(L.conv(*verts[i])[2] for g, vi, _ in faces if g == "body" for i in vi)
SC = 1.86 / maxz
for v in verts: v[0] *= SC; v[1] *= SC; v[2] *= SC
body = L.build_mesh("Body", verts, uvs, faces, {"body"})
arm = L.build_rig(verts, faces)
arm.name = "Grael"; arm.data.name = "Grael"
L.apply_weights(body, arm)
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(body.data); bm.free()
for p in body.data.polygons: p.use_smooth = True
bpy.context.view_layer.objects.active = body
s = body.modifiers.new("Sub", "SUBSURF"); s.levels = 1; s.render_levels = 1; s.uv_smooth = "NONE"
body.modifiers.move(len(body.modifiers) - 1, 0)
bpy.ops.object.modifier_apply(modifier="Sub")
J = {n: [list(b.head_local), list(b.tail_local)] for n, b in arm.data.bones.items()}
jc = lambda n: list(L.joint_center(verts, faces, n))
J["_eyes"] = [jc("joint-l-eye"), jc("joint-r-eye")]
json.dump(J, open(OUT + "joints.json", "w"), indent=0)
zs = [v.co.z for v in body.data.vertices]
print("HEIGHT", max(zs), "verts", len(body.data.vertices))
for n in ("pelvis", "thigh_l", "calf_l", "foot_l", "spine_03", "neck_01", "head", "upperarm_l", "lowerarm_l", "hand_l"):
    print(n, [round(x, 3) for x in J[n][0]])
bpy.ops.wm.save_as_mainfile(filepath=OUT + "g_body.blend")
print("OK")
