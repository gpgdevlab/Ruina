"""[agente E / skins] Skins de TEMA PRÓPRIO, uma por lutador, ligadas à história de cada um (estilhaços do Cristal-Mãe,
queda da cidade flutuante). Padrões desenhados no espaço de repouso (grudam no corpo na animação).

  ysolde   VITRAL DO SANTUÁRIO  - a armadura refeita com os vitrais da capela que caiu: vidro colorido em chumbo,
                                  luz atravessando as runas.
  morrowen BOSQUE DA LUA FRIA    - casca prateada de bétula com lenticelas, fungos que acendem azul ao luar.
  calyx    ELIXIR RUBRO          - o experimento que deu errado: casaco de lona manchado, braço de mercúrio com bolhas,
                                  frascos de elixir vermelho.
  grael    DOBRE DE TROVÃO       - o sino que tocou na noite da queda: ferro de tempestade com veios de raio acesos.
  vespera  ASAS DA AURORA        - o eclipse acabou: quitina azul de céu de madrugada com filetes dourados, asas em
                                  coral, turquesa e sol nascente.
  ogrum    FORJA APAGADA         - basalto frio em colunas sextavadas, a brasa virou um fio de luz azul gelada.
  crysse   DEGELO                - o gelo derrete: cristais viram água escorrendo, o tecido brota em flores.
  quillon  ÉBANO E MADREPÉROLA   - o autômato da corte: laca preta com marchetaria de madrepérola e coração de opala.
  thallow  TESOURO ROUBADO       - veste o que roubou: veludo vinho com moedas costuradas, máscara de ouro e olhos de
                                  esmeralda.
  odrane   LUZ DA FOSSA          - do fundo mais escuro: ferro negro com fileiras de fotóforos magenta.
"""
import numpy as np
from skin_lib import mk, voronoi, fbm, vnoise, F32

NOMES = {"ysolde": "VITRAL DO SANTUÁRIO", "morrowen": "BOSQUE DA LUA FRIA", "calyx": "ELIXIR RUBRO",
         "grael": "DOBRE DE TROVÃO", "vespera": "ASAS DA AURORA", "ogrum": "FORJA APAGADA", "crysse": "DEGELO",
         "quillon": "ÉBANO E MADREPÉROLA", "thallow": "TESOURO ROUBADO", "odrane": "LUZ DA FOSSA", "vessra": "NOITE NAS DUNAS"}
IDS = {"ysolde": "vitral", "morrowen": "lua_fria", "calyx": "elixir_rubro", "grael": "trovao", "vespera": "aurora",
       "ogrum": "forja_apagada", "crysse": "degelo", "quillon": "ebano", "thallow": "tesouro", "odrane": "fossa", "vessra": "noite_dunas"}


def _I(cats): return {c["nome"]: i for i, c in enumerate(cats)}


def _base(ctx, I, mp, resto):
    cat = np.full(ctx.A.shape, -1, np.int16)
    for nome, novo in mp.items(): cat[ctx.m(nome)] = I[novo]
    cat[ctx.A & (cat < 0)] = I[resto]
    return cat


def _glowE(ctx, cat, gi):
    return np.where(cat == gi, ctx.E, 0).astype(F32)


