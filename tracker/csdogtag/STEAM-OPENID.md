# Steam OpenID sign-in design for CSDOGTAG (Dec 21, 2026)

Status: design plus local mock stub. Real Steam verification is NOT
built, NOT live, and makes no network calls in this codebase. Nothing
here needs a Steam API key to sign in; a key is a separate later gate
for profile lookups (display name, avatar, game ownership), entered by
Elisha through secure entry, never in chat, never in this repo.

What exists in code today, behind this design:

- `src/auth.py`: opaque server-side sessions, HMAC-signed cookie,
  per-session CSRF token, mock sign-in gate, production refusal.
- `POST /login/mock`: local mock sign-in, only when
  `CSDOGTAG_MOCK_AUTH=1`, labelled MOCK on every screen it touches.
  Refuses to start if a production flag is also set.
- `GET /login`, `GET /account`, `POST /account/opt-in`,
  `POST /account/opt-out`, `POST /account/delete`, `POST /logout`,
  `GET /api/v1/me`, and session-gated
  `POST /api/v1/profile/<steam_id64>/opt-in|opt-out` plus
  `DELETE /api/v1/profile/<steam_id64>`.
- `GET /auth/steam/callback`: answers 501. It creates no session, ever,
  until the real verification below is implemented and approved.

## The real flow, exact steps to implement

