"""Cria as ações do HEXAGOR. uso: python anima.py <hexagor.blend> <hexagor_final.blend> [ações separadas por vírgula]   (python com o bpy instalado)"""
import sys, os
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [AQUI, os.path.join(AQUI, "..", "novos_20_12")]
ENT, SAI = sys.argv[1:3]; SO = [x for x in (sys.argv[3] if len(sys.argv) > 3 else "").split(",") if x]
import bpy
import posekit as K, golpes_hexagor as PZ
bpy.ops.wm.open_mainfile(filepath=ENT); arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
for a in list(bpy.data.actions): bpy.data.actions.remove(a)
for pb in arm.pose.bones: pb.matrix_basis.identity(); pb.rotation_mode = "QUATERNION"
rig = K.Rig(arm); rig.order = [b for b in rig.order if not b.startswith(("boca_", "fita", "arma", "asa_"))]; M = PZ.moves(K.Helper(rig)); LOOP = {"idle", "walk_fwd", "walk_back", "crouch"}; feitas = []
for nome, keys in M.items():
    if SO and nome not in SO: continue
    act = K.make_action(rig, nome, [(int(round(2 * g + 1)), P, *e) for g, P, *e in keys], extra=PZ.EXTRA.get(nome), trim=1 if nome in LOOP else 0)
    for k, v in PZ.PROPS.get(nome, {}).items(): act[k] = v
    if nome.startswith("jump"): act["chao"] = "livre"
    if nome in LOOP: act["loop"] = True
    if nome == "getup": act["origem_de"] = "knockdown"
    feitas.append(nome)
PZ.depois(arm, feitas)
bpy.ops.wm.save_as_mainfile(filepath=SAI, compress=True); print("ANIMA OK", ",".join(feitas))