# ============================================================================ YSOLDE
def ysolde():
    vid = lambda n, c: mk(n, c, [0.24, 0.5, 0.78], kd=0.5, ka=0.5, ks=0.45, sp=18, crev=0.0,
                          line=(14, 8, 26), voto=1.0)
    cats = [
        mk("chumbo", [(14, 12, 22), (34, 30, 46)], [0.7], crev=0.0, line=(6, 4, 10), voto=1.4),
        vid("violeta", [(58, 22, 110), (100, 48, 176), (150, 96, 226), (214, 178, 255)]),
        vid("cobalto", [(16, 32, 96), (32, 66, 160), (70, 120, 216), (160, 200, 250)]),
        vid("rubi", [(96, 14, 44), (156, 30, 72), (214, 74, 116), (250, 170, 196)]),
        vid("ambar", [(120, 62, 10), (190, 116, 26), (236, 178, 60), (255, 232, 150)]),
        vid("turquesa", [(10, 74, 82), (22, 124, 130), (60, 184, 180), (170, 240, 230)]),
        mk("dourado", [(70, 40, 18), (128, 84, 34), (190, 140, 60), (236, 200, 120), (255, 244, 200)],
           [0.18, 0.46, 0.78, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=24, crev=0.4, line=(36, 16, 6), voto=1.5),
        mk("veludo", [(12, 8, 26), (24, 16, 46), (40, 28, 72), (64, 48, 104)], [0.1, 0.28, 0.6], crev=1.0,
           line=(6, 3, 12)),
        mk("luz", [(200, 150, 255), (250, 230, 255), (255, 255, 255)], [0.5, 1.6], glow=True, line=(60, 30, 90),
           voto=6.0),
    ]
    I = _I(cats)
    vidros = ["violeta", "violeta", "cobalto", "cobalto", "rubi", "ambar", "violeta", "cobalto", "turquesa"]

    def build(ctx):
        cat = _base(ctx, I, dict(aco="violeta", ouro="dourado", tecido="veludo", runa="luz"), "veludo")
        E = _glowE(ctx, cat, I["luz"]); dv = np.zeros(ctx.A.shape, F32)
        aco = ctx.m("aco")
        hid, d1, gap, _ = voronoi(ctx.P, 0.13, jit=0.85, seed=3)
        k = np.minimum((hid * len(vidros)).astype(int), len(vidros) - 1)
        for i, nm in enumerate(vidros):
            cat[aco & (k == i)] = I[nm]
        dv += np.where(aco, 0.04 + np.clip(0.2 - d1 * 3.0, 0, 0.2), 0)    # vidro aceso por dentro, centro mais
        cat[aco & (gap < 0.011)] = I["chumbo"]
        cat[ctx.crev(ctx.m("ouro"))] = I["chumbo"]
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (255, 214, 150)


# ============================================================================ MORROWEN
def morrowen():
    cats = [
        mk("betula", [(66, 66, 84), (124, 124, 142), (184, 184, 198), (226, 226, 234), (250, 250, 255)],
           [0.12, 0.36, 0.62, 0.88], crev=0.0, line=(22, 22, 34)),
        mk("lenticela", [(26, 24, 34), (50, 48, 62)], [0.6], crev=0.0, line=(10, 10, 16), voto=2.2),
        mk("galho", [(54, 48, 66), (90, 82, 104), (132, 124, 150), (176, 170, 196)], [0.12, 0.42, 0.75],
           crev=0.6, line=(18, 14, 26), cob=3),
        mk("fungo", [(10, 46, 70), (18, 86, 116), (40, 136, 170), (96, 196, 220)], [0.2, 0.48, 0.78],
           crev=0.4, line=(4, 18, 30)),
        mk("cipo", [(60, 66, 80), (100, 108, 122), (146, 154, 166), (196, 202, 212)], [0.14, 0.5, 0.83],
           crev=0.5, line=(20, 22, 30)),
        mk("luar", [(40, 150, 230), (120, 220, 255), (236, 252, 255)], [0.5, 1.6], glow=True, line=(8, 34, 70),
           voto=5.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(casca="betula", galho="galho", musgo="fungo", corda="cipo", seiva="luar"), "betula")
        E = _glowE(ctx, cat, I["luar"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P; cas = ctx.m("casca")
        # lenticelas: tracinhos escuros na horizontal (repouso), quebrados pelo ruído
        ph = np.modf(np.abs(P[..., 2]) / 0.05 + 0.6 * fbm(P, 0.2, 7))[0]
        brk = vnoise(P * np.array([0.35, 0.35, 1.0], F32), 0.03, 9)
        cat[cas & (np.abs(ph - 0.5) < 0.075) & (brk > 0.52)] = I["lenticela"]
        cat[ctx.crev(cas) & (vnoise(P, 0.06, 4) > 0.68)] = I["lenticela"]
        # esporos acesos nas colônias de fungo
        mu = ctx.m("musgo")
        hid, d1, gap, _ = voronoi(P, 0.05, jit=0.9, seed=21)
        sp = mu & (d1 < 0.012) & (hid < 0.6)
        cat[sp] = I["luar"]; E[sp] = np.where(d1[sp] < 0.006, 2.0, 1.0)
        # chapéus de fungo: o musgo fica mais claro em cima (repouso) e escuro na beira
        dv += np.where(mu, np.clip(ctx.N[..., 2] * 0.15, -0.1, 0.15), 0)
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (120, 200, 255)


# ============================================================================ CALYX
def calyx():
    cats = [
        mk("linho", [(76, 64, 54), (138, 122, 100), (196, 180, 150), (234, 224, 198)], [0.12, 0.38, 0.7],
           crev=1.0, line=(30, 22, 16)),
        mk("mancha", [(70, 22, 20), (120, 40, 30), (164, 70, 50), (196, 110, 80)], [0.12, 0.38, 0.7],
           crev=0.6, line=(30, 8, 6)),
        mk("couro", [(34, 10, 14), (64, 20, 26), (98, 36, 40), (136, 60, 60)], [0.12, 0.4, 0.72], crev=0.6,
           line=(14, 2, 4)),
        mk("prata", [(26, 26, 32), (62, 62, 74), (112, 114, 130), (176, 180, 196), (232, 236, 246)],
           [0.2, 0.48, 0.76, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=26, crev=0.4, line=(8, 8, 12), voto=1.4),
        mk("mercurio", [(30, 34, 44), (78, 86, 104), (150, 160, 180), (214, 222, 236), (255, 255, 255)],
           [0.3, 0.55, 0.8, 1.02], kd=0.55, ka=0.2, ks=1.0, sp=14, crev=0.0, line=(10, 12, 18), voto=1.6),
        mk("carvao", [(16, 16, 20), (30, 30, 36), (48, 48, 56), (70, 70, 80)], [0.12, 0.36, 0.66], crev=1.0,
           line=(4, 4, 6)),
        mk("elixir", [(150, 10, 34), (240, 46, 66), (255, 196, 196)], [0.5, 1.6], glow=True, line=(50, 4, 10),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(couro="linho", couro2="couro", latao="prata", vidro="mercurio", tecido="carvao",
                                 ambar="elixir"), "carvao")
        E = _glowE(ctx, cat, I["elixir"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        co = ctx.m("couro")
        st = fbm(P, 0.16, 31)
        cat[co & (st > 0.6)] = I["mancha"]
        dv += np.where(co & (st > 0.56) & (st <= 0.6), -0.12, 0)       # borda da mancha mais escura
        vi = ctx.m("vidro")
        hid, d1, gap, _ = voronoi(P, 0.04, jit=0.9, seed=8)
        bo = vi & (d1 < 0.0085) & (hid < 0.55)
        dv += np.where(bo, 0.55, 0)
        dv += np.where(vi & (d1 >= 0.0085) & (d1 < 0.013) & (hid < 0.55), -0.25, 0)
        # veias de elixir acesas no braço de mercúrio
        vein = vi & (np.abs(fbm(P, 0.09, 12) - 0.5) < 0.022)
        cat[vein] = I["elixir"]; E[vein] = 1.0
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (255, 110, 110)


# ============================================================================ GRAEL
def grael():
    cats = [
        mk("ferro", [(22, 26, 44), (44, 54, 82), (74, 92, 128), (120, 142, 180), (186, 204, 232)],
           [0.16, 0.42, 0.72, 0.98], kd=0.75, ka=0.25, ks=0.5, sp=26, crev=0.6, line=(6, 8, 14), voto=1.2),
        mk("nuvem", [(30, 30, 48), (52, 52, 78), (80, 80, 112), (116, 116, 150)], [0.12, 0.38, 0.7], crev=0.6,
           line=(10, 10, 18)),
        mk("la", [(18, 16, 36), (34, 30, 62), (56, 52, 96), (88, 86, 132)], [0.1, 0.3, 0.62], crev=1.0,
           line=(8, 6, 18)),
        mk("chuva", [(96, 110, 150), (150, 166, 204)], [0.5], crev=0.0, line=(20, 22, 40), voto=2.0),
        mk("aco", [(40, 44, 56), (92, 98, 114), (156, 162, 178), (222, 226, 236)], [0.2, 0.52, 0.84],
           kd=0.7, ka=0.3, ks=0.6, sp=22, crev=0.3, line=(12, 12, 18), voto=1.6, cob=3),
        mk("raio", [(220, 170, 20), (255, 240, 90), (255, 255, 230)], [0.5, 1.6], glow=True, line=(60, 40, 6),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(bronze="ferro", patina="nuvem", ferro="ferro", corrente="aco", la="la", pano="nuvem",
                                 roupa="la", espectro="raio"), "la")
        E = _glowE(ctx, cat, I["raio"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        duro = ctx.m("bronze", "patina", "ferro")
        n1 = fbm(P, 0.2, 41); n2 = fbm(P, 0.09, 43)
        rz = (np.abs(n1 - 0.5) < 0.013) | ((np.abs(n2 - 0.5) < 0.01) & (np.abs(n1 - 0.5) < 0.08))
        cat[duro & rz] = I["raio"]; E[duro & rz] = np.where(np.abs(n1[duro & rz] - 0.5) < 0.008, 2.0, 1.0)
        # a lã ganha nuvens: faixas claras e escuras grandes
        la = ctx.m("la", "pano", "roupa")
        dv += np.where(la, (fbm(P, 0.25, 47) - 0.5) * 0.5, 0)
        # chuva: riscos finos verticais (repouso) que andam com o manto, em pancadas (ruído)
        colr = np.abs(P[..., 0]) + np.abs(P[..., 1])
        ch = la & (np.modf(colr / 0.05)[0] < 0.22) & (vnoise(P, 0.12, 49) > 0.5) \
            & (np.modf(np.abs(P[..., 2]) / 0.11 + colr * 7.0)[0] < 0.55)
        cat[ch] = I["chuva"]
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (255, 236, 120)


# ============================================================================ VESPERA
def vespera():
    cats = [
        mk("perola", [(12, 32, 60), (22, 60, 100), (40, 100, 142), (84, 160, 192), (176, 226, 238)],
           [0.18, 0.44, 0.72, 0.98], kd=0.72, ka=0.28, ks=0.55, sp=24, crev=0.4, line=(4, 12, 26), voto=1.1),
        mk("champanhe", [(90, 64, 34), (160, 124, 70), (220, 186, 120), (252, 236, 186)], [0.2, 0.5, 0.82],
           kd=0.7, ka=0.3, ks=0.55, sp=22, crev=0.3, line=(40, 24, 10), voto=1.4),
        mk("pessego", [(130, 96, 40), (196, 156, 70), (236, 206, 120), (255, 240, 190)], [0.14, 0.45, 0.78],
           crev=0.6, line=(70, 36, 30), voto=1.6, cob=4),
        mk("coral", [(120, 36, 30), (196, 74, 52), (240, 126, 84), (255, 190, 140)], [0.14, 0.42, 0.75],
           crev=0.3, line=(56, 14, 12)),
        mk("turquesa", [(10, 80, 96), (24, 132, 146), (70, 196, 196), (170, 244, 232)], [0.14, 0.42, 0.75],
           crev=0.3, line=(4, 36, 44)),
        mk("sol", [(170, 110, 20), (232, 170, 40), (255, 220, 100), (255, 248, 200)], [0.14, 0.42, 0.75],
           crev=0.3, line=(70, 40, 6)),
        mk("alvorada", [(60, 200, 210), (170, 250, 240), (255, 255, 255)], [0.5, 1.6], glow=True,
           line=(10, 60, 70), voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(quitina="perola", prata="champanhe", penugem="pessego", asa_indigo="coral",
                                 asa_rosa="turquesa", asa_creme="sol", luar="alvorada"), "perola")
        E = _glowE(ctx, cat, I["alvorada"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        asa = ctx.m("asa_indigo", "asa_rosa", "asa_creme")
        # nervuras das asas: arcos concêntricos finos em volta da base das asas (alto das costas)
        c = np.array([0, 0.2, 1.4], F32)
        r = np.sqrt(((P - c) ** 2).sum(-1))
        nerv = asa & (np.abs(np.modf(r / 0.1)[0] - 0.5) < 0.055)
        cat[nerv] = I["champanhe"]
        # degradê de amanhecer: a parte de baixo das asas mais escura
        dv += np.where(asa, np.clip((P[..., 2] - 0.9) * 0.35, -0.25, 0.12), 0)
        # pontos de orvalho acesos nas asas
        hid, d1, gap, _ = voronoi(P, 0.07, jit=0.9, seed=13)
        orv = asa & (d1 < 0.009) & (hid < 0.35)
        cat[orv] = I["alvorada"]; E[orv] = 1.0
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (255, 180, 140)


# ============================================================================ OGRUM
def ogrum():
    cats = [
        mk("basalto", [(30, 36, 48), (56, 66, 82), (90, 104, 122), (130, 146, 164), (180, 194, 210)],
           [0.14, 0.4, 0.68, 0.92], crev=0.3, line=(8, 10, 16)),
        mk("junta", [(8, 10, 16), (20, 24, 34)], [0.6], crev=0.0, line=(4, 4, 8), voto=2.6),
        mk("geada", [(96, 112, 136), (156, 172, 196), (208, 222, 238), (244, 250, 255)], [0.14, 0.45, 0.78],
           crev=0.4, line=(30, 36, 50)),
        mk("couro", [(20, 26, 32), (36, 46, 54), (58, 72, 80), (90, 106, 114)], [0.12, 0.4, 0.72], crev=0.6,
           line=(6, 8, 10)),
        mk("ferro", [(30, 36, 50), (64, 76, 98), (118, 134, 160), (190, 204, 226)], [0.22, 0.54, 0.86],
           kd=0.7, ka=0.3, ks=0.6, sp=24, crev=0.4, line=(10, 12, 18), voto=1.3),
        mk("frio", [(36, 70, 170), (100, 160, 255), (214, 236, 255)], [0.5, 1.6], glow=True, line=(8, 16, 50),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(basalto="basalto", cinza="geada", couro="couro", ferro="ferro", magma="frio"),
                    "basalto")
        E = _glowE(ctx, cat, I["frio"]) * 0.8; dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        ba = ctx.m("basalto")
        # colunas sextavadas: células bem regulares, cada face num tom, juntas escuras e geada nas juntas de cima
        hid, d1, gap, _ = voronoi(P, 0.085, jit=0.3, seed=17, aniso=(1, 1, 1.6))
        dv += np.where(ba, 0.1 + (hid - 0.5) * 0.42, 0)
        jn = ba & (gap < 0.014)
        cat[jn] = I["junta"]
        rime = ba & (gap >= 0.014) & (gap < 0.03) & (ctx.N[..., 2] > 0.2)
        cat[rime] = I["geada"]
        # a antiga rachadura de magma vira um fio frio aceso só nos trechos fortes
        mg = ctx.m("magma")
        cat[mg & (ctx.E < 0.35)] = I["junta"]
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (140, 190, 255)


# ============================================================================ CRYSSE
def crysse():
    cats = [
        mk("folha", [(8, 26, 24), (16, 50, 42), (30, 82, 64), (56, 120, 88)], [0.1, 0.3, 0.62], crev=1.0,
           line=(2, 10, 8)),
        mk("prata", [(32, 36, 44), (76, 84, 98), (140, 150, 166), (204, 212, 224), (250, 252, 255)],
           [0.2, 0.48, 0.76, 1.0], kd=0.75, ka=0.25, ks=0.6, sp=20, crev=0.4, line=(10, 10, 16), voto=1.3),
        mk("agua", [(8, 50, 96), (20, 100, 150), (56, 166, 200), (190, 240, 255)], [0.3, 0.62, 0.92],
           kd=0.6, ka=0.4, ks=0.8, sp=16, crev=0.0, line=(6, 26, 46), voto=1.5),
        mk("derretendo", [(120, 156, 176), (180, 212, 226), (232, 246, 252), (255, 255, 255)], [0.26, 0.55, 0.9],
           kd=0.7, ka=0.3, ks=0.5, sp=18, crev=0.4, line=(40, 62, 80), voto=1.5),
        mk("gota", [(170, 230, 255), (240, 252, 255)], [0.5], crev=0.0, line=(20, 60, 90), voto=3.0),
        mk("broto", [(150, 70, 120), (220, 130, 180), (255, 200, 226)], [0.3, 0.7], crev=0.0, line=(60, 20, 46),
           voto=3.0),
        mk("polen", [(230, 170, 30), (255, 230, 110)], [0.5], crev=0.0, line=(80, 50, 10), voto=4.0),
        mk("sol", [(130, 180, 30), (210, 245, 100), (252, 255, 220)], [0.5, 1.6], glow=True, line=(30, 50, 6),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(tecido="folha", metal="prata", cristal="agua", miolo="agua", geada="sol"),
                    "folha")
        E = _glowE(ctx, cat, I["sol"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        cr = ctx.m("cristal", "miolo")
        # gotas escorrendo: filetes verticais (repouso) que descem de cada cristal
        col = vnoise(np.stack([P[..., 0], P[..., 1], np.zeros_like(P[..., 0])], -1), 0.022, 51)
        fio = np.modf(P[..., 2] / 0.09 + col * 3.0)[0]
        go = cr & (col > 0.55) & (fio < 0.6)
        cat[go] = I["gota"]
        dv += np.where(cr & ~go, -0.05, 0)        # o gelo virou água: mais escuro e transparente que o gelo
        cat[ctx.m("miolo") & (ctx.L > np.percentile(ctx.L[ctx.m("miolo")], 80) if ctx.m("miolo").any() else ctx.A & False)] = I["derretendo"]
        # tecido encharcado embaixo (mais escuro) e brotos de flor
        te = ctx.m("tecido")
        dv += np.where(te, np.clip((P[..., 2] - 0.7) * 0.25, -0.18, 0.05), 0)
        # tecido molhado: filetes verticais escuros onde a água escorre
        col2 = vnoise(np.stack([P[..., 0], P[..., 1], np.zeros_like(P[..., 0])], -1), 0.03, 53)
        dv += np.where(te & (col2 > 0.62), -0.16, 0)
        # flores brotando no tecido (pétalas rosa, miolo de pólen)
        hid, d1, gap, _ = voronoi(P, 0.1, jit=0.9, seed=33)
        br = te & (d1 < 0.026) & (hid < 0.4)
        cat[br] = I["broto"]; dv += np.where(br & (d1 < 0.015), 0.35, 0)
        cat[br & (d1 < 0.009)] = I["polen"]
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (200, 255, 160)


# ============================================================================ QUILLON
def quillon():
    cats = [
        mk("ebano", [(8, 6, 8), (22, 16, 20), (42, 32, 38), (76, 64, 70), (150, 140, 150)],
           [0.2, 0.46, 0.76, 1.0], kd=0.72, ka=0.28, ks=0.75, sp=34, crev=0.3, line=(2, 2, 4), voto=1.2),
        mk("nacar_a", [(120, 110, 140), (180, 172, 206), (226, 222, 246), (255, 255, 255)], [0.2, 0.5, 0.82],
           kd=0.7, ka=0.3, ks=0.4, sp=12, crev=0.0, line=(30, 24, 40), voto=2.0),
        mk("nacar_b", [(96, 136, 130), (156, 200, 190), (214, 244, 232), (255, 255, 250)], [0.2, 0.5, 0.82],
           kd=0.7, ka=0.3, ks=0.4, sp=12, crev=0.0, line=(20, 36, 32), voto=2.0),
        mk("prata", [(30, 32, 40), (74, 78, 92), (140, 146, 162), (206, 212, 226), (250, 252, 255)],
           [0.2, 0.48, 0.76, 1.0], kd=0.75, ka=0.25, ks=0.55, sp=24, crev=0.4, line=(8, 8, 14), voto=1.4),
        mk("grafite", [(14, 16, 20), (30, 32, 40), (52, 56, 68), (84, 90, 106)], [0.2, 0.5, 0.82], kd=0.7,
           ka=0.3, ks=0.5, sp=26, crev=0.4, line=(4, 4, 6)),
        mk("esmeralda", [(6, 48, 34), (12, 90, 62), (30, 140, 96), (110, 210, 160)], [0.2, 0.48, 0.8],
           kd=0.7, ka=0.3, ks=0.6, sp=24, crev=0.2, line=(2, 18, 12), voto=1.3),
        mk("opala", [(80, 170, 200), (180, 240, 255), (250, 255, 255)], [0.5, 1.6], glow=True, line=(10, 40, 60),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(porcelana="ebano", latao="prata", engrenagem="prata", juntas="grafite",
                                 esmalte="esmeralda", rubi="opala"), "grafite")
        E = _glowE(ctx, cat, I["opala"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        po = ctx.m("porcelana"); b = ctx.body()
        # marchetaria 1: arabescos longos (uma curva de nível de ruído suave) só no tronco e nas coxas
        n = vnoise(P, 0.30, 61) * 0.7 + vnoise(P, 0.15, 62) * 0.3
        larg = ctx.seg("tronco", "coxa*", "braco*")
        ar = po & larg & (np.abs(n - 0.5) < 0.022)
        iri = vnoise(P, 0.10, 63) > 0.5          # a madrepérola troca de reflexo (lilás/verde-água) ao longo da curva
        # marchetaria 2: faixas de madrepérola com filete de prata nas pontas de braços e pernas
        fx = np.zeros(ctx.A.shape, bool); fil = np.zeros(ctx.A.shape, bool)
        for nm in (("braco_l", "braco_r"), ("antebraco_l", "antebraco_r"), ("coxa_l", "coxa_r"),
                   ("canela_l", "canela_r")):
            for t0 in (0.18, 0.82):
                fx |= ctx.ring(nm, t0, 0.009); fil |= ctx.ring(nm, t0, 0.016)
        # losango de madrepérola no peito em volta do coração de opala
        tr = ctx.seg("tronco"); L = b["len"][np.maximum(b["seg"], 0)]
        frente = b["rad"][..., 1] < -0.55
        lz = np.abs(b["t"] - 0.68) * L; lx = np.abs(P[..., 0])
        los = tr & frente & (lz + lx < 0.075); bor = tr & frente & (lz + lx < 0.088) & ~los
        nac = (ar | (fx & po) | (los & po))
        cat[nac & iri] = I["nacar_a"]; cat[nac & ~iri] = I["nacar_b"]
        cat[(fil & ~fx & po) | (bor & po)] = I["prata"]
        dv += np.where(nac, 0.1, 0)
        cat[ctx.m("engrenagem")] = I["prata"]; dv += np.where(ctx.m("engrenagem"), -0.2, 0)
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (180, 240, 255)


# ============================================================================ THALLOW
def thallow():
    cats = [
        mk("vinho", [(26, 6, 16), (50, 12, 30), (80, 24, 50), (118, 44, 76)], [0.1, 0.3, 0.62], crev=1.0,
           line=(10, 2, 6)),
        mk("fumaca", [(90, 50, 20), (150, 96, 34), (206, 150, 60), (240, 200, 110)], [0.15, 0.45, 0.78],
           crev=0.0, line=(40, 18, 6)),
        mk("mogno", [(30, 14, 10), (54, 26, 18), (84, 44, 30), (120, 70, 48)], [0.12, 0.4, 0.72], crev=0.6,
           line=(12, 4, 2)),
        mk("breu", [(10, 6, 12), (22, 14, 26), (38, 26, 44), (62, 46, 70)], [0.12, 0.4, 0.72], crev=0.6,
           line=(4, 2, 6)),
        mk("ouro", [(80, 44, 10), (146, 96, 24), (210, 158, 50), (246, 210, 110), (255, 246, 200)],
           [0.16, 0.44, 0.74, 0.98], kd=0.72, ka=0.28, ks=0.55, sp=22, crev=0.6, line=(40, 18, 4), voto=1.5),
        mk("moeda", [(110, 66, 14), (200, 146, 40), (252, 220, 110), (255, 255, 220)], [0.25, 0.55, 0.85],
           kd=0.7, ka=0.3, ks=0.7, sp=16, crev=0.0, line=(46, 22, 4), voto=2.4),
        mk("esmeralda", [(20, 150, 70), (90, 245, 140), (220, 255, 226)], [0.5, 1.6], glow=True, line=(4, 40, 16),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(sombra="vinho", fumaca="fumaca", couro="breu", tira="mogno", prata="ouro",
                                 osso="ouro", brasa="esmeralda"), "mogno")
        E = _glowE(ctx, cat, I["esmeralda"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        manto = ctx.m("sombra")
        # moedas costuradas em fileiras no manto (mais densas na barra)
        hid, d1, gap, _ = voronoi(P, 0.075, jit=0.3, seed=71)
        barra = P[..., 2] < 1.0
        mo = manto & (d1 < 0.024) & ((hid < 0.7) & barra | (hid < 0.15))
        cat[mo] = I["moeda"]
        dv += np.where(mo & (d1 < 0.01), 0.35, 0) + np.where(mo & (d1 > 0.018), -0.3, 0)   # brilho e aro
        # máscara de ouro: entalhes viram linhas escuras; tiras com fivelas de ouro
        cat[ctx.crev(ctx.m("osso"))] = I["mogno"]
        ti = ctx.m("tira")
        cat[ti & (np.modf(np.abs(P[..., 2]) / 0.12)[0] < 0.16)] = I["ouro"]
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (255, 210, 110)


# ============================================================================ ODRANE
def odrane():
    cats = [
        mk("abismo", [(6, 4, 12), (16, 12, 28), (30, 24, 50), (54, 46, 84), (96, 86, 136)],
           [0.18, 0.46, 0.76, 1.0], kd=0.75, ka=0.25, ks=0.5, sp=28, crev=0.6, line=(2, 2, 6), voto=1.2),
        mk("negro", [(10, 8, 14), (22, 18, 28), (38, 32, 46), (60, 52, 70)], [0.12, 0.4, 0.72], crev=0.6,
           line=(4, 2, 6)),
        mk("osso", [(84, 74, 96), (140, 128, 154), (196, 186, 210), (236, 230, 246)], [0.16, 0.48, 0.8],
           crev=0.5, line=(30, 24, 40)),
        mk("coral", [(80, 10, 60), (140, 24, 100), (200, 60, 150), (244, 130, 200)], [0.16, 0.45, 0.78],
           crev=0.3, line=(34, 2, 26)),
        mk("filamento", [(20, 10, 36), (42, 22, 68), (70, 42, 104), (106, 72, 146)], [0.14, 0.45, 0.78],
           crev=0.5, line=(8, 2, 16)),
        mk("vidro", [(20, 4, 30), (60, 10, 70), (120, 30, 130), (230, 160, 240)], [0.3, 0.62, 0.95],
           kd=0.6, ka=0.4, ks=0.9, sp=40, crev=0.0, line=(8, 2, 12), voto=1.3),
        mk("foto", [(190, 30, 140), (255, 100, 200), (255, 220, 246)], [0.5, 1.6], glow=True, line=(50, 4, 40),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(ferro="abismo", couro="negro", cracas="osso", coral="coral", alga="filamento",
                                 vidro="vidro", abissal="foto"), "abismo")
        E = _glowE(ctx, cat, I["foto"]); dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P; b = ctx.body()
        fe = ctx.m("ferro", "couro")
        # fotóforos: fileiras de pontos ao longo das laterais de membros e tronco (como peixes do fundo)
        L = b["len"][np.maximum(b["seg"], 0)]
        s = b["t"] * L
        # uma fileira só em cada membro: a linha do lado de fora, um pouco para a frente (repouso)
        lado = np.where(P[..., 0] >= 0, 1.0, -1.0)
        dirr = b["rad"][..., 0] * lado * 0.8 - b["rad"][..., 1] * 0.6
        lat = dirr > 0.93
        dot = fe & lat & (np.abs(np.modf(s / 0.075)[0] - 0.5) < 0.1) & (b["d"] < 0.25)
        dot &= ctx.seg("braco_*", "antebraco_*", "coxa_*", "canela_*")
        cat[dot] = I["foto"]; E[dot] = 1.0
        hid, d1, gap, _ = voronoi(P, 0.09, jit=0.9, seed=81)
        sp = fe & (d1 < 0.009) & (hid < 0.25)
        cat[sp] = I["foto"]; E[sp] = 2.0
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (255, 110, 210)


# ============================================================================ VESSRA (rodada dunas 2)
def vessra():
    """NOITE NAS DUNAS: a andarilha atravessa o deserto de noite — tecidos índigo-noite, couro quase negro, o cobre
    esfriou em prata, lentes azul-lua; o lenço leva pontos de prata bordados como estrelas."""
    cats = [
        mk("indigo", [(16, 16, 42), (32, 36, 78), (52, 60, 116), (82, 96, 158), (126, 142, 204)],
           [0.12, 0.36, 0.62, 0.88], crev=0.8, line=(4, 4, 14)),
        mk("noite", [(12, 12, 32), (26, 28, 60), (44, 50, 94), (70, 82, 136)], [0.12, 0.38, 0.7], crev=0.8,
           line=(3, 3, 10)),
        mk("veu", [(8, 8, 18), (16, 16, 32), (28, 30, 50), (44, 48, 72)], [0.16, 0.45, 0.78], crev=0.9,
           line=(2, 2, 6)),
        mk("couro", [(14, 10, 14), (28, 20, 26), (46, 34, 42), (70, 54, 64), (100, 82, 94)],
           [0.14, 0.40, 0.68, 0.92], ks=0.12, sp=10, crev=0.6, line=(4, 2, 4), voto=1.3),
        mk("prata", [(40, 46, 66), (90, 100, 128), (156, 168, 196), (214, 224, 244), (250, 252, 255)],
           [0.16, 0.44, 0.74, 0.97], kd=0.72, ka=0.28, ks=0.7, sp=26, crev=0.4, line=(10, 12, 24), voto=2.0),
        mk("osso", [(70, 76, 100), (120, 130, 158), (176, 186, 212), (226, 232, 248)], [0.16, 0.44, 0.76],
           kd=0.62, ka=0.40, ks=0.15, sp=12, crev=1.0, line=(20, 22, 36), voto=1.6),
        mk("estrela", [(150, 170, 220), (230, 238, 255)], [0.5], kd=0.5, ka=0.5, crev=0.0, line=(40, 46, 80),
           voto=3.0),
        mk("pele_lua", [(22, 16, 22), (44, 34, 44), (72, 58, 72), (104, 90, 110)], [0.16, 0.45, 0.78],   # (18/12)
           ks=0.15, sp=10, crev=0.6, line=(8, 5, 8), voto=1.6),
        mk("lua", [(60, 120, 220), (130, 200, 255), (230, 246, 255)], [0.5, 1.6], glow=True, line=(10, 24, 60),
           voto=6.0),
    ]
    I = _I(cats)

    def build(ctx):
        cat = _base(ctx, I, dict(tecido="indigo", lenco="noite", veu="veu", couro="noite", cobre="prata",   # (18/12) placas do traje novo em índigo escuro
                                 osso="osso", ambar="lua", pele="pele_lua", cabelo="veu"), "indigo")
        E = _glowE(ctx, cat, I["lua"]); E[cat == I["lua"]] = np.maximum(E[cat == I["lua"]], 0.6)
        dv = np.zeros(ctx.A.shape, F32)
        P = ctx.P
        # estrelas de prata bordadas no lenço e no capuz (pontos esparsos que grudam no pano)
        hid, d1, gap, _ = voronoi(P, 0.06, jit=0.9, seed=93)
        st = ctx.m("lenco") & (d1 < 0.014) & (hid < 0.5)
        cat[st] = I["estrela"]
        # constelação mais rala na túnica
        st2 = ctx.m("tecido") & (d1 < 0.010) & (hid < 0.18)
        cat[st2] = I["estrela"]
        # tiras de couro: rebites de prata em fileira
        co = ctx.m("couro")
        cat[co & (np.modf(np.abs(P[..., 2]) / 0.10)[0] < 0.10) & (np.modf(np.abs(P[..., 0] + P[..., 1]) / 0.05)[0] < 0.4)] = I["prata"]
        # areia fria: leve ruído de poeira prateada no índigo
        dv += np.where(cat == I["indigo"], (fbm(P, 0.05, seed=5) - 0.5) * 0.18, 0)
        cat[ctx.crev(ctx.m("osso"))] = I["couro"]
        return {"cat": cat, "E": E, "dv": dv}
    return cats, build, (150, 200, 255)


FN = dict(ysolde=ysolde, morrowen=morrowen, calyx=calyx, grael=grael, vespera=vespera, ogrum=ogrum, crysse=crysse,
          quillon=quillon, thallow=thallow, odrane=odrane, vessra=vessra)


def skin(cid):
    cats, build, rim = FN[cid]()
    return {"id": IDS[cid], "nome": NOMES[cid], "cats": cats, "build": build, "rim": rim}
