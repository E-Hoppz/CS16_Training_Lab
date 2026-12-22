"""Run: python3 -m unittest discover -s tests -v   (from package root)"""
import json
import os
import sys
import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.schema import validate_event, steam_id_to_64, ValidationError
from src.store import Store
from src.app import make_handler
from src.import_jsonl import import_file

SAMPLE = os.path.join(os.path.dirname(__file__), "..",
                      "examples", "sample_telemetry.jsonl")
P1 = "76561197960267730"   # SAMPLE_PLAYER_ONE (legacy STEAM_0:0:1001)
P2 = "76561197960267731"
PRIVATE = "76561197960267732"


def canonical(**over):
    ev = {"schema_version": 1, "event_id": "t-1", "source_surface": "cs16",
          "verification_level": "server_verified", "public_opt_in": True,
          "steam_id64": P1, "game": "cs16", "mode": "stop",
          "map": "de_dust2", "dur_s": 60, "metrics": {"kills": 3, "deaths": 1}}
    ev.update(over)
    return ev


class TestSchema(unittest.TestCase):
    def test_steam_id_forms_agree(self):
        self.assertEqual(steam_id_to_64("STEAM_0:0:1001"), P1)
        self.assertEqual(steam_id_to_64("[U:1:2002]"), P1)
        self.assertEqual(steam_id_to_64(P1), P1)
        with self.assertRaises(ValidationError):
            steam_id_to_64("STEAM_0:0:")  # malformed
        with self.assertRaises(ValidationError):
            steam_id_to_64("not-an-id")

    def test_legacy_line_defaults_private_unverified(self):
        ev = validate_event({"mode": "stop", "map": "de_dust2",
                             "steamid": "STEAM_0:0:1001", "dur_s": 10,
                             "kills": 2, "deaths": 1})
        self.assertEqual(ev["steam_id64"], P1)
        self.assertFalse(ev["public_opt_in"])
        self.assertEqual(ev["verification_level"],
                         "server_reported_unverified")
        self.assertTrue(ev["event_id"].startswith("legacy-"))

    def test_rejects_bad_events(self):
        for bad in (canonical(schema_version=2),
                    canonical(event_id=""),
                    canonical(mode="STOP!"),
                    canonical(metrics={"kills": -1}),
                    canonical(metrics={"aimbot_score": 9}),
                    canonical(metrics={"shots": 5, "accurate_shots": 9}),
                    canonical(metrics={}),
                    canonical(public_opt_in="yes"),
                    canonical(dur_s=999999)):
            with self.assertRaises(ValidationError, msg=str(bad)):
                validate_event(bad)


class TestStore(unittest.TestCase):
    def setUp(self):
        self.store = Store()
        counts, errors = import_file(SAMPLE, self.store)
        self.assertEqual(errors, [])
        self.assertEqual(counts["inserted"], 6)

    def test_reimport_dedupes(self):
        counts, _ = import_file(SAMPLE, self.store)
        self.assertEqual(counts, {"inserted": 0, "duplicate": 6,
                                  "rejected": 0})

    def test_profile_aggregates_across_games(self):
        prof = self.store.profile(P1)
        self.assertEqual(prof["sessions"], 4)          # 2 legacy + clutch + cs2
        self.assertEqual(prof["totals"]["kills"], 24 + 18 + 15 + 21)
        self.assertIn("cs2", prof["by_game"])
        self.assertIn("stop", prof["by_mode"])
        self.assertGreater(prof["kd"], 1)

    def test_private_player_hidden_everywhere(self):
        self.assertIsNone(self.store.profile(PRIVATE))
        board = self.store.leaderboard(metric="kills")
        ids = [e["steam_id64"] for e in board["entries"]]
        self.assertNotIn(PRIVATE, ids)   # 99 kills but not opted in
        self.assertEqual(ids[0], P1)

    def test_leaderboard_modes_and_min_sessions(self):
        board = self.store.leaderboard(metric="util_score", mode="utility")
        self.assertEqual(board["entries"][0]["steam_id64"], P2)
        board = self.store.leaderboard(metric="kills", min_sessions=3)
        self.assertEqual([e["steam_id64"] for e in board["entries"]], [P1])
        with self.assertRaises(ValueError):
            self.store.leaderboard(metric="passwords")

    def test_opt_in_and_delete(self):
        self.assertTrue(self.store.set_opt_in(PRIVATE, True))
        self.assertIsNotNone(self.store.profile(PRIVATE))
        result = self.store.delete_player(PRIVATE)
        self.assertEqual(result, {"player_deleted": True,
                                  "sessions_deleted": 1,
                                  "auth_sessions_deleted": 0})
        self.assertIsNone(self.store.profile(PRIVATE, public_only=False))


class TestHttp(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = Store()
        import_file(SAMPLE, cls.store)
        cls.server = ThreadingHTTPServer(
            ("127.0.0.1", 0),
            make_handler(cls.store, ingest_token="test-token",
                         admin_token=None))
        cls.port = cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()

    def req(self, method, path, body=None, token=None, raw=False):
        data = None
        headers = {}
        if body is not None:
            data = body if raw else json.dumps(body).encode()
            headers["Content-Type"] = "application/json"
        if token:
            headers["Authorization"] = f"Bearer {token}"
        r = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", data=data,
            headers=headers, method=method)
        try:
            with urllib.request.urlopen(r) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as e:
            return e.code, json.loads(e.read())

    def test_read_routes(self):
        code, health = self.req("GET", "/healthz")
        self.assertEqual(code, 200)
        self.assertGreaterEqual(health["sessions"], 6)  # ingest test may run first
        code, prof = self.req("GET", f"/api/v1/profile/{P1}")
        self.assertEqual(code, 200)
        self.assertEqual(prof["display_name"], "SAMPLE_PLAYER_ONE")
        code, _ = self.req("GET", f"/api/v1/profile/{PRIVATE}")
        self.assertEqual(code, 404)      # private == unknown, no enumeration
        code, board = self.req("GET", "/api/v1/leaderboard?metric=kd")
        self.assertEqual(code, 200)
        self.assertTrue(board["entries"])

    def test_ingest_requires_token_and_validates(self):
        code, _ = self.req("POST", "/api/v1/ingest", canonical())
        self.assertEqual(code, 401)
        code, out = self.req("POST", "/api/v1/ingest", canonical(),
                             token="test-token")
        self.assertEqual(code, 200)
        self.assertEqual(out["accepted"][0]["status"], "inserted")
        code, out = self.req("POST", "/api/v1/ingest",
                             {"events": [canonical(event_id="t-2"),
                                         canonical(event_id="")]},
                             token="test-token")
        self.assertEqual(code, 207)      # partial success, per-event errors
        self.assertEqual(len(out["errors"]), 1)

    def test_jsonl_import_and_delete_gate(self):
        with open(SAMPLE, "rb") as fh:
            code, out = self.req("POST", "/api/v1/import/jsonl", fh.read(),
                                 token="test-token", raw=True)
        self.assertEqual(code, 200)
        self.assertTrue(all(a["status"] == "duplicate"
                            for a in out["accepted"]))
        code, out = self.req("DELETE", f"/api/v1/profile/{P1}")
        self.assertEqual(code, 501)      # no admin token => gate stays shut


if __name__ == "__main__":
    unittest.main()
