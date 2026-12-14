import logging
import os

import discord
from discord import app_commands

import player

log = logging.getLogger("bot")


class MusicBot(discord.Client):
    def __init__(self) -> None:
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)
        # Where to announce an automatic leave, per guild
        self.text_channels: dict[int, discord.abc.Messageable] = {}

    async def setup_hook(self) -> None:
        test_server = os.getenv("TEST_SERVER_ID", "").strip()

        if not test_server:
            await self.tree.sync()
            return

        # Register to one server (applies at once) and remove global copies to avoid duplicates
        guild = discord.Object(id=int(test_server))
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        self.tree.clear_commands(guild=None)
        await self.tree.sync()

    async def on_ready(self) -> None:
        log.info("Logged in as %s", self.user)

    async def on_voice_state_update(
        self,
        member: discord.Member,
        before: discord.VoiceState,
        after: discord.VoiceState,
    ) -> None:
        voice = member.guild.voice_client

        if not voice or not voice.is_connected():
            return

        if any(not m.bot for m in voice.channel.members):
            return

        log.info("No users left in the voice channel, leaving")
        await player.leave(voice)

        text_channel = self.text_channels.pop(member.guild.id, None)
        if text_channel:
            try:
                await text_channel.send("No users left in the voice channel, leaving...")
            except discord.HTTPException:
                log.warning("Could not send the leave message", exc_info=True)


client = MusicBot()


async def join_user(interaction: discord.Interaction, move: bool) -> discord.VoiceClient | None:
    """Connect to the caller's channel. Replies and returns None if that is not possible."""
    state = interaction.user.voice

    if not state or not state.channel:
        await interaction.followup.send("You need to be in a voice channel first!")
        return None

    channel = state.channel
    voice = interaction.guild.voice_client

    if not move and voice and voice.is_connected() and voice.channel != channel:
        await interaction.followup.send("I'm in another voice channel. Use /join to move me.")
        return None

    permissions = channel.permissions_for(interaction.guild.me)
    if not (permissions.connect and permissions.speak):
        await interaction.followup.send("I need the Connect and Speak permissions there.")
        return None

    try:
        voice = await player.connect(channel)
    except Exception:
        log.exception("Failed to join the voice channel")
        await interaction.followup.send("Failed to join the voice channel.")
        return None

    client.text_channels[interaction.guild.id] = interaction.channel
    return voice


@client.tree.command(description="Join your voice channel")
@app_commands.guild_only()
async def join(interaction: discord.Interaction) -> None:
    await interaction.response.defer()
    voice = await join_user(interaction, move=True)

    if voice:
        await interaction.followup.send(f"Joined {voice.channel.name}.")


@client.tree.command(description="Leave the voice channel")
@app_commands.guild_only()
async def leave(interaction: discord.Interaction) -> None:
    voice = interaction.guild.voice_client

    if not voice:
        await interaction.response.send_message("I'm not in a voice channel.")
        return

    await interaction.response.defer()
    await player.leave(voice)
    await interaction.followup.send("Left.")


@client.tree.command(description="Play audio from a YouTube URL")
@app_commands.describe(url="YouTube video URL")
@app_commands.guild_only()
async def play(interaction: discord.Interaction, url: str) -> None:
    await interaction.response.defer()
    voice = await join_user(interaction, move=False)

    if not voice:
        return

    try:
        track = await player.play(voice, url)
    except Exception:
        log.exception("Failed to play %s", url)
        await interaction.followup.send("Could not play that URL.")
        return

    if track:
        await interaction.followup.send(f"Playing: {track.title}")
    else:
        await interaction.followup.send("Cancelled by a newer command.")


@client.tree.command(description="Stop the current audio")
@app_commands.guild_only()
async def stop(interaction: discord.Interaction) -> None:
    voice = interaction.guild.voice_client

    if not voice:
        await interaction.response.send_message("I'm not in a voice channel.")
        return

    player.stop(voice)
    await interaction.response.send_message("Stopped.")


if __name__ == "__main__":
    client.run(os.environ["DISCORD_TOKEN"], root_logger=True)