Steam sign-in for third-party websites is OpenID 2.0 ("Sign in through
Steam"). It is not OAuth 2.0 and not OpenID Connect, so no OAuth
library talks to it directly. The whole protocol is two redirects and
one server-to-server POST, which is why stdlib-only stays possible.

1. Player clicks "Sign in through Steam" on `/login`. The server
   generates a random per-attempt nonce, stores it server-side (or in a
   short-lived signed cookie) with a 10 minute expiry, and redirects
   the browser to the Steam OpenID endpoint:

   ```
   https://steamcommunity.com/openid/login
     ?openid.ns=http://specs.openid.net/auth/2.0
     &openid.mode=checkid_setup
     &openid.claimed_id=http://specs.openid.net/auth/2.0/identifier_select
     &openid.identity=http://specs.openid.net/auth/2.0/identifier_select
     &openid.realm=https://tracker.froghouserecords.com
     &openid.return_to=https://tracker.froghouserecords.com/auth/steam/callback?nonce=<random>
   ```

   `openid.realm` is the site origin Steam shows the player.
   `openid.return_to` must sit under the realm. Both must be the real
   HTTPS origin in production, never a Host header value, so a forged
   Host cannot steer the callback. The nonce inside `return_to` binds
   the callback to this attempt because Steam signs `return_to`.

2. The player signs in on steamcommunity.com itself. Their Steam
   password and Steam Guard never touch CSDOGTAG. There is no password
   field on our site, ever; a password field on our domain would be a
   phishing page by definition.

3. Steam redirects the browser back to `openid.return_to` with query
   parameters including `openid.mode=id_res`, `openid.op_endpoint`,
   `openid.claimed_id`, `openid.identity`, `openid.return_to`,
   `openid.response_nonce`, `openid.assoc_handle`, `openid.signed`,
   and `openid.sig`. The claimed ID has the exact form:

   ```
   https://steamcommunity.com/openid/id/<steamid64>
   ```

   At this point nothing is trusted yet. Anyone can type that URL by
   hand with anyone else's SteamID64 in it.

4. Local checks before any network call, all must pass or the attempt
   dies with a generic failure page and no session:

   - `openid.mode` is exactly `id_res`.
   - `openid.op_endpoint` is exactly
     `https://steamcommunity.com/openid/login`. Any other endpoint is
     rejected outright, even if it looks similar.
   - `openid.claimed_id` matches
     `^https://steamcommunity\.com/openid/id/(7656119\d{10})$` and
     `openid.identity` equals the claimed ID.
   - `openid.return_to` equals the exact callback URL we sent,
     including the nonce, and that nonce is unconsumed and unexpired.
     Consume it either way so a callback cannot be replayed.
   - `openid.response_nonce` is fresh (Steam timestamps it) and has
     not been seen before; store seen nonces briefly if needed.
   - The fields named in `openid.signed` include at least
     `op_endpoint`, `claimed_id`, `identity`, `return_to`, and
     `response_nonce`.

5. Server-side verification, the step that makes it real: POST every
   received `openid.*` parameter back to
   `https://steamcommunity.com/openid/login`, unchanged except
   `openid.mode` replaced with `check_authentication`. This is a
   direct server-to-server HTTPS POST with a short timeout (5 seconds)
   and no redirect following to other hosts. Steam answers a tiny
   key-value body. Only an exact `is_valid:true` line accepts the
   assertion. Anything else, including a timeout or a malformed body,
   fails closed: no session, generic error, no detail leaked about
   which check failed.

6. Only after `is_valid:true`: extract the SteamID64 from the claimed
   ID, create a server-side session exactly like the mock path does
   today (`auth.issue(store, steam_id64, method="steam_openid")`), set
   the cookie, and redirect to `/account`. Sign-in alone creates no
   player row and changes no privacy setting. A first-time player who
   does nothing stays unlisted.

Tests for the real implementation must stub the verification POST with
a local fake transport. No test may call Steam, and no Steam API key
is needed for any of this: OpenID sign-in needs no key at all. A key
only enters later, server-side, for GetPlayerSummaries and friends,
under its own gate in README/DEPLOY.

## What sign-in proves and does not prove

Proves: the person at the browser controlled that Steam account at
sign-in time, as confirmed by Steam itself in step 5. That is enough
to let them flip their own opt-in, opt-out, and delete-my-data, and
nothing else needs trusting.

Does not prove:

- Age. Steam returns no birthdate and no age signal. See the children
  rule below; never ask for a date of birth to fill this gap.
- Real-world identity, name, email, or location. OpenID returns the
  SteamID64 and nothing else. Display name and avatar, if shown later,
  come from the Steam Web API under its own gate, and a player can
  change them at will, so they are labels, not identity.
- That past ingested sessions really came from that player. Ingest
  identity is still the SteamID64 in the payload until per-player
  signed ingest tokens land. Sign-in proves account control now; it
  does not retroactively verify telemetry. Verification levels on
  sessions keep saying how each session was reported.
- Game ownership. Owning CS 1.6 (app 10) is a Web API question
  (GetOwnedGames), not an OpenID answer.
- Ongoing control. A session lasts 7 days; a stolen cookie is a stolen
  session until expiry, logout, or delete. That is why the cookie
  flags and server-side revocation below matter.

## Session cookie design (implemented in src/auth.py)

- Opaque token: 32 random bytes, URL-safe. The database stores only
  the SHA-256 hash (`auth_sessions.token_hash`), so a leaked database
  or backup does not contain usable sessions.
- Cookie value is `token.hmac_sha256(token)` signed with
  `CSDOGTAG_SESSION_SECRET`. The signature is verified before any
  database lookup, so forged cookies cost no query.
- The secret comes from the environment / host secret store only.
  Never in this repo, never in chat, never in a file here. Production
  mode refuses to start without it. Local mock mode without it uses an
  ephemeral per-process secret, so sessions die on restart, which is
  the safe failure direction.
- Cookie flags: `HttpOnly` (no script access; there is no JS anyway),
  `SameSite=Lax`, `Path=/`, `Max-Age` 7 days absolute expiry, and
  `Secure` always in production (plain-HTTP local preview omits it or
  the cookie would never come back; `CSDOGTAG_COOKIE_SECURE=1` forces
  it anywhere HTTPS exists). `SameSite=Lax` rather than `Strict`
  because the Steam callback is a cross-site top-level GET redirect
  and the session cookie must survive normal navigation; POST
  protection does not rely on SameSite, see CSRF below.
- Logout and delete-my-data delete the server-side session row, so
  the cookie dies immediately even if copied. Expired rows are deleted
  on sight.
- Account, login, and `/api/v1/me` responses carry
  `Cache-Control: no-store`. The strict CSP, `nosniff`, and
  `no-referrer` headers from the frontend slice are preserved on every
  new page and API response.

## CSRF protection for opt-in, opt-out, delete, logout

Every state-changing cookie-authenticated POST requires a per-session
CSRF token: `HMAC(secret, "csrf:" + token)`, derived, never stored,
compared with `hmac.compare_digest`. Browser forms carry it as a
hidden field; API clients send `X-CSRF-Token` (obtainable from
`/api/v1/me` or the account page; cross-origin pages cannot read it
because no CORS headers are ever sent). Missing or wrong token: 403,
nothing changes. This is defence in depth on top of `SameSite=Lax`,
not a substitute for it. The operator admin-token path, when set, is
bearer-authenticated and not cookie-based, so it is not CSRF-exposed;
it should stay unset in normal operation.

Ownership rule on top of CSRF: account form routes have no target
parameter at all, they act on the session's own SteamID64 only. API
routes take a target in the URL and return 403 when it differs from
the session's SteamID64, before any CSRF or existence check that could
leak state. Unauthenticated calls return 401 when a sign-in path
exists, and 501 when none does (mock off, real OpenID not live), so
the gate state is honest rather than pretending auth exists.

Probing rule, unchanged from the frontend slice: for unauthenticated
requests, a private profile and an unknown profile return
byte-identical 404 pages and identical JSON. Signing in does not
unlock anyone else's private data; there is no route that shows a
private profile to a different player.

## Children excluded from public ranking

Plan rule: children get no public ranking. Steam sign-in cannot check
age, so the design is honest about the mechanism instead of pretending
a check exists:

- Opt-in requires an explicit confirmation: "I confirm I am not a
  child and I want my stats public." The form checkbox and the API
  `adult_confirmed: true` field enforce it; without it, opt-in is
  refused and nothing changes. Opt-out and delete never require it;
  leaving is always easier than joining.
- No date of birth is ever collected. Collecting children's birthdates
  to enforce a no-children rule would create the exact sensitive data
  the rule exists to avoid.
- A profile reported as a child's comes off public ranking by operator
  action (opt-out or delete) and the report path must be written on
  `/privacy` before public launch.
- Leaderboard and profile copy already state the rule where players
  see it, not only in this doc.

## Privacy, retention options, delete semantics

Retention is still an open decision (the privacy page says decision
pending) and must be settled before public launch. Options to choose
from, with the tradeoffs stated plainly:

1. Keep private sessions until the player deletes them. Simplest, best
   personal history, worst data-hoarding posture. Only defensible with
   the working delete button and a clear policy line.
2. Auto-delete private sessions after a fixed window (for example 12
   months) unless the player opted in. Bounds the private pile, but a
   returning player's old history silently vanishes; needs a warning
   on the account page before it bites.
3. Auto-delete everything, public included, after a longer window
   (for example 24 months) of no sign-in. Cleanest minimisation,
   harshest on long-term records and leaderboard history.
4. Store only aggregates after a window, dropping per-session rows.
   Keeps totals, loses drill-level history, most code.

Whichever is chosen: the number goes on `/privacy` in plain words,
the deletion job is tested like any other route, backups age out on
the same clock, and sign-in session rows already expire in 7 days
regardless.

Delete-my-data semantics (implemented): one transaction deletes the
player row, every game session, and every sign-in session for that
SteamID64, clears the cookie, and reports the counts. It is immediate
and cannot be undone; there is no soft-delete, no trash can, no
retained tombstone with the SteamID64 in it. After deletion the
profile answers exactly like a player who never existed. If a server
later reports a new session for that SteamID64, it lands private by
default like everyone else; delete is not a blocklist, and the privacy
page says so. Backups are the one honest caveat: a deleted player can
exist in an older backup until that backup ages out, which is why the
retention decision above must cover backups too.

## Mock stub rules (implemented, do not loosen)

- Off by default. On only with `CSDOGTAG_MOCK_AUTH=1`.
- Production flag (`CSDOGTAG_ENV=production` or
  `CSDOGTAG_PRODUCTION=1`) plus mock auth refuses startup. There is no
  override and no warning-only mode.
- Every mock surface says MOCK: nav link, login page, account page,
  privacy page, `/api/v1/me` (`"mock": true`), and the startup line.
- The mock accepts any well-formed SteamID64 and proves nothing. It
  exists so opt-in, opt-out, delete, CSRF, and ownership can be tested
  end to end before real verification is approved. It must never be
  enabled on any host another person can reach.

## Remaining gates before real sign-in goes live

1. Elisha approves building real verification (this doc is the spec).
2. Hosting and HTTPS exist, so realm and return_to are a real origin.
3. Callback implemented exactly as above, with stubbed-transport tests
   covering forged claimed_id, wrong op_endpoint, replayed nonce,
   `is_valid:false`, and timeout, all failing closed.
4. Rate limiting on `/login` and the callback, and generic failure
   pages that do not say which check failed.
5. Retention decision written on `/privacy`, child-report path added.
6. Only then: mock stays off in production, `noindex` removal and the
   portal link still wait for their own launch approval.
