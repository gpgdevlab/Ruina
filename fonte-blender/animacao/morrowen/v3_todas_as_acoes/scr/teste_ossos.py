"""comprimento dos ossos por quadro (3D) + largura dos ombros na tela. uso: python teste_ossos.py -- <blend> [<blend>...]"""
import sys, bpy, math
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S
d, right, up = S.view_dirs()
ACTS = "idle walk_fwd walk_back jab cross kick_front kick_round hit_high hit_low block knockdown getup victory intro crouch crouch_down crouch_block crouch_punch crouch_kick jump jump_kick jump_punch special".split()
for path in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.open_mainfile(filepath=path)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    sc = bpy.context.scene
    rest = {b.name: b.length for b in arm.data.bones}
    worst = (0, "", "", 0); larg = {}
    for an in ACTS:
        a = bpy.data.actions[an]; arm.animation_data.action = a; arm.animation_data.action_slot = a.slots[0]
        ws = []
        for f in range(int(a.frame_range[0]), int(a.frame_range[1]) + 1, 2):
            sc.frame_set(f)
            for pb in arm.pose.bones:
                L = (pb.tail - pb.head).length; dv = abs(L / rest[pb.name] - 1)
                if dv > worst[0]: worst = (dv, an, pb.name, f)
            P = arm.pose.bones
            v = (arm.matrix_world @ P["upperarm_l"].head) - (arm.matrix_world @ P["upperarm_r"].head)
            ws.append(abs(v.dot(right)) * 63)
        larg[an] = (min(ws), sum(ws) / len(ws))
    print("==", path)
    print("maior variação de comprimento de osso: %.2f%% (%s %s quadro %d)" % (worst[0] * 100, worst[1], worst[2], worst[3]))
    print("largura dos ombros na tela (px, mín/média): " + "  ".join("%s %.0f/%.0f" % (k, *v) for k, v in larg.items() if k in ("idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round", "block", "crouch")))
