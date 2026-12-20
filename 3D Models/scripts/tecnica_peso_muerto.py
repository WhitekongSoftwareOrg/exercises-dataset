"""Trayectoria de la guía 0032. Unidades en metros, Z vertical."""

import numpy as np
from auditar_giros import tracks
from escena import palette
from iluminacion import VISOR, read_asset
from movimiento import swing
from scipy.optimize import brentq
from scipy.spatial.transform import Rotation as R

Y_BAR = -0.085
GROUND = np.array([0, 0, 0.952])


def rx(a):
    return R.from_rotvec([a, 0, 0])


def hand_patch():
    # Alinear los metacarpianos con el antebrazo sin inclinar el túnel del agarre.
    # La corrección paralela al eje de la barra conserva el diámetro del puño.
    from iluminacion import posed
    from titan import titan_geometry

    body, indices, _, grips = titan_geometry(VISOR)
    v = np.frombuffer(body, "<f4").reshape(-1, 17)
    track = np.frombuffer(read_asset(VISOR / "0032.js"), "<f4").reshape(-1, 2, 64, 4)
    world, _ = posed(v, track[0], False)
    patch = []
    for side, hand in [(1, 16), (-1, 42)]:
        ids = np.unique(np.frombuffer(indices, "<u4")[:grips])
        ids = ids[(v[ids, 9] >= hand) & (v[ids, 9] < hand + 16)]
        depth = np.clip((0.319 - world[ids, 2]) / 0.094, 0, 1)
        keep = depth > 0
        ids = ids[keep]
        local = v[ids, :3].copy()
        delta = side * 0.040 * depth[keep]
        q = track[0, 0, v[ids, 9].astype(int)]
        local += (
            R.from_quat(q).inv().apply(np.column_stack([delta, delta * 0, delta * 0]))
        )
        patch.append(np.column_stack([ids, local]))
    return np.vstack(patch).astype("<f4")


def generate():
    asset = np.load(VISOR.parent / "assets/modelo.npz")
    j = asset["head"].astype(float)
    source = np.frombuffer(read_asset(VISOR / "0032.js"), "<f4").reshape(-1, 2, 64, 4)
    q, t = tracks(source)
    base = R.from_quat(q[0])
    donor = base[:58].apply(j) + t[0, :58] + GROUND
    length = lambda a, b: np.linalg.norm(j[b] - j[a])
    arm = length(13, 14) + length(14, 16)

    def pose(u, opening=1):
        # Cadenas desde el pie fijo. La tibia se retira antes de extender la cadera.
        x = 0.16 + 0.054 * opening * (1 - u) + 0.009 * u
        ankle = j[11] + GROUND
        shin = np.sqrt(length(10, 11) ** 2 - (x - ankle[0]) ** 2)
        thigh = np.sqrt(length(9, 10) ** 2 - (x - j[9, 0]) ** 2)
        a = (
            0.37 * (1 - u) ** 3
            + 0.17 * np.exp(-((u / 0.075) ** 2))
            + 0.145 * np.exp(-(((u - 0.676) / 0.206) ** 2))
            - 0.027 * u**6
        )
        b = 1.24 * (1 - u) + 0.065 * u - 0.13 * np.sin(np.pi * u) ** 3
        knee = np.array([x, ankle[1] - shin * np.sin(a), ankle[2] + shin * np.cos(a)])
        root = np.array(
            [j[9, 0], knee[1] + thigh * np.sin(b), knee[2] + thigh * np.cos(b)]
        )

        def shoulder(angle):
            return root + rx(angle).apply(j[13] - j[9])

        # La muñeca sigue la línea del brazo. El centro de la barra está
        # desplazado hacia la palma respecto al eje de los nudillos.
        def reach(angle):
            origin = shoulder(angle)
            dy = Y_BAR - origin[1]
            span = np.sqrt(arm**2 - (0.312 - origin[0]) ** 2) + 0.085
            dz = np.sqrt(span**2 + 0.048**2 - dy**2)
            roll = np.arctan2(dy, dz) - np.arctan2(0.048, span)
            return origin[2] - dz, roll

        bottom = (
            brentq(lambda angle: reach(angle)[0] - 0.234, 0, 1.9) if u == 0 else None
        )
        angle = bottom if u == 0 else low * (1 - u**1.25)
        z, roll = reach(angle)
        trunk = rx(angle)
        rot = [trunk] * 58
        shift = np.tile(root - trunk.apply(j[9]), (58, 1))

        def put(k, r, at):
            rot[k] = r
            shift[k] = at - r.apply(j[k])

        for offset, side in [(0, 1), (26, -1)]:
            mirror = np.array([side, 1, 1])
            for k, origin, end in [(9, root, knee), (10, knee, ankle)]:
                idx = k + offset
                rotation = swing(j[idx + 1] - j[idx], (end - origin) * mirror)
                put(idx, rotation, origin * mirror)
            rot[8 + offset] = rot[10 + offset]
            shift[8 + offset] = shift[10 + offset]
            for k in (11, 12):
                put(k + offset, R.identity(), j[k + offset] + GROUND)
            # Mantener la forma del puño de Titan y girarlo alrededor de la barra.
            grip = np.array([side * 0.326, Y_BAR, z])
            wrist = grip + rx(roll).apply([-side * 0.014, -0.048, 0.085])
            start = shoulder(angle) * mirror
            elbow = start + (wrist - start) * length(13, 14) / arm
            for k, origin, end in [(13, start, elbow), (14, elbow, wrist)]:
                idx = k + offset
                ref = 16 + offset if k == 14 else idx + 1
                r = swing(donor[ref] - donor[idx], end - origin) * base[idx]
                put(idx, r, origin)
            rot[15 + offset] = rot[14 + offset]
            shift[15 + offset] = shift[14 + offset]
            for k in range(16 + offset, 32 + offset):
                put(
                    k,
                    rx(roll) * base[k],
                    wrist + rx(roll).apply(donor[k] - donor[16 + offset]),
                )
        result = palette(
            rot, shift - GROUND, {"barra": ([0, Y_BAR, z - 0.952], R.identity())}
        )
        return result, angle

    _, low = pose(0)
    # 37 muestras ascendentes, descenso simétrico y apertura independiente.
    lift = [pose(i / 36)[0] for i in range(37)]
    return np.stack(
        lift
        + lift[-2:0:-1]
        + [pose(0, i / 12)[0] for i in range(13)]
        + [pose(i / 36, 0)[0] for i in range(37)]
    )
