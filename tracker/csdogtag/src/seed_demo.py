"""Build a local preview database: synthetic sample + optional real hooks.

Usage:
  python3 -m src.seed_demo [db_path] [hooks_session.jsonl] [--force]

- examples/sample_telemetry.jsonl is synthetic. Its public players are
  named SAMPLE_PLAYER_ONE/TWO and one SAMPLE_PRIVATE player proves the
  private default. The sample SteamID64s are arithmetic placeholders,
  not verified people.
- An optional real cstl_hooks_session.jsonl line imports exactly as
  production ingest would: private, unverified, invisible on every
  public page until that player opts in. That invisibility is the demo.
- Refuses to overwrite an existing database unless --force, so a real
  database is never clobbered by a preview seed.
"""
import json
import os
import sys

from .import_jsonl import import_file
from .store import Store

SAMPLE = os.path.join(os.path.dirname(__file__), "..",
                      "examples", "sample_telemetry.jsonl")


def seed(db_path, hooks_session=None, force=False):
    if os.path.exists(db_path) and not force:
        raise FileExistsError(
            f"{db_path} exists; pass --force to replace it with a demo db")
    if force and os.path.exists(db_path):
        os.remove(db_path)
    store = Store(db_path)
    report = {"db": db_path, "sample": None, "hooks_session": None}
    counts, errors = import_file(SAMPLE, store)
    report["sample"] = {"counts": counts, "errors": errors}
    if hooks_session:
        counts, errors = import_file(hooks_session, store)
        report["hooks_session"] = {"counts": counts, "errors": errors,
                                   "note": "imports private by default"}
    report["store"] = store.stats()
    report["public"] = store.public_stats()
    store.close()
    return report


def main(argv):
    args = [a for a in argv[1:] if a != "--force"]
    db_path = args[0] if args else "csdogtag-demo.sqlite3"
    hooks = args[1] if len(args) > 1 else None
    try:
        report = seed(db_path, hooks, force="--force" in argv)
    except FileExistsError as e:
        print(str(e))
        return 2
    print(json.dumps(report, indent=2))
    print("Preview: CSDOGTAG_DB=%s CSDOGTAG_SITE_LABEL="
          "'LOCAL PREVIEW - SAMPLE DATA, NOT PUBLIC STATS' "
          "python3 -m src.app" % db_path)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
