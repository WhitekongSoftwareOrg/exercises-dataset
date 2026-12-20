"""Mecanismos en metros. El recorrido de la máquina y los contactos usan el mismo sistema de coordenadas."""

import numpy as np
from scipy.spatial.transform import Rotation as R

MAQUINAS = {"0585", "0576", "0198", "0739"}
I = R.identity()
GUIDE = np.array([0.0, -1.0, 1.0]) / np.sqrt(2)
PIVOT = np.array([0.0, 0.11, 0.91])
BAR_Y = -0.19
PRESS_TRAVEL = 0.34
PRESS_SOLE_ANGLE = -113.0
PRESS_HANDLE_ANGLE = -43.0
EXTENSION_HANDLE_ANGLE = -34.0
PRESS_PIVOT_DROP = 0.028


def rx(degrees):
    return R.from_euler("x", degrees, degrees=True)


def hip(code):
    return np.array(
        [
            0.0,
            0.0,
            {"0585": -0.271, "0576": -0.327, "0198": -0.327, "0739": -0.573}[code],
        ]
    )


def lean(code):
    return {"0585": 12.0, "0576": 8.0, "0198": 7.0, "0739": 46.0}[code]


def thigh_vector(sign):
    v = np.array([sign * 0.085, -0.99, -0.115])
    return v / np.linalg.norm(v)


def leg_pivot(rig):
    n = "Muslo.L"
    knee = (
        hip("0585")
        + rig.h[n]
        - rig.h["Pelvis"]
        + np.linalg.norm(rig.t[n] - rig.h[n]) * thigh_vector(1)
    )
    knee[0] = 0.0
    return knee


def sled_ankle(s, sign):
    return (
        hip("0739") + np.array([sign * 0.173, -0.33, 0.39]) + GUIDE * (PRESS_TRAVEL * s)
    )


def sled_face(s):
    center = sled_ankle(s, 0)
    return center + rx(PRESS_SOLE_ANGLE).apply([0, -0.085, -0.116 + PRESS_PIVOT_DROP])


def plate_normal():
    return rx(PRESS_SOLE_ANGLE).apply([0, 0, -1])


def press_handle_axis(angle=PRESS_HANDLE_ANGLE):
    return rx(angle).apply([0, 0.998, -0.061]) / np.hypot(0.998, 0.061)


def grip(code, s, sign):
    if code == "0739":
        return hip(code) + np.array([sign * 0.375, 0.054, -0.062])
    if code == "0576":
        return PIVOT + rx(-25 * s).apply([sign * 0.318, -0.225, -0.744])
    if code == "0198":
        return np.array([sign * 0.364, BAR_Y, 0.677 - 0.445 * s])
    return hip(code) + np.array(
        [sign * 0.302, 0.015, 0.015 if code == "0585" else 0.145]
    )


def mechanism(code, s, rig):
    # Las primeras entradas corresponden al bastidor, la pieza de contacto y la carga.
    # El render de máquina utiliza estos slots en lugar de los accesorios de peso libre.
    if code == "0585":
        pivot = leg_pivot(rig)
        rot = rx(-76 * s)
        lever = (pivot - rot.apply(pivot), rot)
        stack = (np.array([0.0, 0.0, 0.19 * s]), I)
    elif code == "0576":
        rot = rx(-25 * s)
        lever = (PIVOT - rot.apply(PIVOT), rot)
        stack = (np.zeros(3), I)
    elif code == "0198":
        lever = (np.array([0.0, 0.0, -0.445 * s]), I)
        stack = (np.array([0.0, 0.0, 0.445 * s]), I)
    else:
        lever = (GUIDE * PRESS_TRAVEL * s, I)
        stack = (np.zeros(3), I)
    return {"barra": (np.zeros(3), I), "pesa.L": lever, "pesa.R": stack}


def signal_machine(raw, code):
    screen = raw[:, :, 3:5]
    confidence = raw[:, :, 5]
    if code == "0739":
        # En el extremo extendido el carro oculta un tobillo. El visible
        # marca la distancia cadera–plataforma en la proyección lateral.
        reach = np.linalg.norm(screen[:, [27, 28]] - screen[:, [23, 24]], axis=2)
        curve = reach.max(1)
        return (curve - curve.min()) / max(1e-6, np.ptp(curve))
    if code == "0585":
        # Ángulo cadera–rodilla–tobillo en el plano de la referencia.
        a = screen[:, [23, 24]] - screen[:, [25, 26]]
        b = screen[:, [27, 28]] - screen[:, [25, 26]]
        values = -(a * b).sum(2) / np.maximum(
            1e-6, np.linalg.norm(a, axis=2) * np.linalg.norm(b, axis=2)
        )
        weights = np.minimum(confidence[:, [25, 26]], confidence[:, [27, 28]])
    else:
        values = screen[:, [15, 16], 1] - screen[:, [11, 12], 1]
        if code == "0576":
            values = -values
        weights = confidence[:, [15, 16]]
    curve = np.average(values, axis=1, weights=np.maximum(0.01, weights) ** 2)
    if np.ptp(curve) < 0.025:
        raise ValueError(f"{code}: amplitud insuficiente en la referencia")
    return (curve - curve.min()) / np.ptp(curve)


def foot_solution(code, s, sign, rig, side, origin, ik):
    thigh = rig.t["Muslo" + side] - rig.h["Muslo" + side]
    shin = rig.t["Pierna" + side] - rig.h["Pierna" + side]
    if code == "0739":
        shin = rig.press_t["Pierna" + side] - rig.h["Pierna" + side]
        knee, ankle = ik(
            origin,
            sled_ankle(s, sign),
            origin + np.array([sign * 0.055, -0.13, 0.51]),
            np.linalg.norm(thigh),
            np.linalg.norm(shin),
        )
        return knee - origin, ankle - knee, rx(PRESS_SOLE_ANGLE)
    thigh = thigh_vector(sign) * np.linalg.norm(thigh)
    if code == "0585":
        rot = rx(-76 * s)
        return thigh, rot.apply([0.0, -0.08, -0.997]), rx(-62 * s)
    ankle = np.array([sign * 0.166, -0.48, -0.835])
    knee, ankle = ik(
        origin,
        ankle,
        origin + np.array([sign * 0.03, -0.48, 0.02]),
        np.linalg.norm(thigh),
        np.linalg.norm(shin),
    )
    return knee - origin, ankle - knee, I


def wrist_solution(code, s, sign, rig, side, basis):
    # Orientar los nudillos con el mango y quitar el desplazamiento muñeca–centro de palma.
    idx = rig.h["Índice 1" + side]
    pinky = rig.h["Meñique 1" + side]
    rest = basis(pinky - idx, (idx + pinky) * 0.5 - rig.h["Mano" + side])
    if code == "0576":
        forward = np.array([0.0, -0.85, 0.20 + 0.2 * s])
        across = np.array([sign, 0.0, 0.0])
    elif code == "0198":
        forward = np.array([0.0, -0.24, 0.97])
        across = np.array([sign, 0.0, 0.0])
    else:
        forward = np.array([0.0, -0.12, -1.0])
        across = np.array([0.0, 1.0, 0.0])
    rotation = (
        rx(PRESS_HANDLE_ANGLE)
        if code == "0739"
        else basis(across, forward) * rest.inv()
    )
    if code == "0585":
        rotation = rx(EXTENSION_HANDLE_ANGLE)
    grip_offset = np.array([-0.021 * sign, -0.022, -0.078])
    return grip(code, s, sign) - rotation.apply(grip_offset), rotation
