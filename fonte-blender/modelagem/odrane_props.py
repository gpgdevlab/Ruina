"""Odrane: capacete redondo com 3 vigias e coral, tanque nas costas com volante, mangueiras de couro corrugadas,
lançador de arpão no antebraço esquerdo (cano, carretel com corrente de elos, arpão farpado em osso extra "arpao"),
pesos de chumbo no cinto, cracas espalhadas em grupos, algas secas, materiais. Lê o_body.blend -> o_geo.blend"""
import sys, os, math, random, time
import bpy, bmesh
import numpy as np
sys.path.insert(0, "/home/ruina/work/scripts")
import odrane_lib as OL
from odrane_lib import fbm, smoothstep, lathe, tube
from mathutils import Vector, Matrix, Quaternion
from mathutils.bvhtree import BVHTree
t0 = time.time()
OUT = OL.OUT
bpy.ops.wm.open_mainfile(filepath=OUT + "o_body.blend")
arm = bpy.data.objects["Odrane"]
Bn = arm.data.bones
def HD(n): return Bn[n].head_local.copy()
def TL(n): return Bn[n].tail_local.copy()
rnd = random.Random(11)
OBJS = {}            # nome -> (obj, material)


def finish(name, bm, mat, rigid=None, src=None, col=None, emi=None):
    ob = OL.new_obj(name, bm)
    P = OL.coords(ob); n = len(P)
    c = col(P) if callable(col) else (np.tile(np.array(col, float), (n, 1)) if col is not None else np.full((n, 3), 0.05))
    e = emi(P) if callable(emi) else np.zeros((n, 3))
    OL.color_attr(ob, "cor", np.clip(c, 0, 1)); OL.color_attr(ob, "emi", e)
    if rigid or src: OL.copy_weights_nearest(ob, src, rigid=rigid)
    OL.bind(ob, arm)
    OBJS[name] = (ob, mat)
    return ob


def iron_col(seed, base=(0.040, 0.050, 0.056), rust=0.6, salt=0.80):
    def f(P):
        v1 = fbm(P, 5.0, 4, seed); v2 = fbm(P, 40.0, 3, seed + 1)
        c = np.array(base)[None, :] * (0.7 + 0.6 * v1[:, None]) * (0.85 + 0.3 * v2[:, None])
        r = smoothstep(0.58, 0.68, fbm(P, 10.0, 3, seed + 2)) * rust
        c = c + (np.array([0.085, 0.040, 0.020]) * (0.8 + 0.4 * v2[:, None]) - c) * r[:, None]
        s = smoothstep(salt, salt + 0.04, fbm(P, 12.0, 4, seed + 3))
        return c + (np.array([0.36, 0.34, 0.30]) - c) * s[:, None]
    return f


def veins(seed, amt=1.0, freq=6.0):
    def f(P):
        vn = np.abs(fbm(P, freq, 3, seed) - 0.5)
        reg = smoothstep(0.55, 0.66, fbm(P, 2.5, 2, seed + 1))
        v = smoothstep(0.014, 0.005, vn) * reg * amt; c = smoothstep(0.007, 0.002, vn) * reg * amt
        return np.array([0.08, 1.0, 0.72])[None, :] * (0.9 * v + 1.9 * c)[:, None]
    return f


# ======================================================================= CAPACETE
hc = (HD("head") + TL("head")) * 0.5
C = Vector((0.0, hc.y + 0.008, hc.z - 0.015))
R = 0.188
neck_z = HD("neck_01").z
hb = bmesh.new()
zb = neck_z - 0.02 - C.z           # base (anel do pescoço sobre o peitoral)
prof = [(0.150, zb - 0.012), (0.172, zb - 0.004), (0.176, zb + 0.010), (0.168, zb + 0.020), (0.160, zb + 0.026)]
hs = np.linspace(zb + 0.03, R * 0.995, 34)
for h in hs:
    prof.append((R * math.sqrt(max(1e-4, 1 - (h / R) ** 2)) * (1.0 + 0.03 * math.exp(-((h + 0.02) / 0.06) ** 2)), h))
prof.append((0.0, R + 0.002))


def helm_mod(a, h, r):
    p = np.array([[math.cos(a) * r, math.sin(a) * r, h]])
    dent = (fbm(p, 9.0, 3, 5)[0] - 0.5) * 0.010
    band = 0.006 * math.exp(-((h - 0.045) / 0.006) ** 2) + 0.005 * math.exp(-((h - (zb + 0.05)) / 0.006) ** 2)
    return r + dent * (h > zb + 0.03) + band
