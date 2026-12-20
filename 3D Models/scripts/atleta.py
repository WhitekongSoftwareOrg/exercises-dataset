"""Rig Titan en metros. Y negativo es el frente y Z es la vertical."""

import numpy as np
from anatomia import articulate
from bastidores import CHROME, FRAME, GOLD, PLATE, RUBBER, Builder
from escena import palette
from hip_thrust import FLOOR, hinge
from movimiento import I, X, Y, Z, basis, swing, unit
from scipy.spatial.transform import Rotation as R

SIDES = (1, -1)


def rx(a):
    return R.from_euler("x", a, degrees=True)


def ry(a):
    return R.from_euler("y", a, degrees=True)


def rz(a):
    return R.from_euler("z", a, degrees=True)


def leg(s):
    return 28 if s == 1 else 33


def arm(s):
    return 9 if s == 1 else 19


class Pose:
    def __init__(self, j, hip, trunk, pelvis=None):
        self.j = j
        self.r = [trunk] * 38 + [I] * 26
        self.t = [hip - trunk.apply(j[0])] * 38 + [np.zeros(3)] * 26
        self.trunk = trunk
        self.hip = np.array(hip)
        self.set(0, pelvis or trunk, self.hip)
        for s in SIDES:
            self.follow(leg(s), 0)

    def set(self, k, r, p):
        self.r[k] = r
        self.t[k] = np.asarray(p) - r.apply(self.j[k]) if k < 38 else np.asarray(p)

    def at(self, k):
        return self.r[k].apply(self.j[k]) + self.t[k]

    def follow(self, k, parent, r=None):
        self.set(
            k, r or self.r[parent], self.r[parent].apply(self.j[k]) + self.t[parent]
        )

    def head(self, angle):
        self.follow(4, 3, self.trunk * rx(angle))
        for k in (5, 6, 7):
            self.follow(k, 4)

    def limb(self, k, end, pole):
        start = self.at(k)
        a, b = np.diff(self.j[k : k + 3], axis=0)
        l, m = np.linalg.norm(a), np.linalg.norm(b)
        if np.linalg.norm(end - start) > l + m - 0.0005:
            end = start + unit(end - start) * (l + m - 0.0005)
        mid = hinge(start, end, l, m, pole)
        for i, p, d, v in [(k, start, mid - start, a), (k + 1, mid, end - mid, b)]:
            if k >= 28:
                r = basis(X, -d) * basis(X, -v).inv()
            else:
                r = swing(self.trunk.apply(v), d) * self.trunk
            self.set(i, r, p)
        self.follow(k + 2, k + 1)

    def foot(self, s, ankle, pole=-Y, rotation=I):
        k = leg(s)
        self.limb(k, np.asarray(ankle), pole)
        self.set(k + 2, rotation, self.at(k + 2))
        for i in [3, 4]:
            self.follow(k + i, k + 2)

    def chain(self, s, thigh, shin=None, foot=None):
        k = leg(s)
        self.set(k, thigh, self.at(k))
        self.follow(k + 1, k, shin)
        self.follow(k + 2, k + 1, foot)
        for i in [3, 4]:
            self.follow(k + i, k + 2)

    def hand(self, s, wrist, pole, rotation=None, grip=False):
        k = arm(s)
        self.limb(k, np.asarray(wrist), pole)
        k += 2
        r = rotation or self.r[k]
        self.set(k, r, self.at(k))
        # Repartir la pronación en el antebrazo sin desplazar el codo.
        d = unit(self.at(k) - self.at(k - 1))
        twist = self.r[k - 1].apply(X)
        target = r.apply(X)
        angle = np.arctan2(
            np.cross(twist, target) @ d, twist @ target - (d @ twist) * (d @ target)
        )
        self.set(
            k - 1,
            R.from_rotvec(d * np.clip(angle, -1.45, 1.45) * 0.7) * self.r[k - 1],
            self.at(k - 1),
        )
        articulate(self, s, float(grip))

    def support(self, s, point, normal, direction, pole, flex=0.0):
        # normal apunta fuera de la superficie y direction hacia los dedos.
        r = basis(s * unit(normal), -unit(direction))
        self.hand(
            s,
            np.asarray(point)
            + r.apply([s * (0.024 + 0.016 * flex), 0, 0.072 + 0.005 * flex]),
            pole,
            r,
            flex,
        )

    def thigh(self, s):
        k = leg(s)
        a = self.r[k]
        direction = unit(self.at(k + 1) - self.at(k))
        outside = unit(a.apply(s * 0.74 * X - 0.67 * Y))
        pos = self.at(k) + direction * 0.123 + outside * 0.124
        self.support(
            s,
            pos,
            outside,
            direction - 0.13 * s * X + 0.074 * outside,
            s * X + 0.16 * Y,
            0.035,
        )

    def chest(self, weight=False):
        for s in SIDES:
            if weight:
                self.support(
                    s,
                    self.hip + self.trunk.apply([s * 0.177, -0.199, 0.25]),
                    self.trunk.apply(s * X),
                    self.trunk.apply(-Y),
                    self.trunk.apply([s * 0.72, 0.12, -1]),
                    0.84,
                )
            else:
                # Apoyar las palmas sobre los pectorales opuestos.
                pos = self.hip + self.trunk.apply(
                    [-s * 0.081, -0.176, 0.316 + s * 0.032]
                )
                self.support(
                    s,
                    pos,
                    -self.trunk.apply(Y),
                    self.trunk.apply([-s, 0, 0.47]),
                    self.trunk.apply([s * 0.55, -0.56, -1]),
                    0.067,
                )

    def finish(self):
        return palette(self.r, np.array(self.t) + FLOOR, {})


