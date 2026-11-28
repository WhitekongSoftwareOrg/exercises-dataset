"""Mide el mayor desplazamiento angular entre dos fotogramas consecutivos, incluido el cierre."""

import base64
import gzip
from pathlib import Path

import numpy as np
from scipy.spatial.transform import Rotation as R

from contacto_brazos import deform, intersect, masks
from escena import PROPS
from escena import mesh as scene_mesh
from maquinas import MAQUINAS, grip, hip, leg_pivot, plate_normal, sled_face
from movimiento import Rig

HERE = Path(__file__).resolve().parent
OUT = HERE.parent


def read_floats(path):
    encoded = path.read_text("ascii").split(',"', 1)[1].split('"')[0]
    return np.frombuffer(gzip.decompress(base64.b64decode(encoded)), dtype="<f4")


def read_track(path):
    return read_floats(path).reshape(-1, 2, 64, 4)


def tracks(pals):
    q, d = pals[:, 0].astype(float), pals[:, 1].astype(float)
    shift = 2 * (
        q[:, :, 3:] * d[:, :, :3]
        - d[:, :, 3:] * q[:, :, :3]
        + np.cross(q[:, :, :3], d[:, :, :3])
    )
    return q, shift


def jumps(q):
    q = q / np.linalg.norm(q, axis=-1, keepdims=True)
    return np.rad2deg(
        2 * np.arccos(np.clip(abs((q * np.roll(q, 1, axis=0)).sum(-1)), 0, 1))
    )


def audit_machine(code, mesh, pal, q, t):
    rig = Rig(mesh)
    moving = len(rig.names) + 1
    load = moving + 1
    carried = code in {"0576", "0198"}
    errors = []
    for sign, side in [(1, ".L"), (-1, ".R")]:
        n = "Mano" + side
        i = rig.names.index(n)
        hand = (
            R.from_quat(q[:, i]).apply(rig.h[n] + [-sign * 0.021, -0.022, -0.078])
            + t[:, i]
        )
        k = moving if carried else len(rig.names)
        handle = R.from_quat(q[:, k]).apply(grip(code, 0, sign)) + t[:, k]
        errors.append(np.linalg.norm(hand - handle, axis=1).max())
    if max(errors) > 0.002:
        raise ValueError(f"{code}: la palma pierde el agarre")
    if code == "0198" and np.max(abs(t[:, moving, 2] + t[:, load, 2])) > 0.002:
        raise ValueError("0198: la longitud de cable no se conserva")
    primary = mesh["names"][mesh["j"][:, 0]]
    contacts = []
    if code == "0739":
        from auditar_prensa import comprobar, preparar

        press = preparar(mesh)
    seats = []
    for frame_index in range(len(pal)):
        v = deform(mesh, pal[frame_index])
        if code == "0739":
            comprobar(press, v, q[frame_index], t[frame_index], moving, frame_index + 1)
        patch = (
            (mesh["cloth"] > 0)
            & (abs(v[:, 0]) < 0.19)
            & (v[:, 1] > -0.12)
            & (v[:, 1] < 0.125)
        )
        seats.append(v[patch, 2].min() - (hip(code)[2] - 0.134))
        if code not in {"0585", "0739"}:
            continue
        transform = R.from_quat(q[frame_index, moving])
        for side in [".L", ".R"]:
            if code == "0739":
                plate = sled_face(0) + t[frame_index, moving]
                foot = np.isin(primary, ["Pie" + side, "Metatarso" + side])
                contacts.append(np.max((v[foot] - plate) @ plate_normal()))
            else:
                roller = (
                    transform.apply(leg_pivot(rig) + [0.0, -0.125, -0.353])
                    + t[frame_index, moving]
                )
                contacts.append(
                    np.linalg.norm(
                        (v[primary == "Pierna" + side] - roller)[:, 1:], axis=1
                    ).min()
                    - 0.067
                )
    if max(abs(np.array(seats))) > 0.026 or (
        contacts and max(abs(np.array(contacts))) > 0.02
    ):
        raise ValueError(f"{code}: revisar el apoyo de asiento, rodillo o plataforma")


