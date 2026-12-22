"""CSDOGTAG tracker HTTP API (local stub). Stdlib only, MIT, original code.

Run:  python3 -m src.app            # 127.0.0.1:8765, db ./csdogtag.sqlite3
Env (names only in .env.example; values never committed):
  CSDOGTAG_HOST, CSDOGTAG_PORT, CSDOGTAG_DB
  CSDOGTAG_INGEST_TOKEN  if set, POST ingest/import require Bearer token.
                         If unset, ingest is open: LOCAL DEV ONLY.
  CSDOGTAG_ADMIN_TOKEN   operator override for DELETE profile + opt-in
                         changes. Leave unset in normal operation; the
                         player path is sign-in session + CSRF below.
  CSDOGTAG_SITE_LABEL    if set, banner on every HTML page (local preview
                         honesty, e.g. "LOCAL PREVIEW - SAMPLE DATA").
  CSDOGTAG_HOOKS_SUMMARY path to anonymized hooks summary JSON for
                         /hooks-preview (default examples/...).
  CSDOGTAG_MOCK_AUTH=1   LOCAL DEV ONLY mock sign-in (typed SteamID64,
                         proves nothing, labelled MOCK everywhere).
                         Disabled by default.
  CSDOGTAG_ENV=production (or CSDOGTAG_PRODUCTION=1)
                         Production label. Refuses to start with mock
                         auth on, requires CSDOGTAG_SESSION_SECRET, and
                         forces Secure session cookies.
  CSDOGTAG_SESSION_SECRET  session cookie signing secret, host secret
                         store only, never in this repo. Unset locally =
                         ephemeral per-process secret (mock mode).
  CSDOGTAG_COOKIE_SECURE=1 force Secure cookies outside production.

HTML frontend (src/web.py, server-rendered, no JS/external assets):
  GET /  /leaderboard  /profile/<steam_id64>  /session/<event_id>
  GET /privacy  /hooks-preview  /login  /account
  JSON index moved to GET /api
  (GET / still answers JSON when Accept: application/json).

Sign-in today: mock local stub only (src/auth.py, STEAM-OPENID.md).
Real Steam OpenID verification and Steam Web API calls are NOT built;
no network calls to Steam happen anywhere here. Ingest identity is
still the SteamID64 in the payload, unverified. Those remain deploy
gates, see README.
"""
import hashlib
import json
import os
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from . import web
from .auth import AuthConfig, COOKIE_NAME
from .schema import (validate_event, steam_id_to_64, ValidationError,
                     KNOWN_MODES)
from .store import Store, LEADERBOARD_METRICS

MAX_BODY = 1_000_000
MAX_BATCH = 500
DEFAULT_HOOKS_SUMMARY = os.path.join(
    os.path.dirname(__file__), "..", "examples",
    "hooks_run5_summary.json")


