import bpy, sys
bpy.ops.wm.open_mainfile(filepath=sys.argv[sys.argv.index("--") + 1])
print("IMAGENS", [(i.name, i.filepath, i.packed_file is not None, i.source) for i in bpy.data.images])
print("LIBS", [l.filepath for l in bpy.data.libraries])
