"""Comprueba la superficie deformada del antebrazo y de la mano contra cuerpo y pantalón."""

import numpy as np
from scipy.spatial import cKDTree


def deform(mesh, pal):
    p = mesh["p"]
    joints = mesh["j"]
    w = mesh["w"]
    q, d = pal[:, joints, :]
    signs = np.where((q * q[:, :1]).sum(-1) < 0, -1.0, 1.0) * w
    q = (q * signs[:, :, None]).sum(1)
    d = (d * signs[:, :, None]).sum(1)
    norm = np.linalg.norm(q, axis=1, keepdims=True)
    q /= norm
    d /= norm
    v = q[:, :3]
    u = q[:, 3:]
    rotated = p + 2 * np.cross(v, np.cross(v, p) + u * p)
    return rotated + 2 * (u * d[:, :3] - d[:, 3:] * v + np.cross(v, d[:, :3]))


def segments_hit(a, b):
    # Separating-axis test via all six segment–triangle queries.
    e1 = b[:, 1] - b[:, 0]
    e2 = b[:, 2] - b[:, 0]
    hit = np.zeros(len(a), dtype=bool)
    for i in range(3):
        edge = a[:, (i + 1) % 3] - a[:, i]
        h = np.cross(edge, e2)
        det = (e1 * h).sum(1)
        inv = np.divide(1.0, det, out=np.zeros_like(det), where=np.abs(det) > 1e-13)
        s = a[:, i] - b[:, 0]
        u = (s * h).sum(1) * inv
        t = np.cross(s, e1)
        v = (edge * t).sum(1) * inv
        f = (e2 * t).sum(1) * inv
        hit |= (u >= 0) & (v >= 0) & (u + v <= 1) & (f >= 0) & (f <= 1) & (inv != 0)
    return hit


def intersect(a, b):
    # Las esferas circunscritas y AABB sólo descartan pares imposibles.
    ca = a.mean(1)
    cb = b.mean(1)
    ra = np.linalg.norm(a - ca[:, None], axis=2).max(1)
    rb = np.linalg.norm(b - cb[:, None], axis=2).max(1)
    nearby = cKDTree(cb).query_ball_point(ca, ra + rb.max())
    lens = np.fromiter(map(len, nearby), dtype=int)
    if not lens.sum():
        return 0
    i = np.repeat(np.arange(len(a)), lens)
    j = np.concatenate([x for x in nearby if len(x)])
    overlap = (a.min(1)[i] <= b.max(1)[j]).all(1) & (b.min(1)[j] <= a.max(1)[i]).all(1)
    i, j = i[overlap], j[overlap]
    return np.count_nonzero(segments_hit(a[i], b[j]) | segments_hit(b[j], a[i]))


def masks(mesh, side):
    names = mesh["names"]
    primary = names[mesh["j"][:, 0]]
    triangles = mesh["idx"].reshape(-1, 3)
    distal = np.array(
        [
            n.endswith(side)
            and not n.startswith(
                (
                    "Muslo",
                    "Rótula",
                    "Pierna",
                    "Pie",
                    "Metatarso",
                    "Clavícula",
                    "Escápula",
                    "Brazo",
                )
            )
            for n in primary
        ]
    )
    body = np.array(
        [
            n.split(".")[0]
            in ("Tórax", "Dorsal", "Pelvis", "Lumbar", "Muslo", "Pierna", "Rótula")
            for n in primary
        ]
    ) | mesh["cloth"].astype(bool)
    return triangles[distal[triangles].all(1)], triangles[body[triangles].all(1)]
