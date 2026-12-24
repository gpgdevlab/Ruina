"""Retratos (24, 32, 64 e 96) direto do modelo novo, com o mesmo desenho dos sprites.
uso: python retrato.py <id>[:<skin com modelo próprio>] <modelo pronto.blend> <pasta de trabalho> <pasta de saida> [ação:quadro] [ângulo] [zoom] [onde fica o rosto na largura, 0 a 1] [folga em cima, em % do quadro; negativa corta chifre ou crista; "a/b" = outra para 24 e 32 px]"""
import sys, os, json, subprocess
A = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(A, "..", "..", "pipeline")
if sys.argv[1] == "--um":      # um tamanho por processo: o render muda a escala da tela inteira
    _, _, cid, blend, out, ppm, pose, yaw = sys.argv; sys.path[:0] = [P, os.path.join(P, "..", "modelagem")]; cid, _, sk = cid.partition(":")
    if sk: import importlib; m = importlib.import_module("pxchar_" + cid); m.CATS[:] = m.visual(sk)      # as cores da skin
    import sprite_common as S; S.CAM_YAW, S.CAM_PITCH = float(yaw), 3.0
    import pixelB_style as ST; ST.ZLINE = .030 if int(ppm) > 80 else .055      # mais perto da câmera: linha interna em dobra menor
    sys.argv = ["x", "--", "--id", cid, "--blend", blend, "--out", out, "--actions", pose.split(":")[0], "--only", pose, "--nopack", "1", "--threads", "1"]
    import pixel_render as R; R.PXM = int(ppm); R.main(); sys.exit()
from PIL import Image
PY_ = json.loads(os.environ.get("KIT_PY", "null")) or [sys.executable]      # KIT_PY: comando que roda um script dentro do Blender (Windows)
cid, blend, tmp, sai = sys.argv[1:5]; pose, yaw, zoom, fx, topo = (sys.argv[5:] + ["_retrato:0", "50", "1", ".53", "4"][len(sys.argv) - 5:])[:5]; zoom, fx, tp = float(zoom), float(fx), [float(x) for x in (topo + "/" + topo).split("/")[:2]]; folga = lambda n: (lambda v: v if v < 0 else max(1, v))(round(n * tp[n <= 32] / 100)); an, k = pose.split(":")
T = [(n, int(round(p * zoom)), fx if n > 32 else fx - .03, folga(n)) for n, p in ((96, 150), (64, 100), (32, 66), (24, 50))]; PR = [subprocess.Popen([*PY_, __file__, "--um", cid, blend, f"{tmp}/r{n}", str(p), pose, yaw], stdout=subprocess.DEVNULL) for n, p, *_ in T]
for p in PR: assert p.wait() == 0
os.makedirs(sai, exist_ok=True)
for n, ppm, fx, dy in T:
    im = Image.open(f"{tmp}/r{n}/frames/{an}_{int(k):02d}.png").convert("RGBA"); q = [q for q in json.load(open(f"{tmp}/r{n}/meta/{an}.json"))["quadros"] if q["i"] == int(k)][0]
    x0 = int(q["origem"][0] + q["ossos"]["head"][0] * ppm - n * fx); y0 = im.getbbox()[1] - dy; o = Image.new("RGBA", (n, n)); o.paste(im.crop((x0, y0, x0 + n, y0 + n)), (0, 0)); o.save(f"{sai}/{cid.replace(':', '_')}_{n}.png")
print("RETRATOS OK")
