"""Planos articulares y tipos de agarre para los dibujos ocluidos del lote."""

import numpy as np
from maquinas import MAQUINAS, signal_machine

FRONTAL = {"0041", "0310", "0387", "0392", "0415"}
LATERAL = {"0311", "0334", "0355", "0396"}
PRESS = {"0361", "0388", "0427", "0438", "1457"}
CURL = {
    "0031",
    "0038",
    "0080",
    "0106",
    "0285",
    "0294",
    "0298",
    "0313",
    "0382",
    "0393",
    "0425",
    "0439",
    "1671",
    "1678",
    "2321",
}
UNILATERAL = {"0355", "0423", "0425", "0864", "1671"}
ALTERNATE = {"0285", "0298", "0313", "0387", "0415"}


def signal(raw, code):
    if code in MAQUINAS:
        curve = signal_machine(raw, code)
        return np.column_stack((curve, curve)), 0
    heights = (raw[:, [11, 12], 4] - raw[:, [15, 16], 4]) / np.maximum(
        0.12, raw[:, [23, 24], 4] - raw[:, [11, 12], 4]
    )
    if code == "1689":
        reach = np.linalg.norm(raw[:, [15, 16], 3:5] - raw[:, [11, 12], 3:5], axis=2)
        difference = reach[:, 0] - reach[:, 1]
        left = (difference - difference.min()) / max(0.001, np.ptp(difference))
        return np.column_stack((left, 1 - left)), int(left[0] < 0.5)
    if code == "0095":
        # Referencia fija al suelo. Una elevación simultánea de hombros y barra
        # queda oculta al medir la muñeca respecto al hombro.
        heights = raw[:, [27, 28], 4].mean(1)[:, None] - raw[:, [15, 16], 4]
    if code == "0432":
        trunk = raw[:, [23, 24], 4].mean(1) - raw[:, [11, 12], 4].mean(1)
        heights = np.column_stack((trunk, trunk))
    if code == "0109":
        heights = np.repeat(heights[:, 1, None], 2, axis=1)
    amplitude = np.ptp(heights, axis=0)
    active = int(np.argmax(amplitude))
    if code == "0423":
        active = int(np.argmax(heights.max(0)))
    if code in UNILATERAL or code in {"0361", "0388"}:
        param = (heights - heights.min(0)) / np.maximum(0.025, amplitude)
        param[:, 1 - active] = 0.0
    elif code in ALTERNATE:
        param = (heights - heights.min(0)) / np.maximum(0.025, amplitude)
        if code == "0415" and np.all(param[0] == param[0, 0]):
            param[:, 1] = 1 - param[:, 0]
    else:
        # Un lado ocluido puede mostrar la mano sobre el pecho en la primera pose.
        confidence = raw[:, [15, 16], 5].mean(0)
        mix = (amplitude + 0.01) ** 2 * confidence
        curve = np.average(heights, axis=1, weights=mix)
        curve = (curve - curve.min()) / max(0.025, np.ptp(curve))
        param = np.column_stack((curve, curve))
    return param, active


def vec(az, angle, sg):
    a, b = np.deg2rad([az, angle])
    return np.array([sg * np.sin(a) * np.sin(b), -np.cos(a) * np.sin(b), -np.cos(b)])


def arm(code, sg, s, upper, fore, enabled=True):
    if not enabled:
        return upper, fore
    if code in FRONTAL or code in LATERAL:
        az = 9 if code in FRONTAL else 83
        angle = 10 + 83 * s
        return vec(az, angle, sg), vec(az - 6, angle + 11, sg)
    if code in CURL:
        az = 30 if code in {"2321", "0393"} else -24 if code == "0298" else 2
        if code == "0038":
            return vec(2, 5 - 30 * s, sg), vec(0, 20 + 117 * s, sg)
        return vec(17, 9 + 8 * s, sg), vec(az, 16 + 123 * s, sg)
    if code in PRESS:
        spread = (
            81 if code in {"0438", "1457"} else 64 if code in {"0361", "0388"} else 28
        )
        return vec(spread, 68 + 80 * s, sg), vec(-spread * 0.36, 155 + 18 * s, sg)
    if code == "0109":
        # Húmero elevado en el plano de la escápula, antebrazo gira desde
        # delante de la vertical hasta detrás de la coronilla.
        return vec(12, 149 + 6 * s, sg), vec(0, -106 - 66 * s, sg)
    if code == "0423":
        return vec(12, 153 + 14 * s, sg), vec(3, -42 - 129 * s, sg)
    if code in {"0119", "0437"}:
        return vec(88, 15 + 83 * s, sg), vec(-59, 18 + 52 * s, sg)
    if code == "1664":
        return vec(85, 78 + 14 * s, sg), vec(70 - 154 * s, 99 + 38 * s, sg)
    if code == "0864":
        return vec(82, 72 + 12 * s, sg), vec(0, 85 + 86 * s, sg)
    return upper, fore
