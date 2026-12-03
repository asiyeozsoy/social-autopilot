#!/usr/bin/env bash
# pad a 3:4 (or any) clip to 1080x1920 over a blurred copy of itself; silent
in="$1"; out="$2"
ffmpeg -nostdin -loglevel error -y -i "$in" -filter_complex \
 "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.06[bg];[0:v]scale=1080:-2[fg];[bg][fg]overlay=0:(H-h)/2" \
 -an -c:v libx264 -preset veryfast -crf 18 -pix_fmt yuv420p "$out"