class Gym(Builder):
    def __init__(self):
        super().__init__(38)

    def bench(self, center, size, height):
        x, y = center
        w, d = size
        self.box([x, y, height - 0.04], [w, d, 0.08], RUBBER)
        self.box([x, y, height - 0.108], [w * 0.88, d * 0.85, 0.056], FRAME)
        for s in SIDES:
            a = x + s * (w * 0.36 if w > d else 0)
            b = y + s * (d * 0.36 if w <= d else 0)
            self.beam([a, b, 0.04], [a, b, height - 0.1], 0.075)
            self.box(
                [a, b, 0.036],
                [0.10, 0.42, 0.072] if w > d else [0.48, 0.10, 0.072],
                FRAME,
            )
            self.cylinder(
                [a - 0.044, b, height - 0.12],
                [a + 0.044, b, height - 0.12],
                0.017,
                GOLD,
            )

    def shaft(self, x, h, r, mat, slot=1):
        self.cylinder([x - h, 0, 0], [x + h, 0, 0], r, mat, slot, sides=40)

    def bar(self, pad=False, small=False):
        self.shaft(0, 0.98, 0.016, CHROME)
        if pad:
            self.shaft(0, 0.2, 0.057, RUBBER)
            for s in SIDES:
                self.shaft(s * 0.18, 0.004, 0.058, GOLD)
        for s in SIDES:
            self.shaft(s * 0.81, 0.18, 0.025, CHROME)
            for h, r, m in [
                (0.048, 0.155 if small else 0.218, PLATE),
                (0.05, 0.13 if small else 0.185, RUBBER),
                (0.052, 0.09, FRAME),
                (0.054, 0.056, GOLD),
                (0.066, 0.04, CHROME),
            ]:
                self.shaft(s * 0.739, h, r, m)

    def db(self, slot=1, wide=False):
        half = 0.225 if wide else 0.108
        self.shaft(0, half + 0.06, 0.017, CHROME, slot)
        if wide:
            self.shaft(0, 0.102, 0.056, RUBBER, slot)
        for s in SIDES:
            for h, r, m in [
                (0.046, 0.105, PLATE),
                (0.048, 0.086, RUBBER),
                (0.05, 0.061, GOLD),
                (0.052, 0.053, FRAME),
            ]:
                self.shaft(s * half, h, r, m, slot)

    def plate(self, slot=1):
        for h, r, m in [
            (0.025, 0.18, PLATE),
            (0.028, 0.152, RUBBER),
            (0.03, 0.055, GOLD),
            (0.031, 0.035, CHROME),
        ]:
            self.shaft(0, h, r, m, slot)

    def smith(self, y):
        for s in SIDES:
            x = s * 0.59
            self.box([x, y, 0.04], [0.12, 0.84, 0.08], FRAME)
            self.box([x, y + 0.19, 1.04], [0.083, 0.09, 2.01], FRAME)
            self.cylinder([x, y, 0.06], [x, y, 2.02], 0.021, CHROME)
            self.box([x, y + 0.09, 2.03], [0.1, 0.30, 0.08], FRAME)
            for z in np.arange(0.36, 1.92, 0.14):
                self.cylinder(
                    [x - 0.05, y + 0.19, z], [x + 0.05, y + 0.19, z], 0.014, GOLD
                )
        self.box([0, y + 0.19, 2.02], [1.24, 0.09, 0.09], FRAME)

    def tower(self, x, y, h=1.48):
        self.box([x, y, 0.045], [0.52, 0.46, 0.09], FRAME)
        for s in SIDES:
            self.box([x + s * 0.168, y, h / 2], [0.061, 0.075, h], FRAME)
            self.cylinder([x + s * 0.08, y, 0.08], [x + s * 0.08, y, h], 0.012, CHROME)
        for i in range(12):
            self.box([x, y, 0.12 + 0.043 * i], [0.258, 0.165, 0.04], PLATE)
        self.box([x, y, h], [0.42, 0.16, 0.08], FRAME)
        self.cylinder([x - 0.05, y, 0.15], [x + 0.05, y, 0.15], 0.082, GOLD)

    def link(self, a, b, r=0.009, mat=RUBBER):
        # Los dos extremos se deforman con la misma orientación de la pieza.
        self.cylinder([0, 0, 0], [0, 0, 1], r, mat, a, end_slot=b, sides=12)


def rod(p, k, a, b):
    # La longitud se ajusta en los extremos mediante dos traslaciones.
    d = np.asarray(b) - a
    r = swing(Z, d)
    p.set(k, r, a)
    p.set(k + 1, r, b - r.apply(Z))
