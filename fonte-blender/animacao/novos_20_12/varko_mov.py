"""VARKO: movimento dos ossos extras, depois que as ações já existem (gancho "depois" do anima.py).
- lenco / manto / cauda: seguem o corpo com atraso (arrasto pela velocidade), sem entrar no chão;
- armas do lobo: cada pedaço voa até a mão, trava, bate e se desfaz."""
import math
import bpy
import numpy as np
from mathutils import Vector, Quaternion, Matrix
from varko_armas import PEDACOS

W = lambda f, l, u: Vector((l, -f, u))


def _usa(arm, act):
    arm.animation_data.action = act; arm.animation_data.action_slot = act.slots[0]


def _panos(arm, act, f0, f1, loop):
    """rotação no plano da tela: ângulo + = ponta sobe"""
    sc = bpy.context.scene; B = arm.data.bones; n = f1 - f0 + 1
    alvo = [(b, p, g, lim, seg) for b, p, g, lim, seg in (("lenco", "spine_03", 14, 38, .25), ("manto", "spine_03", 10, 34, .55), ("cauda", "pelvis", 8, 26, .6)) if b in B]
    pos = {b: [] for b, *_ in alvo}; qp = {b: [] for b, *_ in alvo}
    for f in range(f0, f1 + 1):
        sc.frame_set(f)
        for b, p, *_ in alvo:
            pb = arm.pose.bones[p]
            qp[b].append(pb.matrix.to_quaternion() @ B[p].matrix_local.to_quaternion().inverted())
            pos[b].append(pb.matrix @ B[p].matrix_local.inverted() @ B[b].head_local)
    for b, p, g, lim, seg in alvo:
        R0 = B[b].matrix_local.to_quaternion(); a = 0.0; va = 0.0; pb = arm.pose.bones[b]; pb.rotation_mode = "QUATERNION"
        voltas = 3 if loop else 1; saida = []
        for k in range(n * voltas):
            i = k % n; j = (i + 1) % n if loop else min(i + 1, n - 1); h = (i - 1) % n if loop else max(i - 1, 0)
            v = (pos[b][j] - pos[b][h]) * 15.0                       # m/s
            quer = max(-lim, min(lim, -v.z * g * 1.6 + abs(v.y) * g * .5)) + 5 * math.sin(2 * math.pi * 2 * i / n if loop else i * .55)
            va = va * .62 + (quer - a) * .22; a += va                 # mola amortecida
            saida.append(a)
        for i in range(n):
            a = saida[-n:][i]
            # inclinação do pai no plano da tela, só uma parte passa (o pano pende pelo peso)
            d = qp[b][i] @ Vector((0, 1, 0)); inc = math.degrees(math.atan2(d.z, d.y if abs(d.y) > .2 else math.copysign(.2, d.y)))
            inc = max(-70, min(75, inc)) * seg
            deitado = pos[b][i].z < .45
            ang = inc + a
            if deitado: ang = max(ang, 14.0 if b == "lenco" else 22.0) if b != "cauda" else max(ang, 10)
            Q = Quaternion((1, 0, 0), math.radians(ang))              # leva +Y (trás) para cima
            q = R0.inverted() @ qp[b][i].inverted() @ Q @ R0
            pb.rotation_quaternion = q; pb.keyframe_insert("rotation_quaternion", frame=f0 + i, group=b)


def _poe(arm, b, p, ang, esc, f, gira=0.0, lado=0.0):
    """p no espaço do personagem (f, l, u); ang = direção da arma (0 = frente, 90 = cima)"""
    R = arm.data.bones[b].matrix_local
    M = Matrix.Translation(W(*p)) @ Quaternion((1, 0, 0), math.radians(-ang)).to_matrix().to_4x4()
    if lado: M = M @ Quaternion((0, 0, 1), math.radians(lado)).to_matrix().to_4x4()
    if gira: M = M @ Quaternion((1, 0, 0), math.radians(gira)).to_matrix().to_4x4()
    bs = R.inverted() @ M @ Matrix.Scale(max(esc, 1e-4), 4) @ R
    pb = arm.pose.bones[b]; pb.rotation_mode = "QUATERNION"
    pb.location, pb.rotation_quaternion, pb.scale = bs.decompose()
    for d in ("location", "rotation_quaternion", "scale"): pb.keyframe_insert(d, frame=f, group=b)


