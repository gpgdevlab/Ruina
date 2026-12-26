"""Desenha os cartazes: <id>_sol.png e <id>_noite.png (VS, contraluz) e <id>_fim.png (tela de fim, poente); com skin, <id>_<skin>_sol.png etc.
uso: python desenha.py <pasta das guias> <pasta de saída> <id>[:<skin>|:todas] ...      (<id> = roupa normal; :todas = só as skins)"""
import sys, os, importlib, estilo as E, lutadores as L
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path += [os.path.join(AQUI, "..", "modelagem"), os.path.join(AQUI, "..", "animacao", "hexagor")]
from PIL import Image
def rampas(i, skin=None):
    """{material: rampa} da roupa, a mesma que pinta o sprite"""
    m = importlib.import_module("pxchar_" + i); base = {c["nome"]: [tuple(p) for p in c["pal"]] for c in m.CATS}
    if not skin: return base
    if i == "hexagor" and skin in FORMAS: import cores_formas; return {**base, **cores_formas.rampas(skin)}
    if i == "hexagor": f = importlib.import_module("furtivo"); return {**base, **{n: f._r(h) for n, h in f.CORES.items()}}      # a dele é pintada por fora do VISUAIS
    return {c["nome"]: [tuple(p) for p in c["pal"]] for c in m.visual(skin)}
FORMAS = ("fossil", "enxame", "mare", "hidra")
PROPRIA = {"hexagor": FORMAS, "kobar": ("futurista", "pescador", "manto", "gelo"), "ilvar": ("verao", "amanha"), "crysse": ("degelo", "antes"), "zahrak": ("cheia", "seco"), "aster": ("papel", "ceu"), "tilde": ("neon", "jovem"), "cambara": ("noite", "chapa")}      # skins com modelo próprio: cada uma tem a sua guia, <id>_<skin>.npz
def guia_de(i, skin):
    velho = getattr(importlib.import_module("pxchar_" + i), "OUTRO_MODELO", ()) if i != "hexagor" else ()      # Nyra e Sael: o visual anterior e as cores dele usam uma guia só
    return f"{i}_{velho[0]}" if skin in velho else f"{i}_{skin}" if skin in PROPRIA.get(i, ()) else i
def skins(i): return ["furtivo", *FORMAS] if i == "hexagor" else list(importlib.import_module("pxchar_" + i).VISUAIS)
def desenha(i, skin, G, O):
    g = E.Guia(f"{G}/{guia_de(i, skin)}.npz", L.BARBA_RALA.get(i)); E.RET, E.QUEM, E.BANHO = L.RETOQUE, i, L.BANHO.get((i, skin), ()); corte, alma = L.CORTE.get(i, (116, 150, .07)), L.ALMA.get(i, ("iris",)); base = rampas(i)
    if skin: luzes = [c["nome"] for c in importlib.import_module("pxchar_" + i).CATS if c.get("glow")]; g.roupa(rampas(i, skin), base, {**L.COR_ANTIGA.get(i, {}), **L.COR.get(i, {})}, luzes)
    else: g.paleta(base, L.COR.get(i, {}))
    for nome, f, noite, fim in (("sol", E.contraluz, False, False), ("noite", E.contraluz, True, False), ("fim", E.poente, False, True)):
        E.FIM = fim; Image.fromarray(f(g, corte, alma + L.ALMA_SKIN.get((i, skin), ()) if fim else alma, noite)).save(f"{O}/{i}_{skin + '_' if skin else ''}{nome}.png")
if __name__ == "__main__":
    for a in sys.argv[3:]:
        i, _, s = a.partition(":")
        for k in (skins(i) if s == "todas" else [s or None]): desenha(i, k, *sys.argv[1:3])
