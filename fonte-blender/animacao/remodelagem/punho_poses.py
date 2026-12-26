"""Poses de mãos vazias: de quem larga a própria lança (Kobar) ou de quem nunca teve arma (o Vigia: "novo" no lugar das poses com a arma).
uso: python punho_poses.py <modelo.blend> <id> <poses com a arma.npz | novo> <saida.npz> [folha=palitos.png] [so=ação,ação]
Lê novos_20_12/golpes_<id>_punho.py. A queda, o levantar e a rolada são os da folha com a arma. A saída passa por assenta.py e pano.py como qualquer outra."""
import bpy, sys, os, importlib
import numpy as np
AQ = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQ, os.path.join(AQ, "..", "novos_20_12")]
import posekit as K
ent, cid, velho, sai = sys.argv[1:5]; OP = dict(a.split("=", 1) for a in sys.argv[5:]); bpy.ops.wm.open_mainfile(filepath=ent); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); rig = K.Rig(arm); NOVO = velho == "novo"; PZ = importlib.import_module("golpes_" + cid + ("" if NOVO else "_punho"))
M = PZ.moves(K.Helper(rig)); DE = ("Root", "root", "pelvis", "spine", "clavicle", "upperarm", "lowerarm", "hand", "index", "middle", "ring", "pinky", "thumb", "neck", "head", "thigh", "calf", "foot", "ball")
z = None if NOVO else np.load(velho); OSSOS = [b.name for b in arm.data.bones if b.name.split("_")[0] in DE] if NOVO else [str(b) for b in z["ossos"]]; LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}; m3 = lambda q: np.array(q.to_matrix()); SAI = {"ossos": np.array(OSSOS)}; PAL = {}
for a in () if NOVO else ("knockdown", "getup", "rola"): SAI[a + "|L"], SAI[a + "|T"] = z[a + "|L"], z[a + "|T"]
for nome in M:
    if "so" in OP and nome not in OP["so"].split(","): continue
    full = K.expand([(int(round(2 * g + 1)), P, *e) for g, P, *e in M[nome]]); n = int(full[-1][0]) - (1 if nome in LOOP else 0); L, T, pal = [], [], []
    for f in range(1, n + 1, 2):
        P = K.sample(full, f); P = PZ.EXTRA[nome](f, dict(P)) if nome in PZ.EXTRA else P; basis, _, H = rig.solve(P); X = np.tile(np.eye(4), (len(OSSOS), 1, 1))
        for i, b in enumerate(OSSOS):
            if b in basis: X[i, :3, :3] = m3(basis[b])
        L.append(X); T.append(np.array(H["pelvis"] - rig.H0["pelvis"])); pal.append({b: np.array(H[b]) for b in H})
    SAI[nome + "|L"], SAI[nome + "|T"] = np.array(L), np.array(T); PAL[nome] = pal
    if not NOVO and nome + "|L" in z.files: assert len(L) == len(z[nome + "|L"]), (nome, len(L), len(z[nome + "|L"]))
np.savez_compressed(sai, **SAI)
if "folha" in OP:
    from PIL import Image, ImageDraw
    _, right, up = (np.array(list(x)) for x in K.view_dirs()); LG, AL, NC = 130, 140, 16; im = Image.new("RGB", (LG * NC, AL * sum(-(-len(p) // NC) for p in PAL.values())), (24, 24, 32)); dr = ImageDraw.Draw(im); y = 0
    for a, pal in PAL.items():
        for i, H in enumerate(pal):
            x, yy = i % NC * LG, y + i // NC * AL; px = lambda p: (x + float(p @ right) * 58 + LG * .40, yy + AL - 12 - float(p @ up) * 58)
            for cad, cor, lg in ((("thigh_l", "calf_l", "foot_l", "ball_l"), (90, 110, 190), 4), (("upperarm_l", "lowerarm_l", "hand_l"), (110, 200, 230), 3), (("pelvis", "spine_02", "spine_03", "neck_01", "head"), (200, 200, 210), 6), (("thigh_r", "calf_r", "foot_r", "ball_r"), (220, 120, 70), 4), (("upperarm_r", "lowerarm_r", "hand_r"), (255, 170, 90), 3)): dr.line([px(H[b]) for b in cad], fill=cor, width=lg)
            for b in ("hand_l", "hand_r"): cx, cy = px(H[b]); dr.ellipse((cx - 4, cy - 4, cx + 4, cy + 4), fill=(255, 220, 160))
            cx, cy = px(H["head"] + np.array([0, 0, .10])); dr.ellipse((cx - 6, cy - 8, cx + 6, cy + 8), fill=(230, 210, 200)); dr.text((x + 3, yy + 2), "%s %d" % (a, i), fill=(180, 180, 190))
        y += AL * -(-len(pal) // NC)
    im.save(OP["folha"])
print("PUNHO OK", len(M), "ações")
