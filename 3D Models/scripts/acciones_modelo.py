"""Transferencia de acciones de 3D Models al cuerpo y al pantalón de la galería.

Los archivos guardan transformaciones globales pose × reposo inverso, en metros,
leídas de las escenas de peso muerto 0032, sentadilla DO y flexiones revisadas.
La variante 0043 conserva el tren inferior y sujeta la barra sobre los trapecios.
"""

from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from movimiento import X, ik, mid, swing

ARCHIVO = Path(__file__).resolve().parents[1] / "assets/acciones"
ACCIONES = {"0032", "0043", "0662"}


def cargar(rig, code):
    with np.load(ARCHIVO / (code + ".npz")) as src:
        names = src["names"].tolist()
        order = [names.index(n) for n in rig.names]
        return src["mat"][:, order].astype(float)


def centro_agarre(rig, rot, shift, side):
    a, b = ("Medio " + str(k) + side for k in (1, 3))
    i, j = rig.names.index(a), rig.names.index(b)
    return (rot[i].apply(rig.h[a]) + shift[i] + rot[j].apply(rig.t[b]) + shift[j]) / 2


def barra_espalda(rig, rot, shift, donor):
    torso = rig.names.index("Tórax")
    chest = rot[torso]
    center = chest.apply([0, 0.153, 0.595]) + shift[torso]
    donor_rot, donor_shift = donor
    for side, sign in [(".L", 1), (".R", -1)]:

        def index(n, side=side):
            return rig.names.index(n + side)

        def set_bone(n, rotation, origin, side=side):
            rot[index(n)] = rotation
            shift[index(n)] = origin - rotation.apply(rig.h[n + side])

        target = center + chest.apply([sign * 0.48, 0, 0])
        offset = centro_agarre(rig, donor_rot, donor_shift, side)
        roll = chest * R.from_euler("x", -160, degrees=True)
        hand = index("Mano")
        wrist = target + roll.apply(
            donor_rot[hand].apply(rig.h["Mano" + side]) + donor_shift[hand] - offset
        )
        upper, lower = "Brazo" + side, "Antebrazo" + side
        shoulder = rot[index("Brazo")].apply(rig.h[upper]) + shift[index("Brazo")]
        u, v = rig.t[upper] - rig.h[upper], rig.t[lower] - rig.h[lower]
        elbow, solved = ik(
            shoulder,
            wrist,
            shoulder + chest.apply([sign * 0.24, 0.12, -0.26]),
            np.linalg.norm(u),
            np.linalg.norm(v),
        )
        if np.linalg.norm(solved - wrist) > 0.001:
            raise ValueError("La muñeca no alcanza la barra")
        upper_rot = swing(chest.apply(u), elbow - shoulder) * chest
        hand_rot = roll * donor_rot[hand]
        fore_rot = swing(hand_rot.apply(v), wrist - elbow) * hand_rot
        upper_rot = mid(
            upper_rot, swing(fore_rot.apply(u), elbow - shoulder) * fore_rot, 0.65
        )
        set_bone("Brazo", upper_rot, shoulder)
        set_bone("Antebrazo", fore_rot, elbow)
        radius_head = elbow + fore_rot.apply(
            rig.h["Torsión radio" + side] - rig.h[lower]
        )
        set_bone(
            "Torsión radio", mid(fore_rot, roll * donor_rot[hand], 0.50), radius_head
        )
        for j, n in enumerate(rig.names):
            if n.endswith(side) and n.split(".")[0].split()[0] in (
                "Mano",
                "Medio",
                "Pulgar",
                "Índice",
                "Meñique",
                "Anular",
            ):
                rot[j] = roll * donor_rot[j]
                shift[j] = target + roll.apply(donor_shift[j] - offset)
    return center, chest


