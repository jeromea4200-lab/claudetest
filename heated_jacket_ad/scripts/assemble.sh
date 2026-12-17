#!/bin/bash
# Encode frames + mix: 1080x1920 30 fps H.264 (crf 17, yuv420p, faststart) + AAC 48 kHz 192k, two-pass loudnorm to -14 LUFS / -1.5 dBTP.
# usage: scripts/assemble.sh <frames_dir>
set -e
R=$(cd "$(dirname "$0")/.." && pwd); FR=$1; OUT=$R/heated_jacket_tip.mp4
norm() {  # $1 in.wav $2 out.wav
  J=$(ffmpeg -hide_banner -i "$1" -af loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json -f null - 2>&1 | sed -n '/^{/,/^}/p')
  g() { echo "$J" | python3 -c "import sys,json;print(json.load(sys.stdin)['$1'])"; }
  ffmpeg -v error -y -i "$1" -af "loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=$(g input_i):measured_TP=$(g input_tp):measured_LRA=$(g input_lra):measured_thresh=$(g input_thresh):offset=$(g target_offset):linear=true,aresample=48000" -ar 48000 "$2"
}
norm "$R/audio/final_mix.wav" "$R/audio/final_mix_norm.wav"
norm "$R/audio/voice_music_only.wav" "$R/audio/voice_music_only_norm.wav" && mv "$R/audio/voice_music_only_norm.wav" "$R/audio/voice_music_only.wav"
ffmpeg -v error -y -framerate 30 -start_number 0 -i "$FR/f%04d.png" -i "$R/audio/final_mix_norm.wav" \
  -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -profile:v high -r 30 -movflags +faststart \
  -c:a aac -b:a 192k -ar 48000 -shortest "$OUT"
rm -f "$R/audio/final_mix_norm.wav"
echo "ASSEMBLED $OUT"
