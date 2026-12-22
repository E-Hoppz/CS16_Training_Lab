# CSTL — player README draft (ships as cstl/README.txt)

CSTL is a free training mod for Counter-Strike 1.6, made by FrogHouse
Records. Drills, prefire practice, spray work, and a tracker-minded way to
practice, built by a player who wanted the lab to exist.

CSTL is a fan-made mod. It is not made by, endorsed by, or affiliated with
Valve. Counter-Strike, Half-Life, and GoldSrc are trademarks or property
of Valve Corporation. Menu artwork inside this mod is homage art; all
rights in the underlying Valve properties remain Valve's. FrogHouse claims
no ownership of Counter-Strike.

## What you need

- Counter-Strike 1.6 on Steam, installed. CSTL does not include any part
  of Counter-Strike. Your own copy supplies the game; CSTL supplies the
  training layer on top of it.
- Windows. (Other platforms only if a later release says so plainly.)

## Install

Run Install-CSTL.ps1 from the release package, or copy the `cstl` folder
next to your `cstrike` folder:

    Steam\steamapps\common\Half-Life\cstl

Your `cstrike` folder is not modified. CSTL lives in its own folder and
reads Counter-Strike content from your install at runtime.

## Play

Use the CSTL desktop shortcut, or launch:

    hl.exe -game cstl

from the Half-Life folder. Start a listen server / local game, pick a map
you own, and open the drill menu in game. [Exact drill commands land here
from the human test card before release. Do not ship placeholder commands.]

## Honest limits

- CSTL is built for solo practice, listen servers, and LAN training.
  [Gate 1 result lands here: whether a CSTL client can join normal
  Counter-Strike servers, stated exactly as tested.]
- CSTL servers do not claim VAC-secured status. Train here, compete on
  regular Counter-Strike.
- CSTL ships no modified client code. Your Counter-Strike client is the
  stock one.

## Uninstall

Run Uninstall-CSTL.ps1, or delete the `cstl` folder and the shortcut.
Nothing else on your machine was changed.

## License and source

CSTL code is free software under the GNU General Public License, with a
linking exception for Valve's engine and SDK interfaces. Brand artwork is
not under the GPL. Full text in LICENSE.txt. Plugin source code ships in
addons\amxmodx\scripting inside this folder.

## Contact

froghouserecords.com/cstl
