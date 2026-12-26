"""A marca do Rei nos chefes secundários: o cristal nasce num ombro e o corpo em volta vira pedra escura.
uso: python marca_do_rei.py <id> <entrada.blend> <saida.blend>   (roda por último, no .blend já simulado: só troca material e põe peça presa em osso)
As rampas são as de modelagem/pxchar_rei.py; o pxchar_<id>.py do chefe tem de somar MARCA às próprias CATS."""
import sys; from base import *
# centro da pedra: osso e desvio; raio: até onde ela vai; estica: multiplicador da distância em x, y e z (menor = vai mais longe);
# cristais: (ponto de partida, para onde aponta, comprimento, grossura), a partir do centro. x negativo = lado da câmera, y positivo = costas
C = {
    "vigia": dict(osso="upperarm_r", desvio=(.01, .07, .00), raio=.27, estica=(1., .85, .80), fora=("anel", "cacos", "gaveta", "estrelas", "estrelas_c", "capuz", "capuz_b", "capuz_c", "oco", "gola_f"),
        cristais=[((-.03, .07, .15), (-.25, .55, 1.), 0.29, 0.067), ((.05, .12, .15), (.1, .8, .9), 0.22, 0.056), ((-.07, .13, .04), (-.35, 1., .45), 0.24, 0.054), ((-.10, .00, .13), (-.7, .0, 1.), 0.17, 0.045), ((-.02, .15, -.07), (-.2, 1., .05), 0.15, 0.040)]),
    "colosso": dict(osso="upperarm_r", desvio=(.00, .13, .04), raio=.35, estica=(1., .85, .80), fora=("antena", "antena_l", "lanterna", "viseira", "vidro", "grade", "queixo", "cranio", "p2_nuca"),
        cristais=[((-.08, .08, .22), (-.25, .5, 1.), 0.35, 0.094), ((.10, .16, .22), (.1, .8, .9), 0.28, 0.076), ((-.12, .18, .08), (-.35, 1., .45), 0.29, 0.074), ((-.18, -.05, .20), (-.7, .0, 1.), 0.20, 0.060), ((-.02, .22, -.08), (-.2, 1., .05), 0.19, 0.052)]),
    "peregrino": dict(osso="upperarm_r", desvio=(.01, .06, -.01), raio=.235, estica=(1., .85, .75), fora=("lanca", "ponta", "chapeu", "chapeu_t", "chapeu_d", "neve", "cabeca", "olhos", "cachecol", "cachecol_c"),
        cristais=[((-.04, .05, .11), (-.45, .55, 1.), 0.25, 0.059), ((-.01, .10, .10), (-.05, 1., .8), 0.19, 0.048), ((-.07, .11, .01), (-.4, 1., .35), 0.20, 0.047), ((-.09, -.01, .10), (-.9, .0, .9), 0.14, 0.038)]),
    "porteiro": dict(osso="upperarm_r", desvio=(.01, .07, -.01), raio=.26, estica=(1., .85, .75), fora=("lanca", "arco_a", "arco_b", "arco_c", "ceu", "ceu_b", "vaos", "fundo", "soleira", "gola"),
        cristais=[((-.04, .06, .13), (-.3, .55, 1.), 0.28, 0.065), ((.03, .12, .13), (.0, .85, .85), 0.21, 0.052), ((-.07, .13, .02), (-.35, 1., .42), 0.22, 0.050), ((-.10, .00, .12), (-.75, .0, 1.), 0.15, 0.043)]),
    "mae": dict(osso="upperarm_r", desvio=(.01, .03, -.01), raio=.195, estica=(1., .85, .75), fora=("rosto", "cranio") + tuple("%s%d" % (n, i) for n in ("mascara", "garra") for i in range(6)),
        cristais=[((-.04, .04, .11), (-.45, .35, 1.), 0.25, 0.058), ((.00, .08, .10), (-.05, .7, .95), 0.18, 0.046), ((-.07, .08, .02), (-.7, .8, .5), 0.18, 0.045), ((-.08, -.02, .10), (-.9, -.1, .9), 0.14, 0.038)]),
}
def ruido(P, sem, f):
    r = np.random.default_rng(sem); K = r.normal(0, f, (7, 3)); w = r.uniform(0, 6.28, 7); return np.sin(P @ K.T + w).sum(1) / 7
