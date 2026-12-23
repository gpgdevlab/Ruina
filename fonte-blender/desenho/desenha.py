"""Desenha os cartazes: <id>_sol.png e <id>_noite.png (VS, contraluz) e <id>_fim.png (tela de fim, poente).
uso: python desenha.py <pasta das guias> <pasta de saída> <id> ..."""
import sys, os, importlib, estilo as E, lutadores as L
sys.path.append(os.environ.get("PALETAS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "modelagem"))
from PIL import Image
G, O = sys.argv[1:3]
for i in sys.argv[3:]:
    g = E.Guia(f"{G}/{i}.npz", L.BARBA_RALA.get(i)); E.RET, E.QUEM = L.RETOQUE, i; corte, alma = L.CORTE.get(i, (116, 150, .07)), L.ALMA.get(i, ("iris",))
    g.paleta({c["nome"]: c["pal"] for c in importlib.import_module("pxchar_" + i).CATS}, L.COR.get(i, {}))
    for nome, f, noite, fim in (("sol", E.contraluz, False, False), ("noite", E.contraluz, True, False), ("fim", E.poente, False, True)):
        E.FIM = fim; Image.fromarray(f(g, corte, alma, noite)).save(f"{O}/{i}_{nome}.png")
