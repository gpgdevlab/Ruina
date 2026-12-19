"""[agente E / skins] Skin FUTURISTA — tema único para os 10: liga cerâmica branca e grafite com costuras de painel,
cromo nas guarnições, trama de fibra nos tecidos, faixas de pintura na cor-assinatura, linhas de energia acesas
correndo pelas costuras e um visor aceso na altura dos olhos. Cada lutador mantém silhueta e materiais próprios:
o mapa abaixo diz em que liga vira cada material original.
"""
import numpy as np
from skin_lib import mk, voronoi, fbm, F32, rest_segs


def rest_z(ctx, f):
    """altura de repouso a uma fração f do tronco (0 = bacia, 1 = pescoço)."""
    for nm, a, b in rest_segs(ctx.cid):
        if nm == "tronco": return a[2] + (b[2] - a[2]) * f


# cor-assinatura de cada lutador: rampa de 3 tons da energia (escuro saturado, aceso, quase branco)
SIG = {
    "ysolde": [(110, 50, 220), (176, 120, 255), (240, 222, 255)],
    "morrowen": [(60, 170, 40), (150, 245, 70), (230, 255, 190)],
    "calyx": [(220, 110, 10), (255, 184, 50), (255, 240, 190)],
    "grael": [(60, 140, 230), (140, 210, 255), (230, 248, 255)],
    "vespera": [(220, 90, 170), (255, 160, 220), (255, 232, 246)],
    "ogrum": [(230, 70, 10), (255, 150, 40), (255, 232, 170)],
    "crysse": [(70, 180, 240), (170, 236, 255), (255, 255, 255)],
    "quillon": [(200, 14, 44), (255, 70, 90), (255, 200, 205)],
    "thallow": [(214, 130, 20), (255, 200, 70), (255, 244, 200)],
    "odrane": [(20, 170, 150), (80, 240, 210), (210, 255, 246)],
    "vessra": [(200, 82, 26), (255, 148, 64), (255, 226, 188)],
}
# material original -> papel na liga futurista
MAP = {
    "ysolde": dict(aco="casco", ouro="cromo", tecido="trama", runa="energia"),
    "morrowen": dict(casca="grafite", galho="cromo", musgo="acento", corda="trama", seiva="energia"),
    "calyx": dict(couro="trama", couro2="grafite", latao="cromo", vidro="vidro", tecido="grafite", ambar="energia"),
    "grael": dict(bronze="casco", patina="acento", ferro="grafite", corrente="cromo", la="trama", pano="trama",
                  roupa="grafite", espectro="energia"),
    "vespera": dict(quitina="casco", prata="cromo", penugem="trama", asa_indigo="holo", asa_rosa="holo",
                    asa_creme="holo", luar="energia"),
    "ogrum": dict(basalto="casco", cinza="grafite", couro="grafite", ferro="cromo", magma="energia"),
    "crysse": dict(tecido="trama", metal="cromo", cristal="vidro", miolo="casco", geada="energia"),
    "quillon": dict(porcelana="casco", latao="cromo", engrenagem="acento", juntas="grafite", esmalte="acento",
                    rubi="energia"),
    "thallow": dict(sombra="trama", fumaca="holo", couro="grafite", tira="trama", prata="cromo", osso="casco",
                    brasa="energia"),
    "odrane": dict(ferro="grafite", couro="trama", cracas="casco", coral="acento", alga="trama", vidro="vidro",
                   abissal="energia"),
    "vessra": dict(tecido="casco", lenco="acento", veu="trama", couro="grafite", cobre="cromo", osso="cromo",
                   ambar="energia", pele="casco", cabelo="grafite"),   # (18/12) visual novo: rosto e locs
}
# quanto da liga clara vira pintura (faixas na cor-assinatura) e tamanho dos painéis (m)
SEM_PINTURA = set()
APAGA_BRILHO = {"ogrum": 0.9}
LIVERY = {"ysolde": 0.16, "morrowen": 0.10, "grael": 0.14, "vespera": 0.20, "ogrum": 0.12, "quillon": 0.12,
          "thallow": 0.10, "odrane": 0.14, "calyx": 0.14, "crysse": 0.14, "vessra": 0.14}
