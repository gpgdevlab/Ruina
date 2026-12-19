"""Prévia rápida (nuvem de vértices projetada na câmera dos sprites) das actions do Morrowen.
uso: bvenv/python sf_prev_morrowen.py -- --acts a,b [--build 1] [--blend m_final] [--out png] [--scale 0.5]
--build 1: cria as actions em memória com morrowen_anim_sf (sem salvar)."""
import sys, os, math, bpy, numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
NO_MAIN = True
exec(open("/home/ruina/work/scripts/morrowen_anim_sf.py").read())
import sprite_common as S
from PIL import Image, ImageDraw
acts = str(arg("acts", "crouch")).split(",")
bpy.ops.wm.open_mainfile(filepath=OUT + str(arg("blend", "m_final")) + ".blend")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
rig = Rig(arm)
if arg("build"):
    ST = ST_from(rig); M = moves(ST)
    for n in acts:
        if n in M: make_action(rig, n, M[n], trim=1 if n in LOOP_ACTS else 0)
        elif n == "getup": build_getup(rig)
        elif n in FIXED: fix_twists(arm, OUT + "m_final_pre_sf.blend" if os.path.exists(OUT + "m_final_pre_sf.blend") else "/tmp/mf_copy.blend", [n])
sc = bpy.context.scene
d, right, up = S.view_dirs()
R = np.array([right, up, d], np.float64)
meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm]
k = 252 * float(arg("scale", 0.42))
NOG = {"jump", "jump_kick", "jump_punch"}
STRIKE = {"crouch_punch": "hand_l", "crouch_kick": "foot_r", "jump_kick": "foot_r", "jump_punch": "hand_l",
          "special": "hand_r", "jab": "hand_l", "kick_front": "foot_r"}
rows = []
for an in acts:
    act = bpy.data.actions[an]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    n = int(round(act.frame_range[1]))
    cells = []
    sc.frame_set(1); root = arm.matrix_world @ arm.pose.bones["pelvis"].head
    org = np.array([root.x, root.y, 0.0])
    for i, f in enumerate(range(1, n + 1, 2)):
        arm.location.z = 0; sc.frame_set(f)
        P = S.mesh_points(meshes)
        if an not in NOG:
            arm.location.z = -float(P[:, 2].min()); sc.frame_set(f); P = S.mesh_points(meshes)
        c = (P - org) @ R.T
        W_, H_ = int(2.6 * k), int(2.7 * k)
        im = Image.new("RGB", (W_, H_), (44, 36, 62)); dr = ImageDraw.Draw(im)
        gy = int(H_ - 0.25 * k); ox = int(0.9 * k)
        dr.line([(0, gy), (W_, gy)], fill=(90, 80, 110))
        for m in range(-1, 3): dr.line([(ox + m * k * 0.5, gy), (ox + m * k * 0.5, gy + 6)], fill=(150, 150, 170))
        o = np.argsort(-c[:, 2])
        z = c[o, 2]; zn = (z - z.min()) / max(1e-6, z.max() - z.min())
        xs = (ox + c[o, 0] * k).astype(int); ys = (gy - c[o, 1] * k).astype(int)
        col = np.stack([200 - 120 * zn, 170 - 110 * zn, 120 - 60 * zn], 1).astype(int)
        a = np.asarray(im).copy()
        ok = (xs >= 1) & (xs < W_ - 1) & (ys >= 1) & (ys < H_ - 1)
        for dx in (0, 1):
            for dy in (0, 1):
                a[ys[ok] + dy, xs[ok] + dx] = col[ok]
        im = Image.fromarray(a); dr = ImageDraw.Draw(im)
        if an in STRIKE:
            pb = arm.pose.bones[STRIKE[an]]; p = np.array(arm.matrix_world @ ((pb.head + pb.tail) / 2)) - org
            q = R @ p; px, py = ox + q[0] * k, gy - q[1] * k
            dr.ellipse([px - 3, py - 3, px + 3, py + 3], outline=(255, 60, 60))
            dr.text((3, 14), "%.2fm" % q[0], fill=(255, 120, 120))
        dr.text((3, 3), "%s %d" % (an, i), fill=(255, 255, 180))
        cells.append(im)
    rows.append(cells)
cw, ch = rows[0][0].size
ncol = max(len(r) for r in rows)
ncol = min(ncol, int(arg("cols", 10)))
lines = []
for r in rows:
    for j in range(0, len(r), ncol): lines.append(r[j:j + ncol])
S2 = Image.new("RGB", (cw * ncol, ch * len(lines)), (20, 16, 30))
for y, r in enumerate(lines):
    for x, im in enumerate(r): S2.paste(im, (x * cw, y * ch))
out = str(arg("out", "/home/ruina/work/out/morrowen_sf/prev.png"))
S2.save(out); print("PREV", out, S2.size)
