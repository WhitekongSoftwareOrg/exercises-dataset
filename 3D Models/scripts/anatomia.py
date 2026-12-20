"""Malla de revisión. Las falanges ocupan los canales libres 46–63 del visor."""

import numpy as np
from movimiento import Z
from scipy.spatial.transform import Rotation as R


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def pelvis(v, f):
    from scipy import sparse
    from scipy.sparse.csgraph import connected_components

    # Soldadura virtual de costuras UV para separar por conectividad los brazos del tronco.
    points, index = np.unique(v[:, :3].round(5), axis=0, return_inverse=True)
    edges = index[f].reshape(-1, 3)[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2)

    def graph(pairs):
        return sparse.csr_matrix(
            (np.ones(len(pairs)), pairs.T), shape=(len(points),) * 2
        )

    _, labels = connected_components(
        graph(edges[(points[edges, 2] < 1.36).all(1)]), directed=False
    )
    central = labels[index] == labels[np.argmin(points[:, 2])]

    x, y, z = v[:, :3].T
    # Subir el pliegue interior sin abrir costuras en el pantalón.
    a = abs(x)
    lift = (
        (1 - smooth(0.002, 0.061, a))
        * smooth(0.81, 0.928, z)
        * (1 - smooth(0.93, 1.052, z))
    )
    z += 0.043 * lift
    x += np.sign(x) * 0.006 * lift * (1 - smooth(0.91, 0.967, z))
    # Ningún muslo puede tirar del otro, ni el brazo de las costillas.
    w = np.zeros((len(v), 38))
    np.add.at(w, (np.arange(len(v))[:, None], v[:, 9:13].astype(int)), v[:, 13:])
    for s, k in [(1, 28), (-1, 33)]:
        side = x * s
        other = 33 if s == 1 else 28
        lower = (side > 0) & (z < 0.915)
        for extra in range(3):
            w[lower, k + extra] += w[lower, other + extra]
            w[lower, other + extra] = 0
        wrong = (side < 0) & (z >= 0.915) | (z > 1.174)
        w[wrong, 0] += w[wrong, k]
        w[wrong, k] = 0
        region = central & (side >= 0) & (z > 0.65) & (z < 1.173)
        # La transición entre el muslo y la pelvis se estrecha en la entrepierna.
        start = 0.839 + 0.10 * smooth(0.0, 0.153, a)
        end = 1.080 + 0.048 * smooth(0.0, 0.153, a)
        influence = 1 - smooth(start, end, z)
        influence *= 1 - (1 - smooth(0.0, 0.082, a)) * smooth(0.864, 0.972, z)
        w[region, :] = 0
        transition = 1 - 0.014 * (1 - smooth(0.65, 0.716, z))
        influence *= transition
        w[region, k + 1] = 1 - transition[region]
        w[region, k] = influence[region]
        w[region, 0] = transition[region] - influence[region]
        waist = central & (z >= 1.12) & (z < 1.29)
        t = smooth(1.122, 1.245, z)
        w[waist] = 0
        w[waist, 0] = 1 - t[waist]
        w[waist, 1] = t[waist]
    for k in (8, 18):
        torso = (central | (a < 0.14)) & (z < 1.446) & (z > 1.27)
        t = 1 - smooth(1.33, 1.446, z) * smooth(0.085, 0.174, a)
        transfer = w[torso, k : k + 3] * t[torso, None]
        w[torso, k : k + 3] -= transfer
        w[torso, 2] += transfer.sum(1)
    for s, k in [(1, 9), (-1, 19)]:
        arm = (~central) & (x * s > 0.145) & (z < 1.36)
        w[arm] = 0
        elbow = smooth(1.195, 1.336, z - 0.35 * (x * s - 0.267))
        w[arm, k] = elbow[arm]
        w[arm, k + 1] = 1 - elbow[arm]
    # Atenuar el gradiente de las influencias alrededor del pliegue y de la axila.
    adj = graph(edges)
    adj = adj + adj.T
    adj = sparse.diags(1 / np.maximum(np.asarray(adj.sum(axis=1)).ravel(), 1)) @ adj
    shared = np.zeros((len(points), 38))
    np.add.at(shared, index, w)
    shared /= np.bincount(index)[:, None]
    blend = (
        smooth(0.80, 0.92, points[:, 2]) * (1 - smooth(1.426, 1.52, points[:, 2]))
    )[:, None]
    for _ in range(6):
        shared += 0.64 * blend * (adj @ shared - shared)
    # Difusión sobre la superficie de los shorts con frontera en la costura central.
    dist = np.linalg.norm(points[edges[:, 0]] - points[edges[:, 1]], axis=1)
    g = sparse.csr_matrix(
        (1 / np.maximum(dist, 0.004) ** 2, edges.T), shape=(len(points),) * 2
    )
    g = g + g.T
    g = sparse.diags(1 / np.maximum(np.asarray(g.sum(axis=1)).ravel(), 1)) @ g
    mask = (points[:, 2] > 0.69) & (points[:, 2] < 1.16) & (abs(points[:, 0]) < 0.24)
    legs = shared[:, [28, 33]].copy()
    center = points[:, 0]
    for _ in range(110):
        legs[mask] += 0.78 * ((g @ legs)[mask] - legs[mask])
        legs[center <= 0, 0] = 0
        legs[center >= 0, 1] = 0
    shared[mask, 0] += shared[mask, 28] + shared[mask, 33] - legs[mask].sum(1)
    shared[mask, 28] = legs[mask, 0]
    shared[mask, 33] = legs[mask, 1]
    shared = np.maximum(shared, 0)
    w = shared[index]
    for k, s in [(28, 1), (33, -1)]:
        wrong = x * s < 0
        w[wrong, 0] += w[wrong, k]
        w[wrong, k] = 0
    ids = np.argsort(-w, axis=1)[:, :4]
    weights = np.take_along_axis(w, ids, axis=1)
    v[:, 9:13] = ids
    v[:, 13:] = weights / weights.sum(1, keepdims=True)
    return v


