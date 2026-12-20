"""Guía 0043. Conserva el ciclo de la galería y añade las demostraciones."""

import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np
from auditar_giros import tracks
from bastidores import CHROME, FRAME, GOLD, PLATE, RUBBER, Builder
from escena import palette
from generar_lote import bundle, geometry_bytes
from iluminacion import VISOR, bake, read_asset
from movimiento import ik, swing
from scipy.spatial.transform import Rotation as R
from suelo_atleta import FRAGMENT, footprint
from titan import titan_geometry
from video_peso_muerto import render

GROUND = np.array([0, 0, 0.952])


def grip(track, j):
    # Resolver en el sistema de la barra para que los dedos no resbalen.
    q, t = tracks(track)
    base = R.from_quat(q[0, :58])
    donor = base.apply(j) + t[0, :58] - t[0, 58]

    def solve(i):
        spin = R.from_quat(q[i, 58])
        bar = t[i, 58]
        rot = list(R.from_quat(q[i, :58]))
        shift = t[i, :58].copy()

        def place(k, r, p):
            rot[k] = spin * r
            shift[k] = bar + spin.apply(p) - rot[k].apply(j[k])

        for side, b in [(1, 13), (-1, 39)]:
            e, h = b + 1, b + 3
            a = spin.inv().apply(rot[b].apply(j[b]) + shift[b] - bar)
            low = np.clip((a[2] - donor[b, 2]) / 0.081, 0, 1)
            roll = R.from_euler("x", -39 - 21 * low, degrees=True)
            w = roll.apply(donor[h]) + [-side * 0.145, 0, 0]
            palm = roll.apply([side * 0.010, -0.031, 0.089])
            upper = donor[e] - donor[b]
            lower = donor[h] - donor[e]
            elbow, _ = ik(
                a, w, w - palm * 3, np.linalg.norm(upper), np.linalg.norm(lower)
            )
            place(b, swing(upper, elbow - a) * base[b], a)
            turn = swing(lower, w - elbow)
            for k in (e, e + 1):
                place(k, turn * base[k], elbow + turn.apply(donor[k] - donor[e]))
            for k in range(h, b + 19):
                place(k, roll * base[k], w + roll.apply(donor[k] - donor[h]))
        return palette(rot, shift, {})

    for i, frame in enumerate(track):
        solved = solve(i)
        for b in (13, 39):
            frame[:, b : b + 19] = solved[:, b : b + 19]
    return track


def hand_patch():
    from iluminacion import posed

    source = np.frombuffer(read_asset(VISOR / "0043.js"), "<f4").reshape(-1, 2, 64, 4)[
        :1
    ]
    q, t = tracks(source)
    base = R.from_quat(q[0, :58])
    joints = base.apply(np.load(VISOR.parent / "assets/modelo.npz")["head"]) + t[0, :58]
    body, *_ = titan_geometry(VISOR)
    v = np.frombuffer(body, "<f4").reshape(-1, 17)
    world = posed(v, source[0], False)[0] - GROUND
    patches = []
    for side, e in [(1, 14), (-1, 40)]:
        h = e + 2
        cuff = np.where((v[:, 8] == 13) & (v[:, 9] == e))[0]
        delta = (joints[e] - joints[h]) * 0.11
        patches.append(np.c_[cuff, v[cuff, :3] + base[e].inv().apply(delta)])
        # El antebrazo y la mano son piezas abiertas. Ocultar el borde distal
        # dentro de la muñequera, también cuando la mano rota hacia la barra baja.
        pivot = world[cuff].mean(0) + delta
        axis = joints[h] - joints[e]
        axis /= np.linalg.norm(axis)
        ids = np.where(v[:, 9] == e + 1)[0]
        u = np.clip(((world[ids] - pivot) @ axis + 0.054) / 0.065, 0, 1)
        u = u * u * (3 - 2 * u)
        offset = (pivot - world[ids]) * u[:, None] * 0.88
        quat = q[0, v[ids, 9:13].astype(int)]
        weights = v[ids, 13:] * np.where((quat * quat[:, :1]).sum(2) < 0, -1.0, 1.0)
        skin = R.from_quat((quat * weights[:, :, None]).sum(1))
        patches.append(np.c_[ids, v[ids, :3] + skin.inv().apply(offset)])
        # Centrar la palma sobre la muñeca sin cambiar el cierre alrededor del eje X.
        ids = np.where((v[:, 9] >= h) & (v[:, 9] < h + 16))[0]
        u = np.clip((world[ids, 2] - joints[h, 2]) / 0.079, 0, 1)
        delta = np.zeros((len(ids), 3))
        delta[:, 0] = side * 0.035 * u * u * (3 - 2 * u)
        patches.append(
            np.c_[ids, v[ids, :3] + base[v[ids, 9].astype(int)].inv().apply(delta)]
        )
    return np.vstack(patches).astype("<f4")


