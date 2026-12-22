"""Mock sign-in + opt-in/opt-out/delete tests. Local only: the only
network here is 127.0.0.1 to the test server. No Steam calls, no keys.

Run: python3 -m unittest discover -s tests -v
"""
import http.client
import json
import os
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.parse import urlencode

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.app import make_handler
from src.auth import AuthConfig
from src.import_jsonl import import_file
from src.store import Store

ROOT = os.path.join(os.path.dirname(__file__), "..")
SAMPLE = os.path.join(ROOT, "examples", "sample_telemetry.jsonl")
P1 = "76561197960267730"        # SAMPLE_PLAYER_ONE, public
PRIVATE = "76561197960267732"   # SAMPLE_PRIVATE, private, 99 kills
UNKNOWN = "76561197960267799"
LABEL = "LOCAL PREVIEW - SAMPLE DATA, NOT PUBLIC STATS"


class Client:
    """Tiny HTTP client that does not follow redirects, so cookie and
    Location headers are asserted exactly as served."""

    def __init__(self, store, **kw):
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(store, **kw))
        self.port = self.server.server_address[1]
        threading.Thread(target=lambda: self.server.serve_forever(0.05),
                         daemon=True).start()
        self.cookie = None

    def close(self):
        self.server.shutdown()
        self.server.server_close()

    def req(self, method, path, body=None, headers=None, cookie="keep"):
        hdrs = dict(headers or {})
        data = None
        if isinstance(body, dict) and hdrs.get("Content-Type") == \
                "application/json":
            data = json.dumps(body)
        elif isinstance(body, dict):
            data = urlencode(body)
            hdrs.setdefault("Content-Type",
                            "application/x-www-form-urlencoded")
        elif body is not None:
            data = body
        use_cookie = self.cookie if cookie == "keep" else cookie
        if use_cookie:
            hdrs["Cookie"] = use_cookie
        conn = http.client.HTTPConnection("127.0.0.1", self.port,
                                          timeout=5)
        conn.request(method, path, body=data, headers=hdrs)
        resp = conn.getresponse()
        text = resp.read().decode()
        out_headers = {k.lower(): v for k, v in resp.getheaders()}
        conn.close()
        return resp.status, out_headers, text

    def mock_sign_in(self, steam_id64):
        code, headers, _ = self.req(
            "POST", "/login/mock", {"steam_id64": steam_id64},
            cookie=None)
        assert code == 303, code
        set_cookie = headers["set-cookie"]
        self.cookie = set_cookie.split(";")[0]
        return set_cookie

    def csrf(self):
        code, _, body = self.req("GET", "/api/v1/me")
        assert code == 200, (code, body)
        return json.loads(body)["csrf_token"]


def fresh_client(**kw):
    store = Store()
    import_file(SAMPLE, store)
    kw.setdefault("ingest_token", "t")
    kw.setdefault("site_label", LABEL)
    return store, Client(store, **kw)


