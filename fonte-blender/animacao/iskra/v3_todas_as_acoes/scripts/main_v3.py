
# ============================================================ (v3) execução + checagem rápida
import numpy as np
sys.path.insert(0, "/root/fb")
names = ONLY or list(ACTS)
for n in names:
    ACTS[n]()
arm.animation_data.action = None

d_, right_, up_ = (lambda y, p: (Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p))),))(math.radians(20), math.radians(6)) + (None, None)
d_ = d_; right_ = Vector((d_.y, -d_.x, 0)).normalized(); up_ = right_.cross(d_).normalized()
PX = 63.0
def scr(p): return np.array([p.dot(right_) * PX, p.dot(up_) * PX])
TRK = ["hand_l", "hand_r", "foot_l", "foot_r", "pelvis"]
def pts_frame():
    o = {}
    for b in TRK:
        pb = arm.pose.bones[b]
        p = (pb.head + pb.tail) / 2 if b != "pelvis" else pb.head
        o[b] = scr(arm.matrix_world @ p)
    pb = arm.pose.bones["hand_r"]; Mx = pb.matrix @ arm.data.bones["hand_r"].matrix_local.inverted()
    o["tip"] = scr(Mx @ (G0 + S0 * U_TIP)); o["head"] = scr(arm.pose.bones["head"].head)
    o["lens"] = {b.name: (arm.pose.bones[b.name].tail - arm.pose.bones[b.name].head).length for b in arm.data.bones if not b.name.startswith("veu")}
    return o
sc = bpy.context.scene
def frames_of(name):
    a = bpy.data.actions[name]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    out = []
    for f in range(1, int(a.frame_range[1]) + 1, 2):
        sc.frame_set(f); out.append(pts_frame())
    return out
ref = {"idle": frames_of("idle")[0]} if "idle" in bpy.data.actions else {}
REFS = {"crouch": "crouch", "crouch_block": "crouch", "crouch_punch": "crouch", "crouch_kick": "crouch",
        "jump_kick": "jump", "jump_punch": "jump", "getup": None, "knockdown": "idle"}
L0 = {b.name: (b.tail_local - b.head_local).length for b in arm.data.bones}
rows = []
for n in sorted(bpy.data.actions.keys()):
    if n.startswith("_"): continue
    fr = frames_of(n)
    # pulos entre desenhos seguidos (px) — origem no 1o desenho (como no jogo, a origem é fixa)
    jumps = []
    for i in range(1, len(fr)):
        for b in TRK:
            jumps.append((float(np.linalg.norm(fr[i][b] - fr[i - 1][b])), i, b))
    jm = max(jumps) if jumps else (0, 0, "")
    j10 = sum(1 for j in jumps if j[0] > 10)
    rn = REFS.get(n, "idle")
    if rn == "jump": rf = frames_of("jump")[6]
    elif rn == "crouch": rf = frames_of("crouch")[0]
    elif rn: rf = ref["idle"]
    else: rf = None
    sw0 = max(float(np.linalg.norm(fr[0][b] - rf[b])) for b in TRK) if rf else -1
    swN = max(float(np.linalg.norm(fr[-1][b] - ref["idle"][b])) for b in TRK) if n not in ("knockdown", "crouch_down", "crouch", "crouch_block", "crouch_punch", "crouch_kick", "jump_kick", "jump_punch") else -1
    if n in ("crouch_punch", "crouch_kick", "crouch_block"): swN = max(float(np.linalg.norm(fr[-1][b] - frames_of("crouch")[0][b])) for b in TRK) if n != "crouch_block" else -1
    lr = max(abs(f["lens"][b] / L0[b] - 1) for f in fr for b in f["lens"])
    side = [np.sign(f["tip"][0] - f["head"][0]) for f in fr]
    flips = sum(1 for i in range(1, len(side)) if side[i] != side[i - 1])
    rows.append("%-12s q=%2d maxpulo=%5.1fpx (q%d %s) >10px:%2d  entrada=%5.1f saida=%5.1f  osso=%.3f%%  cajado_troca=%d" % (
        n, len(fr), jm[0], jm[1], jm[2], j10, sw0, swN, lr * 100, flips))
print("\n".join("CHK " + r for r in rows))

# figura de palitos na câmera do jogo (2x) para revisão rápida
from PIL import Image, ImageDraw
SEGS = [("pelvis", "spine_03"), ("spine_03", "neck_01"), ("neck_01", "head"), ("spine_03", "upperarm_l"), ("upperarm_l", "lowerarm_l"),
        ("lowerarm_l", "hand_l"), ("spine_03", "upperarm_r"), ("upperarm_r", "lowerarm_r"), ("lowerarm_r", "hand_r"),
        ("pelvis", "thigh_l"), ("thigh_l", "calf_l"), ("calf_l", "foot_l"), ("foot_l", "ball_l"),
        ("pelvis", "thigh_r"), ("thigh_r", "calf_r"), ("calf_r", "foot_r"), ("foot_r", "ball_r")]
os.makedirs(OUT + "stick", exist_ok=True)
for n in (ONLY or sorted(ACTS)):
    a = bpy.data.actions[n]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
    fs = list(range(1, int(a.frame_range[1]) + 1, 2)); W = 150
    im = Image.new("RGB", (W * len(fs), 260), (30, 30, 40)); dr = ImageDraw.Draw(im)
    for k, f in enumerate(fs):
        sc.frame_set(f)
        P = {b.name: scr(arm.matrix_world @ b.head) for b in arm.pose.bones}
        P["head_t"] = scr(arm.matrix_world @ arm.pose.bones["head"].tail)
        ox, oy = k * W + 55, 240
        q = lambda p: (ox + p[0] * 1.0, oy - p[1] * 1.0)
        dr.line([(k * W, oy), (k * W + W, oy)], fill=(70, 70, 80))
        for a_, b_ in SEGS:
            col = (255, 120, 90) if a_.endswith("_r") or b_.endswith("_r") else ((120, 170, 255) if a_.endswith("_l") or b_.endswith("_l") else (230, 230, 230))
            dr.line([q(P[a_]), q(P[b_])], fill=col, width=3)
        dr.line([q(P["head"]), q(P["head_t"])], fill=(255, 255, 0), width=5)
        pb = arm.pose.bones["hand_r"]; Mx = pb.matrix @ arm.data.bones["hand_r"].matrix_local.inverted()
        dr.line([q(scr(Mx @ (G0 + S0 * U_BUTT))), q(scr(Mx @ (G0 + S0 * U_TIP)))], fill=(200, 160, 60), width=2)
        dr.text((k * W + 3, 3), "%d" % (k), fill=(200, 200, 200))
    im.save(OUT + "stick/%s.png" % n)
arm.animation_data.action = None
if os.environ.get("NOSAVE") != "1":
    bpy.ops.file.make_paths_absolute()
    tmp = BL + ".tmp.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, BL)
    print("SALVO", BL)
