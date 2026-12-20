"""recorta do cotovelo para a frente o braço gigante e grava as duas orientações em jogo_limiar/assets/limiar/pixel/"""
import sys, json, os; sys.path.insert(0, r"C:\home\claude\pylib")
from PIL import Image
N = r"C:\home\claude\v4\novos"; D = N + r"\atlas\limiar_punho"
q = [x for x in json.load(open(D + r"\meta\special.json"))["quadros"] if x["i"] == 7][0]
im = Image.open(D + r"\frames\special_07.png").convert("RGBA")
PXM = int(sys.argv[1]) if len(sys.argv) > 1 else 340
# os ossos do meta usam R.PXM; origem em px do quadro
p = lambda o: (q["origem"][0] + q["ossos"][o][0] * PXM, q["origem"][1] - q["ossos"][o][1] * PXM)
e, m = p("lowerarm_l"), p("hand_l"); print("cotovelo", e, "punho", m, im.size)
x0 = int(e[0] + (m[0] - e[0]) * 0.12); cy = (e[1] + m[1]) / 2
c = im.crop((x0, int(cy - 46), im.width, int(cy + 46)))
# só o pedaço ligado ao braço (tira coxa, peito etc. que entrem na faixa)
px = c.load(); W, H = c.size; vis = set(); pil = [(W // 2, y) for y in range(H) if px[W // 2, y][3] > 0]
while pil:
    a = pil.pop()
    if a in vis: continue
    vis.add(a)
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        b = (a[0] + dx, a[1] + dy)
        if 0 <= b[0] < W and 0 <= b[1] < H and b not in vis and px[b][3] > 0: pil.append(b)
for y in range(H):
    for x in range(W):
        if (x, y) not in vis: px[x, y] = (0, 0, 0, 0)
c = c.crop(c.getbbox()); out = N + r"\jogo_limiar\assets\limiar\pixel"; os.makedirs(out, exist_ok=True)
c.save(out + r"\punho.png"); c.transpose(Image.ROTATE_270).save(out + r"\punho_baixo.png"); print("PUNHO", c.size)
