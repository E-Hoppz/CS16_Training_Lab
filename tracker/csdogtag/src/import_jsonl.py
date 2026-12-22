"""Import a telemetry .jsonl file (canonical v1 or legacy gamemodes lines).

Usage: python3 -m src.import_jsonl <file.jsonl> [db_path]
Prints inserted / duplicate / rejected counts; rejected lines are listed
with their error and never abort the whole import.
"""
import json
import sys

from .schema import validate_event, ValidationError
from .store import Store


def import_file(path, store):
    counts = {"inserted": 0, "duplicate": 0, "rejected": 0}
    errors = []
    with open(path, encoding="utf-8") as fh:
        for n, line in enumerate(fh, 1):
            if not line.strip():
                continue
            try:
                counts[store.ingest(validate_event(json.loads(line)))] += 1
            except (ValueError, ValidationError) as e:
                counts["rejected"] += 1
                errors.append({"line": n, "error": str(e)})
    return counts, errors


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    store = Store(argv[2] if len(argv) > 2 else "csdogtag.sqlite3")
    counts, errors = import_file(argv[1], store)
    print(json.dumps({"counts": counts, "errors": errors,
                      "store": store.stats()}, indent=2))
    return 0 if counts["rejected"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