def _load_hooks_summary(path):
    if not path:
        return None
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def make_handler(store, ingest_token=None, admin_token=None,
                 site_label=None, hooks_summary_path=DEFAULT_HOOKS_SUMMARY,
                 mock_auth=False, production=False, session_secret=None,
                 cookie_secure=None):
    # Raises ValueError on mock+production or production without a
    # session secret: fail closed at startup, never serve that combo.
    auth = AuthConfig(mock_auth=mock_auth, production=production,
                      session_secret=session_secret,
                      cookie_secure=cookie_secure)

    class Handler(BaseHTTPRequestHandler):
        server_version = "CSDOGTAG-local/0.1"

        def log_message(self, fmt, *args):  # quiet; no payload logging
            pass

        # -- helpers -----------------------------------------------------
        def _send(self, code, obj, extra_headers=()):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for name, value in extra_headers:
                self.send_header(name, value)
            if ingest_token is None:
                self.send_header("X-CSDOGTAG-Warning",
                                 "ingest-open-local-dev-only")
            self.end_headers()
            self.wfile.write(body)

        def _send_html(self, code, text, extra_headers=()):
            body = text.encode()
            self.send_response(code)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            # Inline CSS only; no scripts, images, fonts, or framing.
            self.send_header(
                "Content-Security-Policy",
                "default-src 'none'; style-src 'unsafe-inline'; "
                "base-uri 'none'; form-action 'self'; "
                "frame-ancestors 'none'")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            for name, value in extra_headers:
                self.send_header(name, value)
            if ingest_token is None:
                self.send_header("X-CSDOGTAG-Warning",
                                 "ingest-open-local-dev-only")
            self.end_headers()
            self.wfile.write(body)

        def _redirect(self, location, extra_headers=()):
            self._send_html(
                303,
                web.message_page(
                    "Redirecting", "Redirecting",
                    "Continue to the next page.", site_label,
                    mock_auth=auth.mock_auth),
                extra_headers=(("Location", location),) +
                tuple(extra_headers))

        # -- sign-in session ---------------------------------------------
        def _session(self):
            raw = self.headers.get("Cookie") or ""
            try:
                jar = SimpleCookie(raw)
            except Exception:
                return None
            morsel = jar.get(COOKIE_NAME)
            if morsel is None:
                return None
            return auth.resolve(store, morsel.value)

        def _auth_id(self, session):
            return session["steam_id64"] if session else None

        def _form(self):
            body = self._body()
            parsed = parse_qs(body.decode("utf-8", "replace"))
            return {k: v[0] for k, v in parsed.items()}

        def _csrf_ok(self, session, form=None, payload=None):
            supplied = (self.headers.get("X-CSRF-Token")
                        or (form or {}).get("csrf_token")
                        or (payload or {}).get("csrf_token"))
            return auth.valid_csrf(session["token"], supplied)

        def _body(self):
            n = int(self.headers.get("Content-Length") or 0)
            if n <= 0 or n > MAX_BODY:
                raise ValidationError(f"body must be 1..{MAX_BODY} bytes")
            return self.rfile.read(n)

        def _authed(self, token):
            return token and self.headers.get("Authorization") == \
                f"Bearer {token}"

        def _ingest_many(self, events):
            if len(events) > MAX_BATCH:
                raise ValidationError(f"batch exceeds {MAX_BATCH} events")
            results, errors = [], []
            for i, raw in enumerate(events):
                try:
                    ev = validate_event(raw)
                    results.append({"index": i, "event_id": ev["event_id"],
                                    "status": store.ingest(ev)})
                except ValidationError as e:
                    errors.append({"index": i, "error": str(e)})
            code = 200 if not errors else (207 if results else 400)
            self._send(code, {"accepted": results, "errors": errors})

        # -- routes ------------------------------------------------------
        def do_GET(self):
            u = urlparse(self.path)
            q = {k: v[0] for k, v in parse_qs(u.query).items()}
            session = self._session()
            auth_id = self._auth_id(session)
            page_kw = {"auth_id": auth_id, "mock_auth": auth.mock_auth}
            no_store = (("Cache-Control", "no-store"),)
            try:
                if u.path == "/healthz":
                    self._send(200, {"ok": True, **store.stats()})
                elif u.path == "/api/v1/modes":
                    self._send(200, {"modes": sorted(KNOWN_MODES),
                                     "leaderboard_metrics":
                                     sorted(LEADERBOARD_METRICS)})
                elif u.path.startswith("/api/v1/profile/"):
                    sid = u.path.rsplit("/", 1)[1]
                    prof = store.profile(sid, public_only=True)
                    if prof is None:
                        # Same answer for unknown and private: no enumeration.
                        self._send(404, {"error": "profile not public"})
                    else:
                        self._send(200, prof)
                elif u.path == "/api/v1/leaderboard":
                    self._send(200, store.leaderboard(
                        metric=q.get("metric", "kills"),
                        mode=q.get("mode") or None,
                        limit=int(q.get("limit", 25)),
                        min_sessions=int(q.get("min_sessions", 1))))
                elif u.path in ("/", "/api") and (
                        u.path == "/api" or "application/json" in
                        (self.headers.get("Accept") or "")):
                    self._send(200, {
                        "service": "CSDOGTAG tracker (local stub)",
                        "routes": ["GET /healthz", "GET /api/v1/modes",
                                   "GET /api/v1/profile/<steam_id64>",
                                   "GET /api/v1/leaderboard?metric=kills",
                                   "POST /api/v1/ingest",
                                   "POST /api/v1/import/jsonl",
                                   "GET / (HTML home)", "GET /leaderboard",
                                   "GET /profile/<steam_id64>",
                                   "GET /session/<event_id>",
                                   "GET /privacy", "GET /hooks-preview",
                                   "GET /login", "GET /account",
                                   "GET /api/v1/me",
                                   "POST /account/opt-in|opt-out|delete "
                                   "(session + CSRF)",
                                   "POST /api/v1/profile/<steam_id64>/"
                                   "opt-in (session + CSRF)"]})
                elif u.path == "/":
                    self._send_html(200, web.home(
                        store.public_stats(),
                        store.recent_public_sessions(10), site_label,
                        **page_kw))
                elif u.path == "/leaderboard":
                    metric = q.get("metric", "kills")
                    mode = q.get("mode") or None
                    if metric not in LEADERBOARD_METRICS:
                        metric = "kills"
                    if mode is not None and mode not in KNOWN_MODES:
                        mode = None
                    self._send_html(200, web.leaderboard(
                        store.leaderboard(metric=metric, mode=mode),
                        sorted(KNOWN_MODES), metric, mode, site_label,
                        **page_kw))
                elif u.path.startswith("/profile/"):
                    sid = u.path.rsplit("/", 1)[1]
                    prof = store.profile(sid, public_only=True)
                    if prof is None:
                        # Same page for unknown and private.
                        self._send_html(404, web.not_public(
                            site_label, **page_kw))
                    else:
                        self._send_html(200, web.profile(
                            prof, site_label, **page_kw))
                elif u.path.startswith("/session/"):
                    sess = store.session(u.path.rsplit("/", 1)[1],
                                         public_only=True)
                    if sess is None:
                        self._send_html(404, web.not_public(
                            site_label, **page_kw))
                    else:
                        self._send_html(200, web.session_detail(
                            sess, site_label, **page_kw))
                elif u.path == "/privacy":
                    self._send_html(200, web.privacy(site_label, **page_kw))
                elif u.path == "/hooks-preview":
                    self._send_html(200, web.hooks_preview(
                        _load_hooks_summary(hooks_summary_path),
                        site_label, **page_kw))
                elif u.path == "/login":
                    self._send_html(200, web.login(site_label, **page_kw),
                                    extra_headers=no_store)
                elif u.path == "/account":
                    if session is None:
                        return self._redirect("/login")
                    player = store.player(auth_id)
                    prof = store.profile(auth_id, public_only=False)
                    self._send_html(200, web.account(
                        auth_id, player,
                        prof["sessions"] if prof else 0,
                        session["csrf_token"], site_label,
                        mock_auth=auth.mock_auth,
                        method=session["method"],
                        message={"opted-in": "You are public now. "
                                 "Your profile and sessions show on "
                                 "public pages.",
                                 "opted-out": "You are private now. "
                                 "Public pages hide you again."}.get(
                                     q.get("msg"))),
                        extra_headers=no_store)
                elif u.path == "/api/v1/me":
                    if session is None:
                        return self._send(
                            401, {"error": "sign-in required"},
                            extra_headers=no_store)
                    self._send(200, {
                        "steam_id64": auth_id,
                        "auth_method": session["method"],
                        "mock": session["method"] == "mock",
                        "csrf_token": session["csrf_token"],
                        "public_opt_in": bool(
                            (store.player(auth_id) or {}).get(
                                "public_opt_in"))},
                        extra_headers=no_store)
                elif u.path == "/auth/steam/callback":
                    # Real Steam OpenID verification is designed in
                    # STEAM-OPENID.md and deliberately not built yet.
                    # Never trust claimed_id without the server-side
                    # check_authentication POST; until that ships this
                    # route creates no session, ever.
                    self._send(501, {"error":
                        "real Steam sign-in not live yet; see "
                        "STEAM-OPENID.md"}, extra_headers=no_store)
                elif u.path.startswith("/api/"):
                    self._send(404, {"error": "not found"})
                else:
                    self._send_html(404, web.not_found(
                        site_label, **page_kw))
            except (ValueError, ValidationError) as e:
                self._send(400, {"error": str(e)})

        def do_POST(self):
            u = urlparse(self.path)
            try:
                if u.path in ("/api/v1/ingest", "/api/v1/import/jsonl"):
                    if ingest_token and not self._authed(ingest_token):
                        return self._send(401, {"error": "ingest token required"})
                    body = self._body()
                    if u.path.endswith("/jsonl"):
                        events = [json.loads(line) for line in
                                  body.decode().splitlines() if line.strip()]
                    else:
                        payload = json.loads(body)
                        events = payload.get("events", [payload]) \
                            if isinstance(payload, dict) else payload
                        if not isinstance(events, list):
                            raise ValidationError("events must be a list")
                    self._ingest_many(events)
                elif u.path == "/login/mock":
                    if not auth.mock_auth:
                        return self._send(501, {"error":
                            "mock sign-in disabled; real Steam sign-in "
                            "not live yet"})
                    form = self._form()
                    try:
                        sid = steam_id_to_64(form.get("steam_id64", ""))
                    except ValidationError:
                        return self._send_html(400, web.login(
                            site_label, mock_auth=True,
                            error="That is not a valid SteamID64. "
                                  "MOCK sign-in was not created."),
                            extra_headers=(("Cache-Control", "no-store"),))
                    cookie, _csrf = auth.issue(store, sid, method="mock")
                    return self._redirect("/account", extra_headers=(
                        ("Set-Cookie", auth.cookie_header(cookie)),
                        ("Cache-Control", "no-store")))
                elif u.path in ("/account/opt-in", "/account/opt-out",
                                "/account/delete", "/logout"):
                    session = self._session()
                    if session is None:
                        return self._redirect("/login")
                    form = self._form()
                    if not self._csrf_ok(session, form=form):
                        return self._send_html(403, web.message_page(
                            "Forbidden", "Request blocked",
                            "The security token on that form did not "
                            "match your session, so nothing changed. "
                            "Go back to your account page and try "
                            "again.", site_label,
                            auth_id=session["steam_id64"],
                            mock_auth=auth.mock_auth),
                            extra_headers=(("Cache-Control", "no-store"),))
                    sid = session["steam_id64"]  # own id only, no target
                    if u.path == "/logout":
                        store.delete_auth_session(hashlib.sha256(
                            session["token"].encode()).hexdigest())
                        return self._redirect("/", extra_headers=(
                            ("Set-Cookie", auth.clear_cookie_header()),
                            ("Cache-Control", "no-store")))
                    if u.path == "/account/opt-in":
                        if form.get("adult_confirmed") != "yes":
                            return self._send_html(400, web.message_page(
                                "Confirm first", "One confirmation "
                                "missing",
                                "Opting in needs the confirmation that "
                                "you are not a child, because children "
                                "do not get public rankings. Nothing "
                                "changed.", site_label, auth_id=sid,
                                mock_auth=auth.mock_auth),
                                extra_headers=(
                                    ("Cache-Control", "no-store"),))
                        store.ensure_player(sid, True)
                        return self._redirect("/account?msg=opted-in")
                    if u.path == "/account/opt-out":
                        store.set_opt_in(sid, False)
                        return self._redirect("/account?msg=opted-out")
                    # /account/delete
                    if form.get("confirm") != "yes":
                        return self._send_html(400, web.message_page(
                            "Confirm first", "Delete not confirmed",
                            "Deleting needs the confirmation checkbox. "
                            "Nothing was deleted.", site_label,
                            auth_id=sid, mock_auth=auth.mock_auth),
                            extra_headers=(("Cache-Control", "no-store"),))
                    result = store.delete_player(sid)
                    return self._send_html(200, web.message_page(
                        "Deleted", "Your data is deleted",
                        f"Player record deleted: "
                        f"{result['player_deleted']}. Sessions deleted: "
                        f"{result['sessions_deleted']}. Sign-in sessions "
                        f"deleted: {result['auth_sessions_deleted']}. "
                        "Your profile now answers exactly like a player "
                        "who never existed.", site_label,
                        mock_auth=auth.mock_auth),
                        extra_headers=(
                            ("Set-Cookie", auth.clear_cookie_header()),
                            ("Cache-Control", "no-store")))
                elif u.path.startswith("/api/v1/profile/") and \
                        (u.path.endswith("/opt-in") or
                         u.path.endswith("/opt-out")):
                    sid = u.path.split("/")[4]
                    want = u.path.endswith("/opt-in")
                    session = self._session()
                    if session is not None:
                        # Player path: own id only, CSRF required.
                        if session["steam_id64"] != sid:
                            return self._send(403, {"error":
                                "session does not own this profile"})
                        payload = {}
                        if int(self.headers.get("Content-Length") or 0):
                            payload = json.loads(self._body())
                            if not isinstance(payload, dict):
                                raise ValidationError(
                                    "payload must be an object")
                        if not self._csrf_ok(session, payload=payload):
                            return self._send(403, {"error":
                                "CSRF token required"})
                        if want and payload.get("adult_confirmed") \
                                is not True:
                            return self._send(400, {"error":
                                "adult_confirmed must be true to opt "
                                "in; children do not get public "
                                "rankings"})
                        ok = store.ensure_player(sid, True) if want \
                            else store.set_opt_in(sid, False)
                        return self._send(200, {
                            "steam_id64": sid, "public_opt_in": want,
                            "updated": bool(ok)})
                    if admin_token and self._authed(admin_token):
                        payload = json.loads(self._body()) \
                            if int(self.headers.get(
                                "Content-Length") or 0) else {}
                        value = payload.get("public_opt_in", want)
                        ok = store.set_opt_in(sid, value)
                        return self._send(200 if ok else 404,
                                          {"updated": ok})
                    if auth.auth_enabled or admin_token:
                        return self._send(401, {"error":
                            "sign-in required"})
                    return self._send(501, {"error":
                        "opt-in changes disabled until account auth "
                        "exists"})
                else:
                    self._send(404, {"error": "not found"})
            except (ValueError, ValidationError, json.JSONDecodeError) as e:
                self._send(400, {"error": str(e)})

        def do_DELETE(self):
            u = urlparse(self.path)
            if not u.path.startswith("/api/v1/profile/"):
                return self._send(404, {"error": "not found"})
            sid = u.path.rsplit("/", 1)[1]
            session = self._session()
            if session is not None:
                if session["steam_id64"] != sid:
                    return self._send(403, {"error":
                        "session does not own this profile"})
                if not self._csrf_ok(session):
                    return self._send(403, {"error":
                        "CSRF token required"})
                result = store.delete_player(sid)
                return self._send(200, result, extra_headers=(
                    ("Set-Cookie", auth.clear_cookie_header()),
                    ("Cache-Control", "no-store")))
            if admin_token and self._authed(admin_token):
                return self._send(200, store.delete_player(sid))
            if auth.auth_enabled or admin_token:
                return self._send(401, {"error": "sign-in required"})
            return self._send(501, {"error":
                "privacy delete disabled until account auth exists"})

    return Handler


