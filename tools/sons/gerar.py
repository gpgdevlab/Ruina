#!/usr/bin/env python3
"""Gera os sons do Ruina em assets/som. Uso: python3 tools/sons/gerar.py [filtro ...]   ex.: gerar.py "lutadores/thor/*" "palcos/*"
Sem filtro, gera tudo. Precisa de numpy, scipy, soundfile, mido e do fluidsynth (veja tools/sons/LEIA-ME.md)."""
import fnmatch, importlib, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from multiprocessing import Pool
import base
MODULOS = ["lutadores", "vozes", "especiais", "gerais", "telas", "palcos", "musicas"]
for _m in MODULOS:
    if os.path.exists(f"{os.path.dirname(os.path.abspath(__file__))}/{_m}.py"): importlib.import_module(_m)

def faz(nome):
    f, alvo, op = base.CATALOGO[nome]
    try: d, v, p = base.grava(nome, f(base.rng(nome)), alvo, **op); return "%-44s %5.2fs %6.1f dB pico %.2f" % (nome, d, v, p)
    except Exception as e:
        import traceback; return f"ERRO {nome}: {type(e).__name__} {e} | " + traceback.format_exc().strip().split("\n")[-3].strip()[:160]

if __name__ == "__main__":
    ped = [a for a in sys.argv[1:] if not a.startswith("-")]; t = time.time()
    L = [n for n in base.CATALOGO if not ped or any(fnmatch.fnmatch(n, p) for p in ped)]
    with Pool(int(os.environ.get("RUINA_PROCESSOS", os.cpu_count() or 2))) as p:
        for s in p.imap_unordered(faz, L, chunksize=1):
            if "-q" not in sys.argv or s.startswith("ERRO"): print(s, flush=True)
    print("%d sons em %.1fs" % (len(L), time.time() - t))
