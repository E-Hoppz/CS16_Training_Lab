#!/usr/bin/env python3
"""Validate the CSTL one-install manifest offline.

Checks: schema, bundle semver, unique component ids, every included
component's source_path exists under the goal files/ root, AMXX
components carry GPL license + owner-gate notes, blocked components are
not included or required, install/uninstall steps present, and the word
"official" never describes CSTL (negated uses pass).
Usage: python3 validate_one_install.py [manifest.json] [files_root]
Exit 0 = clean, 1 = failures.
"""
import json, re, sys
from pathlib import Path

SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
HERE = Path(__file__).resolve()
DEFAULT_MANIFEST = HERE.parent.parent / "manifest.json"
DEFAULT_FILES_ROOT = HERE.parents[4]  # repository root


def validate(manifest, files_root):
    failures, warnings = [], []
    if manifest.get("schema") != "cstl.one_install.manifest/1":
        failures.append(f"schema {manifest.get('schema')!r} unexpected")
    bundle = manifest.get("bundle") or {}
    if not SEMVER.match(str(bundle.get("version", ""))):
        failures.append("bundle.version is not semver x.y.z")
    comps = manifest.get("components") or []
    if not comps:
        failures.append("no components")
    ids = [c.get("id") for c in comps]
    if len(ids) != len(set(ids)):
        failures.append("duplicate component ids")
    for c in comps:
        cid = c.get("id", "?")
        if not SEMVER.match(str(c.get("version", ""))):
            failures.append(f"{cid}: version not semver")
        for field in ("kind", "destination", "license", "origin", "status"):
            if not str(c.get(field, "")).strip():
                failures.append(f"{cid}: missing {field}")
        if c.get("included"):
            src = c.get("source_path", "")
            if not src or not (Path(files_root) / src).exists():
                failures.append(f"{cid}: included but source_path missing: {src}")
        if str(c.get("status", "")).startswith("blocked") and (
                c.get("included") or c.get("required")):
            failures.append(f"{cid}: blocked component must not be included/required")
        if c.get("kind") == "amxx-plugin":
            if "GPL" not in str(c.get("license", "")):
                failures.append(f"{cid}: AMXX plugin license must state GPL")
            if not str(c.get("owner_gate", "")).strip():
                failures.append(f"{cid}: AMXX plugin missing owner_gate notes")
            if c.get("included") and not str(c.get("source_path", "")).endswith(".sma"):
                failures.append(f"{cid}: included AMXX plugin must pin its .sma source")
        proof = c.get("proof") or {}
        for k in ("compiled", "automated", "human"):
            if k not in proof:
                failures.append(f"{cid}: proof.{k} missing "
                                "(compiled/automated/human stay separate)")
    for field in ("install_steps", "uninstall_steps"):
        if not manifest.get(field):
            failures.append(f"{field} missing")
    text = json.dumps(manifest)
    for line in re.split(r"[.\"]", text):
        if re.search(r"\bofficial\b", line, re.I) and not re.search(
                r"\b(not|never|no)\b[^.]*\bofficial\b", line, re.I):
            failures.append(f"'official' used for CSTL: ...{line.strip()[:80]}...")
    pub = manifest.get("publishing") or {}
    if "nothing submitted" not in str(pub.get("status", "")):
        warnings.append("publishing.status should state nothing submitted "
                        "until Elisha approves a submission")
    return failures, warnings


def main():
    manifest_path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_MANIFEST
    files_root = Path(sys.argv[2]) if len(sys.argv) > 2 else DEFAULT_FILES_ROOT
    manifest = json.loads(manifest_path.read_text())
    failures, warnings = validate(manifest, files_root)
    for w in warnings:
        print(f"WARN: {w}")
    for f in failures:
        print(f"FAIL: {f}")
    print(f"{len(manifest.get('components', []))} components checked, "
          f"{len(failures)} failures, {len(warnings)} warnings")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
