"""Variantes del catálogo. Cada función devuelve equipo, pose según fase y cámara."""

import numpy as np
from atleta import SIDES, Gym, Pose, leg, rod, rx, ry, rz
from bastidores import CHROME, FRAME, GOLD, PLATE, RUBBER
from movimiento import I, X, Y, Z, basis, unit


def thrust(j, n):
    b = Gym()
    floor = n in (141, 142, 143, 219)
    single = n in (91, 285)
    db = n in (92, 143, 285)
    loaded = n in (93, 142, 288) or db
    if floor:
        b.box([0, 0.09, 0.009], [0.81, 1.81, 0.018], RUBBER)
    else:
        b.bench([0, 0.55], [1.23, 0.29], 0.385)
    if n == 285:
        b.db()
    elif db:
        b.shaft(0, 0.27, 0.018, CHROME)
        b.shaft(0, 0.1, 0.049, RUBBER)
        for s in SIDES:
            b.shaft(s * 0.265, 0.04, 0.081, PLATE)
            b.shaft(s * 0.265, 0.042, 0.058, GOLD)
            b.shaft(s * 0.265, 0.045, 0.051, RUBBER)
    if n in (93, 142):
        b.bar(True)
    if n == 93:
        b.smith(0.025)
    if n == 288:
        b.shaft(0, 0.485, 0.021, CHROME)
        b.shaft(0, 0.204, 0.059, RUBBER)
        for s in SIDES:
            x = s * 0.48
            b.box([x, 0.03, 0.046], [0.083, 1.26, 0.092], FRAME)
            b.beam([x, 0.53, 0.06], [x, 0.53, 0.69], 0.078)
            b.cylinder([x - 0.05, 0.53, 0.68], [x + 0.05, 0.53, 0.68], 0.062, GOLD)
            b.link(4 if s == 1 else 6, 5 if s == 1 else 7, 0.035, FRAME)
            b.shaft(s * 0.55, 0.056, 0.17, PLATE)
            b.shaft(s * 0.55, 0.061, 0.071, GOLD)
        b.box([0, -0.55, 0.026], [0.9, 0.45, 0.052], FRAME)
    if n == 141:
        # Aro continuo en el plano transversal de los muslos.
        for side in SIDES:
            for angle in range(-90, 90, 10):
                arc = [
                    side * X * 0.087 * np.cos(t) + Z * 0.107 * np.sin(t)
                    for t in np.deg2rad([angle, angle + 10])
                ]
                b.cylinder(*(a for a in arc), 0.016, GOLD, 4 if side == 1 else 5)
        for i in (0, 2):
            b.link(2 + 2 * i, 3 + 2 * i, 0.016, GOLD)

    def pose(u):
        a = rx(-81 - 40 * u if floor else -53 - 37 * u)
        hip = np.array(
            [0, 0.445, 0.126 + 0.043 * u if floor else 0.43 + 0.013 * u]
        ) + a.apply([0, -0.11, -0.366])
        p = Pose(j, hip, a)
        p.head(23 + 23 * u)
        if floor:
            p.head(-5 + 38 * u)
        bar = hip + np.array(
            [0, -0.076 + 0.034 * (1 - u), 0.179 + 0.034 * (1 - u) ** 4]
        )
        if floor:
            bar = hip + [0, -0.004 - 0.05 * u, 0.203 + 0.021 * u + 0.061 * (1 - u) ** 3]
        if n == 93:
            bar[1] = 0.025
            bar[2] += 0.018 * (1 - u) ** 5 - 0.009 * np.sin(np.pi * u)
        if n == 285:
            bar = hip + [-0.084, 0.032, 0.283]
            p.set(39, rx(-12) * ry(-90), bar)
        else:
            p.set(39, I, bar)
        for s in SIDES:
            if single and s == 1:
                p.chain(s, rx(-108 - 9 * u), rx(-102 - 8 * u), rx(-96))
            else:
                p.foot(
                    s,
                    [
                        s * 0.18,
                        -0.45 if not floor else -0.39,
                        j[leg(s) + 2, 2]
                        + (0.052 if n == 288 else 0.018 if floor else 0),
                    ],
                    Z + s * 0.093 * X,
                    rz(7 * s),
                )
            if n == 288:
                rod(p, 42 if s == 1 else 44, [s * 0.48, 0.53, 0.68], bar + s * 0.48 * X)
            if n == 285:
                p.support(
                    s,
                    bar + rx(-12).apply([s * 0.056, 0.056, 0.153]),
                    rx(-12).apply(Z),
                    rx(-12).apply(-Y - s * 0.49 * X),
                    s * X - 0.33 * Z,
                    0.41,
                )
            elif loaded:
                p.hand(
                    s,
                    bar + [s * (0.154 if db else 0.31), 0.078, 0.043],
                    s * X - 0.5 * Z,
                    basis(s * Z, Y),
                    True,
                )
            elif floor:
                p.hand(s, [s * 0.34, 0.02, 0.065], s * X - Z, basis(s * Z, Y))
            else:
                p.hand(s, hip + [s * 0.18, 0, 0.115], s * X - 0.38 * Z, basis(s * Z, Y))
        if n == 141:
            knees = []
            for side in SIDES:
                k = leg(side)
                center = p.at(k) * 0.25 + p.at(k + 1) * 0.75
                center = center + 0.019 * unit(np.cross(X, p.at(k) - p.at(k + 1)))
                knees.append(center)
                axis = unit(np.cross(X, p.at(k) - p.at(k + 1)))
                p.set(42 + len(knees) - 1, basis(X, axis), center)
            for i in (0, 2):
                offset = (i - 1) * 0.107 * axis
                rod(p, 40 + 2 * i, knees[0] + offset, knees[1] + offset)
        return p

    return b, pose, [1, -0.66, 0.56]


