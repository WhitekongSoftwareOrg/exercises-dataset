"""Geometría paramétrica de los cuatro aparatos del piloto. Coordenadas en reposo."""

import numpy as np

from maquinas import (
    BAR_Y,
    GUIDE,
    PIVOT,
    PRESS_SOLE_ANGLE,
    grip,
    hip,
    lean,
    leg_pivot,
    plate_normal,
    press_handle_axis,
    rx,
    sled_face,
)

FRAME, RUBBER, CHROME, GOLD, PLATE = 5, 4, 3, 6, 2
FIXED, MOVING, LOAD = 0, 1, 2


class Builder:
    def __init__(self, bones):
        self.bones = bones
        self.rows = []
        self.faces = []
        self.count = 0

    def part(self, p, n, f, material, slots):
        count = len(p)
        v = np.zeros((count, 17), dtype="f")
        v[:, :3] = p
        v[:, 3:6] = n
        v[:, 8] = material
        v[:, 9] = np.asarray(slots) + self.bones
        v[:, 13] = 1
        self.rows.append(v)
        self.faces.append(np.asarray(f) + self.count)
        self.count += count

    def cylinder(self, a, b, r, mat, slot=FIXED, end_slot=None, sides=20):
        a, b = np.asarray(a, float), np.asarray(b, float)
        u = b - a
        u /= np.linalg.norm(u)
        v = np.cross(u, [1, 0, 0] if abs(u[0]) < 0.85 else [0, 1, 0])
        v /= np.linalg.norm(v)
        w = np.cross(u, v)
        phi = np.arange(sides) * 2 * np.pi / sides
        rim = np.cos(phi[:, None]) * v + np.sin(phi[:, None]) * w
        p = np.vstack([a, a + r * rim, a + r * rim, b + r * rim, b + r * rim, b])
        n = np.vstack(
            [-u, np.tile(-u, (sides, 1)), rim, rim, np.tile(u, (sides, 1)), u]
        )
        f = []
        for i in range(sides):
            j = (i + 1) % sides
            lo = 1 + sides
            hi = lo + sides
            f.extend(
                [
                    (0, 1 + j, 1 + i),
                    (lo + i, lo + j, hi + j),
                    (lo + i, hi + j, hi + i),
                    (hi + sides + i, hi + sides + j, len(p) - 1),
                ]
            )
        slots = np.repeat(
            [slot, end_slot if end_slot is not None else slot], 2 * sides + 1
        )
        self.part(p, n, f, mat, slots)

    def box(self, center, size, mat, slot=FIXED, rot=None):
        c = np.array(center)
        s = np.array(size) / 2
        p = []
        n = []
        f = []
        # Truncar las cuatro esquinas del perfil, incluso en el asiento tapizado.
        bevel = min(0.024, s[0] * 0.27, s[1] * 0.27)
        x, y, z = s
        ring = np.array(
            [
                [-x + bevel, -y],
                [x - bevel, -y],
                [x, -y + bevel],
                [x, y - bevel],
                [x - bevel, y],
                [-x + bevel, y],
                [-x, y - bevel],
                [-x, -y + bevel],
            ]
        )
        for i in range(8):
            a, b = ring[i], ring[(i + 1) % 8]
            normal = np.r_[b[1] - a[1], a[0] - b[0], 0]
            normal /= np.linalg.norm(normal)
            offset = len(p)
            p.extend([np.r_[a, -z], np.r_[b, -z], np.r_[b, z], np.r_[a, z]])
            n.extend([normal] * 4)
            f.extend(
                [[offset, offset + 1, offset + 2], [offset, offset + 2, offset + 3]]
            )
        for sign in (-1, 1):
            offset = len(p)
            p.extend(np.c_[ring, np.full(8, sign * z)])
            n.extend([[0, 0, sign]] * 8)
            for i in range(1, 7):
                f.append([offset, offset + i, offset + i + 1])
        p, n = np.array(p), np.array(n)
        if rot is not None:
            p = rot.apply(p)
            n = rot.apply(n)
        self.part(p + c, n, f, mat, slot)

    def beam(self, a, b, width, mat=FRAME, slot=FIXED):
        from scipy.spatial.transform import Rotation

        a, b = np.array(a), np.array(b)
        v = b - a
        length = np.linalg.norm(v)
        z = v / length
        x = np.array([1, 0, 0]) if abs(z[0]) < 0.9 else np.array([0, 1, 0])
        x = x - z * (z @ x)
        x /= np.linalg.norm(x)
        rot = Rotation.from_matrix(np.column_stack([x, np.cross(z, x), z]))
        self.box((a + b) / 2, (width, width, length), mat, slot, rot)

    def finish(self):
        return np.vstack(self.rows), np.vstack(self.faces).astype("u4").ravel()


