#!/bin/sh
# One-command setup + launch (macOS/Linux). Re-running also updates yt-dlp, which site changes often break.
# Use your phone on the same Wi-Fi:  HOST=0.0.0.0 ./start.sh   then open http://<this-computer's-IP>:8000
cd "$(dirname "$0")"
if command -v brew >/dev/null; then
  command -v ffmpeg >/dev/null || brew install ffmpeg
  command -v deno >/dev/null || brew install deno   # yt-dlp needs a JS runtime for YouTube
fi
command -v ffmpeg >/dev/null || { echo "Please install ffmpeg first (https://ffmpeg.org/download.html)"; exit 1; }
[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q -U -r requirements.txt
(sleep 1.5 && (open http://localhost:${PORT:-8000} 2>/dev/null || xdg-open http://localhost:${PORT:-8000} 2>/dev/null)) &
exec .venv/bin/python app.py
