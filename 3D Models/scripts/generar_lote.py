"""Genera vídeos MP4 y movimientos de 3D Models sin Blender, en OpenGL y FFmpeg locales."""

import argparse
import base64
import gzip
import io
import json
import os
import shutil
import subprocess
from pathlib import Path

import moderngl as gl
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation as R

from agarre_continuo import solve_cycle
from auditar_giros import tracks as unpack_track
from bastidores import apparatus, barra_peso_muerto
from correctivo_hombros import corregir
from suelo_atleta import FRAGMENT as BGFRAG
from escena import BGFRAG as BASE_BACKGROUND
from escena import BGVERT, FRAG, VERT, bounds, mesh, palette
from maquinas import MAQUINAS
from movimiento import Rig, unit
from titan import TITAN_IDS, titan_geometry
from iluminacion import bake, read_asset

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE.parent
# Mantener el encuadre de la composición de referencia al renderizar a 1440p.
SCALE = 3


def scaled(width, height):
    return width * SCALE, height * SCALE


SIZE = scaled(510, 480)
VIDEO_SIZE = scaled(760, 480)
POSTER_SIZE = (765, 720)
FPS = 24


def bundle(path, data):
    encoded = base64.b64encode(gzip.compress(data, compresslevel=5, mtime=0)).decode()
    path.write_text(
        "recibir(" + json.dumps(path.stem) + ',"' + encoded + '");', encoding="ascii"
    )


def camera(eye, lo, hi):
    eye = unit(eye)
    right = unit(np.cross([0, 0, 1], eye))
    up = unit(np.cross(eye, right))
    center = (lo + hi) * 0.5
    diff = hi - lo
    extent = (
        max(abs(up) @ diff * 0.52, abs(right) @ diff * 0.52 * SIZE[1] / SIZE[0]) + 0.075
    )
    return {
        "center": center,
        "rightV": right,
        "upV": up,
        "eye": eye,
        "extent": [extent * SIZE[0] / SIZE[1], extent],
    }


def geometry_bytes(vertices, indices):
    return (
        np.array([len(vertices), len(indices)], dtype="<u4").tobytes()
        + vertices.tobytes()
        + indices.tobytes()
    )


