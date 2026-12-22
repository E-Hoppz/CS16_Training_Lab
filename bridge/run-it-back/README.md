# CSTL Run It Back proof slice, Dec 20 2026
Open source MIT. No injection, no memory reads, no hidden info. Mod fixes later, live mod untouched by this slice.
Step 1 GSI listener: src/gsi_listener.py + gamestate_integration_cstl.cfg (copy cfg to CS2 game/csgo/cfg, run listener, play Dust2, death rounds flag live).
Step 2 Demo extraction: src/demo_extract.py, offline. Example events prove the loop today; first real .dem verifies demoparser2 column mapping, not guessed.
Step 3 Rebuilt drill: src/drill_gen.py -> drills/run_it_back_worst.cfg, bot chatter off, win the lost angle 5x.
Hooks: src/hooks.py, every link named and tappable. Adapters: adapters/ADAPTERS.md (CS2, 1.6, Source, Dreamcast).
Dreamcast: CSTL baked into ClockSrc CDI as in-engine module, not a separate monitor. dreamcast/DESIGN.md + rib_scenario.h.
Dreamcast/website vision Dec 20 2026: hardware tracking feeds the CSTL website, click-to-run web build on /cstl, foot traffic and honest SEO mechanism. dreamcast/WEBSITE-HOOK-dec20.md. Design only, not built.
Proof run: tests/proof_run.py, output tests/proof-output.txt. Synthetic GSI + labelled example demo events, honest limits stated.
Next human steps: Elisha plays one Dust2 CS2 session with listener on, drops one real demo in, human tests the drill.
Sequence Dec 20 2026: Dreamcast on burner, transferable CSTL first, then Half-Life Anomalous Materials, then ClockSrc Dreamcast with new GoldSrc UI. ../cstl-clocksrc-sequence-dec20.md

## Dec 21, 2026 hardening (bridge lane)
- src/validation.py: schema validation for GSI payloads, demo death
  events, tick samples, scenarios. Bad input is a report, not a crash.
- src/inference.py: bad-input inference from demo-shaped tick samples:
  moving while shooting, counter-strafe late, crosshair placement,
  spray control, reaction time. Each finding carries evidence numbers,
  severity, confidence and a drill. Missing fields report
  insufficient_data; nothing is guessed. Standard GSI carries no
  velocity, crosshair or enemy position, so GSI alone flags rounds and
  supplies context; inference needs demo data. Thresholds are tunable
  heuristics, not Valve constants.
- src/bridge.py: whole loop in one call, GSI flags to scenarios to
  findings to drill cfg with cstl_rib_focus lines. Example data stays
  labelled EXAMPLE in cfg headers and records.
- GSI listener hardened: validation, 64 KiB cap, HTTP 400/413 on bad
  input, optional CSTL_GSI_TOKEN, still 127.0.0.1 only.
- Drill cfg hardened: map/weapon must be slugs, names sanitized, a
  crafted player name cannot inject console commands.
- Fixtures: examples/bad_input_ticks.example.json and
  gsi_payloads.example.json, hand-made and labelled, NOT real CS2 data.
  Still no real CS2 demo; only the 0-byte EnhancedAutoDemo.dem exists.
- Tests: tests/test_bridge.py, 22 tests pass Dec 21, output in
  tests/test-output-dec21.txt. Automated only; live CS2 session and
  real demo remain human gates.
- One-install bundle and AMXX publish packets:
  ../cstl-oneinstall-amxx-packets-dec21/
