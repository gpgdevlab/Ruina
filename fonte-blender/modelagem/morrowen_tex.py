"""Morrowen: assa as texturas do corpo (2048) a partir da malha alta e gera o atlas dos adereços (1024).
Lê m_geo.blend, grava texturas em out/morrowen/tex e m_tex.blend (sem a malha alta)."""
import sys, bpy, os, math
sys.path.insert(0, "/home/ruina/work/scripts")
import numpy as np
from PIL import Image
OUT = "/home/ruina/work/out/morrowen/"; TEX = OUT + "tex/"
os.makedirs(TEX, exist_ok=True)
SKIP_BAKE = "--atlas-only" in sys.argv
bpy.ops.wm.open_mainfile(filepath=OUT + "m_geo.blend")
sc = bpy.context.scene
sc.render.engine = "CYCLES"; sc.cycles.device = "CPU"; sc.cycles.samples = 1
sc.render.threads_mode = "FIXED"; sc.render.threads = 3
sc.render.bake.margin = 12
high = bpy.data.objects["BodyHigh"]; low = bpy.data.objects["BodyLow"]
S = 2048

def emit_mat(attr, img):
    m = bpy.data.materials.new("bk_" + attr); nt = m.node_tree
    for x in list(nt.nodes): nt.nodes.remove(x)
    o = nt.nodes.new("ShaderNodeOutputMaterial"); e = nt.nodes.new("ShaderNodeEmission")
    a = nt.nodes.new("ShaderNodeAttribute"); a.attribute_name = attr
    nt.links.new(a.outputs["Color"], e.inputs[0]); nt.links.new(e.outputs[0], o.inputs[0])
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = img; nt.nodes.active = t
    return m
def sel_only(*obs):
    for o in bpy.data.objects: o.select_set(False)
    for o in obs: o.select_set(True)
    bpy.context.view_layer.objects.active = obs[-1]

if not SKIP_BAKE:
    for o in bpy.data.objects:
        if o.type == "MESH" and o not in (high, low): o.hide_render = True
    for attr, name, cs in (("c_base", "body_base", "sRGB"), ("c_emit", "body_emit", "sRGB"), ("c_rough", "body_rough", "Non-Color")):
        img = bpy.data.images.new(name, S, S, alpha=False, float_buffer=False)
        img.colorspace_settings.name = cs
        high.data.materials.clear(); high.data.materials.append(emit_mat(attr, img))
        sel_only(high)
        bpy.ops.object.bake(type="EMIT")
        img.filepath_raw = TEX + name + ".png"; img.file_format = "PNG"; img.save()
        print("baked", name, flush=True)
    # normal: alta -> baixa
    nimg = bpy.data.images.new("body_normal", S, S, alpha=False, float_buffer=False); nimg.colorspace_settings.name = "Non-Color"
    m = bpy.data.materials.new("bk_n"); nt = m.node_tree
    t = nt.nodes.new("ShaderNodeTexImage"); t.image = nimg; nt.nodes.active = t
    low.data.materials.clear(); low.data.materials.append(m)
    high.data.materials.clear(); high.data.materials.append(bpy.data.materials.new("plain"))
    sel_only(high, low)
    sc.render.bake.use_selected_to_active = True; sc.render.bake.cage_extrusion = 0.009; sc.render.bake.max_ray_distance = 0.02
    bpy.ops.object.bake(type="NORMAL", normal_space="TANGENT")
    nimg.filepath_raw = TEX + "body_normal.png"; nimg.file_format = "PNG"; nimg.save()
    # limpa pixels inválidos (raios que erraram em dobras pequenas)
    a = np.asarray(Image.open(TEX + "body_normal.png").convert("RGB")).astype(np.float64) / 255 * 2 - 1
    ln = np.linalg.norm(a, axis=-1); bad = (a[..., 2] < 0.35) | (np.abs(ln - 1) > 0.25)
    a[bad] = (0, 0, 1)
    Image.fromarray(((a * 0.5 + 0.5) * 255 + 0.5).clip(0, 255).astype(np.uint8)).save(TEX + "body_normal.png")
    print("normal bad px", int(bad.sum()))
    print("baked normal", flush=True)
    low.data.materials.clear()

