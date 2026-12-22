# CSTL — Counter-Strike Training Lab

CSTL is FrogHouse Games' training layer for Counter-Strike 1.6, with a lawful bridge to CS2 practice: server-side AMXX training and telemetry, Run It Back scenario rebuilding from GSI flags and demos, and the private-by-default CSDOGTAG tracker.

This December 22, 2026 update replaces the stale October presentation with the current clean build packets and design record. It is a working mod in active polish, not a finished public release.

## What is here

- `packages/one-install-and-hooks/` — one-install manifest and the cstl_hooks AMXX stats packet.
- `bridge/run-it-back/` — CS2 GSI/demo to CS 1.6 drill bridge, MIT licensed, with tests.
- `tracker/csdogtag/` — private-by-default tracker backend/frontend, MIT licensed, with tests.
- `mod-shell/` — standalone mod-folder skeleton; player supplies Counter-Strike 1.6.
- `docs/training-invention/` — spraywall, runback, and queue-training specification and prototype tests.
- `docs/linker-anticheat/` — trainer, tracker, and server-side anti-cheat architecture and license audit.
- `docs/background-companion/` — tray companion design for lawful data doors beside CS 1.6 and CS2.
- `docs/weapon-credits/` — in-buy-menu credit and origin rules for era weapons.
- `docs/dev-blog/` — game-development blog drafts and backfill timeline; interview before publish.

## Proof labels

Compiled, installed, automated-tested, and human-tested are separate claims in this project. The Python bridge, tracker, one-install validator, and training prototype carry automated tests. Real CS2 GSI/demo proof, deployed tracker hosting, and final human feel checks remain open gates named in the component docs.

## Safety and assets

No client DLL injection, memory reading, VAC-server testing, retail Valve maps/models/sounds, personal account configs, or secrets belong in this repository. CSTL training and anti-cheat work is server-side or uses Valve-provided GSI/demo surfaces. Third-party work is credited with origin and license before release.

## License

GPL-3.0-only for CSTL source unless a component states otherwise. See LICENSE and NOTICE.md.