def audit(row, mesh, folder):
    code = row["id"]
    pal = read_track(folder / (code + ".js"))
    q, t = tracks(pal)
    names = list(mesh["names"])
    angles = jumps(q[:, : len(names)])
    peak = float(angles.max())
    if len(pal) != row["frames"] or not np.isfinite(angles).all() or peak > 30:
        raise ValueError(f"{code}: discontinuidad angular de {peak:.2f}°")
    if code in MAQUINAS:
        audit_machine(code, mesh, pal, q, t)
    head = dict(zip(names, mesh["head"]))

    def point(n, p):
        i = names.index(n)
        return R.from_quat(q[:, i]).apply(p) + t[:, i]

    if code == "0662":
        chest = point("Tórax", head["Tórax"])
        bottom = chest[:, 2].argmin()
        for s in (".L", ".R"):
            wrist = point("Mano" + s, head["Mano" + s])
            knuckle = point("Medio 1" + s, head["Medio 1" + s])
            elbow = point("Antebrazo" + s, head["Antebrazo" + s])
            shoulder = point("Brazo" + s, head["Brazo" + s])
            if (
                max(np.linalg.norm(p - p[0], axis=1).max() for p in (wrist, knuckle))
                > 0.002
            ):
                raise ValueError(f"0662: la mano {s} se desplaza durante el apoyo")
            if (wrist[:, 1] - shoulder[:, 1]).min() < 0.08 or np.linalg.norm(
                elbow[bottom, :2] - wrist[bottom, :2]
            ) > 0.065:
                raise ValueError(
                    f"0662: revisar la posición de la mano {s} respecto al hombro y el codo"
                )
    if code in {"0109", "0432", "1689", "0095"}:
        left = point("Mano.L", head["Mano.L"])
        right = point("Mano.R", head["Mano.R"])
        bar = t[:, len(names) + PROPS.index("barra")]
        if code == "0095":
            if (
                np.ptp(left[:, 0] - right[:, 0]) > 0.003
                or np.ptp(bar[:, 1]) > 0.005
                or np.ptp(bar[:, 2]) < 0.035
            ):
                raise ValueError(
                    "0095: comprobar separación de manos y elevación vertical"
                )
        elif code == "1689":
            if (
                np.corrcoef(left[:, 1], right[:, 1])[0, 1] > -0.95
                or min(np.ptp(left[:, 1]), np.ptp(right[:, 1])) < 0.34
            ):
                raise ValueError("1689: comprobar alternancia y alcance de los puños")
        else:
            equipment = ["barra"] if code == "0109" else ["pesa.L", "pesa.R"]
            verts, indices = scene_mesh(mesh)
            triangles = indices.reshape(-1, 3)
            body_mesh = mesh
            primary = mesh["names"][mesh["j"][:, 0]]
            if code == "0109":
                if np.max(bar[:, 1]) > 0.25 or np.min(bar[:, 2]) < 0.88:
                    raise ValueError("0109: recorrido de barra fuera del ajuste")
                patch = read_floats(folder / (row["correctivo"] + ".js")).reshape(-1, 7)
                points = mesh["p"].copy()
                points[patch[:, 0].astype(int)] = patch[:, 1:4]
                body_mesh = dict(mesh, p=points)
                test = primary == "Cabeza"
            else:
                test = mesh["cloth"].astype(bool) | np.isin(
                    primary, ["Pelvis", "Muslo.L", "Muslo.R", "Pierna.L", "Pierna.R"]
                )
                centers = t[:, [len(names) + PROPS.index(n) for n in equipment]]
                if (
                    np.any(centers[:, 0, 0] < 0.12)
                    or np.any(centers[:, 1, 0] > -0.12)
                    or np.ptp(centers[:, :, 2], axis=0).min() < 0.36
                ):
                    raise ValueError(
                        "0432: comprobar carriles y descenso de las mancuernas"
                    )
            faces = mesh["idx"].reshape(-1, 3)
            faces = faces[test[faces].all(1)]
            props = []
            for n in equipment:
                k = len(names) + PROPS.index(n)
                tri = triangles[verts[triangles[:, 0], 9] == k]
                props.append((k, verts[tri, :3].reshape(-1, 3)))
            for fi in np.unique(pal, axis=0, return_index=True)[1]:
                surface = deform(body_mesh, pal[fi])[faces]
                for k, points in props:
                    tool = (R.from_quat(q[fi, k]).apply(points) + t[fi, k]).reshape(
                        -1, 3, 3
                    )
                    nearby = (surface.min(1) <= tool.max((0, 1))).all(1) & (
                        surface.max(1) >= tool.min((0, 1))
                    ).all(1)
                    if nearby.any() and intersect(tool, surface[nearby]):
                        raise ValueError(
                            f"{code}: contacto con el equipo en el fotograma {fi}"
                        )
    checks = {"0355": [".L"], "0795": [".L", ".R"], "0425": [".R"]}
    drift = []
    contact = None
    alignment = None
    for side in checks.get(code, []):
        hand = "Mano" + side
        wrist = point(hand, head[hand])
        if code != "0425":
            torso = R.from_quat(q[:, names.index("Tórax")])
            relative = torso.inv().apply(wrist - point("Tórax", head["Tórax"]))
            drift.append(
                float(np.linalg.norm(relative - relative[0], axis=1).max() * 1000)
            )
        else:
            pinky = head["Meñique 1" + side]
            index = head["Índice 1" + side]
            normal = -np.cross(pinky - index, (pinky + index) / 2 - head[hand])
            normal /= np.linalg.norm(normal)
            actual = R.from_quat(q[:, names.index(hand)]).apply(normal)
            fore = wrist - point("Antebrazo" + side, head["Antebrazo" + side])
            target = np.cross(np.broadcast_to([1, 0, 0], fore.shape), fore)
            target /= np.linalg.norm(target, axis=1, keepdims=True)
            alignment = float(np.sum(target * actual, axis=1).min())
        arm, body = masks(mesh, side)
        contact = 0
        for frame in np.unique(pal, axis=0):
            vertices = deform(mesh, frame)
            contact += intersect(vertices[arm], vertices[body])
        if (
            contact
            or (drift and max(drift) > 2)
            or (alignment is not None and alignment < 0.96)
        ):
            raise ValueError(
                f"{code} {side}: contacto={contact}, deriva={drift}, pronación={alignment}"
            )
    return [
        round(peak, 2),
        round(max(drift), 3) if drift else "",
        contact,
        round(alignment, 5) if alignment is not None else "",
    ]
