"""Vessra v4 (19/12): poses da v3 (aprovadas) + os 4 chutes refeitos (v4_kicks.py)."""
import v3_poses as P3, v4_kicks as K4
from v3_poses import G, CR, TUCK, walk_extra


def moves(h):
    M = P3.moves(h)
    return K4.apply(M, h, G, CR, TUCK)
