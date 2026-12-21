"""Acrescenta os quadros do meio (a pose já animada a 30 fps entre dois desenhos). blender -b --python retima.py -- <id> <entrada.blend> <plano.json> <saida.blend>"""
import bpy, sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
cid, ent, plano, sai = sys.argv[sys.argv.index("--") + 1:]
P = json.load(open(plano))[cid]; MIS = json.load(open("corr/mistura.json")).get(cid, {}); bpy.ops.wm.open_mainfile(filepath=ent)
for nome, pos in P.items():
    act = bpy.data.actions[nome]; f0 = int(round(act.frame_range[0])); fim = act.frame_range[1]; ch = act.layers[0].strips[0].channelbags[0]
    t = []
    for i, p in enumerate(pos):
        t.append(f0 + 2 * p)
        if i < len(pos) - 1: t.append(f0 + p + pos[i + 1])
    vaos = MIS.get(nome, []); val = {}
    if vaos:   # vãos em que o quadro do meio era cópia do vizinho: mistura as duas poses, junta por junta
        g = {}
        for fc in ch.fcurves: g.setdefault(fc.data_path, {})[fc.array_index] = fc
        for dp, cs in g.items():
            ks = sorted(cs)
            for j, x in enumerate(t):
                vo = [z for z in vaos if f0 + 2 * z[0] < x < f0 + 2 * z[0] + 2]
                if not vo: continue
                A = f0 + 2 * vo[0][0]; u = (x - A) / 2
                if vo[0][1] and ('calf' in dp or 'canela' in dp): u = u * u   # chute alto: a canela só abre depois do joelho subir
                a = [cs[k].evaluate(A) for k in ks]; b = [cs[k].evaluate(min(A + 2, fim)) for k in ks]
                q = dp.endswith("quaternion")
                if q and sum(p * r for p, r in zip(a, b)) < 0: b = [-r for r in b]
                w = [p + (r - p) * u for p, r in zip(a, b)]
                if q: n = sum(p * p for p in w) ** .5; w = [p / n for p in w]
                for k, y in zip(ks, w): val[(dp, k, j)] = y
    for fc in ch.fcurves:
        v = [val.get((fc.data_path, fc.array_index, j), fc.evaluate(min(x, fim))) for j, x in enumerate(t)]; fc.keyframe_points.clear(); fc.keyframe_points.add(len(v))
        for k, (kp, y) in enumerate(zip(fc.keyframe_points, v)): kp.co = (1 + k, y); kp.interpolation = "LINEAR"
        fc.update()
    ev = act.get("evento")
    if ev is not None and hasattr(ev, "to_dict"): act["evento"] = {k: min(range(len(pos)), key=lambda i: abs(pos[i] - v)) for k, v in ev.to_dict().items()}
    if act.use_frame_range: act.frame_start, act.frame_end = 1, len(t)
    print("RETIMA", cid, nome, len(pos), tuple(act.frame_range), dict(act.items()))
bpy.ops.wm.save_as_mainfile(filepath=sai, compress=True); print("RETIMA OK", cid)