def apoyo_flexiones(rig, rot, shift, initial):
    # Apoyo bilateral en el suelo. La muñeca lejana desaparece detrás de la
    # cabeza en el dibujo inferior; mantener el apoyo del dibujo superior.
    initial_rot, initial_shift = initial
    for side, sign in [(".L", 1), (".R", -1)]:
        arm, fore, hand = (n + side for n in ("Brazo", "Antebrazo", "Mano"))
        ia, ib, ih = [rig.names.index(n) for n in (arm, fore, hand)]
        wrist0 = initial_rot[ih].apply(rig.h[hand]) + initial_shift[ih]
        wrist = np.array([sign * 0.419, -0.375, wrist0[2]])
        shoulder = rot[ia].apply(rig.h[arm]) + shift[ia]
        u, v = rig.t[arm] - rig.h[arm], rig.t[fore] - rig.h[fore]
        elbow, solved = ik(
            shoulder,
            wrist,
            wrist + [-sign * 0.025, 0.035, 0.27],
            np.linalg.norm(u),
            np.linalg.norm(v),
        )
        if np.linalg.norm(solved - wrist) > 0.001:
            raise ValueError(
                "El hombro de la flexión queda fuera del alcance del apoyo"
            )
        ra = swing(rot[ia].apply(u), elbow - shoulder) * rot[ia]
        fore_swing = swing(rot[ib].apply(v), wrist - elbow)
        rb = fore_swing * rot[ib]
        radius = "Torsión radio" + side
        ir = rig.names.index(radius)
        radius_head = elbow + rb.apply(rig.h[radius] - rig.h[fore])
        rot[ia], rot[ib], rot[ir] = ra, rb, fore_swing * rot[ir]
        for i, n, origin in [
            (ia, arm, shoulder),
            (ib, fore, elbow),
            (ir, radius, radius_head),
        ]:
            shift[i] = origin - rot[i].apply(rig.h[n])
        for i, n in enumerate(rig.names):
            if n.endswith(side) and n.split(".")[0].split()[0] in (
                "Mano",
                "Medio",
                "Pulgar",
                "Índice",
                "Meñique",
                "Anular",
            ):
                rot[i] = initial_rot[i]
                shift[i] = initial_shift[i] + wrist - wrist0


def ciclo_archivado(rig, doc, fps):
    code = doc["id"]
    mat = cargar(rig, code)
    count = len(mat)
    keys = np.array([rig.h[n] for n in rig.names])
    heads = (mat[:, :, :3, :3] @ keys[:, :, None]).squeeze(-1) + mat[:, :, :3, 3]
    quat = (
        R.from_matrix(mat[:, :, :3, :3].reshape(-1, 3, 3))
        .as_quat()
        .reshape(count, -1, 4)
    )
    # Los ciclos empiezan en la primera postura de la referencia; alinear la
    # segunda postura con la altura del pecho, incluso si se sostiene varios frames.
    heights = heads[:, rig.names.index("Tórax"), 2]
    far = np.abs(heights - heights[0])
    plateau = np.flatnonzero(far >= far.max() - 0.001)
    peak = int(plateau[np.argmin(abs(plateau - count / 2))])
    durations = np.asarray(doc["ms"])
    anchor_ms = durations[: doc["poses"][1]["index"]].sum()
    duration = durations.sum()
    frames = round(duration * fps / 1000)
    times = np.interp(
        np.arange(frames) * duration / frames,
        [0, anchor_ms, duration],
        [0, peak, count],
    )
    donor = None
    if code == "0043":
        # Agarre cerrado de la barra de la acción original de peso muerto.
        pose = cargar(rig, "0032")[0]
        donor = (R.from_matrix(pose[:, :3, :3]), pose[:, :3, 3])
    if code == "0662":
        donor = (R.from_quat(quat[0]), mat[0, :, :3, 3])
    for time in times:
        a = int(time)
        b = (a + 1) % count
        t = time - a
        qa, qb = quat[a], quat[b]
        aligned = qb * np.where(np.sum(qa * qb, axis=1, keepdims=True) < 0, -1.0, 1.0)
        rot = R.from_quat((1 - t) * qa + t * aligned)
        shift = (1 - t) * heads[a] + t * heads[b] - rot.apply(keys)
        props = {}
        if code == "0043":
            props["barra"] = barra_espalda(rig, rot, shift, donor)
        elif code == "0032":
            left, right = [centro_agarre(rig, rot, shift, s) for s in (".L", ".R")]
            props["barra"] = ((left + right) / 2, swing(X, left - right))
        elif code == "0662":
            apoyo_flexiones(rig, rot, shift, donor)
        yield rot, shift, props
