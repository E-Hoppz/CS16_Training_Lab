# CSTL Linker: Trainer + Anti-Cheat + Matchmaking
Dec 22, 2026 research. No code copied, downloaded, or installed. Not legal advice.

## Verdicts yes/no
- Famous community anti-cheat is CS2AC + CS2FOW by karola3vax: YES identified.
- Server-side only, players install nothing: YES.
- Protects Premier/official Valve matchmaking: NO. Only dedicated servers you control, Metamod:Source required.
- Legacy GitHub versions open: YES but unmaintained, may break on CS2 updates. CS2AC AGPL-3.0 + attribution 7(b). CS2FOW now AGPL-3.0; pre-2026-12-02 versions were MIT (provenance gate, do not assume).
- Current versions closed, paid from $10/mo, license key, own servers only: YES. Cannot bundle/redistribute for other operators without Platform Partnership/written agreement.
- Fork legacy into closed CSTL: NO. Modified = AGPL whole derivative + section 13 source offer to remote players + keep karola3vax credit.
- Bundle separate unmodified legacy plugins beside CSTL: PLAUSIBLE mere aggregation with source/notices/credit, counsel gate if CSTL calls into them.
- VAC risk to players joining: NO expected. No Valve endorsement found. Server bans are not VAC bans, never market as VAC.
- CS2FOW detects wallhackers: NO. It withholds/fakes hidden enemy data (fog occlusion). CS2AC detects behavior, not wallhack directly.
- CS2 tracking 100% live in Premier incl enemies: NO, impossible legitimately. Own server live: YES full authoritative. Demo after match: YES all 10 players deep.
- CS 1.6 anti-wallhack entity culling: YES feasible/proven (AddToFullPack). Behavioral detectors: YES heuristic evidence, NO auto-ban proof except sustained spinbot/invalid angles.
- Client injector anti-cheat (sXe/myAC style): NO, never. VAC risk shape, closed, dead.

## CS2AC / CS2FOW
CS2AC behavioral detectors legacy: aimbot, aimlock, triggerbot, silent aim, inhuman accuracy, bhop/autostrafe/hyperscroll/nulls, anti-aim, DLL injection signals, subtick abuse/doubletap, invalid cvar, namechanger. Current closed 24 checks (12 ban/9 kick/3 review per author). Author caveats: detection is not proof, false flags happen, auto-punish default, custom movement modes break checks. CSTL posture report-only first, ban/kick commands empty.
CS2FOW occlusion: bake map solid geometry (.bvh8, derived Valve data, DATA_NOTICE, do not redistribute as AGPL), per-pair visibility incl body parts, smoke, HE hole, shoulder points + ping forgiveness, withhold or fake hidden enemies, ~1s hold, fail-open if unsure. Limits: sound, bomb, callouts/spotted/minimap, last-known remain; doors/breakables not blocking yet; wallbangs still work (server real positions); GOTV sees all.
Telemetry gate: CS2AC default public reports name+SteamID unless cs2ac_telemetry_enabled 0; GDPR joint controller duties. CSTL default telemetry off, privacy notice on.
Sources: github.com/karola3vax/CS2AC, github.com/karola3vax/CS2FOW, karola3vax.com/cs2ac, /cs2fow, /help, /terms.

## CS2 tracking layers (three honest tiers)
1. Premier live: GSI own/observed player only (health/armor/money/weapons/KDA/round/map), guard player.steamid==provider.steamid after death spectate. No enemy/team/position/angles/inputs. allplayers/grenades/bomb position observer-only. Plus optional local companion consent input capture own keys/mouse only, passive, CS2 foreground only, mapped binds only, never chat/passwords, recording indicator, no injection/memory/overlay/automation. VAC risk low not zero, disclose.
2. Own dedicated server live: Metamod:Source + CounterStrikeSharp authoritative all players positions/angles/velocity/buttons/events. Exact subtick mouse_dx/dy needs native usercmd hook or server demo parse; schema alone tick-sampled.
3. Demo after match: demoparser2/demoinfocs all players per tick position/angles/health/economy/inventory/buttons mask/usercmd viewangles/mouse/subtick moves/events. Buttons are actions not physical keys. Parser pin versions, schema breaks.
Share codes: GetNextMatchSharingCode with player auth code walks history, returns codes only. GC demo resolution undocumented, bot-account risk; safer user downloads/uploads .dem or local companion via own Steam session. Never Steam passwords.
Provenance labels every stat: GSI live own / companion input / server authoritative / demo parsed / inferred. Never blend inferred with observed.

