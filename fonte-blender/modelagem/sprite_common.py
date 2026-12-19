"""Sprites 2D pré-renderizados (Ruína Arcana) — parte comum, roda dentro do Blender (bpy).

Uso (via script do personagem, ex. sprite_ysolde.py):
  python sprite_ysolde.py -- --out DIR [--actions idle,jab] [--ss 2] [--spp 16] [--threads 4] [--only acao:i,acao:j]
Para cada ação amostrada a 15 fps renderiza um recorte (render border) da tela ortográfica fixa, faz o
acabamento (contorno de tinta, brilho das emissões, leve realce), reduz para 252 px/m e grava
DIR/frames/<acao>_<NN>.png + DIR/meta/<acao>.json (rect no canvas, origem, ossos em metros).
O empacotamento em páginas é feito por sprite_pack.py.
"""
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from bpy_extras.anim_utils import action_get_channelbag_for_slot

PXM = 252            # px por metro no sprite final
FPS_SRC, FPS_OUT = 30, 15
ACTIONS = ["idle", "walk_fwd", "walk_back", "jab", "cross", "kick_front", "kick_round",
           "hit_high", "hit_low", "block", "knockdown", "victory"]
LOOP = {"idle", "walk_fwd", "walk_back"}
BONES = ["hand_l", "hand_r", "foot_l", "foot_r", "head", "neck_01", "spine_03", "spine_01", "pelvis",
         "thigh_l", "thigh_r", "calf_l", "calf_r", "upperarm_l", "upperarm_r", "lowerarm_l", "lowerarm_r"]
MID = {"hand_l", "hand_r", "foot_l", "foot_r"}
CAM_YAW, CAM_PITCH = 20.0, 6.0          # graus
CANVAS_W, CANVAS_H = 7.0, 3.2           # metros (tela virtual fixa)
CANVAS_CENTER = Vector((0.0, 0.0, 1.15))  # ponto do mundo no centro da tela virtual
MARGIN = 12                             # px finais em volta da malha (contorno + brilho)

KEY_COL = (1.0, 0.86, 0.72)
RIM_COL = (0.62, 0.42, 1.0)
INK = np.array([0.045, 0.025, 0.07], np.float32)


def parse_args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = dict(out=None, actions=",".join(ACTIONS), ss=2, spp=16, threads=4, only="")
    i = 0
    while i < len(a):
        k = a[i].lstrip("-"); o[k] = a[i + 1]; i += 2
    o["ss"] = int(o["ss"]); o["spp"] = int(o["spp"]); o["threads"] = int(o["threads"])
    o["actions"] = [x for x in o["actions"].split(",") if x]
    o["only"] = {tuple(x.split(":")) for x in o["only"].split(",") if x}
    return o


# ---------------------------------------------------------------- cena
def view_dirs():
    y, p = math.radians(CAM_YAW), math.radians(CAM_PITCH)
    d = Vector((math.cos(y) * math.cos(p), math.sin(y) * math.cos(p), -math.sin(p)))  # câmera -> personagem
    right = Vector((d.y, -d.x, 0)).normalized()     # direita da tela (~ -Y)
    up = right.cross(d).normalized()
    return d, right, up


def area(sc, name, loc, target, energy, size, col, size_y=None, spread=None):
    ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = col
    if size_y:
        ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
    else:
        ld.shape = "DISK"; ld.size = size
    if spread: ld.spread = math.radians(spread)
    ob = bpy.data.objects.new(name, ld); sc.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    return ob