def motion():
    source = np.frombuffer(read_asset(VISOR / "0043.js"), "<f4").reshape(72, 2, 64, 4)
    q, t = tracks(source)
    j = np.load(VISOR.parent / "assets/modelo.npz")["head"].astype(float)

    def pose(i=0, low=0, steps=None, stance=None, vertical=False):
        rot = list(R.from_quat(q[i, :58]))
        shift = t[i, :58].copy()
        bar = t[i, 58].copy()
        spin = R.from_quat(q[i, 58])

        def at(k):
            return rot[k].apply(j[k]) + shift[k]

        def orient(k, r, p):
            rot[k] = r
            shift[k] = p - r.apply(j[k])

        def limb(k, m, end, target, pole):
            a, c = at(k), at(m)
            d = at(end)
            mid, point = ik(
                a, target, pole, np.linalg.norm(c - a), np.linalg.norm(d - c)
            )
            orient(k, swing(c - a, mid - a) * rot[k], a)
            orient(m, swing(d - c, point - mid) * rot[m], mid)
            return point

        if low:
            delta = np.array([0, 0.045, -0.081]) * low
            bar += delta
        if steps is not None or stance is not None or vertical:
            # La salida usa tres apoyos. Los pies se anclan mientras se desplaza el tronco.
            up, one, two, three = steps if steps is not None else (1, 1, 1, 1)
            width, turn = stance if stance is not None else (1, 1)
            depth = np.clip((0.01 - at(0)[2]) / 0.445, 0, 1)
            offset = np.array(
                [
                    0.026 * (np.sin(np.pi * two) - np.sin(np.pi * one)),
                    -0.36 + 0.18 * (one + two) if steps is not None else 0,
                    -0.023
                    - 0.063 * (1 - up)
                    - 0.054 * depth
                    - 0.022 * np.sin(np.pi * one)
                    - 0.022 * np.sin(np.pi * two)
                    - 0.022 * (one - two),
                ]
            )
            pivot = at(0)
            tilt = R.identity()
            if vertical:
                y, z = (bar - pivot)[1:]
                tilt = R.from_rotvec(
                    [
                        np.arctan2(y, z)
                        - np.arcsin((-0.017 - pivot[1]) / np.hypot(y, z)),
                        0,
                        0,
                    ]
                )
            bar = pivot + offset + tilt.apply(bar - pivot)
            spin = tilt * spin
            for k in range(58):
                if k in (8, 9, 10, 11, 12, 34, 35, 36, 37, 38):
                    continue
                orient(k, tilt * rot[k], pivot + offset + tilt.apply(at(k) - pivot))
            for s, k in [(1, 9), (-1, 35)]:
                foot = at(k + 2)
                if steps is not None:
                    progress = one if s == 1 else two
                    x = (
                        0.177
                        + 0.076 * progress
                        + (0.022 * three if s == 1 else 0.022 * two)
                    )
                    y = -0.36 * (1 - progress)
                    lift = 0.068 * np.sin(np.pi * progress) + (
                        0.04 * np.sin(np.pi * three) if s == 1 else 0
                    )
                    toe = progress
                else:
                    x = 0.198 + 0.077 * width
                    y = 0
                    lift = 0
                    toe = turn
                goal = np.array([s * x, foot[1] + y, foot[2] + lift])
                hip = at(k) + offset
                orient(k, rot[k], hip)
                # Reubicar la cadena entera antes de resolver para conservar las longitudes.
                shift[k + 1 : k + 3] += offset
                shin = rot[k + 1]
                mid = at(k + 1)
                actual = limb(k, k + 1, k + 2, goal, hip + [s * 0.36, -1.0, 0])
                r = rot[k + 1] * shin.inv()
                orient(
                    k - 1, r * rot[k - 1], at(k + 1) + r.apply(at(k - 1) + offset - mid)
                )
                yaw = R.from_rotvec([0, 0, np.deg2rad(12 * s * toe)])
                orient(k + 3, yaw * rot[k + 3], actual + yaw.apply(at(k + 3) - foot))
                orient(k + 2, yaw * rot[k + 2], actual)
        return palette(rot, shift, {"barra": (bar, spin)})

    frames = list(source)
    frames.extend(pose(low=i / 12) for i in range(13))
    for section in range(4):
        frames.extend(
            pose(steps=[1] * section + [i / 12] + [0] * (3 - section))
            for i in range(13)
        )
    frames.extend(pose(stance=(i / 12, 0)) for i in range(13))
    frames.extend(pose(stance=(1, i / 12)) for i in range(13))
    frames.extend(pose(i, vertical=True) for i in range(37))
    return grip(np.stack(frames), j)