rings, U_, W_ = lathe(hb, prof[:-1], C, Vector((0, 0, 1)), seg=56, ref=Vector((1, 0, 0)), rmod=helm_mod, close_bot=False)
helmet_col = iron_col(51, base=(0.044, 0.054, 0.062), rust=0.7, salt=0.80)
def helm_emi(P):
    e = veins(52, 1.0, 7.0)(P)
    d = (P - np.array(C)); d /= np.linalg.norm(d, axis=1, keepdims=True)
    e *= (d[:, 1] > -0.2)[:, None]          # veios só atrás/lados (a frente é a vigia)
    return e
helm = finish("Capacete", hb, "odr_ferro", rigid="head", col=helmet_col, emi=helm_emi)

# rebites do capacete (faixa do equador e da base) + parafusos-borboleta do anel do pescoço
rb = bmesh.new()
def rivet(bm, p, n, r=0.0065, h=0.006, seg=8):
    lathe(bm, [(r, -0.002), (r * 0.95, h * 0.5), (r * 0.6, h * 0.95), (0.0, h)], p, n, seg=seg, close_top=False)
for hh, cnt in ((0.045, 22), (zb + 0.05, 18)):
    for k in range(cnt):
        a = (k + 0.5) / cnt * 2 * math.pi
        rr = R * math.sqrt(max(0, 1 - (hh / R) ** 2)) + 0.007
        if hh < 0: rr = R * math.sqrt(max(0, 1 - (hh / R) ** 2)) * 1.03 + 0.005
        d = Vector((math.cos(a), math.sin(a), 0))
        p = C + d * rr + Vector((0, 0, hh))
        n = (p - C).normalized()
        if abs(d.y + 1) < 0.35 and hh > 0: continue        # não cobre a vigia da frente
        rivet(rb, p, n)
for k in range(8):
    a = (k + 0.25) / 8 * 2 * math.pi
    d = Vector((math.cos(a), math.sin(a), 0))
    p = C + d * 0.172 + Vector((0, 0, zb + 0.022))
    # porca-borboleta: bloco + duas asas
    lathe(rb, [(0.012, 0), (0.012, 0.012), (0.008, 0.018), (0.0, 0.019)], p, Vector((0, 0, 1)), seg=6, close_top=False)
    for sgn in (-1, 1):
        q = p + d.cross(Vector((0, 0, 1))) * 0.014 * sgn + Vector((0, 0, 0.012))
        tube(rb, [q - Vector((0, 0, 0.006)), q + Vector((0, 0, 0.008))], [0.006, 0.004], ring=5)
finish("Capacete_rebites", rb, "odr_ferro", rigid="head", col=iron_col(53, base=(0.07, 0.075, 0.075), rust=0.9))

# ---- vigias: frente (acesa), lados
PORTS = [("frente", Vector((0, -1, 0)).normalized(), 0.078, 0.01), ("dir", Vector((-1, -0.12, 0.05)).normalized(), 0.058, 0.0),
         ("esq", Vector((1, -0.12, 0.05)).normalized(), 0.058, 0.0)]
fb = bmesh.new(); gb_front = bmesh.new(); gb_side = bmesh.new()
for nm, d, rad, dz in PORTS:
    d = (d + Vector((0, 0, dz))).normalized()
    base = C + d * (R - 0.012)
    pr = [(rad - 0.010, -0.004), (rad + 0.004, 0.004), (rad + 0.016, 0.012), (rad + 0.019, 0.022), (rad + 0.012, 0.031),
          (rad + 0.002, 0.033), (rad - 0.008, 0.027), (rad - 0.010, 0.018)]
    lathe(fb, pr, base, d, seg=32, close_top=False, close_bot=False,
          rmod=lambda a, h, r: r + 0.0015 * math.sin(a * 5 + 1.0))
    ref = Vector((0, 0, 1)) - d * d.z; ref.normalize(); sd = d.cross(ref)
    nb = 6 if nm == "frente" else 5
    for k in range(nb):
        a = (k + 0.5) / nb * 2 * math.pi
        bp = base + d * 0.026 + (ref * math.cos(a) + sd * math.sin(a)) * (rad + 0.010)
        lathe(fb, [(0.0085, -0.004), (0.0085, 0.006), (0.006, 0.010), (0.0, 0.011)], bp, d, seg=6, close_top=False)
    g = gb_front if nm == "frente" else gb_side
    lathe(g, [(rad - 0.006, 0.012), (rad * 0.6, 0.020), (0.0, 0.023)], base, d, seg=32, close_bot=True, close_top=False)
    if nm == "frente":   # grade de proteção: duas barras curvas verticais e uma horizontal
        for off in (-0.026, 0.026):
            pts = []
            for k in range(9):
                t = -1 + 2 * k / 8
                pts.append(base + d * (0.036 + 0.010 * (1 - t * t)) + sd * off + ref * (t * (rad + 0.004)))
            tube(fb, pts, [0.0055] * len(pts), ring=6, cap0=True)