def _lerp(tab, g):
    if g <= tab[0][0]: return tab[0][1]
    for (a, x), (b, y) in zip(tab, tab[1:]):
        if a <= g <= b:
            t = (g - a) / (b - a); return tuple(p + (q - p) * t for p, q in zip(x, y)) if isinstance(x, tuple) else x + (y - x) * t
    return tab[-1][1]


def _junta(g, t0, t1, t2, t3, i):
    """0..1 montado; devolve (k, sumindo)"""
    d = .12 * i
    if g < t0 + d: return 0.0, False
    if g < t1: return (g - t0 - d) / max(.01, t1 - t0 - d), False
    if g < t2 + d * .5: return 1.0, False
    if g < t3: return 1.0 - (g - t2 - d * .5) / max(.01, t3 - t2 - d * .5), True
    return 0.0, True


def _espalha(nome, i, k, sumindo):
    """deslocamento do pedaço longe do lugar: junta vindo de trás e de baixo, desfaz caindo para a frente"""
    h = lambda q: math.modf(abs(math.sin((i * 7 + len(nome) * 3 + q) * 12.9898) * 43758.5))[0]
    e = 1 - k
    if sumindo: return (e * (.10 + .45 * h(1)), -e * .1, e * (.30 * h(2)) - e * e * .55), e * (120 + 260 * h(3)) * (1 if h(4) > .5 else -1)
    return (-e * (.10 + .50 * h(1)), -e * .1, -e * (.10 + .45 * h(2))), e * (90 + 240 * h(3)) * (1 if h(4) > .5 else -1)


def _armas(arm, act, f0, f1, plano):
    sc = bpy.context.scene; PB = arm.pose.bones
    for f in range(f0, f1 + 1):
        sc.frame_set(f); g = (f - 1) / 2.0
        c = lambda v: (-v.y, v.x, v.z)
        m = {s: c((PB["hand_" + s].head + PB["middle_01_" + s].head) * .5) for s in "lr"}
        for arma, bs in PEDACOS.items():
            pl = plano.get(arma)
            for i, b in enumerate(bs):
                if pl is None: _poe(arm, b, m["r"], 0, 0, f); continue
                t = pl["t"]; k, some = _junta(g, *t, i if arma != "corrente" else i * .5)
                if k <= 0.0: _poe(arm, b, m["r"], 0, 0, f); continue
                de, gi = _espalha(arma, i, k, some); esc = .55 + .45 * k if k < 1 else 1.0
                if arma == "garras":
                    s = b[-1]; p = m[s]; _poe(arm, b, p, _lerp(pl["ang_" + s], g), k, f, lado=0); continue
                if arma == "corrente":
                    ponta = _lerp(pl["ponta"], g); bar = _lerp(pl["bar"], g); p0 = m["r"]
                    ctrl = ((p0[0] + ponta[0]) / 2 + bar[0], (p0[2] + ponta[1]) / 2 + bar[1])
                    q = lambda t: ((1 - t) ** 2 * p0[0] + 2 * t * (1 - t) * ctrl[0] + t * t * ponta[0], (1 - t) ** 2 * p0[2] + 2 * t * (1 - t) * ctrl[1] + t * t * ponta[1])
                    t = i / 10.0; a0, a1 = q(max(0, t - .05)), q(min(1, t + .05)); x = q(t)
                    an = math.degrees(math.atan2(a1[1] - a0[1], a1[0] - a0[0]))
                    _poe(arm, b, (x[0] + de[0], p0[1] + de[1], max(.08, x[1] + de[2])), an, esc * (1.15 if b == "cor_g" else 1.0), f, gira=gi); continue
                an = _lerp(pl["ang"], g); r = math.radians(an); p = list(m["r"])
                if b == "srr_disco": p[0] += math.cos(r) * .62; p[2] += math.sin(r) * .62; gi += g * pl.get("giro", 0)
                _poe(arm, b, (p[0] + de[0], p[1] + de[1] - .02, max(.06 if k < 1 else -9, p[2] + de[2])), an, esc, f, gira=gi)


def depois(arm, feitas):
    import importlib
    PL = {}
    if "srr_cano" in arm.data.bones: PL = importlib.import_module("golpes_varko_lobo").ARMAS
    for nome in feitas:
        act = bpy.data.actions[nome]; _usa(arm, act)
        f0, f1 = int(round(act.frame_range[0])), int(round(act.frame_range[1]))
        _panos(arm, act, f0, f1, bool(act.get("loop")))
        if "srr_cano" in arm.data.bones: _armas(arm, act, f0, f1, PL.get(nome, {}))
