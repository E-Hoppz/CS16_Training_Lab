# CSDOGTAG tracker backend + frontend, local slice, Dec 21 2026

One identity across CS 1.6, Source, and CS2, per
`../froghouserecords-games/csdogtag-plan.md` and `steam-tracker-spec.md`.
Original code, MIT, no Valve assets, Python 3 stdlib only (no installs,
no spending). This is the local backend only: nothing deployed, Shopify
live theme untouched, no DNS changed, no Steam API key used.

## What works now

- Ingest API: `POST /api/v1/ingest` (single event or `{"events": [...]}`,
  max 500, per-event errors, partial success = HTTP 207) and
  `POST /api/v1/import/jsonl` (raw JSONL body).
- Two input shapes, one canonical session (`src/schema.py`,
  `schema/telemetry-v1.schema.json`):
  - Canonical v1: `schema_version`, `event_id`, `steam_id64`,
    `source_surface`, `verification_level` (server_verified /
    demo_verified / client_reported, matching Run It Back hook payloads),
    `public_opt_in`, `game`, `mode`, `map`, `dur_s`, `metrics{...}`.
  - Legacy `cstl_gamemodes.jsonl` flat lines exactly as
    `cstl_gamemodes.sma` `end_session()` writes them (mode, map, steamid,
    dur_s, kills... util_best_delay_s). STEAM_x:y:z and [U:1:n] convert to
    SteamID64. Legacy lines carry no consent, so they land private and
    `server_reported_unverified` until the player opts in.
- Validation: metric whitelist, range checks, accurate_shots <= shots,
  slug/map/id formats, 1 MB body cap. Unknown fields are rejected, never
  silently stored.
- SQLite store (`src/store.py`): players + sessions, `event_id` primary
  key so re-imports dedupe instead of double-counting. Legacy lines get a
  deterministic hash id (caveat: two genuinely identical legacy sessions
  collapse into one; producers should send real `event_id`s).
- Read API: `GET /healthz`, `GET /api/v1/modes`,
  `GET /api/v1/profile/<steam_id64>` (totals, K/D, accuracy, by mode/map/
  game, recent 20), `GET /api/v1/leaderboard?metric=kills|kd|accuracy_pct|
  clutch_wins|util_score|best_chain|trades|sessions|deaths&mode=&limit=&
  min_sessions=`.
- Privacy baked in: profiles and leaderboards expose opted-in players
  only; a private profile returns the same 404 as an unknown one (no
  enumeration), byte-identical for unauthenticated probing; ingest can
  grant opt-in but never silently revoke it.
- Sign-in stub (added Dec 21, design in `STEAM-OPENID.md`): real Steam
  OpenID 2.0 verification is designed exactly (checkid_setup redirect,
  claimed_id, server-side check_authentication POST) but NOT built;
  `/auth/steam/callback` answers 501 and creates no session. What runs
  today is a local MOCK sign-in (`CSDOGTAG_MOCK_AUTH=1`, off by default,
  labelled MOCK on every screen, startup refuses mock plus a production
  flag) with opaque server-side sessions (hashed token in SQLite,
  HMAC-signed HttpOnly SameSite=Lax cookie, Secure in production,
  secret from env only), per-session CSRF tokens, and working
  opt-in / opt-out / delete-my-data routes behind it: account forms act
  on the session's own SteamID64 only, API routes 403 on a mismatched
  session, 401 unauthenticated when a sign-in path exists, 501 when
  none does. Opt-in requires confirming not a child (children get no
  public ranking; Steam proves no age, no birthdate is collected).
  Delete removes player, game sessions, and sign-in sessions in one
  transaction.
- Auth stub: set `CSDOGTAG_INGEST_TOKEN` and ingest/import require
  `Authorization: Bearer <token>`. Unset = open ingest with an
  `X-CSDOGTAG-Warning` header, local dev only. No secrets in code;
  `.env.example` lists names only.
- Frontend (added Dec 21, `src/web.py`, server-rendered, inline CSS,
  no JS/external assets, strict CSP, `noindex` until launch approval):
  `GET /` home with public-only counts and recent public sessions,
  `/leaderboard?metric=&mode=` with filters and empty state,
  `/profile/<steam_id64>`, `/session/<event_id>` drill/session detail,
  `/privacy` opt-in copy, `/login`, `/account` (opt-in/opt-out/delete
  forms, mock-labelled locally), `/hooks-preview` anonymized real hooks
  aggregates. JSON index moved to `/api` (`/` still answers JSON for
  `Accept: application/json`). Private profile/session pages are
  byte-identical to unknown ones. All store values HTML-escaped.
  `CSDOGTAG_SITE_LABEL` puts an honesty banner on every page for local
  previews; sample players are named SAMPLE_* in the data itself.