class TestMockSignInFlow(unittest.TestCase):
    def setUp(self):
        self.store, self.c = fresh_client(mock_auth=True)

    def tearDown(self):
        self.c.close()

    def test_login_page_labels_mock_and_real_not_live(self):
        code, headers, body = self.c.req("GET", "/login", cookie=None)
        self.assertEqual(code, 200)
        self.assertIn("MOCK sign-in, local only", body)
        self.assertIn("proves nothing", body)
        self.assertIn("default-src 'none'",
                      headers["content-security-policy"])
        self.assertEqual(headers["cache-control"], "no-store")

    def test_mock_sign_in_sets_hardened_cookie_and_me(self):
        set_cookie = self.c.mock_sign_in(PRIVATE)
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=Lax", set_cookie)
        self.assertIn("Path=/", set_cookie)
        self.assertNotIn("Secure", set_cookie)  # local HTTP preview
        code, _, body = self.c.req("GET", "/api/v1/me")
        me = json.loads(body)
        self.assertEqual(code, 200)
        self.assertEqual(me["steam_id64"], PRIVATE)
        self.assertEqual(me["auth_method"], "mock")
        self.assertTrue(me["mock"])
        self.assertFalse(me["public_opt_in"])
        code, _, body = self.c.req("GET", "/account")
        self.assertEqual(code, 200)
        self.assertIn("MOCK sign-in, local only", body)
        self.assertIn("Your stats are private right now", body)
        self.assertIn('name="csrf_token"', body)

    def test_mock_sign_in_rejects_bad_id(self):
        code, _, body = self.c.req(
            "POST", "/login/mock", {"steam_id64": "not-an-id"},
            cookie=None)
        self.assertEqual(code, 400)
        self.assertIn("not a valid SteamID64", body)

    def test_forged_cookie_is_not_a_session(self):
        self.c.mock_sign_in(PRIVATE)
        forged = self.c.cookie[:-4] + "0000"
        code, _, _ = self.c.req("GET", "/api/v1/me", cookie=forged)
        self.assertEqual(code, 401)

    def test_logout_revokes_session_server_side(self):
        self.c.mock_sign_in(PRIVATE)
        old_cookie = self.c.cookie
        code, headers, _ = self.c.req(
            "POST", "/logout", {"csrf_token": self.c.csrf()})
        self.assertEqual(code, 303)
        self.assertIn("Max-Age=0", headers["set-cookie"])
        code, _, _ = self.c.req("GET", "/api/v1/me", cookie=old_cookie)
        self.assertEqual(code, 401)  # revoked, not just cookie-cleared


class TestOptInOutDelete(unittest.TestCase):
    def setUp(self):
        self.store, self.c = fresh_client(mock_auth=True)
        self.c.mock_sign_in(PRIVATE)

    def tearDown(self):
        self.c.close()

    def test_opt_in_makes_public_then_opt_out_private_again(self):
        code, _, _ = self.c.req("GET", f"/profile/{PRIVATE}",
                                cookie=None)
        self.assertEqual(code, 404)  # private before
        code, headers, _ = self.c.req("POST", "/account/opt-in", {
            "csrf_token": self.c.csrf(), "adult_confirmed": "yes"})
        self.assertEqual(code, 303)
        self.assertEqual(headers["location"], "/account?msg=opted-in")
        code, _, body = self.c.req("GET", f"/profile/{PRIVATE}",
                                   cookie=None)
        self.assertEqual(code, 200)
        self.assertIn("SAMPLE_PRIVATE", body)
        code, _, body = self.c.req("GET", "/leaderboard", cookie=None)
        self.assertIn("SAMPLE_PRIVATE", body)  # 99 kills now ranked
        code, _, _ = self.c.req("POST", "/account/opt-out",
                                {"csrf_token": self.c.csrf()})
        self.assertEqual(code, 303)
        code, _, body = self.c.req("GET", f"/profile/{PRIVATE}",
                                   cookie=None)
        self.assertEqual(code, 404)
        self.assertNotIn("SAMPLE_PRIVATE", body)

    def test_opt_in_requires_not_a_child_confirmation(self):
        code, _, body = self.c.req("POST", "/account/opt-in",
                                   {"csrf_token": self.c.csrf()})
        self.assertEqual(code, 400)
        self.assertIn("children", body)
        code, _, _ = self.c.req("GET", f"/profile/{PRIVATE}",
                                cookie=None)
        self.assertEqual(code, 404)  # still private

    def test_delete_removes_player_sessions_and_signin(self):
        old_cookie = self.c.cookie
        code, headers, body = self.c.req("POST", "/account/delete", {
            "csrf_token": self.c.csrf(), "confirm": "yes"})
        self.assertEqual(code, 200)
        self.assertIn("Sessions deleted: 1", body)
        self.assertIn("Max-Age=0", headers["set-cookie"])
        self.assertIsNone(self.store.profile(PRIVATE, public_only=False))
        self.assertIsNone(self.store.player(PRIVATE))
        code, _, body = self.c.req("GET", f"/profile/{PRIVATE}",
                                   cookie=None)
        self.assertEqual(code, 404)
        code, _, _ = self.c.req("GET", "/api/v1/me", cookie=old_cookie)
        self.assertEqual(code, 401)  # sign-in session deleted too

    def test_delete_requires_confirmation(self):
        code, _, body = self.c.req("POST", "/account/delete",
                                   {"csrf_token": self.c.csrf()})
        self.assertEqual(code, 400)
        self.assertIn("Nothing was deleted", body)
        self.assertIsNotNone(self.store.player(PRIVATE))

    def test_api_opt_in_out_and_delete_with_csrf_header(self):
        csrf = self.c.csrf()
        code, _, body = self.c.req(
            "POST", f"/api/v1/profile/{PRIVATE}/opt-in",
            {"adult_confirmed": True},
            headers={"Content-Type": "application/json",
                     "X-CSRF-Token": csrf})
        self.assertEqual(code, 200)
        self.assertTrue(json.loads(body)["public_opt_in"])
        code, _, _ = self.c.req("GET", f"/api/v1/profile/{PRIVATE}",
                                cookie=None)
        self.assertEqual(code, 200)
        code, _, body = self.c.req(
            "POST", f"/api/v1/profile/{PRIVATE}/opt-out", {},
            headers={"Content-Type": "application/json",
                     "X-CSRF-Token": csrf})
        self.assertEqual(code, 200)
        code, _, _ = self.c.req("GET", f"/api/v1/profile/{PRIVATE}",
                                cookie=None)
        self.assertEqual(code, 404)
        code, _, body = self.c.req(
            "DELETE", f"/api/v1/profile/{PRIVATE}",
            headers={"X-CSRF-Token": csrf})
        self.assertEqual(code, 200)
        result = json.loads(body)
        self.assertTrue(result["player_deleted"])
        self.assertEqual(result["sessions_deleted"], 1)
        self.assertEqual(result["auth_sessions_deleted"], 1)


