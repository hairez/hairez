"""Discord DM connector — a small MCP server exposing a single tool that
sends a direct message to one Discord user via a bot.

Designed to be added to a Claude Routine as a custom (remote MCP) connector,
so a scheduled routine can deliver its output straight to your Discord DMs.

Run modes
---------
  python server.py            Start the MCP server (streamable-http transport).
  python server.py --test "…" Send a one-off DM and exit (handy for verifying
                              the bot token / user id before deploying).

Required environment variables
------------------------------
  DISCORD_BOT_TOKEN   Bot token from the Discord Developer Portal.
  DISCORD_USER_ID     Your Discord user id (the DM recipient).

Optional
--------
  HOST   Bind address for the MCP server (default 0.0.0.0).
  PORT   Bind port for the MCP server   (default 8000).

Note: a bot can only DM a user it shares at least one server (guild) with.
"""

import asyncio
import os
import sys

import httpx
from mcp.server.fastmcp import FastMCP

DISCORD_API = "https://discord.com/api/v10"
# Discord rejects message bodies longer than 2000 characters.
MAX_DISCORD_MESSAGE = 2000


def _require_env(name: str) -> str:
    value = os.environ.get(name)
    if not value:
        raise RuntimeError(f"Missing required environment variable: {name}")
    return value


def _chunk(text: str, size: int = MAX_DISCORD_MESSAGE) -> list[str]:
    """Split text into Discord-sized chunks, preferring newline boundaries."""
    chunks: list[str] = []
    remaining = text
    while len(remaining) > size:
        split_at = remaining.rfind("\n", 0, size)
        if split_at <= 0:
            split_at = size
        chunks.append(remaining[:split_at])
        remaining = remaining[split_at:].lstrip("\n")
    if remaining:
        chunks.append(remaining)
    return chunks


async def _send_dm(message: str) -> int:
    """Open (or reuse) a DM channel with the configured user and post `message`.

    Returns the number of Discord messages sent (a long body is split).
    """
    token = _require_env("DISCORD_BOT_TOKEN")
    user_id = _require_env("DISCORD_USER_ID")
    headers = {"Authorization": f"Bot {token}", "Content-Type": "application/json"}

    async with httpx.AsyncClient(timeout=20) as client:
        opened = await client.post(
            f"{DISCORD_API}/users/@me/channels",
            headers=headers,
            json={"recipient_id": user_id},
        )
        opened.raise_for_status()
        channel_id = opened.json()["id"]

        parts = _chunk(message) or [""]
        for part in parts:
            sent = await client.post(
                f"{DISCORD_API}/channels/{channel_id}/messages",
                headers=headers,
                json={"content": part},
            )
            sent.raise_for_status()
        return len(parts)


mcp = FastMCP(
    "discord-dm",
    host=os.environ.get("HOST", "0.0.0.0"),
    port=int(os.environ.get("PORT", "8000")),
)


@mcp.tool()
async def send_discord_dm(message: str) -> str:
    """Send a direct message to the configured Discord user.

    Args:
        message: The text to deliver. Longer than 2000 characters is split
            into multiple Discord messages automatically.
    """
    count = await _send_dm(message)
    return f"Delivered to Discord DM ({count} message{'s' if count != 1 else ''})."


def main() -> None:
    if len(sys.argv) >= 2 and sys.argv[1] == "--test":
        text = sys.argv[2] if len(sys.argv) >= 3 else "Test DM from discord-dm-connector ✅"
        count = asyncio.run(_send_dm(text))
        print(f"Sent {count} message(s) to user {os.environ.get('DISCORD_USER_ID')}.")
        return
    mcp.run(transport="streamable-http")


if __name__ == "__main__":
    main()
