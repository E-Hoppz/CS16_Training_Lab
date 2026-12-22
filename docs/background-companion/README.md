# CSTL Background Companion: CSTL on while you play
Dec 22, 2026 research/design. Nothing installed, downloaded, or changed on any game.
Answer to Elisha: gather all data the more we use/play/offer online services;
CSTL on even while playing 1.6; Valve instances of same game; CSTL backgrounds
into something that is not the game; mod shell = more freedoms?

## Short verdicts
- CSTL background companion as a separate app/service, NOT a game instance: YES.
  This is the right shape. One tray app beside Steam, watching lawful data
  doors, never inside the game process.
- CSTL on while playing 1.6: YES, three ways at once (server AMXX hooks when
  on CSTL servers, demo/log watcher for any server, companion input capture
  with consent). Stock public 1.6 server live enemy truth: NO, same wall as CS2.
- CSTL on while playing CS2 Premier: YES partial (GSI own state + consent
  input + demo after). Live enemy truth: NO, legitimately impossible.
- Two instances of same game on one Steam account: NOT the path, do not build
  on it. One Steam client, one account seat; same-game duplicate instances are
  game/DRM/anti-cheat dependent and unsupported workarounds (second client,
  sandbox, VM) risk account trouble. CSTL never needs a second game instance:
  companion is not a game, so the instance question disappears. Two different
  games at once (1.6 + CS2) on one PC/account generally works; CSTL companion
  watches both.
- Mod shell gives more freedoms: YES, real ones, listed below. It does NOT
  give client-DLL freedom on VAC servers. The freedom is packaging, identity,
  menu, configs, server layer, and distribution shape, not injection rights.
- Overlay drawn over CS2/CS1.6: NO for v1. Overlays that hook graphics APIs
  are the exact shape anti-cheat flags; even benign ones add VAC-risk surface
  and support pain. Tray + second-monitor/phone/web dashboard instead.
  In-game surface = MOTD/menu text the game itself renders (1.6) and GSI-fed
  external pages (CS2). Revisit overlay only with Valve-blessed route.
- Injection / memory reads / hooks into VAC process: NO, never, hard rail.
- Local input capture (own keys/mouse): YES with explicit consent, foreground
  game only, mapped binds only, visible recording indicator, never chat or
  passwords, stored local first. Low VAC risk, not zero, disclosed in plain
  words before enable. This is how bad-input inference gets real keys in
  Premier/any-server play where demo buttons are actions, not physical keys.
- One install: YES. Installer lays down mod folder + companion + GSI cfg +
  server packet pointers in one pass, each piece removable alone.
- Offline-first sync to CSDOGTAG: YES. Local queue, signed batches, upload
  when online and opted in. Private by default, children excluded from
  public ranking, delete-my-data.

## The shape: one companion, five lawful data doors
CSTL Companion = small Windows tray app (later Mac/Linux), starts with
Windows if user opts in, idle cost near zero, no admin rights, no kernel
driver, no injection. It is a data gatherer and launcher, not a cheat-shaped
thing. Every record carries provenance: which door, which game, observed vs
inferred, consent scope, schema version.

Door 1, CS2 GSI (live, own state): gamestate_integration_cstl.cfg points CS2
at http://127.0.0.1:<port>. Provider/map/round/player own state, death-round
flagging, score, economy, weapons, KDA. Guard spectate switch
(player.steamid == provider.steamid). allplayers/bomb/grenades are
observer/demo-only; a playing client never receives them. Already proof-built
in run-it-back-dec20 (listener hardened, token gate, 127.0.0.1 only).
Companion productizes it: auto-writes cfg on install (with consent), health
check, session journal.