class TestOwnershipAndCsrf(unittest.TestCase):
    def setUp(self):
        self.store, self.c = fresh_client(mock_auth=True)
        self.c.mock_sign_in(PRIVATE)  # signed in as PRIVATE, target P1

    def tearDown(self):
        self.c.close()

    def test_mismatched_session_cannot_opt_or_delete_another(self):
        csrf = self.c.csrf()
        for method, path, payload in (
                ("POST", f"/api/v1/profile/{P1}/opt-in",
                 {"adult_confirmed": True}),
                ("POST", f"/api/v1/profile/{P1}/opt-out", {}),
                ("DELETE", f"/api/v1/profile/{P1}", None)):
            code, _, body = self.c.req(
                method, path, payload,
                headers={"Content-Type": "application/json",
                         "X-CSRF-Token": csrf})
            self.assertEqual(code, 403, (method, path, body))
        # P1 untouched: still public with sessions.
        self.assertIsNotNone(self.store.profile(P1))

    def test_missing_csrf_blocks_account_and_api_posts(self):
        code, _, body = self.c.req("POST", "/account/opt-in",
                                   {"adult_confirmed": "yes"})
        self.assertEqual(code, 403)
        code, _, body = self.c.req(
            "POST", f"/api/v1/profile/{PRIVATE}/opt-in",
            {"adult_confirmed": True},
            headers={"Content-Type": "application/json"})
        self.assertEqual(code, 403)
        self.assertIn("CSRF", body)
        code, _, _ = self.c.req("DELETE", f"/api/v1/profile/{PRIVATE}")
        self.assertEqual(code, 403)
        code, _, _ = self.c.req("GET", f"/profile/{PRIVATE}",
                                cookie=None)
        self.assertEqual(code, 404)  # nothing changed

    def test_unauthenticated_cannot_opt_or_delete(self):
        for method, path, payload in (
                ("POST", f"/api/v1/profile/{PRIVATE}/opt-in",
                 {"adult_confirmed": True}),
                ("POST", f"/api/v1/profile/{PRIVATE}/opt-out", {}),
                ("DELETE", f"/api/v1/profile/{PRIVATE}", None)):
            code, _, _ = self.c.req(
                method, path, payload,
                headers={"Content-Type": "application/json"},
                cookie=None)
            self.assertEqual(code, 401, (method, path))
        code, headers, _ = self.c.req("GET", "/account", cookie=None)
        self.assertEqual(code, 303)
        self.assertEqual(headers["location"], "/login")
        self.assertIsNotNone(self.store.player(PRIVATE))

    def test_private_still_byte_identical_to_unknown_unauthenticated(self):
        c1, _, b1 = self.c.req("GET", f"/profile/{PRIVATE}", cookie=None)
        c2, _, b2 = self.c.req("GET", f"/profile/{UNKNOWN}", cookie=None)
        self.assertEqual((c1, b1), (c2, b2))
        self.assertEqual(c1, 404)
        c1, _, b1 = self.c.req("GET", f"/api/v1/profile/{PRIVATE}",
                               cookie=None)
        c2, _, b2 = self.c.req("GET", f"/api/v1/profile/{UNKNOWN}",
                               cookie=None)
        self.assertEqual((c1, b1), (c2, b2))


