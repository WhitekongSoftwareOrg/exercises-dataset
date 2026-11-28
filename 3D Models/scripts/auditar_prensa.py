"""Contacto de talón y antepié y holgura de ambos brazos en la prensa."""

import numpy as np
from scipy.spatial.transform import Rotation

from bastidores import apparatus
from contacto_brazos import intersect
from maquinas import grip, plate_normal, press_handle_axis, sled_face
from movimiento import Rig


def preparar(mesh):
    rig = Rig(mesh)
    v, idx = apparatus("0739", rig)
    faces = idx.reshape(-1, 3)
    verts = v[:, :3]
    grips = np.zeros(len(verts), bool)
    for sign in [-1, 1]:
        rel = verts - grip("0739", 0, sign)
        axial = rel @ press_handle_axis()
        radial = np.linalg.norm(rel - axial[:, None] * press_handle_axis(), axis=1)
        grips |= (
            (radial < 0.021)
            & (axial > -0.081)
            & (axial < 0.103)
            & np.isin(v[:, 8], [3, 4])
        )
    handle = grips[faces].all(1)
    primary = mesh["names"][mesh["j"][:, 0]]
    tris = mesh["idx"].reshape(-1, 3)
    arms = []
    patches = []
    for side in [".L", ".R"]:
        arm = np.isin(
            primary, [k + side for k in ("Brazo", "Antebrazo", "Torsión radio")]
        )
        hand = np.array(
            [
                n.endswith(side)
                and n.split(".")[0].startswith(
                    ("Mano", "Pulgar", "Índice", "Medio", "Anular", "Meñique")
                )
                for n in primary
            ]
        )
        active = (arm | hand)[tris].all(1)
        distal = hand[tris].any(1)
        arms.extend(
            [
                (tris[active & ~distal], False, "brazo" + side),
                (tris[active & distal], True, "mano" + side),
            ]
        )
        p = mesh["p"]
        sole = np.isin(primary, ["Pie" + side, "Metatarso" + side]) & (p[:, 2] < -0.940)
        patches.extend(
            [
                (sole & (p[:, 1] > 0.055), "talón" + side),
                (sole & (p[:, 1] < -0.065), "antepié" + side),
            ]
        )
    return verts, v[:, 9].astype(int), faces, handle, arms, patches


def comprobar(prep, p, rotations, shifts, moving, frame):
    verts, slots, faces, handle, arms, patches = prep
    plate = sled_face(0) + shifts[moving]
    normal = plate_normal()
    for patch, label in patches:
        points = p[patch] - plate
        depth = points @ normal
        along = points @ np.cross(normal, [1, 0, 0])
        if (
            abs(depth.max()) > 0.008
            or max(abs(points[:, 0])) > 0.298
            or max(abs(along)) > 0.2475
        ):
            raise ValueError(f"0739 f{frame}: {label} fuera del apoyo")
    world = Rotation.from_quat(rotations[slots]).apply(verts) + shifts[slots]
    surface = world[faces]
    lo, hi = surface.min(1), surface.max(1)
    for indices, palm, label in arms:
        arm = p[indices]
        nearby = (lo <= arm.max((0, 1))).all(1) & (hi >= arm.min((0, 1))).all(1)
        if palm:
            nearby &= ~handle
        if nearby.any():
            hits = intersect(arm, surface[nearby])
            if hits:
                raise ValueError(
                    f"0739 f{frame}: {hits} intersecciones de {label} con la máquina"
                )
