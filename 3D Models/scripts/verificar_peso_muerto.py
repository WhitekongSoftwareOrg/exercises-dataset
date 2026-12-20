"""Comprueba la coreografía que usan el visor y la exportación de la fila 106."""

import json
import subprocess

import numpy as np
from auditar_giros import tracks
from scipy.spatial.transform import Rotation
from tecnica_peso_muerto import GROUND, Y_BAR
from video_peso_muerto import FPS, ROOT, plans


def verify():
    poses = np.stack([pose for _, pose in plans()])
    timing = json.loads(
        subprocess.check_output(
            [
                "node",
                "-e",
                "const {cue,duration}=require('./peso-muerto.js');console.log(JSON.stringify({cue,duration}))",
            ],
            cwd=ROOT,
        )
    )
    duration = timing["duration"]
    cue = {k: int(np.ceil(v * FPS)) for k, v in timing["cue"].items()}
    assert len(poses) == int(np.ceil(duration * FPS))
    poses /= np.linalg.norm(poses[:, 0], axis=2)[:, None, :, None]
    q, t = tracks(poses)
    bar = t[:, 58] + GROUND
    assert np.allclose(bar[:, :2], [0, Y_BAR], atol=0.0001)
    assert np.allclose(bar[cue["feet"] : cue["lift"], 2], 0.234, atol=0.0001)
    assert np.ptp(bar[:, 2]) > 0.63
    j = np.load(ROOT / "assets/modelo.npz")["head"]

    def joint(k):
        return Rotation.from_quat(q[:, k]).apply(j[k]) + t[:, k] + GROUND

    for side, offset in [(1, 0), (-1, 26)]:
        shoulder, elbow, wrist = [joint(k + offset) for k in (13, 14, 16)]
        upper = elbow - shoulder
        lower = wrist - elbow
        cosine = (
            (upper * lower).sum(1)
            / np.linalg.norm(upper, axis=1)
            / np.linalg.norm(lower, axis=1)
        )
        assert np.min(cosine) > np.cos(np.deg2rad(1))
        # La distancia lateral y el radio del agarre permanecen constantes.
        grip = wrist - bar
        held = np.r_[0 : cue["feet"], cue["grip"] : len(poses)]
        assert np.allclose(grip[held, 0], side * 0.312, atol=0.0001)
        assert np.allclose(
            np.linalg.norm(grip[held, 1:], axis=1), np.hypot(0.048, 0.085), atol=0.0003
        )
        knee = joint(10 + offset)
        assert (
            0.05 < side * (knee[cue["tension"] - 1, 0] - knee[cue["knees"], 0]) < 0.06
        )
        assert (
            np.max(np.ptp(joint(11 + offset)[cue["knees"] : cue["tension"]], axis=0))
            < 0.0001
        )
    for slot, sec in [(59, 6), (60, 11), (61, 18), (62, 29), (63, 29)]:
        assert np.isclose(t[FPS * sec, slot, 2], -0.952)
        assert t[40 * FPS, slot, 2] < -5
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_streams",
                "-of",
                "json",
                str(ROOT / "mp4/guia-0032.mp4"),
            ]
        )
    )
    streams = {s["codec_type"]: s for s in info["streams"]}
    assert int(streams["video"]["nb_frames"]) == len(poses)
    assert bar[cue["finish"], 2] > 0.87 and bar[-1, 2] < 0.235
    assert streams["audio"]["codec_name"] == "aac"
    for name in ["audio", "video"]:
        assert abs(float(streams[name]["duration"]) - duration) < 1 / FPS
    print(
        len(poses),
        "fotogramas verificados, recorrido vertical",
        round(np.ptp(bar[:, 2]) * 100, 1),
        "cm",
    )


if __name__ == "__main__":
    verify()
