#!/bin/sh
echo "Updating yt-dlp..."
timeout 120 pip install --no-cache-dir --upgrade --pre "yt-dlp[default]" \
    || echo "yt-dlp update failed, starting with the installed version"
echo "yt-dlp $(yt-dlp --version)"

exec python src/bot.py
