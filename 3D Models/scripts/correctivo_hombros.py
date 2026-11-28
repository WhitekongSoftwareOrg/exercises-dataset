"""Compensa el estiramiento de la axila en la postura de brazos elevados."""

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import splu
from scipy.spatial.transform import Rotation

from contacto_brazos import deform


def corregir(mesh, palette, *, corregir_brazos=False):
    # Soldar las costuras UV durante el ajuste. Mantener los anclajes del
    # esternón, cuello, antebrazo y mano en su posición animada.
    p, first, lookup = np.unique(
        mesh["p"], axis=0, return_index=True, return_inverse=True
    )
    triangles = lookup[mesh["idx"].reshape(-1, 3)]
    x, _, z = p.T
    active = (
        (abs(x) > 0.112)
        & (abs(x) < 0.392)
        & (z > 0.19)
        & (z < 0.65)
        & (~mesh["cloth"][first].astype(bool))
    )
    if corregir_brazos:
        # Fijar los dedos en el punto de contacto con la barra o el suelo.
        active = (
            (abs(x) > 0.23) & (z > -0.024) & (z < 0.52) & (mesh["cloth"][first] == 0)
        )
    tris = triangles[active[triangles].any(1)]
    edges = np.unique(
        np.sort(
            np.concatenate([tris[:, [0, 1]], tris[:, [1, 2]], tris[:, [2, 0]]]), axis=1
        ),
        axis=0,
    )
    nodes, local = np.unique(edges, return_inverse=True)
    a, b = local.reshape(-1, 2).T
    initial = deform(mesh, palette)[first]
    target = initial[nodes]
    rest = p[nodes].astype(float)
    dist = np.linalg.norm(rest[a] - rest[b], axis=1)
    # Regularización local/global por longitudes de arista, conservando
    # la dirección y el relieve locales de cada triángulo en la postura.
    weights = 1 / np.maximum(0.006, dist)
    anchor = np.where(active[nodes], 0.004, 1000.0) * np.bincount(
        np.r_[a, b], weights=np.r_[weights, weights], minlength=len(nodes)
    )
    lap = coo_matrix(
        (
            np.r_[weights, weights, -weights, -weights],
            (np.r_[a, b, a, b], np.r_[a, b, b, a]),
        ),
        shape=(len(nodes), len(nodes)),
    ).tocsc()
    solve = splu(lap + diags(anchor, format="csc")).solve
    solved = target.copy()
    for _ in range(22):
        delta = solved[a] - solved[b]
        direction = delta / np.maximum(
            1e-8, np.linalg.norm(delta, axis=1, keepdims=True)
        )
        dif = direction * (weights * dist)[:, None]
        rhs = anchor[:, None] * target
        np.add.at(rhs, a, dif)
        np.add.at(rhs, b, -dif)
        solved = solve(rhs)
    correction = np.zeros_like(initial)
    correction[nodes] = solved - target
    correction[~active] = 0.0
    # Volver al espacio de reposo de cada vértice usando la rotación rígida
    # interpolada que utiliza el shader de cuaterniones duales.
    qs = palette[0, mesh["j"]]
    weights = mesh["w"] * np.where((qs * qs[:, :1]).sum(-1) < 0, -1, 1)
    local_rot = Rotation.from_quat((qs * weights[:, :, None]).sum(1))
    corrected = mesh["p"] + local_rot.inv().apply(correction[lookup])
    normal = np.zeros_like(initial)
    surface = initial + correction
    a, b, c = surface[triangles].transpose(1, 0, 2)
    face = np.cross(b - a, c - a)
    for column in triangles.T:
        np.add.at(normal, column, face)
    normal /= np.maximum(1e-9, np.linalg.norm(normal, axis=1, keepdims=True))
    result_norm = mesh["n"].copy()
    keep = active[lookup]
    result_norm[keep] = local_rot[keep].inv().apply(normal[lookup[keep]])
    return dict(mesh, p=corrected.astype("f"), n=result_norm), keep