Door 2, demo watcher (deep, after match, both games): companion watches
known demo folders (CS2 replays, 1.6 cstrike/cstl demos, user-added folders),
hashes new .dem files, parses locally (demoparser2/demoinfocs class for CS2;
GoldSrc demo parse for 1.6), extracts all-player per-tick truth, runs
bad-input inference and anti-cheat evidence scoring, generates Run It Back
drills. User can also drag-drop a demo or paste a share code; share-code
resolution stays user-downloads-the-demo, never bot accounts, never Steam
passwords. This door is where 100% deep lives for matches CSTL did not host.

Door 3, server layer (live, full truth, our servers): 1.6 AMXX cstl_hooks
JSONL (live-proven Dec 21, 1,326 lines) and future CS2 Metamod/
CounterStrikeSharp recorder stream authoritative events to companion or
straight to CSDOGTAG ingest with signed tokens. On CSTL matchmaking fleet
this door plus anti-cheat (CS2AC/FOW-style CS2, AddToFullPack culler 1.6,
report-only behavioral scorer) is the trust layer. Other operators can run
the server packet; their players install nothing.

Door 4, Steam Web API + OpenID (identity, history): sign-in proves SteamID
for CSDOGTAG opt-in/delete; API reads public profile, owned games, recent
playtime, achievements where public. No passwords ever, API key server-side
only. Match history beyond share codes is not public API; do not promise it.

Door 5, consent input capture (own hands): optional module, off by default,
per-game toggle, only while that game is foreground, only mapped bind keys +
mouse buttons/deltas, timestamps synced to GSI/demo clock. Feeds
counter-strafe timing, moving-while-shooting, spray pull vs viewangle.
Never global keylogging, never chat, indicator in tray + session log entry
every start/stop. If Elisha or any player feels weird, one click off,
data already captured stays local until sync consent.

## While playing 1.6 specifically
- On CSTL mod (hl.exe -game cstl): menu, drills, AMXX hooks, listen-server
  truth, companion sees session start/stop via log tail + hooks JSONL.
- On stock cstrike joining any server: companion still on. Demo watcher
  catches recorded demos (companion can remind/bind record key guidance, it
  does not send console commands into the game), log tail reads console log
  if user enables -condebug style logging themselves, input capture if
  consented. No server truth, no enemy data, honest tier label.
- Background means background: tray icon state (idle / 1.6 live / CS2 live /
  parsing / sync queued), pause button, per-door toggles, resource caps so
  it never steals frames: parse after match or on idle, GSI listener is
  trivial, input capture is event-driven.

## Mod shell freedoms, honestly
What Half-Life/cstl with fallback_dir cstrike actually buys:
1. Own identity: menu art, name, icon, configs, binds, cvars, MOTD, sounds
   we made, without touching player's stock cstrike install.
2. Own server layer: Metamod+AMXX inside cstl/addons, plugins GPL, hooks,
   gamemodes, era weapons/spray, anti-wallhack culler, behavioral scorer.
3. Packaging/distribution shape: free mod folder, installer verifies player
   owns 1.6, ships only FrogHouse/permitted files, ModDB/GameBanana first,
   Steam mod path gated on Valve ticket before fee.
4. Launcher freedom: standalone CSTL launcher/companion can start the mod,
   start CS2, open dashboard, manage drills/queues, update our files.
   Launcher is our app; it does not modify game binaries.
5. Data freedom: our configs/logs/demos in our folder, companion reads our
   outputs without scraping Valve files.
What it does NOT buy:
- Custom client DLL on VAC servers. GoldSrc client DLL replacement is the
  classic VAC-ban shape outside insecure/LAN. CSTL ships no client code.
- Engine changes, renderer hooks, overlay injection, memory access.
- Rights in Valve content: fallback borrows player's own install at runtime;
  shipping Valve files stays banned, audit row per file.
- Premier/official anything in CS2. CS2 side is GSI + demo + our servers.
So: more freedoms yes, the freedoms that matter for a linker, and the wall
stays exactly where VAC begins. That wall is a feature: players can trust it.

