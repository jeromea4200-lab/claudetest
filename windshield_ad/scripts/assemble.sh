#!/bin/bash
# compose all frames then encode 1080x1920 30fps H.264 + AAC, loudness -14 LUFS
set -e
R=$(cd "$(dirname "$0")/.." && pwd)
FR=${1:-/tmp/claude-0/s/158087004248/scratchpad/frames}
CO=${2:-/tmp/claude-0/s/158087004248/scratchpad/comp}
OUT=${3:-$R/windshield_cover_ad.mp4}
mkdir -p "$CO"
for r in "0 199" "200 399" "400 599" "600 792"; do set -- $r; nice -n 5 python3 -I "$R/scripts/compose.py" "$FR" "$CO" $1 $2 & done; wait
ffmpeg -v error -y -framerate 30 -start_number 0 -i "$CO/c%04d.png" -i "$R/audio/final_mix.wav" \
  -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -profile:v high -r 30 -movflags +faststart \
  -af "loudnorm=I=-14:TP=-1.5:LRA=9" -c:a aac -b:a 192k -ar 48000 -shortest "$OUT"
echo "ASSEMBLED $OUT"
