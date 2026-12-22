# CSDOGTAG deployment package notes (NOT deployed)

Status Dec 21 2026: local only. Nothing in this file has been run
against a real host. No hosting bought, no DNS changed, no Steam key
created, Shopify untouched. Each gate below needs Elisha's explicit
approval before it moves, in order.

## What ships

One Python 3 stdlib process, zero dependencies to install:

- `src/app.py` HTTP API + HTML frontend routes
- `src/auth.py` sign-in sessions + mock local sign-in stub
  (real Steam OpenID designed in `STEAM-OPENID.md`, not built)
- `HOSTING-REPORT-dec21.md` priced hosting options, report only
- `src/web.py` server-rendered pages (inline CSS, no JS, no external
  assets, strict CSP, `noindex` until public launch is approved)
- `src/store.py` SQLite, `src/schema.py` validation
- `src/hooks_summary.py`, `src/seed_demo.py`, `src/import_jsonl.py`
- `examples/hooks_run5_summary.json` anonymized real hooks aggregates
  (safe to ship: no names, no SteamIDs, no positions)
- `examples/sample_telemetry.jsonl` synthetic; do NOT seed production
  with it. Purge any demo database before real use.

## Start command

Local preview with sample data and honest banner:

```
python3 -m src.seed_demo /tmp/csdogtag-demo.sqlite3 \
  ../cstl-hooks-stats-dec21/results/install-dec21/cstl_hooks_session_run5_actual.jsonl
CSDOGTAG_DB=/tmp/csdogtag-demo.sqlite3 \
CSDOGTAG_SITE_LABEL='LOCAL PREVIEW - SAMPLE DATA, NOT PUBLIC STATS' \
python3 -m src.app        # http://127.0.0.1:8765
```

Production shape (after gates): `Procfile` runs `python3 -m src.app`.
Bind `CSDOGTAG_HOST=0.0.0.0` behind the host's HTTPS proxy, or keep
127.0.0.1 behind Caddy/nginx on a VPS. SQLite file must live on a
persistent volume with backups; ephemeral disks lose every session.

## Environment variables

Names only here and in `.env.example`. Values go in the host secret
store, never in this repo, never in chat.

| Name | Required | Meaning |
|---|---|---|
| `CSDOGTAG_HOST` | host-dependent | Bind address, default 127.0.0.1 |
| `CSDOGTAG_PORT` or `PORT` | host-dependent | Port, default 8765 |
| `CSDOGTAG_DB` | yes in prod | SQLite path on persistent volume |
| `CSDOGTAG_INGEST_TOKEN` | yes in prod | Bearer token for ingest/import; unset = open, local dev only |
| `CSDOGTAG_ADMIN_TOKEN` | leave unset | Operator override for opt-in/delete; player path is sign-in session + CSRF |
| `CSDOGTAG_MOCK_AUTH` | local only | `=1` enables MOCK sign-in (typed SteamID64, proves nothing). Never on a reachable host |
| `CSDOGTAG_ENV` / `CSDOGTAG_PRODUCTION` | yes in prod | `production` / `=1`: refuses mock auth, requires session secret, forces Secure cookies |
| `CSDOGTAG_SESSION_SECRET` | yes in prod | Cookie signing secret, host secret store only; unset locally = ephemeral |
| `CSDOGTAG_COOKIE_SECURE` | optional | `=1` forces Secure cookies outside production |
| `CSDOGTAG_SITE_LABEL` | preview only | Banner text; must be unset (or a true label) in production |
| `CSDOGTAG_HOOKS_SUMMARY` | optional | Override path to anonymized hooks summary JSON |
| `STEAM_WEB_API_KEY` | gate, not read yet | Future server-side Steam Web API calls only |

## Gates Elisha must approve, in order

1. Human verification: Elisha eyeballs a real profile from a real
   session and the hooks zone walk (`.hookspos`) before anything
   public. Automated PASS is not human tested.
2. Hosting + spending: choose host (small VPS, Fly/Railway/Render
   class, or home server behind Tailscale for a private beta) and
   approve the exact monthly number. Shopify cannot host this;
   froghouserecords.com/cstl stays the front door and links out.
3. Subdomain DNS + HTTPS: e.g. tracker.froghouserecords.com to the
   chosen host, host-managed cert or Caddy/Let's Encrypt. DNS change
   is done by Elisha in the registrar/Shopify domains panel.
4. Steam Web API key: Elisha generates it on his own Steam account
   and enters it through secure entry / host secret store. Never in
   chat, never in a file here. Server-side only.
5. Real Steam OpenID verification (spec: `STEAM-OPENID.md`; today a
   local mock stub only, callback 501, mock refuses production)
   before opt-in/delete unlock for real users, per-player signed
   ingest tokens replacing the shared token, and children excluded
   from public ranking.
6. Privacy final pass: retention period decided and written on
   /privacy (currently marked decision pending), delete-my-data
   working, then remove `noindex` only with launch approval.
7. Portal link: point the Shopify /cstl button at the live tracker,
   per-batch approval, announce nothing until a real session from a
   real server shows on a real opted-in profile.

## Pre-deploy checklist for whoever deploys

- Fresh empty DB, no sample seed, `CSDOGTAG_SITE_LABEL` unset,
  `CSDOGTAG_MOCK_AUTH` unset, `CSDOGTAG_ENV=production` set, and
  `CSDOGTAG_SESSION_SECRET` in the secret store (startup refuses
  mock+production and production without the secret; verify both).
- `CSDOGTAG_INGEST_TOKEN` set in secret store; verify open-ingest
  warning header is gone and unauthenticated ingest returns 401.
- `python3 -m unittest discover -s tests -v` green on the host image.
- HTTPS on, HTTP redirects, backups of the SQLite file scheduled.
- /privacy retention text final; /hooks-preview provenance still true.