class Studio:
    def __init__(self, asset, folder):
        self.ctx = ctx = gl.create_standalone_context(**({"backend": "egl"} if os.environ.get("EGL_HEADLESS") else {}))
        self.fb = ctx.simple_framebuffer(SIZE)
        self.draw_fb = (
            ctx.simple_framebuffer(SIZE, samples=min(4, ctx.max_samples))
            if ctx.max_samples >= 2
            else self.fb
        )
        self.draw_fb.use()
        vert, idx = mesh(asset)
        self.body_count = len(asset["idx"])
        self.machine_vao = None
        self.machine_buffers = []
        self.vertices = vert
        self.vbo = ctx.buffer(vert.tobytes())
        textures_path = HERE.parent / "assets/materiales.js"
        arr = json.loads(
            textures_path.read_text("utf8").split("=", 1)[1].strip().rstrip(";")
        )[:2]
        (folder / "materiales.js").write_text(
            "window.texturasDO=" + json.dumps(arr) + ";", encoding="ascii"
        )
        shutil.copyfile(HERE.parent / "assets/marca.png", folder / "marca.png")
        for i, url in enumerate(arr):
            im = (
                Image.open(io.BytesIO(base64.b64decode(url.split(",")[1])))
                .convert("RGB")
                .transpose(Image.Transpose.FLIP_TOP_BOTTOM)
            )
            tx = ctx.texture(im.size, 3, im.tobytes())
            tx.build_mipmaps()
            tx.use(i)
            # Mantener una referencia mientras el contexto esté vivo.
            setattr(self, "tex" + str(i), tx)
        self.pg = ctx.program(
            vertex_shader="#version 330\n" + VERT,
            fragment_shader="#version 330\n" + FRAG,
        )
        self.bg = ctx.program(
            vertex_shader="#version 330\n" + BGVERT,
            fragment_shader="#version 330\n" + BGFRAG,
        )
        self.va = ctx.vertex_array(
            self.pg,
            [
                (
                    self.vbo,
                    "3f 3f 2f 1f 4f 4f",
                    "pos",
                    "nor",
                    "texcoord",
                    "kind",
                    "joints",
                    "weights",
                )
            ],
            ctx.buffer(idx.tobytes()),
        )
        self.pg["agx"].value = 8
        self.pg["shadows"].value = 9
        self.shadows = None
        self.room = []
        self.titan = None
        self.titan_mode = None
        self.blank = ctx.vertex_array(self.bg, [])
        self.pg["skin"] = 0
        self.pg["cloth"] = 1
        bundle(
            folder / "malla.js",
            np.array([len(vert), len(idx)], dtype="<u4").tobytes()
            + vert.tobytes()
            + idx.tobytes(),
        )
        shaders = {"vert": VERT, "frag": FRAG, "bv": BGVERT, "bf": BASE_BACKGROUND}
        (folder / "shaders.js").write_text(
            "const shaderModelo=" + json.dumps(shaders) + ";", encoding="utf8"
        )

    def select_body(self, code, folder=None):
        gym = {"0585": 1, "0576": 2, "0739": 3, "9286": 4, "0662": 5}.get(code, 0)
        if gym and not self.room:
            src = (HERE.parent / "visor/gimnasio.js").read_text("ascii")
            faces = json.loads(src.split("=", 1)[1].rstrip(";"))
            for unit, (name, data) in enumerate(zip(("px","nx","py","ny","pz","nz"), faces), 2):
                raw = base64.b64decode(data.split(",")[1])
                image = Image.open(io.BytesIO(raw)).convert("RGB").transpose(Image.Transpose.FLIP_TOP_BOTTOM)
                face = self.ctx.texture(image.size, 3, image.tobytes())
                face.repeat_x = face.repeat_y = False
                face.build_mipmaps()
                face.use(unit)
                self.bg[name].value = unit
                self.room.append(face)
            self.agx = self.ctx.texture3d((48,48,48), 4, read_asset(HERE.parent/"visor/agx.js"))
            self.agx.filter = (gl.LINEAR,gl.LINEAR)
            self.agx.use(8)
        if gym:
            path = (folder or HERE.parent/"visor") / f"sombras-{code}.js"
            raw = read_asset(path)
            self.machine_offset,frames,rows,width = map(int,np.frombuffer(raw,"<u4",4))
            if self.shadows is not None:
                self.shadows.release()
            end = 16 + width * frames * rows * 4
            if code == "0662":
                self.floor = self.ctx.texture((128,128), 1, raw[end:])
                self.floor.repeat_x = self.floor.repeat_y = False
                self.floor.use(11)
                self.bg["huella"] = 11
            self.shadows = self.ctx.texture((width,frames*rows),4,raw[16:end])
            self.shadows.filter = (gl.NEAREST,gl.NEAREST)
            self.shadows.use(9)
            self.pg["shadeFrames"].value = frames
            self.pg["shadeRows"].value = rows
        self.bg["gym"].value = self.pg["gym"].value = float(gym)
        self.titan_mode = code if code in TITAN_IDS else None
        if self.titan_mode and self.titan is None:
            v, f, self.torso, self.grips = titan_geometry(HERE.parent / "visor")
            self.titan = self.ctx.vertex_array(
                self.pg,
                [(self.ctx.buffer(v), "3f 3f 2f 1f 4f 4f", "pos", "nor",
                  "texcoord", "kind", "joints", "weights")],
                self.ctx.buffer(f),
            )

    def set_machine(self, geometry):
        if self.machine_vao is not None:
            self.machine_vao.release()
            for buffer in self.machine_buffers:
                buffer.release()
            self.machine_vao = None
        if geometry is not None:
            v, i = geometry
            vbo = self.ctx.buffer(v.tobytes())
            ibo = self.ctx.buffer(i.tobytes())
            self.machine_buffers = [vbo, ibo]
            self.machine_vao = self.ctx.vertex_array(
                self.pg,
                [
                    (
                        vbo,
                        "3f 3f 2f 1f 4f 4f",
                        "pos",
                        "nor",
                        "texcoord",
                        "kind",
                        "joints",
                        "weights",
                    )
                ],
                ibo,
            )

    def render(self, cam, pal, phase=0.):
        self.pg["phase"].value = phase
        self.pg["vertexBase"].value = 0
        self.draw_fb.use()
        self.draw_fb.clear(0.10, 0.11, 0.12, 1.0, depth=1.0)
        for prog in [self.pg, self.bg]:
            for key, v in cam.items():
                prog[key].value = tuple(v)
        self.ctx.disable(gl.DEPTH_TEST)
        self.blank.render(vertices=3)
        self.ctx.enable(gl.DEPTH_TEST)
        self.pg["rotations"].write(pal[0].tobytes())
        self.pg["duals"].write(pal[1].tobytes())
        if self.titan_mode:
            if self.titan_mode == "0662":
                self.titan.render(vertices=self.torso)
                self.titan.render(first=self.grips, vertices=self.titan.vertices-self.grips)
            else:
                self.titan.render(vertices=self.grips)
                self.pg["vertexBase"].value = self.machine_offset
                self.machine_vao.render()
        elif self.body_count == 0:
            self.machine_vao.render()
        elif self.machine_vao is None:
            self.va.render()
        else:
            self.va.render(vertices=self.body_count)
            self.machine_vao.render()
        if self.draw_fb is not self.fb:
            self.ctx.copy_framebuffer(self.fb, self.draw_fb)
        return Image.frombytes(
            "RGB", SIZE, self.fb.read(components=3, alignment=1)
        ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def label(title, code, equip):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"

    def font(n, size):
        path = fonts / n
        if not path.exists():
            path = "LiberationSans-Bold.ttf" if n == "segoeuib.ttf" else "LiberationSans-Regular.ttf"
        return ImageFont.truetype(str(path), size * SCALE)

    body = Image.new("RGB", scaled(250, 480), "#191b1f")
    d = ImageDraw.Draw(body)
    d.text(
        scaled(20, 25),
        "3D Models   /   " + code,
        font=font("segoeuib.ttf", 16),
        fill="#e5ba70",
    )
    lines = [""]
    for token in title.split():
        candidate = (lines[-1] + " " + token).strip()
        if (
            d.textlength(candidate, font=font("segoeuib.ttf", 23)) > 210 * SCALE
            and lines[-1]
        ):
            lines.append(token)
        else:
            lines[-1] = candidate
            continue
    d.multiline_text(
        scaled(20, 68),
        "\n".join(lines),
        font=font("segoeuib.ttf", 23),
        spacing=SCALE,
        fill="#fbf6eb",
    )
    d.text(
        scaled(22, 200),
        "Referencia original",
        font=font("segoeui.ttf", 14),
        fill="#d3d2ce",
    )
    d.text(
        scaled(22, 434),
        "© Gym visual · gymvisual.com",
        font=font("segoeui.ttf", 13),
        fill="#b7b3ad",
    )
    return body


def process(code, title, studio, rig, asset, out, folder):
    doc = json.loads((out / "poses" / (code + ".json")).read_text("utf8"))
    pals = np.array([palette(*pose) for pose in solve_cycle(rig, doc, FPS)])
    if (
        not np.isfinite(pals).all()
        or np.ptp(pals[:, 0, : len(rig.names)], axis=0).max() < 0.005
    ):
        raise ValueError(code + " sin movimiento")
    studio.pg["repairElbowPaint"].value = float(code == "0739")
    corrective = None
    if code in {"0109", "0043", "0662"}:
        asset, mask = corregir(
            asset, pals[len(pals) // 2], corregir_brazos=code in {"0043", "0662"}
        )
        corrected = studio.vertices.copy()
        ids = np.flatnonzero(mask)
        corrected[ids, :3] = asset["p"][ids]
        corrected[ids, 3:6] = asset["n"][ids]
        corrective = "ajuste-" + code
        bundle(
            folder / (corrective + ".js"),
            np.column_stack([ids, corrected[ids, :6]]).astype("<f4").tobytes(),
        )
        studio.vbo.write(corrected.tobytes())
    else:
        studio.vbo.write(studio.vertices.tobytes())
    lo, hi = bounds(asset, pals)
    eye = [0.46, -1.0, 0.17]
    if code in {"0432", "1759", "0514", "3221", "0795"}:
        eye = [1, -0.83, 0.19]
    if code in {"1759", "0377"}:
        eye = [1.0, -0.27, 0.13]
    if code == "0095":
        eye = [0.48, 1.0, 0.16]
    if code == "1689":
        eye = [-0.68, -1.0, 0.18]
    if code == "0109":
        eye = [0.88, -0.72, 0.18]
    if code in {"0032", "0043", "0662"}:
        eye = [0.90, -0.74, 0.21] if code != "0662" else [-0.80, -0.59, 0.16]
    machine_id = None
    if code in MAQUINAS or code == "0032":
        q, shift = unpack_track(pals)
        if code == "0032":
            machine_id = "barra-" + code
            radius = shift[:, len(rig.names), 2].min() + 0.952
            geometry = barra_peso_muerto(rig, radius)
        else:
            machine_id = "maquina-" + code
            geometry = apparatus(code, rig)
        studio.set_machine(geometry)
        bundle(folder / (machine_id + ".js"), geometry_bytes(*geometry))
        # Encuadrar todos los extremos del aparato, incluidos los de los raíles.
        v, _ = geometry
        cloud = []
        for k in np.unique(v[:, 9]).astype(int):
            part = v[v[:, 9] == k, :3]
            for i in range(0, len(pals), 3):
                cloud.append(R.from_quat(q[i, k]).apply(part) + shift[i, k])
        surface = np.vstack(cloud)
        # bounds() incluye accesorios estándar en los slots reservados; medir
        # sólo al atleta y al aparato presente para estos planos.
        pts = asset["p"][::6]
        bones = asset["j"][::6, 0]
        body = np.vstack(
            [
                R.from_quat(q[i, bones]).apply(pts) + shift[i, bones]
                for i in range(0, len(pals), 3)
            ]
        )
        lo = np.minimum(body.min(0), surface.min(0))
        hi = np.maximum(body.max(0), surface.max(0))
        eye = {
            "0032": [0.95, -0.55, 0.23],
            "0585": [0.91, -0.73, 0.21],
            "0576": [0.75, -1, 0.21],
            "0198": [0.94, 0.79, 0.23],
            "0739": [1.0, -0.38, 0.20],
        }[code]
    else:
        studio.set_machine(None)
    if code in {"0585","0576","0739"}:
        bake(code,pals,geometry,folder)
    if code == "0662":
        bake(code, pals, (np.empty((0,17), "f"), np.empty(0, "i")), folder)
    studio.select_body(code,folder)
    cam = camera(eye, lo, hi)
    label_panel = label(title, code, doc["equipment"])
    gif = []
    ref = ROOT / doc["source"]
    with Image.open(ref) as im:
        for i in range(im.n_frames):
            im.seek(i)
            gif.append(
                im.convert("RGB")
            )
    movie = out / "mp4" / (code + ".mp4")
    tmp = movie.with_suffix(".part.mp4")
    timing = np.cumsum(doc["ms"])
    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{VIDEO_SIZE[0]}x{VIDEO_SIZE[1]}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(tmp),
    ]
    proc = subprocess.Popen(command, stdin=subprocess.PIPE)
    try:
        previous = None
        frame = None
        for i, pal in enumerate(pals):
            if previous is None or not np.array_equal(previous, pal):
                frame = studio.render(cam, pal, i/len(pals))
                previous = pal
            if i == int(len(pals) * 0.51):
                frame.resize(POSTER_SIZE, Image.Resampling.LANCZOS).save(
                    folder / (code + ".jpg"), quality=93
                )
            pic = Image.new("RGB", VIDEO_SIZE)
            pic.paste(label_panel, (0, 0))
            pic.paste(frame, scaled(250, 0))
            original = min(
                len(gif) - 1,
                np.searchsorted(timing, i * timing[-1] / len(pals), side="right"),
            )
            pic.paste(gif[original], scaled(22, 231))
            proc.stdin.write(pic.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError(code + " FFmpeg")
    except BaseException:
        proc.kill()
        proc.wait()
        tmp.unlink(missing_ok=True)
        raise
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
    # El GIF de la colección contiene solo la vista animada del modelo.
    gif_path = out / "gifs" / (code + ".gif")
    gif_tmp = gif_path.with_suffix(".part.gif")
    try:
        crop = f"crop={SIZE[0]}:{SIZE[1]}:{250 * SCALE}:0"
        filters = (f"{crop},fps=12,scale=360:-1:flags=lanczos,split[a][b];"
                   "[a]palettegen[p];[b][p]paletteuse=dither=sierra2_4a")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(tmp),
                        "-vf", filters, "-loop", "0", str(gif_tmp)], check=True)
        gif_tmp.replace(gif_path)
        tmp.replace(movie)
    finally:
        gif_tmp.unlink(missing_ok=True)
        tmp.unlink(missing_ok=True)
    bundle(folder / (code + ".js"), pals.astype("<f4").tobytes())
    return {
        "id": code,
        "correctivo": corrective,
        "maquina": machine_id,
        "indicesCuerpo": studio.body_count,
        "titulo": title,
        "video": movie.relative_to(out).as_posix(),
        "gif": gif_path.relative_to(out).as_posix(),
        "source": Path(os.path.relpath(ref, out)).as_posix(),
        "grupo": {
            "barbell": "Barra",
            "dumbbell": "Mancuernas",
            "body weight": "Peso corporal",
            "leverage machine": "Máquinas",
            "sled machine": "Máquinas",
            "cable": "Máquinas",
        }[doc["equipment"]],
        "frames": len(pals),
        "fps": FPS,
        "cam": {k: np.asarray(v).tolist() for k, v in cam.items()},
        "anclas": len(doc["poses"]),
        "palmas": sum(h is not None for a in doc["poses"] for h in a["hands"]),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--salida", type=Path, default=OUT)
    ap.add_argument("--ids", nargs="+")
    args = ap.parse_args()
    out = args.salida
    folder = out / "visor"
    folder.mkdir(exist_ok=True, parents=True)
    for directory in ("gifs", "mp4"):
        (out / directory).mkdir(exist_ok=True)
    selected = dict(
        row.split("\t")
        for row in (HERE / "seleccion.tsv").read_text("utf8").splitlines()
        if row
    )
    asset = dict(np.load(HERE.parent / "assets/modelo.npz"))
    rig = Rig(asset)
    studio = Studio(asset, folder)
    catalog = folder / "catalogo.js"
    rows = (
        {}
        if not catalog.exists()
        else {
            r["id"]: r
            for r in json.loads(catalog.read_text("utf8").split("=", 1)[1].rstrip(";"))
        }
    )
    for code in args.ids or selected:
        rows[code] = process(code, selected[code], studio, rig, asset, out, folder)
        temp = catalog.with_suffix(".tmp")
        temp.write_text(
            "const catalogo="
            + json.dumps(list(rows.values()), ensure_ascii=False)
            + ";",
            encoding="utf8",
        )
        temp.replace(catalog)
        print(code, selected[code], flush=True)
    if out.resolve() != HERE.parent.resolve():
        for name in ("titan.js", "gimnasio.js", "agx.js"):
            shutil.copyfile(HERE.parent / "visor" / name, folder / name)
    for file in ("index.html", "visor.js", "galeria.css"):
        src = HERE.parent / file
        if src.resolve() != (out / file).resolve():
            shutil.copyfile(src, out / file)


if __name__ == "__main__":
    main()
