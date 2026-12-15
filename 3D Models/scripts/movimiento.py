"""Retarget cinemático en metros. Los cuaterniones describen transformaciones rígidas."""

import numpy as np
from scipy.spatial.transform import Rotation as R

import maquinas as machine
from perfiles import ALTERNATE, UNILATERAL, signal
from perfiles import arm as constrained_arm

Z = np.array([0.0, 0.0, 1.0])
X = np.array([1.0, 0.0, 0.0])
Y = np.array([0.0, 1.0, 0.0])
I = R.identity()


def unit(v):
    return v / max(1e-9, np.linalg.norm(v))


def basis(x, z):
    z = unit(z)
    x = unit(x - z * np.dot(x, z))
    y = unit(np.cross(z, x))
    return R.from_matrix(np.column_stack((x, y, z)))


def swing(a, b):
    a, b = unit(a), unit(b)
    cross = np.cross(a, b)
    dot = np.clip(a @ b, -1, 1)
    if dot < -0.99999:
        return R.from_rotvec(unit(np.cross(a, X if abs(a @ X) < 0.8 else Y)) * np.pi)
    return R.from_quat([*cross, 1 + dot]) if dot < 0.9999999 else I


def turn(a, b, axis, limit):
    axis = unit(axis)
    a = a - (a @ axis) * axis
    b = b - (b @ axis) * axis
    if np.linalg.norm(a) * np.linalg.norm(b) < 0.02:
        return I
    ang = np.arctan2(axis @ np.cross(a, b), a @ b)
    return R.from_rotvec(axis * np.clip(ang, -limit, limit))


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def mid(a, b, frac):
    return R.from_rotvec((b * a.inv()).as_rotvec() * frac) * a


def ik(origin, target, pole, l1, l2):
    v = target - origin
    direction = unit(v)
    d = np.clip(np.linalg.norm(v), abs(l1 - l2) + 0.004, (l1 + l2) * 0.998)
    u = (d * d + l1 * l1 - l2 * l2) / (2 * d)
    side = pole - origin
    side -= direction * (side @ direction)
    if np.linalg.norm(side) < 0.001:
        side = Y - direction * (Y @ direction)
    return origin + direction * u + unit(side) * np.sqrt(
        max(0, l1 * l1 - u * u)
    ), origin + direction * d


def timeline(doc, fps):
    if doc.get("perfil_video") == "inclinado":
        yield from timeline_inclinado(doc, fps)
        return
    if doc.get("perfil_video") == "hip-thrust-vertical":
        from captura_hip_thrust import timeline_hip_thrust

        yield from timeline_hip_thrust(doc, fps)
        return
    if doc.get("perfil_video") == "apertura-inversa":
        from captura_apertura import timeline_apertura

        yield from timeline_apertura(doc, fps)
        return
    rows = doc["poses"]
    ms = np.array(doc["ms"])
    indices = np.array([a["index"] for a in rows])
    starts = np.r_[0, ms.cumsum()][indices]
    total = ms.sum()
    raw = np.array([a["body"] for a in rows])
    # Misma cámara para todos los dibujos; combina posición en pantalla y profundidad estimada.
    params, active = signal(raw, doc["id"])
    doc["active_side"] = active
    world = raw[:, :, :3]
    screen = raw[:, :, 3:5]
    scale = []
    for j, k in [(11, 23), (12, 24), (23, 25), (24, 26), (11, 13), (12, 14)]:
        length = np.linalg.norm(screen[:, j] - screen[:, k], axis=1)
        scale.extend(
            (
                np.linalg.norm(world[:, j, :2] - world[:, k, :2], axis=1)
                / np.maximum(0.015, length)
            )[length > 0.07]
        )
    scale = np.median(scale)
    hips = screen[:, [23, 24]].mean(1)
    world = world - world[:, [23, 24]].mean(1)[:, None]
    world[:, :, :2] = 0.72 * (screen - hips[:, None]) * scale + 0.28 * world[:, :, :2]

    def convert(v):
        return v[..., [0, 2, 1]] * np.array([1, 1, -1])

    world = convert(world)
    up = world[:, [11, 12]].mean(1) - world[:, [23, 24]].mean(1)
    best = np.argmax(up[:, 2] / np.maximum(0.001, np.linalg.norm(up, axis=1)))
    across = world[:, 11] - world[:, 12] + world[:, 23] - world[:, 24]
    # Las dos piernas extendidas proporcionan una vertical independiente del gesto del tronco.
    standing = world[best, [23, 24]].mean(0) - world[best, [27, 28]].mean(0)
    upref = Z if "seated" in doc["name"] else unit(0.75 * unit(standing) + 0.25 * Z)
    orient = basis(across.mean(0), upref).inv()
    world = orient.apply(world.reshape(-1, 3)).reshape(world.shape)
    hands = np.array(
        [
            [
                orient.apply(convert(np.array(h["nudillos"]))) if h else [0.0, 0.0, 0.0]
                for h in a["hands"]
            ]
            for a in rows
        ]
    )
    doc["torso_inicial"] = basis(
        world[0, 11] - world[0, 12],
        world[0, [11, 12]].mean(0) - world[0, [23, 24]].mean(0),
    )
    count = max(2, round(total * fps / 1000))
    for fi in range(count):
        msnow = fi * total / count
        k = np.searchsorted(starts, msnow, side="right") - 1
        nxt = (k + 1) % len(rows)
        stop = starts[nxt] if nxt else total
        end_hold = starts[k] + min(100.0, ms[indices[k]] * 0.18)
        x = np.clip((msnow - end_hold) / max(1, stop - end_hold), 0, 1)
        t = x * x * (3 - 2 * x)
        p = (1 - t) * world[k] + t * world[nxt]
        palms = (1 - t) * hands[k] + t * hands[nxt]
        footpix = screen[:, [27, 28], 1].mean(1)
        jump = (
            max(
                0.0, (footpix.max() - ((1 - t) * footpix[k] + t * footpix[nxt])) * scale
            )
            if doc["id"] == "0514"
            else 0.0
        )
        yield (
            p,
            palms,
            jump,
            (1 - t) * params[k] + t * params[nxt],
            (1 - t) * k + t * (nxt if nxt else len(rows)),
        )


