"""VARKO: ossos extras (cachecol, manto, cauda) e as armas de sucata do lobo, cada pedaço num osso solto (sem pai),
para se montarem na mão e se desfazerem. Modeladas na origem apontando para a frente (-Y)."""
import math
import bpy
import numpy as np
from kit import V, un, tubo, curva, elips, caixa, anel, placa


def ossos(arm, lista):
    """lista: (nome, cabeça, cauda, pai ou None)"""
    bpy.context.view_layer.objects.active = arm; arm.hide_set(False); arm.hide_viewport = False
    bpy.ops.object.mode_set(mode="EDIT")
    for n, a, b, p in lista:
        e = arm.data.edit_bones.new(n); e.head = a; e.tail = b; e.use_deform = True
        if p: e.parent = arm.data.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")


PEDACOS = {"serra": ["srr_cano", "srr_motor", "srr_guarda", "srr_disco"],
           "corrente": ["cor_%d" % i for i in range(10)] + ["cor_g"],
           "marreta": ["mar_cabo", "mar_bloco", "mar_aletas", "mar_polia", "mar_velas"],
           "garras": ["gar_r", "gar_l"]}


def soltos():
    return [(n, (0, 0, 0), (0, 0, .1), None) for g in PEDACOS.values() for n in g]


def montar(k, aco, ferr, borr, osso, cinza, pano, lona):
    # ---- serra circular num cano com motor de cortador de grama
    k.peca("srr_cano", [(*tubo([V(0, .16, 0), V(0, -.60, 0)], .026, 8), 0), (*tubo([V(0, .18, 0), V(0, .05, 0)], .034, 8), 1), (*tubo([V(0, -.20, 0), V(0, -.28, .0)], .038, 8), 1)], [aco, borr], "srr_cano")
    k.peca("srr_motor", [(*caixa(V(0, -.36, .045), (.055, .075, .055)), 0), (*caixa(V(-.02, -.36, .11), (.04, .045, .018)), 1), (*tubo([V(0, -.30, .10), V(0, -.22, .16)], .020, 6), 2)], [ferr, aco, borr], "srr_motor")
    k.peca("srr_guarda", anel(V(0, -.62, 0), (1, 0, 0), .225, .030, 6, 12, a0=200, a1=330, ref=(0, -1, 0)), ferr, "srr_guarda")
    n = 14; R = .20; pts = []
    for i in range(n):      # dentes inclinados
        a = 2 * math.pi * i / n; b = a + 2 * math.pi / n * .75
        pts += [V(0, math.cos(a) * R, math.sin(a) * R), V(0, math.cos(b) * (R + .062), math.sin(b) * (R + .062))]
    disco = placa([p for p in pts], .022)
    k.peca("srr_disco", [(*disco, 0), (*tubo([V(-.018, 0, 0), V(.018, 0, 0)], .115, 12), 1), (*tubo([V(-.028, 0, 0), V(.028, 0, 0)], .040, 8), 2),
                         (*caixa(V(-.02, .075, .0), (.006, .016, .016)), 2), (*caixa(V(-.02, -.04, .065), (.006, .016, .016)), 2), (*caixa(V(-.02, -.04, -.065), (.006, .016, .016)), 2)], [aco, ferr, borr], "srr_disco")
    # ---- corrente: elos alternados e um gancho de guindaste
    for i in range(10):
        ax = (1, 0, 0) if i % 2 == 0 else (0, 0, 1)
        k.peca("cor_%d" % i, anel(V(0, 0, 0), ax, .036, .017, 6, 12, sx=1.75, ref=(0, -1, 0)), aco if i % 2 == 0 else cinza, "cor_%d" % i)
    g = curva(V(0, 0, 0), V(0, -.20, .02), V(0, -.25, -.12), 7); g2 = curva(V(0, -.25, -.12), V(0, -.24, -.27), V(0, -.05, -.17), 7)
    k.peca("cor_g", [(*tubo(np.vstack([g, g2[1:]]), [.028, .042, .044, .036, .006], 7), 0), (*anel(V(0, .0, 0), (1, 0, 0), .04, .020, 6, 12), 1)], [ferr, aco], "cor_g")
    # ---- marreta: bloco de motor na ponta de um cano
    k.peca("mar_cabo", [(*tubo([V(0, .20, 0), V(0, -.74, 0)], .030, 8), 0), (*tubo([V(0, .20, 0), V(0, .06, 0)], .038, 8), 1), (*tubo([V(0, -.16, 0), V(0, -.28, 0)], .038, 8), 1)], [aco, borr], "mar_cabo")
    k.peca("mar_bloco", [(*caixa(V(0, -.74, 0), (.13, .13, .20)), 0), (*caixa(V(0, -.74, -.205), (.145, .145, .030)), 1), (*caixa(V(0, -.74, .205), (.145, .145, .030)), 1)], [cinza, ferr], "mar_bloco")
    k.peca("mar_aletas", [(*caixa(V(0, -.74, z), (.150, .150, .012)), 0) for z in (-.13, -.07, -.01, .05, .11, .16)], [aco], "mar_aletas")
    k.peca("mar_polia", [(*anel(V(-.16, -.70, -.06), (1, 0, 0), .070, .026, 7, 16), 0), (*tubo([V(-.13, -.70, -.06), V(-.185, -.70, -.06)], .034, 8), 1), (*tubo([V(-.13, -.80, .10), V(-.185, -.80, .10)], .040, 8), 1)], [borr, ferr], "mar_polia")
    k.peca("mar_velas", [(*tubo([V(x, -.86, z), V(x, -.95, z)], [.026, .014], 6), 0) for x in (-.06, .06) for z in (-.12, .0, .12)], [osso], "mar_velas")
    # ---- garras: três lâminas de foice por mão
    for s, sx in (("r", -1), ("l", 1)):
        g = []
        for j, z in enumerate((-.075, 0.0, .075)):
            L = .40 - abs(j - 1) * .05
            c = curva(V(0, -.02, z), V(0, -L * .65, z * 1.5 + .07), V(0, -L, z * 1.7 - .05), 7)
            g.append((*tubo(c, [.034, .036, .026, .004], 6, .45, eixo=(0, 0, 1)), 0))
        g += [(*caixa(V(0, -.01, 0), (.030, .045, .110)), 1), (*anel(V(0, .03, 0), (0, 1, 0), .05, .016, 6, 10), 2)]
        k.peca("gar_" + s, g, [osso, ferr, borr], "gar_" + s)
