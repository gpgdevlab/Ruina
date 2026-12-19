"""tiras comparativas: cmp.py <saida.png> <escala> <acao,...> <dir_json1> [dir_json2 ...] (cada dir tem calyx.json + calyx_N.png)"""
import json, sys, os
from PIL import Image, ImageDraw
def frames(d, acao):
    j = json.load(open(os.path.join(d, 'calyx.json'))); q = j['animacoes'].get(acao, {}).get('quadros', [])
    pags = {}; out = []
    for r in q:
        p = r['pagina']
        if p not in pags: pags[p] = Image.open(os.path.join(d, 'calyx_%d.png' % p)).convert('RGBA')
        x, y, w, h = r['rect']; out.append((pags[p].crop((x, y, x + w, y + h)), r['origem']))
    return out
def strip(fr, cw, top, bot):
    im = Image.new('RGBA', (cw * max(1, len(fr)), top + bot), (30, 30, 44, 255))
    for k, (f, o) in enumerate(fr):
        im.alpha_composite(f, (k * cw + cw // 2 - o[0], top - o[1]))
    d = ImageDraw.Draw(im)
    for k in range(len(fr)): d.line([(k * cw, top), (k * cw + cw - 1, top)], fill=(70, 70, 90, 255))
    return im
if __name__ == '__main__':
    out, esc, acts, dirs = sys.argv[1], int(sys.argv[2]), sys.argv[3].split(','), sys.argv[4:]
    rows = []
    for a in acts:
        F = [frames(d, a) for d in dirs]
        allf = [x for f in F for x in f]
        if not allf: continue
        cw = max(max(f.width - o[0], o[0]) for f, o in allf) * 2 + 4
        top = max(o[1] for f, o in allf) + 3; bot = max(f.height - o[1] for f, o in allf) + 3
        for f in F: rows.append(strip(f, cw, top, bot))
        rows.append(Image.new('RGBA', (10, 6), (0, 0, 0, 255)))
    W = max(r.width for r in rows); H = sum(r.height for r in rows)
    im = Image.new('RGBA', (W, H), (0, 0, 0, 255)); y = 0
    for r in rows: im.alpha_composite(r, (0, y)); y += r.height
    im = im.resize((im.width * esc, im.height * esc), Image.NEAREST); im.save(out); print(out, im.size)
