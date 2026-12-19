"""[trabalhador iskra / skins] Skins da ISKRA: FUTURISTA (energia dourada) e VÉU DE CINZAS (veu_cinzas).
Reaproveita rev/e/tools (skin_lib, skin_futurista, skin_run) sem editá-los.
uso: python3 iskra_skins.py [--prev idle_00,...] [--skins futurista,veu_cinzas]
"""
import os, sys, argparse
import numpy as np
sys.path.insert(0, "/home/ruina/rev/e/tools")
import skin_lib as SL
from skin_lib import mk, fbm, vnoise, voronoi, F32, rest_segs
import skin_futurista as SF
import skin_run as SR
import pixelB_style as ST

CID = "iskra"
SR.PREV = "/home/ruina/rev/iskra_sk/prev"

# ---------------------------------------------------------------- FUTURISTA: só acrescenta a Iskra ao mapa comum
SF.SIG[CID] = [(196, 132, 18), (255, 212, 84), (255, 246, 206)]
# (17/12) visual novo: rosto à mostra vira máscara de cerâmica, cabelo grafite, sangue vira faixa de pintura, olhos energia
SF.MAP[CID] = dict(veu="casco", tunica="grafite", veste="acento", couro="trama", pedra="grafite", osso="cromo",
                   cobre="cromo", pele="casco", cabelo="grafite", sangue="acento", azul="energia")
SF.LIVERY[CID] = 0.14


def _zr(ctx):
    """alturas de repouso: pé, joelho, cintura, pescoço (m)."""
    s = {n: (a, b) for n, a, b in rest_segs(ctx.cid)}
    return dict(pe=float(min(s["pe_l"][0][2], s["pe_r"][0][2])), joelho=float(s["canela_l"][0][2]),
                cintura=float(s["tronco"][0][2]), pescoco=float(s["tronco"][1][2]))