def timeline_inclinado(doc, fps):
    """Reconstruye una extensión bilateral grabada de perfil a partir del brazo visible."""
    from scipy.ndimage import gaussian_filter1d

    capture = np.asarray([row["body"] for row in doc["poses"]])
    index = np.asarray([row["index"] for row in doc["poses"]])
    side = {"izquierdo": 0, "derecho": 1}.get(doc.get("lado_visible"))
    if side is None:
        side = int(np.argmax(capture[:, [15, 16], 5].mean(0)))
    screen = capture[:, :, 3:5]
    facing = np.sign(np.median(screen[:, 25 + side, 0] - screen[:, 23 + side, 0]))
    if not facing:
        raise ValueError("No se puede determinar hacia dónde mira la persona.")

    def direction(start, stop):
        v = screen[:, stop + side] - screen[:, start + side]
        return np.arctan2(-v[:, 1], facing * v[:, 0])

    torso = np.median(direction(23, 11))
    upper = np.median(direction(11, 13))
    lower = gaussian_filter1d(np.unwrap(direction(13, 15)), 0.9, mode="wrap")
    count = round(sum(doc["ms"]) * fps / 1000)
    phases = np.arange(count) * len(doc["ms"]) / count
    hand_tracks = screen[:, [17 + side, 19 + side]].mean(1) - screen[:, 15 + side]
    hand_angle = np.arctan2(-hand_tracks[:, 1], facing * hand_tracks[:, 0])
    fore_angle = direction(13, 15)
    difference = np.arctan2(np.sin(hand_angle - fore_angle), np.cos(hand_angle - fore_angle))
    confident = capture[:, [15 + side, 17 + side, 19 + side], 5].min(1) >= 0.65
    flex = np.zeros(len(index))
    if confident.any():
        flex = np.interp(index, index[confident], difference[confident], period=len(doc["ms"]))
    flex = gaussian_filter1d(np.clip(flex, -np.deg2rad(28), np.deg2rad(28)), 1.1, mode="wrap")
    flex = np.interp(phases, index, flex, period=len(doc["ms"]))
    lower = np.interp(phases, index, lower, period=len(doc["ms"]))

    def sagittal(angle):
        return np.array([0, -np.cos(angle), np.sin(angle)])

    for i, angle in enumerate(lower):
        p = np.zeros((33, 3))
        for j, sign in enumerate((1, -1)):
            p[23 + j] = [sign * 0.09, 0, 0]
            p[11 + j] = [sign * 0.19, 0, 0] + 0.47 * sagittal(torso)
            p[13 + j] = p[11 + j] + 0.28 * sagittal(upper)
            p[15 + j] = p[13 + j] + 0.25 * sagittal(angle)
            p[19 + j] = p[15 + j] + sagittal(angle + flex[i])
        yield p, np.zeros((2, 3)), 0, np.zeros(2), i


