"""Frontend tests. Run: python3 -m unittest discover -s tests -v"""
import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src import web
from src.app import make_handler
from src.hooks_summary import summarize
from src.import_jsonl import import_file
from src.schema import validate_event
from src.seed_demo import seed
from src.store import Store

ROOT = os.path.join(os.path.dirname(__file__), "..")
SAMPLE = os.path.join(ROOT, "examples", "sample_telemetry.jsonl")
HOOKS_SUMMARY = os.path.join(ROOT, "examples", "hooks_run5_summary.json")
P1 = "76561197960267730"
PRIVATE = "76561197960267732"
LABEL = "LOCAL PREVIEW - SAMPLE DATA, NOT PUBLIC STATS"


class FrontendServer:
    def __init__(self, store, **kw):
        self.server = ThreadingHTTPServer(
            ("127.0.0.1", 0), make_handler(store, **kw))
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever,
                         daemon=True).start()

    def get(self, path, accept=None):
        headers = {"Accept": accept} if accept else {}
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}", headers=headers)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, resp.headers, resp.read().decode()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read().decode()

    def close(self):
        self.server.shutdown()
        self.server.server_close()


class TestFrontendPages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.store = Store()
        import_file(SAMPLE, cls.store)
        cls.srv = FrontendServer(cls.store, ingest_token="t",
                                 site_label=LABEL)

    @classmethod
    def tearDownClass(cls):
        cls.srv.close()

    def test_home_labels_sample_and_counts_public_only(self):
        code, headers, body = self.srv.get("/")
        self.assertEqual(code, 200)
        self.assertIn("text/html", headers["Content-Type"])
        self.assertIn(LABEL, body)
        self.assertIn("SAMPLE_PLAYER_ONE", body)      # recent public
        self.assertNotIn("SAMPLE_PRIVATE", body)      # private hidden
        self.assertIn("default-src 'none'",
                      headers["Content-Security-Policy"])

    def test_root_still_answers_json_for_api_clients(self):
        code, _, body = self.srv.get("/", accept="application/json")
        self.assertEqual(code, 200)
        self.assertIn("/api/v1/leaderboard", json.loads(body)["routes"][3])
        code, _, body = self.srv.get("/api")
        self.assertEqual(code, 200)
        self.assertIn("routes", json.loads(body))

    def test_leaderboard_and_empty_mode_state(self):
        code, _, body = self.srv.get("/leaderboard?metric=kills")
        self.assertEqual(code, 200)
        self.assertIn("SAMPLE_PLAYER_ONE", body)
        self.assertNotIn("SAMPLE_PRIVATE", body)      # 99 kills, private
        code, _, body = self.srv.get("/leaderboard?mode=queue_coach")
        self.assertEqual(code, 200)
        self.assertIn("No public entries for this view", body)
        code, _, body = self.srv.get("/leaderboard?metric=passwords")
        self.assertEqual(code, 200)                   # falls back to kills
        self.assertIn("SAMPLE_PLAYER_ONE", body)

    def test_profile_and_session_detail(self):
        code, _, body = self.srv.get(f"/profile/{P1}")
        self.assertEqual(code, 200)
        self.assertIn("Public profile, opted in", body)
        self.assertIn("/session/sample-clutch-0001", body)
        code, _, body = self.srv.get("/session/sample-clutch-0001")
        self.assertEqual(code, 200)
        self.assertIn("clutch on de_inferno", body)
        self.assertIn("Server verified", body)
        self.assertIn("clutch_wins", body)

    def test_private_equals_unknown_everywhere(self):
        c1, _, b1 = self.srv.get(f"/profile/{PRIVATE}")
        c2, _, b2 = self.srv.get("/profile/76561197960267799")
        self.assertEqual((c1, b1), (c2, b2))          # byte-identical 404
        self.assertEqual(c1, 404)
        c1, _, b1 = self.srv.get("/session/sample-private-0001")
        c2, _, b2 = self.srv.get("/session/no-such-session")
        self.assertEqual((c1, b1), (c2, b2))
        self.assertNotIn("SAMPLE_PRIVATE", b1)

    def test_privacy_page_states_gates(self):
        code, _, body = self.srv.get("/privacy")
        self.assertEqual(code, 200)
        for phrase in ("Private is the default", "No chat content",
                       "Not live yet", "Children do not get",
                       "Decision pending"):
            self.assertIn(phrase, body)

    def test_hooks_preview_real_aggregates_anonymized(self):
        code, _, body = self.srv.get("/hooks-preview")
        self.assertEqual(code, 200)
        self.assertIn("1326", body)                   # real run 5 lines
        self.assertIn("Not human tested", body)
        self.assertIn("Private by default", body)
        self.assertNotIn("STEAM_", body)
        self.assertNotIn("E-Hoppz", body)

    def test_unknown_page_and_api_404_shapes(self):
        code, headers, _ = self.srv.get("/nope")
        self.assertEqual(code, 404)
        self.assertIn("text/html", headers["Content-Type"])
        code, headers, body = self.srv.get("/api/v1/nope")
        self.assertEqual(code, 404)
        self.assertEqual(json.loads(body), {"error": "not found"})


