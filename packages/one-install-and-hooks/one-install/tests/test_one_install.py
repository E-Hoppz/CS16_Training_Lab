"""Validator tests: real manifest passes, mutations fail.
Run: python3 -m unittest discover -s one-install/tests -v
"""
import copy, json, pathlib, sys, unittest
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "one-install/tools"))
from validate_one_install import validate, DEFAULT_FILES_ROOT

MANIFEST = json.loads((ROOT / "one-install/manifest.json").read_text())


class TestOneInstall(unittest.TestCase):
    def test_real_manifest_clean(self):
        failures, _ = validate(MANIFEST, DEFAULT_FILES_ROOT)
        self.assertEqual(failures, [])

    def test_blocked_component_cannot_be_included(self):
        m = copy.deepcopy(MANIFEST)
        for c in m["components"]:
            if c["id"] == "amxx-froghouse-prefire":
                c["included"] = True
        failures, _ = validate(m, DEFAULT_FILES_ROOT)
        self.assertTrue(any("blocked" in f for f in failures))

    def test_amxx_without_owner_gate_fails(self):
        m = copy.deepcopy(MANIFEST)
        for c in m["components"]:
            if c["kind"] == "amxx-plugin":
                c.pop("owner_gate", None)
        failures, _ = validate(m, DEFAULT_FILES_ROOT)
        self.assertTrue(any("owner_gate" in f for f in failures))

    def test_missing_source_path_fails(self):
        m = copy.deepcopy(MANIFEST)
        m["components"][0]["source_path"] = "does/not/exist"
        failures, _ = validate(m, DEFAULT_FILES_ROOT)
        self.assertTrue(any("source_path" in f for f in failures))

    def test_official_claim_fails(self):
        m = copy.deepcopy(MANIFEST)
        m["bundle"]["summary"] = "The official CSTL bundle."
        failures, _ = validate(m, DEFAULT_FILES_ROOT)
        self.assertTrue(any("official" in f for f in failures))

    def test_proof_fields_required(self):
        m = copy.deepcopy(MANIFEST)
        del m["components"][0]["proof"]["human"]
        failures, _ = validate(m, DEFAULT_FILES_ROOT)
        self.assertTrue(any("proof.human" in f for f in failures))


if __name__ == "__main__":
    unittest.main()
