#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
out="$(cd .. && pwd)"
if [[ ! -x .venv/bin/python ]]; then
  python3 -m venv .venv
  .venv/bin/python -m pip install numpy pillow
fi
mkdir -p frames
blender -b "$out/Orange Titan en el gimnasio.blend" --python-exit-code 1 -P renderanim.py
.venv/bin/python edit.py 2>edit.log | ffmpeg -hide_banner -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1080x1920 -framerate 24 -i - -i "$out/narracion.wav" -i "$out/Subtitulos.srt" -f ffmetadata -i chapters.txt -map_chapters 3 -map 0:v -map 1:a -map 2:s -c:v libx264 -preset fast -crf 17 -threads 6 -pix_fmt yuv420p -vf 'scale=out_color_matrix=bt709:out_range=tv' -colorspace bt709 -color_primaries bt709 -color_trc bt709 -c:a aac -b:a 160k -c:s mov_text -metadata:s:a:0 language=spa -metadata:s:s:0 language=spa -metadata:s:s:0 title='Español' -disposition:s:0 0 -metadata title='Jalón al pecho · Orange Titan' -movflags +faststart "$out/Jalon al pecho - revision.mp4"