def fingers(s):
    k = 11 if s == 1 else 21
    extra = 46 if s == 1 else 55
    # Índice, medio, anular, meñique, pulgar. Distancias en metros desde la muñeca.
    for i, (y, z, length, radius, bone) in enumerate(
        [
            (-0.032, 0.087, 0.084, 0.0109, extra),
            (-0.010, 0.09, 0.092, 0.0112, k + 1),
            (0.012, 0.086, 0.084, 0.0106, extra + 3),
            (0.032, 0.077, 0.068, 0.0093, extra + 6),
            (-0.027, 0.029, 0.084, 0.014, k + 4),
        ]
    ):
        yield (
            i,
            np.array([-0.011 * s if i == 4 else 0.001 * s, y, -z]),
            length,
            radius,
            bone,
        )


def hands(j, v, f):
    # La mano original se une bajo la muñequera. Sustituir solo la parte distal.
    x, y, z = v[:, :3].T
    cut = (abs(x) > 0.31) & (z < 1.021)
    faces = f.reshape(-1, 3)
    faces = faces[~cut[faces].any(1)]
    keep, indices = np.unique(faces.ravel(), return_inverse=True)
    body = v[keep].copy()
    for s, k in [(1, 10), (-1, 20)]:
        mask = (s * body[:, 0] > 0.31) & (body[:, 2] < 1.09)
        body[mask, 9:] = [k, 0, 0, 0, 1, 0, 0, 0]
    parts = [body]
    triangles = [indices.astype("u4")]

    def surface(center, rings, weights, mat=16, sides=16):
        # Perfil elíptico con normales calculadas en la superficie de reposo.
        phi = np.arange(sides) * 2 * np.pi / sides
        p = np.array(
            [
                np.stack(
                    [cx + rx * np.cos(phi), cy + ry * np.sin(phi), np.full(sides, -d)],
                    axis=1,
                )
                for d, cx, cy, rx, ry in rings
            ]
        )
        normals = np.cross(np.gradient(p, axis=0), np.roll(p, -1, 1) - np.roll(p, 1, 1))
        normals /= np.maximum(np.linalg.norm(normals, axis=2, keepdims=True), 1e-10)
        data = np.zeros((len(p), sides, 17), "f")
        data[:, :, :3] = center + p
        data[:, :, 3:6] = normals
        data[:, :, 6:9] = [0.954477, 0.688092, mat]
        for i, (a, b, t) in enumerate(weights):
            data[i, :, 9:11] = [a, b]
            data[i, :, 13:15] = [1 - t, t]
        a = np.arange(len(p) * sides).reshape(-1, sides)[:-1].ravel()
        b = np.roll(a.reshape(-1, sides), -1, axis=1).ravel()
        triangles.append(
            (
                np.column_stack([a, a + sides, b, b, a + sides, b + sides]).ravel()
                + sum(map(len, parts))
            ).astype("u4")
        )
        parts.append(data.reshape(-1, 17))

    for s, k in [(1, 11), (-1, 21)]:
        # Puño textil y palma con eminencia tenar.
        cuff = [
            (-0.053, 0.040),
            (-0.048, 0.046),
            (-0.006, 0.046),
            (0.002, 0.042),
            (0.005, 0.032),
            (0.006, 0.001),
        ]
        surface(
            j[k],
            [(d, s * d * 0.4, -d * 0.13, r, r) for d, r in cuff],
            [(k - 1, k, 0)] * len(cuff),
            12,
        )
        palm = [
            (-0.021, 0.001, 0.001),
            (-0.01, 0.026, 0.031),
            (0.009, 0.029, 0.035),
            (0.028, 0.028, 0.041),
            (0.052, 0.026, 0.047),
            (0.074, 0.022, 0.045),
            (0.085, 0.018, 0.041),
            (0.095, 0.012, 0.033),
            (0.099, 0.001, 0.001),
        ]
        surface(
            j[k],
            [(d, 0, 0, a, b) for d, a, b in palm],
            [(k - 1, k, smooth(-0.018, 0.013, d)) for d, _, _ in palm],
        )
        for i, base, length, radius, bone in fingers(s):
            rings = []
            weights = []
            for h, width in [
                (-0.14, 0.3),
                (-0.075, 0.91),
                (0, 1.07),
                (0.13, 1.02),
                (0.33, 0.90),
                (0.43, 0.97),
                (0.53, 0.91),
                (0.66, 0.83),
                (0.73, 0.88),
                (0.82, 0.84),
                (0.91, 0.79),
                (0.96, 0.62),
                (0.992, 0.32),
                (1, 0.015),
            ]:
                rings.append((h * length, 0, 0, radius * width, radius * width * 0.94))
                if h < 0.22:
                    weights.append((k, bone, smooth(-0.115, 0.11, h)))
                elif h < 0.58:
                    weights.append((bone, bone + 1, smooth(0.33, 0.53, h)))
                else:
                    weights.append((bone + 1, bone + 2, smooth(0.65, 0.83, h)))
            surface(j[k] + base, rings, weights, sides=12)
    return np.vstack(parts), np.concatenate(triangles)