def setup_scene(opt):
    sc = bpy.context.scene
    ss = opt["ss"]
    for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o)
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent is None and o.name.lower().startswith(("floor", "plane", "chao")):
            bpy.data.objects.remove(o)
    d, right, up = view_dirs()
    cam = bpy.data.objects.new("SpriteCam", bpy.data.cameras.new("SpriteCam")); sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = CANVAS_W; cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_start = 0.1; cam.data.clip_end = 40
    cam.location = CANVAS_CENTER - d * 15
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    bpy.context.view_layer.update()
    r = sc.render
    r.resolution_x = int(round(CANVAS_W * PXM)) * ss; r.resolution_y = int(round(CANVAS_H * PXM)) * ss
    r.resolution_percentage = 100; r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.film_transparent = True
    r.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"; cy.samples = opt["spp"]; cy.use_adaptive_sampling = True; cy.adaptive_threshold = 0.02
    cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    cy.denoising_prefilter = "ACCURATE"
    cy.max_bounces = 6; cy.diffuse_bounces = 2; cy.glossy_bounces = 3; cy.transmission_bounces = 2
    cy.transparent_max_bounces = 4; cy.caustics_reflective = False; cy.caustics_refractive = False
    cy.sample_clamp_indirect = 6.0
    cy.filter_width = 1.2
    r.threads_mode = "FIXED"; r.threads = opt["threads"]
    r.use_persistent_data = True
    sc.view_settings.view_transform = "AgX"; sc.view_settings.look = "AgX - Punchy"
    sc.view_settings.exposure = 0.2; sc.view_settings.gamma = 1.0
    # ---- luzes: principal quente (cima/frente/esquerda da tela), contraluz violeta, preenchimento fraco
    T = Vector((0, 0, 1.05))
    left = -right; toward = Vector((-d.x, -d.y, 0)).normalized(); away = -toward
    area(sc, "Key", T + (left * 0.8 + toward * 0.75 + Vector((0, 0, 1.1))).normalized() * 6.0, T, 3600, 1.2, KEY_COL)
    area(sc, "RimA", T + (away * 1.0 + left * 0.55 + Vector((0, 0, 0.55))).normalized() * 5.0, T + Vector((0, 0, 0.2)),
         2400, 1.0, RIM_COL)
    area(sc, "RimB", T + (away * 1.0 - left * 0.75 + Vector((0, 0, 0.25))).normalized() * 5.0, T, 1900, 1.0, RIM_COL)
    area(sc, "Fill", T + (toward * 1.0 - left * 0.6 + Vector((0, 0, -0.1))).normalized() * 6.0, T, 260, 4.0,
         (0.55, 0.5, 0.85))
    # ---- mundo: ambiente roxo fraco; raios de brilho veem um céu de crepúsculo (dá reflexo aos metais)
    w = bpy.data.worlds.new("SpriteWorld"); sc.world = w
    if hasattr(w, "use_nodes"): w.use_nodes = True
    nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    lp = nt.nodes.new("ShaderNodeLightPath")
    amb = nt.nodes.new("ShaderNodeBackground"); amb.inputs[0].default_value = (0.36, 0.25, 0.62, 1); amb.inputs[1].default_value = 0.16
    # céu para reflexos: gradiente vertical
    tc = nt.nodes.new("ShaderNodeTexCoord"); sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"] if False else tc.outputs["Normal"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    mp = nt.nodes.new("ShaderNodeMapRange"); mp.inputs[1].default_value = -1; mp.inputs[2].default_value = 1
    nt.links.new(sep.outputs["Z"], mp.inputs[0]); nt.links.new(mp.outputs[0], ramp.inputs[0])
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0; cr.elements[0].color = (0.09, 0.06, 0.15, 1)
    cr.elements[1].position = 1.0; cr.elements[1].color = (0.30, 0.36, 0.95, 1)
    e = cr.elements.new(0.46); e.color = (0.16, 0.10, 0.22, 1)
    e = cr.elements.new(0.53); e.color = (1.0, 0.62, 0.45, 1)
    e = cr.elements.new(0.64); e.color = (0.50, 0.36, 0.88, 1)
    sky = nt.nodes.new("ShaderNodeBackground"); sky.inputs[1].default_value = 1.35
    nt.links.new(ramp.outputs[0], sky.inputs[0])
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Glossy Ray"], mix.inputs[0])
    nt.links.new(amb.outputs[0], mix.inputs[1]); nt.links.new(sky.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs[0])
    # ---- passes + compositor (arquivos separados por passe)
    vl = sc.view_layers[0]
    vl.use_pass_z = True; vl.use_pass_normal = True; vl.use_pass_emit = True
    r.use_compositing = True; r.compositor_device = "CPU"; r.compositor_precision = "FULL"
    ng = bpy.data.node_groups.new("SpriteComp", "CompositorNodeTree"); sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    fo = ng.nodes.new("CompositorNodeOutputFile")
    fo.format.media_type = "IMAGE"; fo.format.file_format = "OPEN_EXR"; fo.format.color_depth = "32"; fo.format.exr_codec = "NONE"
    fo.format.color_mode = "RGBA"
    fo.file_output_items.clear()
    for nm, st in (("combined", "RGBA"), ("depth", "FLOAT"), ("normal", "VECTOR"), ("emit", "RGBA")):
        fo.file_output_items.new(st, nm)
    ng.links.new(rl.outputs["Image"], fo.inputs["combined"])
    ng.links.new(rl.outputs["Depth"], fo.inputs["depth"])
    ng.links.new(rl.outputs["Normal"], fo.inputs["normal"])
    ng.links.new(rl.outputs["Emission"], fo.inputs["emit"])
    return cam, fo


