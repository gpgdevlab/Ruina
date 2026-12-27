"""Blend do Ruina -> .glb para o prototipo. Agrupa materiais (pele, cabelo, roupa, metal, fosco, brilho), reduz triangulos
e, no heroi, cria as acoes 'correr' e 'andar', que o jogo de luta nao tinha."""
import bpy, sys, os, math
from mathutils import Vector, Matrix, Quaternion
src, dst, alvo, modo = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4]
MANTER = set(sys.argv[5].split(","))
bpy.ops.wm.open_mainfile(filepath=src)
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
arm.animation_data_create()
PB = arm.pose.bones
def upd(): bpy.context.view_layer.update()
def limpa():
    for pb in PB: pb.matrix_basis.identity()
def usa(nome, fr):
    act = bpy.data.actions[nome]; arm.animation_data.action = act
    if hasattr(arm.animation_data, "action_slot") and act.slots: arm.animation_data.action_slot = act.slots[0]
    bpy.context.scene.frame_set(int(fr)); upd()

def gira(pb, q):
    M = pb.matrix.copy(); t = M.to_translation()
    pb.matrix = Matrix.Translation(t) @ q.to_matrix().to_4x4() @ Matrix.Translation(-t) @ M; upd()
def mira(nome, filho, d):
    """gira o osso ate o eixo osso->filho apontar para d"""
    pb = PB[nome]; atual = (PB[filho].matrix.to_translation() - pb.matrix.to_translation()).normalized()
    gira(pb, atual.rotation_difference(Vector(d).normalized()))

def ciclo(nome, n, P):
    usa("idle", 1); base = {pb.name: pb.matrix_basis.copy() for pb in PB}
    act = bpy.data.actions.new(nome); quadros = []
    arm.animation_data.action = None
    for f in range(n + 1):
        w = 2 * math.pi * (f % n) / n
        limpa()
        for nm, m in base.items():          # dedos e arma: iguais aos da pose parada
            if any(k in nm for k in ("index", "middle", "ring", "pinky", "thumb")): PB[nm].matrix_basis = m
        upd()
        pel = PB["pelvis"]; M = pel.matrix.copy()
        M.translation += Vector((0, 0, P["baixa"] + P["pulo"] * math.cos(2 * w + P["fase"]))); pel.matrix = M; upd()
        gira(pel, Quaternion((0, 0, 1), P["quadril"] * math.sin(w)))
        lean = P["inclina"]
        for s in ("spine_01", "spine_02", "spine_03"):
            gira(PB[s], Quaternion((1, 0, 0), lean / 3)); gira(PB[s], Quaternion((0, 0, 1), -P["torce"] / 3 * math.sin(w)))
        gira(PB["head"], Quaternion((1, 0, 0), -lean * .75)); gira(PB["head"], Quaternion((0, 0, 1), P["torce"] * .6 * math.sin(w)))
        for lado, fz, sx in (("l", 0, 1), ("r", math.pi, -1)):
            a = w + fz                                        # a=0: perna indo para a frente
            coxa = P["coxa_c"] + P["coxa"] * math.sin(a)
            # joelho dobra quando a perna volta por baixo do corpo para a frente (sin subindo)
            dobra = P["joelho0"] + P["joelho"] * max(0, math.cos(a - P["jf"])) ** 1.6
            can = coxa - dobra
            mira("thigh_" + lado, "calf_" + lado, (sx * .05, -math.sin(coxa), -math.cos(coxa)))
            mira("calf_" + lado, "foot_" + lado, (sx * .02, -math.sin(can), -math.cos(can)))
            pe = can * .75 + P["pe"] * math.sin(a)
            fo = PB["foot_" + lado]
            mira("foot_" + lado, "ball_" + lado, (sx * .08, -math.cos(pe * .9), math.sin(pe) * .9 - .38))
            b = -P["braco"] * math.sin(a) + P["braco_c"]      # braco oposto a perna
            mira("upperarm_" + lado, "lowerarm_" + lado, (sx * P["abre"], -math.sin(b), -math.cos(b)))
            c = b + P["cotovelo"] + P["cot_v"] * math.sin(-a)
            mira("lowerarm_" + lado, "hand_" + lado, (sx * (P["abre"] - .32), -math.sin(c), -math.cos(c)))
            gira(PB["hand_" + lado], (PB["middle_01_" + lado].matrix.to_translation() - PB["hand_" + lado].matrix.to_translation()).normalized().rotation_difference(
                (PB["hand_" + lado].matrix.to_translation() - PB["lowerarm_" + lado].matrix.to_translation()).normalized()))
        quadros.append({pb.name: pb.matrix_basis.copy() for pb in PB})
    arm.animation_data.action = act
    for f, q in enumerate(quadros):
        for nm, m in q.items():
            pb = PB[nm]; pb.rotation_mode = "QUATERNION"; pb.matrix_basis = m
            pb.keyframe_insert("rotation_quaternion", frame=f + 1)
            if nm == "pelvis": pb.keyframe_insert("location", frame=f + 1)
    act.use_fake_user = True

# mapa material -> grupo
GR = {"pele": ("pele",), "cabelo": ("cabelo", "cabelo_c", "ponta", "barba", "sobrancelha"), "roupa": ("jaqueta", "jaqueta_e", "manto", "manto_e"),
      "metal": ("lamina", "conta", "ouro", "ouro_e", "aco", "aco_e", "cobre")}
def info(mat):
    bs = next(n for n in mat.node_tree.nodes if n.type == "BSDF_PRINCIPLED"); nome = mat.name.split("_", 1)[1]
    rgb = tuple(bs.inputs["Base Color"].default_value[:3])
    if bs.inputs["Emission Strength"].default_value > 0: return "brilho", tuple(bs.inputs["Emission Color"].default_value[:3])
    for g, l in GR.items():
        if nome in l: return g, rgb
    return "fosco", rgb
