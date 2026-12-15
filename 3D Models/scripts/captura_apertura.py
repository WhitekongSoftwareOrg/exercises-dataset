"""Reconstruye por separado hombro, codo y muñeca para cada brazo."""

import numpy as np
from scipy.ndimage import gaussian_filter1d


CONNECTOR_HEIGHT = 0.115


def pulley_anchor(sign):
    return np.array([sign * 1.06, -0.84, 1.15 + sign * 0.035])


def unit(vectors):
    return vectors / np.maximum(np.linalg.norm(vectors, axis=-1, keepdims=True), 1e-8)


def timeline_apertura(doc, fps):
    rows = doc["poses"]
    index = np.array([row["index"] for row in rows])
    body = np.asarray([row["body"] for row in rows])
    screen = body[:, :, 3:5]
    world = body[:, :, [0, 2, 1]] * [1, 1, -1]
    across = world[:, 11] - world[:, 12]
    across[:, 2] = 0
    across = unit(across)
    forward = np.cross([0, 0, 1], across)
    width = np.maximum(np.linalg.norm(screen[:, 11] - screen[:, 12], axis=1), 0.03)
    samples = np.arange(len(doc["ms"]))
    count = round(sum(doc["ms"]) * fps / 1000)
    frames = np.arange(count) * len(samples) / count

    separation = np.linalg.norm(screen[:, 15] - screen[:, 16], axis=1) / width
    separation = gaussian_filter1d(separation, 1.2, mode="wrap")
    narrow, wide = np.percentile(separation, [12, 85])
    if wide - narrow < 0.2:
        raise ValueError("No se distinguen las posiciones abierta y cerrada.")
    closing = (wide - separation) / (wide - narrow)
    moving = index[closing >= 0.14]
    closed = index[closing >= 0.91]
    start, finish = moving[0], moving[-1]
    first_closed, last_closed = closed[0], closed[-1]

    def ramp(begin, end):
        t = np.clip((frames - begin) / max(end - begin, 1), 0, 1)
        return 0.5 - 0.5 * np.cos(np.pi * t)

    # Una fase continua para ambos brazos elimina las correcciones de sentido
    # de los puntos individuales. Las posturas extremas conservan su asimetría.
    phase = ramp(start, first_closed) * (1 - ramp(last_closed, finish))
    open_mask = closing <= 0.20
    closed_mask = closing >= 0.84

    arms = []
    for side in range(2):
        segments = []
        for start, end in ((11 + side, 13 + side), (13 + side, 15 + side)):
            delta = world[:, end] - world[:, start]
            observed = screen[:, end] - screen[:, start]
            lateral = np.sum(delta * across, axis=1)
            depth = np.sum(delta * forward, axis=1)
            elevation = -observed[:, 1] * 0.37 / width - 0.18 * depth
            # El encuadre gira durante la toma. Se usa el eje de hombros 3D
            # para el plano horizontal y la imagen para la altura articular.
            vectors = unit(np.column_stack((lateral, depth, elevation)))
            confidence = np.minimum(body[:, start, 5], body[:, end, 5])
            endpoints = []
            for mask in (open_mask, closed_mask):
                good = mask & (confidence >= 0.55)
                if not good.any():
                    raise ValueError(f"Sin observaciones suficientes para {start}–{end}.")
                endpoints.append(unit(np.average(vectors[good], axis=0, weights=confidence[good])))
            a, b = endpoints
            # Interpolar la componente lateral y la altura en un único
            # sentido. La profundidad conserva la longitud del segmento.
            lateral = a[0] + phase * (b[0] - a[0])
            elevation = a[2] + phase * (b[2] - a[2])
            depth = -np.sqrt(np.maximum(0, 1 - lateral**2 - elevation**2))
            segments.append(np.column_stack((lateral, depth, elevation)))
        arms.append(segments)

    for i in range(count):
        p = np.zeros((33, 3))
        for j, sign in enumerate((1, -1)):
            upper, fore = arms[j]
            p[11 + j] = [sign * 0.21, 0, 0.50]
            p[23 + j] = [sign * 0.10, 0, 0]
            p[13 + j] = p[11 + j] + 0.266 * upper[i]
            p[15 + j] = p[13 + j] + 0.267 * fore[i]
        yield p, np.zeros((2, 3)), 0, np.zeros(2), i
