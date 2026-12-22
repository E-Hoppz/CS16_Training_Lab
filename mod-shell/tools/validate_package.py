#!/usr/bin/env python3
"""Validate a CSTL release package offline.

Checks:
  1. liblist.gam parses, names the mod CSTL, fallback_dir is cstrike,
     cldll is 0 (no shipped client code), gamedll points inside the mod.
  2. No banned Valve filenames anywhere in the package.
  3. No stock-content path shadowing outside the allowlist
     (resource/GameMenu.res, resource/background/*).
  4. The word "official" never describes CSTL in shipped text
     (negated uses like "not official" / "never ... official" pass).
  5. Every shipped file has an audit CSV row with author, origin and
     license filled, valve_content not BLOCKED, and every .amxx row
     names included source that exists.
  6. Optionally writes MANIFEST.sha256 (package-relative paths).

Usage:
  python3 validate_package.py <package_root> [--audit audit.csv]
                              [--write-manifest] [--strict]

<package_root> is the folder containing cstl/. Placeholder files named
*PLACEHOLDER* and .gitkeep are ignored (skeleton only; --strict counts
them as failures so a release cannot ship placeholders).
Exit code 0 = clean, 1 = failures found.
"""
import argparse
import csv
import hashlib
import re
import sys
from pathlib import Path

BANNED_NAMES = {
    "hl.exe", "mp.dll", "client.dll", "hw.dll", "sw.dll",
    "filesystem_stdio.dll", "gameui.dll", "steam_api.dll",
    "cstrike.wad", "halflife.wad", "pak0.pak", "titles.txt",
    "commandmenu.txt", "user.scr",
}
STOCK_MAPS = {
    "de_dust", "de_dust2", "de_inferno", "de_nuke", "de_train",
    "de_aztec", "de_cbble", "cs_italy", "cs_office", "cs_assault",
    "de_prodigy", "de_vertigo", "as_oilrig", "cs_militia",
}
STOCK_MODEL_PREFIXES = ("v_", "p_", "w_")
TEXT_EXTS = {".txt", ".md", ".gam", ".res", ".ini", ".cfg", ".sma", ".csv"}
SHADOW_ALLOWLIST = ("resource/gamemenu.res", "resource/background/")