def hyper(j, n):
    b = Gym()
    glute = n in (86, 283)
    machine = n in (283, 284)
    angle = 64 if glute else 45
    r = rx(angle)
    hip = np.array([0, 0, 0.96 if glute else 0.966])
    foot = hip + r.apply([0, 0.015, -0.976])
    for s in SIDES:
        x = 0.124 * s
        pad = hip + r.apply([x, -0.139, -0.223])
        b.box(pad, [0.237, 0.109, 0.307], RUBBER, rot=r)
        b.beam(pad, [x, 0.07, 0.06], 0.069)
        b.box([x, 0.38, 0.04], [0.088, 1.26, 0.08], FRAME)
        b.beam([x, 0.93, 0.055], foot + [x, 0.07, 0], 0.06)
    b.box(foot + r.apply([0, -0.067, -0.131]), [0.58, 0.36, 0.043], FRAME, rot=r)
    b.cylinder(
        foot + r.apply([-0.295, 0.103, 0.071]),
        foot + r.apply([0.295, 0.103, 0.071]),
        0.071,
        RUBBER,
    )
    b.beam(foot + r.apply([0, 0.103, 0.071]), foot + r.apply([0, 0.085, -0.127]), 0.04)
    for y in (-0.20, 0.94):
        b.box([0, y, 0.045], [0.69, 0.09, 0.09], FRAME)
    if n == 89:
        b.plate()
    if machine:
        b.tower(-0.48, 0.46, 1.25)
        b.beam([-0.48, 0.46, 0.91], [-0.37, 0, hip[2]], 0.075)
        b.cylinder([-0.42, 0, hip[2]], [-0.31, 0, hip[2]], 0.085, GOLD)
        b.beam([-0.37, 0, 0], [-0.37, 0.19, 0.342], 0.059, FRAME, 1)
        b.cylinder([-0.37, 0.19, 0.342], [0.22, 0.19, 0.342], 0.062, RUBBER, 1)

    def pose(u):
        torso = rx(angle + (54 if glute else 68) * (1 - u))
        p = Pose(j, hip, torso, r)
        p.head(12 if glute else 0)
        for s in SIDES:
            p.chain(s, r)
        p.chest(n == 89)
        if n == 89:
            p.set(39, torso * rz(90), hip + torso.apply([0, -0.198, 0.25]))
        if machine:
            p.set(39, torso, hip)
        return p

    return b, pose, [1, -0.52, 0.25]


def seated(j, n):
    b = Gym()
    inward = n == 7
    curl = n == 33
    b.bench([0, -0.078], [0.52, 0.5], 0.465)
    b.box([0, 0.18, 0.847], [0.45, 0.09, 0.7], RUBBER, rot=rx(-6))
    b.beam([0, 0.22, 0.35], [0, 0.28, 1.13], 0.08)
    b.tower(-0.56, 0.31, 1.32)
    b.beam([-0.56, 0.31, 0.11], [0, 0, 0.11], 0.082)
    if curl:
        b.cylinder([-0.31, -0.317, 0.75], [0.31, -0.317, 0.75], 0.065, RUBBER)
        b.beam([-0.31, -0.317, 0.75], [-0.31, -0.317, 0.11], 0.047)
        b.cylinder([-0.34, 0.096, -0.37], [0.29, 0.096, -0.37], 0.067, RUBBER, 1)
        b.beam([-0.34, 0, 0], [-0.34, 0.096, -0.37], 0.055, FRAME, 1)
        b.beam([-0.34, -0.48, 0.63], [-0.31, -0.317, 0.11], 0.056)
    for s in SIDES:
        b.beam([s * 0.31, 0.105, 0.22], [s * 0.31, 0.105, 0.484], 0.052)
        b.cylinder([s * 0.31, -0.043, 0.506], [s * 0.31, 0.157, 0.506], 0.023, RUBBER)
        if curl:
            continue
        slot = 1 if s == 1 else 2
        x = s * (-0.111 if inward else 0.118)
        b.box([x, -0.412, 0], [0.071, 0.214, 0.232], RUBBER, slot)
        b.box([0.02 * s, -0.55, -0.56], [0.19, 0.33, 0.045], FRAME, slot)
        b.beam([x, -0.42, -0.57], [x, -0.42, -0.08], 0.043, FRAME, slot)
        b.beam([0, 0, -0.35], [x, -0.42, -0.35], 0.06, FRAME, slot)
        b.cylinder([s * 0.11, 0, 0.11], [s * 0.11, 0, 0.35], 0.049, GOLD)

    def pose(u):
        p = Pose(j, [0, 0, 0.648], rx(-5), I)
        for s in SIDES:
            k = leg(s)
            p.support(s, [s * 0.31, 0.036, 0.506], s * X, -Z, s * 0.49 * X + Y, 0.94)
            angle = 0 if curl else s * (5 + 39 * (1 - u if inward else u))
            turn = rz(angle)
            p.chain(s, turn * rx(-91), rx(-80 + 84 * u) if curl else turn)
            if curl:
                p.set(39, rx(-80 + 84 * u), p.at(k + 1) - X * p.at(k + 1)[0])
            else:
                p.set(39 if s == 1 else 40, turn, p.at(k))
        return p

    return b, pose, [0.94, -0.77, 0.36] if curl else [0.45, -1, 0.59]


