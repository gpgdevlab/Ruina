"""Sprites do Morrowen — ações novas da rodada arcade (cópia de sprite_morrowen.py com o que muda nelas).
uso: bvenv/python sprite_morrowen_sf.py -- --out DIR --actions a,b [--threads 2] [opções de sprite_common]
- pulos (jump, jump_kick, jump_punch): SEM encostar o ponto mais baixo no chão (a pelve fica na altura do idle e
  os pés recolhem; o jogo faz a parábola);
- getup: origem = a mesma do knockdown (continua de onde ele caiu); meta ganha "desloc_final" [dx, 0] em metros
  (onde a raiz termina em relação à origem; o jogo move o nó por isso ao terminar);
- special: meta ganha "evento": {"lancar": i} (lido da propriedade da action);
- crouch é loop."""
import sys, os, json, bpy
sys.path.insert(0, "/home/ruina/work/scripts")
import sprite_common as S

AIR = {"jump", "jump_kick", "jump_punch"}
S.LOOP = set(S.LOOP) | {"crouch"}
opt = S.parse_args()
bpy.ops.wm.open_mainfile(filepath="/home/ruina/work/out/morrowen/m_final.blend")
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for o in bpy.data.objects:
    if o.type == "MESH": o.hide_render = False
for mn, k in (("morrowen_casca", 1.8), ("morrowen_adereco", 1.6), ("morrowen_olhos", 1.6)):
    b = bpy.data.materials[mn].node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Strength"].default_value *= k
# os mesmos limites do original (só valem se essas ações forem pedidas)
if "cross" in opt["actions"]: S.limit_twist(arm, "cross", lim_p=-34, lim_c=-24, support=None)
if "kick_round" in opt["actions"]: S.limit_twist(arm, "kick_round", lim_p=-34, lim_c=-26, support="thigh_l")
style = dict(sat=1.1, contrast=1.06, glow_gain=1.3, zthr=0.05, ncos=0.5, crease=0.45, w_sil=2)
acts = opt["actions"]
ground = [a for a in acts if a not in AIR]
air = [a for a in acts if a in AIR]
if ground:
    o2 = dict(opt); o2["actions"] = ground; S.render_actions("morrowen", arm, o2, style, ground=True)
if air:
    o2 = dict(opt); o2["actions"] = air; S.render_actions("morrowen", arm, o2, style, ground=False)
out = opt["out"]
PX = S.PXM
if "getup" in acts:
    mp = out + "/meta/getup.json"; m = json.load(open(mp))
    ref = json.load(open(out + "/meta/knockdown.json"))["origem_canvas"]
    old = m["origem_canvas"]; dx, dy = ref[0] - old[0], ref[1] - old[1]
    m["origem_canvas"] = ref
    for q in m["quadros"]:
        q["origem"] = [q["origem"][0] + dx, q["origem"][1] + dy]
        for b, (fx, fy) in q["ossos"].items():
            q["ossos"][b] = [round(fx - dx / PX, 4), round(fy + dy / PX, 4)]
    m["desloc_final"] = [m["quadros"][-1]["ossos"]["pelvis"][0], 0.0]
    json.dump(m, open(mp, "w"), indent=1)
    print("GETUP origem ->", ref, "desloc_final", m["desloc_final"])
if "special" in acts:
    mp = out + "/meta/special.json"; m = json.load(open(mp))
    ev = bpy.data.actions["special"].get("evento")
    m["evento"] = {k: int(v) for k, v in dict(ev).items()} if ev else {"lancar": 9}
    json.dump(m, open(mp, "w"), indent=1)
    print("SPECIAL evento", m["evento"])
print("SPRITES OK")