# ---------------------------------------------------------------- projeção
class Proj:
    def __init__(self, cam, sc, ss):
        self.M = np.array(cam.matrix_world.inverted(), np.float64)
        self.resx, self.resy = sc.render.resolution_x, sc.render.resolution_y
        self.ss = ss
        self.k = self.resx / cam.data.ortho_scale      # px (supersample) por metro

    def px(self, P):
        """pontos (N,3) do mundo -> pixels do canvas FINAL (x para a direita, y para baixo)."""
        P = np.asarray(P, np.float64).reshape(-1, 3)
        c = P @ self.M[:3, :3].T + self.M[:3, 3]
        x = c[:, 0] * self.k + 0.5 * self.resx
        yb = c[:, 1] * self.k + 0.5 * self.resy
        return np.stack([x, self.resy - yb], 1) / self.ss


# ---------------------------------------------------------------- correção de giro (tronco/pelve)
def _yaw(R):
    f = R @ Vector((0, -1, 0))
    return math.degrees(math.atan2(-f.x, -f.y))


def soft_floor(x, lim, k):
    z = (x - lim) / k
    return lim + k * (math.log1p(math.exp(z)) if z < 30 else z)


def limit_twist(arm, act_name, lim_p=-50.0, lim_c=-45.0, knee=8.0, support=None, keep_arms=True, log=print):
    """Limita o giro (em torno do eixo vertical) da pelve e do peito para as costas não virarem para a câmera.
    Pernas e braços mantêm a direção no mundo (o golpe continua indo para a frente); se 'support' for dado
    (ex. 'thigh_l'), a pelve é transladada para o pé de apoio não escorregar."""
    sc = bpy.context.scene
    act = bpy.data.actions[act_name]
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
    cb = action_get_channelbag_for_slot(act, act.slots[0])
    fc = {}
    for c in cb.fcurves: fc.setdefault(c.data_path, {})[c.array_index] = c
    P = arm.pose.bones
    n = int(act.frame_range[1])
    upd = []
    for f in range(1, n + 1):
        sc.frame_set(f)
        R = {b: P[b].matrix.to_quaternion() for b in ("pelvis", "spine_01", "spine_02", "spine_03", "thigh_l", "thigh_r",
                                                       "upperarm_l", "upperarm_r")}
        yp = _yaw(P["pelvis"].matrix.to_3x3() @ P["pelvis"].bone.matrix_local.to_3x3().inverted())
        yc = _yaw(P["spine_03"].matrix.to_3x3() @ P["spine_03"].bone.matrix_local.to_3x3().inverted())
        dp = soft_floor(yp, lim_p, knee) - yp
        yc2 = soft_floor(yc + dp, lim_c, knee)          # peito depois de herdar a correção da pelve
        dc = yc2 - yc
        G = lambda deg: Quaternion((0, 0, 1), -math.radians(deg))
        Gt = {"pelvis": G(dp), "spine_01": G(dp + (dc - dp) / 3), "spine_02": G(dp + 2 * (dc - dp) / 3),
              "spine_03": G(dc), "thigh_l": Quaternion(), "thigh_r": Quaternion()}
        Cp = {"pelvis": Quaternion(), "spine_01": G(dp), "spine_02": Gt["spine_01"], "spine_03": Gt["spine_02"],
              "thigh_l": G(dp), "thigh_r": G(dp)}
        if keep_arms:
            Gt["upperarm_l"] = Gt["upperarm_r"] = Quaternion(); Cp["upperarm_l"] = Cp["upperarm_r"] = G(dc)
        newq = {}
        for b in Gt:
            Ro = R[b]
            X = Ro.inverted() @ Cp[b].inverted() @ Gt[b] @ Ro
            newq[b] = P[b].rotation_quaternion @ X
        shift = Vector((0, 0, 0))
        if support:
            h = P["pelvis"].head; t = P[support].head
            t2 = h + G(dp) @ (t - h)
            shift = -(t2 - t); shift.z = 0
        upd.append((f, newq, shift, yp, yc, dp, dc))
    for f, newq, shift, yp, yc, dp, dc in upd:
        for b, q in newq.items():
            curves = fc.get(f'pose.bones["{b}"].rotation_quaternion')
            for i in range(4):
                kp = curves[i].keyframe_points[f - 1]; kp.co[1] = q[i]; kp.handle_left[1] = q[i]; kp.handle_right[1] = q[i]
        if shift.length > 0:
            rest_q = arm.data.bones["pelvis"].matrix_local.to_quaternion()
            dl = rest_q.inverted() @ shift
            curves = fc['pose.bones["pelvis"].location']
            for i in range(3):
                kp = curves[i].keyframe_points[f - 1]; kp.co[1] += dl[i]; kp.handle_left[1] += dl[i]; kp.handle_right[1] += dl[i]
    for d in fc.values():
        for c in d.values(): c.update()
    log("TWIST %s: %s" % (act_name, " ".join("%d:%+.0f/%+.0f" % (u[0], u[5], u[6]) for u in upd if abs(u[5]) + abs(u[6]) > 2)))