def band(b):
    for i in range(4):
        b.link(2 * i, 1 + 2 * i, 0.019, GOLD)


def stretch(p, a, b, axis=Y, r=0.073):
    pts = [a + axis * r, b + axis * r, b - axis * r, a - axis * r]
    for i in range(4):
        rod(p, 38 + 2 * i, pts[i], pts[(i + 1) % 4])


def stand(j, n):
    b = Gym()
    ad = n in (6, 326)
    curl = n in (29, 31, 32)
    lateral = n in (2, 4, 5, 6, 281, 292, 326)
    kick = not lateral and not curl
    machine = n in (4, 31, 101, 281, 292, 293, 295)
    cable = n in (5, 6, 32, 294)
    elastic = n in (2, 29, 100, 326)
    lever = n in (4, 281, 292, 293)
    if n == 2:
        band(b)
    if n != 2:
        if lateral:
            x = 0.99 if ad else -0.89
            anchor = np.array([x, -0.19, 0.15])
        else:
            anchor = np.array([0.12, -1.06, 0.15])
        if cable or machine:
            b.tower(*anchor[:2], 1.61)
        else:
            b.box(anchor, [0.14, 0.135, 0.30], FRAME)
        if cable or (elastic and n != 2):
            b.link(1, 2, 0.012 if cable else 0.019, CHROME if cable else GOLD)
            b.cylinder(-0.045 * Z, 0.045 * Z, 0.061, RUBBER, 3)
        if machine or cable:
            if lateral:
                x = 0.41 if ad else -0.41
                b.beam(anchor + 1.12 * Z, [x, -0.24, 1.27], 0.049)
                b.cylinder([x, -0.24, 1.16], [x, -0.24, 1.44], 0.021, RUBBER)
            else:
                y = -0.69 if kick else -0.47
                b.beam([0.12, -1.06, 1.19], [0, y, 1.19], 0.06)
                b.cylinder([-0.32, y, 1.19], [0.32, y, 1.19], 0.026, RUBBER)
                if n in (31, 101, 295):
                    b.box([0, y + 0.105, 1.27], [0.43, 0.083, 0.32], PLATE, rot=rx(18))
        if machine:
            if lever:
                b.cylinder(
                    -0.135 * (Y if lateral else X),
                    0.135 * (Y if lateral else X),
                    0.064,
                    RUBBER,
                    4,
                )
                pivot = np.array([0.11, 0.18 if lateral else -0.16, 1.025])
                b.beam(pivot, anchor + 0.86 * Z, 0.052)
                b.link(5, 6, 0.03, FRAME)
                b.cylinder(pivot - 0.045 * X, pivot + 0.045 * X, 0.07, GOLD)
            else:
                if curl:
                    b.cylinder(-0.125 * X, 0.125 * X, 0.067, RUBBER, 4)
                else:
                    b.box([0, 0, 0], [0.25, 0.065, 0.30], PLATE, 4)
                pivot = np.array(
                    [0.42, -0.19 if curl else 0.58, 0.53 if curl else 0.11]
                )
                b.beam(pivot, [0.42, pivot[1], 0.04], 0.06)
                b.beam([0.42, -1.05, 0.05], [0.42, 0.65, 0.05], 0.068)
                b.link(5, 6, 0.034, FRAME)
                b.link(1, 2, 0.029, CHROME)
                b.cylinder(pivot - 0.044 * X, pivot + 0.044 * X, 0.063, GOLD)
    if n == 281:
        b.box([0, 0, 0.027], [0.76, 0.66, 0.054], FRAME)
        b.cylinder([-0.23, 0.16, 1.06], [0.24, 0.16, 1.06], 0.069, PLATE)
    if n == 295:
        for z in np.arange(0.23, 0.89, 0.1):
            b.cylinder([0.39, 0.58, z], [0.45, 0.58, z], 0.016, GOLD)
        b.beam([0.42, 0.58, 0.04], [0.42, 0.58, 0.91], 0.061)

    def pose(u):
        a = rx(38 if kick else 12 if curl else 2)
        p = Pose(j, [-0.052, 0.065 if kick else 0, 1.068 if not kick else 1.061], a, I)
        p.head(-12 if kick else -3)
        p.foot(-1, [-0.166, 0, 0.111], -Y, rz(-6))
        if lateral:
            angle = 38 - 48 * u if ad else 7 + 34 * u
            rot = ry(-angle) * rx(-14 if ad else 18 * u if n == 292 else -8)
            p.chain(1, rot, rot * rx(6), rot)
        elif curl:
            p.chain(1, rx(-13), rx(11 + 91 * u), rx(-8 + 75 * u))
        else:
            start = -37 if n == 101 else -25 if n == 295 else -16
            rot = rx(start + (35 - start) * u)
            p.chain(1, rot, rx(39 + 18 * u), rx(3 + 33 * u))
        ankle = p.at(30)
        cuff = 0.89 * ankle + 0.11 * p.at(29)
        if n == 2:
            stretch(p, cuff + 0.046 * X, p.at(35) + 0.052 * Z - 0.051 * X, r=0.056)
        if cable or (elastic and n != 2):
            rod(p, 39, anchor, cuff)
            p.set(41, p.r[29], cuff)
        if machine:
            if lever:
                pad = (
                    p.at(28) * 0.25
                    + p.at(29) * 0.75
                    + p.r[28].apply(0.157 * (X if lateral else Y))
                )
                end = pad + (0.139 * Y if lateral else 0.138 * X)
                p.set(42, p.r[28], pad)
                rod(p, 43, pivot, end)
            else:
                pad = (
                    cuff + p.r[29].apply(0.119 * Y)
                    if curl
                    else ankle + p.r[30].apply([0, -0.045, -0.145])
                )
                p.set(42, p.r[29] if curl else p.r[30] * rx(-90), pad)
                corner = pad.copy()
                corner[0] = pivot[0]
                rod(p, 43, pivot, corner)
                rod(p, 39, corner, pad)
        for s in SIDES:
            if lateral and (machine or cable) and s == (1 if ad else -1):
                p.support(s, [s * 0.41, -0.24, 1.345], s * X, -Y, s * X - Z, 0.95)
            elif not lateral and (machine or cable):
                p.hand(
                    s, [s * 0.248, y + 0.07, 1.237], s * X + Y, basis(s * Z, Y), True
                )
            else:
                p.thigh(s)
        if n == 281:
            for k in (*range(38), *range(46, 64)):
                p.t[k] = p.t[k] + 0.054 * Z
        return p

    return b, pose, [0.46, -1, 0.21] if lateral else [1, 0.47, 0.16]