finish("Vigias_aros", fb, "odr_ferro", rigid="head", col=iron_col(55, base=(0.065, 0.068, 0.07), rust=0.9))
def glow_front(P):
    d = np.linalg.norm((P - np.array(C + PORTS[0][1] * R)) * np.array([1, 0.3, 1]), axis=1) / 0.078
    return np.array([0.08, 1.0, 0.72])[None, :] * (1.0 + 2.4 * (1 - smoothstep(0.15, 0.95, d)))[:, None]
finish("Vigia_frente", gb_front, "odr_vigia", rigid="head", col=(0.10, 0.5, 0.42), emi=glow_front)
finish("Vigias_lado", gb_side, "odr_vidro", rigid="head",
       col=lambda P: np.array([0.012, 0.035, 0.040])[None, :] * (0.7 + 0.8 * fbm(P, 30, 2, 9)[:, None]))

# ---- coral (lado da câmera = direita do personagem = -X), crescendo para cima/fora
cb = bmesh.new()
def coral(p, d, r, L, depth, seed):
    rr = random.Random(seed)
    n = max(4, int(L / 0.007)); pts = [p.copy()]; rad = [r]
    dd = d.normalized()
    for i in range(1, n + 1):
        dd = (dd + Vector((rr.uniform(-.3, .3), rr.uniform(-.3, .3), 0.05 + rr.uniform(-.1, .15)))).normalized()
        pts.append(pts[-1] + dd * (L / n)); rad.append(r * (1 - 0.45 * i / n))
    tube(cb, pts, rad, ring=7, rmod=lambda i, a, s: 1 + 0.20 * math.sin(s * 160 + a * 2) * math.sin(a * 3 + i))
    if depth < 3:
        for k in range(2 if depth < 2 else 1):
            j = rr.randint(max(1, n // 4), n - 1)
            nd = (dd + Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-0.2, 0.5)))).normalized()
            coral(pts[j], nd, rad[j] * 0.82, L * 0.62, depth + 1, seed * 7 + k)
    lathe(cb, [(0.0, -rad[-1]), (rad[-1] * 1.45, 0.0), (0.0, rad[-1] * 1.3)], pts[-1], dd, seg=7, close_top=False, close_bot=False)
for k, (az, el, L) in enumerate(((175, 30, 0.085), (195, 48, 0.075), (160, 15, 0.07), (205, 22, 0.065), (182, 62, 0.06),
                                 (150, 40, 0.055))):
    a, e = math.radians(az), math.radians(el)
    d = Vector((math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))).normalized()
    p = C + d * (R - 0.004)
    coral(p, (d + Vector((0, 0, 0.25))).normalized(), 0.0135 - 0.001 * k, L, 0, 100 + k)
def coral_col(P):
    v = fbm(P, 30, 3, 61); h = smoothstep(C.z, C.z + 0.35, P[:, 2])
    c = np.array([0.30, 0.060, 0.050])[None, :] * (0.7 + 0.6 * v[:, None])
    return c + (np.array([0.55, 0.22, 0.14]) - c) * (h * 0.6)[:, None]
finish("Coral", cb, "odr_coral", rigid="head", col=coral_col)

# ======================================================================= TANQUE nas costas
pe = bpy.data.objects["Peitoral"]
PP = OL.coords(pe)
selb = (np.abs(PP[:, 0]) < 0.08) & (PP[:, 2] > 1.20) & (PP[:, 2] < 1.38)
yb = float(PP[selb, 1].max())
TR = 0.105
tc = Vector((0.0, yb + TR + 0.004, 1.02))
tax = Vector((0, 0.10, 1)).normalized()
TL_ = 0.42
tprof = [(0.0, -0.02), (0.055, -0.012), (0.085, 0.004), (0.100, 0.03), (TR, 0.06)]
for hh in np.linspace(0.07, TL_ - 0.06, 16): tprof.append((TR, float(hh)))
tprof += [(0.100, TL_ - 0.03), (0.085, TL_ - 0.004), (0.055, TL_ + 0.012), (0.026, TL_ + 0.02), (0.026, TL_ + 0.04),
          (0.034, TL_ + 0.045), (0.034, TL_ + 0.06), (0.0, TL_ + 0.062)]
