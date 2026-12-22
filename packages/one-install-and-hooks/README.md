# CSTL one-install + AMXX publish packets, Dec 21, 2026

Offline prep only. Nothing published, submitted, sent, deployed or paid
for. Elisha approves exact public text before anything goes out.

One install means one bundle: the CSTL mod folder beside cstrike, the
AMXX plugins with source, the drill and GSI cfgs, the Run It Back bridge
companion (CS2 GSI plus demo inference, localhost only), and the local
CSDOGTAG tracker. The player supplies Counter-Strike 1.6. We ship no
Valve files. Homage art stays inside the mod with Valve credit; any
store capsule or page banner is original FrogHouse art. Never the word
official for CSTL. All stats cracked open as plain files the player owns.

## Contents

- one-install/manifest.json - pinned components, versions, destinations,
  licenses, owner gates, proof state per component (compiled, automated
  and human kept separate), install and uninstall steps, publishing gates
- one-install/INSTALL-UNINSTALL.md - player-facing steps in plain English
- one-install/tools/validate_one_install.py - offline manifest validator
- one-install/tests/test_one_install.py - validator tests incl. mutations
- amxx-packets/cstl-hooks-stats/ - safest plugin first: telemetry only,
  source with GPL header, cfg, install, safety, origin audit, submission
  drafts for AlliedModders, GameBanana and ModDB. Not submitted.
- Bridge hardening lives in ../run-it-back-dec20/ (validation.py,
  inference.py, bridge.py, 22 tests, labelled example fixtures)

## Honest state

Bundle 0.1.0 is a pinned plan plus packets, not a shippable zip yet.
Mod shell Gate 1 (launch beside cstrike on Sam PC), human tests,
installer clean-machine test, one real CS2 session and one real demo
all remain. froghouse_prefire is pinned out of the bundle until its
cstl_core dependency source is recovered and audited. Steam waits on
Valve written permission; ModDB, GameBanana and AlliedModders packets
are the realistic first routes, after Elisha approval.