def grip_offset(sign):
    return np.array([-0.021 * sign, -0.022, -0.078])


def support_grip(head, side):
    index = head["Índice 1" + side]
    pinky = head["Meñique 1" + side]
    rest = basis(pinky - index, 0.5 * (index + pinky) - head["Mano" + side])
    return basis(-Z, -Y) * rest.inv()


class Rig:
    def __init__(self, asset):
        self.names = list(asset["names"])
        self.h = dict(zip(self.names, asset["head"].astype(float)))
        self.t = dict(zip(self.names, asset["tail"].astype(float)))
        self.press_h, self.press_t = self.h.copy(), self.t.copy()
        for side in (".L", ".R"):
            pivot = self.h["Pie" + side] - [0, 0, machine.PRESS_PIVOT_DROP]
            self.press_h["Pie" + side] = self.press_t["Pierna" + side] = pivot

    def pose(self, p, palms, jump, params, phase, doc, wrist_rotations=None):
        code = doc["id"]
        name = doc["name"]
        incline = doc.get("perfil_video") == "inclinado"
        supported = doc.get("perfil_video") == "hip-thrust-vertical"
        fly = doc.get("perfil_video") == "apertura-inversa"
        seated = "seated" in name or incline
        bodyweight = doc["equipment"] == "body weight"
        bar = doc["equipment"] == "barbell"
        lower = code in {"0432", "0514", "3221", "0795", "1759"}
        single = code in {"0795", "1759"}
        h, t = (self.press_h, self.press_t) if code == "0739" else (self.h, self.t)
        q = {}
        head = {}
        fixed = {}

        def put(n, parent, rotation=None):
            q[n] = rotation if rotation is not None else q[parent]
            head[n] = (
                head[parent] + q[parent].apply(h[n] - h[parent])
                if parent
                else h[n].copy()
            )
            return head[n] + q[n].apply(t[n] - h[n])

        def aim(n, parent, vec):
            source = q[parent]
            return put(n, parent, swing(source.apply(t[n] - h[n]), vec) * source)

        bilateral = not any(
            s in name
            for s in (
                "alternate",
                "alternat",
                "one arm",
                "single leg",
                "one leg",
                "cross body",
                "side",
                "stretch",
                "single",
                "stiff leg",
            )
        ) and code not in ALTERNATE | UNILATERAL | {"1689", "3221", "0361", "0388"}
        p = p.copy()
        if bilateral and not fly:
            mirror = np.array([-1.0, 1.0, 1.0])
            for j in [13, 15]:
                vec = 0.5 * ((p[j] - p[11]) + (p[j + 1] - p[12]) * mirror)
                p[j + 1] = p[12] + vec * mirror
                p[j] = p[11] + vec
        across = unit(p[11] - p[12])
        axis = unit(p[[11, 12]].mean(0) - p[[23, 24]].mean(0))
        torso = (
            doc["torso_inicial"]
            if code in UNILATERAL | {"0795"}
            else basis(across, axis)
        )
        if not (incline or supported) and code not in {"0432", "0794", "1689", "1759", "0514", "3221"}:
            torso = mid(I, torso, 0.40)
        bend = float(params.mean())
        if code == "0432":
            # El dibujo más inclinado tiene ambas manos más bajas en relación con los hombros.
            bend = 1 - bend
            torso = R.from_rotvec(X * np.deg2rad(4 + 78 * bend))
        if code in {"0095", "0109"}:
            torso = I
        if code == "1689":
            torso = R.from_rotvec(Z * np.deg2rad(13 * (params[1] - params[0])))
        if code == "0377":
            torso = R.from_rotvec(X * np.deg2rad(74))
        hiprot = mid(
            I,
            torso,
            0.88
            if code == "0432"
            else 0.64
            if code == "0377"
            else 0.36
            if lower
            else 0.14,
        )
        if code == "1689" or incline:
            hiprot = I
        is_machine = code in machine.MAQUINAS
        if is_machine:
            torso = machine.rx(-machine.lean(code))
            hiprot = machine.rx(-0.8 * machine.lean(code)) if code == "0739" else I
        put("Pelvis", None, hiprot)
        if supported:
            support_root = p[[23, 24]].mean(0) - head["Pelvis"]
            # Con el tobillo fijo, la ley de cosenos convierte la flexión
            # progresiva de rodilla en altura de pelvis para este rig.
            thigh, shin = "Muslo.L", "Pierna.L"
            l1 = np.linalg.norm(t[thigh] - h[thigh])
            l2 = np.linalg.norm(t[shin] - h[shin])
            angle = np.deg2rad(78 + 86 * params[0] ** 1.35)
            distance_sq = l1**2 + l2**2 - 2 * l1 * l2 * np.cos(angle)
            offset = head["Pelvis"] + hiprot.apply(h[thigh] - h["Pelvis"])
            ankle = p[27]
            xy = offset[:2] + support_root[:2] - ankle[:2]
            height_sq = distance_sq - xy @ xy
            if height_sq <= 0:
                raise ValueError("La pelvis queda fuera del alcance del apoyo de los pies.")
            support_root[2] = ankle[2] - offset[2] + np.sqrt(height_sq)
        for n, parent, s in [
            ("Lumbar", "Pelvis", 0.55),
            ("Dorsal", "Lumbar", 0.8),
            ("Tórax", "Dorsal", 1),
        ]:
            put(n, parent, mid(hiprot, torso, s))
        put("Cuello", "Tórax", mid(I, torso, 0.78))
        put("Cabeza", "Cuello", mid(I, torso, 0.72))
        # Anclar los dos pies de los ejercicios de tren superior a la postura de reposo.
        for j, side in enumerate((".L", ".R")):
            a, b, f = "Muslo" + side, "Pierna" + side, "Pie" + side
            sgn = 1 - 2 * j
            if supported:
                origin = head["Pelvis"] + support_root + hiprot.apply(h[a] - h["Pelvis"])
                knee, ankle = ik(origin, p[27 + j], p[25 + j],
                                 np.linalg.norm(t[a] - h[a]), np.linalg.norm(t[b] - h[b]))
                va, vb = knee - origin, ankle - knee
            elif code == "0377":
                va = (
                    np.array([sgn * 0.28, -0.14, -0.98])
                    if j == 0
                    else np.array([sgn * 0.14, -0.72, -0.69])
                )
                vb = (
                    np.array([0.02, 0.18, -0.98])
                    if j == 0
                    else np.array([0.0, 0.97, 0.15])
                )
            elif seated:
                va = np.array([sgn * 0.17, -0.96, -0.15])
                vb = np.array([sgn * 0.07, -0.06, -1.0])
            elif code == "0432":
                va = R.from_rotvec(X * np.deg2rad(2 - 32 * bend)).apply(t[a] - h[a])
                vb = R.from_rotvec(X * np.deg2rad(5 * bend)).apply(t[b] - h[b])
            elif code == "1759":
                # El cambio de altura de las manos respecto al hombro distingue las dos posturas.
                flex = float(params.mean())
                if j == 0:
                    va = np.array([0.12, -(0.15 + 0.82 * flex), -(0.94 - 0.69 * flex)])
                    vb = np.array([0.10, -(0.20 + 0.76 * flex), -(0.97 - 0.79 * flex)])
                else:
                    va = np.array([-0.12, -(0.15 + 0.83 * flex), -(0.97 - 1.21 * flex)])
                    vb = np.array([-0.03, 0.07 + 0.40 * flex, -0.95])
            elif code == "0795":
                va = t[a] - h[a]
                vb = t[b] - h[b]
                if j == 1:
                    upper = unit(p[25 + j] - p[23 + j])
                    shin = unit(p[27 + j] - p[25 + j])
                    angle = np.arccos(np.clip(upper @ shin, -1, 1))
                    vb = R.from_rotvec(X * angle).apply(vb)
            elif lower:
                va = p[25 + j] - p[23 + j]
                vb = p[27 + j] - p[25 + j]
            else:
                va = t[a] - h[a]
                vb = t[b] - h[b]
            if is_machine:
                origin = machine.hip(code) + hiprot.apply(h[a] - h["Pelvis"])
                va, vb, machine_foot = machine.foot_solution(
                    code, params[j], sgn, self, side, origin, ik
                )
            if code == "0739":
                put(a, "Pelvis", basis(X, va) * basis(X, t[a] - h[a]).inv())
                put(b, a, basis(X, vb) * basis(X, t[b] - h[b]).inv())
            else:
                aim(a, "Pelvis", va)
                aim(b, a, vb)
            foot_dir = p[31 + j] - p[27 + j]
            foot_rot = mid(I, swing(t[f] - h[f], foot_dir), 0.50) if single else I
            if is_machine:
                foot_rot = machine_foot
            put(f, b, foot_rot)
            put("Metatarso" + side, f, foot_rot)
            put("Rótula" + side, a, mid(q[a], q[b], 0.45))
        ankles = np.array([head["Pie.L"], head["Pie.R"]])
        root = np.array([0.0, 0.0, -0.835 - ankles[:, 2].min() + jump])
        if lower:
            root[:2] = -ankles[:, :2].mean(0) + np.array([0.0, 0.06])
        if single:
            support = 0 if code == "0795" else 1
            root[:2] = h[["Pie.L", "Pie.R"][support]][:2] - ankles[support, :2]
            root[2] = -0.835 - ankles[support, 2]
        if seated:
            root[2] = -0.835 - ankles[:, 2].mean()
        if is_machine:
            root = machine.hip(code) - h["Pelvis"]
        if supported:
            root = support_root
        targets = []
        elbows = []
        shoulders = []
        for j, side in enumerate((".L", ".R")):
            sg = 1 - 2 * j
            cl = "Clavícula" + side
            up = unit(p[13 + j] - p[11 + j])
            lower_arm = unit(p[15 + j] - p[13 + j])
            enabled = code not in UNILATERAL or j == doc["active_side"]
            up, lower_arm = constrained_arm(code, sg, params[j], up, lower_arm, enabled)
            if code == "0377":
                lift = params[j]
                up = (
                    unit(np.array([sg * 0.11, 0.04 + 0.89 * lift, -1.0 + 0.75 * lift]))
                    if j == 0
                    else unit(np.array([0.01, -0.35, -0.98]))
                )
                lower_arm = unit(np.array([0.03, -0.11, -0.99]))
            extra = 0 if incline or fly else max(0, up[2] + 0.25) * 0.24
            if code == "0095":
                extra = np.deg2rad(15) * params[j]
            if code == "0109":
                extra = np.deg2rad(31)
            if is_machine:
                extra = (
                    0.23 * (1 - params[j])
                    if code == "0198"
                    else 0.07
                    if code == "0576"
                    else 0.0
                )
            qc = R.from_rotvec(-Y * sg * extra) * torso
            put(cl, "Tórax", qc)
            put("Escápula" + side, "Tórax", mid(torso, qc, 0.6))
            arm = "Brazo" + side
            fore = "Antebrazo" + side
            sh = head[cl] + qc.apply(h[arm] - h[cl])
            ell = sh + up * np.linalg.norm(t[arm] - h[arm])
            end = ell + lower_arm * np.linalg.norm(t[fore] - h[fore])
            passive = not enabled or code == "0795"
            if passive:
                # El brazo libre acompaña al tórax. En la elevación y la rotación
                # externa la mano descansa junto a la cresta ilíaca del mismo lado.
                qc = torso
                put(cl, "Tórax", qc)
                put("Escápula" + side, "Tórax", qc)
                sh = head[cl] + qc.apply(h[arm] - h[cl])
                if code in {"0355", "0864"}:
                    end = sh + qc.apply(np.array([sg * 0.283, -0.134, 0.188]) - h[arm])
                    ell = sh + qc.apply(np.array([sg * 0.40, 0.10, 0.31]) - h[arm])
                else:
                    ell = sh + qc.apply(t[arm] - h[arm])
                    end = ell + qc.apply(t[fore] - h[fore])
            elif is_machine:
                wrist, _ = machine.wrist_solution(
                    code, params[j], sg, self, side, basis
                )
                end = wrist - root
                if code == "0576":
                    offset = [sg * 0.25, 0.08, -0.12]
                elif code == "0198":
                    offset = [sg * 0.23, 0.06, -0.22]
                elif code == "0739":
                    offset = [sg * 0.097, -0.020, -0.247]
                else:
                    offset = [sg * 0.10, 0.15, -0.19]
                ell = sh + np.array(offset)
            elif code in {"0095", "0432"}:
                # Brazos casi extendidos. El agarre recorre una línea próxima
                # al frente de las piernas y conserva una separación constante.
                x, y = (0.292, -0.192) if bar else (0.17, -0.245 - 0.005 * bend)
                end = np.array([sg * x, y, 0.0]) - root
                reach = (
                    np.linalg.norm(t[arm] - h[arm])
                    + np.linalg.norm(t[fore] - h[fore])
                    - 0.0022
                )
                dz = np.sqrt(max(0.01, reach**2 - np.sum((end[:2] - sh[:2]) ** 2)))
                end[2] = sh[2] - dz
                ell = (end + sh) / 2 + np.array([sg * 0.02, 0.09, 0.0])
            elif code == "1689":
                extension = params[j]
                end = sh + np.array(
                    [
                        sg * (0.065 - 0.104 * extension),
                        -0.172 - 0.354 * extension,
                        -0.035 + 0.027 * extension,
                    ]
                )
                ell = sh + np.array([sg * 0.17, 0.14, -0.036])
            elif supported:
                rotation = support_grip(h, side)
                from captura_hip_thrust import GRIP_HALF_WIDTH, GRIP_Y, GRIP_Z

                center = np.array([sg * GRIP_HALF_WIDTH, GRIP_Y, GRIP_Z])
                end = center - rotation.apply(grip_offset(sg)) - root
                ell = p[13 + j] - root
            elif fly:
                end = sh + p[15 + j] - p[11 + j]
                ell = sh + p[13 + j] - p[11 + j]
            elif not incline and not bar and not bodyweight:
                clearance = ease((0.32 - end[2]) / 0.12) * ease(
                    (0.25 - abs(end[1])) / 0.12
                )
                end[0] += sg * clearance * max(0.0, 0.345 - sg * end[0])
            targets.append(end)
            elbows.append(ell)
            shoulders.append(sh)
        if bar:
            center = np.mean(targets, axis=0)
            width = np.clip(abs(targets[0][0] - targets[1][0]) / 2, 0.15, 0.49)
            if code == "0106":
                width = 0.145
            # Mantener el eje común de ambos agarres rígido y horizontal.
            center[0] = 0.0
            if center[2] < 0.5:
                center[1] = min(center[1], -0.153)
            targets = [center + X * width, center - X * width]
        grips = []
        axes = []
        handle_axes = []
        for j, side in enumerate((".L", ".R")):
            sg = 1 - 2 * j
            a = "Brazo" + side
            b = "Antebrazo" + side
            hand = "Mano" + side
            cl = "Clavícula" + side
            ra = t[a] - h[a]
            rb = t[b] - h[b]
            el, wr = ik(
                shoulders[j],
                targets[j],
                elbows[j],
                np.linalg.norm(ra),
                np.linalg.norm(rb),
            )
            upper = el - shoulders[j]
            fore = unit(wr - el)
            base = swing(q[cl].apply(ra), upper) * q[cl]
            # Mantener el roll del húmero al extender el codo, cuando el plano
            # hombro–codo–muñeca deja de determinar un eje de torsión.
            if code == "0739":
                base = basis(X, upper) * basis(X, ra).inv()
            put(a, cl, base)
            if code in {"0109", "0423"} and (code == "0109" or j == doc["active_side"]):
                hinge = unit(np.cross(ra, rb))
                fore_rotation = basis(q[a].apply(hinge), fore) * basis(hinge, rb).inv()
                put(b, a, fore_rotation)
            else:
                aim(b, a, fore)
            griprot = q[b]
            if wrist_rotations is not None and wrist_rotations[j] is not None:
                griprot = wrist_rotations[j]
            if supported:
                griprot = support_grip(h, side)
            if fly:
                index, pinky = h["Índice 1" + side], h["Meñique 1" + side]
                rest = basis(pinky - index, (index + pinky) * 0.5 - h[hand])
                grip_basis = basis(sg * np.cross(Z, fore), fore)
                griprot = grip_basis * rest.inv()
                handle_axes.append(grip_basis.apply(X))
            if incline:
                # Agarre prono: el índice y el meñique delimitan el eje de la barra.
                # La flexión de muñeca procede de los puntos visibles de la mano.
                index = h["Índice 1" + side]
                pinky = h["Meñique 1" + side]
                rest = basis(pinky - index, 0.5 * (index + pinky) - h[hand])
                observed = p[19 + j] - p[15 + j]
                griprot = basis(sg * X, observed) * rest.inv()
            if is_machine:
                _, griprot = machine.wrist_solution(
                    code, params[j], sg, self, side, basis
                )
            put(hand, b, griprot)
            put("Torsión radio" + side, b, mid(q[b], griprot, 0.56))
            for finger in ["Pulgar", "Índice", "Medio", "Anular", "Meñique"]:
                parent = hand
                for k in range(1, 4):
                    n = f"{finger} {k}" + side
                    angle = (
                        [0.43, 1.0, 1.63] if finger == "Pulgar" else [0.72, 1.72, 2.37]
                    )[k - 1]
                    if supported:
                        angle *= 0.18 if finger == "Pulgar" else 0.45
                    put(
                        n,
                        parent,
                        griprot * R.from_rotvec(Y * sg * angle)
                        if (not bodyweight or code == "1689")
                        and (code not in UNILATERAL or j == doc["active_side"])
                        else griprot,
                    )
                    parent = n
            grips.append(
                head[hand]
                + griprot.apply(grip_offset(sg))
                + root
            )
            axes.append(griprot * R.from_rotvec(Z * (np.pi / 2)))
        if bar:
            # Ajustar los centros de palma al mismo eje, incluso al flexionar las muñecas.
            delta = grips[0] - grips[1]
            fixed["barra"] = (np.mean(grips, axis=0), swing(X, delta))
        elif not bodyweight and not (incline or supported or fly):
            for j, side in enumerate((".L", ".R")):
                if (code in UNILATERAL and j != doc["active_side"]) or (
                    code == "0377" and j == 1
                ):
                    continue
                fixed["pesa" + side] = (grips[j], axes[j])
        if code == "0377":
            knee = head["Pierna.R"] + root
            fixed["banco"] = (knee + np.array([0.0, -0.24, -0.072]), I)
        if seated and not incline:
            fixed["banco"] = (
                np.array(
                    [0.0, head["Pelvis"][1] + 0.10, head["Pelvis"][2] + root[2] - 0.137]
                ),
                I,
            )
        if fly:
            from captura_apertura import CONNECTOR_HEIGHT, pulley_anchor

            fixed["barra"] = (np.zeros(3), I)
            for j, (handle, cable) in enumerate((("pesa.L", "banco"), ("pesa.R", "base banco"))):
                axis = handle_axes[j]
                pull = pulley_anchor(2 * j - 1) - grips[j]
                # Elevar la anilla sobre los nudillos antes de dirigir el
                # cable hacia la polea, para librar la muñeca y los dedos.
                outward = Z + 0.40 * unit(pull)
                outward -= axis * (axis @ outward)
                rotation = basis(axis, outward)
                fixed[handle] = (grips[j], rotation)
                fixed[cable] = (grips[j] + rotation.apply([0, 0, CONNECTOR_HEIGHT]), I)
        if supported:
            pad = head["Pelvis"] + root + [0, -0.17, 0.02]
            fixed.update({"barra": (np.zeros(3), I), "pesa.L": (pad, I), "pesa.R": (np.zeros(3), I)})
        if incline:
            hip = head["Pelvis"] + root
            anchor = np.array([0.0, 0.63, 0.67])
            handle = np.mean(grips, axis=0)
            fixed.update({
                "barra": (np.zeros(3), I),
                "pesa.L": (handle, I),
                "pesa.R": (anchor, I),
            })
            doc["aparato_video"] = {
                "hip": hip, "torso": torso, "anchor": anchor
            }
        if is_machine:
            fixed = machine.mechanism(code, float(params[0]), self)
        if "banco" in fixed and not fly:
            origin = fixed["banco"][0].copy()
            origin[2] = -0.952 + 0.405
            fixed["base banco"] = (origin, I)
        return (
            [q[n] for n in self.names],
            np.array([head[n] + root - q[n].apply(h[n]) for n in self.names]),
            fixed,
        )
