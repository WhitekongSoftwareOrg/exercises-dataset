"""Empaqueta una sola vez las matrices de reposo, superficies y pesos existentes de 3D Models."""

import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree


def normals(points, faces):
    a, b, c = points[faces].transpose(1, 0, 2)
    area = np.cross(b - a, c - a)
    n = np.zeros_like(points)
    for corners in faces.T:
        np.add.at(n, corners, area)
    return n / np.maximum(1e-8, np.linalg.norm(n, axis=1, keepdims=True))


def thigh_surface(p, f, uv, weights, lower):
    # Dejar piel real por encima del bajo. El corte más profundo atraviesa
    # únicamente la zona cubierta incluso con el muslo flexionado.
    # La cara medial se acerca a la cintura en la prensa profunda. Dejar
    # mayor solape en la cara externa, que se ve al mirar bajo el dobladillo.
    medial = np.clip((0.180 - np.abs(p[:, 0])) / 0.095, 0, 1)
    cut_height = -0.168 - 0.061 * medial**2 * (3 - 2 * medial)
    distance = p[:, 2] - cut_height
    inside = distance[f] <= 0
    covered = (p[f, 2].mean(1) < 0.126) & (
        weights[f][:, :, lower].sum(2).mean(1) > 0.92
    )
    keep = ~covered | inside.all(1)
    # Cortar por la curva continua, interpolando UV por cara y pesos por
    # arista compartida. Descartar caras enteras dejaría picos triangulares.
    points, influences, ns = list(p), list(weights), list(normals(p, f))
    intersections = {}
    clipped, clipped_uv = [], []
    for tri, texels in zip(
        f[covered & ~keep & inside.any(1)], uv[covered & ~keep & inside.any(1)]
    ):
        polygon, coords = [], []
        for k, v in enumerate(tri):
            j = (k + 1) % 3
            nxt = tri[j]
            if distance[v] <= 0:
                polygon.append(v)
                coords.append(texels[k])
            if (distance[v] > 0) == (distance[nxt] > 0):
                continue
            blend = distance[v] / (distance[v] - distance[nxt])
            edge = (min(v, nxt), max(v, nxt))
            if edge not in intersections:
                intersections[edge] = len(points)
                for values in (points, influences, ns):
                    values.append(values[v] * (1 - blend) + values[nxt] * blend)
            polygon.append(intersections[edge])
            coords.append(texels[k] * (1 - blend) + texels[j] * blend)
        for k in range(1, len(polygon) - 1):
            clipped.append([polygon[0], polygon[k], polygon[k + 1]])
            clipped_uv.append([coords[0], coords[k], coords[k + 1]])
    original = len(p)
    p, weights = np.asarray(points), np.asarray(influences)
    kept, tex = np.vstack([f[keep], clipped]), np.concatenate([uv[keep], clipped_uv])
    # Cerrar las dos secciones internas con los mismos vértices del borde.
    # Al deformarse, las costuras UV siguen compartiendo posición y pesos.
    edges = kept[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    edge_uv = tex[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2, 2)
    _, first, counts = np.unique(
        np.sort(edges, axis=1), axis=0, return_index=True, return_counts=True
    )
    border = first[counts == 1]
    border = border[(edges[border] >= original).all(1)]
    points, influences, caps, cap_uv = [], [], [], []
    for sign in [-1, 1]:
        selection = border[(sign * p[edges[border], 0] > 0).all(1)]
        rim = edges[selection]
        vertices, degree = np.unique(rim, return_counts=True)
        if len(vertices) < 3 or np.any(degree != 2):
            raise ValueError(
                "La sección interior del muslo no forma un contorno cerrado"
            )
        center = len(p) + len(points)
        points.append(p[vertices].mean(0) - [0, 0, 0.016])
        influences.append(weights[vertices].mean(0))
        caps.append(np.column_stack([rim[:, 1], rim[:, 0], np.full(len(rim), center)]))
        texels = edge_uv[selection]
        cap_uv.append(np.stack([texels[:, 1], texels[:, 0], texels.mean(1)], axis=1))
    return (
        np.vstack([p, points]).astype(p.dtype),
        np.vstack([weights, influences]),
        np.vstack([kept, *caps]),
        np.concatenate([tex, *cap_uv]),
        np.vstack([ns, [0, 0, 1], [0, 0, 1]]),
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    assets = Path(__file__).resolve().parents[1] / "assets"
    for key in ("cuerpo", "pesos", "pantalon", "huesos"):
        suffix = ".json" if key == "huesos" else ".npz"
        ap.add_argument("--" + key, default=assets / "mesh" / (key + suffix), type=Path)
    ap.add_argument("--salida", default=assets / "modelo.npz", type=Path)
    a = ap.parse_args()
    body = np.load(a.cuerpo)
    skin = np.load(a.pesos)
    shorts = np.load(a.pantalon)
    rest = json.loads(a.huesos.read_text("utf8"))
    names = [str(x) for x in skin["names"] if str(x) in rest]
    heads = np.array([rest[n][0] for n in names])
    tails = np.array([rest[n][1] for n in names])
    p = body["p"]
    w = skin["W"][:, [list(skin["names"]).index(n) for n in names]]
    # Transferir sólo pesos del tronco y muslos al tejido alrededor de la pelvis.
    lower = np.array(
        [
            n.split(".")[0]
            in ("Pelvis", "Lumbar", "Dorsal", "Tórax", "Muslo", "Pierna", "Rótula")
            for n in names
        ]
    )
    ids = np.where((w[:, lower].sum(1) > 0.85) & (p[:, 2] < 0.32))[0]
    cp = shorts["p"].copy()
    dist, idx = cKDTree(p[ids]).query(cp, k=6)
    mix = 1 / np.maximum(0.003, dist) ** 3
    cw = (w[ids[idx]] * mix[:, :, None]).sum(1) * lower
    f = body["t"]
    p, w, skin_faces, skin_uv, skin_n = thigh_surface(p, f, body["uv"], w, lower)
    pts = np.vstack([p, cp])
    weights = np.vstack([w, cw])
    joints = np.argsort(-weights, axis=1)[:, :4]
    values = np.take_along_axis(weights, joints, axis=1)
    values /= values.sum(1, keepdims=True)
    cf = shorts["f"]
    cu = shorts["uv"].copy()
    cu[:, :, 0] = cu[:, :, 0] * 0.48 + 0.01 + 0.5 * (cp[cf].mean(1)[:, 0] < 0)[:, None]
    cu[:, :, 1] = (cu[:, :, 1] + 0.27) / 0.44
    tri = np.array([[0, 1, 2], [0, 2, 3]])
    faces = np.vstack([skin_faces, cf[:, tri].reshape(-1, 3) + len(p)])
    uv = np.concatenate([skin_uv, cu[:, tri, :].reshape(-1, 3, 2)])
    key = np.column_stack(
        [faces.ravel(), (uv.reshape(-1, 2) * 65535).round().astype(int)]
    )
    unique, inv = np.unique(key, axis=0, return_inverse=True)
    sid = unique[:, 0]
    uv = unique[:, 1:] / 65535
    skin_n /= np.maximum(1e-8, np.linalg.norm(skin_n, axis=1, keepdims=True))
    n = np.vstack([skin_n, normals(cp, cf[:, tri].reshape(-1, 3))])
    np.savez_compressed(
        a.salida,
        names=np.array(names),
        head=heads.astype("f"),
        tail=tails.astype("f"),
        p=pts[sid].astype("f"),
        n=n[sid].astype("f"),
        uv=uv.astype("f"),
        cloth=(sid >= len(p)).astype("u1"),
        j=joints[sid].astype("u1"),
        w=values[sid].astype("f"),
        idx=inv.astype("u4"),
    )


if __name__ == "__main__":
    main()
