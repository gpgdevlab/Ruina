"""Verificador de "corpo normal" para os golpes (17/12). Lê um anim.blend e mede, quadro a quadro (30 fps), o que
faz um golpe parecer quebrado. Não altera nada.

uso: blender -b --python verificador_corpo.py -- <anim.blend> [acao1,acao2,...] [--json saida.json]

Checagens (por ação):
  JOELHO/COTOVELO  passa do reto (hiperextensão), dobra mais que 155 graus (calcanhar no quadril: a junta degenera
                   e a canela/antebraço gira sozinho), dobra para o lado, ou torção grande do antebraço/canela.
  SALTO            entre dois sprites seguidos (a cada 2 quadros) a mão (soco) anda mais que 45 cm ou o pé (chute) mais que 65 cm
                   alcance máximo dele de uma vez (pose que "liga e desliga").
  PREPARACAO       nenhum sprite antes do pico com o membro entre 20% e 65% da extensão (sem quadro intermediário).
  CORPO PARADO     do 1º quadro ao pico: bacia anda < 4 cm E o tronco gira < 12 graus (só o membro se mexe).
  PE ESCORREGA     pé de apoio no chão (z < 6 cm) desliza > 4 cm entre sprites seguidos sem levantar.
  RECOLHIDA        o último sprite ainda está a > 30% da extensão (não volta à guarda).
"""
import sys, math, json
import bpy
from mathutils import Vector

a = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
saida = None
if "--json" in a:
    i = a.index("--json"); saida = a[i + 1]; a = a[:i] + a[i + 2:]
blend = a[0]
pedidas = a[1].split(",") if len(a) > 1 and a[1] else None
GOLPES = ["jab", "cross", "kick_front", "kick_round", "crouch_punch", "crouch_kick", "jump_punch", "jump_kick"]

bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
arm = [o for o in bpy.data.objects if o.type == "ARMATURE"][0]
PB = arm.pose.bones
MW = arm.matrix_world


def W(n, tail=False):
    b = PB[n]; return MW @ (b.tail if tail else b.head)


def angulo(v1, v2):
    return math.degrees(v1.angle(v2)) if v1.length > 1e-6 and v2.length > 1e-6 else 0.0


def yaw_tronco():
    """giro do tronco no plano do chão: direção ombro_r -> ombro_l."""
    d = W("upperarm_l") - W("upperarm_r"); d.z = 0
    return math.degrees(math.atan2(d.y, d.x))


_REST = {}
def dobra(pai, filho):
    """dobra da junta em graus com SINAL: + = dobra normal, - = além de reto (hiperextensão).
    MakeHuman (calibrado 17/12): cotovelo e joelho dobram em torno do X local do osso filho, e no repouso o
    cotovelo já vem dobrado. dobra = dobra_repouso + giro em X (swing) desde o repouso. Retorna (dobra, torção)."""
    up = PB[pai]; lo = PB[filho]
    if filho not in _REST:
        A = up.bone.head_local; B = lo.bone.head_local; C = lo.bone.tail_local
        _REST[filho] = angulo(B - A, C - B)
    rel = up.matrix.to_3x3().inverted() @ lo.matrix.to_3x3()
    rest = up.bone.matrix_local.to_3x3().inverted() @ lo.bone.matrix_local.to_3x3()
    sw, tw = (rest.inverted() @ rel).to_quaternion().to_swing_twist("Y")
    ax, ang = sw.to_axis_angle()
    geo = angulo(lo.head - up.head, lo.tail - lo.head)          # dobra geométrica (0 = reto)
    lateral = abs(ax.z) if math.degrees(ang) > 15 else 0.0      # fração do giro que é para o LADO (não em X)
    return _REST[filho] + math.degrees(ang) * ax.x, abs(math.degrees(tw)), geo, lateral


LIMITE = {"joelho": 155, "cot": 155}   # dobra máxima de um corpo real (graus)
FRENTE = Vector((0, -1, 0))   # frente do personagem em todos os scripts: -Y do Blender (direita da tela)


def membro(acao):
    if "kick" in acao: return ["foot_l", "foot_r"], ["thigh_l", "thigh_r"]
    return ["hand_l", "hand_r"], ["upperarm_l", "upperarm_r"]


