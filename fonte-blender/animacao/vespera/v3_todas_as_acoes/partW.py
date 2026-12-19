

WING_YAW_FOLLOW = 0.35      # a asa acompanha só 35% do giro do tronco em torno da vertical (não vira de frente/de lado)


def _ss(t):
    t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)


def wing_rot(s, P, Rm, Hm):
    """rotações (espaço do armature) da raiz e das costelas da asa s. 'wing' 0 = dobrada nas costas, 1 = aberta."""
    w = WREST[s]; a = max(0.0, min(1.2, P.get("wing", 0.0))); wrap = P.get("wwrap", 0.0)
    Dc = Rm["spine_03"] @ R0["spine_03"].inverted()
    tw = Quaternion((Dc.w, 0.0, 0.0, Dc.z)); tw.normalize()          # giro em torno da vertical
    swing = Dc @ tw.inverted()
    Dw = swing @ Quaternion().slerp(tw, WING_YAW_FOLLOW)
    Qw = Quaternion().slerp(w["Qopen"], min(a, 1.0))
    if wrap:
        Qw = Qax((0, 0, 1), -w["sx"] * 115 * wrap) @ Qw
    Ratt = Dw @ Qw
    d = Ratt @ w["ax"]
    back = Dw @ Vector((0, 1, 0)); back.z = 0
    back = back.normalized() if back.length > 1e-4 else Vector((0, 1, 0))
    g = 0.55 * (1.0 - _ss(a / 0.55)) * (1 - wrap)                     # gravidade contínua (sem degrau)
    if g > 0:
        dg = (Vector((0, 0, -1)) + back * 0.20).normalized()
        Rg = d.rotation_difference(dg)
        Ratt = Quaternion().slerp(Rg, g) @ Ratt
        d = Ratt @ w["ax"]
    hz = Hm["wing_root_" + s].z if "wing_root_" + s in Hm else None
    if hz is not None:
        need = 0.10
        if hz + d.z * WLEN < need:
            kax = back.cross(Vector((0, 0, 1))).normalized()
            lo, hi = 0.0, 150.0
            for _ in range(22):
                mid = (lo + hi) / 2
                dd = Quaternion(kax, math.radians(mid)) @ d
                if hz + dd.z * WLEN < need: lo = mid
                else: hi = mid
            Ratt = Quaternion(kax, math.radians(hi)) @ Ratt
    out = {"wing_root_" + s: Ratt @ R0["wing_root_" + s]}
    for k, ph in enumerate(RIBS):
        spread = math.radians(ph * (1 - FOLD) * min(a, 1.0) + P.get("wfan", 0.0) * ph / 70.0)
        out["wing_rib%d_%s" % (k, s)] = Ratt @ Quaternion(w["spin"], spread) @ R0["wing_rib%d_%s" % (k, s)]
    return out


