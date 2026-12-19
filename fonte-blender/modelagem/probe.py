import sys; sys.path.insert(0,"/home/ruina/work/scripts")
import mh_loader as L
verts, uvs, faces = L.read_obj()
import collections
g = collections.defaultdict(set)
for gr, vi, ti in faces: g[gr].update(vi)
for name in ["body","helper-tights","helper-hair","helper-l-eye","joint-l-eye","joint-pelvis","joint-l-ankle","joint-l-knee","joint-head","joint-head-2","joint-neck"]:
    if name in g:
        zs=[L.conv(*verts[i])[2] for i in g[name]]; xs=[L.conv(*verts[i])[0] for i in g[name]]
        print(name, len(g[name]), "z", round(min(zs),3), round(max(zs),3), "x", round(min(xs),3), round(max(xs),3))
print([k for k in g if k.startswith("joint")][:200])
