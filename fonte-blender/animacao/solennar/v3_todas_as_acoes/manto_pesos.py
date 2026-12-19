"""Manto do Solennar: a barra deixava ~57% do peso só na bacia e virava uma 'tábua' ao cair/chutar.
Aqui a parte de baixo do manto passa a seguir também as coxas (mistura que cresce para baixo, até 50%),
com o lado escolhido de forma suave pela posição lateral do vértice. Roda dentro do solennar_v3.py (--manto)."""
import bpy, math


def run(tmax=0.5, top=0.95, span=0.65):
    ob = bpy.data.objects["Manto"]
    me = ob.data
    vg = {g.name: g.index for g in ob.vertex_groups}
    for nm in ("thigh_l", "thigh_r"):
        if nm not in vg: vg[nm] = ob.vertex_groups.new(name=nm).index
    gl, gr = ob.vertex_groups["thigh_l"], ob.vertex_groups["thigh_r"]
    gp = ob.vertex_groups["pelvis"]
    mw = ob.matrix_world
    arm = ob.parent
    inv = arm.matrix_world.inverted()
    n = 0
    for v in me.vertices:
        co = inv @ (mw @ v.co)          # espaço do armature (z = altura, x = lado esquerdo)
        z = co.z
        if z >= top: continue
        t = min(1.0, (top - z) / span) * tmax
        w = {ob.vertex_groups[g.group].name: g.weight for g in v.groups}
        wp = w.get("pelvis", 0.0) + w.get("spine_01", 0.0)
        if wp <= 1e-4: continue
        mv = wp * t
        sl = 1.0 / (1.0 + math.exp(-co.x / 0.05))
        # tira proporcionalmente da bacia e do spine_01
        for nm in ("pelvis", "spine_01"):
            if nm in w and w[nm] > 0:
                ob.vertex_groups[nm].add([v.index], w[nm] * (1 - t), "REPLACE")
        gl.add([v.index], w.get("thigh_l", 0.0) + mv * sl, "REPLACE")
        gr.add([v.index], w.get("thigh_r", 0.0) + mv * (1 - sl), "REPLACE")
        n += 1
    print("MANTO pesos refeitos em", n, "vértices")
