"""Offline tests for the hardened Run It Back bridge (Dec 21).
All data is labelled example fixture data. No real CS2 demo exists yet;
these tests prove validation, inference and cfg safety, not live CS2.
Run: python3 -m unittest discover -s tests -v   (from run-it-back-dec20/)
"""
import json, pathlib, sys, threading, unittest, urllib.request, urllib.error
ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from http.server import HTTPServer
import gsi_listener
from validation import validate_gsi, validate_demo_event, validate_tick_sample
from inference import analyze_duel
from bridge import run_bridge
from drill_gen import drill_cfg
from demo_extract import from_events_checked
from scenario import make_scenario

GSI = json.loads((ROOT / "examples/gsi_payloads.example.json").read_text())["payloads"]
EVENTS = json.loads((ROOT / "examples/demo_events.example.json").read_text())
TICKS = json.loads((ROOT / "examples/bad_input_ticks.example.json").read_text())["duels"]


class TestValidation(unittest.TestCase):
    def test_valid_gsi(self):
        self.assertTrue(validate_gsi(GSI[0])["ok"])

    def test_injection_map_and_string_health_rejected(self):
        r = validate_gsi(GSI[2])
        self.assertFalse(r["ok"])
        self.assertTrue(any("map.name" in e for e in r["errors"]))
        self.assertTrue(any("health" in e for e in r["errors"]))

    def test_wrong_appid_is_warning_not_error(self):
        r = validate_gsi(GSI[3])
        self.assertTrue(r["ok"])
        self.assertTrue(any("appid" in w for w in r["warnings"]))

    def test_non_object_and_empty(self):
        self.assertFalse(validate_gsi([1, 2])["ok"])
        self.assertFalse(validate_gsi({})["ok"])
        self.assertFalse(validate_gsi("x")["ok"])

    def test_bool_health_rejected(self):
        p = {"map": {"name": "de_dust2"}, "player": {"state": {"health": True}}}
        self.assertFalse(validate_gsi(p)["ok"])

    def test_demo_event_missing_pos(self):
        e = dict(EVENTS[0]); del e["victim_pos"]
        self.assertFalse(validate_demo_event(e)["ok"])

    def test_tick_sample_bad_velocity(self):
        self.assertFalse(validate_tick_sample(
            {"t_ms": 0, "velocity": [1, 2]})["ok"])
        self.assertTrue(validate_tick_sample({"t_ms": 0})["ok"])


class TestInference(unittest.TestCase):
    def test_bad_duel_fires_all_five(self):
        r = analyze_duel(TICKS["round_11_bad_inputs"], source="example-fixture")
        codes = {f["code"] for f in r["findings"]}
        self.assertEqual(codes, {"moving_while_shooting", "counter_strafe_late",
                                 "crosshair_placement", "spray_control",
                                 "reaction_time"})
        self.assertTrue(r["is_example"])
        for f in r["findings"]:
            self.assertTrue(f["evidence"])
            self.assertTrue(f["drill"].startswith("cstl_"))

    def test_clean_duel_no_findings(self):
        r = analyze_duel(TICKS["round_7_clean"], source="example-fixture")
        self.assertEqual(r["findings"], [])

    def test_gsi_shaped_duel_reports_insufficient_not_guesses(self):
        r = analyze_duel(TICKS["round_14_gsi_shaped_only"], source="example-fixture")
        missing = {m["check"] for m in r["insufficient_data"]}
        self.assertIn("moving_while_shooting", missing)
        self.assertIn("crosshair_placement", missing)
        codes = {f["code"] for f in r["findings"]}
        self.assertNotIn("moving_while_shooting", codes)

    def test_empty_samples(self):
        r = analyze_duel([], source="cs2-demo")
        self.assertEqual(r["findings"], [])
        self.assertFalse(r["is_example"])


class TestBridge(unittest.TestCase):
    def test_full_loop_example_labelled(self):
        out = run_bridge(GSI[:2], EVENTS, TICKS)
        self.assertEqual(len(out["flagged"]), 1)
        self.assertEqual(len(out["scenarios"]), 3)
        self.assertIn("EXAMPLE DATA", out["drill_cfg"])
        self.assertIn("cstl_rib_focus cstl_stop_shoot", out["drill_cfg"])
        self.assertIn("inference.finding", out["hooks_fired"])
        self.assertIn("drill.generated", out["hooks_fired"])

    def test_invalid_gsi_flags_nothing(self):
        out = run_bridge([GSI[2]], [], {})
        self.assertEqual(out["flagged"], [])
        self.assertFalse(out["gsi_reports"][0]["ok"])

    def test_invalid_event_reported_not_crash(self):
        bad = [dict(EVENTS[0], victim_pos=None), EVENTS[1]]
        sc, errors = from_events_checked(bad, "E-Hoppz")
        self.assertEqual(len(sc), 1)
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0]["index"], 0)


class TestDrillCfgSafety(unittest.TestCase):
    def _scenario(self, killer="enemy", weapon="ak47", map_name="de_dust2"):
        return make_scenario("cs2-demo", map_name, 3, "E-Hoppz", killer,
                             weapon, False, [0, 0, 64], [0, 0, 0],
                             [100, 0, 64], [0, 180, 0])

    def test_killer_name_cannot_inject_cfg(self):
        cfg = drill_cfg(self._scenario(killer='x"; quit\nsv_cheats 0'))
        self.assertNotIn("quit", cfg.replace("x quit", ""))  # no raw command
        for line in cfg.splitlines():
            self.assertFalse(line.strip().startswith("sv_cheats 0"))
            self.assertNotIn('";', line)

    def test_bad_weapon_refused(self):
        with self.assertRaises(ValueError):
            drill_cfg(self._scenario(weapon="ak47; quit"))

    def test_bad_map_refused(self):
        with self.assertRaises(ValueError):
            drill_cfg(self._scenario(map_name="de_dust2; quit"))


class TestListenerHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        gsi_listener.state["alive"] = True
        cls.srv = HTTPServer(("127.0.0.1", 0), gsi_listener.H)
        cls.port = cls.srv.server_address[1]
        threading.Thread(target=cls.srv.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.srv.shutdown()

    def post(self, raw):
        req = urllib.request.Request(f"http://127.0.0.1:{self.port}",
                                     data=raw,
                                     headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req) as r:
                return r.status, json.load(r)
        except urllib.error.HTTPError as e:
            return e.code, json.load(e)

    def test_alive_then_death_flags_once(self):
        code, body = self.post(json.dumps(GSI[0]).encode())
        self.assertEqual((code, body["flagged"]), (200, None))
        code, body = self.post(json.dumps(GSI[1]).encode())
        self.assertEqual(code, 200)
        self.assertEqual(body["flagged"]["map"], "de_dust2")
        code, body = self.post(json.dumps(GSI[1]).encode())
        self.assertIsNone(body["flagged"])

    def test_malformed_json_400(self):
        code, body = self.post(b"{not json")
        self.assertEqual(code, 400)
        self.assertFalse(body["ok"])

    def test_schema_invalid_400(self):
        code, _ = self.post(json.dumps(GSI[2]).encode())
        self.assertEqual(code, 400)

    def test_oversized_413(self):
        code, _ = self.post(b"x" * (gsi_listener.MAX_BODY + 1))
        self.assertEqual(code, 413)

    def test_token_gate(self):
        with self.assertRaises(ValueError):
            gsi_listener.handle_payload(GSI[0], token="secret")
        ok = dict(GSI[0], auth={"token": "secret"})
        gsi_listener.handle_payload(ok, token="secret")  # no raise


if __name__ == "__main__":
    unittest.main()
