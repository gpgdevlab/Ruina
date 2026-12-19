arm = bpy.data.objects["Vespera"]
arm.animation_data_create()
for pb in arm.pose.bones: pb.rotation_mode = "QUATERNION"
BN = arm.data.bones
ORDER = [b.name for b in BN]
PAR = {b.name: (b.parent.name if b.parent else None) for b in BN}
R0 = {b.name: b.matrix_local.to_quaternion() for b in BN}
H0 = {b.name: b.head_local.copy() for b in BN}
D0 = {b.name: (b.tail_local - b.head_local).normalized() for b in BN}
REL = {n: (R0[PAR[n]].inverted() @ R0[n]) if PAR[n] else R0[n] for n in ORDER}
L_UA = (H0["lowerarm_l"] - H0["upperarm_l"]).length
L_FA = (H0["hand_l"] - H0["lowerarm_l"]).length
L_TH = (H0["calf_l"] - H0["thigh_l"]).length
L_CF = (H0["foot_l"] - H0["calf_l"]).length
FOLD = 0.40; RIBS = [-4.0, 16.0, 40.0, 70.0]; WLEN = 1.02


def V(f, x, z): return Vector((x, -f, z))
def Qax(ax, deg): return Quaternion(Vector(ax), math.radians(deg))


def ori(a):
    yaw, pitch, roll, twist = (list(a) + [0, 0, 0, 0])[:4]
    return Qax((0, 0, 1), -yaw) @ Qax((1, 0, 0), pitch) @ Qax((0, 1, 0), roll) @ Qax((0, 0, 1), -twist)


def basis_from(d, r):
    d = d.normalized(); r = (r - d * r.dot(d)).normalized(); c = d.cross(r)
    return Matrix((d, r, c)).transposed()


def align(name, d, ref, ref0):
    Q = (basis_from(d, ref) @ basis_from(D0[name], ref0).transposed()).to_quaternion()
    return Q @ R0[name]


def ik2(S, T, L1, L2, pole, ext=0.997):
    v = T - S; dist = v.length
    # trava anatômica (17/12): a junta (cotovelo/joelho) dobra no máximo 150 graus, como num corpo real
    dist = min(max(dist, math.sqrt(L1 * L1 + L2 * L2 - 2 * L1 * L2 * math.cos(math.radians(30))) + 1e-3), (L1 + L2) * ext)
    dv = v.normalized()
    a = (L1 * L1 + dist * dist - L2 * L2) / (2 * dist)
    h = math.sqrt(max(0.0, L1 * L1 - a * a))
    p = pole - dv * pole.dot(dv)
    if p.length < 1e-6: p = Vector((0, 0, 1)) - dv * dv.z
    p.normalize()
    return S + dv * a + p * h, S + dv * dist, p


N0 = {}
for s in "lr":
    u0 = (H0["lowerarm_" + s] - H0["upperarm_" + s]).normalized(); f0 = (H0["hand_" + s] - H0["lowerarm_" + s]).normalized()
    N0["arm_" + s] = u0.cross(f0).normalized()
    t0 = (H0["calf_" + s] - H0["thigh_" + s]).normalized()
    N0["leg_" + s] = Vector((0, -1, 0)).cross(t0).normalized()

Qr = lambda ax, a: Quaternion(ax, math.radians(a))
GRIP = {"fist": {}, "open": {}, "claw": {}, "fan": {}}
for s in "lr":
    for i, f in enumerate(("index", "middle", "ring", "pinky")):
        for k, a in ((1, 75), (2, 95), (3, 60)):
            GRIP["fist"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), a)
            GRIP["open"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (8, 6, 4)[k - 1])          # mão em lâmina
            GRIP["claw"][f"{f}_0{k}_{s}"] = Qr((1, 0, 0), (25, 40, 30)[k - 1])
            GRIP["fan"][f"{f}_0{k}_{s}"] = Qr((0, 0, 1), (-12 + 8 * i) * (1 if s == "l" else -1) if k == 1 else 0) @ Qr((1, 0, 0), 5)
    for g, vals in (("fist", (30, 30, 40)), ("open", (5, 10, 10)), ("claw", (10, 20, 20)), ("fan", (-10, 0, 0))):
        for k, a in enumerate(vals):
            GRIP[g][f"thumb_0{k + 1}_{s}"] = Qr((1, 0, 0), a)

# ---------------- asas: referenciais em repouso
WREST = {}
for s, sx in (("l", 1), ("r", -1)):
    ax = D0["wing_root_" + s]
    rib1 = D0["wing_rib3_" + s]
    outv = (rib1 - ax * rib1.dot(ax)).normalized()
    nrm = ax.cross(outv).normalized()
    A = Vector((sx * 0.52, 0.42, 0.74)).normalized()                 # eixo aberto: fora, trás, cima
    O = Vector((sx * 0.10, 0.80, -0.55)); O = (O - A * O.dot(A)).normalized()   # posterior para trás/baixo
    Qopen = (basis_from(A, O) @ basis_from(ax, outv).transposed()).to_quaternion()
    WREST[s] = dict(ax=ax, outv=outv, nrm=nrm, sx=sx, Qopen=Qopen, spin=ax.cross(outv).normalized())


