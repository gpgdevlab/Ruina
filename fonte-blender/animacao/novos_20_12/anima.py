"""Monta as ações de um lutador novo: abre <blend>, recria as ações de golpes_<id>.moves(h) e salva <id>_final.blend.
uso: blender -b --factory-startup --python-use-system-env --python anima.py -- --id tisne [--blend tisne.blend] [--poses golpes_tisne]
     [--out tisne_final.blend] [--only jab,cross] [--palitos folha.png]
golpes_<id>.py: moves(h) -> {acao: [(quadro_do_jogo_15fps, pose, easing), ...]}. Opcionais no módulo: LOOP (set extra),
PROPS {acao: {"evento": {"lancar": 6}, ...}}, EXTRA {acao: funcao(quadro_30fps, P) -> P}, depois(arm, acoes) para ossos extras."""
import sys, os, importlib
N = r"C:\home\claude\v4\novos"; sys.path.insert(0, N)
import bpy
import posekit as K
A = sys.argv[sys.argv.index("--") + 1:]
arg = lambda n, d="": A[A.index("--" + n) + 1] if "--" + n in A else d
cid = arg("id"); PZ = importlib.import_module(arg("poses", "golpes_" + cid)); only = [x for x in arg("only").split(",") if x]
bpy.ops.wm.open_mainfile(filepath=os.path.join(N, arg("blend", cid + ".blend")))
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for b in arm.data.bones: b.inherit_scale = "FULL"
# as ações originais são do corpo de base: saem todas, para não sobrar movimento emprestado
if not only:
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.matrix_basis.identity()
rig = K.Rig(arm); h = K.Helper(rig)
print("MEDIDAS", {k: tuple(round(x, 3) for x in v) for k, v in rig.len.items()}, "bacia", round(rig.H0["pelvis"].z, 3), "ombro", round(rig.H0["upperarm_r"].z, 3))
M = PZ.moves(h); LOOP = {"idle", "walk_fwd", "walk_back", "crouch"} | set(getattr(PZ, "LOOP", ()))
if arg("palitos"):
    K.stick_sheet(rig, M, os.path.join(N, arg("palitos")), 2, only or None); print("PALITOS OK"); sys.exit(0)
feitas = []
for nome, keys in M.items():
    if only and nome not in only: continue
    act = K.make_action(rig, nome, [(int(round(2 * g + 1)), P, *e) for g, P, *e in keys], extra=getattr(PZ, "EXTRA", {}).get(nome), trim=1 if nome in LOOP else 0)
    for k in list(act.keys()): del act[k]
    for k, v in getattr(PZ, "PROPS", {}).get(nome, {}).items(): act[k] = v
    if nome.startswith("jump"): act["chao"] = "livre"
    if nome in LOOP: act["loop"] = True
    if nome == "getup": act["origem_de"] = "knockdown"
    feitas.append(nome)
if hasattr(PZ, "depois"): PZ.depois(arm, feitas)
out = os.path.join(N, arg("out", cid + "_final.blend"))
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
open(os.path.join(N, "logs", "acoes_%s.txt" % cid), "w").write(" ".join(feitas))
print("ANIMA OK", len(feitas), "ações", out)
