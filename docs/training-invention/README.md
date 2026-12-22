# CSTL Training Invention — Dec 22, 2026

Elisha vision, plain: CSTL stays open as the training instance beside CS2 and
1.6. Click back, train. The server/companion watches your real games, finds
trouble spots, offers scenario one, two, or three. Repeat the lost fight
until you can handle it. Say done training, find a match, and while queueing
do aim and spray wall work that shows the correct spray and where your mouse
must travel.

Other people's plugins were built to play fun games. CSTL plugins are built
to train. That sentence is the design rule for everything below.

Nothing here copies assets, code, layouts, names, or branding from any
training map or service. Concepts were studied, implementation is original
FrogHouse work, server-side AMXX only, never VAC risk.

## What the CSGO/CS2 trainers proved (concepts, not copies)

- Recoil Master (uLLeticaL, Workshop): a ghosthair travels the wall showing
  where the crosshair must go to counter recoil. Lesson: the inverse mouse
  path is the teaching object, not just the bullet pattern.
- Aim Botz (uLLeticaL): one arena, many drills by changing angular sector,
  bot motion, armor, weapon. Move-speed-at-shot exposes fake counter-strafe.
- Training Center 1.5c (ZooL): room taxonomy — walkway, range, grenade,
  360, arena, corner, spray panel. Geometry defines the skill.
- Yprac: hub plus companion, persistent results, workouts, leaderboards.
  Lesson: separate in-game drill, persistent profile, workout builder.
- Refrag (commercial): ideal path plus actual mouse path line plus impacts
  plus numeric accuracy at once, instant clear/repeat, adaptive difficulty,
  Coach turns match weakness into a prescribed routine. Strongest UX model.
- Leetify (analytics): measurement discipline — exact denominator,
  visibility condition, weapon filter, sample size beside every score.
- Spray Lab style maps: wall mastery does not prove transfer; burst must
  continue across targets with recoil state carried.
- Warmup-while-queuing maps: zero-friction entry, interruption-safe.
- Workshop authors keep copyright; Valve licence does not make maps open
  source. CSTL builds original geometry, code, text, schemas.

## Can we invent it real in 1.6? Yes, with honest limits

Feasibility (AMXX + fakemeta + hamsandwich, ReAPI optional):

- Spray wall ghost pattern: YES. Pattern angular offsets projected on a
  wall plane, pooled env_sprite dots or MSG_ONE temp entities private to
  the trainee. Sprites face camera, dots float off wall, not flat decals.
- Bullet impact trace: YES. Capture the engine's own TraceLine inside the
  fire call, never re-trace from view angles, 1.6 spread is random.
- Mouse path coach: YES for view angles sampled per usercmd, NO for raw
  mouse counts/DPI unless player declares them. Grade hand path versus
  punchangle separately.
- Scenario generator: YES from 1.6 demo coordinates. PARTIAL from CS2:
  GSI gives observed player only, full positions need demo parsing, and
  CS2 coordinates need per-map calibration into 1.6 geometry. Bot is a
  staged approximation, not ghost replay.
- Queue aim room: YES, one server one map shared space, mitigate with
  multi-room map, semiclip, AddToFullPack hiding other trainees. Room
  geometry must exist in the BSP, AMXX cannot create brush geometry.
- Repeat-until-mastery: YES, state machine plus nVault/SQLite persistence.
  Grade grouping and center, not exact dot hits, because 1.6 spread.
- Era spray CS2 pattern in 1.6: PARTIAL. Impacts can follow a CS2-shaped
  scripted pattern and compensation can be graded. CS2 subtick input,
  camera feel, spread model cannot be replicated. Label it CS2-pattern
  drill, never CS2 spray in 1.6. Existing cstl_era_weapons is the base.
- VAC safety: YES server-side only. No client DLL, no injection, no
  slowhacking, no sv_cheats requirement.

## Audit: ours versus others, fun versus training

Ours, training core, keep: cstl_hooks (only origin-audited, ship first),
cstl_era_weapons (flagship, pattern data provisional third-party measured,
re-measure ourselves), cstl_gamemodes, froghouse_prefire (blocked until
cstl_core source recovered), froghouse_practice, cstl_core, cstl_scrim,
cstl_utility (fix physics), cstl_wallbang (rewrite model), cstl_recoil
(subordinate to era weapons or retire).

Ours, replace: cstl_ranks (hooks to CSDOGTAG replaces it), cstl_buybinds
(config pack instead), old cstl_autotest (already replaced).

Ours, fun on-ramp, keep gated and honest: invasion, LMS, LG duel (rewrite
consent/damage before calling it a drill), branding, website funnel.

Third-party dependence concentrates in three places: YaPB bots, AimBotz
plugin plus map, JumpStats suite. Long tail of unknown-author plugins
(tracers x3, grenade tools x4, hs_mode, checkpoints x2, stats x6) overlap
our own plugins and get replaced one by one. Third-party fun (hns crash
cause, frostnades, multijump) leaves the training build.

Nothing third-party ships in a bundle today: no license headers verified
in workspace, credits versions unfilled, cstl_core source missing. Only
8 .sma files live in workspace, live source is on Sam PC. GPL header gap:
only cstl_hooks carries one, close before any packet ships.

## The invention: three original CSTL training plugins

1. cstl_spraywall — ghost pattern, actual mouse path, impact trace,
   phase scoring, assistance ladder full path to no guide, era toggle
   1.6 native versus CS2-pattern, instant reset on trigger release.
2. cstl_runback — scenario generator from demo/GSI trouble spots,
   offers scenario 1/2/3 with evidence why, repeat until mastery gate,
   then retest metric in next real match via CSDOGTAG.
3. cstl_queue — queue aim room, 3/5/10 minute interruption-safe routines,
   autosave partials, pull to match when slot opens, done-training flow.

Full spec: SPEC.md. Runnable prototype logic and tests: prototype/.
Prototype proves scoring, mastery, scenario ranking, assistance ladder
offline. It does not prove in-game feel. Compiled, installed, loaded,
automated, human tested stay separate claims.

## Build order

1. Impact capture plus beam/dot feedback on Sam PC, proves scoring.
2. Ghost pattern MSG_ONE first, env_sprite pool when persistence needed.
3. Mastery loop plus persistence.
4. Scenario loader, 1.6 demo coords first, CS2 calibration second.
5. Mouse path grading plus HUD.
6. Era parameter sets on era_weapons base.
7. Queue room, needs multi-room map, longest dependency.
8. Replace third-party tail as each ours plugin proves out.

Human checks owed before any works claim: spray pull feel, ghost dot
readability at distance, scenario repeat loop, queue interruption.
