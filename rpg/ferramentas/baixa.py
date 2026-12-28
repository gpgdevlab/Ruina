"""Baixa os dados de origem (tudo CC0) para ferramentas/fontes/. Só é preciso para regerar os modelos.

    pip install bpy numpy pillow ; npm install --prefix ferramentas/fontes meshoptimizer
    python ferramentas/baixa.py && python ferramentas/heroi.py roupa   (depois: cabeca, junta) ; idolo.py ; templo.py ; sons.py
    cp ferramentas/alivia.mjs ferramentas/fontes/ && node ferramentas/fontes/alivia.mjs assets   (sempre por último: enxuga os .glb; é lá que está o meshoptimizer)
"""
import concurrent.futures as c, io, json, os, re, shutil, subprocess, tarfile, urllib.request

AQUI = os.path.dirname(os.path.abspath(__file__)); F = os.environ.get("FONTES", f"{AQUI}/fontes"); PH = os.environ.get("POLYHAVEN", f"{F}/ph")
M2M = "https://raw.githubusercontent.com/Mesh2Motion/mesh2motion-app/342da14956893dab0d2a4687588c2ce09f423e01/static/assets/human/animations"
TEXTURAS = "blue_metal_plate brown_leather rough_linen denim_fabric wool_boucle metal_plate_02 rust_coarse_01 metal_grate_rusty rusty_painted_metal rusty_metal_grid corrugated_iron_02 volcanic_herringbone_01".split()


def pega(u): return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "curl/8"}), timeout=120).read()


def salva(u, p):
    if not os.path.exists(p): os.makedirs(os.path.dirname(p), exist_ok=True); b = pega(u); open(p, "wb").write(b)


def modelo(n):
    f = json.loads(pega(f"https://api.polyhaven.com/files/{n}"))["gltf"]["1k"]["gltf"]; salva(f["url"], f"{PH}/modelos/{n}/{n}.gltf")
    for k, v in f["include"].items(): assert ".." not in k; salva(v["url"], f"{PH}/modelos/{n}/{k}")


def textura(n):
    f = json.loads(pega(f"https://api.polyhaven.com/files/{n}"))
    for k, s in (("Diffuse", "cor"), ("nor_gl", "nor"), ("arm", "arm")):
        if k in f: salva(f[k]["1k"]["jpg"]["url"], f"{PH}/texturas/{n}_{s}.jpg")


def corpo():
    if os.path.exists(f"{F}/mp"): return
    with tarfile.open(fileobj=io.BytesIO(pega("https://codeload.github.com/makehumancommunity/mpfb2/tar.gz/refs/heads/master"))) as t: t.extractall(f"{F}/_mp", filter="data")
    shutil.move(f"{F}/_mp/{os.listdir(f'{F}/_mp')[0]}", f"{F}/mp"); os.rmdir(f"{F}/_mp")


if __name__ == "__main__":
    # os nomes saem dos próprios programas: quem usar um modelo ou movimento novo não precisa mexer aqui
    modelos = sorted(set(re.findall(r'modelo\("(\w+)"', open(f"{AQUI}/templo.py").read()))); movs = {"rest-pose"} | {m for a in ("movimentos", "idolo") for m in re.findall(r'\("([a-z-]+)", \d', open(f"{AQUI}/{a}.py").read())}
    with c.ThreadPoolExecutor(8) as p:
        for j in [p.submit(corpo)] + [p.submit(modelo, m) for m in modelos] + [p.submit(textura, t) for t in TEXTURAS] + [p.submit(salva, f"{M2M}/{m}.glb", f"{F}/mov/{m}.glb") for m in movs]: j.result()
    print(len(modelos), "modelos,", len(TEXTURAS), "texturas,", len(movs), "movimentos"); shutil.copy(f"{AQUI}/descompacta.mjs", f"{F}/descompacta.mjs"); subprocess.run(["node", f"{F}/descompacta.mjs", f"{F}/mov", f"{F}/mov_ok"], check=True)