def barra_peso_muerto(rig, radius):
    b = Builder(len(rig.names))

    def tramo(x, half, r, mat):
        b.cylinder([x - half, 0, 0], [x + half, 0, 0], r, mat, FIXED, sides=64)

    tramo(0, 1.015, 0.014, CHROME)
    for sign in [-1, 1]:
        tramo(sign * 0.85, 0.17, 0.022, CHROME)
        tramo(sign * 0.79, 0.022, radius, PLATE)
        tramo(sign * 0.79, 0.0305, radius * 0.22, FRAME)
        tramo(sign * 0.749, 0.020, 0.026, CHROME)
    return b.finish()


def apparatus(code, rig):
    b = Builder(len(rig.names))
    box = b.box
    rod = b.cylinder
    beam = b.beam
    h = hip(code)
    seat = h[2] - 0.134

    def base(x, y0, y1):
        for sg in (-1, 1):
            beam((sg * x, y0, -0.907), (sg * x, y1, -0.907), 0.063)
            for y in [y0, y1]:
                box((sg * x, y, -0.929), (0.11, 0.15, 0.046), RUBBER)
        beam((-x, y1, -0.907), (x, y1, -0.907), 0.058)

    def seat_and_back():
        tilt = rx(-lean(code))
        box((0, -0.12, seat - 0.032), (0.49, 0.48, 0.064), RUBBER)
        bottom = np.array([0, 0.139, seat + 0.015])
        center = bottom + tilt.apply([0, 0, 0.313])
        box(center, (0.405, 0.063, 0.626), RUBBER, rot=tilt)
        beam((0, 0.09, -0.905), bottom + tilt.apply([0, 0.046, 0.53]), 0.062)
        beam((0, -0.22, -0.904), (0, -0.22, seat - 0.065), 0.064)
        beam((0, -0.3, seat - 0.068), (0, 0.15, seat - 0.068), 0.047)

    def plates(center, sg, slot):
        x, y, z = center
        rod((x, y, z), (x + sg * 0.26, y, z), 0.024, CHROME, slot)
        for offset, r in ((0.065, 0.164), (0.108, 0.154), (0.149, 0.125)):
            rod(
                (x + sg * (offset - 0.019), y, z),
                (x + sg * (offset + 0.019), y, z),
                r,
                PLATE,
                slot,
                sides=32,
            )
        rod((x + sg * 0.171, y, z), (x + sg * 0.19, y, z), 0.035, GOLD, slot)

    def tower(x, y, top):
        bottom = -0.86
        for dx in [-0.167, 0.167]:
            beam((x + dx, y, bottom - 0.04), (x + dx, y, top), 0.044)
        beam((x - 0.18, y, top), (x + 0.18, y, top), 0.047)
        for dx in [-0.066, 0.066]:
            rod((x + dx, y, bottom), (x + dx, y, top - 0.019), 0.009, CHROME)
        for i in range(12):
            slot = LOAD if i >= 6 else FIXED
            box((x, y, bottom + 0.024 + 0.038 * i), (0.262, 0.135, 0.033), PLATE, slot)
        box(
            (x, y - 0.078, bottom + 0.024 + 0.038 * 6),
            (0.040, 0.029, 0.019),
            GOLD,
            LOAD,
        )

    def fixed_grips():
        for sg in [-1, 1]:
            x, y, z = grip(code, 0, sg)
            if code == "0739":
                center = np.array([x, y, z])
                axis = press_handle_axis()
                base_pin = center + 0.102 * axis
                beam((sg * 0.19, base_pin[1], seat - 0.056), base_pin, 0.032)
                rod(base_pin, center - 0.080 * axis, 0.015, CHROME)
                rod(center + 0.065 * axis, center - 0.065 * axis, 0.020, RUBBER)
                continue
            beam((sg * 0.19, y + 0.10, seat - 0.056), (x, y + 0.10, z), 0.032)
            rod((x, y + 0.115, z), (x, y - 0.075, z), 0.017, CHROME)
            rod((x, y + 0.065, z), (x, y - 0.063, z), 0.021, RUBBER)

    if code == "0585":
        base(0.38, -0.61, 0.46)
        seat_and_back()
        fixed_grips()
        pivot = leg_pivot(rig)
        _, y, z = pivot
        # El rodillo queda por delante de la zona distal de ambas espinillas.
        roller = pivot + np.array([0.0, -0.125, -0.353])
        beam((0.358, 0.19, -0.89), (0.358, y, z), 0.061)
        rod((0.30, y, z), (0.419, y, z), 0.068, PLATE)
        rod((0.385, y, z), (0.424, y, z), 0.035, GOLD)
        beam((0.336, y, z), (0.336, roller[1], roller[2]), 0.047, FRAME, MOVING)
        rod((-0.30, *roller[1:]), (0.365, *roller[1:]), 0.022, CHROME, MOVING)
        for sg in (-1, 1):
            rod(
                (sg * 0.047, *roller[1:]),
                (sg * 0.272, *roller[1:]),
                0.067,
                RUBBER,
                MOVING,
            )
        # Torre lateral con transmisión protegida.
        tower(-0.49, 0.12, 0.44)
        beam((-0.49, 0.12, -0.90), (-0.34, 0.12, -0.90), 0.065)
        box((-0.392, -0.15, z), (0.061, 0.59, 0.11), PLATE)
        rod((-0.49, 0.12, -0.41), (-0.49, 0.12, 0.40), 0.006, PLATE, LOAD, FIXED)
    elif code == "0576":
        base(0.52, -0.60, 0.48)
        seat_and_back()
        for sg in [-1, 1]:
            x = sg * 0.401
            beam((x, 0.39, -0.89), (x, 0.39, 0.89), 0.069)
            beam((x, 0.39, 0.89), (x, PIVOT[1], PIVOT[2]), 0.068)
            beam((x, 0.39, -0.55), (x, 0.025, -0.89), 0.049)
            rod((x - 0.049, *PIVOT[1:]), (x + 0.049, *PIVOT[1:]), 0.058, PLATE)
            rod((x + sg * 0.053, *PIVOT[1:]), (x + sg * 0.06, *PIVOT[1:]), 0.029, GOLD)
            g = grip(code, 0, sg)
            beam((x, *PIVOT[1:]), (sg * 0.438, g[1], g[2]), 0.047, FRAME, MOVING)
            rod((sg * 0.438, *g[1:]), (sg * 0.234, *g[1:]), 0.017, CHROME, MOVING)
            rod((sg * 0.379, *g[1:]), (sg * 0.251, *g[1:]), 0.022, RUBBER, MOVING)
            beam((x, *PIVOT[1:]), (sg * 0.465, -0.22, 0.561), 0.044, FRAME, MOVING)
            plates((sg * 0.465, -0.22, 0.561), sg, MOVING)
        beam((-0.40, 0.39, 0.89), (0.40, 0.39, 0.89), 0.07)
    elif code == "0198":
        base(0.37, -0.81, 0.46)
        box((0, -0.01, seat - 0.03), (0.39, 0.76, 0.06), RUBBER)
        for y in (-0.26, 0.25):
            beam((0, y, -0.91), (0, y, seat - 0.06), 0.061)
        tower(0, -0.77, 1.055)
        beam((0, -0.77, 1.06), (0, BAR_Y, 1.06), 0.058)
        for y in [-0.77, BAR_Y]:
            rod((-0.027, y, 1.022), (0.027, y, 1.022), 0.048, PLATE)
            rod((-0.033, y, 1.022), (0.033, y, 1.022), 0.016, GOLD)
        rod((0, BAR_Y, 0.708), (0, BAR_Y, 1.03), 0.007, CHROME, MOVING, FIXED)
        rod((0, -0.77, -0.409), (0, -0.77, 1.033), 0.006, PLATE, LOAD, FIXED)
        rod((0, -0.77, 1.062), (0, BAR_Y, 1.062), 0.005, PLATE)
        for sg in [-1, 1]:
            rod((0, BAR_Y, 0.713), (sg * 0.28, BAR_Y, 0.713), 0.014, CHROME, MOVING)
            rod(
                (sg * 0.28, BAR_Y, 0.713),
                (sg * 0.452, BAR_Y, 0.639),
                0.015,
                CHROME,
                MOVING,
            )
            rod(
                (sg * 0.309, BAR_Y, 0.701),
                (sg * 0.441, BAR_Y, 0.643),
                0.021,
                RUBBER,
                MOVING,
            )
            rod(
                (sg * 0.021, -0.285, seat + 0.200),
                (sg * 0.253, -0.285, seat + 0.200),
                0.051,
                RUBBER,
            )
        beam((0, -0.41, seat - 0.06), (0, -0.285, seat + 0.200), 0.032)
    else:
        base(0.47, -1.06, 0.69)
        seat_and_back()
        fixed_grips()
        f = sled_face(0)
        for sg in [-1, 1]:
            x = sg * 0.47
            start = np.array([x, f[1], f[2]]) - GUIDE * 0.43
            end = np.array([x, f[1], f[2]]) + GUIDE * 0.60
            rod(start, end, 0.026, CHROME)
            for pt in [start, end]:
                beam((x, pt[1], -0.904), pt, 0.059)
                box((x, pt[1], pt[2]), (0.096, 0.074, 0.073), PLATE)
            rod(
                (x, f[1] + 0.071, f[2] - 0.071),
                (x, f[1] - 0.071, f[2] + 0.071),
                0.045,
                FRAME,
                MOVING,
            )
            beam((x, *f[1:]), (sg * 0.276, *f[1:]), 0.052, FRAME, MOVING)
            peg = f + 0.16 * GUIDE
            beam((x, *f[1:]), (x, *peg[1:]), 0.052, FRAME, MOVING)
            plates((x, peg[1], peg[2]), sg, MOVING)
        # La cara de contacto va por la suela, con las estrías hacia el atleta.
        plate_rotation = rx(180 + PRESS_SOLE_ANGLE)
        box(
            f + 0.025 * plate_normal(),
            (0.596, 0.495, 0.050),
            PLATE,
            MOVING,
            plate_rotation,
        )
        for y in np.linspace(-0.212, 0.212, 11):
            center = f + plate_rotation.apply([0, y, 0]) - 0.001 * plate_normal()
            box(center, (0.55, 0.012, 0.003), FRAME, MOVING, plate_rotation)
    return b.finish()


