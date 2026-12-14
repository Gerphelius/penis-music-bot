# penis-music-bot
Discord bot for playing sound from youtube videos

## Setup

Only Docker is required.

1. Copy `.env.example` to `.env` and set `DISCORD_TOKEN` from https://discord.com/developers/applications/
2. Invite the bot with the `bot` and `applications.commands` scopes and the View Channel, Send Messages, Connect and Speak permissions
3. Start it

   ```sh
   docker compose up -d --build
   ```

## Commands

- `/join` - join or move to your voice channel
- `/leave` - leave the voice channel
- `/play <url>` - play a YouTube video's audio
- `/stop` - stop playback

The bot leaves when no users remain in its voice channel.

## Development

- Logs: `docker compose logs -f`
- After changing `src`: `docker compose restart`
- After changing anything else: `docker compose up -d --build`

yt-dlp is updated every time the container starts.