# ================== ATLAS DOS ADEREÇOS ==================
A = 1024
row = np.arange(A); V = 1.0 - (row + 0.5) / A
U = (np.arange(A) + 0.5) / A
UU, VV = np.meshgrid(U, V)
def _h2(ix, iy, seed):
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (seed * 83492791 + 12345)
    h &= 0xFFFFFFFF; h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF; h = h ^ (h >> 16)
    return (h & 0xFFFFFFFF) / 4294967296.0
def pnoise(x, y, px, py, seed=0):
    """value noise periódico: período px em x, py em y (em células)"""
    ix = np.floor(x).astype(np.int64); iy = np.floor(y).astype(np.int64); fx = x - ix; fy = y - iy
    ux = fx * fx * (3 - 2 * fx); uy = fy * fy * (3 - 2 * fy)
    def c(dx, dy): return _h2((ix + dx) % px, (iy + dy) % py, seed)
    return (c(0, 0) * (1 - ux) + c(1, 0) * ux) * (1 - uy) + (c(0, 1) * (1 - ux) + c(1, 1) * ux) * uy
def pfbm(x, y, px, py, oct=4, seed=0):
    s = 0; a = 1; t = 0
    for o in range(oct):
        s = s + a * pnoise(x * 2 ** o, y * 2 ** o, px * 2 ** o, py * 2 ** o, seed + o); t += a; a *= 0.5
    return s / t
base = np.zeros((A, A, 3)); rough = np.zeros((A, A)); hgt = np.zeros((A, A)); emit = np.zeros((A, A, 3))
def region(u0, u1):
    m = (UU >= u0) & (UU < u1); lu = (UU - u0) / (u1 - u0); return m, lu