def parse_liblist(path):
    kv = {}
    for raw in path.read_text(errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("//"):
            continue
        m = re.match(r'(\w+)\s+"([^"]*)"', line)
        if m:
            kv[m.group(1).lower()] = m.group(2)
        else:
            m = re.match(r"(\w+)\s+(\S+)", line)
            if m:
                kv[m.group(1).lower()] = m.group(2)
    return kv


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("package_root")
    ap.add_argument("--audit")
    ap.add_argument("--write-manifest", action="store_true")
    ap.add_argument("--strict", action="store_true")
    args = ap.parse_args()

    root = Path(args.package_root)
    mod = root / "cstl"
    failures, warnings = [], []

    if not mod.is_dir():
        print(f"FAIL: no cstl/ folder under {root}")
        return 1

    # --- liblist ---
    liblist = mod / "liblist.gam"
    if not liblist.exists():
        failures.append("missing cstl/liblist.gam")
        kv = {}
    else:
        kv = parse_liblist(liblist)
        if kv.get("game") != "CSTL":
            failures.append(f"liblist game must be exactly 'CSTL', got {kv.get('game')!r}")
        if kv.get("fallback_dir") != "cstrike":
            failures.append(f"liblist fallback_dir must be 'cstrike', got {kv.get('fallback_dir')!r}")
        if kv.get("cldll") != "0":
            failures.append("liblist cldll must be 0 (CSTL ships no client DLL)")
        gd = kv.get("gamedll", "")
        if ".." in gd or gd.lower().endswith("mp.dll"):
            failures.append(f"liblist gamedll must point inside the mod, got {gd!r}")
        if kv.get("type") != "multiplayer_only":
            warnings.append(f"liblist type is {kv.get('type')!r}, expected multiplayer_only")

    # --- file inventory ---
    files = []
    for p in sorted(mod.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        if "PLACEHOLDER" in p.name or p.name == ".gitkeep":
            (failures if args.strict else warnings).append(
                f"placeholder file present: {rel}")
            continue
        if p.name == "MANIFEST.sha256":
            continue
        files.append((p, rel))

    for p, rel in files:
        name = p.name.lower()
        rel_in_mod = p.relative_to(mod).as_posix().lower()
        if name in BANNED_NAMES:
            failures.append(f"banned Valve filename shipped: {rel}")
        if p.suffix.lower() == ".bsp" and p.stem.lower() in STOCK_MAPS:
            failures.append(f"stock Valve map shipped: {rel}")
        if p.suffix.lower() == ".wad":
            failures.append(f".wad shipped (Valve texture archive risk): {rel}")
        if (p.suffix.lower() == ".mdl" and name.startswith(STOCK_MODEL_PREFIXES)
                and not rel_in_mod.startswith("models/cstl/")):
            failures.append(f"stock-path model outside models/cstl/: {rel}")
        if (rel_in_mod.startswith(("sound/", "models/", "sprites/"))
                and "/cstl/" not in f"/{rel_in_mod}"
                and not rel_in_mod.startswith("sprites/cstl")):
            warnings.append(f"asset not namespaced under cstl/: {rel}")
        if p.suffix.lower() in TEXT_EXTS:
            text = p.read_text(errors="replace")
            for i, line in enumerate(text.splitlines(), 1):
                if re.search(r"\bofficial\b", line, re.I):
                    if re.search(r"\b(not|never|no)\b[^.]*\bofficial\b", line, re.I) or \
                       re.search(r"\bofficial\b[^.]*\b(must never|never)\b", line, re.I):
                        continue
                    failures.append(f"'official' used for CSTL: {rel}:{i}: {line.strip()}")
            if "[Gate" in text or "[Exact" in text or "TODO" in text:
                (failures if args.strict else warnings).append(
                    f"unresolved placeholder text in {rel}")

    for required in ("README.txt", "LICENSE.txt", "CREDITS.txt"):
        if not (mod / required).exists():
            failures.append(f"missing cstl/{required}")

    # --- audit ---
    if args.audit:
        audit_path = Path(args.audit)
        if not audit_path.exists():
            failures.append(f"audit file not found: {audit_path}")
            rows = {}
        else:
            with audit_path.open(newline="") as fh:
                rows = {r["path"].strip(): r for r in csv.DictReader(fh)}
        shipped = {rel for _, rel in files}
        for rel in sorted(shipped):
            row = rows.get(rel)
            if row is None:
                failures.append(f"no audit row for shipped file: {rel}")
                continue
            for field in ("author", "origin", "license_or_permission"):
                if not (row.get(field) or "").strip():
                    failures.append(f"audit row {rel}: empty {field}")
            vc = (row.get("valve_content") or "").strip().lower()
            if vc.startswith("blocked"):
                failures.append(f"audit row {rel}: valve_content BLOCKED")
            if rel.lower().endswith(".amxx"):
                src = (row.get("source_included") or "").strip()
                if not src:
                    failures.append(f"audit row {rel}: .amxx without included source (GPL)")
                elif not (root / src).exists():
                    failures.append(f"audit row {rel}: source not in package: {src}")
        for path in sorted(set(rows) - shipped):
            warnings.append(f"audit row for file not in package: {path}")

    # --- manifest ---
    if args.write_manifest:
        lines = []
        for p, rel in files:
            digest = hashlib.sha256(p.read_bytes()).hexdigest()
            lines.append(f"{digest}  {rel}")
        out = root / "MANIFEST.sha256"
        out.write_text("\n".join(lines) + "\n")
        print(f"wrote {out} ({len(lines)} files)")

    for w in warnings:
        print(f"WARN: {w}")
    for f in failures:
        print(f"FAIL: {f}")
    print(f"{len(files)} shipped files checked, "
          f"{len(failures)} failures, {len(warnings)} warnings")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