## CS 1.6 equivalents
Anti-wallhack culler: FM_AddToFullPack pre-hook return 0 for enemy no LOS (PVS + traceline eyes to center/head, teammates shown, firing grace, flash block, FOV gate). Sound separate channel partial, radar/tempents/spectator/HLTV leaks each need rules. Pop-in corners/glass human test. AMXX Pawn proof/small servers; native Metamod C++ at 32 players. WHBlocker closed binary historical, do not copy; CSTL own culler clean path.
Behavioral scorer AMXX GPL: spinbot/invalid angles strong; aim snap/silent aim, bhop landing-frame streak (scroll/KZ false positives), wallhack tracking vs visibility ground truth, rapid fire/speed heuristic. Log-first, trace attached, auto action only sustained spinbot/invalid.
ReChecker MIT file hash integrity, clean-hash cheats pass, honest label. ReHLDS/ReGameDLL MIT since Jul 2025. ReUnion GPL non-Steam access, NOT anti-cheat, weakens VAC posture, explicit decision only. AMXX plugins GPL.
Server-side plugins no player VAC risk (Valve). sXe/myAC injector warning anecdotal, never require.

## CSTL Linker architecture
One install, three honest modes per game:
- Trainer: drills, Run It Back scenarios, era spray/weapons, prefire.
- Tracker CSDOGTAG: provenance-labeled stats, private by default, opt-in public, children excluded from public ranking, delete-my-data.
- Anti-cheat trust layer: prevention first (occlusion culling CS2FOW-style CS2 / AddToFullPack 1.6), detection second (behavioral scorer report-only), evidence always (demo + tick trace + detector version + thresholds), due process (notice, evidence view, appeal, human review, ban only own servers/fleet, expiry/review, false positive overturn record).
Integration choice: Phase A optional separate karola3vax current install operator key report-only, CSTL does not embed/redistribute. Phase B optional legacy AGPL separate pack source/notices. Phase C CSTL-owned clean-room original occlusion/detectors, implementers away from legacy source, documented independent design. No code copying yet, audit gate before any download/install.

## Matchmaking vision (vision, not current proof)
Eventually CSTL matchmaking for older games; if Elisha works at Valve, reopen Valve servers/host it — vision only, no Valve agreement exists.
- Queue: cross-era seasons, player picks era queue 1.6 / CS2 / Source later, or cross-era series alternating games same teams.
- Rating per era separate (1.6 rating, CS2 rating) plus cross-era composite for showmatches; placement, decay, smurf/trust signals from anti-cheat evidence, never public child ranking.
- Server fleet community first: vetted community dedicated servers running Linker anti-cheat + demo recording + CSDOGTAG ingest; Valve-hosted later only with Valve agreement.
- Anti-cheat trust: occlusion on, behavioral report-only until false-positive rates proven, demo evidence required for bans, appeals.
- Map pools per era identity preserved: 1.6 wallbangs insane different game, keep wallbang identity, classic maps untouched, CS2 variants beside classic; era pick before team pick; spray/weapons era true.
- Pros bounce between games: cross-era showmatches, same rosters 1.6 map then CS2 map, broadcast GOTV/HLTV, demo evidence public for pros with consent.
- Competitive scene amazing again: seasons, divisions, open qualifiers on community fleet, LAN finals vision.

## Roadmap proof slices
1. CS2 real GSI session + real demo parse (owed now).
2. Own CS2 dedicated server test: CounterStrikeSharp authoritative recorder, consent notice, demo compare.
3. CS2FOW/CS2AC evaluation gate: license decision Elisha, report-only, corner pop-in human test, telemetry off. No install without audit + approval.
4. 1.6 AddToFullPack culler proof AMXX, bots + human corner/glass/sound leak test.
5. Behavioral scorer log-first both games, clean-player false positive baseline.
6. CSDOGTAG evidence viewer: detector flag -> demo tick -> trace -> appeal.
7. Matchmaking prototype: queue + per-era rating + community server list, private beta, no public bans.
Legal gates: AGPL counsel if bundling/forking, Valve server guidelines/GSLT, privacy/GDPR telemetry, children, demo/chat/voice limits, no Official/VAC claims.