def tank_mod(a, h, r):
    band = sum(0.007 * math.exp(-((h - b) / 0.009) ** 2) for b in (0.09, TL_ * 0.5, TL_ - 0.09))
    p = np.array([[math.cos(a), math.sin(a), h * 3]]); dent = (fbm(p, 4.0, 2, 71)[0] - 0.5) * 0.010
    return r + band * (r > 0.09) + dent * (r > 0.09)
tb = bmesh.new()
lathe(tb, tprof, tc, tax, seg=40, rmod=tank_mod)
for b in (0.09, TL_ * 0.5, TL_ - 0.09):
    for k in range(14):
        a = (k + 0.5) / 14 * 2 * math.pi
        u = Vector((1, 0, 0)); w = tax.cross(u)
        d = (u * math.cos(a) + w * math.sin(a))
        rivet(tb, tc + tax * b + d * (TR + 0.006), d, r=0.0055, h=0.005)
# volante da válvula
vc = tc + tax * (TL_ + 0.085)
wrp = [vc + (Vector((math.cos(a), math.sin(a) * 0.95, 0))) * 0.05 for a in np.linspace(0, 2 * math.pi, 25)]
tube(tb, wrp, [0.007] * 25, ring=6, cap1=False)
for k in range(5):
    a = k / 5 * 2 * math.pi
    tube(tb, [vc, vc + Vector((math.cos(a), math.sin(a) * 0.95, 0)) * 0.05], [0.0045, 0.0045], ring=5)
tube(tb, [tc + tax * (TL_ + 0.06), vc + Vector((0, 0, 0.01))], [0.012, 0.010], ring=8)
# saídas laterais (onde entram as mangueiras)
NIP = []
for sgn in (-1, 1):
    a0 = tc + tax * (TL_ - 0.02) + Vector((sgn * 0.07, 0.02, 0))
    a1 = a0 + Vector((sgn * 0.035, 0.01, 0.03))
    tube(tb, [a0, a1], [0.017, 0.017], ring=10)
    NIP.append(a1)
# abraçadeiras que prendem o tanque ao peitoral
for hz in (0.12, TL_ - 0.12):
    p0 = tc + tax * hz
    for sgn in (-1, 1):
        q0 = p0 + Vector((sgn * (TR + 0.004), 0.0, 0)); q1 = Vector((sgn * 0.11, yb - 0.005, p0.z))
        tube(tb, [q0, q0.lerp(q1, 0.5) + Vector((0, 0, 0.01)), q1], [0.010, 0.010, 0.012], ring=6, cap0=True)
tank = finish("Tanque", tb, "odr_ferro", rigid="spine_03", col=iron_col(72, base=(0.046, 0.056, 0.060), rust=0.8),
              emi=veins(73, 0.9, 8.0))

