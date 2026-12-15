"""Orienta el plano de la palma a lo largo de todo el ciclo de flexión."""

import itertools

import numpy as np
from scipy.spatial.transform import Rotation as R

from maquinas import MAQUINAS
from movimiento import X, Y, basis, ease, swing, timeline, unit
from perfiles import CURL, UNILATERAL


def project(axis, fore):
    return axis - (axis @ fore) * fore


def signed(a, b, axis):
    return np.arctan2(axis @ np.cross(a, b), a @ b)


def carry(directions, initial):
    """Transporte paralelo y cierre periódico para un agarre fijo durante el ciclo."""
    side = [unit(project(initial, directions[0]))]
    for a, b in itertools.pairwise(directions):
        side.append(swing(a, b).apply(side[-1]))
    closing = swing(directions[-1], directions[0]).apply(side[-1])
    residual = signed(closing, side[0], directions[0])
    return [
        R.from_rotvec(fore * residual * i / len(side)).apply(v)
        for i, (fore, v) in enumerate(zip(directions, side))
    ]


def solve_wrists(rig, doc, frames, forearms):
    code, name = doc["id"], doc["name"]
    wrists = [[None, None] for _ in frames]
    if doc["equipment"] == "body weight" and code != "1689":
        return wrists
    for j, side in enumerate((".L", ".R")):
        if (code in UNILATERAL and j != doc["active_side"]) or (
            code == "0377" and j == 1
        ):
            continue
        sg = 1 - 2 * j
        index = rig.h["Índice 1" + side]
        pinky = rig.h["Meñique 1" + side]
        rest = basis(pinky - index, 0.5 * (pinky + index) - rig.h["Mano" + side])
        fore = forearms[:, j]
        reverse = "revers" in name
        neutral = any(
            term in name
            for term in ("hammer", "palms in", "full can", "stiff leg", "cross body")
        )
        if code == "0432":
            neutral = False
        supine = code in CURL and not (neutral or reverse)
        seed = Y if neutral else X * sg * (-1 if supine else 1)
        if np.linalg.norm(project(seed, fore[0])) < 0.35:
            seed = Y
        axes = carry(fore, seed)
        for i, (axis, direction, frame) in enumerate(zip(axes, fore, frames)):
            # Para los curls, el eje radio-cubital acompaña al antebrazo. Los
            # nudillos permanecen transversales al plano de flexión.
            if code in CURL:
                lateral = unit(project(X * sg, direction))
                axis = (
                    unit(np.cross(X, direction))
                    if neutral
                    else (-lateral if supine else lateral)
                )
                if code == "0439":
                    phase = frame[4]
                    roll = (
                        np.pi
                        * sg
                        * (np.clip(phase - 1, 0.0, 1.0) - np.clip(phase - 3, 0.0, 1.0))
                    )
                    axis = R.from_rotvec(direction * roll).apply(-lateral)
            # Las observaciones aisladas aportan un ajuste gradual y acotado.
            # El agarre inverso y las fases del Zottman tienen signo conocido.
            if not reverse and code != "0439":
                measurement = frame[1][j]
                projected = project(measurement, direction)
                strength = min(1.0, np.linalg.norm(projected))
                if strength > 1e-5:
                    angle = signed(axis, unit(projected), direction)
                    agree = ease((np.deg2rad(65) - abs(angle)) / np.deg2rad(35))
                    axis = R.from_rotvec(
                        direction * angle * agree * strength**2 * 0.45
                    ).apply(axis)
            wrists[i][j] = basis(axis, direction) * rest.inv()
    return wrists


def solve_cycle(rig, doc, fps):
    from acciones_modelo import ACCIONES, ciclo_archivado

    if doc["id"] in ACCIONES:
        return list(ciclo_archivado(rig, doc, fps))
    frames = list(timeline(doc, fps))
    fore = []
    for s in (".L", ".R"):
        n = "Antebrazo" + s
        fore.append((rig.names.index(n), unit(rig.t[n] - rig.h[n])))
    bones = [rig.pose(*f, doc) for f in frames]
    if doc.get("perfil_video") in {"inclinado", "hip-thrust-vertical", "apertura-inversa"} or (
        doc["equipment"] == "body weight" and doc["id"] != "1689"
    ):
        return bones
    if doc["id"] in MAQUINAS:
        return bones
    directions = np.array([[rot[k].apply(v) for k, v in fore] for rot, _, _ in bones])
    wrists = solve_wrists(rig, doc, frames, directions)
    return [rig.pose(*f, doc, wrist_rotations=w) for f, w in zip(frames, wrists)]
