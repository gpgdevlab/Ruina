"""Golpes base refeitos (17/12, rodada "golpes naturais") da YSOLDE e do MORROWEN: jab, cross, kick_front, kick_round.

uso: /home/ruina/bvenv/bin/python golpes_ym.py -- --id ysolde|morrowen [--save] [--preview out.png] [--only jab,cross]

Antes os 4 golpes eram clipes CMU retargetados "in place" (14_01 / 135_04 / 135_07): o braço quase não estendia
e o peso não ia à frente. Agora são poses-chave à mão no kit de poses + IK (thallow_posekit, cópia do kit do
Morrowen), partindo e voltando ao quadro 1 do idle (mesma guarda), com o membro que golpeia ESTENDIDO de verdade
(alvo calculado a partir do ombro/quadril com ~96-99% do comprimento do membro).
Lado de perto da câmera = direita do lutador (l < 0). Jab = mão de perto (pé de perto é o da frente); cross =
mão de longe (o peito abre para a câmera, yaw+); chutes com a perna de trás (longe).
Estilo: Ysolde (cavaleira) rápida e compacta; Morrowen (druida-árvore) mais pesado: mais lento, base mais baixa,
preparação maior.

--save grava as 4 ações (substitui só elas; knockdown/getup e as demais ficam intactas) em
  ysolde: out/ysolde/anim.blend | morrowen: out/morrowen/m_final.blend e m_anim.blend   (escrita atômica)
--preview faz uma folha rápida (Workbench, câmera do jogo, 1 de cada 2 quadros) SEM salvar, já com o limit_twist
  que o pixel_render aplica no cross e no kick_round.
"""
import sys, os, math
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, "/home/ruina/work/scripts")
NO_MAIN = True
import thallow_posekit as K
from thallow_posekit import add, mix, make_action

ARGS = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if "--" + name in ARGS:
        i = ARGS.index("--" + name)
        return ARGS[i + 1] if i + 1 < len(ARGS) and not ARGS[i + 1].startswith("--") else True
    return default


CID = arg("id")
FILES = {"ysolde": ["/home/ruina/work/out/ysolde/anim.blend"],
         "morrowen": ["/home/ruina/work/out/morrowen/m_final.blend", "/home/ruina/work/out/morrowen/m_anim.blend"]}[CID]
NAMES = ["jab", "cross", "kick_front", "kick_round"]

# estilo por lutador: T = escala de tempo, A = amplitude (peso/giro), D = quanto a base baixa
STY = {"ysolde": dict(T=1.0, A=1.0, D=1.0), "morrowen": dict(T=1.12, A=1.15, D=1.5)}[CID]


def V(t): return Vector(t)


def T(t): return tuple(round(x, 4) for x in t)


def reach(rig, P, s, target, k=0.97, kind="arm"):
    """alvo do punho/tornozelo: do ombro/quadril (resolvido na pose P) na direção de 'target', a k do comprimento."""
    _, _, H = rig.solve(P)
    root = V(K.C(H[("upperarm_" if kind == "arm" else "thigh_") + s]))
    L = sum(rig.len[kind + "_" + s])
    d = V(target) - root
    return T(root + d.normalized() * (L * k))


