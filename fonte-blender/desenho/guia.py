"""Guia de desenho tirada do modelo: o que é cada parte (material e peça), para onde a superfície olha, profundidade e onde cada luz bate.
uso: python guia.py <modelo.blend> <ação:quadro> <yaw> <pitch> <largura em m> <dx> <dy> <giro> <saida.npz> [osso:x,y,z;osso:...] [rosto [perfil] [sem=peça]]  (giros extras em graus, no eixo do mundo visto da câmera)
rosto = guia do retrato pequeno: o giro passa a ser contado a partir da cara (com `perfil` fica o da câmera), a imagem é quadrada e sai com os braços soltos ao lado do corpo, para nenhuma mão ou arma tapar a cara"""
import bpy, sys, math, os, zlib
import numpy as np
from mathutils import Vector, Matrix
b, pose, yaw, pit, esc, dx, dy, rol, sai = sys.argv[1:10]; yaw, pit, esc, dx, dy, rol = map(float, (yaw, pit, esc, dx, dy, rol)); EX = sys.argv[10] if len(sys.argv) > 10 else ""; ROSTO = "rosto" in sys.argv[11:]
W, H = (1000, 1000) if ROSTO else (928, 712)
bpy.ops.wm.open_mainfile(filepath=b); sc = bpy.context.scene
for a in sys.argv[11:]:
    if a.startswith("sem="): bpy.data.objects.remove(bpy.data.objects[a[4:]])
arm = next(o for o in bpy.data.objects if o.type == "ARMATURE")
ac, q = pose.split(":"); act = bpy.data.actions[ac]; arm.animation_data_create(); arm.animation_data.action = act
try: arm.animation_data.action_slot = act.slots[0]
except Exception: pass
sc.frame_set(int(q)); bpy.context.view_layer.update()
if ROSTO and "perfil" not in sys.argv[11:]:      # a câmera segue a cara: todo mundo no mesmo ângulo, com os dois olhos à vista
    pb = arm.pose.bones["head"]; f = (pb.matrix.to_3x3() @ pb.bone.matrix_local.to_3x3().inverted()) @ Vector((0, -1, 0)); yaw = math.degrees(math.atan2(f.x, -f.y)) - yaw; pit = max(-12, min(8, math.degrees(math.asin(f.normalized().z)) * .5 + pit)); print("CARA", round(yaw), round(pit))
y, t = math.radians(yaw), math.radians(pit); d = Vector((math.sin(y) * math.cos(t), -math.cos(y) * math.cos(t), math.sin(t)))
m = d.to_track_quat("Z", "Y").to_matrix().to_4x4() @ Matrix.Rotation(math.radians(rol), 4, "Z"); r, u = m.col[0].xyz.copy(), m.col[1].xyz.copy()
if EX or ROSTO:
    arm.animation_data.action = None      # solta a animação: a pose fica e dá para girar os ossos
    for e in filter(None, EX.split(";")):
        o, v = e.split(":"); a = [math.radians(float(x)) for x in v.split(",")]; pb = arm.pose.bones[o]; M = arm.matrix_world @ pb.matrix; c = M.translation.copy()
        R = Matrix.Rotation(a[2], 4, d) @ Matrix.Rotation(a[1], 4, u) @ Matrix.Rotation(a[0], 4, r)
        pb.matrix = arm.matrix_world.inverted() @ (Matrix.Translation(c) @ R @ Matrix.Translation(-c) @ M); bpy.context.view_layer.update()
if ROSTO:
    A = arm.matrix_world; onde = lambda o: A @ arm.pose.bones[o].head; meio_ = (onde("upperarm_l") + onde("upperarm_r")) / 2
    for s in "lr":
        fora = onde("upperarm_" + s) - meio_; fora.z = 0; fora.normalize()
        for o, f, a in (("upperarm_", "lowerarm_", .20), ("lowerarm_", "hand_", .06)):
            pb = arm.pose.bones[o + s]; c = onde(o + s); q_ = (onde(f + s) - c).rotation_difference(fora * a - Vector((0, 0, 1))); pb.matrix = A.inverted() @ (Matrix.Translation(c) @ q_.to_matrix().to_4x4() @ Matrix.Translation(-c) @ A @ pb.matrix); bpy.context.view_layer.update()