def refina(o, perto, lado):
    """quebra só as faces grandes perto da pedra: a beirada precisa de triângulo miúdo para não sair em bloco. O peso dos ossos vai junto"""
    for _ in range(4):
        bm = bmesh.new(); bm.from_mesh(o.data); E = [e for e in bm.edges if e.calc_length() > lado and perto((e.verts[0].co + e.verts[1].co) / 2)]
        if not E: bm.free(); return
        bmesh.ops.subdivide_edges(bm, edges=E, cuts=1, use_grid_fill=True); bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4]); bm.to_mesh(o.data); bm.free()
def cristal(p, d, L, g, giro):
    """lasca de quatro faces: raiz funda no corpo, afina cedo e acaba em ponta seca (com topo gordo ela vira um tubo)"""
    d = un(d); a = un(np.cross(d, (.3, .2, 1))); b = np.cross(d, a); n = 4; P = []
    for s, r in ((-.95, .60), (.05, 1.), (.42, .74)): P += [p + d * L * s + (a * math.cos(w) + b * math.sin(w) * .72) * g * r for w in giro + np.arange(n) * 2 * math.pi / n]
    P.append(p + d * L + a * g * .10); return np.array(P), [(k * n + i, k * n + (i + 1) % n, (k + 1) * n + (i + 1) % n, (k + 1) * n + i) for k in range(2) for i in range(n)] + [(2 * n + i, 2 * n + (i + 1) % n, 3 * n) for i in range(n)]
def marca(cid):
    c = C[cid]; ce = h(c["osso"]) + V(*c["desvio"]); es = V(*c["estica"]); R = c["raio"]; ped = mat("rei_pedra", (.12, .10, .22)); vei = mat("rei_veia", (.60, .32, .95), 1.); cri = mat("rei_cristal", (.55, .32, .90)); n = 0
    dist = lambda P: np.linalg.norm((np.asarray(P) - ce) * es, axis=-1) / R
    for o in list(D):
        if o.type != "MESH" or o.name in c["fora"] or not o.data.polygons or dist(pts(o)).min() > 1.45: continue
        refina(o, lambda p: dist(np.array(p)) < 1.5, .030 if len(o.data.polygons) > 3000 else .024)
        me = o.data; P = pts(o); F = np.array([P[list(f.vertices)].mean(0) for f in me.polygons]); d = dist(F) + .20 * ruido(F, 5, 13.) + .07 * ruido(F, 6, 48.)
        fio = np.abs(ruido(F, 8, 9.)) < .024 * np.clip(1.6 - d, 0, 1)       # rachadura fina que corre para fora da pedra e por dentro dela
        k = len(me.materials); me.materials.append(ped); me.materials.append(vei); ix = np.array([f.material_index for f in me.polygons])
        ix[d < 1.] = k; ix[(d >= .93) & (d < 1.) | fio & (d < 1.45)] = k + 1; me.polygons.foreach_set("material_index", ix.astype(np.int32)); me.update(); n += int((ix >= k).sum())
    q = [cristal(ce + V(*p), V(*d), L, g, .4 + i * .9) for i, (p, d, L, g) in enumerate(c["cristais"])]
    peca("rei_cristal", q, cri, {"clavicle_r": .55, "spine_03": .45} if "clavicle_r" in M.arm.data.bones else "spine_03"); print("MARCA OK", cid, n, "faces")
if __name__ == "__main__":
    cid, ent, sai = sys.argv[1:4]; abre(ent, cid); marca(cid); bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sai), compress=True)
