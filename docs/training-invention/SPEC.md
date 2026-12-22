# CSTL Training Plugins — Prototype Spec

Original FrogHouse design. Concepts studied from public trainers, no code,
assets, layouts, names, or branding copied. Server-side AMXX only.

## Shared rules

- Owner gate for dangerous commands, bots and other players denied.
- Every stat carries provenance: observed, inferred, example. Never blend.
- Every metric shows denominator and sample size beside the score.
- Assistance fades by mastery, never by one lucky attempt.
- Reset is nearly free: trigger release, one key repeat, next/previous.
- Private by default, children excluded from public ranking.
- GPL-2.0-or-later header in every .sma before any packet ships.

## cstl_spraywall

State per trainee: weapon, era (cs16 native / cs2 pattern), distance,
assistance level, attempt history.

Assistance ladder:
0 full ghost path, 1 next two dots, 2 start/end markers,
3 no guide, 4 stationary bot, 5 two-bot transfer, 6 peeking bots,
7 real-map angle.

Capture: Ham_Weapon_PrimaryAttack post marks shot index; FM_TraceLine
capture inside fire call records impact; FM_CmdStart samples view angles
only while firing. Ghost dots MSG_ONE temp entities first version.

Scoring per attempt, phases bullets 1-5, 6-10, 11-20, 21-30:
- impact error: mean distance impact to ghost point, wall units
- grouping: mean distance impact to attempt centroid
- path error: mean angular distance actual compensation path to ideal
- move speed at first shot, zero means proper stop
Score is grouping plus path, not exact dot hits, 1.6 spread is random.

Mastery gate example: median score over last 10 attempts at or above
threshold AND at least 7 of 10 above lower floor. Advance one ladder
level. Fail twice at new level, drop back one. Thresholds per weapon
and distance in config, tuned from human test data, not invented final.

Era honesty: cs2 pattern mode labels itself CS2-pattern drill. Spread
cone, damage, movement remain 1.6. Pattern data re-measured on Elisha
CS2 before shipping, provisional third-party data stays local.

## cstl_runback

Input: trouble spots from Run It Back bridge (GSI flags, demo deaths,
bad-input inference with evidence numbers and confidence).
Offer: scenario 1/2/3 worst first, each with plain why: map, round,
what happened, evidence metric, drill it maps to.
Scenario config: map, player origin/angles/weapon, bot origin/angles/
team, peek trigger delay, win condition (kill, survive, trade window).
1.6 demo coords direct. CS2 coords need per-map landmark calibration,
angles transfer better than positions, label approximation.
Repeat: auto-reset on death or win, attempt counter, mastery gate
example win 5 of last 8 or 3 consecutive, then offer next scenario or
done training. Randomize peek timing small after memorization, fixed
seed mode for benchmarks.
Retest: CSDOGTAG watches next real matches for same metric, reports
moved or not, sample size shown. No promise of improvement.

## cstl_queue

Flow: done training -> find match -> queue aim room while waiting.
Routines 3/5/10 minutes: spray wall, flick sector, counter-strafe
stops, prefire angle. One command entry, starts in seconds.
Interruption-safe: autosave reps and elapsed on pull to match,
partial session is valid data.
Room: multi-room BSP or semiclip plus AddToFullPack hiding trainees.
No instancing exists in GoldSrc, say so in UI copy.

## Prototype

prototype/training_logic.py implements scoring, phase report, mastery
gate, assistance ladder, scenario ranking, queue routine sizing in
pure Python, mirroring the Pawn state machines. Tests prove logic
offline only. In-game proof still owed on Sam PC with human pull test.