def golpes(rig, G):
    A, D, Tm = STY["A"], STY["D"], STY["T"]
    # frame escalado, arredondado para quadro ímpar (17/12): os ímpares são os que viram sprite (15 fps)
    fr = lambda x: max(1, 2 * int(round((x - 1) * Tm / 2)) + 1)
    gy, gp, gr = G["pr"]
    cy, cp, cr = G["ch"]
    M = {}
    face = (1.10, -0.02, 1.56)                                  # rosto do oponente
    # ================================================================ JAB (mão de perto = direita)
    ja = add(G, pel=(-0.02, 0, -0.012 * D), pr=(-3, 2, 0), ch=(2, 0, 0), hr=(-0.065, 0.0, 0.015),
             hl=(-0.01, 0.01, 0.02), hd=(0, 3, 0))
    js = add(G, pel=(0.09 * A, 0.0, -0.016 * D), pr=(-6 * A, 1, -2), ch=(-6 * A, -4, 0), hd=(5, -6, 0),
             fr=(0.12 * A, 0.0, 0.0), kr=(0, 0, 0.1), cvr=(-10, 0, 6),
             hl=(-0.06, 0.02, 0.06))
    js["hl"] = T(V(js["hl"]))
    js.update({"er": (0.0, -0.5, -0.85), "twr": -75.0, "el": (-0.3, 0.6, -0.8),
               "fl": T(V(G["fl"]) + V((0.03, 0, 0.01))), "ftl": (G["ftl"][0] + 6, G["ftl"][1] + 18, G["ftl"][2]),
               "tol": 16.0})
    js["hr"] = reach(rig, js, "r", face, 0.985)
    jx = dict(js); jx["hr"] = reach(rig, js, "r", (face[0], face[1], face[2] - 0.02), 0.99)
    jr = add(mix(js, G, 0.55), hr=(-0.04, 0.0, 0.03))
    # rodada "corpo normal" (17/12): quadro de passagem (cotovelo ainda dobrado) entre preparação e impacto
    jm = mix(ja, js, 0.5)
    M["jab"] = [(1, G), (fr(3), ja, "io"), (fr(5), jm, "lin"), (fr(7), js, "out3"), (fr(9), jx, "lin"),
                (fr(12), jr, "io"), (fr(16), G, "io")]
    # ================================================================ CROSS (mão de longe = esquerda)
    cl = add(G, pel=(-0.05 * A, 0.0, -0.01 * D), pr=(-8 * A, 0, 0), ch=(-6 * A, 2, 0), hd=(0, 2, 4),
             hl=(-0.12, -0.03, 0.05), hr=(0.02, 0.0, 0.03), kl=(0, 0, 0))
    cl.update({"ftl": (G["ftl"][0] - 4, G["ftl"][1] - 8, G["ftl"][2]), "tol": 4.0})
    cd = add(G, pel=(0.13 * A, 0.02, -0.035 * D), pr=(34 * A, 9, -4), ch=(16 * A, 6, -2), hd=(-6, -6, -8),
             fr=(0.0, 0.0, 0.0), kr=(0, -0.1, 0.15), cvl=(14, 0, -4))
    cd.update({"fl": T(V(G["fl"]) + V((0.07, -0.03, 0.06))), "ftl": (G["ftl"][0] + 38, 50, 0), "tol": 50.0,
               "kl": (1.0, -0.25, -0.1), "el": (0.0, 0.5, -0.9), "twl": -80.0,
               "hr": T(V(G["hr"]) + V((-0.10, 0.02, 0.10))), "er": (-0.3, -0.6, -0.8)})
    cd["hl"] = reach(rig, cd, "l", face, 0.99)
    cx = dict(cd); cx["hl"] = reach(rig, cd, "l", (face[0] + 0.05, face[1], face[2] - 0.01), 0.995)
    c1 = mix(cd, G, 0.42); c1["hl"] = T(V(c1["hl"]) + V((-0.06, 0, 0.03)))
    cm = mix(cl, cd, 0.5)
    M["cross"] = [(1, G), (fr(5), cl, "io"), (fr(7), cm, "lin"), (fr(9), cd, "out3"), (fr(11), cx, "lin"),
                  (fr(15), c1, "io"), (fr(19), mix(cd, G, 0.85), "io"), (fr(23), G, "io")]
    # ================================================================ KICK_FRONT (perna de trás = esquerda)
    kw = add(G, pel=(0.05 * A, -0.06, 0.01), pr=(6, 2, -4), ch=(4, -2, 0), hd=(0, 2, 0),
             hl=(0.0, 0.02, -0.02), hr=(-0.02, 0.0, 0.0))
    kw.update({"ftl": (G["ftl"][0] + 10, 45, 0), "tol": 45.0, "fl": T(V(G["fl"]) + V((0.02, 0, 0.04)))})
    kc = add(kw, pel=(0.0, -0.02, 0.03), pr=(4, -6, -2), ch=(2, -4, 0), hd=(0, -4, 0),
             hl=(-0.04, 0.06, -0.04), hr=(0.0, -0.03, 0.02))
    kc.update({"fl": (0.18, 0.10, 0.62), "ftl": (-6, 60, 0), "kl": (1.0, 0.0, 0.7), "tol": 15.0,
               "kr": (1.0, -0.25, 0.25)})
    kx = add(kc, pel=(0.07 * A, 0.0, 0.01), pr=(6, -14, 0), ch=(2, -6, 0), hd=(0, 4, 0),
             hl=(-0.12, 0.08, -0.12), hr=(0.04, -0.06, 0.02))
    kx.update({"el": (-0.6, 0.6, -0.4), "ftl": (0, -12, 0), "tol": -15.0, "kl": (0.0, 0.1, 1.0)})
    kx["fl"] = reach(rig, kx, "l", (1.1, 0.06, 1.16), 0.985, kind="leg")
    kx2 = dict(kx); kx2["fl"] = T(V(kx["fl"]) + V((0.015, 0, 0.01)))
    kr_ = add(kc, pel=(0.04, 0, 0)); kr_["fl"] = T(V(kc["fl"]) + V((0.02, 0, -0.02)))
    km = mix(kc, kx, 0.5)
    M["kick_front"] = [(1, G), (fr(3), kw, "io"), (fr(7), kc, "out"), (fr(9), km, "lin"), (fr(11), kx, "out3"),
                       (fr(14), kx2, "lin"), (fr(16), km, "io"), (fr(18), kr_, "io"), (fr(22), mix(kw, G, 0.4), "io"), (fr(26), G, "io")]
    # ================================================================ KICK_ROUND (perna de trás = esquerda, chute alto)
    coil = add(G, pel=(-0.03, -0.03, -0.035 * D), pr=(-6, 8, 0), ch=(-4, 4, 0), hd=(0, -2, 0),
               hl=(-0.03, 0.0, -0.03), hr=(-0.02, 0.0, -0.02))
    coil.update({"ftl": (G["ftl"][0] + 10, 40, 0), "tol": 40.0, "fl": T(V(G["fl"]) + V((0.0, 0, 0.035)))})
    chk = add(G, pel=(0.04, -0.08, 0.04), pr=(40 * A, -6, 10), ch=(8, -4, 0), hd=(-14, -2, 0),
              hl=(-0.12, 0.10, -0.10), hr=(-0.02, -0.04, 0.04))
    chk.update({"fl": (0.12, 0.30, 0.82), "ftl": (-10, 55, 0), "kl": (0.5, 0.7, 0.5), "tol": 0.0,
                "ftr": (40, 0, 0), "kr": (1, -0.4, 0.1), "el": (-0.6, 0.6, -0.3)})
    ext = add(G, pel=(0.08, -0.10, 0.05), pr=(64 * A, -8, 24), ch=(10, -8, 0), hd=(-32, 6, -8),
              hl=(-0.40, 0.10, -0.34), hr=(-0.02, -0.06, 0.08))
    ext.update({"ftl": (20, 10, 0), "kl": (0.0, 0.5, 0.9), "tol": 0.0, "ftr": (85, 0, 0), "kr": (1, -0.5, 0.1),
                "el": (-0.6, 0.6, 0.0)})
    ext["fl"] = reach(rig, ext, "l", (1.30, 0.0, 1.66), 0.99, kind="leg")
    thru = add(ext, pr=(10, 2, -4), hd=(-6, 0, 0))
    thru.update({"ftr": (92, 0, 0), "kl": (0.0, 0.2, 1.0)})
    thru["fl"] = reach(rig, thru, "l", (0.85, -0.55, 1.50), 0.97, kind="leg")
    rech = add(chk, pr=(-6, 2, -4)); rech.update({"fl": (0.10, 0.12, 0.70), "ftr": (55, 0, 0),
                                   "pel": T(V(chk["pel"]) + V((0.02, 0.04, -0.02)))})
    land = mix(rech, G, 0.6); land["ftr"] = (G["ftr"][0] + 15, G["ftr"][1], G["ftr"][2])
    turn = mix(chk, ext, 0.45)
    M["kick_round"] = [(1, G), (fr(3), coil, "io"), (fr(5), add(coil, pel=(0, 0, -0.01)), "io"), (fr(7), mix(coil, chk, 0.6), "out"),
                       (fr(9), chk, "lin"), (fr(11), turn, "lin"), (fr(13), ext, "out3"), (fr(16), add(ext, pr=(4, 0, 0)), "lin"), (fr(19), thru, "io"),
                       (fr(23), rech, "io"), (fr(27), land, "io"), (fr(31), G, "io")]
    return M


