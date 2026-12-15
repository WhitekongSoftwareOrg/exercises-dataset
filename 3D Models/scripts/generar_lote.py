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
from bastidores import apparatus, maquina_hip_thrust, banco_polea, barra_peso_muerto, poleas_cruzadas
from correctivo_hombros import corregir
from escena import BGFRAG, BGVERT, FRAG, VERT, PROPS, bounds, mesh, palette
from maquinas import MAQUINAS
from movimiento import Rig, unit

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
        self.ctx = ctx = gl.create_standalone_context(backend="egl") if os.name == "posix" else gl.create_standalone_context()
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
        self.blank = ctx.vertex_array(self.bg, [])
        self.pg["skin"] = 0
        self.pg["cloth"] = 1
        bundle(
            folder / "malla.js",
            np.array([len(vert), len(idx)], dtype="<u4").tobytes()
            + vert.tobytes()
            + idx.tobytes(),
        )
        shaders = {"vert": VERT, "frag": FRAG, "bv": BGVERT, "bf": BGFRAG}
        (folder / "shaders.js").write_text(
            "const shaderModelo=" + json.dumps(shaders) + ";", encoding="utf8"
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

    def render(self, cam, pal):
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
        if self.machine_vao is None:
            self.va.render()
        else:
            self.va.render(vertices=self.body_count)
            self.machine_vao.render()
        if self.draw_fb is not self.fb:
            self.ctx.copy_framebuffer(self.fb, self.draw_fb)
        return Image.frombytes(
            "RGB", SIZE, self.fb.read(components=3, alignment=1)
        ).transpose(Image.Transpose.FLIP_TOP_BOTTOM)


def reference_size(size, captured):
    if not captured:
        return size
    width, height = size
    factor = min(206 * SCALE / width, 190 * SCALE / height)
    return round(width * factor), round(height * factor)


def label(title, code, attribution):
    fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"

    def font(n, size):
        font_path = fonts / n
        if not font_path.is_file():
            font_path = "LiberationSans-Bold.ttf" if n == "segoeuib.ttf" else "LiberationSans-Regular.ttf"
        try:
            return ImageFont.truetype(str(font_path), size * SCALE)
        except OSError:
            return ImageFont.load_default(size * SCALE)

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
        attribution,
        font=font("segoeui.ttf", 13),
        fill="#b7b3ad",
    )
    return body


def process(code, title, studio, rig, asset, out, folder, blender_datos=None):
    doc = json.loads((out / "poses" / (code + ".json")).read_text("utf8"))
    motion = solve_cycle(rig, doc, FPS)
    pals = np.array([palette(*pose) for pose in motion])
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
    incline = doc.get("perfil_video") == "inclinado"
    supported = doc.get("perfil_video") == "hip-thrust-vertical"
    fly = doc.get("perfil_video") == "apertura-inversa"
    custom = incline or supported or fly
    if code in MAQUINAS or code == "0032" or custom:
        q, shift = unpack_track(pals)
        if incline:
            machine_id = "maquina-" + code
            geometry = banco_polea(rig, **doc["aparato_video"])
        elif fly:
            machine_id = "maquina-" + code
            geometry = poleas_cruzadas(rig)
        elif supported:
            machine_id = "maquina-" + code
            geometry = maquina_hip_thrust(rig)
        elif code == "0032":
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
        eye = [-0.25, -1.0, 0.12] if fly else [-1.0, -0.21, 0.12] if custom else {
            "0032": [0.95, -0.55, 0.23],
            "0585": [0.91, -0.73, 0.21],
            "0576": [0.75, -1, 0.21],
            "0198": [0.94, 0.79, 0.23],
            "0739": [1.0, -0.38, 0.20],
        }[code]
    else:
        studio.set_machine(None)
    cam = camera(eye, lo, hi)
    if blender_datos:
        transforms = []
        for rot, shift, _ in motion:
            mat = np.repeat(np.eye(4)[None], len(rig.names), axis=0)
            mat[:, :3, :3] = R.from_quat([r.as_quat() for r in rot]).as_matrix()
            mat[:, :3, 3] = shift
            transforms.append(mat)
        props = None
        if custom:
            v, idx = geometry
            props = {
                "name": "Poleas cruzadas" if fly else "Máquina de hip thrust vertical" if supported else "Banco y polea",
                "vertices": v[:, :3].tolist(), "triangles": idx.reshape(-1, 3).tolist(),
                "slots": (v[:, 9] - len(rig.names)).astype(int).tolist(),
                "materials": v[idx.reshape(-1, 3)[:, 0], 8].astype(int).tolist(),
                "motion": {
                    int(slot): [
                        {
                            "shift": np.asarray(fixed[PROPS[slot]][0]).tolist(),
                            "rotation": fixed[PROPS[slot]][1].as_matrix().tolist(),
                        }
                        for _, _, fixed in motion
                    ]
                    for slot in sorted(set(v[:, 9].astype(int) - len(rig.names)) - {0})
                },
            }
        blender_datos.parent.mkdir(parents=True, exist_ok=True)
        blender_datos.write_text(json.dumps({
            "id": code, "title": title, "fps": FPS, "names": rig.names,
            "frames": np.round(transforms, 6).tolist(), "props": props,
            "camera": {k: np.asarray(v).tolist() for k, v in cam.items()},
        }), encoding="utf8")
    label_panel = label(title, code, doc.get("credito") or ("Vídeo aportado" if doc.get("captura") else "© Gym visual · gymvisual.com"))
    gif = []
    ref = ROOT / doc["source"]
    with Image.open(ref) as im:
        for i in range(im.n_frames):
            im.seek(i)
            frame = im.convert("RGB")
            if doc.get("captura"):
                frame = frame.resize(reference_size(frame.size, True), Image.Resampling.LANCZOS)
            gif.append(frame)
    if len(gif) != len(doc["ms"]):
        raise ValueError(f"{code}: los tiempos registrados no coinciden con el GIF")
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
                frame = studio.render(cam, pal)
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
        **({"referenciaAportada": True} if doc.get("captura") else {}),
        **({"credito": doc["credito"], "fuenteUrl": doc["fuente_url"]} if doc.get("fuente_url") else {}),
        **({"blender": f"blender/{code}.blend"}
           if blender_datos or (out / "blender" / f"{code}.blend").is_file() else {}),
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--salida", type=Path, default=OUT)
    ap.add_argument("--ids", nargs="+")
    ap.add_argument("--blender-datos", type=Path, help="Exporta las matrices de una captura para Blender")
    args = ap.parse_args()
    if args.blender_datos and len(args.ids or []) != 1:
        ap.error("--blender-datos requiere un único ID")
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
        rows[code] = process(code, selected[code], studio, rig, asset, out, folder, args.blender_datos)
        temp = catalog.with_suffix(".tmp")
        temp.write_text(
            "const catalogo="
            + json.dumps(list(rows.values()), ensure_ascii=False)
            + ";",
            encoding="utf8",
        )
        temp.replace(catalog)
        print(code, selected[code], flush=True)
    for file in ("index.html", "visor.js", "galeria.css"):
        src = HERE.parent / file
        if src.resolve() != (out / file).resolve():
            shutil.copyfile(src, out / file)


if __name__ == "__main__":
    main()