def banco_polea(rig, hip, torso, anchor):
    """Banco inclinado, barra corta y cable de la polea alta."""
    b = Builder(len(rig.names))
    seat = hip + [0, -0.05, -0.13]
    back = hip + torso.apply([0, 0, 0.30]) + [0, 0.052, -0.058]
    b.box(seat, [0.35, 0.34, 0.065], RUBBER)
    b.box(back, [0.33, 0.065, 0.63], RUBBER, rot=torso)
    for y in (seat[1] - 0.17, back[1] + 0.23):
        foot = np.array([0, y, -0.922])
        b.beam(seat - [0, 0, 0.045], foot, 0.048)
        b.box(foot, [0.43, 0.07, 0.045], FRAME)
    b.beam(seat, back, 0.05)
    b.beam(anchor + [0, 0.16, -0.015], [0, anchor[1] + 0.16, -0.93], 0.06)
    b.beam(anchor + [0, 0.16, 0], anchor, 0.043)
    b.cylinder(anchor + [-0.025, 0, 0], anchor + [0.025, 0, 0], 0.046, CHROME)
    b.cylinder([-0.23, 0, 0], [0.23, 0, 0], 0.014, CHROME, MOVING)
    b.cylinder([0, 0, 0], [0, 0.001, 0], 0.004, FRAME, MOVING, LOAD)
    return b.finish()


