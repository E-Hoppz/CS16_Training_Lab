"""CSDOGTAG sign-in sessions: mock local stub, real Steam OpenID gated.

Design: STEAM-OPENID.md. What exists in code today:

- Opaque server-side sessions. The cookie carries a random token plus an
  HMAC signature; the database stores only the token's SHA-256 hash, so a
  leaked database does not hand out live sessions. Delete-my-data and
  logout revoke sessions server-side, immediately.
- A MOCK sign-in for local development only. It takes a typed SteamID64
  and proves nothing. It is disabled unless CSDOGTAG_MOCK_AUTH=1, and the
  app refuses to start if mock auth and a production flag are both set.
- Real Steam OpenID 2.0 verification is NOT implemented yet. No network
  calls to Steam happen anywhere in this codebase, and no Steam API key
  is read. The callback route answers 501 until that gate is approved
  and built (see STEAM-OPENID.md for the exact flow to implement).

Signing secret: CSDOGTAG_SESSION_SECRET from the environment / host
secret store only, never in this repo. In mock local mode with no secret
set, an ephemeral per-process secret is generated, so sessions die on
restart. In production mode a missing secret refuses startup.
"""
import hashlib
import hmac
import secrets
import time

COOKIE_NAME = "csdogtag_session"
SESSION_TTL_S = 7 * 24 * 60 * 60  # 7 days, absolute, then sign in again


class AuthConfig:
    """Resolved sign-in configuration for one handler instance."""

    def __init__(self, mock_auth=False, production=False,
                 session_secret=None, cookie_secure=None):
        if mock_auth and production:
            raise ValueError(
                "CSDOGTAG_MOCK_AUTH must never be enabled in production; "
                "refusing to start")
        if production and not session_secret:
            raise ValueError(
                "CSDOGTAG_SESSION_SECRET is required in production "
                "(host secret store, never in the repo)")
        self.mock_auth = bool(mock_auth)
        self.production = bool(production)
        # Ephemeral secret is local-dev only: sessions invalidate on
        # restart, which is the safe failure direction.
        self._secret = (session_secret.encode()
                        if isinstance(session_secret, str)
                        else session_secret) or secrets.token_bytes(32)
        self.secret_is_ephemeral = not session_secret
        # Secure cookies in production always; locally over plain HTTP a
        # Secure cookie would never come back, so default off there.
        self.cookie_secure = production if cookie_secure is None \
            else bool(cookie_secure)

    @property
    def auth_enabled(self):
        """True when a player-facing sign-in path exists at all.

        Today that means mock local sign-in only. When real Steam OpenID
        lands, this becomes mock_auth or steam_openid_enabled.
        """
        return self.mock_auth

    def _sign(self, token):
        return hmac.new(self._secret, token.encode(),
                        hashlib.sha256).hexdigest()

    def csrf_token(self, token):
        """Per-session CSRF token, derived, never stored."""
        return hmac.new(self._secret, b"csrf:" + token.encode(),
                        hashlib.sha256).hexdigest()

    def valid_csrf(self, token, supplied):
        return bool(token and supplied) and hmac.compare_digest(
            self.csrf_token(token), supplied)

    def issue(self, store, steam_id64, method):
        """Create a session row; return (cookie_value, csrf_token)."""
        token = secrets.token_urlsafe(32)
        store.create_auth_session(
            token_hash=hashlib.sha256(token.encode()).hexdigest(),
            steam_id64=steam_id64, method=method,
            expires_at=int(time.time()) + SESSION_TTL_S)
        return f"{token}.{self._sign(token)}", self.csrf_token(token)

    def resolve(self, store, cookie_value):
        """Cookie value -> session dict or None. Verifies the HMAC before
        any database lookup, so forged cookies cost no query."""
        if not cookie_value or "." not in cookie_value:
            return None
        token, _, sig = cookie_value.rpartition(".")
        if not token or not hmac.compare_digest(sig, self._sign(token)):
            return None
        session = store.auth_session(
            hashlib.sha256(token.encode()).hexdigest())
        if session is None:
            return None
        session["token"] = token
        session["csrf_token"] = self.csrf_token(token)
        return session

    def cookie_header(self, value):
        parts = [f"{COOKIE_NAME}={value}", "Path=/", "HttpOnly",
                 "SameSite=Lax", f"Max-Age={SESSION_TTL_S}"]
        if self.cookie_secure:
            parts.append("Secure")
        return "; ".join(parts)

    def clear_cookie_header(self):
        parts = [f"{COOKIE_NAME}=", "Path=/", "HttpOnly",
                 "SameSite=Lax", "Max-Age=0"]
        if self.cookie_secure:
            parts.append("Secure")
        return "; ".join(parts)
