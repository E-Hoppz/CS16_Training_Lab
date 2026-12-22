"""CSTL training logic prototype. Original FrogHouse code, MIT for prototype.

Mirrors planned AMXX state machines: spray scoring, mastery gate,
assistance ladder, scenario ranking, queue routines. Offline logic only,
not in-game proof.
"""
import math
import statistics

PHASES = [(1, 5), (6, 10), (11, 20), (21, 30)]
LADDER = ["full_ghost", "next_two", "start_end", "no_guide",
          "stationary_bot", "two_bot_transfer", "peeking_bots", "real_map"]


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def score_attempt(impacts, ghost, path, ideal_path, move_speed_first=0.0):
    """impacts/ghost/path/ideal_path: lists of (x, y). Returns dict."""
    n = min(len(impacts), len(ghost))
    if n == 0:
        return {"shots": 0, "score": 0.0, "phases": {}}
    errors = [_dist(impacts[i], ghost[i]) for i in range(n)]
    cx = statistics.mean(p[0] for p in impacts[:n])
    cy = statistics.mean(p[1] for p in impacts[:n])
    grouping = statistics.mean(_dist(p, (cx, cy)) for p in impacts[:n])
    m = min(len(path), len(ideal_path))
    path_error = (statistics.mean(_dist(path[i], ideal_path[i])
                                  for i in range(m)) if m else None)
    phases = {}
    for lo, hi in PHASES:
        seg = errors[lo - 1:hi]
        if seg:
            phases[f"{lo}-{hi}"] = round(statistics.mean(seg), 3)
    # Score 0-100: grouping and path dominate, exact dots do not (1.6 spread).
    base = 100.0 - grouping * 2.0 - (path_error or 0.0) * 1.5
    if move_speed_first > 30.0:  # moving while spraying first shot
        base -= 10.0
    return {"shots": n, "mean_error": round(statistics.mean(errors), 3),
            "grouping": round(grouping, 3),
            "path_error": None if path_error is None else round(path_error, 3),
            "phases": phases, "score": round(max(0.0, min(100.0, base)), 2)}


def mastery(scores, threshold=70.0, floor=55.0, window=10, floor_count=7):
    """Pass: median of last window >= threshold and floor_count above floor."""
    recent = scores[-window:]
    if len(recent) < window:
        return {"pass": False, "reason": "sample", "n": len(recent)}
    med = statistics.median(recent)
    above = sum(1 for s in recent if s >= floor)
    ok = med >= threshold and above >= floor_count
    return {"pass": ok, "median": med, "above_floor": above, "n": window,
            "reason": "pass" if ok else "below_gate"}


class Ladder:
    def __init__(self, level=0):
        self.level = max(0, min(level, len(LADDER) - 1))
        self.fails_at_level = 0

    @property
    def name(self):
        return LADDER[self.level]

    def record_gate(self, passed):
        if passed:
            self.level = min(self.level + 1, len(LADDER) - 1)
            self.fails_at_level = 0
        else:
            self.fails_at_level += 1
            if self.fails_at_level >= 2 and self.level > 0:
                self.level -= 1
                self.fails_at_level = 0
        return self.name


def rank_scenarios(spots, limit=3):
    """spots: dicts with severity, confidence, evidence. Worst first,
    insufficient-data spots never offered as fact."""
    usable = [s for s in spots if s.get("confidence", 0) >= 0.5
              and s.get("evidence")]
    usable.sort(key=lambda s: s["severity"] * s["confidence"], reverse=True)
    return usable[:limit]


def queue_routine(minutes):
    plans = {3: ["spray_wall", "counter_strafe"],
             5: ["spray_wall", "flick_sector", "counter_strafe"],
             10: ["spray_wall", "flick_sector", "prefire_angle",
                  "two_bot_transfer"]}
    if minutes not in plans:
        raise ValueError("routine minutes must be 3, 5, or 10")
    return {"minutes": minutes, "tasks": plans[minutes],
            "interruption_safe": True}