sm = lambda e0, e1, x: np.clip((x - e0) / (e1 - e0), 0, 1) ** 2 * (3 - 2 * np.clip((x - e0) / (e1 - e0), 0, 1))
# --- casca dos galhos/raízes (u 0..0.4): sulcos verticais entrelaçados ---
m, lu = region(0.0, 0.4)
w = pfbm(lu * 6, VV * 6, 6, 6, 3, 1)
c = lu * 9 + (w - 0.5) * 2.2
f = c - np.floor(c); d = np.minimum(f, 1 - f)
ridge = sm(0.0, 0.22, d)
brk = pfbm(lu * 9, VV * 40, 9, 40, 2, 3)
ridge = ridge * (1 - 0.6 * (1 - sm(0.0, 0.08, np.abs(brk - 0.5))))
fine = pfbm(lu * 40, VV * 80, 40, 80, 3, 4)
hb = ridge * (0.85 + 0.15 * fine)
col = np.array([0.075, 0.050, 0.032]) * (0.75 + 0.5 * pfbm(lu * 4, VV * 8, 4, 8, 3, 5))[..., None]
col = col * (0.25 + 0.75 * hb)[..., None]
col = col + (np.array([0.13, 0.12, 0.10]) - col) * (sm(0.6, 0.75, pfbm(lu * 8, VV * 16, 8, 16, 3, 6)) * hb * 0.4)[..., None]
sap = (1 - sm(0.0, 0.07, d)) * sm(0.62, 0.72, pfbm(lu * 3, VV * 5, 3, 5, 2, 8))
base[m] = col[m]; rough[m] = (0.92 - 0.12 * hb)[m]; hgt[m] = hb[m]
emit[m] = (np.array([0.55, 0.85, 0.12])[None, None, :] * sap[..., None])[m]
# --- cipó (0.4..0.6): fibras torcidas ---
m, lu = region(0.4, 0.6)
tw = np.sin(2 * np.pi * (lu * 4 + VV * 8 + (pfbm(lu * 4, VV * 8, 4, 8, 2, 11) - 0.5) * 0.8))
hv = 0.5 + 0.5 * tw
col = np.array([0.040, 0.052, 0.018]) + (np.array([0.085, 0.065, 0.035]) - np.array([0.040, 0.052, 0.018])) * pfbm(lu * 3, VV * 12, 3, 12, 3, 12)[..., None]
col = col * (0.45 + 0.55 * hv)[..., None]
base[m] = col[m]; rough[m] = (0.75 - 0.1 * hv)[m]; hgt[m] = (hv * 0.6)[m]
# --- fibra trançada (0.6..0.8) ---
m, lu = region(0.6, 0.8)
st = np.sin(2 * np.pi * (lu * 6 + VV * 18)) * 0.5 + 0.5
hair = pfbm(lu * 60, VV * 10, 60, 10, 2, 21)
hf = st * (0.8 + 0.2 * hair)
col = np.array([0.30, 0.22, 0.12]) * (0.5 + 0.5 * hf)[..., None] * (0.8 + 0.3 * pfbm(lu * 4, VV * 8, 4, 8, 2, 22))[..., None]
base[m] = col[m]; rough[m] = 0.9; hgt[m] = (hf * 0.7)[m]
# --- folha (0.8..1.0) ---
m, lu = region(0.8, 1.0)
x = (lu - 0.5) / 0.45; y = VV
ax = np.abs(x)
mid = np.exp(-(x / 0.04) ** 2)
veins = np.exp(-(((y * 9 - ax * 3.2) % 1.0 - 0.5) / 0.07) ** 2) * (ax > 0.05) * (1 - ax)
cell = pfbm(lu * 30, VV * 30, 30, 30, 2, 31)
green = np.array([0.045, 0.085, 0.020]); dry = np.array([0.16, 0.10, 0.035])
dryf = np.clip(sm(0.55, 1.0, ax) * 0.7 + sm(0.6, 0.85, pfbm(lu * 5, VV * 5, 5, 5, 3, 32)) * 0.8 + sm(0.75, 1.0, y) * 0.4, 0, 1)
col = green + (dry - green) * dryf[..., None]
col = col * (0.85 + 0.25 * cell)[..., None]
col = col + (np.array([0.20, 0.17, 0.07]) - col) * (np.clip(mid * 0.8 + veins * 0.35, 0, 1))[..., None]
base[m] = col[m]; rough[m] = (0.55 + 0.3 * dryf)[m]; hgt[m] = (0.5 + 0.35 * mid + 0.15 * veins - 0.05 * cell)[m]
# normal a partir da altura (periódico)
k = 6.0
dx = (np.roll(hgt, -1, 1) - np.roll(hgt, 1, 1)) * 0.5 * k
dy = (np.roll(hgt, 1, 0) - np.roll(hgt, -1, 0)) * 0.5 * k   # linha 0 = topo (v alto)
n = np.stack([-dx, -dy, np.ones_like(dx)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
def to8(a): return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
def srgb(a): return np.where(a <= 0.0031308, a * 12.92, 1.055 * np.power(np.clip(a, 0, 1), 1 / 2.4) - 0.055)
to8(srgb(base)).save(TEX + "atlas_base.png"); to8(rough).save(TEX + "atlas_rough.png")
to8(n * 0.5 + 0.5).save(TEX + "atlas_normal.png"); to8(srgb(emit)).save(TEX + "atlas_emit.png")
print("atlas ok")
if not SKIP_BAKE:
    bpy.data.objects.remove(high, do_unlink=True)
    for o in bpy.data.objects: o.hide_render = False
    for mm in list(bpy.data.materials):
        if mm.name.startswith(("bk_", "plain")): bpy.data.materials.remove(mm)
    bpy.ops.wm.save_as_mainfile(filepath=OUT + "m_tex.blend")
print("OK")