def side(j, n):
    b = Gym()
    b.box([0, 0, 0.012], [2.12, 0.79, 0.024], RUBBER)
    if n == 3:
        band(b)
    else:
        b.plate()

    def pose(u):
        base = ry(90)
        p = Pose(j, [0, 0, 0.259], base)
        p.head(5)
        p.chain(1, ry(88), ry(89))
        p.chain(-1, ry(92 + 36 * u))
        p.hand(1, [0.855, -0.169, 0.108], -Y, ry(-87))
        pad = 0.36 * p.at(33) + 0.64 * p.at(34) + p.r[33].apply(-0.136 * X)
        if n == 279:
            p.set(39, p.r[33], pad)
            p.hand(-1, pad + [0.083, -0.085, 0.067], -Y + Z, ry(90))
        else:
            p.hand(-1, [0.15, -0.285, 0.199], -Y + Z, rx(-27))
            stretch(
                p,
                p.at(34) - p.r[33].apply(0.081 * X),
                p.at(29) + p.r[28].apply(0.073 * X),
                r=0.088,
            )
        return p

    return b, pose, [0.35, -1, 0.42]


def prone(j, n):
    b = Gym()
    b.bench([0, -0.17], [0.53, 1.19], 0.55)
    b.beam([-0.34, 0.37, 0.11], [-0.34, 0.37, 0.72], 0.066)
    b.beam([-0.34, 0.37, 0.11], [0, 0.12, 0.11], 0.06)
    b.cylinder([-0.345, 0.37, 0.71], [-0.25, 0.37, 0.71], 0.072, GOLD)
    b.cylinder([-0.347, 0.124, -0.368], [0.27, 0.124, -0.368], 0.064, RUBBER, 1)
    b.beam([-0.345, 0, 0], [-0.345, 0.124, -0.368], 0.047, FRAME, 1)
    for s in SIDES:
        b.beam([s * 0.223, -0.62, 0.445], [s * 0.223, -0.864, 0.273], 0.041)
        b.cylinder([s * 0.223, -0.90, 0.274], [s * 0.223, -0.692, 0.274], 0.022, CHROME)

    def pose(u):
        p = Pose(j, [0, -0.113, 0.679], rx(90))
        p.head(-15)
        for s in SIDES:
            r = rx(91 + 97 * u if s == 1 or n == 34 else 91)
            p.chain(s, rx(92), r)
            p.support(s, [s * 0.223, -0.776, 0.274], s * X, -Z, s * X + Y, 0.92)
        p.set(39, p.r[29], p.at(29) - p.at(29)[0] * X)
        return p

    return b, pose, [1, 0.36, 0.33]


