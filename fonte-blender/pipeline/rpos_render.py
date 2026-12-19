"""Ruína Arcana — RENDER DA POSIÇÃO DE REPOUSO (rpos) para as skins. Recriado em 17/12 a partir de pixel_render.py
(o skin_rpos_render.py original não veio no zip). Mesmo enquadramento/quadros do pixel_render; grava só
<out>/raw/<acao>_NN.npz com alpha + rpos (posição de repouso, espaço da armature, float32) e <out>/rest_bones.json.
uso: blender -b --python rpos_render.py -- --id iskra --out C:/home/ruina/rev/e_raw/iskra [--actions ...]

Texto original do pixel_render:

uso: /home/ruina/bvenv/bin/python pixel_render.py -- --id ysolde|morrowen --out /home/ruina/work/out/pixelB/<id>
         [--actions a,b,...] [--only acao:i,...] [--blend arquivo.blend] [--ss 4] [--threads 2] [--nopack 1]

Para cada ação do anim.blend (TODAS por padrão, inclusive ações novas), amostrada a 15 fps (1 de cada 2 quadros
de 30 fps), renderiza no Cycles só PASSES de leitura (1 amostra, sem luz, sem rebatimento): alfa, profundidade,
albedo (AOV), normal geométrica (AOV), índice de material (AOV) e emissão, numa grade 4x a 63 px/m
(mesma câmera ortográfica / ângulo / luz do sprite_common). O sombreado de desenho (cel) é calculado em numpy
por pixelB_style.py: faixas por material com rampas feitas à mão, redução por voto (moda), limpeza, contorno
colorido de 1 px, linhas internas por quebra de profundidade, realce e contraluz de 1 px, alfa binário.

Saída em OUT:  raw/<acao>_NN.npz (passes 4x, para re-estilizar sem renderizar: python3 pixelB_style.py)
               frames/<acao>_NN.png, meta/<acao>.json, e o pacote <id>.json + <id>_N.png (pixelB_pack.py)
Propriedades customizadas da action (ex. "evento", "loop", "chao") vão para o meta e para o JSON final.
"chao" (opcional, na action): "pes" = ponto mais baixo da malha no chão a cada quadro (padrão);
"bacia" = bacia presa na altura do 1o quadro;
"livre" = usa a posição da action como está (padrão para jump*: a pose já traz a altura; o jogo faz a parábola).
getup: "desloc_final" [dx, 0] (m) no meta; no Morrowen a origem é a do knockdown (como sprite_morrowen_sf.py).
"""
import bpy, sys, os, json, math, time
import numpy as np
from mathutils import Vector
AQUI = os.path.dirname(os.path.abspath(__file__))          # pipeline/
MODELAGEM = os.path.join(AQUI, "..", "modelagem")          # pxchar_<id>.py de cada lutador
sys.path[:0] = [AQUI, MODELAGEM]
import sprite_common as S
import pixelB_style as ST
import pixelB_pack as PK

# vértices soltos (sem faces) do MakeHuman ficam presos na bacia e estragam o "pés no chão": usa só vértices de faces
_USED = {}
def _mesh_points(objs):
    dg = bpy.context.evaluated_depsgraph_get(); pts = []
    for o in objs:
        if o.name not in _USED:
            u = np.zeros(len(o.data.vertices), bool)
            for p in o.data.polygons: u[list(p.vertices)] = True
            _USED[o.name] = u
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        n = len(me.vertices); co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co)
        co = co.reshape(-1, 3)[_USED[o.name]]; M = np.array(oe.matrix_world, np.float32)
        pts.append(co @ M[:3, :3].T + M[:3, 3]); oe.to_mesh_clear()
    return np.concatenate(pts, 0)
S.mesh_points = _mesh_points

