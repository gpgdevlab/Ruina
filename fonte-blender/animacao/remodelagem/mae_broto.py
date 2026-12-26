"""O braço de raiz que brota embaixo do rival (especial Mil Raízes da MÃE), com uma das três máscaras de luta na ponta. Ações: broto0, broto1, broto2.
uso: python mae_broto.py <mae.blend> <broto.blend>
Depois: pipeline/pixel_render.py --blend broto.blend --actions broto0,broto1,broto2 --nopack 1, e python mae_broto.py folha <render> <saída broto.json>."""
import sys, os, json
if sys.argv[1] == "folha":      # corta o que está abaixo do chão e junta numa folha só
    from PIL import Image
    r, sai = sys.argv[2:4]; J = {}; F = []; x = y = lin = 0
    for a in ("broto0", "broto1", "broto2"):
        L = []
        for q in json.load(open(f"{r}/meta/{a}.json"))["quadros"]:
            im = Image.open(f"{r}/frames/{q['arquivo']}").convert("RGBA"); ox, oy = map(int, q["origem"]); im = im.crop((0, 0, im.width, min(im.height, oy + 1))); b = im.getbbox() or (0, 0, 1, 1); im = im.crop(b); w, h = im.size
            if x + w + 2 > 1024: x = 0; y += lin; lin = 0
            F.append((im, x + 1, y + 1)); L.append({"pagina": 0, "rect": [x + 1, y + 1, w, h], "origem": [ox - b[0], oy - b[1]], "ossos": {}}); x += w + 2; lin = max(lin, h + 2)
        J[a] = {"loop": False, "quadros": L, "chao": "livre"}
    fo = Image.new("RGBA", (1024, y + lin)); [fo.paste(i, (a, b)) for i, a, b in F]; fo.save(sai[:-5] + "_0.png"); json.dump({"px_por_metro": 63, "fps": 15, "animacoes": J}, open(sai, "w"), separators=(",", ":")); print("BROTO FOLHA OK", fo.size); sys.exit()
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from mae_mascaras import *
from mathutils import Matrix
ent, sai = map(os.path.abspath, sys.argv[1:3]); abre(ent, "mae"); arm = M.arm
for o in list(D):
    if o.type == "MESH": D.remove(o, do_unlink=True)
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
NS = 7; LG = 1.70; Z0 = 3.; FM = un(V(-1., -.62, 0))      # corrente de NS ossos, montada em pé (Z0 só separa do corpo)
bpy.context.view_layer.objects.active = arm; arm.hide_set(False); bpy.ops.object.mode_set(mode="EDIT"); EB = arm.data.edit_bones; J0 = [V(0, 0, Z0 + LG * k / NS) for k in range(NS + 1)]
for k in range(NS): b = EB.new("br%d" % k); b.head, b.tail = J0[k], J0[k + 1]
for m in range(3): b = EB.new("bm%d" % m); b.head, b.tail = J0[-1], J0[-1] + V(0, 0, .12)
bpy.ops.object.mode_set(mode="OBJECT")
cas = mat("casca", (.41, .36, .29)); cas2 = mat("casca_e", (.17, .13, .17)); oss = mat("osso", (.87, .80, .67)); ov = mat("osso_v", (.59, .74, .56)); orr = mat("osso_r", (.84, .53, .40)); esc = mat("escuro", (.05, .04, .10)); sei = mat("seiva", (1., .84, .43), 1.2); fol = mat("folha", (.33, .53, .29))
def peso(p): s = min(NS - .001, max(0., (p[2] - Z0) / LG * NS)); w = {"br%d" % k: max(0., 1 - abs(s - k - .5)) for k in range(NS)}; t_ = sum(w.values()); return {b: v / t_ for b, v in w.items() if v > 0}
u = np.linspace(0, 1, 34); H = [(*tubo([V(.016 * math.sin(9 * a), .016 * math.cos(7 * a), Z0 + LG * a) for a in u], [I(a, [0, .6, 1], [.082, .058, .034]) for a in u], 9), 0)]
for q in range(3): H.append((*tubo([V(0, 0, Z0 + LG * a) + V(math.cos(11 * a + q * 2.1), math.sin(11 * a + q * 2.1), 0) * I(a, [0, .6, 1], [.082, .060, .036]) for a in np.linspace(.0, .94, 40)], [.017, .014, .008], 5), 1))      # cipós enrolados
for k in range(7): a = .30 + .085 * k; g = 2.4 * k; d = V(math.cos(g), math.sin(g), .5); p = V(0, 0, Z0 + LG * a) + un(d) * .055; H.append((*tubo([p, p + un(d) * .06, p + un(d + V(0, 0, .8)) * .13], [.012, .024, .002], 5), 2))      # folhinhas
for a, y, L in ((.36, 1, .24), (.50, -1, .30), (.64, 1, .26), (.76, -1, .17)):      # galhos que se abrem dos lados, com ponta em forquilha
    p = V(0, 0, Z0 + LG * a); q1 = p + V(-.03, y * L * .55, L * .25); q2 = p + V(-.05, y * L, L * .75); H.append((*tubo([p, q1, q2], [.034, .024, .012], 6), 0)); H += [(*tubo([q2 - V(0, 0, .01), q2 + V(0, y * w, z) * L], [.013, .002], 5), 0) for w, z in ((.10, .42), (.42, .12))]