# ======================================================================= MANGUEIRAS (couro corrugado)
hb2 = bmesh.new(); fit = bmesh.new()
HOSE_PTS = []
for k, sgn in enumerate((-1, 1)):
    d = Vector((sgn * 0.55, 0.80, -0.10)).normalized()
    p0 = C + d * (R + 0.005)
    p1 = NIP[k]
    c1 = p0 + d * 0.09 + Vector((0, 0.02, 0.02))
    c2 = p1 + Vector((sgn * 0.08, 0.06, 0.10))
    pts = []
    for i in range(29):
        t = i / 28
        q = (1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * p1
        pts.append(q)
    HOSE_PTS.append((pts, p0, p1))
    tube(hb2, pts, [0.020] * len(pts), ring=12, cap0=True,
         rmod=lambda i, a, s: 1.0 + 0.16 * max(0.0, math.sin(s * 2 * math.pi / 0.017)))
    # conexões de ferro nas pontas
    for (q, dd) in ((p0, d), (p1, (p1 - pts[-3]).normalized())):
        lathe(fit, [(0.026, -0.016), (0.029, -0.008), (0.029, 0.008), (0.024, 0.016)], q - dd * 0.004, dd, seg=10,
              close_top=False, close_bot=False)
def hose_col(P):
    v = fbm(P, 25, 3, 81)
    return np.array([0.055, 0.030, 0.016])[None, :] * (0.7 + 0.6 * v[:, None])
hose = finish("Mangueiras", hb2, "odr_couro", col=hose_col)
# pesos: cabeça perto do capacete, peito perto do tanque
for vg in list(hose.vertex_groups): hose.vertex_groups.remove(vg)
gH = hose.vertex_groups.new(name="head"); gN = hose.vertex_groups.new(name="neck_01"); gS = hose.vertex_groups.new(name="spine_03")
HP = OL.coords(hose)
for i, p in enumerate(HP):
    dh = np.linalg.norm(p - np.array(C)) - R; ds = np.linalg.norm(p - np.array(tc + tax * TL_))
    wh = float(np.clip(1 - dh / 0.16, 0, 1)); wh = wh * wh * (3 - 2 * wh)
    gH.add([i], wh * 0.8, "REPLACE"); gN.add([i], wh * 0.2, "REPLACE"); gS.add([i], 1 - wh, "REPLACE")
fitob = finish("Mangueiras_conexoes", fit, "odr_ferro", col=iron_col(82, base=(0.07, 0.07, 0.07)))
for vg in list(fitob.vertex_groups): fitob.vertex_groups.remove(vg)
gH = fitob.vertex_groups.new(name="head"); gS = fitob.vertex_groups.new(name="spine_03")
for i, p in enumerate(OL.coords(fitob)):
    (gH if np.linalg.norm(p - np.array(C)) < R + 0.06 else gS).add([i], 1.0, "REPLACE")

# ======================================================================= LANÇADOR DE ARPÃO (antebraço esquerdo)
e0, e1 = HD("lowerarm_l"), TL("lowerarm_l")
ax = (e1 - e0).normalized(); La = (e1 - e0).length
rdir = (HD("thumb_01_l") - HD("hand_l")); rdir = (rdir - ax * rdir.dot(ax)).normalized()
dors = rdir.cross(ax).normalized()           # dorso (para fora) do antebraço esquerdo
dors = (dors * 0.75 + Vector((1, 0, 0)) * 0.25 - ax * 0.0).normalized()
dors = (dors - ax * dors.dot(ax)).normalized()
RB = 0.030
bc = e0 + dors * 0.092 + ax * 0.01
lb = bmesh.new()
BL = La * 1.32
bprof = [(0.0, -0.01), (0.026, -0.008), (RB + 0.004, 0.0), (RB + 0.004, 0.02), (RB, 0.03)]
for hh in np.linspace(0.04, BL - 0.05, 10): bprof.append((RB, float(hh)))
bprof += [(RB + 0.004, BL - 0.035), (RB + 0.008, BL - 0.02), (RB + 0.009, BL), (RB - 0.004, BL + 0.004), (0.014, BL - 0.004),
          (0.010, BL - 0.03)]
def bar_mod(a, h, r):
    rib = 0.003 * (math.cos(a * 6) > 0.7) * (0.06 < h < BL - 0.06)
    band = 0.005 * sum(math.exp(-((h - b) / 0.007) ** 2) for b in (0.10, 0.22))
    return r + rib + band
lathe(lb, bprof, bc, ax, seg=24, ref=dors, rmod=bar_mod, close_top=False)
# braçadeiras que prendem o cano ao antebraço
for hz in (0.06, 0.18):
    p = e0 + ax * hz; q = bc + ax * hz
    side = ax.cross(dors).normalized()
    for sgn in (-1, 1):
        tube(lb, [q + side * sgn * (RB + 0.002), p + side * sgn * 0.075 + dors * 0.03, p + side * sgn * 0.075 - dors * 0.02],
             [0.008, 0.009, 0.009], ring=6, cap0=True)
# carretel (atrás, perto do cotovelo) com eixo lateral
side = ax.cross(dors).normalized()
rc = bc + dors * 0.012 - ax * 0.015 + side * 0.0
lathe(lb, [(0.0, -0.040), (0.045, -0.040), (0.048, -0.034), (0.034, -0.030), (0.034, 0.030), (0.048, 0.034),
           (0.045, 0.040), (0.0, 0.040)], rc, side, seg=20, close_top=False, close_bot=False,
      rmod=lambda a, h, r: r + 0.004 * (math.cos(a * 8) > 0.6) * (abs(h) > 0.033))
# gatilho/alavanca
tube(lb, [bc + ax * 0.12 - dors * 0.0 + side * (RB + 0.002), bc + ax * 0.10 + side * (RB + 0.03) + dors * 0.02,
          bc + ax * 0.06 + side * (RB + 0.035) + dors * 0.035], [0.006, 0.005, 0.006], ring=6, cap0=True)
def launcher_emi(P):
    t = (P - np.array(bc)) @ np.array(ax)
    r = np.linalg.norm((P - np.array(bc)) - np.outer(t, np.array(ax)), axis=1)
    ring = (t > BL - 0.035) * (r < RB - 0.002)
    return np.array([0.08, 1.0, 0.72])[None, :] * (2.6 * ring)[:, None] + veins(91, 0.8, 9.0)(P) * (t < BL - 0.04)[:, None]
launcher = finish("Lancador", lb, "odr_ferro", rigid="lowerarm_l", col=iron_col(90, base=(0.050, 0.058, 0.062), rust=0.8),
                  emi=launcher_emi)
# corrente: elos alternados do carretel ao arpão
chb = bmesh.new()
def link(bm, p, d, up, sz=0.011):
    d = d.normalized(); up = (up - d * up.dot(d)).normalized(); s = d.cross(up)
    pts = []
    for k in range(14):
        a = k / 14 * 2 * math.pi
        pts.append(p + d * (math.cos(a) * sz * 1.5) + up * (math.sin(a) * sz * 0.8))
    pts.append(pts[0])
    tube(bm, pts, [0.0032] * len(pts), ring=5, cap1=False)
cs = rc + dors * 0.034; ce = bc + ax * (BL - 0.02) + dors * (RB + 0.006)
nl = 12
for i in range(nl):
    t = (i + 0.5) / nl
    p = cs.lerp(ce, t) + dors * 0.012 * math.sin(t * math.pi)
    link(chb, p, ce - cs, dors if i % 2 == 0 else side)
finish("Corrente", chb, "odr_ferro", rigid="lowerarm_l", col=iron_col(92, base=(0.075, 0.075, 0.072), rust=1.0))
# arpão (osso extra "arpao" para sumir no especial)
mz = bc + ax * (BL + 0.004)
bpy.context.view_layer.objects.active = arm
for o in bpy.context.view_layer.objects: o.select_set(o is arm)
bpy.ops.object.mode_set(mode="EDIT")
eb = arm.data.edit_bones.new("arpao"); eb.head = mz; eb.tail = mz + ax * 0.08
eb.parent = arm.data.edit_bones["lowerarm_l"]; eb.use_deform = True
bpy.ops.object.mode_set(mode="OBJECT")
hp = bmesh.new()
shaft = [mz - ax * 0.03 + ax * (k / 8) * 0.12 for k in range(9)]
tube(hp, shaft, [0.0095] * 9, ring=8, cap1=False, cap0=True)
tip0 = mz + ax * 0.09
# cabeça farpada: lâmina cônica de 3 abas + farpas voltadas para trás
lathe(hp, [(0.0125, 0.0), (0.024, 0.012), (0.019, 0.030), (0.010, 0.050), (0.0, 0.075)], tip0, ax, seg=3,
      ref=dors, close_top=False, rmod=lambda a, h, r: r)
for k in range(3):
    a = k / 3 * 2 * math.pi + math.pi / 3
    dd = (dors * math.cos(a) + side * math.sin(a))
    b0 = tip0 + ax * 0.016 + dd * 0.012
    tube(hp, [b0, b0 - ax * 0.018 + dd * 0.014, b0 - ax * 0.030 + dd * 0.024], [0.0060, 0.0042, 0.0018], ring=5)
harp = finish("Arpao", hp, "odr_ferro", rigid="arpao", col=iron_col(95, base=(0.09, 0.095, 0.095), rust=0.4, salt=0.95))

# ======================================================================= PESOS DE CHUMBO no cinto
cin = bpy.data.objects["Cinto"]; CP = OL.coords(cin)
wb = bmesh.new()
hipz = HD("thigh_l").z
for k, az in enumerate((-115, -80, -45, 45, 80, 115, 155, -155)):
    a = math.radians(az - 90)          # 0 = frente (-Y)
    d = Vector((math.cos(a + math.pi / 2) * -1, -math.sin(a + math.pi / 2), 0))
    d = Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0))
    sel = (CP @ np.array(d)) > 0
    proj = CP @ np.array(d)
    zz = hipz + 0.005
    near = np.abs(CP[:, 2] - zz) < 0.02
    rr = float(np.max(proj[near])) if near.any() else 0.2
    cen = Vector((0, -0.01, zz)) + d * (rr + 0.016)
    s = d.cross(Vector((0, 0, 1)))
    bm2 = bmesh.new()
    bmesh.ops.create_cube(bm2, size=1.0)
    bmesh.ops.subdivide_edges(bm2, edges=bm2.edges[:], cuts=3, use_grid_fill=True)
    for v in bm2.verts:
        c = v.co.copy()
        sq = c.normalized() * 0.5
        c = c.lerp(sq, 0.35)
        v.co = cen + s * c.x * 0.075 + d * c.y * 0.034 + Vector((0, 0, c.z * 0.085 - 0.01))
    bm2.to_mesh(tmp := bpy.data.meshes.new("tmpw")); bm2.free()
    wb.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    # alça de couro? -> rebite central
    rivet(wb, cen + d * 0.018 + Vector((0, 0, 0.012)), d, r=0.007, h=0.006)
