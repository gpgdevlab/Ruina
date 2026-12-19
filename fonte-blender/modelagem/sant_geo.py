"""Geometria procedural compartilhada (ruínas e adereços): blocos gastos, colunas caneladas, cristais, hera."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise

def _arredonda(bm, b=0.08):
    lay = bm.verts.layers.float_vector.get("dir") or bm.verts.layers.float_vector.new("dir")
    for v in bm.verts:
        p = v.co.copy()
        q = Vector((max(-0.5 + b, min(0.5 - b, p.x)), max(-0.5 + b, min(0.5 - b, p.y)), max(-0.5 + b, min(0.5 - b, p.z))))
        n = p - q
        if n.length > 1e-6: v.co = q + n.normalized() * b
        v[lay] = n.normalized() if n.length > 1e-6 else Vector((0, 0, 1))

def bloco_bm(cuts=4, b=0.08):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.subdivide_edges(bm, edges=bm.edges[:], cuts=cuts, use_grid_fill=True)
    _arredonda(bm, b)
    return bm

def desgasta(bm, amp, seed, freq=6.0, lasca=0.35):
    off = Vector((seed * 1.37, seed * 2.11, seed * 0.73))
    lay = bm.verts.layers.float_vector.get("dir")
    for v in bm.verts:
        d = Vector(v[lay]) if lay else v.co.normalized()
        n1 = noise.noise(v.co * freq + off)
        n2 = max(0.0, noise.noise(v.co * freq * 0.45 + off + Vector((4, 4, 4))) - lasca)
        v.co -= d * (amp * 0.4 * n1 + amp * 3.0 * n2)

def bloco(dest, size, loc, rot=(0, 0, 0), seed=0, amp=0.02, cuts=4, b=0.06):
    bm = bloco_bm(cuts, b / max(1e-3, min(size)))
    for v in bm.verts: v.co = Vector((v.co.x * size[0], v.co.y * size[1], v.co.z * size[2]))
    desgasta(bm, amp, seed, 6.0 / max(0.3, min(size)) * 0.6)
    M = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot[2], 4, "Z") @ Matrix.Rotation(rot[1], 4, "Y") @ Matrix.Rotation(rot[0], 4, "X")
    for v in bm.verts: v.co = M @ v.co
    _merge(dest, bm)

def hexa(dest, corners, seed=0, amp=0.02, cuts=4, b=0.07):
    """Bloco de 8 cantos (ordem: x0y0z0, x1y0z0, x0y1z0, x1y1z0, x0y0z1, x1y0z1, x0y1z1, x1y1z1)."""
    bm = bloco_bm(cuts, b)
    desgasta(bm, amp / 0.5, seed, 3.0)
    C = [Vector(c) for c in corners]
    for v in bm.verts:
        u, w, t = v.co.x + 0.5, v.co.y + 0.5, v.co.z + 0.5
        a = C[0].lerp(C[1], u); bb = C[2].lerp(C[3], u); c = C[4].lerp(C[5], u); d = C[6].lerp(C[7], u)
        v.co = a.lerp(bb, w).lerp(c.lerp(d, w), t)
    _merge(dest, bm)

def _merge(dest, bm):
    me = bpy.data.meshes.new("tmp"); bm.to_mesh(me); bm.free(); dest.from_mesh(me); bpy.data.meshes.remove(me)

def lathe(dest, prof, seg=24, M=Matrix(), flutes=0, fdepth=0.0, seed=0):
    rings = []
    off = Vector((seed, seed * 2, 0))
    for r, z, fl in prof:
        ring = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = r
            if fl and flutes: rr -= fdepth * max(0.0, math.cos(a * flutes)) ** 0.6
            p = Vector((rr * math.cos(a), rr * math.sin(a), z))
            p += p.normalized() * 0.0
            ring.append(p)
        rings.append(ring)
    bm = bmesh.new()
    vr = [[bm.verts.new(M @ p) for p in ring] for ring in rings]
    for a, b in zip(vr, vr[1:]):
        for i in range(seg):
            j = (i + 1) % seg; bm.faces.new((a[i], a[j], b[j], b[i]))
    bm.faces.new(list(reversed(vr[0]))); bm.faces.new(vr[-1])
    for v in bm.verts:
        v.co += Vector((noise.noise(v.co * 7 + off), noise.noise(v.co * 7 + off + Vector((3, 0, 0))), 0)) * 0.012
    _merge(dest, bm)

def coluna(dest, x, y, altura, r=0.42, quebrada=True, seed=0, capitel=True):
    rnd = random.Random(seed)
    M0 = Matrix.Translation((x, y, 0))
    # base (plinto + toro)
    bloco(dest, (r * 2.7, r * 2.7, 0.28), (x, y, 0.14), seed=seed, amp=0.015)
    lathe(dest, [(r * 1.25, 0.28, 0), (r * 1.3, 0.36, 0), (r * 1.2, 0.46, 0), (r * 1.05, 0.5, 0)], 28, M0, seed=seed)
    z = 0.5; k = 0
    topo = altura - (0.0 if quebrada else 0.75)
    while z < topo - 0.05:
        h = min(rnd.uniform(0.75, 1.0), topo - z)
        ultimo = z + h >= topo - 0.05
        prof = []
        n = 6
        for i in range(n + 1):
            t = i / n; zz = z + 0.015 + t * (h - 0.03)
            rr = r * (1 - 0.12 * zz / max(altura, 1)) 
            prof.append((rr, zz, 1))
        Mr = M0 @ Matrix.Translation((rnd.uniform(-0.015, 0.015), rnd.uniform(-0.015, 0.015), 0)) @ Matrix.Rotation(rnd.uniform(-0.05, 0.05), 4, "Z")
        if ultimo and quebrada:
            # topo partido: anel de cima recortado com ruído
            bm = bmesh.new(); seg = 32
            rings = []
            for i in range(n + 1):
                rr, zz, _ = prof[i]; ring = []
                for j in range(seg):
                    a = 2 * math.pi * j / seg
                    rq = rr - 0.035 * max(0.0, math.cos(a * 16)) ** 0.6
                    zq = zz
                    if i >= n - 2:
                        cut = 0.35 * h * (0.5 + 0.5 * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, seed))))
                        zq = zz - cut * (i - (n - 2)) / 2
                    ring.append(bm.verts.new(Mr @ Vector((rq * math.cos(a), rq * math.sin(a), zq))))
                rings.append(ring)
            for a_, b_ in zip(rings, rings[1:]):
                for j in range(seg):
                    jj = (j + 1) % seg; bm.faces.new((a_[j], a_[jj], b_[jj], b_[j]))
            bm.faces.new(list(reversed(rings[0])))
            c = bm.verts.new(Mr @ Vector((0, 0, prof[-1][1] - 0.3 * h)))
            for j in range(seg):
                jj = (j + 1) % seg; bm.faces.new((rings[-1][j], rings[-1][jj], c))
            for v in bm.verts:
                v.co += Vector((noise.noise(v.co * 9), noise.noise(v.co * 9 + Vector((2, 2, 2))), noise.noise(v.co * 9 + Vector((5, 1, 1))))) * 0.02
            _merge(dest, bm)
        else:
            lathe(dest, prof, 32, Mr, flutes=16, fdepth=0.035, seed=seed + k)
        z += h; k += 1
    if not quebrada and capitel:
        lathe(dest, [(r * 0.9, topo, 0), (r * 0.95, topo + 0.08, 0), (r * 1.35, topo + 0.32, 0), (r * 1.45, topo + 0.42, 0)], 28, M0, seed=seed)
        bloco(dest, (r * 3.2, r * 3.2, 0.3), (x, y, topo + 0.57), seed=seed + 7, amp=0.015)
    return altura

def cristal(dest, base, n, alt, raio, seed, abertura=0.55):
    rnd = random.Random(seed)
    for i in range(n):
        h = alt * rnd.uniform(0.35, 1.0) * (1.0 if i == 0 else 0.8)
        r = raio * rnd.uniform(0.45, 1.0) * (h / alt) ** 0.5
        ax = Vector((rnd.uniform(-1, 1) * abertura, rnd.uniform(-1, 1) * abertura * 0.7, 1.0)).normalized() if i else Vector((rnd.uniform(-0.15, 0.15), 0, 1)).normalized()
        q = ax.to_track_quat("Z", "Y")
        M = Matrix.Translation(Vector(base) + Vector((rnd.uniform(-raio, raio), rnd.uniform(-raio, raio) * 0.6, -0.15))) @ q.to_matrix().to_4x4() @ Matrix.Rotation(rnd.uniform(0, 6), 4, "Z")
        bm = bmesh.new(); seg = 6
        rads = [r * rnd.uniform(0.8, 1.2) for _ in range(seg)]
        hc = h * rnd.uniform(0.68, 0.8)
        anel = lambda z, s: [bm.verts.new(M @ Vector((rads[j] * s * math.cos(j * math.pi / 3), rads[j] * s * math.sin(j * math.pi / 3), z))) for j in range(seg)]
        a0 = anel(0, 0.85); a1 = anel(hc * 0.5, 1.0); a2 = anel(hc, 0.93)
        tip = bm.verts.new(M @ Vector((r * rnd.uniform(-0.2, 0.2), r * rnd.uniform(-0.2, 0.2), h)))
        for A, B in ((a0, a1), (a1, a2)):
            for j in range(seg):
                jj = (j + 1) % seg; bm.faces.new((A[j], A[jj], B[jj], B[j]))
        for j in range(seg):
            jj = (j + 1) % seg; bm.faces.new((a2[j], a2[jj], tip))
        bm.faces.new(list(reversed(a0)))
        _merge(dest, bm)

def hera_pendurada(folhas, ramos, origem, comp, seed, lado=Vector((0, -1, 0)), dens=9):
    """Ramo caindo de 'origem' com folhas; acrescenta nas bmeshes folhas/ramos."""
    rnd = random.Random(seed)
    p = Vector(origem); pts = [p.copy()]
    passo = 0.08
    for i in range(int(comp / passo)):
        p = p + Vector((noise.noise(p * 2 + Vector((seed, 0, 0))) * 0.03, lado.y * 0.004, -passo))
        pts.append(p.copy())
    # ramo (tubo de 4 lados)
    prev = None
    for i, q in enumerate(pts):
        rr = 0.012 * (1 - i / len(pts)) + 0.004
        ring = [ramos.verts.new(q + Vector((math.cos(a) * rr, math.sin(a) * rr, 0))) for a in (0, 1.57, 3.14, 4.71)]
        if prev:
            for j in range(4):
                jj = (j + 1) % 4; ramos.faces.new((prev[j], prev[jj], ring[jj], ring[j]))
        prev = ring
    for i, q in enumerate(pts):
        for k in range(rnd.randint(1, 3) if rnd.random() < dens / 10 else 0):
            folha(folhas, q + Vector((rnd.uniform(-0.06, 0.06), rnd.uniform(-0.06, 0.02), rnd.uniform(-0.04, 0.04))), rnd.uniform(0.05, 0.09) * (1.2 - 0.5 * i / len(pts)), rnd)

def folha(bm, c, s, rnd):
    # folha de hera: losango de 3 pontas curvado
    n = Vector((rnd.uniform(-0.6, 0.6), -1.0, rnd.uniform(-0.2, 0.8))).normalized()
    q = n.to_track_quat("Z", "Y"); R = q.to_matrix() @ Matrix.Rotation(rnd.uniform(0, 6.28), 3, "Z")
    pts = [(0, -0.6), (0.55, -0.1), (0.75, 0.3), (0.3, 0.25), (0, 0.85), (-0.3, 0.25), (-0.75, 0.3), (-0.55, -0.1)]
    cen = bm.verts.new(Vector(c) + R @ Vector((0, 0, 0.08 * s)))
    vs = [bm.verts.new(Vector(c) + R @ Vector((x * s, y * s, -0.15 * s * (x * x)))) for x, y in pts]
    for j in range(len(vs)):
        bm.faces.new((cen, vs[j], vs[(j + 1) % len(vs)]))

def hera_parede(folhas, ramos, x0, z0, y, alt, seed, larg=0.6):
    """Hera subindo numa face voltada pra câmera (plano y), espalhando lateralmente."""
    rnd = random.Random(seed)
    for k in range(4):
        p = Vector((x0 + rnd.uniform(-larg, larg) * 0.3, y, z0))
        for i in range(int(alt / 0.07)):
            p = p + Vector((noise.noise(p * 1.5 + Vector((seed + k, 0, 0))) * 0.06, 0, 0.07))
            if rnd.random() < 0.85:
                folha(folhas, p + Vector((rnd.uniform(-0.12, 0.12), -0.02, rnd.uniform(-0.05, 0.05))), rnd.uniform(0.05, 0.085), rnd)