def revised(model):
    j, v, f, atlas = model
    v, f = hands(j, pelvis(v.copy(), f), f)
    return j, v, f, atlas


def articulate(p, s, flex):
    k = 11 if s == 1 else 21
    for i, base, length, _, bone in fingers(s):
        origin = p.j[k] + base
        pos = p.at(k) + p.r[k].apply(base)
        if i == 4 and flex < 0.06:
            angles = [(43, -2), (20, -6), (8, -2)]
        elif i == 4:
            angles = [
                (39 - 25 * flex, 24 + 33 * flex),
                (44 - 58 * flex, 24 + 48 * flex),
                (32 - 72 * flex, 18 + 61 * flex),
            ]
        else:
            rest = np.array([5, 12, 16]) + i * np.array([3, 5, 6])
            if flex < 0.06:
                rest = rest * 0.27
            closed = np.array([49, 118, 166]) + i * np.array([3, 3, 2])
            angles = zip(
                (i - 1.5) * np.array([3, 4, 4]) * (1 - flex),
                rest * (1 - flex) + closed * flex,
            )
        for h, (spread, bend) in enumerate(angles):
            r = p.r[k] * R.from_euler(
                "yx", [s * bend, spread if i != 4 else -spread], degrees=True
            )
            p.r[bone + h] = r
            p.t[bone + h] = pos - r.apply(origin)
            delta = -Z * length * (0.43, 0.30, 0.27)[h]
            pos = pos + r.apply(delta)
            origin = origin + delta