# ---------------------------------------------------------------- pós-processo (numpy)
def load_exr(path, ch):
    im = bpy.data.images.load(path)
    w, h = im.size
    a = np.empty(w * h * 4, np.float32); im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    a = a.reshape(h, w, 4)[::-1]     # linha 0 = topo
    return a[..., :ch] if ch < 4 else a


def shift(a, dy, dx, fill=0):
    out = np.full_like(a, fill)
    h, w = a.shape[:2]
    ys, yd = (slice(0, h - dy), slice(dy, h)) if dy >= 0 else (slice(-dy, h), slice(0, h + dy))
    xs, xd = (slice(0, w - dx), slice(dx, w)) if dx >= 0 else (slice(-dx, w), slice(0, w + dx))
    out[yd, xd] = a[ys, xs]
    return out


def disk_max(a, r):
    out = a.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy <= r * r + 0.5 and (dx or dy):
                out = np.maximum(out, shift(a, dy, dx))
    return out


def box_blur(a, r):
    if r < 1: return a
    pad = [(r + 1, r), (0, 0)] + [(0, 0)] * (a.ndim - 2)
    c = np.cumsum(np.pad(a, pad, mode="constant"), 0)
    a = (c[2 * r + 1:] - c[:-2 * r - 1]) / (2 * r + 1)
    pad = [(0, 0), (r + 1, r)] + [(0, 0)] * (a.ndim - 2)
    c = np.cumsum(np.pad(a, pad, mode="constant"), 1)
    return (c[:, 2 * r + 1:] - c[:, :-2 * r - 1]) / (2 * r + 1)


def gauss(a, r):
    for _ in range(3): a = box_blur(a, max(1, int(r / 1.7)))
    return a