h = arm.matrix_world @ arm.pose.bones["head"].head; m.translation = h + d * 10 + r * dx + u * dy
for o in list(bpy.data.objects):
    if o.type in ("LIGHT", "CAMERA"): bpy.data.objects.remove(o)
cam = bpy.data.objects.new("c", bpy.data.cameras.new("c")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = "ORTHO"; cam.data.ortho_scale = esc; cam.matrix_world = m
sc.render.engine = "CYCLES"; C = sc.cycles; C.use_denoising = False; C.pixel_filter_type = "BOX"; C.filter_width = .01; C.max_bounces = 0; C.use_adaptive_sampling = False
R_ = sc.render; R_.use_compositing = False; R_.use_freestyle = False; R_.resolution_x, R_.resolution_y, R_.resolution_percentage = W, H, 100; R_.film_transparent = True; R_.image_settings.file_format = "OPEN_EXR"; R_.image_settings.color_mode = "RGBA"; R_.image_settings.color_depth = "32"; R_.threads_mode = "FIXED"; R_.threads = 1
wd = bpy.data.worlds.new("w"); sc.world = wd; wd.use_nodes = True; wd.node_tree.nodes["Background"].inputs[1].default_value = 0
def faz(spp=1):
    C.samples = spp; f = sai + ".exr"; R_.filepath = f; bpy.ops.render.render(write_still=True); i = bpy.data.images.load(f); i.colorspace_settings.name = "Non-Color"; a = np.array(i.pixels[:], np.float32).reshape(H, W, 4)[::-1]; bpy.data.images.remove(i); os.remove(f); return a
def mat(nome, monta):
    M = bpy.data.materials.new(nome); M.use_nodes = True; N = M.node_tree; N.nodes.clear(); o = N.nodes.new("ShaderNodeOutputMaterial"); monta(N, o); return M
VL = bpy.context.view_layer; Z = {}
def luz(N, o): s = N.nodes.new("ShaderNodeBsdfDiffuse"); s.inputs[0].default_value = (1, 1, 1, 1); N.links.new(s.outputs[0], o.inputs[0])
VL.material_override = mat("luz", luz)
for cor, v in (((1, 0, 0), (.9, .30, -.12)), ((0, 1, 0), (-.75, .45, .55)), ((0, 0, 1), (.25, .85, .5))):      # sol baixo de trás; de frente pela esquerda; de cima
    l = bpy.data.objects.new("l", bpy.data.lights.new("l", "SUN")); sc.collection.objects.link(l); l.data.energy = math.pi; l.data.angle = 0; l.data.color = cor; w = r * v[0] + u * v[1] + d * v[2]; l.matrix_world = w.to_track_quat("Z", "Y").to_matrix().to_4x4()
a = faz(4); Z["luz"] = a[..., :3]; Z["alfa"] = a[..., 3]
def normal(N, o):
    g = N.nodes.new("ShaderNodeNewGeometry"); t = N.nodes.new("ShaderNodeVectorTransform"); t.vector_type = "NORMAL"; t.convert_from, t.convert_to = "WORLD", "CAMERA"; e = N.nodes.new("ShaderNodeEmission"); N.links.new(g.outputs["Normal"], t.inputs[0]); N.links.new(t.outputs[0], e.inputs[0]); N.links.new(e.outputs[0], o.inputs[0])
def meio(N, o):      # normal/2+.5 (a emissão não guarda negativo)
    normal(N, o); e = next(n for n in N.nodes if n.type == "EMISSION"); t = next(n for n in N.nodes if n.type == "VECT_TRANSFORM"); v = N.nodes.new("ShaderNodeVectorMath"); v.operation = "MULTIPLY_ADD"; v.inputs[1].default_value = (.5,) * 3; v.inputs[2].default_value = (.5,) * 3; N.links.new(t.outputs[0], v.inputs[0]); N.links.new(v.outputs[0], e.inputs[0])
VL.material_override = mat("nor", meio); Z["nor"] = faz()[..., :3] * 2 - 1
def fundo(N, o): c = N.nodes.new("ShaderNodeCameraData"); e = N.nodes.new("ShaderNodeEmission"); N.links.new(c.outputs["View Z Depth"], e.inputs[0]); N.links.new(e.outputs[0], o.inputs[0])
VL.material_override = mat("fun", fundo); Z["prof"] = faz()[..., 0]
def ao(N, o): c = N.nodes.new("ShaderNodeAmbientOcclusion"); c.samples = 4; c.inputs["Distance"].default_value = .12; e = N.nodes.new("ShaderNodeEmission"); N.links.new(c.outputs["AO"], e.inputs[0]); N.links.new(e.outputs[0], o.inputs[0])
VL.material_override = mat("ao", ao); Z["ao"] = faz(12)[..., 0]
VL.material_override = None; pecas = [o for o in bpy.data.objects if o.type == "MESH"]; MATS = sorted({s.material for o in pecas for s in o.material_slots if s.material}, key=lambda M: M.name); nomes = []; cores = []
def cor_pura(brilho):      # a cor da textura sem luz nenhuma; brilho = só o que acende sozinho
    for M in MATS:
        if not M.use_nodes: continue
        N = M.node_tree; B = next((n for n in N.nodes if n.type == "BSDF_PRINCIPLED"), None); o = next((n for n in N.nodes if n.type == "OUTPUT_MATERIAL" and n.is_active_output), None)
        if not B or not o: print("SEM PRINCIPLED", M.name); continue
        e = N.nodes.get("_puro") or N.nodes.new("ShaderNodeEmission"); e.name = "_puro"
        for i in (0, 1):
            for l in list(e.inputs[i].links): N.links.remove(l)
        e.inputs[1].default_value = 1
        for i, s in ((0, "Emission Color" if brilho else "Base Color"),) + (((1, "Emission Strength"),) if brilho else ()):
            q = B.inputs[s]
            if q.is_linked: N.links.new(q.links[0].from_socket, e.inputs[i])
            else: e.inputs[i].default_value = q.default_value
        N.links.new(e.outputs[0], o.inputs[0])
sc.view_settings.view_transform = "Standard"; cor_pura(False); Z["cor"] = faz(2)[..., :3].astype(np.float16); cor_pura(True); Z["emi"] = np.clip(faz(2)[..., :3], 0, 8).astype(np.float16)
for k, o in enumerate(pecas): o.pass_index = k + 1
for M in MATS:
    B = next((n for n in M.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None) if M.use_nodes else None; cores.append(list(B.inputs["Base Color"].default_value[:3]) if B else list(M.diffuse_color[:3])); nomes.append(M.name); k = len(nomes)
    M.use_nodes = True; N = M.node_tree; N.nodes.clear(); o = N.nodes.new("ShaderNodeOutputMaterial"); e = N.nodes.new("ShaderNodeEmission"); i = N.nodes.new("ShaderNodeObjectInfo"); c = N.nodes.new("ShaderNodeCombineXYZ"); c.inputs[0].default_value = k; N.links.new(i.outputs["Object Index"], c.inputs[1]); N.links.new(c.outputs[0], e.inputs[0]); N.links.new(e.outputs[0], o.inputs[0])
a = faz(); Z["mat"] = np.rint(a[..., 0]).astype(np.int16); Z["peca"] = np.rint(a[..., 1]).astype(np.int16)
def tela(p): p = m.inverted() @ p; return [p.x / esc * W + W / 2, H / 2 - p.y / esc * W]
np.savez_compressed(sai, nomes=np.array(nomes), cores=np.array(cores), pecas=np.array([o.name for o in pecas]), ossos=np.array([b_.name for b_ in arm.pose.bones if not b_.name.startswith("pano_")]), xy=np.array([tela(arm.matrix_world @ b_.head) for b_ in arm.pose.bones if not b_.name.startswith("pano_")]), **Z)
print("GUIA OK", len(nomes), "materiais")
