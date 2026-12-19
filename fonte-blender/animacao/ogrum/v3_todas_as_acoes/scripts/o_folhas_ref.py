"""ref_x_novo_<grupo>.png (1x e 2x) e antes_depois_tela.png.  uso: python3 o_folhas_ref.py <pasta_17_12> <pasta_nova> <saida>"""
import json, sys, os
from PIL import Image, ImageDraw
A, N, OUT = sys.argv[1:4]
REF = Image.open('/root/ref_sf2/791128e2.png').convert('RGBA')
CROP = {'socos': (283, 28, 1000, 127), 'chutes': (283, 155, 1093, 257), 'agachados': (390, 285, 1105, 478),
        'pulo_ar': (0, 505, 445, 742), 'dano_queda': (728, 645, 1424, 768)}
GR = {'socos': ['jab', 'cross'], 'chutes': ['kick_front', 'kick_round'], 'agachados': ['crouch_punch', 'crouch_kick'],
      'pulo_ar': ['jump', 'jump_punch', 'jump_kick'], 'dano_queda': ['hit_high', 'hit_low', 'knockdown', 'getup']}
BG = (30, 30, 44, 255)
def load(base):
    d = json.load(open(f'{base}/ogrum.json')); pg = {}
    def fr(an, i):
        q = d['animacoes'][an]['quadros'][i]; p = q['pagina']
        if p not in pg: pg[p] = Image.open(f'{base}/ogrum_{p}.png').convert('RGBA')
        x, y, w, h = q['rect']; return pg[p].crop((x, y, x + w, y + h)), q['origem']
    return d, fr
def faixa(base, acts, label):
    d, fr = load(base); items = []
    for an in acts:
        for i in range(len(d['animacoes'][an]['quadros'])): items.append((an, i) + fr(an, i))
    top = max(o[1] for *_, im, o in items); bot = max(im.height - o[1] for *_, im, o in items)
    W = sum(im.width + 2 for *_, im, o in items) + 40; H = top + bot + 12
    c = Image.new('RGBA', (W, H), BG); dr = ImageDraw.Draw(c); x = 40; last = None
    dr.text((1, 2), label, fill=(255, 255, 0, 255))
    for an, i, im, o in items:
        if an != last: dr.line([(x - 1, 0), (x - 1, H)], fill=(90, 90, 120, 255)); dr.text((x + 1, 1), an, fill=(160, 200, 255, 255)); last = an
        c.alpha_composite(im, (x, 10 + top - o[1])); x += im.width + 2
    return c
for g, acts in GR.items():
    r = REF.crop(CROP[g]); a = faixa(A, acts, '17/12'); n = faixa(N, acts, 'novo')
    s = n.height / r.height * 0.9; r = r.resize((max(1, int(r.width * s)), int(r.height * s)), Image.NEAREST)
    W = max(r.width, a.width, n.width); H = r.height + a.height + n.height + 8
    c = Image.new('RGBA', (W, H), BG); c.alpha_composite(r, (0, 0)); c.alpha_composite(a, (0, r.height + 4)); c.alpha_composite(n, (0, r.height + a.height + 8))
    ImageDraw.Draw(c).text((W - 160, 2), 'ref. SF2 (só comparação)', fill=(255, 255, 255, 255))
    c.save(f'{OUT}/ref_x_novo_{g}.png'); c.resize((W * 2, H * 2), Image.NEAREST).save(f'{OUT}/ref_x_novo_{g}_2x.png')
    print(g, c.size)
# tela 480x270: quadro ativo (membro mais esticado) dos 5 golpes
GOL = [('jab', 'hand_l'), ('cross', 'hand_r'), ('kick_front', None), ('kick_round', None), ('crouch_kick', None)]
def ativo(d, an, osso):
    qs = d['animacoes'][an]['quadros']
    def reach(q):
        o = q['ossos']
        if osso: return o[osso][0]
        return max(o['foot_l'][0], o['foot_r'][0])
    return max(range(len(qs)), key=lambda i: reach(qs[i]))
def tela(base, label):
    d, fr = load(base); c = Image.new('RGBA', (480, 270), (52, 44, 60, 255)); dr = ImageDraw.Draw(c)
    dr.rectangle([0, 230, 480, 270], fill=(36, 30, 40, 255)); dr.text((4, 4), label, fill=(255, 255, 0, 255))
    x = 2
    for k, (an, osso) in enumerate(GOL):
        i = ativo(d, an, osso); im, o = fr(an, i)
        c.alpha_composite(im, (x, 230 - o[1])); dr.text((x + 2, 236 + 10 * (k % 2)), f'{an} q{i}', fill=(220, 220, 220, 255))
        x += im.width - 4
    return c
c = Image.new('RGBA', (480, 544), BG); c.alpha_composite(tela(A, '17/12'), (0, 0)); c.alpha_composite(tela(N, 'novo'), (0, 274))
c.save(f'{OUT}/antes_depois_tela.png'); c.resize((960, 1088), Image.NEAREST).save(f'{OUT}/antes_depois_tela_2x.png'); print('tela ok')