## Data schema + provenance (one event spine)
Every door emits into one local append-only store (SQLite) with:
event_id, ts_wall, ts_game/tick, game (cs16/cs2/source/dreamcast), door
(gsi/demo/server/input/api), session_id, match_id (hash), steamid (local
only until sync consent), provenance (observed/inferred), payload JSON,
schema_version, consent_scope, detector name+version where relevant.
Derived layers (stats, inference findings, anti-cheat evidence, drills) are
separate tables pointing at raw events, recomputable, never overwriting raw.
Example data labelled EXAMPLE forever, never blended with real.

## Consent, privacy, children
- Private by default. Sync off until opt-in per door. Public profile/ranking
  separate opt-in. Children excluded from public ranking and public
  anti-cheat naming; evidence viewable by involved parties/admins only.
- Plain-words consent screens per door, what is captured, where it goes,
  retention, delete-my-data local + server, export my data.
- Anti-cheat due process from linker report stands: report-only first,
  notice, evidence, appeal, human review, bans only own fleet, expiry.
- No selling data, no ad trackers in companion, crash reports opt-in.

## Offline queue + sync
Local store is source of truth. Sync worker: batch, sign (device key),
compress, upload to CSDOGTAG ingest when online, server dedupes by
event_id/hash, receipts stored, retry with backoff, conflicts impossible by
append-only design. Hosting gate unchanged: Elisha picks monthly number
before deploy; companion works fully offline/local-dashboard until then.

## One install layout
Installer (signed later) components, each removable:
1. cstl mod folder beside cstrike (fallback_dir), menu/configs/AMXX.
2. CSTL Companion tray app + local dashboard (127.0.0.1 page).
3. CS2 GSI cfg (written only with consent, backed up, removable).
4. Demo watcher folder registrations.
5. Optional server packet download pointer for operators.
Uninstaller removes our files only, restores backups, never touches stock
cstrike/CS2 beyond removing our GSI cfg.

## Proof slice plan (in order, each with evidence)
Slice A, companion skeleton: tray app detects CS2/1.6 process presence by
name only (no memory), GSI listener integrated, session journal, local
dashboard shows live own-state + death flags. Evidence: real Dust2 CS2
session log + screenshot. Human gate: Elisha plays.
Slice B, demo watcher: folder watch + hash + parse one real CS2 demo and
one real 1.6 demo, Run It Back drill generated, inference findings with
evidence numbers. Evidence: parse report vs known scoreboard.
Slice C, 1.6 live link: companion tails cstl_hooks JSONL during listen
server, dashboard live positions/stats, session syncs to local CSDOGTAG.
Evidence: JSONL counts match dashboard.
Slice D, consent input: mapped-binds capture during CS2 deathmatch,
counter-strafe timing vs demo buttons compared. Evidence: timing table,
indicator visible, off-switch proven.
Slice E, offline queue: play offline, queue grows, reconnect, signed sync
to local tracker, dedupe on re-send. Evidence: receipts + counts.
Slice F, installer dry run: one-install on clean VM/Sam PC backup-first,
uninstall leaves stock installs untouched, hash verify. Evidence: diff list.
Gates before public: hosting choice, Steam OpenID live, privacy notice,
code signing decision, Valve ticket for Steam mod path, Elisha visual review.

## Risks named plain
- Input capture perception: even lawful own-input tools get called cheat by
  some. Mitigate: off by default, open source, indicator, no automation,
  never reads game memory, publish exactly what it captures.
- GSI cfg write into CS2 folder: user consent, backup, removable, documented.
- Demo parser schema breaks on game updates: pin versions, fail soft,
  raw demo kept, reparse later.
- Anti-cheat false positives: report-only, evidence, appeal, expiry.
- Scope creep into overlay/injector: hard rail, revisit only Valve-blessed.

Sources: Valve Developer Wiki GSI; run-it-back-dec20 packet; cstl-mod-shell
-dec21 packet; cstl-linker-anticheat-dec22 report; Steam simultaneous-use
guidance summaries (one account seat, same-game duplicates unsupported).
