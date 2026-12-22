# Dreamcast CSTL -> website: tracks, click-to-run, foot traffic
Saved Dec 20, 2026, about 6:40 PM HST, from Elisha's voice note. Design only. Nothing here is built, booted, or published yet.

## Elisha's idea, in his words (cleaned only for reading)
"We got our Dreamcast version that still tracks you, and make it hook up to the CSTL website so that it can actually feed to the CSTL website. And also make the Dreamcast version so that when you click on it, it's going to actually freaking run into the website. This is going to bring a bunch of foot traffic to my website, so isn't that going to bring up SEO of FrogHouse Records just by having that foot traffic?"

## The design: one module, three surfaces, one stats feed
CSTL is one in-engine module (see DESIGN.md), not a separate monitor. The same module ships on three surfaces and every surface emits the same named hooks into the same CSDOGTAG stats feed:

1. Dreamcast hardware: CSTL baked into the ClockSrc CDI. Drill loop runs in-engine, results write to VMU. No disc swapping, AICA audio clock untouched.
2. Website, click-to-run: on froghouserecords.com/cstl a play card. Click it and the Dreamcast CSTL build runs right in the page. No download wall, guest trial first, sign in to a CSDOGTAG only to save results.
3. PC: CS 1.6 / Source / CS2 adapters already in adapters/ADAPTERS.md.

## How click-to-run in the website actually works, ranked
A. ClockSrc compiled to WebAssembly (recommended, canonical). Our own engine code compiled for the browser. Light, fast to load, keyboard/mouse/gamepad native, tracking hooks are just function calls. No emulator, no ROM, no licensing tangle. This is the version that can be public.
B. Dreamcast emulator in the browser (Flycast/libretro class, WASM) running the actual CDI. Heavier, slower to load, input and performance risk, emulator license audit required. Good as a showcase proof later, not the front door.
C. Video or stream of the Dreamcast build. Not really running it. Rejected as the main route.

Hard rule for the public web build: FrogHouse original training room and assets only. No Valve maps, models, sounds, or fonts in anything that runs on the website or ships in the CDI. Player-supplied CS stays on PC. Origin and license audit gates release, same as the mod.

Hosting note: Shopify cannot host a WASM game well. The play build likely lives on a subdomain (for example play.froghouserecords.com) and the /cstl page embeds or links to it, canonical URL stays on froghouserecords.com. DNS, hosting choice, and any spending need Elisha's approval first. Nothing is set up yet.

## How tracking feeds the website
Every surface emits the same events. Transport differs, schema does not.

- Web build: direct HTTPS POST from the page, only with consent shown before tracking starts. Guest sessions get a rotating anonymous id; claiming a CSDOGTAG merges guest results into the tag.
- Dreamcast hardware, no network required: result file on VMU, moved to PC, uploaded by the companion tool. Fallback claim path: the CDI shows a short claim code (and QR when ClockSrc can draw one) encoding the result hash; player enters it on the website claim page. Broadband Adapter direct sync is optional later; old Dreamcast TLS means it would go through a relay, never straight to the store.
- PC: existing adapters, GSI for CS2 live, demo extraction after, AMXX logs on CSTL/community servers for 1.6.

Trust labels, because a browser client can lie: every result carries verification_level: server_verified (CSTL server logs), demo_verified (parsed demo), client_reported (web or Dreamcast self-report). Leaderboards and coaching can weight them differently. Never present client_reported as proven.

Privacy: tracking is opt-in, public profile pages are opt-in separately, guest play works with tracking off, no hidden info ever, no injection, no memory reads. Same rails as Run It Back.

## Hook design (extends src/hooks.py)
Existing hooks stay: gsi.payload, round.flagged, demo.death, scenario.created, scenario.ranked, drill.generated, drill.result, stats.writeback.

New hooks for this design:
- website.play.clicked: player clicked the play card on /cstl. Payload: page, referrer class, guest or tag.
- website.session.started: web build booted. Payload: build_version, input_type (keyboard_mouse, gamepad, touch).
- dreamcast.session.started: hardware CDI CSTL module booted. Payload: build_version, scenario_pack_id.
- dreamcast.result.exported: VMU result or claim code produced. Payload: result_hash, claim_method (vmu, claim_code, bba_relay).
- stats.feed.received: website API accepted a result from any surface. Payload: source_surface (web, dreamcast, pc_16, pc_source, pc_cs2), verification_level.
- stats.feed.claimed: guest or claim-code results merged into a CSDOGTAG. Payload: tag_id, merged_count.
- profile.updated: CSDOGTAG profile changed, Queue Coach can pick the next weakest scenario. Payload: tag_id, weakest_scenario_id.

Shared payload fields on drill.result and stats.feed.received: schema (cstl.run_it_back.result/1), session_id, scenario_id, map, wins, losses, win_target, source_surface, build_version, input_type, consent_level (off, guest, tag), verification_level, timestamp. cstl_tag_id only when signed in or claimed, never guessed.

Flow: website.play.clicked -> website.session.started -> drill.generated -> drill.result -> stats.feed.received -> stats.writeback -> profile.updated. Hardware: dreamcast.session.started -> drill.result -> dreamcast.result.exported -> stats.feed.claimed -> stats.writeback -> profile.updated.

## Foot traffic and SEO, honest answer
Yes, this can lift FrogHouse Records in search, but not by raw traffic alone. Google does not rank a site higher just because visits went up. What actually helps, and what a playable CSTL creates:

- Branded searches: people hear about CSTL, search FrogHouse Records and CSTL by name. That is a real signal and it compounds.
- Backlinks: forums, Discord, Reddit, YouTube descriptions, Dreamcast and Counter-Strike communities linking to a thing you can click and play. Links from relevant sites are still a core ranking input.
- Engaged, returning visitors: a drill you replay beats a page you bounce off. Return visits build the audience that later finds the music and the store.
- Indexable pages: each public drill, map, scenario, and opt-in player profile can be its own page with a clean URL, title, and description. A playable game plus hundreds of useful pages is a link magnet; a single game canvas alone is not.
- Shareable result cards: "I ran it back and won the angle 5 times" with a canonical link back to /cstl. Every share is a door.

What does not help: fake traffic, bought visits, or stuffing the store pages with game keywords. Keep CSTL pages about CSTL, artist pages about the artist, store about the store, and let the hub link them. Measure it in Search Console: branded queries, referring domains, pages indexed, returning visitors. No SEO boost is promised; the mechanism above is the real one.

Funnel rule stays: every post lands somewhere Elisha owns. Play free on /cstl, claim a tag, profile shows progress, merch and music are one click away, never a wall in front of the drill.

## Build slices, in order
0. This note and hook spec. Done Dec 20, 2026.
1. /cstl play card plus event logging stub (website.play.clicked, website.session.started) so demand is measured before the build exists.
2. ClockSrc WASM hello drill: one original training room, one scenario, drill.result firing in the browser.
3. Stats API plus guest-to-tag claim, verification labels enforced server side.
4. Dreamcast VMU export and claim code path, once ClockSrc CDI hardware boot is unblocked.
5. Public drill/scenario/profile pages with sitemap, then share cards.

## Honest limits
ClockSrc CDI hardware boot is still blocked, so hardware tracking is design-ready, not booted proof. No web build exists yet. No subdomain, hosting, or API is set up. Valve approval for the mod is not obtained and this web route must stay original-assets-only regardless. Human test of the PC mod still comes first.
