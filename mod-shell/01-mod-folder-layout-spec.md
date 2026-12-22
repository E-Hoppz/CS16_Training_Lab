# CSTL Mod Folder Layout Spec

Target install location, on the player's machine:

```
<Steam>\steamapps\common\Half-Life\
    cstrike\        <- player's own CS 1.6. We never write here.
    valve\          <- player's own Half-Life. We never write here.
    cstl\           <- CSTL. Everything we ship lives here and only here.
```

Launch: `hl.exe -game cstl` from the Half-Life folder, or the desktop
shortcut the installer creates. Steam library entry appears only if Valve
ever grants a mod app; until then the shortcut is the front door.

## The tree we ship

```
cstl\
    liblist.gam                  mod descriptor, fallback_dir "cstrike"
    README.txt                   player README (from 02-README-player.md)
    LICENSE.txt                  GPL + linking exception + brand carve-out
    CREDITS.txt                  FrogHouse, AMXX/Metamod, Valve credit line
    cstl.ico                     icon, from cstl-brand colorborder trio
    motd.txt                     optional, only if Elisha accepts MOTD route
    resource\
        GameMenu.res             our menu entries (Train, Drills, Tracker,
                                 Settings, Quit). No OpenURL entry, Route A
                                 is dead. No baked fake website button.
        background\              menu background art (homage, in-mod only)
    gfx\                         only FrogHouse-made sprites/HUD pieces
    sprites\                     only FrogHouse-made sprites
    sound\cstl\                  only FrogHouse-made or licensed sounds,
                                 namespaced under cstl\ so nothing shadows
                                 a stock CS sound path
    models\cstl\                 only FrogHouse-made models, namespaced
    maps\                        only FrogHouse-made maps, each with audit
                                 row proving original geometry/textures or
                                 permitted texture sources. No stock map
                                 copies, no decompiled Valve maps.
    cfg\
        cstl_default.cfg         training defaults, exec'd by plugins/menu
        drills\                  per-drill configs
    addons\
        metamod\
            dlls\                Metamod binary IF redistribution terms in
                                 audit row allow it, with its license
            plugins.ini          points at AMXX
            config.ini           gamedll override if Gate 1 test needs it
        amxmodx\
            dlls\                AMXX binary, same audit condition
            configs\
                plugins-cstl.ini our plugin list, stock AMXX plugins
                                 listed only if we ship them under GPL
                cstl\            our plugin config data (prefire points,
                                 drill definitions)
            plugins\             compiled .amxx of OUR plugins
            scripting\           .sma SOURCE of every shipped .amxx.
                                 GPL: source ships with the binary, always.
            data\lang\           our language files
    docs\
        drills.md                player-facing drill guide
        audit-summary.md         public summary of origin audit
```

## Why namespacing matters

GoldSrc search order is mod folder first, then fallback_dir, then valve.
Any file in `cstl\` at a path that also exists in `cstrike\` shadows the
stock file. Shadowing is how accidental Valve-file redistribution and
accidental gameplay changes happen. Rule: our assets live under `cstl\`
subpaths (`sound\cstl\`, `models\cstl\`) unless the whole point is a menu
override (`resource\GameMenu.res`, `resource\background\`). Every override
needs an audit row saying "override on purpose" and why.

## Banned from the package, no exceptions

- Any Valve binary: `hl.exe`, `mp.dll`, `client.dll`, `hw.dll`, `sw.dll`,
  `filesystem_stdio.dll`, GameUI, `steam_api.dll` from a game install.
- Any Valve content file: stock maps (`de_dust2.bsp` and friends), stock
  models (`v_ak47.mdl` etc.), stock sounds, `cstrike.wad`, `halflife.wad`,
  `pak0.pak`, sprites from cstrike, `titles.txt` / `commandmenu.txt` copied
  from cstrike, resource `.res` files copied from cstrike and edited
  (write ours from scratch; a copied-then-edited Valve file is still a
  Valve file).
- SDK sample content shipped as-is.
- Other people's AMXX plugins compiled without source, or with source but
  no license check. AlliedModders plugins are GPL by forum rule, which
  helps, but the audit row still names author and source thread.
- Anything with the word "official" describing CSTL.
- The Route C modified client/GameUI binaries. Separate spike, never in
  the public package.

`tools/validate_package.py` enforces the filename side of this list.

## liblist.gam template, field by field

Shipped copy: `mod/cstl/liblist.gam`. Fields:

- `game "CSTL"` — window title / mod name. Just CSTL. Do not expand it to
  a Counter-Strike name in the title field; the README can describe it
  nominatively as a training mod for Counter-Strike 1.6.
- `developer "FrogHouse Records"` and
  `developer_url "https://froghouserecords.com/cstl"`.
- `manual "https://froghouserecords.com/cstl"` — where the manual link
  points, if the UI shows it.
- `icon "cstl"` — resolves `cstl.ico` in the mod root.
- `type "multiplayer_only"` — puts the Multiplayer tab first; CSTL is a
  multiplayer/listen-server training mod, no singleplayer campaign.
- `fallback_dir "cstrike"` — the load-bearing line. Engine content lookup
  falls through to the player's CS 1.6 install. This is what makes
  "player supplies CS 1.6" true instead of a slogan.
- `fallback_maps "1"` — show fallback (stock CS) maps in map lists, since
  drills run on the player's own stock maps. Verify at Gate 1; if it
  floods the list or misbehaves, flip to 0 and list drill maps in cfg.
- `gamedll "addons/metamod/dlls/metamod.dll"` — Metamod first, AMXX loads
  through it, Metamod chain-loads the real CS game DLL from fallback.
  Gate 1 must prove this chain on Sam's PC. Fallback plan if Metamod
  cannot find the CS DLL through fallback_dir: set the real gamedll path
  in `addons/metamod/config.ini` (`gamedll ../cstrike/dlls/mp.dll` style
  relative path) — pointing at the player's file is fine, copying it is
  not. Record whichever works in this spec before release.
- `cldll "0"` — we ship no client DLL. Stock CS client behavior only.
  This is also a safety statement: no client code, nothing for VAC to
  argue about on the client side, and no Route C code in the package.
- `secure "0"` — honest default. CSTL listen/LAN servers do not claim VAC
  secure status. Revisit only with proof, never by optimism.
- `svonly "0"`, `nomodels "0"`, `nohimodels "0"`, `mpentity` left unset
  unless a drill needs it, `edicts` left unset unless a drill map proves
  it needs more.

Linux/macOS gamedll lines are present but commented in the template.
CS 1.6 on Linux exists; a Linux CSTL build is a later decision, not a
silent promise in the file.

## Open technical risks, stated plain

1. Gamedir mismatch: a client running `-game cstl` may be refused by a
   normal `cstrike` server, and a stock CS client may be refused by a
   CSTL server. For a solo/listen training mod that is acceptable, but
   the README must say exactly what Gate 1 finds. Do not advertise
   "join any server with CSTL installed" unless proven.
2. Metamod chain through fallback_dir is the standard trick for
   cstrike-based mods but is unproven in our exact setup until Gate 1.
3. AMXX version pinning: ship one tested AMXX + Metamod pair, record
   exact versions and hashes in the audit, never "latest".
4. Menu background resolution set: GoldSrc background art is a tiled set
   of images at fixed sizes. The brand packet candidate is one large
   image; slicing it into the engine's background tiles is a build step
   with its own visual check, not done in this packet.
5. Steam: assume no Steam app until Valve says yes in writing. The
   Classic Offensive outcome is the warning label for the whole route.
