"""Anonymized aggregate summary of a real CSTL hooks JSONL run.

Usage:
  python3 -m src.hooks_summary <cstl_hooks.jsonl> <cstl_hooks_session.jsonl> \
      [out.json]

The raw hooks log contains player names and the session line contains a
SteamID. Neither is copied into the summary: only counts, zone tallies,
bot-roam verdicts, and the human flush/session metric numbers survive.
That summary is what /hooks-preview publishes, so the frontend can show
real local telemetry without exposing a private player.
"""
import json
import sys
from collections import Counter

# Metric numbers safe to carry over from the human flush summary.
_HUMAN_FIELDS = (
    "kills", "deaths", "assists", "headshots", "shots", "accurate_shots",
    "hits", "damage", "util_dmg", "util_throws", "rounds", "rounds_won",
    "press_attack", "press_jump", "press_duck",
)
_SESSION_FIELDS = (
    "mode", "map", "dur_s", "kills", "deaths", "assists", "headshots",
    "damage", "shots", "accurate_shots", "util_dmg", "util_throws",
    "rounds", "rounds_won", "adr",
)


def summarize(hooks_path, session_path=None, provenance=""):
    by_type, zones, roam = Counter(), Counter(), Counter()
    total = bad = 0
    human_positions = bot_positions = 0
    human_flush = {}
    map_name = None
    with open(hooks_path, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip():
                continue
            total += 1
            try:
                ev = json.loads(line)
            except ValueError:
                bad += 1
                continue
            by_type[ev.get("type", "unknown")] += 1
            map_name = map_name or ev.get("map")
            if ev.get("type") == "position":
                zones[ev.get("zone", "unknown")] += 1
                if ev.get("is_bot"):
                    bot_positions += 1
                else:
                    human_positions += 1
            elif ev.get("type") == "bot_roam":
                roam[ev.get("verdict", "unknown")] += 1
            elif (ev.get("type") == "player_summary"
                  and not ev.get("is_bot")
                  and ev.get("reason") == "flush"):
                # Last human flush wins; name/team/zone deliberately dropped.
                human_flush = {k: ev[k] for k in _HUMAN_FIELDS if k in ev}
    session_line = {}
    if session_path:
        with open(session_path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    raw = json.loads(line)
                    # steamid deliberately dropped: private by default.
                    session_line = {k: raw[k] for k in _SESSION_FIELDS
                                    if k in raw}
                    break
    return {
        "provenance": provenance,
        "human_tested": False,
        "private_by_default": True,
        "map": map_name,
        "total_lines": total,
        "bad_lines": bad,
        "by_type": dict(by_type),
        "position_samples": {"human": human_positions,
                             "bots": bot_positions},
        "position_zones": dict(zones),
        "bot_roam_verdicts": dict(roam),
        "human_flush_summary": human_flush,
        "session_line": session_line,
    }


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    summary = summarize(
        argv[1], argv[2] if len(argv) > 2 else None,
        provenance=("CSTL hooks run 5, Dec 21 2026, automated Dust2 "
                    "verification on a local listen server (1 human, "
                    "9 bots)."))
    text = json.dumps(summary, indent=2, sort_keys=True)
    if len(argv) > 3:
        with open(argv[3], "w", encoding="utf-8") as fh:
            fh.write(text + "\n")
        print(f"wrote {argv[3]}: {summary['total_lines']} lines, "
              f"{summary['bad_lines']} bad")
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