peca("broto", H, [cas, cas2, fol], peso, True); p = J0[-1] + FM * .02 + V(0, 0, .10)
for m in range(3): peca("bmasc%d" % m, mascara(p, FM, .62, *LUTA[m]), [oss, ov, orr, esc, sei, cas], "bm%d" % m, True)
for m in range(3): peca("bgarra%d" % m, garra(p, FM, .62, LUTA[m][0], J0[-1] - V(0, 0, .05), .026) + [(*tubo([J0[-1] - V(0, 0, .02), p - FM * .10 + np.cross(Z_, FM) * x * .5 + V(0, 0, .16), p - FM * .06 + np.cross(Z_, FM) * x + V(0, 0, z_)], [.026, .020, .003], 6), 0) for x, z_ in ((-.13, .42), (.02, .50), (.17, .44))], cas, "bm%d" % m, True)      # a mão da raiz, com três pontas que passam por cima da máscara
def fio(s, inc):      # o caminho da raiz: sobe do chão e curva para a frente (-y). s: metros acima do chão; inc: quanto se debruça
    s = np.asarray(s, float)[:, None]; a = np.maximum(s, 0); return np.concatenate([0 * s, .10 * np.sin(a * 3.0) - inc * np.maximum(a - .45, 0) ** 1.6, s - inc * .34 * np.maximum(a - .75, 0) ** 2], 1)
ALT = [.02, .50, 1.20, 1.44, 1.38, 1.34, 1.36, 1.34, 1.10, .62, .16, -.35]; INC = [-.1, -.35, -.25, .45, .62, .52, .46, .50, .40, .20, .0, .0]
for m in range(3):
    ac = bpy.data.actions.new("broto%d" % m); arm.animation_data_create(); arm.animation_data.action = ac
    for f, (al, ic) in enumerate(zip(ALT, INC)):
        X = fio([al - LG + LG * k / NS for k in range(NS + 1)], ic)
        for k in range(NS + 1):
            b = "br%d" % k if k < NS else "bm%d" % m; d = un(X[min(k + 1, NS)] - X[min(k, NS - 1)]); R = np.array(Vector((0, 0, 1)).rotation_difference(Vector(d)).to_matrix())
            if k == NS: R = np.array(Matrix.Rotation(math.radians([-6, -10, -8, 10, 14, 12, 10, 11, 8, 4, 0, 0][f] * 1.6), 3, "X"))      # bate de testa
            pb = arm.pose.bones[b]; pb.rotation_mode = "QUATERNION"; bo = arm.data.bones[b]; pb.matrix = Matrix.Translation(X[k].tolist()) @ Matrix(R.tolist()).to_4x4() @ Matrix.Translation((-J0[k]).tolist()) @ bo.matrix_local; bpy.context.view_layer.update(); pb.scale = (1, 1, 1)
            for c in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(c, frame=1 + 2 * f)
        for o_ in range(3):
            if o_ != m: pb = arm.pose.bones["bm%d" % o_]; pb.location = (0, 0, 0); pb.scale = (.001,) * 3; pb.keyframe_insert("location", frame=1 + 2 * f); pb.keyframe_insert("scale", frame=1 + 2 * f)
    if ac.slots: arm.animation_data.action_slot = ac.slots[0]
    ac["chao"] = "livre"; ac["origem_zero"] = 1; ac.use_fake_user = True
bpy.ops.wm.save_as_mainfile(filepath=sai, compress=True); print("BROTO OK")