weights_ob = finish("Pesos", wb, "odr_ferro", src=cin, col=iron_col(101, base=(0.075, 0.078, 0.082), rust=0.3, salt=0.76))

# ======================================================================= ALGAS secas (tiras finas penduradas)
ab = bmesh.new()
def strip(p, d, L, w, seed):
    rr = random.Random(seed); d = d.normalized()
    s = d.cross(Vector((0, 0, 1))); s = s.normalized() if s.length > 1e-3 else Vector((1, 0, 0))
    n = 8; prev = None; cur = p.copy(); dd = Vector((0, 0, -1)) * 0.7 + d * 0.3
    rows = []
    for i in range(n + 1):
        t = i / n
        ww = w * (1 - 0.7 * t) * (0.8 + 0.4 * math.sin(t * 9 + seed))
        rows.append((ab.verts.new(cur - s * ww * 0.5), ab.verts.new(cur + s * ww * 0.5)))
        dd = (dd + Vector((rr.uniform(-.25, .25), rr.uniform(-.25, .25), -0.25))).normalized()
        cur = cur + dd * (L / n) + d * 0.003
    for i in range(n): ab.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
for k in range(9):
    az = rnd.uniform(-170, 170)
    if abs(az) < 25: continue
    d = Vector((math.sin(math.radians(az)), -math.cos(math.radians(az)), 0))
    proj = CP @ np.array(d); near = np.abs(CP[:, 2] - (hipz - 0.02)) < 0.02
    rr = float(np.max(proj[near])) if near.any() else 0.2
    strip(Vector((0, -0.01, hipz - 0.025)) + d * (rr + 0.004), d, rnd.uniform(0.10, 0.19), rnd.uniform(0.018, 0.03), k)
