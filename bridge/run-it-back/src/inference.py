"""Bad-input inference for Run It Back. Pure stdlib, no I/O.

Input: demo-shaped tick samples for ONE duel (see validation.py
validate_tick_sample). A real CS2 demo parsed offline can supply velocity,
view angles, buttons and shot events; standard GSI cannot, so GSI-only
duels get insufficient_data, never a guessed verdict.

Output findings are heuristics with tunable thresholds, stated as such.
Every finding carries the evidence numbers it came from, a severity
0..1, and a confidence that drops when the sample stream is thin.
Checks whose fields are missing land in insufficient_data with the
missing field named. Example fixtures must stay labelled example:
analyze_duel() refuses to drop the label (source is echoed verbatim).

Checks:
  moving_while_shooting  horizontal speed at shot above weapon threshold
  counter_strafe_late    still fast at first shot after a strafe, or the
                         stop only completes after shooting started
  crosshair_placement    view angle far from enemy bearing at first sight
  spray_control          long burst, few hits, while moving or drifting
  reaction_time          first shot long after enemy became visible
"""
import math

SCHEMA = "cstl.run_it_back.inference/1"

# Tunable heuristic defaults, NOT Valve-published accuracy constants.
# Rifle accurate speed in CS2 is roughly a third of max run speed; these
# thresholds sit near that band and are meant to be tuned per player.
DEFAULTS = {
    "speed_threshold": {"rifle": 80.0, "pistol": 120.0, "smg": 140.0,
                        "sniper": 40.0, "shotgun": 110.0, "default": 90.0},
    "counter_strafe_window_ms": 250,
    "crosshair_angle_deg": 12.0,
    "spray_min_shots": 5,
    "spray_max_hit_rate": 0.25,
    "reaction_slow_ms": 350,
    "reaction_very_slow_ms": 550,
}
WEAPON_CLASS = {
    "ak47": "rifle", "m4a1": "rifle", "m4a1_silencer": "rifle",
    "galilar": "rifle", "famas": "rifle", "aug": "rifle", "sg556": "rifle",
    "awp": "sniper", "ssg08": "sniper", "g3sg1": "sniper", "scar20": "sniper",
    "glock": "pistol", "usp_silencer": "pistol", "hkp2000": "pistol",
    "p250": "pistol", "deagle": "pistol", "fiveseven": "pistol",
    "tec9": "pistol", "cz75a": "pistol", "elite": "pistol",
    "mac10": "smg", "mp9": "smg", "mp7": "smg", "ump45": "smg",
    "p90": "smg", "bizon": "smg", "mp5sd": "smg",
    "nova": "shotgun", "xm1014": "shotgun", "mag7": "shotgun",
    "sawedoff": "shotgun",
}
DRILL_FOR = {
    "moving_while_shooting": "cstl_stop_shoot",
    "counter_strafe_late": "cstl_counter_strafe",
    "crosshair_placement": "cstl_prefire_angle",
    "spray_control": "cstl_spray_transfer",
    "reaction_time": "cstl_reaction_peek",
}


def _speed(s):
    if isinstance(s.get("speed"), (int, float)):
        return float(s["speed"])
    v = s.get("velocity")
    if isinstance(v, (list, tuple)) and len(v) == 3:
        return math.hypot(float(v[0]), float(v[1]))
    return None


def _angle_gap(a, b):
    d = abs((a - b) % 360.0)
    return min(d, 360.0 - d)


def _finding(code, severity, confidence, evidence, plain):
    return {"code": code, "severity": round(max(0.0, min(1.0, severity)), 3),
            "confidence": round(max(0.0, min(1.0, confidence)), 3),
            "evidence": evidence, "plain": plain,
            "drill": DRILL_FOR[code]}


