"""Retarget de un hip thrust vertical filmado de perfil con apoyos fijos."""

import numpy as np
from scipy.ndimage import gaussian_filter1d


GRIP_Y = -0.365
GRIP_Z = 0.223
GRIP_HALF_WIDTH = 0.23


def timeline_hip_thrust(doc, fps):
    sample = np.asarray([pose["body"] for pose in doc["poses"]])
    indices = np.asarray([pose["index"] for pose in doc["poses"]])
    side = {"izquierdo": 0, "derecho": 1}[doc["lado_visible"]]
    joints = [i + side for i in (11, 13, 15, 23, 25, 27)]
    tracked = sample[:, joints, 3:6]
    steps = len(doc["ms"])
    count = round(sum(doc["ms"]) * fps / 1000)
    samples = np.arange(steps)
    motion = np.zeros((steps, len(joints), 2))
    for joint, series in enumerate(tracked.transpose(1, 0, 2)):
        good = series[:, 2] >= 0.5
        if good.sum() < 2:
            raise ValueError(f"No hay suficientes observaciones para el punto {joints[joint]}")
        for axis in range(2):
            motion[:, joint, axis] = np.interp(samples, indices[good], series[good, axis])
    motion = gaussian_filter1d(motion, 1.1, axis=0, mode="wrap")
    shoulder, _, wrist, hip, knee, ankle = motion.transpose(1, 0, 2)
    facing = np.sign(np.median(wrist[:, 0] - shoulder[:, 0]))
    leg_length = np.linalg.norm(knee - hip, axis=1) + np.linalg.norm(ankle - knee, axis=1)
    scale = 0.84 / np.median(leg_length)

    def sagittal(delta):
        return np.column_stack((np.zeros(len(delta)), -facing * delta[:, 0], -delta[:, 1]))

    fore = sagittal(wrist - shoulder)
    trunk = sagittal(shoulder - hip)
    pelvis = scale * sagittal(hip - ankle)
    knee = scale * sagittal(knee - ankle)
    # La altura y el avance de la pelvis definen una fase común, sin recortar
    # la trayectoria al llegar arriba.
    def progress(values):
        span = np.ptp(values)
        if span < 1e-5:
            raise ValueError("La captura no muestra suficiente recorrido de la pelvis.")
        return (values - values.min()) / span

    extension = progress(0.8 * progress(pelvis[:, 2]) + 0.2 * progress(-pelvis[:, 1]))
    trunk[:, 1] *= 1 - 0.80 * extension**2
    # Foot support is fixed in machine space. Screen travel is measured relative
    # to the ankle to remove the camera's slow pan and zoom.
    support = np.array([0.0, -0.06, -0.834])
    pelvis += support + [0, -0.20, 0]
    knee += support
    deltas = np.stack([pelvis, knee, trunk, fore], axis=1)
    time = np.arange(count) * steps / count
    interpolated = np.column_stack([
        np.interp(time, samples, a, period=steps) for a in deltas.reshape(steps, -1).T
    ]).reshape(count, 4, 3)
    extension = np.interp(time, samples, extension, period=steps)
    for i, (hip, knee, trunk, fore) in enumerate(interpolated):
        p = np.zeros((33, 3))
        for j, sign in enumerate((1, -1)):
            p[23 + j] = hip + [sign * 0.11, 0, 0]
            p[11 + j] = p[23 + j] + [sign * 0.10, 0, 0] + trunk
            pole_y = min(knee[1], support[1], hip[1]) - 0.12
            p[25 + j] = [sign * 0.15, pole_y, knee[2]]
            p[27 + j] = support + [sign * 0.19, 0, 0]
            p[13 + j] = p[11 + j] + 0.5 * fore + [sign * 0.035, 0, -0.06]
        yield p, np.zeros((2, 3)), 0, np.repeat(extension[i], 2), i