class TestMockDisabledByDefault(unittest.TestCase):
    def setUp(self):
        self.store, self.c = fresh_client()  # no mock_auth: default off

    def tearDown(self):
        self.c.close()

    def test_login_page_says_not_live_and_offers_no_form(self):
        code, _, body = self.c.req("GET", "/login", cookie=None)
        self.assertEqual(code, 200)
        self.assertIn("Not live yet", body)
        self.assertNotIn('action="/login/mock"', body)
        code, _, body = self.c.req("GET", "/privacy", cookie=None)
        self.assertIn("Not live yet", body)
        self.assertNotIn("MOCK sign-in, local only", body)

    def test_mock_route_and_account_actions_stay_gated(self):
        code, _, body = self.c.req(
            "POST", "/login/mock", {"steam_id64": PRIVATE}, cookie=None)
        self.assertEqual(code, 501)
        self.assertIn("mock sign-in disabled", body)
        code, _, _ = self.c.req(
            "POST", f"/api/v1/profile/{PRIVATE}/opt-in",
            {"adult_confirmed": True},
            headers={"Content-Type": "application/json"}, cookie=None)
        self.assertEqual(code, 501)  # no auth path exists at all
        code, _, _ = self.c.req("DELETE", f"/api/v1/profile/{PRIVATE}",
                                cookie=None)
        self.assertEqual(code, 501)
        code, _, _ = self.c.req("GET", "/auth/steam/callback",
                                cookie=None)
        self.assertEqual(code, 501)  # real OpenID not built, no session

    def test_mock_refused_in_production_and_secret_required(self):
        with self.assertRaises(ValueError):
            AuthConfig(mock_auth=True, production=True,
                       session_secret="x" * 32)
        with self.assertRaises(ValueError):
            make_handler(Store(), mock_auth=True, production=True,
                         session_secret="x" * 32)
        with self.assertRaises(ValueError):
            AuthConfig(production=True)  # no session secret
        cfg = AuthConfig(production=True, session_secret="x" * 32)
        self.assertTrue(cfg.cookie_secure)  # Secure forced in prod
        self.assertIn("Secure", cfg.cookie_header("v"))
        self.assertFalse(cfg.auth_enabled)


class TestPrivacyCopyWithMock(unittest.TestCase):
    def test_privacy_page_honest_about_mock(self):
        store, c = fresh_client(mock_auth=True)
        try:
            code, _, body = c.req("GET", "/privacy", cookie=None)
            self.assertEqual(code, 200)
            for phrase in ("Private is the default", "No chat content",
                           "MOCK sign-in, local only",
                           "Real Steam sign in: Not live yet",
                           "Children do not get", "Decision pending",
                           "Delete-my-data removes"):
                self.assertIn(phrase, body)
            code, _, body = c.req("GET", "/", cookie=None)
            self.assertIn("MOCK sign-in", body)
            self.assertIn("SAMPLE_PLAYER_ONE", body)  # labelling intact
            self.assertNotIn("SAMPLE_PRIVATE", body)
        finally:
            c.close()


if __name__ == "__main__":
    unittest.main()
