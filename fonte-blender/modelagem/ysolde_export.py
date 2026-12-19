"""Exporta a Ysolde (malhas + esqueleto + animações) para glb."""
import sys, bpy, bmesh
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/ysolde/anim.blend")
KEEP = {"idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round",
        "hit_high", "hit_low", "block", "knockdown", "victory"}
for a in list(bpy.data.actions):
    if a.name not in KEEP: bpy.data.actions.remove(a)
body = bpy.data.objects["Body"]; armor = bpy.data.objects["Armor"]
bm = bmesh.new(); bm.from_mesh(body.data)
bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
bm.to_mesh(body.data); bm.free()
uvs = armor.data.uv_layers
if "rune_uv" in uvs: uvs.remove(uvs["rune_uv"])
for nm in ("edist", "glow", "fil"):
    if nm in armor.data.attributes: armor.data.attributes.remove(armor.data.attributes[nm])
# remove grupos de vértice vazios (dedos etc. ficam)
for o in (body, armor):
    used = {g.group for v in o.data.vertices for g in v.groups if g.weight > 0}
    for vg in list(o.vertex_groups):
        if vg.index not in used: pass
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
arm.name = "Ysolde"
if arm.animation_data: arm.animation_data.action = None
for o in bpy.data.objects: o.select_set(o.type in ("MESH", "ARMATURE") and (o.type == "ARMATURE" or o.parent == arm))
bpy.ops.export_scene.gltf(filepath=out, export_format="GLB", use_selection=True,
                          export_animations=True, export_animation_mode="ACTIONS",
                          export_skins=True, export_apply=False, export_force_sampling=True,
                          export_def_bones=False, export_optimize_animation_size=True,
                          export_image_format="JPEG", export_jpeg_quality=88)
print("EXPORTED", out)