WORK = "/home/ruina/work"
PXM = 63
CANVAS_W, CANVAS_H = 8.0, 4.4                # metros (tela virtual fixa, maior que a do sprite_common)
CANVAS_CENTER = Vector((0.0, 0.0, 1.5))
MARGIN = 3                                  # px finais em volta da malha
LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}
BONES, MID = S.BONES, S.MID
# origem emprestada de outra ação (igual aos scripts sprite_*_sf.py dos outros trabalhadores); a action pode
# sobrescrever com a propriedade "origem_de"
ORIGEM_DE = {"morrowen": {"getup": "knockdown"}}


def parse_args():
    a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = dict(id=None, out=None, actions="", only="", blend="", ss="4", threads="2", nopack="0")
    i = 0
    while i < len(a):
        k = a[i].lstrip("-")
        if i + 1 >= len(a): raise SystemExit("faltou valor para " + a[i])
        o[k] = a[i + 1]; i += 2
    if not o["id"] or (o["id"] not in ("ysolde", "morrowen")
                       and not os.path.exists(os.path.join(MODELAGEM, "pxchar_%s.py" % o["id"]))):
        raise SystemExit("--id ysolde|morrowen|<id com scripts/pxchar_<id>.py>")
    if not o["out"]: o["out"] = WORK + "/out/pixelB/" + o["id"]
    o["out"] = os.path.abspath(o["out"])          # o Blender grava caminho relativo em outra pasta
    if o.get("blend"): o["blend"] = os.path.abspath(o["blend"])
    o["ss"] = int(o["ss"]); o["threads"] = int(o["threads"]); o["nopack"] = o["nopack"] not in ("0", "")
    o["actions"] = [x for x in o["actions"].split(",") if x]
    o["only"] = {tuple(x.split(":")) for x in o["only"].split(",") if x}
    return o


def blend_path(cid, opt):
    if opt["blend"]: return opt["blend"]
    d = WORK + "/out/%s/" % cid
    for f in ("anim.blend", "m_final.blend"):
        if os.path.exists(d + f): return d + f
    raise SystemExit("sem blend para " + cid)


# ---------------------------------------------------------------- ajustes dos personagens (iguais aos sprite_*.py)
def group_mask(ob, names):
    idx = {vg.index for vg in ob.vertex_groups if vg.name in names}
    m = np.zeros(len(ob.data.vertices), np.float32); tot = np.zeros_like(m)
    for v in ob.data.vertices:
        for g in v.groups:
            tot[v.index] += g.weight
            if g.group in idx: m[v.index] += g.weight
    return m / np.maximum(tot, 1e-6)


def prep_ysolde(arm):
    """Repete sprite_ysolde.py: escarpes (aço azul por baixo das lâminas, ouro mais velho) + limite de giro."""
    body = bpy.data.objects["Body"]; armor = bpy.data.objects["Armor"]
    FEET = {"foot_l", "foot_r", "ball_l", "ball_r"}
    mb = group_mask(body, FEET)
    at = body.data.attributes.new("pe_mask", "FLOAT", "POINT"); at.data.foreach_set("value", mb)
    gib = body.data.materials[0]; nt = gib.node_tree; bs = nt.nodes["Principled BSDF"]
    attr = nt.nodes.new("ShaderNodeAttribute"); attr.attribute_name = "pe_mask"
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.25; mr.inputs[2].default_value = 0.6
    nt.links.new(attr.outputs["Fac"], mr.inputs[0])
    sock = bs.inputs["Base Color"]
    mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
    nt.links.new(mr.outputs[0], mx.inputs["Factor"])
    if sock.is_linked: nt.links.new(sock.links[0].from_socket, mx.inputs[6])
    else: mx.inputs[6].default_value = sock.default_value
    mx.inputs[7].default_value = (0.035, 0.05, 0.10, 1)
    nt.links.new(mx.outputs[2], sock)
    # material separado para os pés: o estilo trata como aço
    ma = group_mask(armor, FEET)
    gold = bpy.data.materials["armadura_ouro"]
    dark = gold.copy(); dark.name = "armadura_ouro_escarpe"
    b = dark.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.62, 0.40, 0.17, 1)
    armor.data.materials.append(dark); di = len(armor.data.materials) - 1
    gi = list(armor.data.materials).index(gold)
    for p in armor.data.polygons:
        if p.material_index == gi and min(ma[v] for v in p.vertices) > 0.6:
            p.material_index = di
    twist(arm)


