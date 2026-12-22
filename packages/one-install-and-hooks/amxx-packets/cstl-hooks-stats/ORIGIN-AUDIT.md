# Origin audit - CSTL Hooks/Stats packet

Rule: no audit row, no ship. Checked Dec 21, 2026.

| path | author | origin | license | valve_content |
|---|---|---|---|---|
| scripting/cstl_hooks.sma | FrogHouse Records | Written from scratch Dec 21, 2026; GPL header added for packet, comment-only | GPL-2.0-or-later | none |
| configs/cstl_hooks.cfg | FrogHouse Records | Written from scratch | GPL-2.0-or-later | none |
| README/INSTALL/SAFETY/SUBMISSION docs | FrogHouse Records | Written from scratch | brand carve-out | none |

Checklist:
- [x] Source included for the compiled plugin; recompile from packet
      source before submission and record the .amxx hash
- [x] GPL header in .sma
- [x] No copied code from other plugins; no Valve SDK sample code
- [x] No Valve files, models, sounds, maps or textures in packet
- [x] No stock-path shadowing; plugin and cfg names are cstl-namespaced
- [ ] Full GPL-2.0 text file added to the release zip (not a link alone)
- [ ] Human .hookspos zone walk; zone table tuned or limits re-stated
- [ ] Elisha approves exact submission text and screenshots
- [ ] Source tree re-diffed at submission time (the working tree is
      live; packet hash in MANIFEST.sha256 is the pinned snapshot)

Other suite plugins are NOT in this packet yet: cstl_gamemodes needs
human mode-feel testing, froghouse_prefire depends on a cstl_core
include whose source is not in the repo slice, and the practice/scrim
family carries dangerous commands that stay owner-only until each one
passes the same audit. One safe plugin first, honestly labelled.
