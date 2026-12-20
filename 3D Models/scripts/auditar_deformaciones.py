"""Mide compresión y estiramiento de la piel mostrada y localiza intervalos para revisión."""

import argparse
import csv
import json
from pathlib import Path

import numpy as np

from auditar_giros import HERE, OUT, read_floats, read_track
from contacto_brazos import deform
from titan import TITAN_IDS, titan_mesh


def regiones(mesh):
    p = mesh["p"]
    head = dict(zip(mesh["names"], mesh["head"]))
    tris = mesh["idx"].reshape(-1, 3)
    # Usar cada arista geométrica una sola vez, incluso en costuras UV.
    _, first, weld = np.unique(p, axis=0, return_index=True, return_inverse=True)
    w = weld[tris]
    edges = first[
        np.unique(
            np.sort(np.vstack([w[:, [0, 1]], w[:, [1, 2]], w[:, [2, 0]]]), axis=1),
            axis=0,
        )
    ]
    mid = p[edges].mean(1)
    length = np.linalg.norm(p[edges[:, 1]] - p[edges[:, 0]], axis=1)
    regions = {}
    for side, label in [(".L", "izquierdo"), (".R", "derecho")]:
        for name, bone, radius in [
            ("tobillo", "Pie", 0.085),
            ("codo", "Antebrazo", 0.085),
            ("muñeca", "Mano", 0.06),
        ]:
            mask = (
                (np.linalg.norm(mid - head[bone + side], axis=1) < radius)
                & (length > 0.002)
                & (length < 0.06)
            )
            regions[name + " " + (label[:-1] + "a" if name == "muñeca" else label)] = (
                edges[mask],
                length[mask],
            )
    return regions


def medir(mesh, regions, track):
    samples, inverse = np.unique(
        np.concatenate([edges.ravel() for edges, _ in regions.values()]),
        return_inverse=True,
    )
    subset = {k: mesh[k][samples] for k in ("p", "w", "j")}
    local = []
    offset = 0
    for edges, lengths in regions.values():
        local.append((inverse[offset : offset + edges.size].reshape(-1, 2).T, lengths))
        offset += edges.size
    result = []
    for pal in track:
        p = deform(subset, pal)
        frame = []
        for (a, b), lengths in local:
            ratios = np.linalg.norm(p[a] - p[b], axis=1) / lengths
            low, high = np.percentile(ratios, [5, 95])
            frame.append([max(0.0, 1 - low), max(0.0, high - 1)])
        result.append(frame)
    return np.array(result)


def malla_visible(mesh, row, folder):
    if row.get("correctivo"):
        rows = read_floats(folder / (row["correctivo"] + ".js")).reshape(-1, 7)
        p = mesh["p"].copy()
        p[rows[:, 0].astype(int)] = rows[:, 1:4]
        return dict(mesh, p=p)
    return mesh


def informe(out, rows, mesh):
    base_regions = regiones(mesh)
    dest = out / "Revisión de deformaciones.csv"
    tmp = dest.with_suffix(".tmp")
    events = []
    with tmp.open("w", newline="", encoding="utf-8-sig") as stream:
        wr = csv.writer(stream, delimiter=";")
        wr.writerow(
            [
                "ID",
                "Ejercicio",
                "Zona",
                "Desde (fotograma, base 1)",
                "Hasta",
                "Peor fotograma",
                "Tiempo del pico (s)",
                "Acortamiento P5 (%)",
                "Estiramiento P95 (%)",
                "Vídeo",
                "Referencia",
            ]
        )
        for row in rows:
            folder = out / "visor"
            track = read_track(folder / (row["id"] + ".js"))
            if row["id"] in TITAN_IDS and (folder / "titan.js").exists():
                visible = titan_mesh(mesh, row["id"], folder)
                regions = regiones(visible)
            else:
                visible = malla_visible(mesh, row, folder)
                regions = base_regions
            values = medir(visible, regions, track)
            for j, name in enumerate(regions):
                # Umbrales de cribado de superficie. Un pliegue válido también puede superarlos.
                severity = (values[:, j] / [0.30, 0.35]).max(1)
                starts = np.diff(np.r_[False, severity > 1, False].astype(int))
                for start, end in zip(
                    np.where(starts == 1)[0], np.where(starts == -1)[0]
                ):
                    peak = start + np.argmax(severity[start:end])
                    record = [
                        row["id"],
                        row["titulo"],
                        name,
                        start + 1,
                        end,
                        peak + 1,
                        round(peak / row["fps"], 3),
                        *np.round(100 * values[peak, j], 1),
                        row["video"],
                        row["source"],
                    ]
                    events.append((severity[peak], record))
        wr.writerows(record for _, record in sorted(events, key=lambda item: -item[0]))
    tmp.replace(dest)
    print(
        f"{len(rows)} ejercicios, {sum(r['frames'] for r in rows)} fotogramas, {len(events)} intervalos de revisión"
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--salida", type=Path, default=OUT)
    out = parser.parse_args().salida
    rows = json.loads(
        (out / "visor/catalogo.js").read_text("utf8").split("=", 1)[1].rstrip(";")
    )
    informe(out, rows, dict(np.load(HERE.parent / "assets/modelo.npz")))
