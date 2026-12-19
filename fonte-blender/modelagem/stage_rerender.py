import bpy, sys
out = sys.argv[sys.argv.index("--") + 1]
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/stage/fachada.blend")
sc = bpy.context.scene
sc.view_settings.view_transform = "Standard"; sc.view_settings.look = "None"; sc.view_settings.exposure = -1.0
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
print("RENDER OK")
