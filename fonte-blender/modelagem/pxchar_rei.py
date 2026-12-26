"""A marca do Rei: as três rampas que todo chefe secundário tem em comum (animacao/remodelagem/marca_do_rei.py põe no modelo).
Fica num lugar só para o roxo ser o mesmo em todos. Tons do Solennar."""
_r = lambda *a: [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) for h in a]
MARCA = [
    dict(nome="rei_pedra", pal=_r("0c0a1a", "1a1630", "2e2850", "544a84"), thr=[.16, .44, .80], kd=.75, ka=.25, ks=.6, sp=30, crev=0., line=(4, 3, 12), voto=1.1),
    dict(nome="rei_veia", pal=_r("5a28a8", "9450ec", "ccA0ff"), thr=[.34, .74], kd=.70, ka=.30, ks=.2, sp=18, crev=0., line=(24, 8, 54), voto=1.7, glow=True),
    dict(nome="rei_cristal", pal=_r("38166e", "6834be", "a670f6", "e6ceff"), thr=[.22, .50, .80], kd=.72, ka=.28, ks=.7, sp=20, crev=0., line=(26, 8, 56), voto=2.2),
]
