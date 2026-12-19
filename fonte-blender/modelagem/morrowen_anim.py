# Morrowen: animações CMU (mesmos clipes do bira_anim.py; vitória = 144_30, braços abrem e sobem como galhos)
import sys, bpy, math
sys.path.insert(0, "/home/ruina/work/scripts")
import retarget as R
from mathutils import Quaternion
D = "/home/ruina/src/una-dinosauria_cmu-mocap/data/"
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/morrowen/m_tex.blend")
tgt = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
Q = lambda ax, a: Quaternion(ax, math.radians(a))
FIST = {}
for s in "lr":
    for f in ("index", "middle", "ring", "pinky"):
        for k, a in ((1, 75), (2, 95), (3, 60)):
            FIST[f"{f}_0{k}_{s}"] = Q((1, 0, 0), a)
    FIST[f"thumb_01_{s}"] = Q((1, 0, 0), 30)
    FIST[f"thumb_02_{s}"] = Q((1, 0, 0), 30)
    FIST[f"thumb_03_{s}"] = Q((1, 0, 0), 40)
# nome, arquivo, frame inicial, final (120 fps), loop (frames de mistura a 30 fps), modo da raiz
CLIPS = [
    ("idle",       "014/14_03", 288, 432, 8, "inplace"),
    ("walk_fwd",   "014/14_01", 1220, 1360, 6, "inplace"),
    ("walk_back",  "014/14_03", 1804, 1948, 6, "inplace"),
    ("jab",        "014/14_01", 1802, 1890, 0, "inplace", ("strike", "LeftHand", 1838)),
    ("cross",      "014/14_01", 2812, 2912, 0, "inplace", ("strike", "RightHand", 2852)),
    ("kick_front", "135/135_04", 316, 452, 0, "inplace", ("strike", "RightFoot", 376)),
    ("kick_round", "135/135_07", 702, 862, 0, "inplace", ("strike", "RightFoot", 774)),
    ("knockdown",  "090/90_16", 285, 560, 0, "relative", ("travel", "Hips", 285, 520, 1)),
    ("victory",    "144/144_30", 120, 236, 0, "inplace"),
]
only = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
for name, f, a, b, loop, mode, *yw in CLIPS:
    if only and name not in only: continue
    src = R.import_bvh(D + f + ".bvh")
    act = R.retarget(src, tgt, a, b, name=name, yaw=yw[0] if yw else "auto", finger_curl=FIST,
                     in_place=(mode == "inplace"), keep_root_xy=(mode != "relative"))
    if loop: R.loop_blend(act, loop)
    act.use_fake_user = True
    # apaga o esqueleto da captura
    bpy.data.objects.remove(src, do_unlink=True)
    print("CLIP", name, act.frame_range[:])
# ---- reações feitas à mão em cima do primeiro quadro da base ----
def pose_clip(name, n, fn):
    idle = bpy.data.actions["idle"]
    tgt.animation_data.action = idle; tgt.animation_data.action_slot = idle.slots[0]
    bpy.context.scene.frame_set(1)
    base = {pb.name: pb.rotation_quaternion.copy() for pb in tgt.pose.bones}
    loc = tgt.pose.bones["pelvis"].location.copy()
    act = bpy.data.actions.new(name); tgt.animation_data.action = act
    for i in range(n):
        t = i / max(1, n - 1)
        extra = fn(t)
        for pb in tgt.pose.bones:
            q = base[pb.name]
            if pb.name in extra: q = q @ extra[pb.name]
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=i + 1, group=pb.name)
        pb = tgt.pose.bones["pelvis"]; pb.location = loc
        pb.keyframe_insert("location", frame=i + 1, group="pelvis")
    act.use_fake_user = True
    print("CLIP", name)
SG = float(__import__("os").environ.get("SINAL", "1"))
def pulso(t, pico=0.2):
    return t / pico if t < pico else max(0.0, 1 - (t - pico) / (1 - pico)) ** 1.5
if not only or "hit_high" in only:
    pose_clip("hit_high", 13, lambda t: {"head": Q((1, 0, 0), SG * -28 * pulso(t)), "neck_01": Q((1, 0, 0), SG * -12 * pulso(t)),
                                          "spine_03": Q((1, 0, 0), SG * -14 * pulso(t)), "spine_02": Q((1, 0, 0), SG * -8 * pulso(t))})
    pose_clip("hit_low", 13, lambda t: {"head": Q((1, 0, 0), SG * 15 * pulso(t)), "spine_03": Q((1, 0, 0), SG * 14 * pulso(t)),
                                         "spine_02": Q((1, 0, 0), SG * 14 * pulso(t)), "spine_01": Q((1, 0, 0), SG * 10 * pulso(t))})
    pose_clip("block", 6, lambda t: {"spine_03": Q((1, 0, 0), SG * -6), "head": Q((1, 0, 0), SG * 10),
                                      "spine_01": Q((1, 0, 0), SG * -4)})
tgt.animation_data.action = None
bpy.ops.wm.save_as_mainfile(filepath="/home/ruina/work/out/morrowen/m_anim.blend")
