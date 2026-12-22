# CSTL Hooks/Stats 0.1.1 - AMXX plugin packet (NOT submitted)

Publish-ready packet, prepared Dec 21, 2026. Nothing has been submitted
to AlliedModders, GameBanana or ModDB. Elisha approves exact public text
before anything goes out.

## What it is

Server-side telemetry for Counter-Strike 1.6 / AMX Mod X. It observes a
training server and writes plain JSONL files the player owns: kills,
deaths, assists, headshots, shots, hits, damage, accuracy, ping and
jitter, input press counts, position samples with Dust2 zone names,
objective events (plant, defuse, round start/end), and bot roaming
checks. A second session stream feeds the CSDOGTAG tracker. All stats
cracked open: no account, no cloud, no hidden fields.

Free fan-made training layer. Not made by, endorsed by, or affiliated
with Valve Corporation. Ships no Valve files. Requires the player's own
Counter-Strike 1.6 and AMX Mod X. Code GPL-2.0-or-later, source included
in scripting/. The CSTL name and logo are FrogHouse brand assets, not
GPL; forks must rename.

## Why this plugin first

Safest in the suite: it only observes. No client commands, no binds, no
cvar queries, no damage changes, no teleports, no bot control. Test
commands are owner-gated (see SAFETY-OWNER-GATE.md). Compiled with
amxxpc 1.10.0.5481 and automated-verified Dec 21, 2026: 1326 JSONL
lines, 0 malformed, tracker import clean. Not human tested yet; the
.hookspos zone walk is still owed. Compiled and automated are not
human tested, and this packet says so wherever it matters.

## Known limits, stated plain

- Dust2 zone boxes are approximate; CT spawn positions can read
  "unknown" until a human tunes the table with .hookspos.
- Bomb site letter needs zone and nearest bomb target to agree, else
  site is "?". The by-target reading was suspect in automated runs;
  the zone reading carried the call. Tune before trusting.
- Walk (+speed) press counting is unconfirmed by a human.
- Ping for bots and the listen host is meaningless and reported -1.
- Assist is a training definition (highest non-killer damager, 40+
  damage this life), not a league ruling.
- Damage is actual health lost; armor-absorbed and overkill damage
  are not counted.

## Files

- scripting/cstl_hooks.sma - source, GPL header added Dec 21 for this
  packet (comment-only; recompile from this exact file before submit)
- configs/cstl_hooks.cfg - cvars, bot chatter off
- INSTALL.md, SAFETY-OWNER-GATE.md, ORIGIN-AUDIT.md
- SUBMISSION-DRAFTS.md - AlliedModders / GameBanana / ModDB copy drafts
- MANIFEST.sha256 - packet file hashes

Compiled .amxx is deliberately not in this packet yet: it must be built
from the packet source above on the build PC, then hashed here.
