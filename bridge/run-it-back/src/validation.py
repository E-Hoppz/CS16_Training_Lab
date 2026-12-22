"""Schema validation for the Run It Back bridge. Pure stdlib, no I/O.

Every payload that crosses the bridge is checked here first. Validators
return {"ok": bool, "errors": [...], "warnings": [...]} and never raise on
bad input: malformed data is a report, not a crash. Unknown extra fields
are warnings, not errors, because Valve may add GSI fields and demo parsers
add columns; missing or mistyped fields we depend on are errors.

Honest boundary: standard CS2 GSI carries map/round/player state (health,
armor, money, weapons, match stats). It does NOT carry player velocity,
crosshair angle, or enemy positions. Bad-input inference therefore needs
demo-shaped tick samples (see inference.py); GSI alone can only flag the
round and supply context. Nothing here invents the missing fields.
"""
import math, re

MAP_RE = re.compile(r"^[a-z0-9_]{2,32}$")
WEAPON_RE = re.compile(r"^[a-z0-9_]{2,32}$")
ROUND_PHASES = {"freezetime", "live", "over", "warmup"}
MAP_PHASES = {"warmup", "live", "intermission", "gameover"}
SOURCES = {"cs2-demo", "cs2-demo-example", "cs2-gsi", "cs16-amxx",
           "cs-source", "dreamcast", "example-fixture"}
EXAMPLE_SOURCES = {"cs2-demo-example", "example-fixture"}


def _is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _is_num(v):
    return (isinstance(v, (int, float)) and not isinstance(v, bool)
            and math.isfinite(v))


def _result(errors, warnings):
    return {"ok": not errors, "errors": errors, "warnings": warnings}


def _vec3(v):
    return (isinstance(v, (list, tuple)) and len(v) == 3
            and all(_is_num(x) for x in v))


def validate_gsi(p):
    """Validate one CS2 Game State Integration payload (dict from JSON)."""
    errors, warnings = [], []
    if not isinstance(p, dict):
        return _result(["payload is not a JSON object"], warnings)
    if not p:
        errors.append("payload is empty")
    provider = p.get("provider")
    if provider is not None:
        if not isinstance(provider, dict):
            errors.append("provider is not an object")
        elif provider.get("appid") not in (None, 730):
            warnings.append(f"provider.appid is {provider.get('appid')!r}, "
                            "expected 730 (CS2); payload kept, flagged")
    mapd = p.get("map")
    if mapd is not None:
        if not isinstance(mapd, dict):
            errors.append("map is not an object")
        else:
            name = mapd.get("name")
            if name is not None and not (isinstance(name, str)
                                         and MAP_RE.match(name)):
                errors.append(f"map.name {name!r} is not a map slug")
            if mapd.get("phase") not in (None, *MAP_PHASES):
                warnings.append(f"map.phase {mapd.get('phase')!r} unknown")
            for team in ("team_ct", "team_t"):
                t = mapd.get(team)
                if isinstance(t, dict) and t.get("score") is not None:
                    if not _is_int(t["score"]) or t["score"] < 0:
                        errors.append(f"map.{team}.score must be int >= 0")
    rnd = p.get("round")
    if rnd is not None:
        if not isinstance(rnd, dict):
            errors.append("round is not an object")
        elif rnd.get("phase") not in (None, *ROUND_PHASES):
            warnings.append(f"round.phase {rnd.get('phase')!r} unknown")
    player = p.get("player")
    if player is not None:
        if not isinstance(player, dict):
            errors.append("player is not an object")
        else:
            state = player.get("state")
            if state is not None:
                if not isinstance(state, dict):
                    errors.append("player.state is not an object")
                else:
                    hp = state.get("health")
                    if hp is not None and not (_is_int(hp) and 0 <= hp <= 100):
                        errors.append("player.state.health must be int 0..100")
                    for k in ("armor", "money", "round_kills", "round_killhs"):
                        if state.get(k) is not None and not _is_int(state[k]):
                            errors.append(f"player.state.{k} must be int")
            weapons = player.get("weapons")
            if weapons is not None and not isinstance(weapons, dict):
                errors.append("player.weapons is not an object")
    if mapd is None and player is None and rnd is None:
        warnings.append("payload has no map/round/player section; "
                        "heartbeat or partial update, nothing to flag")
    return _result(errors, warnings)