def maquina_hip_thrust(rig):
    """Bastidor, apoyos verticales y rodillo que acompaña a la pelvis."""
    from captura_hip_thrust import GRIP_HALF_WIDTH, GRIP_Y

    b = Builder(len(rig.names))
    for x in (-0.28, 0.28):
        b.box([x, -0.20, -0.94], [0.11, 1.40, 0.045], FRAME)
        b.beam([x, -0.67, -0.93], [x, -0.58, 0.58], 0.075)
        b.beam([x, -0.58, -0.25], [x, -0.32, -0.20], 0.045)
    b.box([0, -0.085, -0.935], [0.55, 0.46, 0.055], RUBBER)
    for x in (-GRIP_HALF_WIDTH, GRIP_HALF_WIDTH):
        for height in (0.085, 0.38):
            b.cylinder([x, -0.62, height], [x, GRIP_Y, height], 0.016, FRAME)
        b.cylinder([x, GRIP_Y, 0.085], [x, GRIP_Y, 0.38], 0.015, RUBBER)
    b.box([0, -0.65, -0.13], [0.40, 0.14, 1.28], FRAME)
    b.box([0, 0.44, -0.55], [0.40, 0.31, 0.07], RUBBER)
    b.beam([0, 0.44, -0.59], [0, 0.50, -0.92], 0.07)
    b.cylinder([-0.25, 0, 0], [0.25, 0, 0], 0.075, RUBBER, MOVING)
    for sign in (-1, 1):
        b.cylinder([sign * 0.25, -0.53, -0.34], [sign * 0.25, 0, 0],
                   0.023, FRAME, FIXED, MOVING)
    return b.finish()