def quadruped(j, n):
    b = Gym()
    bench = n in (289, 290)
    h = 0.45 if bench else 0.018
    if bench:
        b.bench([-0.1, -0.15], [0.53, 1.19], h)
    else:
        b.box([0, 0.09, 0.009], [0.86, 1.61, 0.018], RUBBER)
    if n == 289:
        b.tower(0.41, -1.08)
        b.link(1, 2, 0.009, CHROME)
        b.cylinder(-0.04 * Z, 0.04 * Z, 0.07, RUBBER, 3)
    if n == 102:
        b.smith(0.435)
        b.bar(small=True)

    def pose(u):
        p = Pose(j, [0, -0.048, h + 0.560], rx(87), rx(77))
        p.head(-8)
        for s in SIDES:
            k = leg(s)
            if s == -1:
                p.chain(s, I, rx(94), rx(145))
            elif n == 97:
                p.chain(
                    s,
                    ry(-46 * u) * rx(7 + 20 * u),
                    ry(-46 * u) * rx(95),
                    ry(-46 * u) * rx(152),
                )
            elif n == 102:
                p.foot(s, [0.135, 0.48, h + 0.66 + 0.39 * u], -Z, rx(180))
                p.set(39, I, p.at(k + 2) + [0, -0.045, 0.115])
            else:
                p.chain(
                    s,
                    rx(4 + 78 * u),
                    rx(95 + 69 * u if n == 290 else 91 + 8 * u),
                    rx(152 + 20 * u),
                )
            p.support(s, [s * 0.158, -0.586, h + 0.003], Z, -Y, s * X + Y)
        if n == 289:
            cuff = p.at(30) * 0.85 + p.at(29) * 0.15
            p.set(41, p.r[29], cuff)
            rod(p, 39, [0.41, -1.08, 0.15], cuff)
        return p

    return b, pose, [1, 0.43, 0.36]


def lateral_steps(j, n):
    b = Gym()
    band(b)

    def pose(u):
        p = Pose(j, [u * 0.16, 0.11, 0.953], rx(18), I)
        for s in SIDES:
            p.foot(
                s,
                [s * 0.183 + (0.31 * u if s == 1 else 0), 0, 0.111],
                -Y + s * 0.38 * X,
                rz(8 * s),
            )
        p.chest()
        stretch(p, p.at(30) + [0.055, 0, 0.09], p.at(35) + [-0.055, 0, 0.09], r=0.064)
        return p

    return b, pose, [0.37, -1, 0.26]


def upright_thrust(j, n):
    b = Gym()
    b.box([0, 0, 0.03], [0.96, 1.26, 0.06], FRAME)
    b.tower(-0.67, 0.04, 1.56)
    b.cylinder([-0.37, 0, 0], [0.37, 0, 0], 0.083, RUBBER, 1)
    for s in SIDES:
        x = 0.39 * s
        b.beam([x, 0.53, 0.06], [x, 0.53, 1.25], 0.075)
        b.cylinder([x - 0.05, 0.53, 1.14], [x + 0.05, 0.53, 1.14], 0.074, GOLD)
        b.link(2 if s == 1 else 4, 3 if s == 1 else 5, 0.029, FRAME)
        b.beam([x, -0.478, 0.06], [x, -0.478, 1.30], 0.06)
        b.cylinder([x, -0.478, 1.28], [x, -0.478, 1.57], 0.023, RUBBER)

    def pose(u):
        hip = np.array([0, 0.297 * (1 - u), 0.944 + 0.177 * u])
        p = Pose(j, hip, rx(60 - 58 * u), rx(37 - 37 * u))
        p.head(-9 * (1 - u))
        pad = hip + [0, -0.179, -0.039]
        p.set(39, I, pad)
        for s in SIDES:
            p.foot(s, [s * 0.20, 0, 0.171], -Y + s * 0.14 * X)
            p.support(s, [s * 0.39, -0.478, 1.354], s * X, -Y, s * X - 0.8 * Z, 0.96)
            rod(p, 40 if s == 1 else 42, [s * 0.39, 0.53, 1.14], pad + s * 0.37 * X)
        return p

    return b, pose, [1, -0.38, 0.26]


def grasp(p, s, center, normal, direction, pole):
    # Centro del hueco entre palma y falanges con los dedos cerrados.
    r = basis(s * normal, -direction)
    p.hand(s, center + r.apply([s * 0.035, 0, 0.086]), pole, r, 0.96)