def validate_demo_event(e):
    """Validate one demo-shaped player_death event (from_events input)."""
    errors, warnings = [], []
    if not isinstance(e, dict):
        return _result(["event is not an object"], warnings)
    if e.get("event") != "player_death":
        return _result([], [f"event {e.get('event')!r} is not player_death; skipped"])
    for k in ("map", "victim", "killer", "weapon"):
        if not isinstance(e.get(k), str) or not e[k].strip():
            errors.append(f"{k} must be a non-empty string")
    if isinstance(e.get("map"), str) and not MAP_RE.match(e["map"]):
        errors.append(f"map {e['map']!r} is not a map slug")
    if isinstance(e.get("weapon"), str) and not WEAPON_RE.match(e["weapon"]):
        errors.append(f"weapon {e['weapon']!r} is not a weapon slug")
    if not _is_int(e.get("round")) or e.get("round", -1) < 0:
        errors.append("round must be int >= 0")
    for k in ("victim_pos", "victim_ang", "killer_pos", "killer_ang"):
        if not _vec3(e.get(k)):
            errors.append(f"{k} must be [x, y, z] numbers")
    for k in ("victim_hp", "killer_hp"):
        if e.get(k) is not None and not (_is_num(e[k]) and 0 <= e[k] <= 100):
            errors.append(f"{k} must be 0..100")
    if e.get("headshot") is not None and not isinstance(e["headshot"], bool):
        errors.append("headshot must be bool")
    src = e.get("source", "cs2-demo")
    if src not in SOURCES:
        warnings.append(f"source {src!r} not in known set; kept verbatim")
    return _result(errors, warnings)


def validate_tick_sample(s):
    """Validate one demo-shaped tick sample used by inference.py.

    Required: t_ms (number, monotonic within a duel). Everything else is
    optional, but inference reports insufficient_data for any check whose
    fields are absent instead of guessing.
    """
    errors, warnings = [], []
    if not isinstance(s, dict):
        return _result(["sample is not an object"], warnings)
    if not _is_num(s.get("t_ms")):
        errors.append("t_ms must be a number")
    if s.get("velocity") is not None and not _vec3(s["velocity"]):
        errors.append("velocity must be [vx, vy, vz] numbers")
    if s.get("speed") is not None and not (_is_num(s["speed"]) and s["speed"] >= 0):
        errors.append("speed must be a number >= 0")
    if s.get("view_ang") is not None and not _vec3(s["view_ang"]):
        errors.append("view_ang must be [pitch, yaw, roll] numbers")
    if s.get("enemy_bearing_deg") is not None and not _is_num(s["enemy_bearing_deg"]):
        errors.append("enemy_bearing_deg must be a number")
    if s.get("buttons") is not None and not isinstance(s["buttons"], list):
        errors.append("buttons must be a list of strings")
    shot = s.get("shot")
    if shot is not None:
        if not isinstance(shot, dict):
            errors.append("shot must be an object")
        else:
            if shot.get("weapon") is not None and not (
                    isinstance(shot["weapon"], str)
                    and WEAPON_RE.match(shot["weapon"])):
                errors.append("shot.weapon is not a weapon slug")
            if shot.get("hit") is not None and not isinstance(shot["hit"], bool):
                errors.append("shot.hit must be bool")
            if shot.get("damage") is not None and not (
                    _is_num(shot["damage"]) and shot["damage"] >= 0):
                errors.append("shot.damage must be a number >= 0")
    if s.get("enemy_visible") is not None and not isinstance(s["enemy_visible"], bool):
        errors.append("enemy_visible must be bool")
    return _result(errors, warnings)


def validate_scenario(s):
    errors, warnings = [], []
    if not isinstance(s, dict):
        return _result(["scenario is not an object"], warnings)
    if s.get("schema") != "cstl.run_it_back.scenario/1":
        errors.append(f"schema {s.get('schema')!r} != cstl.run_it_back.scenario/1")
    for k in ("victim_pos", "victim_ang", "killer_pos", "killer_ang"):
        if not _vec3(s.get(k)):
            errors.append(f"{k} must be [x, y, z] numbers")
    if isinstance(s.get("map"), str) and not MAP_RE.match(s["map"]):
        errors.append("map is not a map slug")
    return _result(errors, warnings)


def is_example_source(source):
    """True when data must be labelled EXAMPLE everywhere it surfaces."""
    return source in EXAMPLE_SOURCES
