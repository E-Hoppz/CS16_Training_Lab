# Safety and owner gate - CSTL Hooks/Stats

Batch 1 safety rules, applied to this plugin:

- Observes only. Grep proof on packet source Dec 21, 2026: zero
  client_cmd, engclient_cmd or query_client_cvar. The only client
  output is chat replies to the owner who asked. One server_cmd:
  bot_chatter off at start (bot chatter stays off, per design).
- Commands: say .hooks, .hooksflush, .hookspos; console
  cstl_hooks_status, cstl_hooks_flush (ADMIN_RCON).
- Gate order: bots denied first, then cstl_owner_steamid if set, else
  ADMIN_KICK or loopback host. Server console always allowed.
  Default deny for everyone else. Set cstl_owner_steamid before any
  non-solo use; empty is a solo-listen convenience, not a public setting.
- No sockets, no downloads, no file writes outside the AMXX logs dir.
- Bot chatter off: yb_chat 0 if YaPB is present, bot_chatter off in cfg.
- VAC posture: server-side AMXX plugin on the player's own server.
  CSTL makes no VAC-secured claim for custom-gamedir servers; treat
  CSTL servers as listen/LAN/training until proven otherwise.