def to_display(lin):
    """aprox. de exibição (só para o brilho): tonemap suave + sRGB."""
    x = lin / (1.0 + lin * 0.6)
    return np.where(x <= 0.0031308, x * 12.92, 1.055 * np.power(np.clip(x, 0.0031308, None), 1 / 2.4) - 0.055)


def finish(col, alpha, depth, normal, emit, ss, style):
    """col: RGB de exibição (straight) HxWx3, alpha HxW, depth HxW (m), normal HxWx3, emit linear HxWx3.
    Retorna RGBA float (straight) na resolução supersample."""
    A = alpha
    solid = A > 0.5
    # ---- realce de cor: saturação + contraste leve (em torno do meio-tom)
    lum = (col * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(-1, keepdims=True)
    col = np.clip(lum + (col - lum) * style.get("sat", 1.12), 0, 1)
    col = np.clip(0.5 + (col - 0.5) * style.get("contrast", 1.06), 0, 1)
    # ---- brilho das emissões (bloom) em exibição
    E = to_display(np.clip(emit, 0, 50)) * style.get("glow_gain", 1.0)
    g = gauss(E, 3 * ss) * 0.55 + gauss(E, 9 * ss) * 0.45
    # ---- contornos de tinta
    BIG = 1e3
    Z = np.where(solid, depth, BIG).astype(np.float32)
    N = normal / np.maximum(np.linalg.norm(normal, axis=-1, keepdims=True), 1e-6)
    zedge = np.zeros_like(A); nedge = np.zeros_like(A)
    for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
        Zs = shift(Z, dy, dx, BIG)
        dz = np.abs(Z - Zs)
        both = solid & (Zs < BIG)
        thr = style.get("zthr", 0.05) + 0.015 * np.minimum(Z, Zs)
        zedge = np.maximum(zedge, (both & (dz > thr)).astype(np.float32))
        Ns = shift(N, dy, dx)
        dot = (N * Ns).sum(-1)
        nedge = np.maximum(nedge, (both & (dot < style.get("ncos", 0.55))).astype(np.float32))
    w_sil = style.get("w_sil", 2) * ss // 2 + (1 if ss > 1 else 0)
    outer = np.clip(disk_max(A, w_sil) - A, 0, 1)
    inner = np.clip(A - (-disk_max(-A, max(1, ss // 2))), 0, 1)     # borda interna fina
    zl = disk_max(zedge, max(1, ss // 2))
    nl = nedge * style.get("crease", 0.55)
    line = np.clip(np.maximum.reduce([outer, inner * 0.9, zl * 0.95, nl]), 0, 1)
    # tinta escura, puxada para a cor do objeto (mais viva que preto puro)
    ink = INK + col * 0.18
    # ---- composição (premultiplicada)
    P = col * A[..., None]
    P = P * (1 - line[..., None]) + ink * line[..., None]
    a2 = np.maximum(A, line)
    P = P + g * (1 - line[..., None] * 0.6)
    glow_a = np.clip((g.max(-1)) * 0.9, 0, 1)
    a3 = np.clip(a2 + glow_a * (1 - a2), 0, 1)
    return P, a3


def downsample(P, A, ss):
    if ss == 1: return P, A
    h, w = A.shape
    h2, w2 = h // ss, w // ss
    P = P[:h2 * ss, :w2 * ss].reshape(h2, ss, w2, ss, 3).mean((1, 3))
    A = A[:h2 * ss, :w2 * ss].reshape(h2, ss, w2, ss).mean((1, 3))
    return P, A


def save_rgba(path, P, A):
    from PIL import Image
    a = np.clip(A, 0, 1)
    c = np.where(a[..., None] > 1e-4, P / np.maximum(a[..., None], 1e-4), 0)
    rgba = np.concatenate([np.clip(c, 0, 1), a[..., None]], -1)
    Image.fromarray((rgba * 255 + 0.5).astype(np.uint8), "RGBA").save(path, optimize=False, compress_level=3)


# ---------------------------------------------------------------- render de uma ação
def mesh_points(objs):
    dg = bpy.context.evaluated_depsgraph_get()
    pts = []
    for o in objs:
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3); M = np.array(oe.matrix_world, np.float32)
        pts.append(co @ M[:3, :3].T + M[:3, 3]); oe.to_mesh_clear()
    return np.concatenate(pts, 0)


def render_actions(char_id, arm, opt, style, log=print, ground=True):
    sc = bpy.context.scene
    ss = opt["ss"]
    cam, fo = setup_scene(opt)
    pr = Proj(cam, sc, ss)
    out = opt["out"]; os.makedirs(out + "/frames", exist_ok=True); os.makedirs(out + "/meta", exist_ok=True)
    tmp = out + "/tmp/"; os.makedirs(tmp, exist_ok=True)
    fo.directory = tmp
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.parent == arm]
    W, H = sc.render.resolution_x // ss, sc.render.resolution_y // ss
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    for an in opt["actions"]:
        act = bpy.data.actions[an]
        arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
        n = int(round(act.frame_range[1]))
        src_frames = list(range(1, n + 1, 2))
        sc.frame_set(1)
        root = arm.matrix_world @ arm.pose.bones["pelvis"].head
        org = pr.px([(root.x, root.y, 0.0)])[0]
        meta = {"acao": an, "loop": an in LOOP, "origem_canvas": [float(org[0]), float(org[1])], "quadros": []}
        old = {}
        mp = out + "/meta/%s.json" % an
        if opt["only"] and os.path.exists(mp):
            old = {q["i"]: q for q in json.load(open(mp))["quadros"]}
        for i, f in enumerate(src_frames):
            if opt["only"] and (an, str(i)) not in opt["only"]:
                if i in old: meta["quadros"].append(old[i])
                continue
            t0 = time.time()
            arm.location.z = 0.0
            sc.frame_set(f)
            if ground:          # pés no chão: o ponto mais baixo da malha vai para z = 0
                wp = mesh_points(meshes); arm.location.z = -float(wp[:, 2].min()); sc.frame_set(f)
            pts = pr.px(mesh_points(meshes))
            x0 = int(math.floor(pts[:, 0].min())) - MARGIN; x1 = int(math.ceil(pts[:, 0].max())) + MARGIN
            y0 = int(math.floor(pts[:, 1].min())) - MARGIN; y1 = int(math.ceil(pts[:, 1].max())) + MARGIN
            if x0 < 0 or y0 < 0 or x1 > W or y1 > H:
                log("AVISO recorte fora do canvas", an, i, x0, y0, x1, y1)
            x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W, x1), min(H, y1)
            R = sc.render
            Wf, Hf = W * ss, H * ss
            R.border_min_x = (x0 * ss + 0.3) / Wf; R.border_max_x = (x1 * ss + 0.3) / Wf
            R.border_min_y = ((H - y1) * ss + 0.3) / Hf; R.border_max_y = ((H - y0) * ss + 0.3) / Hf
            for fn in os.listdir(tmp): os.remove(tmp + fn)
            fo.file_name = "f_"
            bpy.ops.render.render(write_still=False)
            def find(key):
                for fn in os.listdir(tmp):
                    if key in fn: return tmp + fn
                raise RuntimeError("passe não encontrado: " + key + str(os.listdir(tmp)))
            comb = load_exr(find("combined"), 4)
            hh, ww = comb.shape[:2]
            if (ww, hh) != ((x1 - x0) * ss, (y1 - y0) * ss):
                log("AVISO tamanho", ww, hh, (x1 - x0) * ss, (y1 - y0) * ss)
            depth = load_exr(find("depth"), 1)[..., 0]
            normal = load_exr(find("normal"), 3)
            emit = load_exr(find("emit"), 3)
            A = np.clip(comb[..., 3], 0, 1)
            lin = np.where(A[..., None] > 1e-4, comb[..., :3] / np.maximum(A[..., None], 1e-4), 0)
            col = display(lin, sc)
            P, A2 = finish(col, A, depth, normal, emit, ss, style)
            P, A2 = downsample(P, A2, ss)
            name = "%s_%02d.png" % (an, i)
            save_rgba(out + "/frames/" + name, P, A2)
            ossos = {}
            for b in BONES:
                pb = arm.pose.bones[b]
                p = (pb.head + pb.tail) / 2 if b in MID else pb.head
                q = pr.px([tuple(arm.matrix_world @ p)])[0]
                ossos[b] = [round(float((q[0] - org[0]) / PXM), 4), round(float(-(q[1] - org[1]) / PXM), 4)]
            meta["quadros"].append({"i": i, "src": f, "arquivo": name, "rect_canvas": [x0, y0, x1 - x0, y1 - y0],
                                    "origem": [float(org[0] - x0), float(org[1] - y0)], "ossos": ossos})
            log("FRAME %s %d (src %d) %dx%d %.1fs" % (an, i, f, x1 - x0, y1 - y0, time.time() - t0))
        meta["quadros"].sort(key=lambda q: q["i"])
        json.dump(meta, open(mp, "w"), indent=1)


# conversão linear -> exibição usando o próprio OCIO do Blender (AgX + look) via imagem temporária
_DISP = {}
def display(lin, sc):
    """Aplica a transformação de vista da cena (AgX/Punchy) em numpy, por tabela 3D construída uma vez no Blender."""
    lut = _DISP.get("lut")
    if lut is None:
        lut = build_lut(sc); _DISP["lut"] = lut
    return apply_lut(lin, lut)


LUT_N = 33
def _shaper(x):   # linear -> [0,1] em log2 (-10..+7 EV em torno de 0.18)
    return np.clip((np.log2(np.maximum(x, 1e-6) / 0.18) + 10) / 17.0, 0, 1)


def build_lut(sc):
    n = LUT_N
    g = np.linspace(0, 1, n, dtype=np.float32)
    lin = 0.18 * np.power(2.0, g * 17.0 - 10).astype(np.float32)
    r, gg, b = np.meshgrid(lin, lin, lin, indexing="ij")
    rgb = np.stack([r, gg, b], -1).reshape(-1, 3)
    w = n * n; h = n
    im = bpy.data.images.new("_lut", w, h, alpha=False, float_buffer=True)
    px = np.ones((h * w, 4), np.float32); px[:, :3] = rgb
    im.pixels.foreach_set(px.ravel())
    p = "/tmp/_sprite_lut_%d.png" % os.getpid()
    s = sc.render.image_settings
    old = (s.file_format, s.color_depth, s.color_mode)
    s.file_format = "PNG"; s.color_depth = "16"; s.color_mode = "RGB"
    im.save_render(p, scene=sc)
    s.file_format, s.color_depth, s.color_mode = old
    bpy.data.images.remove(im)
    im2 = bpy.data.images.load(p); im2.colorspace_settings.name = "Non-Color"
    a = np.empty(w * h * 4, np.float32); im2.pixels.foreach_get(a); bpy.data.images.remove(im2)
    a = a.reshape(h, w, 4)[..., :3]          # linha 0 = primeira linha do Blender (ir = 0)
    return a.reshape(n, n, n, 3)


def apply_lut(lin, lut):
    n = lut.shape[0]
    u = _shaper(lin) * (n - 1)
    i0 = np.clip(np.floor(u).astype(np.int32), 0, n - 2); f = u - i0
    out = np.zeros(lin.shape, np.float32)
    for dr in (0, 1):
        wr = f[..., 0] if dr else 1 - f[..., 0]
        for dg in (0, 1):
            wg = f[..., 1] if dg else 1 - f[..., 1]
            for db in (0, 1):
                wb = f[..., 2] if db else 1 - f[..., 2]
                out += (wr * wg * wb)[..., None] * lut[i0[..., 0] + dr, i0[..., 1] + dg, i0[..., 2] + db]
    return out
