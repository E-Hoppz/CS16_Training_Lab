# CSTL Standalone Mod Shell + Packaging Prep (Dec 21, 2026)

Offline prep only. Nothing uploaded, nothing sent, no money spent.
This packet turns CSTL from "AMXX plugins living inside cstrike" into a
shippable shape: a free standalone GoldSrc mod folder named `cstl` that sits
beside `cstrike`, requires the player to own and install Counter-Strike 1.6,
and ships only FrogHouse-made or properly permitted files. The player
supplies CS 1.6. We never ship Valve files.

## The one-sentence architecture

`Half-Life/cstl/` is the mod. Its `liblist.gam` sets `fallback_dir "cstrike"`,
so the engine finds CS 1.6 content (maps, models, sounds, the CS game DLL
chain) in the player's own `cstrike` folder. CSTL's own folder carries only
our menu art, configs, AMXX Pawn plugins and their source, docs, and license.
Metamod + AMX Mod X live inside `cstl/addons/`, not inside `cstrike`, so a
player's stock CS install is never modified.

## Files in this packet

- `01-mod-folder-layout-spec.md` — the exact folder tree, what goes where,
  what is banned from the package, and the open technical risks.
- `mod/cstl/liblist.gam` — ready template (also explained in the spec).
- `mod/cstl/` — the skeleton mod folder itself, with placeholder READMEs in
  every directory so the shape survives zipping.
- `02-README-player.md` — player-facing README draft for inside the mod.
- `03-LICENSE-draft.md` — GPL draft with Valve SDK / engine linking
  exception, brand carve-out, not-official notice, Valve copyright credit.
  Copy also placed at `mod/cstl/LICENSE.txt`.
- `04-origin-license-audit-checklist.md` + `audit-template.csv` — every
  shipped file gets a row: who made it, from what, under what permission.
  No row, no ship.
- `installer/Install-CSTL.ps1`, `installer/Uninstall-CSTL.ps1` — Windows
  installer drafts: finds Steam, verifies the player owns CS 1.6, backs up
  any existing `cstl` folder with a date stamp, copies only our files,
  verifies hashes, makes a desktop shortcut. Never touches `cstrike`.
- `05-steam-support-ticket-draft.md` — draft text asking Valve for mod
  permission BEFORE paying any Steam Direct fee. NOT sent. Elisha approves
  exact text before anything goes out.
- `06-moddb-gamebanana-checklist.md` — release checklist for the non-Steam
  route, which is the realistic first ship.
- `tools/validate_package.py` — offline validator: parses liblist.gam,
  scans for banned Valve filenames, checks every shipped file has an audit
  row, checks the word "official" never appears in shipped text, and can
  emit `MANIFEST.sha256` for the installer to verify against.

## Hard rules carried into every file here

1. Never use the word "Official" for CSTL anywhere. Not in the mod name,
   not on a capsule, not in a store description.
2. Homage art stays inside the mod only, with Valve copyright credit in the
   README and license. The Steam capsule / store art, if Steam ever
   happens, is original FrogHouse art: no copied operative silhouette, no
   Valve logo, no Counter-Strike title treatment.
3. Ship only FrogHouse-made or permitted files. If a file came out of a
   Valve install, a Valve SDK sample, or someone else's mod, it does not
   ship until the audit row proves permission.
4. The player supplies CS 1.6. The installer checks for it and stops with a
   plain message if it is missing. We do not bundle a fallback copy of
   anything Valve made.
5. Code is GPL (AMX Mod X requires its plugins to be GPL). Brand assets
   are carved out of the GPL. The linking exception covers combining our
   GPL code with Valve's engine/SDK interfaces; it cannot and does not
   grant rights in Valve code, because that is not ours to grant.

## Gates, in order. Nothing public until each gate passes.

- GATE 1, technical proof on Sam's PC: copy `mod/cstl` beside `cstrike`,
  launch `hl.exe -game cstl`, confirm the menu loads, a local listen server
  starts on a stock map through fallback, AMXX plugins load from
  `cstl/addons`, and record honestly whether a `cstl` client can or cannot
  join a normal `cstrike` server (gamedir mismatch may block it; that is
  acceptable for a training mod but must be stated plainly to players).
  Also confirm VAC posture: custom gamedll chain means treat CSTL servers
  as insecure / LAN / listen only until proven otherwise. Never promise
  VAC-secured play.
- GATE 2, audit complete: every file in the release zip has a filled audit
  row and `tools/validate_package.py` passes clean.
- GATE 3, Elisha approval of exact public text: README, license, ModDB /
  GameBanana page copy, screenshots, and the Steam ticket text if used.
- GATE 4, Valve permission before Steam money: the Classic Offensive
  lesson (Greenlit 2017, app retired Jan 2025, cease-and-desist May 2025
  as derivative content) is that years of work and even prior contact do
  not protect a Counter-Strike derivative on Steam. Do not pay the Steam
  Direct fee, do not build a store page, until Valve answers in writing
  that a free GoldSrc mod requiring CS 1.6 is acceptable. ModDB /
  GameBanana first is the safe order.
- GATE 5, human install test: a clean machine or clean Steam library,
  installer run start to finish, uninstall run, `cstrike` folder hashes
  unchanged before and after.

## What this packet deliberately does not do

- No modified `client.dll` or GameUI (Route C website-button code). That
  stays a separate insecure-only spike. The menu website text remains art
  plus, at most, the MOTD route if Elisha accepts it. Route A OpenURL is
  dead, tested Dec 20, do not ship it.
- No new art. Brand assets come from `../cstl-brand/` per the brand packet:
  white monochrome flat CSTL menu logo final, CS blue / TL red master and
  clean variants, colorborder icon trio. Capsule art is a later original
  commission from those assets only.
- No server hosting, no tracker backend, no CSDOGTAG service in this shell.
  This is packaging only.

## Dec 21, 2026 pointer
One-install bundle manifest, install/uninstall plain steps, validator,
and the first AMXX publish-ready packet (cstl_hooks, telemetry only, not
submitted) live in ../cstl-oneinstall-amxx-packets-dec21/. This shell
remains Gate 1 pending: no launch beside cstrike has been human tested
from this packet yet.
