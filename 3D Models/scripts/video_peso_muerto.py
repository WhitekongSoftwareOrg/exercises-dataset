"""Exporta la guía interactiva 0032 a vídeo sin cambiar los ficheros compartidos."""

import json
import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory

import generar_lote as g
import numpy as np
from iluminacion import VISOR, read_asset
from PIL import ImageDraw, ImageFont
from suelo_atleta import FRAGMENT

ROOT = VISOR.parent
FPS = 24


def plans(code="0032", name="peso-muerto"):
    program = """
    const guide=require('./'+process.argv[2]+'.js'),fs=require('fs');
    const track=new Float32Array(fs.readFileSync(0).buffer.slice(0));
    const fps=Number(process.argv[1]), count=Math.ceil(guide.duration*fps);
    for(let i=0;i<count;i++){
      const {sample,...meta}=guide.at(i/fps,track);
      console.log(JSON.stringify([{...meta,progress:i/(count-1)},Buffer.from(sample.buffer).toString('base64')]));
    }
    """
    raw = subprocess.check_output(
        ["node", "-e", program, str(FPS), name],
        cwd=ROOT,
        input=read_asset(VISOR / f"guia-{code}.js"),
    )
    for line in raw.splitlines():
        meta, data = json.loads(line)
        pose = np.frombuffer(g.base64.b64decode(data), "<f4").reshape(2, 64, 4)
        assert np.isfinite(pose).all() and np.min(np.linalg.norm(pose[0], axis=1)) > 0.9
        yield meta, pose


def render(folder, code="0032", name="peso-muerto"):
    g.SIZE = (960, 900)
    g.BGFRAG = FRAGMENT
    if code == "0043":
        g.BGFRAG = json.loads(
            (VISOR / "suelo-0043.js").read_text().split("=", 1)[1].strip().rstrip(";")
        )
    st = g.Studio(np.load(ROOT / "assets/modelo.npz"), folder)
    shade = read_asset(VISOR / f"sombras-{code}.js")
    # Usar el pase de iluminación de pesos libres con las manos cerradas.
    g.bundle(folder / "sombras-0576.js", shade[:-16384])
    st.select_body("0576", folder)
    if code in {"0032", "0043"}:
        from titan import titan_geometry

        body, indices, _, _ = titan_geometry(VISOR)
        v = np.frombuffer(body, "<f4").reshape(-1, 17).copy()
        patch = np.frombuffer(read_asset(VISOR / f"palmas-{code}.js"), "<f4").reshape(
            -1, 4
        )
        v[patch[:, 0].astype(int), :3] = patch[:, 1:]
        st.titan = st.ctx.vertex_array(
            st.pg,
            [
                (
                    st.ctx.buffer(v.tobytes()),
                    "3f 3f 2f 1f 4f 4f",
                    "pos",
                    "nor",
                    "texcoord",
                    "kind",
                    "joints",
                    "weights",
                )
            ],
            st.ctx.buffer(indices),
        )

    st.bg["gym"].value = st.pg["gym"].value = 5.0
    tex = st.ctx.texture((128, 128), 1, shade[-16384:])
    tex.repeat_x = tex.repeat_y = False
    tex.use(11)
    if "huella" in st.bg:
        st.bg["huella"].value = 11
    data = read_asset(VISOR / f"barra-guia-{code}.js")
    n, m = map(int, np.frombuffer(data, "<u4", 2))
    st.set_machine(
        (
            np.frombuffer(data, "<f4", 17 * n, 8).reshape(n, 17),
            np.frombuffer(data, "<u4", m, 8 + n * 68),
        )
    )
    font = ImageFont.truetype(
        subprocess.check_output(
            ["fc-match", "-f", "%{file}", "Liberation Sans:style=Bold"]
        ).decode(),
        26,
    )
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "960x900",
        "-r",
        str(FPS),
        "-i",
        "-",
    ]
    if (ROOT / f"{name}.mp3").exists():
        cmd += ["-i", str(ROOT / f"{name}.mp3"), "-c:a", "aac", "-b:a", "192k"]
    cmd += [
        "-vcodec",
        "libx264",
        "-preset",
        "veryfast",
        "-threads",
        "5",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(folder / "0032.mp4"),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i, (meta, pose) in enumerate(plans(code, name)):
            if i % 120 == 0:
                print(i // FPS, flush=True)
            a, e = meta["yaw"], meta["pitch"]
            eye = [np.sin(a) * np.cos(e), -np.cos(a) * np.cos(e), np.sin(e)]
            right = [np.cos(a), np.sin(a), 0]
            r = meta["extent"]
            cam = {
                "center": meta["center"],
                "rightV": right,
                "upV": np.cross(eye, right),
                "eye": eye,
                "extent": [r * 960 / 900, r],
            }
            if code == "0043":
                for key, foot in zip(["pieL", "pieR"], meta["feet"]):
                    st.bg[key].value = tuple(foot)
            im = st.render(cam, pose, meta["frame"] / 72)
            if i == 24:
                im.resize((480, 450)).save(folder / "0032.jpg", quality=94)
            d = ImageDraw.Draw(im, "RGBA")
            title = meta["chapter"]
            d.rounded_rectangle(
                (24, 22, 60 + font.getlength(title), 76), 10, fill=(10, 11, 13, 220)
            )
            d.text((42, 48), title, font=font, anchor="lm", fill="#ffd13d")
            d.rounded_rectangle((24, 823, 936, 882), 12, fill=(10, 11, 13, 222))
            d.text((480, 852), meta["caption"], font=font, anchor="mm", fill="white")
            d.rectangle((0, 895, 960 * meta["progress"], 899), fill="#ffd13d")
            proc.stdin.write(im.tobytes())
    if proc.returncode:
        raise RuntimeError("FFmpeg")
    for src, dst in [("0032.jpg", VISOR), ("0032.mp4", ROOT / "mp4")]:
        g.shutil.copyfile(folder / src, dst / ("guia-" + src.replace("0032", code)))


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        render(Path(folder))
