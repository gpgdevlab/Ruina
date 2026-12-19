import sys
sys.argv=["x","--","--check"]
exec(open("/root/anim3/crysse/crysse_v3.py").read().split("# ============================================================ roda")[0])
for n in ("idle","kick_front","jab"):
    r=sample_action(n)
    a=bpy.data.actions[n]; arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]
    bpy.context.scene.frame_set(1); h=arm.matrix_world@arm.pose.bones["pelvis"].head; o=scr(Vector((h.x,h.y,0)))
    print(n, a.frame_range[:], [(b, tuple(round(x,1) for x in (r[-1][b]-o))) for b in PTS], [(b, tuple(round(x,1) for x in (r[0][b]-o))) for b in PTS])
