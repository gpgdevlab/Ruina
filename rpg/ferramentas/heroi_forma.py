"""Rosto e corpo do herói. É aqui que se mexe para mudar a cara dele."""
import numpy as np
from corpo import *

RACA = {"african": .42, "caucasian": .40, "asian": .18}
ESCALA = .94
CABECA = 1.09
CORPO = dict(musculo=.42, peso=-.28, altura=.25, proporcao=.75)
DETALHES = {
    # rosto em cunha: maçã alta, bochecha funda, queixo estreito
    "head/head-oval": .3, "head/head-invertedtriangular": .45, "head/head-fat-decr": .6, "head/head-angle-in": .1,
    "chin/chin-bones-incr": .45, "chin/chin-width-decr": .55, "chin/chin-prominent-incr": .3, "chin/chin-height-decr": .15,
    "cheek/*-cheek-bones-incr": .7, "cheek/*-cheek-volume-decr": .5, "cheek/*-cheek-inner-decr": .2,
    # olho grande e puxado: é onde a estilização mais aparece
    "eyes/*-eye-scale-incr": 1.45, "eyes/*-eye-corner2-up": .6, "eyes/*-eye-height2-incr": .55, "eyes/*-eye-height3-incr": .25, "eyes/*-eye-bag-decr": .8, "eyes/*-eye-push1-in": .2, "eyes/*-eye-trans-out": .12,
    "eyebrows/eyebrows-angle-up": .15, "eyebrows/eyebrows-trans-forward": .1, "forehead/forehead-temple-decr": .1,
    # nariz pequeno, com o osso quebrado antigo
    "nose/nose-hump-incr": .25, "nose/nose-point-width-decr": .8, "nose/nose-flaring-decr": .7, "nose/nose-width1-decr": .4, "nose/nose-width2-decr": .4, "nose/nose-width3-decr": .7, "nose/nose-scale-vert-decr": .35, "nose/nose-point-up": .25, "nose/nose-volume-decr": .35,
    "mouth/mouth-scale-horiz-decr": .35, "mouth/mouth-upperlip-volume-decr": .45, "mouth/mouth-lowerlip-volume-decr": .25, "mouth/mouth-trans-up": .15,
    "neck/neck-scale-horiz-incr": .15, "torso/torso-vshape-incr": .7, "torso/torso-muscle-dorsi-incr": .3,
}

# caretas: o jogo mistura estas por cima do rosto parado
U = "expression/units/caucasian/"
CARETAS = {
    "pisca": {U + "eye-left-closure": 1., U + "eye-right-closure": 1.},
    "franze": {U + "eyebrows-left-down": 1., U + "eyebrows-right-down": 1., U + "eye-left-slit": .35, U + "eye-right-slit": .35, U + "nose-compression": .5, U + "mouth-compression": .5},
    "dor": {U + "eyebrows-left-inner-up": .5, U + "eyebrows-right-inner-up": .5, U + "eyebrows-left-down": .6, U + "eyebrows-right-down": .6, U + "eye-left-closure": .75, U + "eye-right-closure": .75, U + "nose-left-elevation": .7, U + "nose-right-elevation": .7, U + "mouth-retraction": .7},
}

def forma(mais={}):
    v, uv, faces, grupos = le_obj(f"{MP}/3dobjs/base.obj")
    molda(v, RACA, detalhes={**DETALHES, **mais}, **CORPO)
    v *= .1 * ESCALA   # a malha vem em decímetros
    # cabeça um pouco maior que a real, crescendo a partir do pescoço
    g = np.array(grupos); cubo = lambda n: v[[i for (f, _), k in zip(faces, g) if k == n for i in f]].mean(0); base_ = cubo("joint-head"); t = np.clip((v[:, 1] - base_[1] + .055) / .06, 0, 1)[:, None]; v = v + (v - base_) * (CABECA - 1) * t * t * (3 - 2 * t)
    pe = v[[i for (f, _), g in zip(faces, grupos) if g == "body" for i in f]][:, 1].min(); v[:, 1] -= pe
    p, W, nomes, J = encaixa(v, faces, grupos)
    pe = p[[i for (f, _), g in zip(faces, grupos) if g == "body" for i in f]][:, 1].min(); p[:, 1] -= pe
    J = {n: (a, R, t - np.array([0, pe, 0]) if n != "root" else t) for n, (a, R, t) in J.items()}
    return dict(v=p, v0=v, uv=uv, faces=faces, grupos=grupos, W=W, nomes=nomes, J=J)

if __name__ == "__main__":
    d = forma(); b = sorted({i for (f, _), g in zip(d["faces"], d["grupos"]) if g == "body" for i in f}); V = d["v"][b]
    print("altura", V[:, 1].max().round(3), "envergadura", np.ptp(V[:, 0]).round(3), "sem peso", int((d["W"][b].sum(1) == 0).sum()))
    M = esqueleto_mov()
    for n in ("pelvis", "spine_03", "neck_01", "head", "clavicle_l", "upperarm_l", "hand_l", "thigh_l", "calf_l", "foot_l", "ball_l"): print(n, d["J"][n][2].round(3), M[n][2].round(3))