# ---------------------------------------------------------------- VÉU DE CINZAS
def veu_cinzas():
    cats = [
        mk("veu", [(30, 28, 30), (52, 50, 52), (80, 76, 76), (116, 110, 106)], [0.12, 0.36, 0.70],
           kd=0.78, ka=0.22, crev=0.7, line=(10, 8, 10)),
        mk("fuligem", [(26, 20, 18), (44, 34, 30), (66, 54, 46), (92, 78, 66)], [0.12, 0.36, 0.68],
           crev=0.9, line=(8, 5, 4)),
        mk("ferrugem", [(40, 16, 8), (68, 30, 14), (100, 48, 22), (134, 70, 34)], [0.12, 0.38, 0.70],
           crev=0.8, line=(14, 5, 2)),
        mk("couro", [(18, 12, 10), (32, 22, 18), (52, 38, 30), (76, 58, 46)], [0.14, 0.42, 0.74],
           kd=0.75, ka=0.25, ks=0.2, sp=10, crev=0.8, line=(5, 3, 2)),
        mk("obsidiana", [(10, 8, 12), (22, 18, 26), (40, 34, 46), (70, 62, 78)], [0.16, 0.44, 0.78],
           kd=0.72, ka=0.28, ks=0.5, sp=20, crev=0.6, line=(3, 2, 4), voto=1.2),
        mk("cinza_osso", [(76, 72, 68), (122, 116, 108), (170, 164, 152), (210, 204, 192)], [0.14, 0.42, 0.74],
           kd=0.75, ka=0.25, ks=0.2, sp=12, crev=0.8, line=(30, 26, 22), voto=1.4),
        mk("cobre_negro", [(28, 14, 10), (58, 28, 16), (102, 52, 28), (160, 92, 52)], [0.20, 0.48, 0.80],
           kd=0.75, ka=0.25, ks=0.5, sp=24, crev=0.4, line=(10, 4, 2), voto=1.6),
        mk("carvao", [(8, 6, 6), (18, 12, 10), (30, 20, 16)], [0.3, 0.7], crev=0.0, line=(3, 2, 2), voto=1.2),
        mk("pele_cinza", [(70, 64, 64), (112, 104, 102), (150, 142, 138), (186, 178, 172)], [0.14, 0.42, 0.74],
           kd=0.75, ka=0.25, crev=0.6, line=(22, 18, 18), voto=1.6),
        mk("brasa", [(190, 60, 10), (255, 140, 30), (255, 226, 150)], [0.5, 1.6], glow=True, line=(60, 16, 4),
           voto=4.0),
    ]
    I = {c["nome"]: i for i, c in enumerate(cats)}

    def build(ctx):
        cat = np.full(ctx.A.shape, -1, np.int16)
        # (17/12) visual novo: rosto cinzento, cabelo carvão, sangue seco cor de ferrugem, olhos em brasa
        mp = dict(veu="veu", tunica="fuligem", veste="ferrugem", couro="couro", pedra="obsidiana", osso="cinza_osso",
                  cobre="cobre_negro", pele="pele_cinza", cabelo="carvao", sangue="ferrugem", azul="brasa")
        for a, b in mp.items(): cat[ctx.m(a)] = I[b]
        cat[ctx.A & (cat < 0)] = I["fuligem"]
        P = ctx.P; z = P[..., 2]; Z = _zr(ctx)
        E = np.zeros(ctx.A.shape, F32); dv = np.zeros(ctx.A.shape, F32)
        E[ctx.m("azul")] = 2.0                       # olhos: brasa acesa
        n = fbm(P, 0.09, 11)
        # bordas queimadas: a ponta das tiras do véu e a barra da túnica viram carvão, com linha de brasa na borda
        veu = ctx.m("veu"); tun = ctx.m("tunica")
        lim_v = Z["joelho"] + 0.10 + 0.16 * (n - 0.5)
        lim_t = Z["joelho"] + 0.20 + 0.12 * (n - 0.5)
        for m, lim in ((veu, lim_v), (tun, lim_t)):
            q = m & (z < lim)
            cat[q] = I["carvao"]
            bd = q & (z > lim - 0.022)
            cat[bd] = I["brasa"]; E[bd] = np.where(fbm(P, 0.03, 3) > 0.45, 1.0, 0.3)[bd]
        # furos de queimado espalhados no véu (manchas de carvão com aro de brasa)
        hid, d1, gap, _ = voronoi(P, 0.11, jit=0.8, seed=23)
        furo = veu & (hid < 0.16) & (z > Z["cintura"] - 0.1)
        cat[furo & (d1 < 0.020)] = I["carvao"]
        aro = furo & (d1 >= 0.020) & (d1 < 0.028)
        cat[aro] = I["brasa"]; E[aro] = 0.3
        # fuligem: manchas mais escuras no véu e na túnica (relevo leve), trama de fios no véu
        dv += np.where(veu | tun, (vnoise(P, 0.06, 7) - 0.5) * 0.25, 0)
        dv += np.where(veu & (np.modf(np.abs(P[..., 0] * 0.7 + z) / 0.035)[0] < 0.2), -0.06, 0)
        # punhos: cinza dourada virando brasa (anel de pontos acesos)
        b = ctx.body()
        pun = ctx.ring(("antebraco_l", "antebraco_r"), 0.85, 0.02) & (b["d"] < 0.12) & \
            ((cat == I["fuligem"]) | (cat == I["ferrugem"]) | (cat == I["veu"]) | (cat == I["couro"]))
        sp = pun & (vnoise(P, 0.012, 31) > 0.6)
        cat[sp] = I["brasa"]; E[sp] = 1.0
        # brasas soltas na veste (faíscas presas no tecido)
        fa = ctx.m("veste", "tunica") & (vnoise(P, 0.01, 41) > 0.86) & (cat != I["carvao"])
        cat[fa] = I["brasa"]; E[fa] = np.maximum(E[fa], 0.3)
        # cajado de obsidiana: veios de brasa
        ob = cat == I["obsidiana"]
        _, _, g2, _ = voronoi(P, 0.05, jit=0.9, seed=5)
        vei = ob & (g2 < 0.004)
        cat[vei] = I["brasa"]; E[vei] = 1.0
        return {"cat": cat, "E": E, "dv": dv}
    return {"id": "veu_cinzas", "nome": "VÉU DE CINZAS", "cats": cats, "build": build, "rim": (255, 150, 60)}


def get_skins(cid, which):
    out = []
    for w in which:
        out.append(SF.skin(cid) if w == "futurista" else veu_cinzas())
    for s in out: SL.prep_cats(s["cats"])
    return out


SR.get_skins = get_skins

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--skins", default="futurista,veu_cinzas"); ap.add_argument("--prev", default="")
    ap.add_argument("--tag", default="")
    a = ap.parse_args()
    cfg = ST.config(CID); sk = get_skins(CID, a.skins.split(","))
    if a.prev: SR.preview(CID, sk, a.prev.split(","), cfg, a.tag)
    else:
        for s in sk: SR.build_atlas(CID, s, cfg, SR.PDM)
