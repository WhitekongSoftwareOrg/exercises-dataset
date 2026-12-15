"""Mide los dibujos sostenidos de los GIF, omitiendo los fotogramas de fundido."""

import argparse
import hashlib
import json
from pathlib import Path

import mediapipe as mp
import numpy as np
from PIL import Image, ImageOps

from palmas import crear_detector, detectar_palma

HERE = Path(__file__).resolve().parent

ROOT = HERE.parents[1]
OUTPUT = HERE.parent
MIRROR = [0, 4, 5, 6, 1, 2, 3, 8, 7, 10, 9] + [
    j for i in range(11, 33, 2) for j in (i + 1, i)
]


def hand_observations(detector, image, body):
    pixels = np.asarray(image)
    hands = []
    for side in (0, 1):
        result = None
        for turns in (0, 1, 3, 2):
            rotated = np.array(body, copy=True)
            for _ in range(turns):
                x = rotated[:, 3].copy()
                rotated[:, 3] = rotated[:, 4]
                rotated[:, 4] = 1 - x
            result = detectar_palma(
                detector, mp, np.rot90(pixels, turns), rotated, side
            )
            if result:
                for key, axis in result.items():
                    x, y, z = axis
                    for _ in range(turns):
                        x, y = -y, x
                    result[key] = [x, y, z]
                break
        hands.append(result)
    return hands


def measurements(models, hand, image):
    votes = []
    for model in models:
        for padding in (10, 32):
            square = ImageOps.expand(image, border=padding, fill="white").resize(
                (384, 384), Image.Resampling.BICUBIC
            )
            for flip in (False, True):
                pixels = np.asarray(ImageOps.mirror(square) if flip else square)
                res = model.detect(
                    mp.Image(image_format=mp.ImageFormat.SRGB, data=pixels)
                )
                if not res.pose_landmarks:
                    continue
                a = np.array(
                    [
                        [w.x, w.y, w.z, p.x, p.y, min(p.visibility, p.presence)]
                        for w, p in zip(
                            res.pose_world_landmarks[0], res.pose_landmarks[0]
                        )
                    ]
                )
                if flip:
                    a = a[MIRROR]
                    a[:, 0] *= -1
                    a[:, 3] = 1 - a[:, 3]
                a[:, 3:5] = (
                    a[:, 3:5] * (image.width + 2 * padding) - padding
                ) / image.width
                votes.append(a)
    if not votes:
        raise ValueError("No se detectó el cuerpo")
    a = np.array(votes)
    center = np.median(a[:, :, 3:5], axis=0)
    weights = (
        np.maximum(0.01, a[:, :, 5]) ** 2
        / np.maximum(1, np.linalg.norm(a[:, :, 3:5] - center, axis=2) / 0.018) ** 2
    )
    body = (a * weights[:, :, None]).sum(0) / weights.sum(0)[:, None]
    hands = hand_observations(hand, image, body)
    return {"body": body.round(5).tolist(), "hands": hands, "votes": len(votes)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ids", nargs="+")
    parser.add_argument("--salida", type=Path, default=OUTPUT)
    parser.add_argument(
        "--modelos", type=Path, default=HERE.parent / "assets/detectors"
    )
    args = parser.parse_args()
    ids = args.ids or [
        line.split("\t")[0]
        for line in (HERE / "seleccion.tsv").read_text("utf8").splitlines()
        if line
    ]
    rows = {
        r["id"]: r for r in json.loads((ROOT / "data/exercises.json").read_text("utf8"))
    }
    folder = args.salida / "poses"
    folder.mkdir(parents=True, exist_ok=True)
    models = [
        mp.tasks.vision.PoseLandmarker.create_from_options(
            mp.tasks.vision.PoseLandmarkerOptions(
                base_options=mp.tasks.BaseOptions(
                    model_asset_buffer=(
                        args.modelos / f"pose_landmarker_{name}.task"
                    ).read_bytes()
                ),
                min_pose_detection_confidence=0.3,
                min_pose_presence_confidence=0.4,
            )
        )
        for name in ("full", "heavy")
    ]
    with crear_detector(mp, args.modelos / "hand_landmarker.task") as hand:
        for code in ids:
            row = rows[code]
            path = ROOT / row.get("original_gif_url", row["gif_url"])
            target = folder / (code + ".json")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            old = json.loads(target.read_text("utf8")) if target.exists() else {}
            canonical = OUTPUT / "poses" / target.name
            if not old and canonical != target.resolve() and canonical.is_file():
                saved = json.loads(canonical.read_text("utf8"))
                if saved.get("captura"):
                    old = saved
            if old.get("captura"):
                if old["sha256"] != digest:
                    raise ValueError(f"{code}: vuelve a extraer la captura con detectar_video.py")
                if not target.exists():
                    target.write_text(json.dumps(old, separators=(",", ":")), encoding="utf8")
                continue
            if old.get("sha256") == digest and old.get("hand_version") == 2:
                continue
            frames = []
            times = []
            with Image.open(path) as im:
                for i in range(im.n_frames):
                    im.seek(i)
                    frames.append(
                        ImageOps.pad(
                            im.convert("RGB"), (max(im.size),) * 2, color="white"
                        )
                    )
                    times.append(im.info.get("duration", 100))
            anchors = (
                [i for i, t in enumerate(times) if t > min(times) * 1.5]
                if len(set(times)) > 1
                else list(range(len(times)))
            )
            if len(anchors) < 2:
                anchors = list(range(len(times)))
            if (
                old.get("sha256") == digest
                and [p["index"] for p in old["poses"]] == anchors
            ):
                poses = old["poses"]
                for pose in poses:
                    pose["hands"] = hand_observations(
                        hand, frames[pose["index"]], pose["body"]
                    )
            else:
                poses = [
                    dict(index=i, **measurements(models, hand, frames[i]))
                    for i in anchors
                ]
            doc = {
                "id": code,
                "name": row["name"],
                "equipment": row["equipment"],
                "source": row.get("original_gif_url", row["gif_url"]),
                "sha256": digest,
                "ms": times,
                "poses": poses,
                "hand_version": 2,
            }
            tmp = target.with_suffix(".tmp")
            tmp.write_text(json.dumps(doc, separators=(",", ":")), encoding="utf8")
            tmp.replace(target)
            print(code, len(anchors), flush=True)
    for m in models:
        m.close()


if __name__ == "__main__":
    main()