for s_, x0 in (("l", 1), ("r", -1)):
    kn = HD("calf_" + s_)
    for k in range(2):
        strip(kn + Vector((x0 * (0.06 + 0.02 * k), 0.045 - 0.03 * k, -0.06)), Vector((x0, 0.3, 0)), 0.09, 0.016, 40 + k)
def alga_col(P):
    v = fbm(P, 30, 3, 111)
    return np.array([0.030, 0.042, 0.014])[None, :] * (0.6 + 0.8 * v[:, None])
alg = finish("Algas", ab, "odr_alga", src=bpy.data.objects["Traje"], col=alga_col)

# ======================================================================= CRACAS (grupos)
def scatter(host, count, sizes, mask_fn, seed, rigid=None, avoid=None):
    rr = random.Random(seed)
    me = host.data; me.calc_loop_triangles()
    P = OL.coords(host)
    tris = [t for t in me.loop_triangles]
    A = np.array([t.area for t in tris]); cen = np.array([t.center[:] for t in tris])
    nrm = np.array([t.normal[:] for t in tris])
    m = mask_fn(cen, nrm)
    clu = smoothstep(0.52, 0.62, fbm(cen, 7.0, 3, seed))
    wgt = A * m * clu
    if wgt.sum() <= 0: return None
    wgt /= wgt.sum()
    idx = np.random.default_rng(seed).choice(len(tris), size=count, p=wgt)
    bm = bmesh.new()
    for i in idx:
        t = tris[i]; a, b = rr.random(), rr.random()
        if a + b > 1: a, b = 1 - a, 1 - b
        v = [Vector(P[j]) for j in t.vertices]
        p = v[0] + (v[1] - v[0]) * a + (v[2] - v[0]) * b
        n = Vector(nrm[i])
        r0 = rr.uniform(*sizes); h = r0 * rr.uniform(0.7, 1.2)
        ph = rr.uniform(0, 6.3)
        lathe(bm, [(r0, -0.003), (r0 * 0.92, h * 0.35), (r0 * 0.62, h * 0.9), (r0 * 0.42, h), (r0 * 0.30, h * 0.78),
                   (r0 * 0.12, h * 0.55)], p, n, seg=7, close_top=True, close_bot=False,
              rmod=lambda an, hh, r, ph=ph: r * (1 + 0.14 * math.cos(6 * an + ph)))
    return bm
