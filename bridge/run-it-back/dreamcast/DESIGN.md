# Dreamcast CSTL: baked into ClockSrc CDI
Elisha rule Dec 20 2026: Dreamcast CSTL is baked into the ClockSrc CDI, not a separate monitor.
- No background process on Dreamcast. CSTL is an in-engine ClockSrc module: menu entry, scenario pack loader, drill spawner, result writer.
- Scenario data: PC converts scenario JSON to rib_pack_t binary (rib_scenario.h), baked into CDI filesystem at /cstl/scenarios.bin, or read from VMU for fresh packs without reburning.
- Drill loop in-engine: load scenario, place player and bot at stored origins/angles on the ClockSrc map equivalent, count wins to win_target, vary bot timing after, write result to VMU.
- AICA ARM7 stays ClockSrc audio clock. CSTL module never touches audio timing.
- Sync back: VMU result file -> PC -> stats.writeback hook -> CSDOGTAG. No network required on Dreamcast; BBA/serial sync is optional later, never required.
- Same hook names PC and Dreamcast, so one open spec covers both.
- Website feed and click-to-run: hardware results feed froghouserecords.com/cstl by VMU upload or claim code, and the same module compiled to WebAssembly runs in the page on click. Hook design, trust labels, and SEO notes in WEBSITE-HOOK-dec20.md.
- Honest limit: ClockSrc full CDI/hardware boot is still blocked per Dec 18 state, so this is design plus data format ready to bake in, not a booted proof yet.
