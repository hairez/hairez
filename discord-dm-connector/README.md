# Discord DM connector

A tiny [MCP](https://modelcontextprotocol.io) server that exposes one tool,
`send_discord_dm`, which sends a direct message to a single Discord user via a
bot. Add it to a Claude **Routine** as a custom connector so a scheduled
routine (e.g. your weekly calendar summary) delivers straight to your DMs.

## Why this exists

Discord is not a built-in Claude connector, and a Claude Routine runs on
scheduled infrastructure that can only reach out through persistently-hosted
connectors. So the routine needs an always-on endpoint to call — this is it.

## 1. Create the bot

1. https://discord.com/developers/applications → **New Application**.
2. **Bot** → copy the **token** (this is `DISCORD_BOT_TOKEN`).
3. **OAuth2 → URL Generator**: scope `bot`, then open the URL to add the bot to
   a server you're in. (A bot can only DM users it shares a server with.)
4. In Discord, enable **Settings → Advanced → Developer Mode**, then
   right-click your own name → **Copy User ID** (this is `DISCORD_USER_ID`).

## 2. Verify it works (one-off test)

```bash
pip install -r requirements.txt
export DISCORD_BOT_TOKEN=...    # from step 2
export DISCORD_USER_ID=...      # from step 4
python server.py --test "Hello from my routine bot ✅"
```

You should get a DM. (This must run somewhere that can reach `discord.com` —
note that some sandboxed environments block outbound traffic by default.)

## 3. Deploy (always-on)

The routine needs a public URL, so host it on any small platform — Fly.io,
Railway, Render, a VPS, etc. With the included Dockerfile:

```bash
docker build -t discord-dm-connector .
docker run -e DISCORD_BOT_TOKEN=... -e DISCORD_USER_ID=... -p 8000:8000 discord-dm-connector
```

The MCP endpoint is served at `/mcp` on the configured port, so your connector
URL is `https://<your-host>/mcp`.

## 4. Add it to the routine

In the routine editor, add a custom connector pointing at `https://<your-host>/mcp`,
alongside Google Calendar. Then end the routine instructions with something like:

> …then send the summary to me using the `send_discord_dm` tool.

## Security notes

- Keep `DISCORD_BOT_TOKEN` in your host's secret store, never in git.
- The connector URL is effectively a capability — anyone who can reach it can
  trigger a DM to you. Host it behind your platform's access controls, and
  consider putting an authenticating proxy in front if it's internet-facing.
