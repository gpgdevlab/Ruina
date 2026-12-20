import bpy
N = r"C:\home\claude\v4\novos"; L = {"lamina", "gume", "cabo", "cristal"}
for nome, fica in (("vaelor_sem", lambda n: n not in L), ("vaelor_so", lambda n: n in L)):
    bpy.ops.wm.open_mainfile(filepath=N + r"\vaelor_final.blend")
    for o in list(bpy.data.objects):
        if o.type == "MESH" and not fica(o.name): bpy.data.objects.remove(o, do_unlink=True)
    bpy.ops.wm.save_as_mainfile(filepath=N + "\\" + nome + ".blend", compress=True)
