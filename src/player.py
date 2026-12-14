import asyncio
import logging
import shlex
import time

import discord

import youtube

log = logging.getLogger(__name__)

# Latest playback request per guild, so a slow older /play cannot override a newer command
_requests: dict[int, int] = {}


def _new_request(guild_id: int) -> int:
    _requests[guild_id] = _requests.get(guild_id, 0) + 1
    return _requests[guild_id]


def _source(track: youtube.Track) -> discord.FFmpegOpusAudio:
    headers = "".join(f"{key}: {value}\r\n" for key, value in track.headers.items())
    before = (
        "-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 "
        f"-headers {shlex.quote(headers)}"
    )
    return discord.FFmpegOpusAudio(
        track.stream_url, codec="copy", before_options=before, options="-vn"
    )


def _after(title: str):
    started = time.monotonic()

    def done(error: Exception | None) -> None:
        if error:
            log.error("Playback failed", exc_info=error)
        log.info("Playback of %s ended after %.1fs", title, time.monotonic() - started)

    return done


async def connect(channel: discord.VoiceChannel | discord.StageChannel) -> discord.VoiceClient:
    """Join the channel, or move there if already connected elsewhere in the guild."""
    voice = channel.guild.voice_client

    if voice and not voice.is_connected():
        await voice.disconnect(force=True)
        voice = None

    if voice is None:
        return await channel.connect(timeout=20, self_deaf=True)

    if voice.channel != channel:
        await voice.move_to(channel)

    return voice


async def play(voice: discord.VoiceClient, url: str) -> youtube.Track | None:
    """Replace whatever is playing. Returns None if a newer command took over."""
    request = _new_request(voice.guild.id)
    track = await asyncio.to_thread(youtube.extract, url)

    if request != _requests[voice.guild.id] or not voice.is_connected():
        return None

    voice.stop()
    voice.play(_source(track), after=_after(track.title))
    log.info("Playing %s in %s", track.title, voice.channel)
    return track


def stop(voice: discord.VoiceClient) -> None:
    _new_request(voice.guild.id)
    voice.stop()


async def leave(voice: discord.VoiceClient) -> None:
    stop(voice)
    await voice.disconnect(force=True)
