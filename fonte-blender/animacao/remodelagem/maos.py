"""Confere se as mãos são proporcionais ao personagem. uso: python maos.py <modelo.blend> [...]
mão/cabeça: largura do punho (do indicador ao mindinho) dividida pela altura da cabeça (queixo ao topo do crânio). Gente de verdade fica
perto de 0,38; no jogo a mão precisa ser lida em poucos pixels, então a faixa boa é 0,42 a 0,62 (os brutos ficam no alto).
mão/pulso: largura do punho dividida pela do antebraço vestido. Abaixo de 1 a mão some dentro da manga ou da braçadeira."""
import bpy, sys, os, json
import numpy as np
for arq in sys.argv[1:]:
    bpy.ops.wm.open_mainfile(filepath=arq); arm = next(o for o in bpy.data.objects if o.type == "ARMATURE"); B = arm.data.bones; esc = json.loads(arm.get("pano_cfg", "{}")).get("escala", {}); P = {}
    if "hand_r" not in B or "index_01_r" not in B: print("%-10s sem dedos separados" % os.path.basename(arq)[:-6]); continue
    for o in bpy.data.objects:
        if o.type != "MESH" or o.parent != arm or o.hide_render: continue
        nm = [g.name for g in o.vertex_groups]
        for v in o.data.vertices:
            if v.groups: g = max(v.groups, key=lambda g: g.weight); P.setdefault(nm[g.group], []).append((*v.co, o.name[:5] in ("Corpo", "Body", "cabec")))
    P = {k: np.array(v) for k, v in P.items()}; h = lambda b: np.array(B[b].head_local); R = []
    for l in "lr":
        la = h("index_01_" + l) - h("pinky_01_" + l); la /= np.linalg.norm(la); q = np.vstack([P[f + "_0%d_%s" % (k, l)] for f in ("index", "middle", "ring", "pinky") for k in (1, 2) if f + "_0%d_%s" % (k, l) in P])[:, :3] @ la; w = np.ptp(np.percentile(q, [2, 98])) * esc.get("hand_" + l, 1)
        a, c = h("lowerarm_" + l), h("hand_" + l); d = (c - a) / np.linalg.norm(c - a); f = P["lowerarm_" + l][:, :3]; s = (f - a) @ d; m = (s > .55 * np.linalg.norm(c - a)) & (s < .95 * np.linalg.norm(c - a)); r = np.linalg.norm((f - a) - s[:, None] * d, axis=1)[m]; R.append((w, 2 * np.percentile(r, 85) if len(r) else 0))
    c = P["head"]; c = c[c[:, 3] > 0] if (c[:, 3] > 0).any() else c; cab = np.ptp(np.percentile(c[:, 2], [.5, 99.5])); x = np.mean([a / cab for a, _ in R]); y = np.mean([a / b if b else 9 for a, b in R])
    print("%-12s mão %4.1f cm  cabeça %4.1f cm  mão/cabeça %.2f  mão/pulso %.2f  %s" % (os.path.basename(arq)[:-6], R[1][0] * 100, cab * 100, x, y, "PEQUENA" if x < .42 else "GRANDE" if x > .62 else "ok" if y >= 1 else "some no pulso"))