def squat(j, n):
    b = Gym()
    split = n in (161, 162, 299, 358)
    deep = n in (171, 172, 173, 282, 300, 301, 362) or split
    sumo = n in (114, 115, 116, 171, 172, 173, 297, 300, 301)
    smith = n in (85, 112, 116, 299, 300)
    hack = n in (108, 111, 173)
    shoulder = n in (85, 161, 171, 299, 300)
    db = n in (107, 162, 273)
    kb = n in (114, 301)
    belt = n in (282, 362)
    cable = n in (113, 147)
    width = 0.405 if sumo else 0.169
    ybar = (0.17 if split else 0.126) if shoulder else -0.193
    if split:
        b.bench([0, 0.77], [0.8, 0.29], 0.406)
    if smith:
        b.smith(ybar)
    if db:
        b.db(1)
        b.db(2)
    if kb:
        for i in range(-5, 6):
            b.cylinder(
                [0, 0, -0.166 + 0.019 * i],
                [0, 0, -0.147 + 0.019 * i],
                0.111 * np.sqrt(1 - (i / 6) ** 2),
                PLATE,
                1,
            )
        for s in SIDES:
            b.beam([s * 0.105, 0, 0], [s * 0.079, 0, -0.112], 0.026, FRAME, 1)
        b.shaft(0, 0.12, 0.016, CHROME)
    if n in (115, 172):
        b.shaft(0, 0.18, 0.016, CHROME)
        for s in SIDES:
            b.shaft(s * 0.157, 0.05, 0.108, PLATE)
            b.shaft(s * 0.157, 0.053, 0.063, GOLD)
            b.shaft(s * 0.157, 0.056, 0.04, FRAME)
    if shoulder or n in (109, 110, 112, 116, 297, 355):
        b.bar(small=shoulder)
    if n == 296:
        for i in (0, 2):
            b.link(2 + i, 3 + i, 0.017, GOLD)
    if cable:
        b.tower(0, 1.13 if n == 147 else -1.17)
        b.link(2, 3, 0.009, CHROME)
        if n == 147:
            for side in SIDES:
                b.cylinder([0, 0.12, 0], [side * 0.068, 0.065, 0], 0.016, RUBBER, 1)
                b.cylinder(
                    [side * 0.068, 0.065, 0],
                    [side * 0.068, -0.072, 0],
                    0.016,
                    RUBBER,
                    1,
                )
                b.cylinder(
                    [side * 0.068, -0.07, 0], [side * 0.068, -0.096, 0], 0.033, GOLD, 1
                )
        else:
            b.shaft(0, 0.44, 0.016, CHROME)
    if belt:
        for s in SIDES:
            b.box([s * 0.276, 0, 0.106], [0.319, 0.65, 0.212], FRAME)
            b.box([s * 0.276, 0, 0.217], [0.318, 0.64, 0.017], RUBBER)
        b.box([0, 0, 0], [0.385, 0.27, 0.112], RUBBER, 1)
        if n == 362:
            b.link(4, 5, 0.04, FRAME)
            b.shaft(0.45, 0.051, 0.172, PLATE, 6)
            b.shaft(0.45, 0.058, 0.068, GOLD, 6)
            b.beam([0, 0.74, 0.05], [0, 0.74, 0.39], 0.08)
        b.link(2, 3, 0.018, CHROME)
        b.tower(-0.73, 0.51)
        b.cylinder([-0.065, 0, 0.09], [0.065, 0, 0.09], 0.069, GOLD)
        b.beam([-0.73, 0.51, 0.079], [0, 0, 0.079], 0.056)
    if hack:
        for s in SIDES:
            x = s * 0.56
            b.box([x, 0.07, 0.033], [0.09, 1.16, 0.066], FRAME)
            b.beam([x, -0.27, 0.065], [x, 0.54, 1.95], 0.077)
            b.cylinder([x, -0.38, 0.068], [x, 0.43, 1.956], 0.03, CHROME)
            b.shaft(s * 0.69, 0.059, 0.201, PLATE)
            b.shaft(s * 0.69, 0.063, 0.078, GOLD)
            b.shaft(s * 0.69, 0.10, 0.045, CHROME)
            if n == 173:
                b.beam([x, 0, 0], [x, -0.276, 0], 0.065, FRAME, 1)
                b.cylinder([s * 0.302, -0.276, 0], [x, -0.276, 0], 0.021, CHROME, 1)
            else:
                b.cylinder([s * 0.34, 0, 0], [s * 0.79, 0, 0], 0.034, FRAME, 1)
                b.cylinder([s * 0.34, 0, 0], [s * 0.34, -0.245, 0], 0.016, CHROME, 1)
                b.box([x, 0, 0], [0.094, 0.09, 0.105], FRAME, 1)
        if n == 173:
            b.shaft(0, 0.62, 0.034, FRAME)
        b.box([0, 0.5, 1.93], [1.2, 0.09, 0.085], FRAME)
        if n == 173:
            b.box([0, -0.10, -0.22], [0.48, 0.105, 0.69], RUBBER, 1, rot=rx(-21))
    if n == 358:
        b.box([0, -0.28, 0.006], [0.68, 0.74, 0.012], RUBBER)

    def pose(u):
        t = 1 - u
        height = 0.225 if belt else 0
        low = (
            0.611
            if deep
            else 0.72
            if n in (107, 108, 114, 115, 116, 297)
            else 0.952
            if n == 355
            else 0.902
        )
        if n == 297:
            low = 0.577
        if n == 85:
            low = 0.861
        top = 1.015 if sumo else 1.010 if split or belt else 1.068
        angle = (24 if deep else 53 if sumo else 76) * t
        if n == 85:
            angle = 57 * t
        if n == 297:
            angle = 63 * t
        if n == 109:
            angle = 64 * t
        if n == 173:
            angle = -21
        back = (0.19 if deep else 0.262 if not sumo else 0.23) * t
        if split:
            back = 0.05 + 0.096 * t
        if shoulder and smith:
            back = ybar - rx(angle).apply([0, 0.121, 0.421])[1]
        if n == 173:
            back = 0.124 - 0.14 * t
        if n == 147:
            back = 0.36 * t - 0.045 * u
        hip = np.array([0, back, height + low * t + top * u])
        a = rx(angle)
        p = Pose(j, hip, a, rx(angle * 0.56))
        p.head(-angle * 0.24)
        for s in SIDES:
            if split and s == -1:
                p.foot(s, [s * 0.145, 0.702, 0.468], -Y - Z, rx(139))
            else:
                x = 0.282 if belt else width
                y = -0.304 if split else -0.08 if sumo else 0
                p.foot(
                    s,
                    [s * x, y, 0.111 + height],
                    -Y + s * (1.15 if sumo else 0.26) * X,
                    rz(s * (38 if sumo else 9)),
                )
        if belt:
            p.set(39, I, hip)
            rod(p, 40, [0, 0, 0.09], hip - 0.067 * Z)
            if n == 362:
                end = np.array([0, 0, 0.20 + 0.30 * u])
                rod(p, 42, [0, 0.74, 0.39], end)
                p.set(44, I, end)
            p.chest()
        elif n == 358:
            p.chest()
        elif shoulder or n == 173:
            bar = hip + a.apply([0, 0.121, 0.421])
            if smith:
                bar[1] = ybar
            if n == 173:
                bar = hip + a.apply([0, 0.265, 0.436])
            p.set(39, I, bar)
            for s in SIDES:
                if n != 173:
                    grasp(
                        p,
                        s,
                        bar + s * 0.378 * X,
                        (a * rx(28)).apply(Y),
                        (a * rx(28)).apply(Z),
                        a.apply(Y - Z) + s * 0.24 * X,
                    )
                    continue
                p.hand(
                    s,
                    bar + [s * 0.39, -0.062 if n != 173 else -0.29, -0.064],
                    s * X - Z,
                    basis(-s * Y, -Z),
                    True,
                )
        else:
            shoulderpos = (p.at(9) + p.at(19)) * 0.5
            z = shoulderpos[2] - 0.567
            if db or n == 296:
                bar = np.array([0, ybar, max(z, 0.23) if n == 107 else z])
            else:
                # Elegir la altura a partir del alcance real de ambos brazos.
                x = (
                    0.34
                    if hack
                    else 0.052
                    if kb or n in (115, 172)
                    else 0.205
                    if sumo
                    else 0.268
                )
                y = -0.197 if kb or n in (115, 172) else ybar
                reach = sum(np.linalg.norm(d) for d in np.diff(j[9:12], axis=0)) - 0.003
                # Intersección del raíl con la esfera de alcance de la muñeca.
                rail = Z + 0.43 * Y if hack else Z
                start = np.array([x, -0.498 if hack else y, 0])
                delta = (
                    start + 0.086 * Z + (0.035 * X if hack else -0.035 * Y) - p.at(9)
                )
                mid = -(delta @ rail) / (rail @ rail)
                dist = np.linalg.norm(delta + mid * rail)
                z = mid - np.sqrt(max(0, reach**2 - dist**2) / (rail @ rail))
                y = (start + z * rail)[1]
                if n == 297:
                    z = max(0.218, z)
                if n in (115, 172):
                    z = max(0.16, z)
                bar = np.array([0, y, z])
            if db:
                bar[1] = shoulderpos[1] - 0.041
            if n == 113:
                rod(p, 40, [0, -1.17, 0.15], bar)
            if n == 147:
                bar = hip + [0, -0.186, -0.155]
                rod(p, 40, [0, 1.13, 0.15], bar + 0.12 * Y)
            if hack:
                p.set(39, I, [0, -0.38 + 0.43 * z, z])
            else:
                p.set(39, I, bar)
            for s in SIDES:
                if not db and n != 296:
                    if n == 147 or hack:
                        grasp(
                            p,
                            s,
                            bar + s * (0.068 if n == 147 else x) * X,
                            s * X,
                            -Z,
                            Y + s * X,
                        )
                    else:
                        grasp(p, s, bar + s * x * X, -Y, -Z, Y + s * X)
                    continue
                handle = bar + s * (0.31 if db else 0.294) * X
                if db:
                    p.set(39 if s == 1 else 40, rz(90), handle)
                if n == 296:
                    rod(p, 40 if s == 1 else 42, [s * 0.18, -0.086, 0.018], handle)
                p.hand(
                    s,
                    handle + [0, 0.02, 0.079],
                    s * X + Y,
                    I if db else basis(-s * Y, Z),
                    True,
                )
        return p

    return b, pose, [0.7, -1, 0.29] if sumo else [1, -0.56, 0.23]


