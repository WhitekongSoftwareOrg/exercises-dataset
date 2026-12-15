"""Extrae poses de una toma de vídeo y prepara una referencia GIF con el mismo recorte."""

import argparse
import hashlib
import json
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from PIL import Image

from detectar_lote import HERE, ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("video", type=Path)
    parser.add_argument("--id", required=True)
    parser.add_argument("--nombre", required=True)
    parser.add_argument("--fuente-url")
    parser.add_argument("--credito")
    parser.add_argument("--equipo", required=True)
    parser.add_argument("--inicio", type=float, default=0)
    parser.add_argument("--pre-roll", type=float, default=0, help="Segundos de seguimiento antes del corte")
    parser.add_argument("--fin", type=float, required=True)
    parser.add_argument("--recorte", type=int, nargs=4, metavar=("X", "Y", "ANCHO", "ALTO"))
    parser.add_argument("--lado-visible", choices=["izquierdo", "derecho"])
    parser.add_argument("--fps", type=int, default=12)
    parser.add_argument("--perfil", choices=["inclinado", "hip-thrust-vertical", "apertura-inversa"], default=None)
    parser.add_argument("--referencia", type=Path, required=True)
    parser.add_argument("--salida", type=Path, required=True)
    args = parser.parse_args()
    if not (0 <= args.inicio < args.fin and args.pre_roll >= 0 and 1 <= args.fps <= 30):
        parser.error("Se requiere un intervalo positivo y entre 1 y 30 fps.")
    if bool(args.fuente_url) != bool(args.credito):
        parser.error("--fuente-url y --credito se especifican juntos.")
    source = args.referencia.resolve().relative_to(ROOT).as_posix()
    cap = cv2.VideoCapture(str(args.video), cv2.CAP_FFMPEG, [cv2.CAP_PROP_N_THREADS, 2])
    if not cap.isOpened():
        raise ValueError(f"No se pudo abrir {args.video}")
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    x, y, w, h = args.recorte or (0, 0, width, height)
    if min(x, y) < 0 or min(w, h) < 2 or x + w > width or y + h > height:
        parser.error(f"El recorte debe quedar dentro del vídeo ({width}×{height}).")

    vision = mp.tasks.vision
    options = vision.PoseLandmarkerOptions(
        base_options=mp.tasks.BaseOptions(
            model_asset_path=str(HERE.parent / "assets/detectors/pose_landmarker_full.task")
        ),
        running_mode=vision.RunningMode.VIDEO,
        min_pose_detection_confidence=0.4,
        min_tracking_confidence=0.5,
    )
    poses, frames, durations = [], [], []
    side = max(w, h)
    video_fps = cap.get(cv2.CAP_PROP_FPS)
    if video_fps <= 0 or args.fps > video_fps:
        parser.error("La frecuencia de salida debe ser inferior o igual a la del vídeo.")
    warmup = min(int(args.inicio * args.fps), round(args.pre_roll * args.fps))
    frame_index = round((args.inicio - warmup / args.fps) * video_fps)
    cap.set(cv2.CAP_PROP_POS_FRAMES, frame_index)
    with vision.PoseLandmarker.create_from_options(options) as landmarker:
        for i in range(-warmup, int(np.ceil((args.fin - args.inicio) * args.fps))):
            timestamp = args.inicio + i / args.fps
            desired = round(timestamp * video_fps)
            while frame_index < desired and cap.grab():
                frame_index += 1
            ok, frame = cap.read()
            if not ok:
                raise ValueError(f"No se pudo leer el fotograma en {timestamp:.3f} s")
            frame_index += 1
            rgb = cv2.cvtColor(frame[y:y+h, x:x+w], cv2.COLOR_BGR2RGB)
            rgb = cv2.resize(rgb, (round(512 * w / side), round(512 * h / side)),
                             interpolation=cv2.INTER_AREA)
            result = landmarker.detect_for_video(
                mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), round(timestamp * 1000)
            )
            if i < 0:
                continue
            frames.append(Image.fromarray(rgb).resize(
                (round(320 * w / side), round(320 * h / side)), Image.Resampling.LANCZOS
            ))
            durations.append(10 * (round((i + 1) * 100 / args.fps) - round(i * 100 / args.fps)))
            if not result.pose_landmarks:
                continue
            body = [
                [world.x, world.y, world.z,
                 (point.x * w + (side - w) / 2) / side,
                 (point.y * h + (side - h) / 2) / side,
                 min(point.visibility, point.presence)]
                for world, point in zip(result.pose_world_landmarks[0], result.pose_landmarks[0])
            ]
            poses.append({"index": i, "body": np.round(body, 5).tolist(), "hands": [None, None]})
    cap.release()
    if len(poses) < max(2, len(frames) * 0.85):
        raise ValueError(f"Detección insuficiente: {len(poses)} de {len(frames)} fotogramas")

    args.referencia.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(args.referencia, save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, disposal=2)
    doc = {
        "id": args.id, "name": args.nombre, "equipment": args.equipo,
        "source": source, "sha256": hashlib.sha256(args.referencia.read_bytes()).hexdigest(),
        "ms": durations, "poses": poses, "perfil_video": args.perfil,
        "lado_visible": args.lado_visible,
        "captura": {"inicio": args.inicio, "fin": args.fin, "fps": args.fps,
                    "pre_roll": args.pre_roll, "recorte": [x, y, w, h], "ancho": width, "alto": height},
    }
    if args.fuente_url:
        doc.update(fuente_url=args.fuente_url, credito=args.credito)
    args.salida.parent.mkdir(parents=True, exist_ok=True)
    args.salida.write_text(json.dumps(doc, separators=(",", ":"), ensure_ascii=False), encoding="utf8")
    print(f"{args.id}: {len(poses)}/{len(frames)} poses")


if __name__ == "__main__":
    main()
