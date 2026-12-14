import logging
import time
from dataclasses import dataclass

import yt_dlp

log = logging.getLogger(__name__)

OPTIONS = {
    # 251 is Opus in WebM; the fallback must also be Opus because audio is not re-encoded
    "format": "251/bestaudio[acodec=opus]",
    "noplaylist": True,
    "quiet": True,
    "no_warnings": False,
    # YouTube only, so users cannot make the bot request arbitrary addresses
    "allowed_extractors": ["youtube.*"],
}


@dataclass
class Track:
    title: str
    stream_url: str
    headers: dict[str, str]


def extract(url: str) -> Track:
    """Resolve a video URL to its audio stream without downloading it. Blocking."""
    with yt_dlp.YoutubeDL(OPTIONS) as ydl:
        info = ydl.extract_info(url, download=False)

    if info.get("acodec") != "opus" or not info.get("url"):
        raise ValueError("No Opus audio stream for this URL")

    # YouTube returns 403 until this time. yt-dlp waits only when it downloads itself.
    wait = (info.get("available_at") or 0) - time.time()
    if wait > 0:
        log.info("Waiting %.1fs until the stream is available", wait)
        time.sleep(wait)

    return Track(info.get("title", "Unknown"), info["url"], info.get("http_headers", {}))
