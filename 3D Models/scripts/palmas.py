"""Medición del plano de la palma en los dibujos que muestran los nudillos."""

import numpy as np
from PIL import Image


def crear_detector(mp, model):
    options = mp.tasks.vision.HandLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(model_asset_buffer=model.read_bytes()),
        num_hands=2,
        min_hand_detection_confidence=0.18,
        min_hand_presence_confidence=0.35,
    )
    return mp.tasks.vision.HandLandmarker.create_from_options(options)


def manos_en_dibujos(mp, model, frames, xy, times):
    """Observa las dos exposiciones usadas por el generador de vídeos."""
    axes = np.full((len(frames), 2, 3), np.nan)
    if not model.is_file():
        return axes
    with crear_detector(mp, model) as detector:
        for i in sorted(np.argsort(times)[-2:]):
            image = Image.fromarray(frames[i])
            size = max(image.size)
            square = Image.new("RGB", (size, size), "white")
            origin = ((size - image.width) // 2, (size - image.height) // 2)
            square.paste(image, origin)
            body = np.zeros((33, 6))
            body[:, 3:5] = (xy[i, :, :2] + origin) / size
            body[:, 5] = xy[i, :, 2]
            for side in (0, 1):
                hand = detectar_palma(detector, mp, np.asarray(square), body, side)
                if hand:
                    axes[i, side] = hand["nudillos"]
    return axes


def unit(vector):
    return vector / max(np.linalg.norm(vector), 1e-9)


def detectar_palma(detector, mp, frame, pose, side):
    if pose is None:
        return None
    points = np.asarray(pose)
    wrist, other = points[[15 + side, 16 - side], 3:5] * frame.shape[0]
    finger = points[19 + side, 3:5] * frame.shape[0]
    if points[15 + side, 5] < 0.35:
        return None
    center = wrist * 0.45 + finger * 0.55
    length = np.linalg.norm(finger - wrist)
    image = Image.fromarray(frame)
    detections = []
    for factor in (1.0, 1.45):
        width = round(
            np.clip(length * 4, frame.shape[0] * 0.16, frame.shape[0] * 0.34) * factor
        )
        x, y = np.rint(center - width / 2).astype(int)
        crop = image.crop((x, y, x + width, y + width)).resize(
            (224, 224), Image.Resampling.BICUBIC
        )
        for mirror in (False, True):
            pixels = np.asarray(crop)
            result = detector.detect(
                mp.Image(
                    image_format=mp.ImageFormat.SRGB,
                    data=np.ascontiguousarray(pixels[:, ::-1] if mirror else pixels),
                )
            )
            for local, world, labels in zip(
                result.hand_landmarks, result.hand_world_landmarks, result.handedness
            ):
                if labels[0].score < 0.72:
                    continue
                xyz = np.array([[p.x, p.y, p.z] for p in world])
                screen = np.array([[p.x, p.y] for p in local])
                if mirror:
                    xyz[:, 0] *= -1
                    screen[:, 0] = 1 - screen[:, 0]
                screen = screen * width + [x, y]
                err = np.linalg.norm(screen[0] - wrist)
                if err > width * 0.16 or err + width * 0.05 > np.linalg.norm(
                    screen[0] - other
                ):
                    continue
                across = unit(xyz[17] - xyz[5])
                forward = unit((xyz[5] + xyz[17]) * 0.5 - xyz[0])
                normal = unit(np.cross(across, forward))
                if abs(across @ forward) > 0.65:
                    continue
                # La base del índice y la del meñique deben poder distinguirse en pantalla.
                if np.linalg.norm(screen[17] - screen[5]) < frame.shape[0] * 0.013:
                    continue
                label = (labels[0].category_name == "Left") != mirror
                detections.append((mirror, label, across, forward, normal))
    for mirror, label, across, forward, normal in detections:
        agreeing = [
            row
            for row in detections
            if row[1] == label
            and row[2] @ across > 0.90
            and row[3] @ forward > 0.90
            and row[4] @ normal > 0.90
        ]
        if len({row[0] for row in agreeing}) == 2:
            return {
                "nudillos": unit(np.mean([r[2] for r in agreeing], axis=0))
                .round(5)
                .tolist(),
                "dedos": unit(np.mean([r[3] for r in agreeing], axis=0))
                .round(5)
                .tolist(),
            }
    return None


def medir_palmas(frames, poses, times, detector, mp):
    # Los GIF con dos dibujos y fundidos sólo contienen dos observaciones independientes.
    pixels = np.asarray(frames)[:, ::4, ::4].astype("float32")
    if len(frames) > 2:
        i, j = sorted(np.argsort(times)[-2:])
        delta = pixels[j] - pixels[i]
        energy = np.sum(delta**2)
        if energy > 0:
            t = np.clip(
                np.sum((pixels - pixels[i]) * delta, axis=(1, 2, 3)) / energy, 0, 1
            )
            error = np.linalg.norm(
                (pixels - pixels[i] - t[:, None, None, None] * delta).reshape(
                    len(frames), -1
                ),
                axis=1,
            )
            if max(error) < 0.23 * np.sqrt(energy):
                anchors = [
                    (
                        k,
                        [
                            detectar_palma(detector, mp, frames[k], poses[k], s)
                            for s in (0, 1)
                        ],
                    )
                    for k in (i, j)
                ]
                rows = []
                for fraction in t:
                    hands = []
                    for side in (0, 1):
                        first, last = (a[1][side] for a in anchors)
                        if fraction < 0.02:
                            hand = first
                        elif fraction > 0.98:
                            hand = last
                        elif (
                            first
                            and last
                            and all(
                                np.dot(first[key], last[key]) > -0.35 for key in first
                            )
                        ):
                            hand = {
                                key: unit(
                                    (1 - fraction) * np.array(first[key])
                                    + fraction * np.array(last[key])
                                ).tolist()
                                for key in first
                            }
                        else:
                            hand = None
                        hands.append(hand)
                    rows.append(hands)
                return rows
    return [
        [detectar_palma(detector, mp, frame, p, side) for side in (0, 1)]
        for frame, p in zip(frames, poses)
    ]