def barn_col(P):
    v = fbm(P, 80, 2, 121); v2 = fbm(P, 9, 3, 122)
    c = np.array([0.36, 0.33, 0.27])[None, :] * (0.7 + 0.5 * v[:, None])
    return c + (np.array([0.20, 0.17, 0.14]) - c) * (v2 > 0.6)[:, None]
groups = [
    ("Capacete", 70, (0.007, 0.016), lambda c, n: ((c[:, 0] > -0.02) | (c[:, 1] > 0.06)) * (c[:, 2] > C.z - 0.12) *
     (np.linalg.norm(c - np.array(C + PORTS[0][1] * R), axis=1) > 0.12) *
     (np.linalg.norm(c - np.array(C + PORTS[2][1] * R), axis=1) > 0.10) *
     (np.linalg.norm(c - np.array(C + PORTS[1][1] * R), axis=1) > 0.10), "head"),
    ("Ombreira_l", 45, (0.007, 0.015), lambda c, n: (n[:, 2] > 0.1).astype(float), None),
    ("Ombreira_r", 40, (0.007, 0.015), lambda c, n: (n[:, 2] > 0.1).astype(float), None),
    ("Peitoral", 70, (0.007, 0.016), lambda c, n: ((c[:, 1] > 0.0) | (np.abs(c[:, 0]) > 0.12)).astype(float), None),
    ("Tanque", 45, (0.007, 0.015), lambda c, n: np.ones(len(c)), "spine_03"),
    ("Bota_l", 30, (0.006, 0.013), lambda c, n: (c[:, 2] > 0.02).astype(float), None),
    ("Bota_r", 30, (0.006, 0.013), lambda c, n: (c[:, 2] > 0.02).astype(float), None),
    ("Greva_l", 18, (0.006, 0.012), lambda c, n: np.ones(len(c)), None),
    ("Greva_r", 18, (0.006, 0.012), lambda c, n: np.ones(len(c)), None),
    ("Lancador", 14, (0.005, 0.010), lambda c, n: np.ones(len(c)), "lowerarm_l"),
]
for k, (hn, cnt, sz, mf, rig) in enumerate(groups):
    host = bpy.data.objects[hn]
    bm = scatter(host, cnt, sz, mf, 200 + k)
    if bm is None: print("sem cracas em", hn); continue
    finish("Cracas_" + hn, bm, "odr_cracas", rigid=rig, src=None if rig else host, col=barn_col)
print("props ok %.0fs" % (time.time() - t0), flush=True)

# ======================================================================= MATERIAIS
def mat(name, emis=1.0, rough=0.6, metal=0.0):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    for l in list(nt.links):
        if l.to_node == b and l.to_socket.name in ("Base Color", "Emission Color"): nt.links.remove(l)
    c = nt.nodes.new("ShaderNodeAttribute"); c.attribute_name = "cor"; nt.links.new(c.outputs["Color"], b.inputs["Base Color"])
    e = nt.nodes.new("ShaderNodeAttribute"); e.attribute_name = "emi"; nt.links.new(e.outputs["Color"], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emis; b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    return m
MATS = {n: mat(n, rough=r, metal=mt) for n, r, mt in (("odr_ferro", 0.5, 0.6), ("odr_couro", 0.7, 0.0), ("odr_cracas", 0.9, 0.0),
                                                       ("odr_coral", 0.8, 0.0), ("odr_alga", 0.8, 0.0), ("odr_vidro", 0.1, 0.0),
                                                       ("odr_vigia", 0.1, 0.0))}
def setmat(ob, mn):
    ob.data.materials.clear(); ob.data.materials.append(MATS[mn])
setmat(bpy.data.objects["Traje"], "odr_couro")
for o in bpy.data.objects:
    if o.type != "MESH": continue
    if o.name in OBJS: setmat(o, OBJS[o.name][1])
    elif o.name != "Traje": setmat(o, "odr_ferro")
for o in bpy.data.objects:
    if o.type == "MESH":
        for p in o.data.polygons: p.use_smooth = True
bpy.ops.wm.save_as_mainfile(filepath=OUT + "o_geo.blend")
tot = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == "MESH")
print("OK o_geo", len([o for o in bpy.data.objects if o.type == "MESH"]), "malhas", tot, "verts %.0fs" % (time.time() - t0))
