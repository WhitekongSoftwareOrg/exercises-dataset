"""Comprueba el ciclo original, la trayectoria y el vídeo de la guía 0043."""

import json
import subprocess

import numpy as np
from auditar_giros import tracks
from iluminacion import VISOR, read_asset
from scipy.spatial.transform import Rotation as R
from video_peso_muerto import FPS, ROOT, plans


def verify():
    ref = np.frombuffer(read_asset(VISOR / "0043.js"), "<f4").reshape(72, 2, 64, 4)
    frames = np.stack([pose for _, pose in plans("0043", "sentadilla")])
    assert len(frames) == 84 * FPS
    # La guía solo modifica brazos y manos y añade las marcas desde el canal 59.
    original = np.r_[0:13, 32:39, 58]
    for i in range(3):
        assert np.allclose(
            frames[i * 72 : (i + 1) * 72, :, original], ref[:, :, original], atol=1e-6
        )
    frames /= np.linalg.norm(frames[:, 0], axis=2)[:, None, :, None]
    q, t = tracks(frames)
    joints = np.load(ROOT / "assets/modelo.npz")["head"]

    def point(bone):
        return R.from_quat(q[:, bone]).apply(joints[bone]) + t[:, bone]

    for side, h in [(1, 16), (-1, 42)]:
        wrist = point(h)
        arm = wrist - point(h - 2)
        # Los nudillos llevan la misma corrección lateral que la malla de la palma.
        palm = (
            np.mean([point(h + k) for k in (4, 7, 10, 13)], axis=0)
            + [side * 0.035, 0, 0]
            - wrist
        )
        cosine = (
            (palm * arm).sum(1)
            / np.linalg.norm(arm, axis=1)
            / np.linalg.norm(palm, axis=1)
        )
        assert np.min(cosine) > np.cos(np.deg2rad(18))
        local = wrist - t[:, 58]
        assert np.ptp(local[:, 0]) < 0.0001
        assert np.ptp(np.linalg.norm(local[:, 1:], axis=1)) < 0.0001

    assert np.isclose(t[17 * FPS, 58, 2] - t[24 * FPS, 58, 2], 0.081, atol=0.001)
    for slot, sec in [(59, 32), (60, 18), (61, 47), (62, 62), (63, 76)]:
        assert t[sec * FPS, slot, 2] > -2 and t[0, slot, 2] < -5
    assert np.max(abs(t[69 * FPS :, 58, 1] + 0.017)) < 0.0002
    assert np.ptp(t[69 * FPS :, 58, 2]) > 0.48
    video = ROOT / "mp4/guia-0043.mp4"
    streams = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", str(video)]
        )
    )["streams"]
    assert {s["codec_type"] for s in streams} == {"audio", "video"}
    assert all(abs(float(s["duration"]) - 84) < 1 / FPS for s in streams)
    assert int(
        next(s for s in streams if s["codec_type"] == "video")["nb_frames"]
    ) == len(frames)
    print(
        len(frames),
        "fotogramas, agarre de ambas manos, tres ciclos y cinco guías verificados",
    )


if __name__ == "__main__":
    verify()