PAINEL = {"ogrum": 0.13, "grael": 0.12, "morrowen": 0.12}


def _mix(a, b, t): return tuple(int(a[i] * (1 - t) + b[i] * t) for i in range(3))


def skin(cid):
    e = SIG[cid]
    acento = [_mix(e[0], (10, 10, 22), 0.78), _mix(e[0], (16, 16, 30), 0.58), _mix(e[0], (40, 40, 60), 0.32),
              _mix(e[1], (200, 200, 220), 0.25)]
    holo = [_mix(e[0], (12, 12, 30), 0.45), _mix(e[1], (30, 30, 60), 0.3), _mix(e[1], e[2], 0.4), e[2]]
    cats = [
        mk("casco", [(46, 52, 70), (98, 108, 132), (166, 176, 198), (222, 228, 240), (255, 255, 255)],
           [0.22, 0.46, 0.72, 0.98], kd=0.75, ka=0.25, ks=0.55, sp=30, crev=0.3, line=(14, 16, 30), voto=1.2),
        mk("grafite", [(12, 14, 22), (24, 28, 40), (42, 48, 66), (72, 82, 106), (132, 144, 172)],
           [0.18, 0.44, 0.74, 1.0], kd=0.75, ka=0.25, ks=0.6, sp=40, crev=0.3, line=(3, 3, 8)),
        mk("cromo", [(28, 32, 46), (80, 90, 114), (164, 176, 202), (236, 242, 255)],
           [0.25, 0.56, 0.86], kd=0.7, ka=0.3, ks=0.85, sp=18, crev=0.2, line=(6, 6, 14), voto=1.4),
        mk("trama", [(13, 15, 23), (22, 26, 38), (36, 42, 58), (56, 64, 86)], [0.12, 0.36, 0.66],
           crev=0.6, line=(3, 3, 7)),
        mk("acento", acento, [0.2, 0.48, 0.8], kd=0.75, ka=0.25, ks=0.45, sp=26, crev=0.2,
           line=_mix(e[0], (0, 0, 0), 0.8), voto=1.3),
        mk("vidro", [(8, 10, 22), (18, 26, 50), (40, 60, 100), (150, 190, 240)], [0.3, 0.62, 0.96],
           kd=0.6, ka=0.4, ks=0.95, sp=50, crev=0.0, line=(2, 4, 10), voto=1.3),
        mk("holo", holo, [0.25, 0.5, 0.8], kd=0.6, ka=0.4, ks=0.3, sp=10, crev=0.0, line=_mix(e[0], (0, 0, 0), 0.75)),
        mk("costura", [(6, 8, 14), (16, 18, 30)], [0.55], crev=0.0, line=(2, 2, 6), voto=3.0),
        mk("energia", e, [0.5, 1.6], glow=True, line=_mix(e[0], (0, 0, 0), 0.7), voto=6.0),
    ]
    I = {c["nome"]: i for i, c in enumerate(cats)}
    # cobertura mínima herdada (galhos/fios finos do original não podem sumir na skin)
    import pixelB_style as ST
    for bc in ST.config(cid)["cats"]:
        if "cob" in bc and bc["nome"] in MAP[cid]:
            r = cats[I[MAP[cid][bc["nome"]]]]; r["cob"] = min(r.get("cob", 6), bc["cob"])
    mp = MAP[cid]; lv_on = cid not in SEM_PINTURA

    def build(ctx):
        A = ctx.A; P = ctx.P; b = ctx.body(); rad = b["rad"]; t = b["t"]
        cat = np.full(A.shape, -1, np.int16)
        for nome, papel in mp.items():
            cat[ctx.m(nome)] = I[papel]
        cat[A & (cat < 0)] = I["grafite"]
        E = np.where(cat == I["energia"], ctx.E, 0).astype(F32)
        dv = np.zeros(A.shape, F32)
        if cid in APAGA_BRILHO:     # rachaduras orgânicas do original viram costura; só o miolo forte acende
            fraco = (cat == I["energia"]) & (ctx.E < APAGA_BRILHO[cid])
            cat[fraco] = I["costura"]
        corpo = b["d"] < 0.22
        duro = ((cat == I["casco"]) | (cat == I["grafite"]) | (cat == I["acento"]) | (cat == I["cromo"])) & corpo
        sg = ctx.seg
        # pintura na cor-assinatura: ombreiras, braçadeiras e caneleiras
        liv = (sg("ombro_*") | (sg("braco_*") & (t < 0.3)) | (sg("antebraco_*") & (t > 0.3) & (t < 0.78))
               | (sg("canela_*") & (t > 0.25) & (t < 0.7)))
        if lv_on: cat[(cat == I["casco"]) & liv & corpo] = I["acento"]
        # juntas articuladas em grafite: joelhos, cotovelos, pescoço, cintura
        junta = ((sg("canela_*") & (t < 0.1)) | (sg("antebraco_*") & (t < 0.1)) | (sg("cabeca") & (t < 0.18))
                 | (sg("tronco") & (t > 0.1) & (t < 0.2)))
        cat[junta & duro & (cat != I["cromo"])] = I["grafite"]
        # costuras de painel: anéis nos membros e faixas no tronco, linha do meio na frente/costas
        seam = np.zeros(A.shape, bool)
        for nm, t0 in ((("braco_l", "braco_r"), 0.55), (("antebraco_l", "antebraco_r"), 0.3),
                       (("coxa_l", "coxa_r"), 0.5), (("canela_l", "canela_r"), 0.25), (("canela_l", "canela_r"), 0.7),
                       (("tronco",), 0.36), (("tronco",), 0.64)):
            seam |= ctx.ring(nm, t0, 0.008)
        seam |= sg("tronco") & (np.abs(P[..., 0]) < 0.008) & (np.abs(rad[..., 1]) > 0.5)
        dv[duro & ~seam] += 0.0
        cat[duro & seam] = I["costura"]
        # energia: punhos, tornozelos, faixa lateral das coxas e braços, núcleo no peito
        en = ctx.ring(("antebraco_l", "antebraco_r"), 0.82, 0.011) | ctx.ring(("canela_l", "canela_r"), 0.76, 0.011)
        lat = np.where(P[..., 0] >= 0, 1.0, -1.0)
        en |= (sg("coxa_*") | sg("braco_*")) & (rad[..., 0] * lat > 0.965) & (t > 0.12) & (t < 0.88)
        en &= corpo & (cat != I["trama"]) | (en & corpo & (cat == I["trama"]))
        cat[en] = I["energia"]; E[en] = 1.0
        segs = b["names"]
        zc = float(rest_z(ctx, 0.72))
        frente = sg("tronco") & (rad[..., 1] < -0.55)
        dd = np.abs(P[..., 0]) + np.abs(P[..., 2] - zc) * 0.8
        nucleo = frente & (dd < 0.03)
        aro = frente & (dd >= 0.03) & (dd < 0.046)
        cat[aro] = I["cromo"]; dv[aro] += 0.3
        cat[nucleo] = I["energia"]; E[nucleo] = np.where(dd[nucleo] < 0.016, 2.0, 1.0)
        # trama de fibra: xadrez diagonal de 2 px (relevo leve)
        tr = cat == I["trama"]
        q = np.floor((P[..., 0] + P[..., 2]) / 0.03) + np.floor((P[..., 1] - P[..., 2]) / 0.03)
        dv += np.where(tr, np.where(q % 2 == 0, 0.07, -0.05), 0)
        # holograma: linhas de varredura que andam com o corpo
        ho = cat == I["holo"]
        sc = np.modf(np.abs(P[..., 2]) / 0.032)[0] < 0.34
        dv += np.where(ho, np.where(sc, 0.25, -0.05), 0)
        # vidro: reflexo diagonal
        vi = cat == I["vidro"]
        dv += np.where(vi & (np.abs(np.modf(np.abs(P[..., 0] - P[..., 2]) / 0.09)[0] - 0.5) < 0.07), 0.5, 0)
        # visor aceso
        vz = ctx.visor()
        cat[vz] = I["energia"]; E[vz] = 2.0
        return {"cat": cat, "E": E, "dv": dv}

    return {"id": "futurista", "nome": "FUTURISTA", "cats": cats, "build": build, "rim": e[1]}