def poleas_cruzadas(rig):
    """Cada cable termina en la anilla de un mango redondo de la mano contraria."""
    from captura_apertura import CONNECTOR_HEIGHT, pulley_anchor

    b = Builder(len(rig.names))
    for sign, grip_slot, cable_slot in ((-1, MOVING, 3), (1, LOAD, 4)):
        anchor = pulley_anchor(sign)
        floor = anchor.copy()
        floor[2] = -0.93
        b.beam(floor + [0, -0.08, 0], anchor + [0, -0.08, 0.04], 0.06)
        b.box(floor, [0.24, 0.32, 0.04], FRAME)
        b.cylinder(anchor + [0, -0.042, 0], anchor + [0, 0.03, 0], 0.04, CHROME)
        b.cylinder(anchor, [0, 0, 0], 0.004, CHROME, FIXED, cable_slot)

        b.cylinder([-0.067, 0, 0], [0.067, 0, 0], 0.019, RUBBER, grip_slot)
        for edge in (-0.069, 0.069):
            b.cylinder([edge * 0.87, 0, 0], [edge * 1.11, 0, 0], 0.022, CHROME, grip_slot)
            b.cylinder([edge, 0, 0], [edge, 0, 0.061], 0.007, CHROME, grip_slot)
            b.cylinder([edge, 0, 0.061], [0, 0, CONNECTOR_HEIGHT], 0.007, CHROME, grip_slot)
        b.cylinder([0, 0, CONNECTOR_HEIGHT - 0.016], [0, 0, CONNECTOR_HEIGHT],
                   0.012, CHROME, grip_slot)
    return b.finish()