- Real hooks data, honestly labeled: `src/hooks_summary.py` turns a
  raw `cstl_hooks.jsonl` + session line into anonymized aggregates
  (names/SteamIDs/positions stripped). Bundled
  `examples/hooks_run5_summary.json` is the real Dec 21 run 5:
  1326 lines, 0 bad, automated, NOT human tested, human session
  private by default. `/hooks-preview` shows those counts only.
- Demo seed: `python3 -m src.seed_demo <db> [hooks_session.jsonl]`
  imports the synthetic sample plus an optional real hooks session
  (which lands private and invisible, proving the default). Refuses
  to overwrite an existing DB without `--force`.
- Deployment package notes in `DEPLOY.md` + `Procfile`; still NOT
  deployed, gates below unchanged.

## Run it

```
python3 -m src.seed_demo /tmp/csdogtag-demo.sqlite3 \
  ../cstl-hooks-stats-dec21/results/install-dec21/cstl_hooks_session_run5_actual.jsonl
CSDOGTAG_DB=/tmp/csdogtag-demo.sqlite3 \
CSDOGTAG_SITE_LABEL='LOCAL PREVIEW - SAMPLE DATA, NOT PUBLIC STATS' \
CSDOGTAG_MOCK_AUTH=1 \
python3 -m src.app                                            # 127.0.0.1:8765
python3 -m unittest discover -s tests -v                      # 42 tests
```

Sample data is synthetic (SAMPLE_PLAYER_ONE/TWO/PRIVATE). The sample
SteamID64s are arithmetic placeholders, not verified people; purge the
demo database before any real use. The real hooks session seeded above
imports private (players 4, sessions 7, public_players 2,
public_sessions 5) and appears on no public page. Proof: backend
`tests/proof-output.txt`, frontend `tests/frontend-test-output.txt`,
rendered page snapshots in `preview/*.html` (no headless screenshot
taken in this slice; snapshots are the exact HTML served).

## Honest limits

- Identity is unverified: the SteamID64 in a payload is trusted as-is,
  and the mock sign-in accepts any typed SteamID64. Anyone local could
  post stats as anyone or mock-sign-in as anyone. Fine locally, not
  fine public. Real Steam OpenID verification (designed, not built)
  plus per-player signed ingest tokens fix this. Mock auth must never
  be enabled on a host another person can reach.
- `cstl_gamemodes.jsonl` file write on the real server is still unverified
  (AMXX `log_to_file`); the adapter is built from the .sma format string,
  not from a captured real file. First real file is the verification.
- No Steam Web API calls, no ELO/rank, no demo parsing, no Queue
  Coach feed yet. Frontend exists but has had no human visual review
  yet (snapshots only). Opt-in/opt-out/delete buttons work locally
  behind the mock sign-in only; the privacy page says plainly that
  real Steam sign-in is not live yet. Hosting prices are researched in
  `HOSTING-REPORT-dec21.md` (report only, nothing bought). SQLite is
  fine for one small server; Postgres is the plan's call if it grows.

## Deploy gates, in order, none done yet

1. Human verification first: one real `cstl_gamemodes.jsonl` from Sam's PC
   imported clean, and Elisha eyeballs his own profile numbers.
2. Hosting choice + spending approval: pick where this runs (small VPS,
   Fly/Railway/Render-class host, or home server behind Tailscale for a
   private beta). Any paid tier needs Elisha's explicit approval with the
   monthly number named. Shopify cannot host this; froghouserecords.com/
   cstl stays the front door and links out.
3. Subdomain DNS: e.g. `tracker.froghouserecords.com` A/AAAA or CNAME to
   the chosen host, plus HTTPS (host-managed cert or Caddy/Let's Encrypt).
   DNS change is Elisha-approved, done in the registrar/Shopify domains
   panel, never guessed.
4. Steam Web API key: Elisha generates it on his own Steam account and
   enters it through secure entry / host secret store. Never in chat,
   never in this repo, never in a file here. Used server-side only for
   GetPlayerSummaries, GetOwnedGames (CS 1.6 app 10 ownership),
   GetUserStatsForGame.
5. Real Steam OpenID verification built to `STEAM-OPENID.md` so a
   player proves they own the SteamID64 before opt-in, display name,
   or delete actions unlock for real users (today: mock local stub
   only, callback 501); per-player signed ingest tokens replace the
   single shared ingest token; children get no public ranking (plan
   rule, confirmation enforced in code) and public stats stay opt-in
   with the working delete-my-data button before any public
   leaderboard.
6. Privacy pass before public: `/privacy` draft now exists (what is
   stored, private default, no chat content, opt-in/out, delete path,
   children unranked, mock-versus-real sign-in stated honestly). Still
   owed before public: retention period decided from the options in
   `STEAM-OPENID.md` and written there (page marks it decision
   pending), child-report path written there, and real sign-in from
   gate 5.
7. Only then: link the Shopify /cstl portal button to the live tracker,
   per-batch approval, and announce nothing until a real session from a
   real server shows on a real profile.
