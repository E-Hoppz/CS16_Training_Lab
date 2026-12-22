# CSTL Origin / License Audit Checklist

Rule: no audit row, no ship. Every file in the release zip gets one row in
`audit.csv` (template: `audit-template.csv`). The validator fails the
package if a shipped file has no row, if a row says BLOCKED, or if a row's
permission field is empty. A public summary (`docs/audit-summary.md` in
the mod) is generated from the finished audit, so players and Valve can
see exactly what we ship and why we may.

## Columns

- path: path inside the package, e.g. `cstl/addons/amxmodx/plugins/cstl_drills.amxx`
- category: code / config / art-original / art-homage / map / sound /
  model / sprite / third-party-binary / doc
- author: who actually made it. A name, not "the team".
- origin: how it was made. "Written from scratch", "drawn in Photoshop
  from brand packet master", "compiled from cstl_drills.sma v1.2",
  "downloaded from AlliedModders thread X". If the honest origin is
  "copied from cstrike and edited", the row is BLOCKED, full stop.
- license_or_permission: GPL-2.0-or-later / FrogHouse brand carve-out /
  AMXX GPL / author's written permission (date + where stored) / etc.
- source_included: for compiled code, path to source in package. GPL
  requires it. Blank here on a .amxx row fails the audit.
- valve_content: none / homage-visual-only / BLOCKED-contains-valve-file.
  Anything in the third state does not ship.
- notes: version pins, hashes, thread URLs, permission message dates.

## Checklist by category

### Our code (.sma, .amxx, installer, tools)
- [ ] Source .sma in package for every .amxx, same version, compiles clean
- [ ] GPL header in every .sma file
- [ ] No copied code from other plugins without author + license row
- [ ] No Valve SDK sample code pasted in without checking SDK license
      terms for that exact file

### Third-party binaries (Metamod, AMXX, any module)
- [ ] Exact version pinned, download source and date recorded
- [ ] License text included in package
- [ ] Corresponding source available (link + version match) per GPL
- [ ] Hash recorded; binary is the unmodified upstream build, or the
      modification is documented with source

### Community plugins, if any ship
- [ ] Author named, AlliedModders thread or repo recorded
- [ ] Source included, GPL confirmed
- [ ] Author notified as courtesy where reachable (not legally required
      under GPL, but FrogHouse does it anyway and logs it)

### Art: original (logo, icon, capsule)
- [ ] Source file identified in cstl-brand packet, variant named
- [ ] Brand carve-out applies; not GPL
- [ ] Capsule/store art contains no Valve character, logo, or title
      treatment. Original composition from FrogHouse assets only.

### Art: homage (menu background)
- [ ] Marked art-homage, valve_content = homage-visual-only
- [ ] In-mod only. Never capsule, never merch, never store page hero.
- [ ] Valve credit present in README and LICENSE
- [ ] Replacement plan exists if Valve objects (original background swap)

### Maps
- [ ] Original geometry, or permission row for any base
- [ ] Every texture accounted for: original, permitted pack, or stock
      texture referenced by name only (referencing a texture the player
      owns is different from shipping the .wad; shipping a Valve .wad is
      BLOCKED)
- [ ] No decompiled Valve map anywhere in the chain

### Sounds / models / sprites
- [ ] FrogHouse-made or licensed, license named
- [ ] Namespaced under cstl\ paths, no stock path shadowing
- [ ] No stock CS sound/model/sprite copied, renamed, or "lightly edited"

### Configs and .res files
- [ ] Written from scratch. GameMenu.res is ours, not a cstrike copy with
      lines changed. If a stock file was open as reference, notes say so
      and the shipped file shares no copied blocks.
- [ ] No OpenURL entry (Route A dead), no fake website button

### Whole-package checks
- [ ] Validator passes: no banned Valve filenames, liblist parses,
      "official" absent from shipped text, every file has audit row
- [ ] MANIFEST.sha256 generated from the exact release zip contents
- [ ] Zip contains no .git, no backups, no .bak, no personal paths,
      no Sam's PC leftovers, no unreleased plugins
- [ ] README placeholders replaced with Gate 1 tested facts
- [ ] Version number and date consistent across README, liblist comments,
      ModDB/GameBanana page, and changelog
