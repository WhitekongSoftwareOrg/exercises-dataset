"""Decodifica el lote completo y comprueba el movimiento y la referencia incrustada."""

import argparse
import csv
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image

from auditar_deformaciones import informe
from auditar_giros import audit
from generar_lote import HERE, OUT, POSTER_SIZE, ROOT, VIDEO_SIZE, reference_size


def comprobar_muslos(mesh):
    # Soldar sólo para la prueba: una costura del atlas no es una abertura.
    points, weld = np.unique(mesh["p"], axis=0, return_inverse=True)
    f = mesh["idx"].reshape(-1, 3)
    triangles = weld[f[mesh["cloth"][f[:, 0]] == 0]]
    edges = triangles[:, [[0, 1], [1, 2], [2, 0]]].reshape(-1, 2)
    edges, degree = np.unique(np.sort(edges, axis=1), axis=0, return_counts=True)
    band = ((points[edges, 2] > -0.31) & (points[edges, 2] < -0.13)).all(1)
    if not np.any(band) or np.any(degree[band] != 2):
        raise ValueError("La piel tiene un borde abierto o solapado bajo la pernera")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--salida", type=Path, default=OUT)
    ap.add_argument("--ids", nargs="+", help="Verifica estos IDs sin reescribir informes")
    args = ap.parse_args()
    out = args.salida
    rows = json.loads(
        (out / "visor/catalogo.js").read_text("utf8").split("=", 1)[1].rstrip(";")
    )
    if args.ids:
        by_id = {row["id"]: row for row in rows}
        rows = [by_id[code] for code in args.ids]
    report = []
    mesh = dict(np.load(HERE.parent / "assets/modelo.npz"))
    comprobar_muslos(mesh)
    if len({r["id"] for r in rows}) != len(rows):
        raise ValueError("Hay IDs duplicados")
    for row in rows:
        code = row["id"]
        path = out / row["video"]
        doc = json.loads((out / "poses" / (code + ".json")).read_text("utf8"))
        meta = json.loads(
            subprocess.check_output(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-show_entries",
                    "stream=codec_name,width,height,nb_frames",
                    "-of",
                    "json",
                    str(path),
                ]
            )
        )["streams"][0]
        assert (
            meta["codec_name"] == "h264"
            and int(meta["nb_frames"]) == row["frames"]
            and (meta["width"], meta["height"]) == VIDEO_SIZE
        ), code
        with Image.open(out / "visor" / (code + ".jpg")) as poster:
            assert poster.size == POSTER_SIZE, code
            poster.verify()
        with Image.open(ROOT / doc["source"]) as img:
            width, height = reference_size(img.size, doc.get("captura"))
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-xerror",
                "-i",
                str(path),
                "-vf",
                ("split[full][reference];[full]scale=380:240[preview];"
                 f"[reference]crop={width}:{height}:66:693:exact=1,scale=90:90:flags=lanczos,"
                 "pad=90:240:0:0[original];[preview][original]hstack"),
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-",
            ]
        )
        clip = np.frombuffer(raw, np.uint8).reshape(-1, 240, 470, 3)
        assert len(clip) == row["frames"], code
        with Image.open(out / row["gif"]) as gif:
            assert gif.is_animated and gif.info.get("loop") == 0 and gif.width == 360, code
            for frame in range(gif.n_frames):
                gif.seek(frame)
                gif.load()
        if doc.get("captura"):
            timing = np.cumsum(doc["ms"])
            source_indices = np.searchsorted(
                timing, np.arange(len(clip)) * timing[-1] / len(clip), side="right"
            )
        anchors = []
        err = []
        with Image.open(ROOT / doc["source"]) as im:
            for a in doc["poses"]:
                i = a["index"]
                im.seek(i)
                if doc.get("captura"):
                    matches = np.flatnonzero(source_indices == i)
                    if not len(matches):
                        continue
                    at = matches[len(matches) // 2]
                else:
                    at = round(
                        (sum(doc["ms"][:i]) + 0.1 * doc["ms"][i]) * row["fps"] / 1000
                    ) % len(clip)
                anchors.append(clip[at, :, 125:380].astype("f"))
                orig = np.asarray(
                    im.convert("RGB").resize((90, 90), Image.Resampling.LANCZOS)
                ).astype("f")
                err.append(
                    abs(clip[at, :90, 380:].astype("f") - orig).mean()
                )
        motion = max(np.mean(abs(a - b)) for a in anchors for b in anchors)
        if motion < 0.25 or max(err) > 10:
            raise ValueError((code, motion, max(err)))
        report.append(
            [
                code,
                row["titulo"],
                row["grupo"],
                len(clip),
                row["anclas"],
                row["palmas"],
                round(float(motion), 2),
                round(float(max(err)), 2),
                *audit(row, mesh, out / "visor"),
            ]
        )
    if args.ids:
        for row in report:
            print(f"{row[0]} verificado: {row[3]} fotogramas, error de referencia {row[7]}")
        return
    tmp = out / "Comprobación.tmp"
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        wr = csv.writer(f, delimiter=";")
        wr.writerow(
            [
                "ID",
                "Ejercicio",
                "Equipo",
                "Fotogramas",
                "Posturas del GIF",
                "Palmas confirmadas",
                "Cambio visual medio máximo (0–255)",
                "Diferencia máx. media del GIF (0–255)",
                "Giro máx. entre fotogramas (°)",
                "Deriva máx. muñeca libre respecto al tórax (mm)",
                "Intersecciones antebrazo/mano con cuerpo o pantalón",
                "Alineación mínima con pronación prevista (1=coincidencia)",
            ]
        )
        wr.writerows(report)
    tmp.replace(out / "Comprobación.csv")
    informe(out, rows, mesh)
    print(len(rows), "vídeos verificados,", sum(r[3] for r in report), "fotogramas")


if __name__ == "__main__":
    main()
