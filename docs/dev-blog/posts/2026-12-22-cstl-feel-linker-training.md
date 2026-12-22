---
date: 2026-12-22
status: draft-not-published
interview_done: false
scope: game-development
---

# CSTL Feel, Linker, and Training Invention

December 22, 2026 development log for Counter-Strike Training Lab. Interview answers fold in before this publishes. Nothing here is human tested unless it says so.

## The config feel fix
CSTL felt weird in the hands, and the cause was simple. The regular CS 1.6 install had Elisha userconfig, the FROGHOUSE CRT config built for 800 by 600 at 85Hz. The CSTL install had no userconfig at all, even though its config tried to exec one. Sensitivity was 3.0 instead of 3.2. Vsync was on instead of off. Weapon bob was back, gamma was darker, scroll duck was gone, and the buy binds were missing.

The fix copied his exact userconfig into CSTL with dated backups on both installs. Both files hash identical after the copy. Checkpoint binds stayed. The scout buy became Five-Seven on CT and Dual Elites on T in CS 1.6, because stock 1.6 has no Tec-9 buy command. The CS2 KermitSewerSide config kept its own design and got Five-Seven and Tec-9 on the scout buy. Weapon credits go in the buy description, author and license visible where the player buys.

Human test still owed. Launch CSTL on his account, feel sensitivity 3.2 with vsync off, test the DEL buy, test checkpoints.

## Linker, trainer and anti cheat both
CSTL should be the link. Trainer and anti cheat in one tool. Research verdicts landed today. Famous community anti cheat CS2AC and CS2FOW protect dedicated servers only, never Premier. Legacy code is AGPL, current versions are closed and paid, and forking into a closed CSTL is not allowed. CSTL posture is report only first, evidence always, due process, bans only on his own fleet. Tracking tiers stay honest. Premier live is own state only. Own server is full truth. Demo after match is deep truth for all ten players. Provenance label on every stat, inferred never blended with observed. No client injector, ever, no VAC risk.

Matchmaking vision sits on top of this. CSTL matchmaking for older games, CS 1.6 and CS2 at the same time, wallbangs and the insanity of 1.6 kept true, competitive scene again, pro players bouncing between games. Community server fleet first. Valve servers later only with a Valve agreement.

## Background companion
CSTL runs beside the game, not as a second copy of the game. Tray companion watches CS 1.6 and CS2 while he plays. Five lawful data doors: CS2 GSI live own state, demo watcher after match, server layer on CSTL servers, Steam identity, and optional consent input capture of his own keys and mouse with indicator on. On stock cstrike the companion still gathers with honest tier labels. Design done, nothing installed. Proof slice next is a real CS2 GSI session and one real demo.

## Training invention
Spraywall teaches the inverse mouse path, ghost pattern plus actual path plus bullet impacts, phase scoring, assistance ladder down to real map angles. Runback offers scenario one, two, and three from lost fights, worst first with evidence why, repeat until mastery, then retest in next matches. Queue room turns done training into find match, with aim and spray warmup while searching. Prototype logic tests passed ten of ten offline. In game proof is owed, impact capture first, ghost pattern second, scenario loader third. Era CS2 spray in 1.6 is a pattern drill, and subtick and camera are not worried about.

## Still owed
Real CS2 GSI session. Real CS2 demo. Human menu clicks, Train direct quiet bots, spray feel, config feel launch. Tracker hosting decision. Sam PC install of offline plugin versions. That list is the work.
