"""Verifica el lote publicado en el visor sin cambiar el estado de revisión."""

import json
import subprocess

import numpy as np
from iluminacion import posed, read_asset
from lote_atleta import FRAMES, OUT, SCENES, VIEW
from PIL import Image


def mesh(name):
    raw = read_asset(VIEW / (name + ".js"))
    n, m = map(int, np.frombuffer(raw, "<u4", 2))
    v = np.frombuffer(raw, "<f4", n * 17, 8).reshape(n, 17)
    f = np.frombuffer(raw, "<u4", m, 8 + n * 68)
    assert np.isfinite(v).all() and f.max() < n and m % 3 == 0
    assert np.allclose(v[:, 13:].sum(1), 1, atol=0.002)
    assert v[:, 9:13].min() >= 0 and v[:, 9:13].max() < 64
    return v, f


def verify():
    catalog = json.loads(
        (VIEW / "catalogo.js").read_text().split("=", 1)[1].strip().rstrip(";")
    )
    items = [item for item in catalog if item.get("atleta")]
    assert len(items) == len(SCENES)
    rows = set()
    bodies = {False: mesh("titan-atleta"), True: mesh("titan-articulada")}
    revision = bodies[True][0]
    # Cada lado tiene cinco cadenas con tres falanges y pesos independientes.
    for slot in [*range(12, 18), *range(22, 28), *range(46, 64)]:
        assert np.any((revision[:, 9:13] == slot) & (revision[:, 13:] > 0.9)), slot
    for side, leg in [(1, 28), (-1, 33)]:
        opposite = revision[revision[:, 0] * side < 0]
        assert not np.any((opposite[:, 9:13] == leg) & (opposite[:, 13:] > 0))

    assert len({item["id"] for item in catalog}) == len(catalog)
    ground = []
    for item in items:
        code = item["id"]
        body, indices = bodies[bool(item.get("articulada"))]
        assert tuple(item["filas"]) == SCENES[int(code) - 9000][1]
        assert not rows.intersection(item["filas"])
        rows.update(item["filas"])
        assert item["indicesCuerpo"] == len(indices)
        equipment, _ = mesh(item["maquina"])
        if item.get("articulada"):
            assert equipment[:, 9:13].max() < 46, code
        track = np.frombuffer(read_asset(VIEW / (code + ".js")), "<f4").reshape(
            FRAMES, 2, 64, 4
        )
        assert np.isfinite(track).all() and np.allclose(
            np.linalg.norm(track[:, 0], axis=2), 1, atol=0.0001
        )
        assert np.allclose(track[1 : FRAMES // 2], track[: FRAMES // 2 : -1])
        shadows = read_asset(VIEW / ("sombras-" + code + ".js"))
        offset, count, h, w = map(int, np.frombuffer(shadows, "<u4", 4))
        assert offset == len(body) and w * h >= len(body) + len(equipment)
        assert len(shadows) == 16 + count * h * w * 4 + 128**2
        with Image.open(VIEW / (code + ".jpg")) as im:
            im.verify()
        with Image.open(OUT / item["gif"]) as gif:
            assert gif.n_frames > 1
        result = subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=nb_frames,duration",
                "-of",
                "json",
                str(OUT / item["video"]),
            ]
        )
        video = json.loads(result)["streams"][0]
        assert int(video["nb_frames"]) == item["frames"] == FRAMES
        assert abs(float(video["duration"]) - FRAMES / item["fps"]) < 0.001
        samples = np.vstack([posed(body[::3], p, False)[0] for p in track[:37:6]])
        if samples[:, 2].min() < -0.01:
            ground.append((code, float(samples[:, 2].min())))
    assert not ground, ground
    assert not rows.intersection({106, 286, 30, 302})
    print(len(items), "escenas verificadas para", len(rows), "filas")


if __name__ == "__main__":
    verify()