def nordic(j, n):
    b = Gym()
    b.box([0, 0.218, 0.048], [0.64, 0.77, 0.096], RUBBER)
    for s in SIDES:
        b.beam([s * 0.265, 0.46, 0.046], [s * 0.265, 0.46, 0.34], 0.066)
    b.cylinder([-0.3, 0.438, 0.294], [0.3, 0.438, 0.294], 0.067, PLATE)

    def pose(u):
        a = rx(64 * (1 - u))
        hip = np.array([0, 0, 0.181]) + a.apply([0, 0.007, 0.535])
        p = Pose(j, hip, a)
        for s in SIDES:
            p.chain(s, a, rx(90), rx(142))
        p.chest()
        return p

    return b, pose, [1, -0.45, 0.29]


def switches(j, n):
    b = Gym()
    b.box([0, -0.23, 0.009], [1.54, 1.34, 0.018], RUBBER)

    def pose(u):
        p = Pose(j, [0, 0, 0.246], rx(-24), rx(-22))
        a = (2 * u - 1) * 92
        for s in SIDES:
            p.foot(
                s,
                [
                    s * 0.441,
                    -0.551,
                    0.099
                    + 0.056 * np.cos(np.deg2rad(a))
                    + 0.014 * np.sin(np.deg2rad(2 * a)) ** 2,
                ],
                Z * np.cos(np.deg2rad(a)) + (X + s * 0.62 * Y) * np.sin(np.deg2rad(a)),
                ry(a) * rz(25 * s),
            )
            k = leg(s)
            # La rótula y el empeine siguen el plano de flexión de la rodilla.
            thigh = p.at(k + 1) - p.at(k)
            shin = p.at(k + 2) - p.at(k + 1)
            hinge = unit(np.cross(thigh, shin))
            for bone, d in [(k, thigh), (k + 1, shin)]:
                p.set(
                    bone,
                    basis(hinge, -d) * basis(X, j[bone] - j[bone + 1]).inv(),
                    p.at(bone),
                )
            p.set(k + 2, p.r[k + 1] * rx(42), p.at(k + 2))
            for toe in (k + 3, k + 4):
                p.follow(toe, k + 2)
            p.support(s, [s * 0.335, 0.245, 0.031], Z, -Y + s * 0.84 * X, s * X + Y)
        return p

    return b, pose, [0.37, -1, 0.68]