def avaliar(nome):
    act = bpy.data.actions[nome]
    arm.animation_data.action = act
    if act.slots: arm.animation_data.action_slot = act.slots[0]
    f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
    quadros = list(range(f0, f1 + 1))
    sprites = quadros[::2]
    pontas, raizes = membro(nome)
    # sinal "normal" do cotovelo: o do quadro 1 (guarda)
    sc.frame_set(f0)
    P0 = W("pelvis").copy()
    dados = []
    for f in quadros:
        sc.frame_set(f)
        d = {"f": f, "pel": W("pelvis").copy(), "yaw": yaw_tronco()}
        for p, r in zip(pontas, raizes):
            d[p] = W(p).copy(); d["ext_" + p] = (W(p) - P0).dot(FRENTE)   # avanço para a frente (como o jogo mede)
        for s in "lr":
            d["joelho_" + s] = dobra("thigh_" + s, "calf_" + s)
            d["cot_" + s] = dobra("upperarm_" + s, "lowerarm_" + s)
            d["pe_" + s] = W("foot_" + s).copy()
        dados.append(d)
    # qual ponta golpeia: a que mais estende em relação ao 1º quadro
    ganho = {p: max(x["ext_" + p] for x in dados) - dados[0]["ext_" + p] for p in pontas}
    pg = max(ganho, key=ganho.get)
    ext = [x["ext_" + pg] for x in dados]
    e0, emax = ext[0], max(ext); ipico = ext.index(emax)
    frac = lambda e: (e - e0) / max(emax - e0, 1e-6)
    problemas = []
    # joelho / cotovelo
    for x in dados:
        for s in "lr":
            for junta, rot in (("joelho", "JOELHO"), ("cot", "COTOVELO")):
                dob, tor, geo, lat = x[junta + "_" + s]
                if geo > LIMITE[junta]:
                    problemas.append((rot, x["f"], "%s %s dobra %.0f graus (corpo real: até %d)" % (junta, s, geo, LIMITE[junta])))
                if lat > 0.5 and geo > 20:
                    problemas.append((rot, x["f"], "%s %s dobrando para o lado (%.0f%% do giro)" % (junta, s, 100 * lat)))
                if dob < -8:
                    problemas.append((rot, x["f"], "%s %s passa do reto (%.0f graus ao contrário)" % (junta, s, -dob)))
                if tor > 70:
                    problemas.append((rot, x["f"], "%s %s com torção de %.0f graus" % (junta, s, tor)))
    # salto entre sprites
    alc = max(emax - e0, 0.05)
    sp = [dados[quadros.index(f)] for f in sprites]
    for k in range(1, len(sp)):
        dd = (sp[k][pg] - sp[k - 1][pg]).length
        if dd > (0.65 if "kick" in nome else 0.45):
            problemas.append(("SALTO", sp[k]["f"], "%s anda %.0f cm de um sprite para o outro" % (pg, dd * 100)))
    # preparação: algum sprite antes do pico com 25-80% da extensão
    antes = [x for x in sp if x["f"] < dados[ipico]["f"]]
    if not any(0.20 <= frac(x["ext_" + pg]) <= 0.65 for x in antes):
        problemas.append(("PREPARACAO", dados[ipico]["f"], "nenhum sprite intermediário antes do pico (%s)" % pg))
    # corpo parado
    dpel = (dados[ipico]["pel"] - dados[0]["pel"]).length
    dyaw = abs(((dados[ipico]["yaw"] - dados[0]["yaw"]) + 180) % 360 - 180)
    if dpel < 0.04 and dyaw < 12 and not nome.startswith("jump"):
        problemas.append(("CORPO PARADO", dados[ipico]["f"], "bacia %.0f cm, tronco %.0f graus até o pico" % (dpel * 100, dyaw)))
    # pé de apoio escorregando (só fora do ar)
    if not nome.startswith("jump"):
        for k in range(1, len(sp)):
            for s in "lr":
                p0, p1 = sp[k - 1]["pe_" + s], sp[k]["pe_" + s]
                if p0.z < 0.06 + p1.z * 0 and p1.z < 0.06:
                    h = Vector((p1.x - p0.x, p1.y - p0.y)).length
                    if h > 0.04 and "foot_" + s != pg:
                        problemas.append(("PE ESCORREGA", sp[k]["f"], "pé %s desliza %.0f cm no chão" % (s, h * 100)))
    # recolhida
    if frac(sp[-1]["ext_" + pg]) > 0.30 and not nome.startswith("jump"):
        problemas.append(("RECOLHIDA", sp[-1]["f"], "termina a %.0f%% da extensão" % (100 * frac(sp[-1]["ext_" + pg]))))
    return {"acao": nome, "ponta": pg, "sprites": len(sp), "pico_sprite": (dados[ipico]["f"] - f0) // 2,
            "alcance_m": round(emax - e0, 3), "bacia_cm": round(dpel * 100, 1), "tronco_graus": round(dyaw, 1),
            "problemas": problemas}


acoes = pedidas or [g for g in GOLPES if g in bpy.data.actions]
res = []
for n in acoes:
    r = avaliar(n); res.append(r)
    tipos = {}
    for t, f, msg in r["problemas"]: tipos.setdefault(t, []).append((f, msg))
    print("VERIF %-13s ponta=%-7s pico=sprite %d/%d  bacia=%4.1fcm tronco=%4.1fgr  %s" % (
        n, r["ponta"], r["pico_sprite"], r["sprites"], r["bacia_cm"], r["tronco_graus"],
        "OK" if not tipos else " | ".join("%s x%d (ex.: f%d %s)" % (t, len(v), v[0][0], v[0][1]) for t, v in tipos.items())))
if saida:
    json.dump(res, open(saida, "w"), ensure_ascii=False, indent=1, default=str)