def prep_morrowen(arm):
    for o in bpy.data.objects:
        if o.type == "MESH" and o.parent == arm: o.hide_render = False
    twist(arm)


def twist(arm):
    if "cross" in bpy.data.actions: S.limit_twist(arm, "cross", lim_p=-34, lim_c=-24, support=None)
    if "kick_round" in bpy.data.actions: S.limit_twist(arm, "kick_round", lim_p=-34, lim_c=-26, support="thigh_l")


# ---------------------------------------------------------------- cena de leitura (AOVs)
PASSES = (("rgba", "RGBA", "Image"), ("zdep", "FLOAT", "Depth"), ("emis", "RGBA", "Emission"),
          ("albd", "RGBA", "albd"), ("matx", "FLOAT", "matx"), ("nrmx", "RGBA", "nrmx"), ("rpos", "RGBA", "rpos"))


def add_aovs(mat, mid):
    nt = mat.node_tree
    bs = [n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"][0]
    a = nt.nodes.new("ShaderNodeOutputAOV"); a.aov_name = "albd"
    s = bs.inputs["Base Color"]
    if s.is_linked: nt.links.new(s.links[0].from_socket, a.inputs["Color"])
    else: a.inputs["Color"].default_value = s.default_value
    m = nt.nodes.new("ShaderNodeOutputAOV"); m.aov_name = "matx"; m.inputs["Value"].default_value = float(mid)
    g = nt.nodes.new("ShaderNodeNewGeometry")
    n = nt.nodes.new("ShaderNodeOutputAOV"); n.aov_name = "nrmx"
    nt.links.new(g.outputs["Normal"], n.inputs["Color"])
    at = nt.nodes.new("ShaderNodeAttribute"); at.attribute_name = "rpos"; at.attribute_type = "GEOMETRY"
    r = nt.nodes.new("ShaderNodeOutputAOV"); r.aov_name = "rpos"
    nt.links.new(at.outputs["Vector"], r.inputs["Color"])


def setup_scene(opt, meshes):
    sc = bpy.context.scene; ss = opt["ss"]
    for o in [o for o in bpy.data.objects if o.type in ("CAMERA", "LIGHT")]:
        bpy.data.objects.remove(o)
    d, right, up = S.view_dirs()
    cam = bpy.data.objects.new("PixCam", bpy.data.cameras.new("PixCam")); sc.collection.objects.link(cam)
    cam.data.type = "ORTHO"; cam.data.ortho_scale = CANVAS_W; cam.data.sensor_fit = "HORIZONTAL"
    cam.data.clip_start = 0.1; cam.data.clip_end = 40
    cam.location = CANVAS_CENTER - d * 15
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    sc.camera = cam
    bpy.context.view_layer.update()
    r = sc.render
    r.resolution_x = int(round(CANVAS_W * PXM)) * ss; r.resolution_y = int(round(CANVAS_H * PXM)) * ss
    r.resolution_percentage = 100; r.pixel_aspect_x = r.pixel_aspect_y = 1
    r.film_transparent = True; r.engine = "CYCLES"
    cy = sc.cycles
    cy.device = "CPU"; cy.samples = 1; cy.use_adaptive_sampling = False; cy.use_denoising = False
    cy.max_bounces = 0; cy.diffuse_bounces = 0; cy.glossy_bounces = 0; cy.transmission_bounces = 0
    cy.transparent_max_bounces = 2; cy.volume_bounces = 0
    cy.pixel_filter_type = "BOX"; cy.filter_width = 0.01       # 1 amostra no centro do pixel: sem mistura
    r.threads_mode = "FIXED"; r.threads = opt["threads"]
    r.use_persistent_data = True
    sc.view_settings.view_transform = "Standard"
    w = bpy.data.worlds.new("PixWorld"); sc.world = w
    if hasattr(w, "use_nodes"): w.use_nodes = True
    w.node_tree.nodes.clear()
    # materiais -> AOVs
    mats = []
    for o in meshes:
        for m in o.data.materials:
            if m and m not in mats: mats.append(m)
    for i, m in enumerate(mats): add_aovs(m, i + 1)
    arm = meshes[0].parent; ai = arm.matrix_world.inverted()
    for o in meshes:   # posição de repouso de cada vértice no espaço da armature (antes de qualquer pose)
        M = ai @ o.matrix_world
        at = o.data.attributes.get("rpos") or o.data.attributes.new("rpos", "FLOAT_VECTOR", "POINT")
        at.data.foreach_set("vector", [c for v in o.data.vertices for c in (M @ v.co)])
    vl = sc.view_layers[0]
    vl.use_pass_z = True; vl.use_pass_emit = True
    for nm, tp in (("albd", "COLOR"), ("matx", "VALUE"), ("nrmx", "COLOR"), ("rpos", "COLOR")):
        av = vl.aovs.add(); av.name = nm; av.type = tp
    r.use_compositing = True; r.compositor_device = "CPU"; r.compositor_precision = "FULL"
    ng = bpy.data.node_groups.new("PixComp", "CompositorNodeTree"); sc.compositing_node_group = ng
    rl = ng.nodes.new("CompositorNodeRLayers")
    fo = ng.nodes.new("CompositorNodeOutputFile")
    fo.format.media_type = "IMAGE"; fo.format.file_format = "OPEN_EXR"; fo.format.color_depth = "32"
    fo.format.exr_codec = "NONE"; fo.format.color_mode = "RGBA"
    fo.file_output_items.clear()
    for nm, st, src in PASSES:
        fo.file_output_items.new(st, nm)
        ng.links.new(rl.outputs[src], fo.inputs[nm])
    # luzes do sprite_common (só as direções; o sombreado é calculado no estilo)
    T = Vector((0, 0, 1.05)); left = -right
    toward = Vector((-d.x, -d.y, 0)).normalized(); away = -toward
    key = (left * 0.8 + toward * 0.75 + Vector((0, 0, 1.1))).normalized()
    rimA = (away * 1.0 + left * 0.55 + Vector((0, 0, 0.55))).normalized()
    rimB = (away * 1.0 - left * 0.75 + Vector((0, 0, 0.25))).normalized()
    luz = {"key": list(key), "rimA": list(rimA), "rimB": list(rimB), "view": list(-d),
           "right": list(right), "up": list(up)}
    return cam, fo, [m.name for m in mats], luz


class Proj:
    def __init__(self, cam, sc, ss):
        self.M = np.array(cam.matrix_world.inverted(), np.float64)
        self.resx, self.resy = sc.render.resolution_x, sc.render.resolution_y
        self.k = self.resx / cam.data.ortho_scale; self.ss = ss

    def px4(self, P):
        """mundo (N,3) -> pixels da grade 4x (x direita, y para baixo)."""
        P = np.asarray(P, np.float64).reshape(-1, 3)
        c = P @ self.M[:3, :3].T + self.M[:3, 3]
        return np.stack([c[:, 0] * self.k + 0.5 * self.resx, self.resy - (c[:, 1] * self.k + 0.5 * self.resy)], 1)


def jsonable(v):
    if hasattr(v, "to_dict"): return {k: jsonable(x) for k, x in v.to_dict().items()}
    if hasattr(v, "to_list"): return [jsonable(x) for x in v.to_list()]
    if isinstance(v, dict): return {k: jsonable(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)): return [jsonable(x) for x in v]
    if isinstance(v, (int, float, str, bool)) or v is None: return v
    try: return float(v)
    except Exception: return str(v)


def action_props(act):
    out = {}
    for k in act.keys():
        if k.startswith("_") or k in ("cycles",): continue
        out[k] = jsonable(act[k])
    return out


# ---------------------------------------------------------------- render
def main():
    opt = parse_args(); cid = opt["id"]; ss = opt["ss"]
    t_all = time.time()
    bp = blend_path(cid, opt)
    bpy.ops.wm.open_mainfile(filepath=bp)
    print("BLEND", bp)
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    if cid == "ysolde": prep_ysolde(arm)
    elif cid == "morrowen": prep_morrowen(arm)
    else:   # personagens novos: pxchar_<id>.prep(arm, S) opcional
        import importlib
        mod = importlib.import_module("pxchar_" + cid)
        if hasattr(mod, "prep"): mod.prep(arm, S)
        else: twist(arm)
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and not o.hide_render and o.parent == arm]
    sc = bpy.context.scene
    cam, fo, matnames, luz = setup_scene(opt, meshes)
    pr = Proj(cam, sc, ss)
    out = opt["out"]
    for sd in ("frames", "meta", "raw", "tmp"): os.makedirs(os.path.join(out, sd), exist_ok=True)
    tmp = os.path.join(out, "tmp") + "/"; fo.directory = tmp
    Wss, Hss = sc.render.resolution_x, sc.render.resolution_y
    sc.render.use_border = True; sc.render.use_crop_to_border = True
    acts = opt["actions"] or sorted(a.name for a in bpy.data.actions if a.slots and not a.name.startswith("_"))
    acts = [a for a in acts if a in bpy.data.actions]
    if opt["only"]: acts = [a for a in acts if a in {x[0] for x in opt["only"]}]
    style_cfg = ST.config(cid)
    times = []
    for an in acts:
        act = bpy.data.actions[an]
        props = action_props(act)
        arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
        f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
        src_frames = list(range(f0, f1 + 1, 2))
        chao = props.get("chao", "livre" if an.startswith("jump") else "pes")
        arm.location.z = 0.0
        sc.frame_set(f0)
        z_off0 = -float(S.mesh_points(meshes)[:, 2].min())
        pel_z0 = (arm.matrix_world @ arm.pose.bones["pelvis"].head).z + z_off0
        root = arm.matrix_world @ arm.pose.bones["pelvis"].head
        src_org = props.get("origem_de", ORIGEM_DE.get(cid, {}).get(an))
        if src_org and src_org in bpy.data.actions:      # ex.: getup continua de onde o knockdown deixou
            a2 = bpy.data.actions[src_org]
            arm.animation_data.action = a2; arm.animation_data.action_slot = a2.slots[0]
            sc.frame_set(int(round(a2.frame_range[0])))
            root = arm.matrix_world @ arm.pose.bones["pelvis"].head
            arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
            sc.frame_set(f0)
        org4 = pr.px4([(root.x, root.y, 0.0)])[0]
        ox4, oy4 = int(round(org4[0])), int(round(org4[1]))       # a origem cai num canto de bloco 4x4
        orgf = np.array([ox4, oy4], np.float64) / ss              # origem em px finais do canvas (inteira)
        loop = bool(props.pop("loop", an in LOOP))
        meta = {"acao": an, "loop": loop, "origem_canvas": [float(orgf[0]), float(orgf[1])], "chao": chao,
                "props": props, "quadros": []}
        mp = os.path.join(out, "meta", an + ".json")
        old = {}
        if opt["only"] and os.path.exists(mp):
            old = {q["i"]: q for q in json.load(open(mp))["quadros"]}
        for i, f in enumerate(src_frames):
            if opt["only"] and (an, str(i)) not in opt["only"]:
                if i in old: meta["quadros"].append(old[i])
                continue
            t0 = time.time()
            arm.location.z = 0.0
            sc.frame_set(f)
            if chao == "pes":
                arm.location.z = -float(S.mesh_points(meshes)[:, 2].min()); sc.frame_set(f)
            elif chao == "bacia":
                pz = (arm.matrix_world @ arm.pose.bones["pelvis"].head).z
                arm.location.z = pel_z0 - pz; sc.frame_set(f)
            pts = pr.px4(S.mesh_points(meshes))
            m4 = MARGIN * ss
            x0 = ox4 + ss * math.floor((pts[:, 0].min() - m4 - ox4) / ss)
            y0 = oy4 + ss * math.floor((pts[:, 1].min() - m4 - oy4) / ss)
            x1 = ox4 + ss * math.ceil((pts[:, 0].max() + m4 - ox4) / ss)
            y1 = oy4 + ss * math.ceil((pts[:, 1].max() + m4 - oy4) / ss)
            if x0 < 0 or y0 < 0 or x1 > Wss or y1 > Hss:
                print("AVISO recorte fora do canvas", an, i, x0, y0, x1, y1)
                while x0 < 0: x0 += ss
                while y0 < 0: y0 += ss
                while x1 > Wss: x1 -= ss
                while y1 > Hss: y1 -= ss
            R = sc.render
            R.border_min_x = (x0 + 0.3) / Wss; R.border_max_x = (x1 + 0.3) / Wss
            R.border_min_y = (Hss - y1 + 0.3) / Hss; R.border_max_y = (Hss - y0 + 0.3) / Hss
            for fn in os.listdir(tmp): os.remove(tmp + fn)
            fo.file_name = "f_"
            bpy.ops.render.render(write_still=False)
            P = {}
            for nm, st, _ in PASSES:
                fn = [x for x in os.listdir(tmp) if nm in x]
                if not fn: raise RuntimeError("passe não encontrado: %s %s" % (nm, os.listdir(tmp)))
                P[nm] = S.load_exr(tmp + fn[0], 4)
            hh, ww = P["rgba"].shape[:2]
            if (ww, hh) != (x1 - x0, y1 - y0):
                print("AVISO tamanho", ww, hh, x1 - x0, y1 - y0)
            raw = dict(alpha=(P["rgba"][..., 3] > 0.5), z=P["zdep"][..., 0].astype(np.float32),
                       alb=P["albd"][..., :3].astype(np.float16), emi=P["emis"][..., :3].astype(np.float16),
                       nrm=P["nrmx"][..., :3].astype(np.float16), mat=np.rint(P["matx"][..., 0]).astype(np.uint8),
                       ss=np.int32(ss), matnames=np.array(matnames), luz=json.dumps(luz),
                       org=np.array([(ox4 - x0) // ss, (oy4 - y0) // ss], np.int32))
            name = "%s_%02d" % (an, i)
            np.savez_compressed(os.path.join(out, "raw", name + ".npz"), alpha=raw["alpha"],
                                rpos=P["rpos"][..., :3].astype(np.float32), org=raw["org"], ss=raw["ss"])
            ossos = {}
            for b in BONES:
                pb = arm.pose.bones[b]
                p = (pb.head + pb.tail) / 2 if b in MID else pb.head
                q = pr.px4([tuple(arm.matrix_world @ p)])[0] / ss
                ossos[b] = [round(float((q[0] - orgf[0]) / PXM), 4), round(float(-(q[1] - orgf[1]) / PXM), 4)]
            rc = [x0 // ss, y0 // ss, (x1 - x0) // ss, (y1 - y0) // ss]
            meta["quadros"].append({"i": i, "src": f, "arquivo": name + ".png", "rect_canvas": rc,
                                    "origem": [int(raw["org"][0]), int(raw["org"][1])], "ossos": ossos})
            dt = time.time() - t0; times.append(dt)
            print("FRAME %s %d (src %d) %dx%d %.1fs" % (an, i, f, rc[2], rc[3], dt), flush=True)
        meta["quadros"].sort(key=lambda q: q["i"])
        if an == "getup" and meta["quadros"] and "desloc_final" not in props:
            # onde a bacia termina em relação à origem (m); o jogo move o nó por isso ao acabar
            props["desloc_final"] = [meta["quadros"][-1]["ossos"]["pelvis"][0], 0.0]
        json.dump(meta, open(mp, "w"), indent=1)
    if times:
        print("TEMPO medio por quadro %.2fs (%d quadros, total %.0fs)" % (np.mean(times), len(times), time.time() - t_all))
    json.dump({b.name: [list(b.head_local), list(b.tail_local)] for b in arm.data.bones},
              open(os.path.join(out, "rest_bones.json"), "w"))
    print("PIXEL_RENDER OK")


if __name__ == "__main__":
    main()
