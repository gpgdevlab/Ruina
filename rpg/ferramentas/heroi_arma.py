"""O facão: chapa de casco de nave cortada, com o fio aberto na esmerilhadeira. Preso à mão direita."""
from roupa import *

def facao(D):
    J = {n: j[2] for n, j in D["J"].items()}; m = J["middle_01_r"]; h = J["hand_r"]
    # punho fechado: no meio da palma, com a lâmina saindo do lado do polegar (+Z na pose de descanso) e o fio para a frente dos nós dos dedos
    o = np.array([m[0] + .006, m[1] - .030, (m[2] + h[2]) / 2]); X, F = np.array([0, 0, 1.]), np.array([-1., 0, 0]); T = np.cross(X, F); pt = lambda s, w, t: o + X * s + F * w + T * t; ps = []
    s = np.r_[np.linspace(.085, .62, 14), np.linspace(.66, .93, 16)]; u = (s - s[0]) / (s[-1] - s[0])
    costa = np.interp(u, [0, .70, .86, 1], [-.034, -.040, -.038, .060]); fio = np.interp(u, [0, .06, .15, .78, .92, 1], [.026, .034, .050, .098, .098, .066]); k = np.ones(3) / 3
    fio[1:-1] = np.convolve(fio, k, "valid"); costa[1:-1] = np.convolve(costa, k, "valid")
    es = .0055; cor = costa + (fio - costa) * .66
    def faixa(w0, t0, w1, t1, mat, vira):
        G = np.stack([np.array([pt(s[i], w0[i], t0) for i in range(len(s))]), np.array([pt(s[i], w1[i], t1) for i in range(len(s))])]); U = np.stack([np.stack([s * 1.3, w0 * 1.3], 1), np.stack([s * 1.3, w1 * 1.3], 1)]); v, f, uv = grade(G, U); q = Peca("facao", v, f, uv, mat)
        if vira: q.f = [x[::-1] for x in q.f]; q.uv = q.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
        ps.append(q)
    for sg in (1, -1): faixa(costa, sg * es, cor, sg * es, "casco", sg > 0); faixa(cor, sg * es, fio, sg * .0004, "aco", sg > 0)
    faixa(costa, -es, costa, es, "aco", False)
    n = normais(np.concatenate([q.v for q in ps[:1]]), ps[0].f)
    if n.mean(0) @ T < 0:
        for q in ps: q.f = [x[::-1] for x in q.f]; q.uv = q.uv.reshape(-1, 4, 2)[:, ::-1].reshape(-1, 2)
    # solda, rebites e a chapa dobrada que protege a mão
    ps.append(caixa(pt(.088, .002, 0), (.022, .078, .022), X, F, "latao", .005)); ps.append(caixa(pt(.12, -.002, 0), (.050, .048, .016), X, F, "couro_escuro", .003))
    for a, b in ((.108, .010), (.108, -.014), (.134, .010), (.134, -.014), (.55, -.018), (.60, -.018), (.65, -.018)): ps.append(caixa(pt(a, b, 0), (.010, .010, .021 if a < .2 else .0145), X, F, "latao", .0025))
    ps.append(tubo(np.array([pt(a, 0, 0) for a in np.linspace(-.085, .080, 24)]), .0135 + .0016 * (np.arange(24) % 2), "couro_escuro", 10)); ps.append(caixa(pt(-.095, .002, 0), (.028, .042, .030), X, F, "latao", .007))
    # tira de pano amarrada no pomo
    q = tubo(np.array([pt(-.105 - .02 * a, .004 + .05 * a, .004 - .10 * a) for a in np.linspace(0, 1, 6)]), np.linspace(.007, .012, 6), "lenco", 6); ps.append(q)
    return [fixa(p, D, hand_r=1) for p in ps]