malhas = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" for m in o.modifiers)]
if modo == "heroi":
    P_CORRE = dict(baixa=-.035, pulo=.045, fase=.9, quadril=.18, torce=.38, inclina=.36, coxa_c=.30, coxa=.70, joelho0=.32, joelho=1.65, jf=-.15, pe=.25, braco=.72, braco_c=-.18, cotovelo=1.35, cot_v=.25, abre=.22)
    P_ANDA = dict(baixa=-.02, pulo=.016, fase=.9, quadril=.09, torce=.16, inclina=.05, coxa_c=.06, coxa=.42, joelho0=.10, joelho=.85, jf=-.1, pe=.22, braco=.36, braco_c=-.02, cotovelo=.42, cot_v=.12, abre=.20)
    ciclo("correr", 18, P_CORRE); ciclo("andar", 28, P_ANDA)
for a in list(bpy.data.actions):
    if a.name not in MANTER: bpy.data.actions.remove(a)
print("acoes", [a.name for a in bpy.data.actions])
arm.animation_data.action = None; limpa(); upd()
mats = {}
for o in malhas:
    for s in o.material_slots:
        if s.material and s.material.name not in mats: mats[s.material.name] = info(s.material)
princ = {}
for g, rgb in mats.values(): princ[g] = max(princ.get(g, (0, 0, 0)), rgb, key=sum)
grupos = ["fosco", "pele", "cabelo", "roupa", "metal", "brilho"]; novo = {}
for g in grupos:
    m = bpy.data.materials.new("g_" + g); m.use_nodes = True; novo[g] = m
    if g in ("pele", "cabelo", "roupa") and g in princ: m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*princ[g], 1)
# pecas presas a ossos que nao existem (pano simulado a parte no Ruina): passam a seguir um osso real
import numpy as np
ossos = {b.name for b in arm.data.bones}
for o in malhas:
    bons = {g.index for g in o.vertex_groups if g.name in ossos}; orf = []
    for v in o.data.vertices:
        if sum(g.weight for g in v.groups if g.group in bons) < .02: orf.append(v.index)
    if not orf: continue
    ruins = sorted({g.name for g in o.vertex_groups if g.name not in ossos})
    usados = {vi for p in o.data.polygons for vi in p.vertices}
    n = len([i for i in orf if i in usados])
    alvo_o = "head" if any(k in o.name for k in ("dread", "tranca", "mecha", "cabelo", "franja", "pontas")) else "pelvis" if "saia" in o.name else "spine_03"
    if n: print("ORFA", o.name, n, "de", len(o.data.vertices), ruins[:3], "->", alvo_o)
    vg = o.vertex_groups.get(alvo_o) or o.vertex_groups.new(name=alvo_o); vg.add(orf, 1.0, "REPLACE")
    for g in [g for g in o.vertex_groups if g.name not in ossos]: o.vertex_groups.remove(g)
total = sum(len(o.data.polygons) for o in malhas); f = min(1, alvo / (total * 1.9))
for o in malhas:
    if o.data.users > 1: o.data = o.data.copy()
    me = o.data; sl = [mats[s.material.name] for s in o.material_slots]
    at = me.color_attributes.new("Cor", "FLOAT_COLOR", "CORNER"); me.color_attributes.active_color = at; idx = []
    for p in me.polygons:
        g, rgb = sl[min(p.material_index, len(sl) - 1)]; idx.append(grupos.index(g))
        if g in ("pele", "cabelo", "roupa"): rgb = tuple(min(1, a / max(b, 1e-4)) for a, b in zip(rgb, princ[g]))
        for li in p.loop_indices: at.data[li].color = (*rgb, 1)
    me.materials.clear()
    for g in grupos: me.materials.append(novo[g])
    me.polygons.foreach_set("material_index", idx); me.polygons.foreach_set("use_smooth", [True] * len(idx))
    if len(me.polygons) > 250 and f < .95:
        d = o.modifiers.new("dec", "DECIMATE"); d.ratio = max(f, .04); bpy.context.view_layer.objects.active = o
        while o.modifiers[0].name != "dec": bpy.ops.object.modifier_move_up(modifier="dec")
        bpy.ops.object.modifier_apply(modifier="dec")
if modo.startswith("estatua:"):       # congela numa pose e exporta sem esqueleto
    _, ac, fr = modo.split(":"); usa(ac, fr)
    for o in malhas:
        bpy.context.view_layer.objects.active = o
        for m in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=m.name)
        mw = o.matrix_world.copy(); o.parent = None; o.matrix_world = mw
bpy.ops.object.select_all(action="DESELECT")
for o in malhas: o.hide_set(False); o.hide_viewport = False; o.select_set(True)
bpy.context.view_layer.objects.active = malhas[0]; bpy.ops.object.join(); corpo = bpy.context.view_layer.objects.active
if not modo.startswith("estatua:"): arm.hide_set(False); arm.select_set(True)
print("TRIS", sum(len(p.vertices) - 2 for p in corpo.data.polygons), "de", total * 2)
kw = dict(export_animations=False) if modo.startswith("estatua:") else dict(export_animations=True, export_animation_mode="ACTIONS", export_force_sampling=True, export_frame_step=1)
bpy.ops.export_scene.gltf(filepath=dst, export_format="GLB", use_selection=True, export_vertex_color="ACTIVE", export_all_vertex_colors=False, export_yup=True, **kw)
print("OK", os.path.getsize(dst) // 1024, "KB")