class TestEmptyAndEscaping(unittest.TestCase):
    def test_empty_store_empty_states(self):
        srv = FrontendServer(Store(), ingest_token="t",
                             hooks_summary_path=None)
        try:
            _, _, body = srv.get("/")
            self.assertIn("No public sessions yet", body)
            _, _, body = srv.get("/leaderboard")
            self.assertIn("No public entries", body)
            _, _, body = srv.get("/hooks-preview")
            self.assertIn("Hooks preview unavailable", body)
        finally:
            srv.close()

    def test_display_name_is_escaped(self):
        store = Store()
        store.ingest(validate_event({
            "schema_version": 1, "event_id": "xss-1",
            "source_surface": "cs16",
            "verification_level": "client_reported",
            "public_opt_in": True, "steam_id64": P1,
            "display_name": "<script>alert(1)</script>",
            "game": "cs16", "mode": "stop", "map": "de_dust2",
            "dur_s": 10, "metrics": {"kills": 1}}))
        body = web.profile(store.profile(P1))
        self.assertNotIn("<script>alert(1)</script>", body)
        self.assertIn("&lt;script&gt;", body)


class TestHooksSummaryAndSeed(unittest.TestCase):
    def test_summary_strips_identity(self):
        with tempfile.TemporaryDirectory() as d:
            hooks = os.path.join(d, "hooks.jsonl")
            sess = os.path.join(d, "session.jsonl")
            with open(hooks, "w") as fh:
                fh.write(json.dumps({
                    "type": "player_summary", "is_bot": 0,
                    "reason": "flush", "name": "SECRET_NAME",
                    "map": "de_dust2", "shots": 5, "kills": 1}) + "\n")
                fh.write("not json\n")
            with open(sess, "w") as fh:
                fh.write(json.dumps({
                    "mode": "match", "map": "de_dust2",
                    "steamid": "STEAM_0:1:999", "dur_s": 60,
                    "kills": 1, "deaths": 0, "shots": 5,
                    "accurate_shots": 1}) + "\n")
            out = summarize(hooks, sess)
            blob = json.dumps(out)
            self.assertNotIn("SECRET_NAME", blob)
            self.assertNotIn("STEAM_", blob)
            self.assertEqual(out["bad_lines"], 1)
            self.assertEqual(out["human_flush_summary"]["shots"], 5)

    def test_bundled_summary_matches_documented_run(self):
        with open(HOOKS_SUMMARY) as fh:
            data = json.load(fh)
        self.assertEqual(data["total_lines"], 1326)
        self.assertEqual(data["bad_lines"], 0)
        self.assertFalse(data["human_tested"])
        self.assertEqual(data["session_line"]["shots"], 79)

    def test_seed_demo_refuses_clobber_and_keeps_hooks_private(self):
        with tempfile.TemporaryDirectory() as d:
            db = os.path.join(d, "demo.sqlite3")
            sess = os.path.join(d, "hooks_session.jsonl")
            with open(sess, "w") as fh:
                fh.write(json.dumps({
                    "mode": "match", "map": "de_dust2",
                    "steamid": "STEAM_0:0:4242", "dur_s": 60,
                    "kills": 3, "deaths": 1, "shots": 10,
                    "accurate_shots": 4}) + "\n")
            report = seed(db, sess)
            self.assertEqual(report["sample"]["counts"]["inserted"], 6)
            self.assertEqual(report["hooks_session"]["counts"]["inserted"], 1)
            # 2 sample public players; hooks player + SAMPLE_PRIVATE hidden.
            self.assertEqual(report["public"]["public_players"], 2)
            self.assertEqual(report["store"]["players"], 4)
            with self.assertRaises(FileExistsError):
                seed(db, sess)


if __name__ == "__main__":
    unittest.main()
