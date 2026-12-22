# Open adapters, every link a hook
- CS2 live: GSI cfg -> localhost listener -> gsi.payload -> round.flagged. No injection, no hidden info.
- CS2 demo: offline demoparser2 (open source) -> demo.death -> scenario.created. Column mapping verified against first real demo, not guessed.
- CS 1.6: AMXX plugin on CSTL/community servers logs DeathMsg + origins/angles -> same scenario schema. Other servers: recorded demo or nothing, never memory reads.
- CS Source: server plugin logs / demo parse -> same schema.
- Dreamcast: scenario pack baked into ClockSrc CDI, in-engine module, VMU results. See dreamcast/DESIGN.md.
- Website click-to-run: ClockSrc compiled to WebAssembly on froghouserecords.com/cstl (original assets only), guest trial, consent-gated tracking -> website.play.clicked -> website.session.started -> drill.result -> stats.feed.received. Dreamcast hardware results claim in by VMU upload or claim code -> stats.feed.claimed. See dreamcast/WEBSITE-HOOK-dec20.md.
- Drill out: drill.generated -> CSTL cfg (1.6), ClockSrc pack (Dreamcast), scenario card (CSDOGTAG).
- Stats back: drill.result -> stats.writeback -> CSDOGTAG / Queue Coach next weakest scenario.
All code MIT, schema versioned cstl.run_it_back.scenario/1, anyone can audit the no-injection claim.
- Bridge Dec 21: validation.py gates every payload, inference.py turns
  demo tick samples into bad-input findings (inference.finding hook),
  bridge.py runs GSI flags -> scenarios -> findings -> drill cfg.
  GSI-only duels report insufficient_data for velocity/crosshair checks.