def floor_shader():
    shader = FRAGMENT.replace(
        "uniform float gym;", "uniform float gym; uniform vec3 pieL,pieR;"
    ).replace(
        "  col*=1.-min(shade,.85);",
        """  if(gym==5.){
            vec2 mid=(pieL.xy+pieR.xy)*.5;
            shade=.35*oval(p.xy-mid,vec2(.48,.32));
            shade+=.62*oval(p.xy-pieL.xy,vec2(.094,.19))*exp(-max(0.,pieL.z-.032)*14.);
            shade+=.62*oval(p.xy-pieR.xy,vec2(.094,.19))*exp(-max(0.,pieR.z-.032)*14.);
          }
          col*=1.-min(shade,.85);""",
    )
    (VISOR / "suelo-0043.js").write_text(
        "const sueloSentadilla=" + json.dumps(shader) + ";"
    )


def prepare():
    floor_shader()
    track = motion()
    bundle(VISOR / "guia-0043.js", track.tobytes())
    b = Builder(58)

    # Dividir el eje permite muestrear la luz entre los discos y las manos.
    def shaft(x, half, radius, material):
        b.cylinder([x - half, 0, 0], [x + half, 0, 0], radius, material, sides=64)

    for i in range(-12, 12):
        shaft((i + 0.5) * 0.056, 0.028, 0.014, CHROME)
    for sign in (-1, 1):
        for x, half, radius, mat in [
            (0.425, 0.003, 0.0146, FRAME),
            (0.655, 0.019, 0.036, CHROME),
            (0.842, 0.173, 0.024, CHROME),
            (0.79, 0.033, 0.184, PLATE),
            (0.79, 0.035, 0.165, RUBBER),
            (0.79, 0.036, 0.151, GOLD),
            (0.79, 0.037, 0.143, PLATE),
            (0.79, 0.038, 0.115, FRAME),
            (0.79, 0.039, 0.096, RUBBER),
            (0.79, 0.041, 0.063, CHROME),
            (0.79, 0.044, 0.042, FRAME),
            (0.85, 0.011, 0.04, GOLD),
            (1.016, 0.002, 0.021, FRAME),
        ]:
            shaft(sign * x, half, radius, mat)

    # Guías 3D: soporte, apoyo de barra, pies, paralela y vertical.
    def line(a, c, slot, r=0.007):
        b.cylinder(a, c, r, GOLD, slot, sides=16)

    for s in (-1, 1):
        x = 0.608 * s
        b.box([x, -0.32, 0.93], [0.066, 0.066, 1.86], FRAME, 1)
        b.box([x, -0.32, 0.026], [0.099, 1.06, 0.052], FRAME, 1)
        b.box([x, -0.236, 1.452], [0.069, 0.148, 0.032], RUBBER, 1)
        b.box([x, -0.169, 1.47], [0.065, 0.017, 0.05], GOLD, 1)
        for i in range(10):
            b.cylinder(
                [x, -0.29, 0.94 + i * 0.09],
                [x, -0.283, 0.94 + i * 0.09],
                0.009,
                CHROME,
                1,
            )
        line([s * 0.105, 0, 0.032], [s * 0.105, 0, 0.128], 2)
        for side in (-1, 1):
            line([s * 0.105, 0, 0.032], [s * 0.105 + side * 0.022, 0, 0.06], 2)
        line([s * 0.27, 0.06, 0.012], [s * 0.352, -0.197, 0.012], 3)
        for dx in [-0.033, 0.033]:
            line([s * 0.352, -0.197, 0.012], [s * 0.34 + dx, -0.151, 0.012], 3)
        for y in np.arange(-0.37, 0.37, 0.09) if s == 1 else []:
            line([0.47 * s, y, 0], [0.47 * s, y + 0.058, 0], 4, 0.006)
        if s == 1:
            line([1.034 * s, -0.017, 0.01], [1.034 * s, -0.017, 1.79], 5, 0.006)
    line([-0.27, 0.06, 0.013], [0.27, 0.06, 0.013], 3)
    v, f = b.finish()
    bundle(VISOR / "barra-guia-0043.js", geometry_bytes(v, f))
    patch = hand_patch()
    bundle(VISOR / "palmas-0043.js", patch.tobytes())
    bake("0043", track[:72], (v, f), VISOR, body_patch=patch)
    body, indices, _, grips = titan_geometry(VISOR)
    floor = footprint(
        (
            np.frombuffer(body, "<f4").reshape(-1, 17),
            np.frombuffer(indices, "<u4")[:grips],
        ),
        track,
    )
    path = VISOR / "sombras-0043.js"
    bundle(path, read_asset(path) + floor.tobytes())


if __name__ == "__main__":
    if "video" in sys.argv:
        with TemporaryDirectory() as folder:
            render(Path(folder), "0043", "sentadilla")
    else:
        prepare()