def main():
    host = os.environ.get("CSDOGTAG_HOST", "127.0.0.1")
    # PORT fallback: most small hosts inject PORT instead of our name.
    port = int(os.environ.get("CSDOGTAG_PORT")
               or os.environ.get("PORT", "8765"))
    store = Store(os.environ.get("CSDOGTAG_DB", "csdogtag.sqlite3"))
    production = (os.environ.get("CSDOGTAG_ENV", "").lower()
                  in ("production", "prod")
                  or os.environ.get("CSDOGTAG_PRODUCTION") == "1")
    mock_auth = os.environ.get("CSDOGTAG_MOCK_AUTH") == "1"
    try:
        handler = make_handler(
            store, os.environ.get("CSDOGTAG_INGEST_TOKEN"),
            os.environ.get("CSDOGTAG_ADMIN_TOKEN"),
            site_label=os.environ.get("CSDOGTAG_SITE_LABEL") or None,
            hooks_summary_path=os.environ.get(
                "CSDOGTAG_HOOKS_SUMMARY", DEFAULT_HOOKS_SUMMARY),
            mock_auth=mock_auth, production=production,
            session_secret=os.environ.get("CSDOGTAG_SESSION_SECRET")
            or None,
            cookie_secure=True
            if os.environ.get("CSDOGTAG_COOKIE_SECURE") == "1" else None)
    except ValueError as e:
        # Fail closed with a plain message: mock+production, or
        # production without a session secret, never serves traffic.
        print(f"Refusing to start: {e}")
        raise SystemExit(2)
    auth_note = ("MOCK sign-in ON - local dev only, proves nothing"
                 if mock_auth else
                 "sign-in not live (real Steam OpenID gated)")
    print(f"CSDOGTAG local stub on http://{host}:{port} "
          f"(ingest {'token-gated' if os.environ.get('CSDOGTAG_INGEST_TOKEN') else 'OPEN - local dev only'}; "
          f"{auth_note})")
    ThreadingHTTPServer((host, port), handler).serve_forever()


if __name__ == "__main__":
    main()