def horizontal_press(j, n):
    b = Gym()
    b.bench([0, 0.33], [0.56, 0.52], 0.46)
    b.box([0, 0.687, 0.852], [0.51, 0.112, 0.87], RUBBER, rot=rx(-26))
    for s in SIDES:
        x = 0.56 * s
        b.box([x, -0.163, 0.057], [0.122, 1.87, 0.114], FRAME)
        b.cylinder([x, -1.03, 0.426], [x, 0.252, 0.426], 0.035, CHROME)
        for y in (-1.03, 0.252):
            b.beam([x, y, 0.06], [x, y, 0.45], 0.086)
        b.beam([x, 0.32, 0.11], [0, 0.32, 0.11], 0.08)
        b.cylinder([s * 0.34, 0.11, 0.59], [s * 0.34, 0.463, 0.59], 0.016, CHROME)
        b.beam([s * 0.34, 0.46, 0.59], [s * 0.34, 0.46, 0.12], 0.049)
        b.box([x, 0, 0.423], [0.106, 0.201, 0.109], PLATE, 1)
        b.beam([x, 0, 0.426], [x, 0, 0.768], 0.07, FRAME, 1)
        b.cylinder([x, 0.01, 0.704], [x * 1.41, 0.01, 0.704], 0.027, CHROME, 1)
        b.cylinder([x * 1.12, 0.01, 0.704], [x * 1.26, 0.01, 0.704], 0.211, PLATE, 1)
        b.cylinder([x * 1.11, 0.01, 0.704], [x * 1.27, 0.01, 0.704], 0.069, GOLD, 1)
    b.box([0, 0, 0.77], [1.121, 0.065, 0.51], FRAME, 1)
    b.box([0, 0.035, 0.77], [1.01, 0.024, 0.46], RUBBER, 1)

    def pose(u):
        p = Pose(j, [0, 0.36, 0.641], rx(-26), I)
        pad = -0.246 - 0.416 * u
        p.set(39, I, [0, pad, 0])
        for s in SIDES:
            grasp(p, s, np.array([s * 0.34, 0.305, 0.59]), s * X, -Z, s * X + Y)
            p.foot(
                s,
                [s * 0.291, pad + 0.158, 0.726],
                s * 0.31 * X + Z,
                rx(-90) * rz(s * 22),
            )
        return p

    return b, pose, [1, -0.38, 0.52]