def build(only):
    arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
    rig = K.Rig(arm)
    G = K.ST_from(rig)
    # ST_from desloca o tornozelo para 0.088 (medida do Morrowen); o render põe o pé no chão de qualquer forma
    M = golpes(rig, G)
    for n in NAMES:
        if only and n not in only: continue
        old = bpy.data.actions.get(n)
        props = {k: old[k] for k in old.keys()} if old else {}
        act = make_action(rig, n, M[n])
        for k, v in props.items(): act[k] = v
        print("ACT", n, act.frame_range[:])
    arm.animation_data.action = None
    return arm, rig


def preview(arm, out, only):
    import sprite_common as S
    from PIL import Image
    sc = bpy.context.scene
    for n in ("cross", "kick_round"):
        if n in bpy.data.actions and (not only or n in only):
            lim = dict(cross=dict(lim_p=-34, lim_c=-24, support=None),
                       kick_round=dict(lim_p=-34, lim_c=-26, support="thigh_l"))[n]
            S.limit_twist(arm, n, log=lambda *a: None, **lim)
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and o.parent == arm and not o.hide_render]
    d, right, up = S.view_dirs()
    R = np.array([right, up, d], np.float32)
    W, H, PX = 200, 240, 95.0
    rows = []
    for n in NAMES:
        if only and n not in only: continue
        act = bpy.data.actions[n]
        arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]
        row = []
        for f in range(1, int(act.frame_range[1]) + 1, 2):
            sc.frame_set(f)
            dg = bpy.context.evaluated_depsgraph_get(); pts = []
            for k, o in enumerate(meshes):
                oe = o.evaluated_get(dg); me = oe.to_mesh()
                co = np.empty(len(me.vertices) * 3, np.float32); me.vertices.foreach_get("co", co)
                co = co.reshape(-1, 3); Mw = np.array(oe.matrix_world, np.float32)
                w = co @ Mw[:3, :3].T + Mw[:3, 3]; oe.to_mesh_clear()
                pts.append((w, k))
            zmin = min(float(w[:, 2].min()) for w, k in pts)
            arr = np.zeros((H, W, 4), np.uint8); zb = np.full((H, W), 1e9, np.float32)
            for w, k in pts:
                w = w.copy(); w[:, 2] -= zmin
                v = w @ R.T
                x = (W * 0.38 + v[:, 0] * PX).astype(int); y = (H - 8 - (w[:, 2] * PX)).astype(int)
                z = v[:, 2]
                ok = (x >= 0) & (x < W) & (y >= 0) & (y < H)
                x, y, z = x[ok], y[ok], z[ok]
                zz = (z - z.min()) / max(1e-6, z.max() - z.min())
                base = np.array([(90, 150, 255), (255, 190, 90), (160, 255, 160)][k % 3], np.float32)
                col = (base[None, :] * (1.0 - 0.65 * zz[:, None])).astype(np.uint8)
                order = np.argsort(-z)
                for dx, dy in ((0, 0), (1, 0), (0, 1), (1, 1)):
                    xx = np.clip(x[order] + dx, 0, W - 1); yy = np.clip(y[order] + dy, 0, H - 1)
                    arr[yy, xx, :3] = col[order]; arr[yy, xx, 3] = 255
            arr[H - 8, :, :] = (200, 200, 200, 255)
            row.append(Image.fromarray(arr, "RGBA"))
        rows.append(row)
    sheet = Image.new("RGBA", (max(len(x) for x in rows) * W, len(rows) * H), (40, 40, 50, 255))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(sheet)
    for y, row in enumerate(rows):
        for x, im in enumerate(row):
            sheet.paste(im, (x * W, y * H), im)
            dr.text((x * W + 3, y * H + 3), str(1 + 2 * x), fill=(255, 255, 0, 255))
    sheet.save(out); print("PREVIEW", out, sheet.size)


def atomic_save(path):
    tmp = path + ".tmp_golpes.blend"
    bpy.ops.wm.save_as_mainfile(filepath=tmp, copy=True)
    os.replace(tmp, path)
    if os.path.exists(tmp + "1"): os.remove(tmp + "1")


def main():
    only = [x for x in str(arg("only", "")).split(",") if x and x != "True"]
    pv = arg("preview")
    if pv:
        bpy.ops.wm.open_mainfile(filepath=FILES[0])
        arm, rig = build(only)
        preview(arm, pv, only)
        return
    if arg("save"):
        for fn in FILES:
            bpy.ops.wm.open_mainfile(filepath=fn)
            build(only)
            atomic_save(fn)
            print("SALVO", fn, sorted(a.name for a in bpy.data.actions))


main()
