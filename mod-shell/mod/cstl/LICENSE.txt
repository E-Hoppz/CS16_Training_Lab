# CSTL License Draft (ships as cstl/LICENSE.txt)

DRAFT for Elisha review. Not legal advice. Before any public release,
this text should get one pass from a lawyer or at minimum be checked
against the current AMX Mod X, Metamod, and Valve SDK license texts as
shipped in the exact versions we bundle. The structure below is the
decision, the wording is the draft.

---

CSTL — Copyright (C) 2026 FrogHouse Records / Elisha Caez Martinez,
except where individual files state otherwise.

CSTL is a free, fan-made training mod for Counter-Strike 1.6. It is not
made by, endorsed by, or affiliated with Valve Corporation. The word
"official" must never be used to describe CSTL, by us or by anyone
redistributing it.

Counter-Strike, Half-Life, GoldSrc, and Steam are trademarks or property
of Valve Corporation. All Valve game content remains (C) Valve
Corporation. CSTL ships no Valve files. Running CSTL requires the
player's own lawfully obtained copy of Counter-Strike 1.6, which supplies
all Valve content at runtime.

## 1. Code: GNU General Public License

The CSTL program code — AMX Mod X Pawn plugins (.sma source and compiled
.amxx), configuration logic, installer scripts, and tools — is free
software: you can redistribute it and/or modify it under the terms of the
GNU General Public License as published by the Free Software Foundation,
either version 2 of the License, or (at your option) any later version.

Why GPL: AMX Mod X is licensed under the GPL (through Metamod) and
requires plugins written for it to be licensed under the GPL. CSTL
plugins are GPL for that reason and by FrogHouse's own choice. The full
GPL text ships with this mod [include GPL-2.0.txt in the release zip;
do not rely on a link alone].

Source availability: the complete corresponding source for every compiled
plugin in this package ships inside the package, in
addons/amxmodx/scripting. If you received CSTL without source, you
received an incomplete copy; get the full package from
froghouserecords.com/cstl.

Third-party GPL components bundled in this package (AMX Mod X, Metamod,
and any community plugins) remain under their own copyrights and the GPL.
Their license texts and credits ship in CREDITS.txt and docs/. Nothing in
this file relicenses another author's work.

## 2. Linking exception for Valve engine and SDK interfaces

CSTL code is written to run on Valve's GoldSrc engine and to call
interfaces of Counter-Strike 1.6, AMX Mod X, and Metamod, and may be
compiled against header files from Valve's Half-Life SDK.

As an additional permission under GPL section 7 (and the equivalent
permission for GPLv2), FrogHouse Records grants you permission to combine
the GPL-licensed CSTL code with:

- Valve's GoldSrc engine and Counter-Strike 1.6 game libraries, as
  supplied by the player's own installation at runtime;
- header files and interface definitions from Valve's Half-Life SDK,
  used only as needed to compile and run CSTL;
- the Steamworks API headers and libraries, if a future CSTL component
  uses them,

and to convey the resulting combination, provided you comply with the GPL
for the CSTL code itself and with Valve's terms for Valve's parts.

Read this exception carefully, because it is narrower than it looks:

- It is permission over FrogHouse's code only. FrogHouse cannot and does
  not grant any right in Valve's engine, SDK, game content, or
  trademarks. Those remain Valve's, under Valve's licenses and the Steam
  Subscriber Agreement.
- It does not permit redistributing Valve files. The combination happens
  on the player's machine, with the player's copy.
- If Valve's terms and this exception ever conflict, Valve's terms govern
  Valve's parts, and the safe move is to stop distributing until the
  conflict is resolved. Classic Offensive is the standing example of a
  Counter-Strike derivative that lost its Steam place and received a
  cease-and-desist in 2025 despite years of prior contact; this exception
  is written so CSTL never claims a right it does not hold.

## 3. Brand and art carve-out

The following are NOT licensed under the GPL and are not free assets:
the CSTL name and logo in all variants (master blue/red, clean, white
monochrome menu version), the FrogHouse Records name and marks, the
CSDOGTAG name, menu background art, icon art, and capsule/store art.
All rights reserved by FrogHouse Records, except:

- You may redistribute these assets unmodified as part of a complete,
  unmodified CSTL package.
- You may show screenshots and video of CSTL, including its menu art, in
  reviews, streams, and community posts, with credit to FrogHouse Records
  and without implying Valve endorsement.

Homage note: menu artwork inside the mod pays homage to Counter-Strike's
visual language. It is included as fan homage with Valve copyright
credit, inside the mod only. It is not used on store capsules or
merchandise. If Valve ever objects to any homage element, FrogHouse will
remove or replace it. Store and capsule art for CSTL, wherever CSTL is
listed, is original FrogHouse art.

Forks: if you fork CSTL code under the GPL, you must rename your fork and
replace the brand assets above with your own. The code is free; the name
is ours. This is the standard trademark carve-out and it is what keeps
"someone else's build" from being mistaken for FrogHouse's.

## 4. Maps, sounds, and other content

Each non-code asset in this package is listed in the origin audit summary
(docs/audit-summary.md) with its author and license. Assets marked
FrogHouse-original are (C) FrogHouse Records and may be redistributed
only as part of CSTL unless the audit entry says otherwise. Assets from
other authors remain under their stated licenses.

## 5. No warranty, no charge

CSTL is provided "as is", without warranty of any kind, under GPL
sections 15 and 16. CSTL is free. Nobody may charge for CSTL itself.
Donations to FrogHouse Records support the work; they do not buy the mod,
and the mod is complete without them.

---

## Decisions baked into this draft, for Elisha to confirm or change

1. GPL-2.0-or-later, matching the AMXX/Metamod lineage, instead of
   GPLv3-only. If any bundled component turns out to be GPLv3-only, this
   becomes GPLv3 for the combination and the draft gets updated before
   release, not after.
2. The linking exception is deliberately narrow and says out loud that it
   grants nothing in Valve's property. A broader exception would be
   claiming rights we do not own.
3. Brand carve-out with a fork-must-rename rule. This protects the name
   while keeping code genuinely free.
4. Homage art: in-mod only, credited, removable on Valve objection.
   Capsule/store art original. This matches the standing direction.
5. Free forever, donations allowed, no paid tier of the mod itself.