def analyze_duel(samples, source="cs2-demo", config=None):
    """samples: list of tick-sample dicts for one duel, any order.
    Returns {schema, source, is_example, findings[], insufficient_data[],
    stats{}}. Findings sorted worst first."""
    cfg = dict(DEFAULTS)
    if config:
        cfg.update(config)
    samples = sorted((s for s in samples if isinstance(s, dict)
                      and isinstance(s.get("t_ms"), (int, float))),
                     key=lambda s: s["t_ms"])
    findings, missing = [], []
    shots = [(s["t_ms"], s) for s in samples if isinstance(s.get("shot"), dict)]
    speeds = [(s["t_ms"], _speed(s)) for s in samples]
    speeds = [(t, v) for t, v in speeds if v is not None]
    visible = [s["t_ms"] for s in samples if s.get("enemy_visible") is True]
    first_visible = min(visible) if visible else None
    thin = 0.6 if len(samples) < 8 else 1.0  # confidence discount, thin stream

    def speed_at(t):
        best = None
        for st, sv in speeds:
            if best is None or abs(st - t) < abs(best[0] - t):
                best = (st, sv)
        return best[1] if best and abs(best[0] - t) <= 100 else None

    # --- moving while shooting -------------------------------------------
    if shots and speeds:
        fast = []
        for t, s in shots:
            weapon = (s["shot"].get("weapon") or "default")
            cls = WEAPON_CLASS.get(weapon, "default")
            thr = cfg["speed_threshold"].get(cls, cfg["speed_threshold"]["default"])
            sp = speed_at(t)
            if sp is not None and sp > thr:
                fast.append({"t_ms": t, "speed": round(sp, 1),
                             "threshold": thr, "weapon": weapon})
        if fast:
            worst = max(f["speed"] / f["threshold"] for f in fast)
            findings.append(_finding(
                "moving_while_shooting", min(1.0, (worst - 1.0) / 1.5 + 0.3),
                thin, {"fast_shots": fast, "shots_total": len(shots)},
                f"{len(fast)} of {len(shots)} shots fired while moving "
                f"faster than the {fast[0]['weapon']} accuracy band. "
                "Stop first, then shoot."))
    elif shots:
        missing.append({"check": "moving_while_shooting",
                        "missing": "velocity/speed samples (demo data; "
                                   "GSI does not carry velocity)"})

    # --- counter-strafe late / absent -------------------------------------
    if shots and speeds:
        t0 = shots[0][0]
        sp0 = speed_at(t0)
        window = [(t, v) for t, v in speeds
                  if t0 - cfg["counter_strafe_window_ms"] <= t <= t0]
        peak = max((v for _, v in window), default=None)
        weapon = shots[0][1]["shot"].get("weapon") or "default"
        thr = cfg["speed_threshold"].get(
            WEAPON_CLASS.get(weapon, "default"), cfg["speed_threshold"]["default"])
        buttons = set()
        for s in samples:
            if t0 - cfg["counter_strafe_window_ms"] <= s["t_ms"] <= t0:
                buttons.update(s.get("buttons") or [])
        counter_input = bool({"moveleft", "moveright"} & buttons)
        if sp0 is not None and peak is not None and peak > thr and sp0 > thr:
            findings.append(_finding(
                "counter_strafe_late", min(1.0, sp0 / (thr * 3) + 0.3),
                thin * (1.0 if buttons else 0.75),
                {"speed_at_first_shot": round(sp0, 1), "peak_speed_before": round(peak, 1),
                 "threshold": thr, "counter_strafe_input_seen": counter_input,
                 "window_ms": cfg["counter_strafe_window_ms"]},
                "You were still carrying strafe speed when the first shot "
                "left. Tap the opposite key earlier so you are stopped "
                "before you fire, not after."))
    elif shots:
        missing.append({"check": "counter_strafe_late",
                        "missing": "velocity/speed samples before first shot"})

    # --- crosshair placement ----------------------------------------------
    sight = [s for s in samples if s.get("enemy_visible") is True
             and isinstance(s.get("view_ang"), (list, tuple))
             and isinstance(s.get("enemy_bearing_deg"), (int, float))]
    if sight:
        s0 = sight[0]
        gap = _angle_gap(float(s0["view_ang"][1]), float(s0["enemy_bearing_deg"]))
        pitch = abs(float(s0["view_ang"][0]))
        if gap > cfg["crosshair_angle_deg"]:
            findings.append(_finding(
                "crosshair_placement",
                min(1.0, (gap - cfg["crosshair_angle_deg"]) / 45.0 + 0.3),
                thin, {"yaw_gap_deg": round(gap, 1), "pitch_deg": round(pitch, 1),
                       "threshold_deg": cfg["crosshair_angle_deg"],
                       "t_ms": s0["t_ms"]},
                f"Crosshair was {gap:.0f} degrees off the enemy when he "
                "appeared. Pre-aim the angle at head height before the peek."))
    elif first_visible is not None:
        missing.append({"check": "crosshair_placement",
                        "missing": "view_ang + enemy_bearing_deg at first sight"})

    # --- spray control ------------------------------------------------------
    if len(shots) >= cfg["spray_min_shots"]:
        hits = sum(1 for _, s in shots if s["shot"].get("hit") is True)
        known = sum(1 for _, s in shots if isinstance(s["shot"].get("hit"), bool))
        if known >= cfg["spray_min_shots"]:
            rate = hits / known
            if rate <= cfg["spray_max_hit_rate"]:
                dmg = sum(float(s["shot"].get("damage") or 0) for _, s in shots)
                findings.append(_finding(
                    "spray_control", min(1.0, 0.4 + (cfg["spray_max_hit_rate"] - rate)),
                    thin, {"shots": known, "hits": hits,
                           "hit_rate": round(rate, 3), "damage": round(dmg, 1)},
                    f"Long burst, {hits} of {known} bullets connected. "
                    "Shorter bursts and pull down through the spray, or "
                    "reset between bursts."))
        else:
            missing.append({"check": "spray_control",
                            "missing": "shot.hit on burst shots"})
    elif shots:
        missing.append({"check": "spray_control",
                        "missing": f"burst of >= {cfg['spray_min_shots']} shots "
                                   f"(saw {len(shots)})"})

    # --- reaction time ------------------------------------------------------
    if first_visible is not None and shots:
        react = shots[0][0] - first_visible
        if react > cfg["reaction_slow_ms"]:
            sev = 0.45 if react <= cfg["reaction_very_slow_ms"] else 0.8
            findings.append(_finding(
                "reaction_time", sev, thin,
                {"reaction_ms": react, "slow_ms": cfg["reaction_slow_ms"],
                 "note": "visible-to-first-shot; includes aim adjustment, "
                         "not pure reaction"},
                f"{react:.0f} ms from enemy visible to first shot. "
                "That is aim travel plus reaction; crosshair placement "
                "drill shortens both."))
    elif first_visible is not None and not shots:
        findings.append(_finding(
            "reaction_time", 0.9, thin,
            {"reaction_ms": None, "note": "enemy visible, no shot fired"},
            "Enemy was visible and no shot came out before the duel ended."))
    elif shots:
        missing.append({"check": "reaction_time",
                        "missing": "enemy_visible timestamp (demo visibility)"})

    findings.sort(key=lambda f: -f["severity"])
    return {"schema": SCHEMA, "source": source,
            "is_example": source in ("cs2-demo-example", "example-fixture"),
            "findings": findings, "insufficient_data": missing,
            "stats": {"samples": len(samples), "shots": len(shots),
                      "first_visible_ms": first_visible}}
