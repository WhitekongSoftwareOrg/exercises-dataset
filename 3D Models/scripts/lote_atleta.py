"""Genera escenas de Titan, sus pistas, luces, vídeos y fichas del catálogo."""

import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

import cadera as c
import generar_lote as g
import hip_thrust as ht
import iluminacion as light
import numpy as np
import suelo_atleta as ground
from anatomia import revised
from PIL import Image

OUT = g.OUT
VIEW = OUT / "visor"
FRAMES = 72
ROOT = OUT.parent
with (ROOT / "revision/ejercicios-catalogo.csv").open(encoding="utf-8-sig") as file:
    CSV = list(csv.reader(file, delimiter=";"))
SCENES = {}


def register(fn, *rows):
    for group in rows:
        ids = group if isinstance(group, tuple) else (group,)
        SCENES[ids[0]] = fn, ids


register(c.thrust, 91, 92, 93, 141, 142, 143, 219, 285, 288)
register(c.hyper, 86, (90, 88, 238), 89, 283, (284, 87))
register(c.seated, (7, 192), 280, (33, 270))
register(
    c.stand,
    2,
    4,
    5,
    (6, 325),
    29,
    (31, 269),
    32,
    100,
    (101, 291),
    281,
    292,
    293,
    294,
    295,
    326,
)
register(c.side, 3, 279)
register(c.prone, (34, 271), 272)
register(c.quadruped, 97, 102, 289, 290)
register(c.lateral_steps, 99)
register(c.upright_thrust, 287)
register(
    c.squat,
    85,
    107,
    108,
    (109, 248),
    110,
    111,
    112,
    113,
    114,
    115,
    116,
    (147, 298),
    161,
    162,
    171,
    172,
    173,
    273,
    282,
    296,
    297,
    299,
    300,
    301,
    355,
    358,
    362,
)
register(c.nordic, 268)
register(c.switches, 324)
register(c.horizontal_press, 125)


def equipment_group(n):
    if n in (
        4,
        5,
        6,
        7,
        31,
        32,
        33,
        34,
        85,
        93,
        101,
        102,
        108,
        111,
        112,
        113,
        116,
        125,
        147,
        173,
        272,
        280,
        281,
        282,
        283,
        284,
        287,
        288,
        289,
        292,
        293,
        294,
        295,
        299,
        300,
        362,
    ):
        return "Máquinas"
    if n in (92, 107, 115, 143, 162, 172, 273, 285):
        return "Mancuernas"
    if n in (109, 110, 142, 161, 171, 297, 355):
        return "Barra"
    if n in (2, 3, 29, 99, 100, 141, 296, 326):
        return "Bandas"
    if n in (89, 279):
        return "Discos"
    if n in (114, 301):
        return "Kettlebell"
    return "Peso corporal"


def bundle_mesh(path, v, f):
    g.bundle(
        path,
        np.array([len(v), len(f)], "<u4").tobytes()
        + v.astype("<f4").tobytes()
        + f.astype("<u4").tobytes(),
    )


def camera(mesh, track, eye):
    cam = ht.camera(eye)
    e, r, u = map(np.asarray, (cam["eye"], cam["rightV"], cam["upV"]))
    cloud = (
        np.vstack([light.posed(mesh[0][::4], pal, False)[0] for pal in track[::9]])
        + ht.FLOOR
    )
    center = (cloud.max(0) + cloud.min(0)) * 0.5
    scale = (1 - (cloud - center) @ e / 4.65)[:, None]
    proj = (cloud - center) @ np.column_stack([r, u]) / scale
    center += np.column_stack([r, u]) @ ((proj.max(0) + proj.min(0)) * 0.5)
    ext = (
        np.max(np.abs((cloud - center) @ np.column_stack([r, u]) / scale) / [1.0625, 1])
        * 1.15
    )
    cam.update(center=center.tolist(), extent=[ext * 1.0625, ext])
    return cam


def build(n, model):
    j, v, f, atlas = model
    fn, rows = SCENES[n]
    b, pose, eye = fn(j, n)
    props, idx = b.finish()
    mesh = np.vstack([v, props]), np.r_[f, idx + len(v)].astype("u4")
    track = np.stack(
        [
            pose(float((1 - np.cos(i * 2 * np.pi / FRAMES)) / 2)).finish()
            for i in range(FRAMES)
        ]
    )
    assert np.isfinite(track).all()
    cam = camera(mesh, track, eye)
    return mesh, track, cam, props, idx


def movie(st, cam, track, path):
    width, height = g.SIZE
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            "24",
            "-i",
            "-",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-threads",
            "3",
            "-crf",
            "17",
            "-preset",
            "veryfast",
            "-movflags",
            "+faststart",
            str(path),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        for i, pal in enumerate(track):
            im = st.render(cam, pal, i / FRAMES)
            if i == 24:
                im.resize(g.POSTER_SIZE, Image.Resampling.LANCZOS).save(
                    path.with_suffix(".jpg"), quality=93
                )
            proc.stdin.write(im.tobytes())
    if proc.returncode:
        raise RuntimeError("FFmpeg")
    subprocess.run(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-threads",
            "2",
            "-i",
            str(path),
            "-vf",
            "fps=12,scale=360:-1:flags=lanczos,split[a][b];[a]palettegen[p];[b][p]paletteuse",
            "-loop",
            "0",
            str(path.with_suffix(".gif")),
        ],
        check=True,
    )


def generate(ids, folder, preview=False):
    model = revised(ht.titan())
    g.BGFRAG = ground.FRAGMENT
    g.SIZE = (510, 480) if preview else (1020, 960)
    st = None
    for n in ids:
        code = str(9000 + n)
        print(code, flush=True)
        mesh, track, cam, props, idx = build(n, model)
        if not preview:
            light.bake(code, track, mesh, folder, athlete=True)
            shutil.copyfile(folder / f"sombras-{code}.js", folder / "sombras-9286.js")
        else:
            width = 1024
            rows = (len(mesh[0]) + width - 1) // width
            g.bundle(
                folder / "sombras-9286.js",
                np.array([0, 1, rows, width], "<u4").tobytes()
                + bytes([255]) * rows * width * 4,
            )
        if st is None:
            st = ht.studio(folder, mesh, model[3])
        else:
            st.select_body("9286", folder)
            st.set_machine(mesh)
        floor = (
            ground.footprint(mesh, track) if not preview else np.zeros((128, 128), "B")
        )
        tex = st.ctx.texture((128, 128), 1, floor.tobytes())
        tex.repeat_x = tex.repeat_y = False
        tex.use(11)
        st.bg["huella"].value = 11
        st.bg["gym"].value = 5.0
        if preview:
            im = Image.new("RGB", (1020, 480))
            for i in range(2):
                im.paste(st.render(cam, track[i * 36], i * 0.5), (510 * i, 0))
            im.save(folder / f"{code}.jpg", quality=92)
            tex.release()
            continue
        machine = "maquina-" + code
        bundle_mesh(folder / (machine + ".js"), props, idx)
        g.bundle(folder / (code + ".js"), track.tobytes())
        movie(st, cam, track, folder / (code + ".mp4"))
        tex.release()
        raw = light.read_asset(folder / ("sombras-" + code + ".js"))
        offset = np.array([len(model[1])], "<u4").tobytes()
        g.bundle(
            folder / ("sombras-" + code + ".js"), offset + raw[4:] + floor.tobytes()
        )
        group = equipment_group(n)
        row = dict(
            id=code,
            titulo=CSV[n - 1][0],
            correctivo=None,
            maquina=machine,
            atleta=True,
            articulada=True,
            indicesCuerpo=len(model[2]),
            video="mp4/" + code + ".mp4",
            gif="gifs/" + code + ".gif",
            source="visor/" + code + ".jpg",
            grupo=group,
            frames=FRAMES,
            fps=24,
            cam=cam,
            anclas=2,
            palmas=0,
            filas=SCENES[n][1],
        )
        (folder / (code + ".json")).write_text(json.dumps(row, ensure_ascii=False))


def publish(folder):
    _, v, f, _ = revised(ht.titan())
    bundle_mesh(VIEW / "titan-articulada.js", v, f)
    (VIEW / "suelo-atleta.js").write_text(
        "const fondoAtleta=" + json.dumps(ground.FRAGMENT) + ";"
    )
    path = VIEW / "catalogo.js"
    catalog = json.loads(path.read_text().split("=", 1)[1].strip().rstrip(";"))
    update = [json.loads(p.read_text()) for p in sorted(folder.glob("9???.json"))]
    for row in update:
        assert row["atleta"]
        row["grupo"] = equipment_group(int(row["id"]) - 9000)
        assert not any(
            item["id"] == row["id"] and not item.get("atleta") for item in catalog
        )
    for row in update:
        code = row["id"]
        for filename in [
            row["maquina"] + ".js",
            code + ".js",
            "sombras-" + code + ".js",
            code + ".jpg",
            row["video"],
            row["gif"],
        ]:
            dest = OUT / filename if "/" in filename else VIEW / filename
            shutil.copyfile(folder / dest.name, dest)
    by_id = {row["id"]: row for row in catalog}
    by_id.update({row["id"]: row for row in update})
    catalog = list(by_id.values())
    path.write_text("const catalogo=" + json.dumps(catalog, ensure_ascii=False) + ";")
    print(len(update), "animaciones", sum(len(u["filas"]) for u in update), "filas")


if __name__ == "__main__":
    if len(sys.argv) < 3 or sys.argv[1] not in ("generate", "publish", "preview"):
        sys.exit("Uso: lote_atleta.py {generate,preview,publish} directorio [filas...]")
    folder = Path(sys.argv[2])
    folder.mkdir(exist_ok=True, parents=True)
    if sys.argv[1] == "publish":
        publish(folder)
    else:
        generate(
            list(map(int, sys.argv[3:])) or list(SCENES),
            folder,
            sys.argv[1] == "preview",
        )
