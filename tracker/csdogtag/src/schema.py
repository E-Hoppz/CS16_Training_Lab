"""CSDOGTAG telemetry schema v1: validation + legacy gamemodes adapter.

Original code, MIT. No Valve assets. Stdlib only.

Two input shapes are accepted and normalised to one canonical session:

1. Canonical v1 (what new producers should send):
   {"schema_version": 1, "event_id": "unique-id", "source_surface": "cs16",
    "verification_level": "server_verified", "public_opt_in": true,
    "steam_id64": "7656119...", "display_name": "optional",
    "game": "cs16", "mode": "stop", "map": "de_dust2", "dur_s": 612.0,
    "ended_at": "2026-12-21T01:00:00Z",
    "metrics": {"kills": 20, "deaths": 9, ...}}

2. Legacy cstl_gamemodes.jsonl line (AMXX log_to_file, file write still
   unverified on hardware): flat fields, "steamid" in STEAM_x:y:z,
   [U:1:n] or SteamID64 form, metrics at top level. Legacy lines carry no
   consent flag, so they default to public_opt_in=False (private until the
   player opts in) and verification_level="server_reported_unverified".
"""
import hashlib
import json
import re

SCHEMA_VERSION = 1
SOURCE_SURFACES = {"cs16", "source", "cs2", "dreamcast", "website", "import"}
GAMES = {"cs16", "source", "cs2", "dreamcast"}
VERIFICATION_LEVELS = {
    "server_verified", "demo_verified", "client_reported",
    "server_reported_unverified",
}
# Modes shipped in cstl_gamemodes.sma plus room for Run It Back / match play.
KNOWN_MODES = {
    "stop", "trade", "crossfire", "transfer", "invasion", "lms",
    "clutch", "utility", "run_it_back", "match", "drill", "queue_coach",
}
# Whitelisted numeric metrics (from cstl_gamemodes.sma end_session()).
METRIC_FIELDS = {
    "kills", "deaths", "shots", "accurate_shots", "blocked", "trades",
    "trade_fails", "best_chain", "wave", "clutch_wins", "isolated",
    "util_dmg", "cf_exposures", "cf_kills_under", "cf_peek_kills",
    "util_throws", "util_executes", "util_hits", "util_kills",
    "util_score", "util_best_delay_s",
    # Forward room for match/demo producers; still numeric-only.
    "assists", "damage", "rounds", "rounds_won", "headshots",
    "entry_kills", "entry_deaths", "adr", "kast_pct",
}
MAX_METRIC = 10_000_000
STEAM64_BASE = 76561197960265728
_RE_STEAM2 = re.compile(r"^STEAM_[0-5]:([01]):(\d{1,10})$")
_RE_STEAM3 = re.compile(r"^\[U:1:(\d{1,10})\]$")
_RE_STEAM64 = re.compile(r"^7656119\d{10}$")
_RE_SLUG = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,63}$")
_RE_MAP = re.compile(r"^[A-Za-z0-9_\-]{1,64}$")
_RE_EVENT_ID = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_\-:.]{0,127}$")


class ValidationError(ValueError):
    pass


def steam_id_to_64(raw):
    """STEAM_x:y:z / [U:1:n] / SteamID64 -> SteamID64 string, or raise."""
    if isinstance(raw, int):
        raw = str(raw)
    if not isinstance(raw, str):
        raise ValidationError("steam id must be a string")
    raw = raw.strip()
    if _RE_STEAM64.match(raw):
        return raw
    m = _RE_STEAM2.match(raw)
    if m:
        return str(STEAM64_BASE + int(m.group(2)) * 2 + int(m.group(1)))
    m = _RE_STEAM3.match(raw)
    if m:
        return str(STEAM64_BASE + int(m.group(1)))
    raise ValidationError(f"unrecognised steam id format: {raw!r}")


def _num(value, field, integer=False):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValidationError(f"{field} must be a number")
    if value < 0 or value > MAX_METRIC:
        raise ValidationError(f"{field} out of range: {value}")
    return int(value) if integer else float(value)


def _clean_metrics(raw):
    if not isinstance(raw, dict):
        raise ValidationError("metrics must be an object")
    unknown = set(raw) - METRIC_FIELDS
    if unknown:
        raise ValidationError(f"unknown metric fields: {sorted(unknown)}")
    out = {}
    for k, v in raw.items():
        out[k] = _num(v, k, integer=(k not in ("util_best_delay_s", "adr", "kast_pct")))
    if out.get("accurate_shots", 0) > out.get("shots", 0) and "shots" in out:
        raise ValidationError("accurate_shots cannot exceed shots")
    return out


def _slug(value, field, allowed=None):
    if not isinstance(value, str) or not _RE_SLUG.match(value):
        raise ValidationError(f"{field} must be a lowercase slug")
    if allowed is not None and value not in allowed:
        raise ValidationError(f"{field} not in {sorted(allowed)}: {value!r}")
    return value


def validate_event(raw):
    """Return a canonical session dict, or raise ValidationError."""
    if not isinstance(raw, dict):
        raise ValidationError("event must be a JSON object")
    if "schema_version" not in raw and "steamid" in raw:
        raw = _adapt_legacy(raw)
    if raw.get("schema_version") != SCHEMA_VERSION:
        raise ValidationError("schema_version must be 1")

    event_id = raw.get("event_id")
    if not isinstance(event_id, str) or not _RE_EVENT_ID.match(event_id):
        raise ValidationError("event_id required (1-128 chars, slug-like)")

    steam_id64 = steam_id_to_64(raw.get("steam_id64", ""))
    mode = _slug(raw.get("mode", ""), "mode")  # any slug; known list is advisory
    game = _slug(raw.get("game", "cs16"), "game", GAMES)
    source = _slug(raw.get("source_surface", "import"), "source_surface",
                   SOURCE_SURFACES)
    verification = _slug(raw.get("verification_level", "client_reported"),
                         "verification_level", VERIFICATION_LEVELS)
    map_name = raw.get("map", "")
    if not isinstance(map_name, str) or not _RE_MAP.match(map_name):
        raise ValidationError("map must be 1-64 chars [A-Za-z0-9_-]")
    dur_s = _num(raw.get("dur_s", 0), "dur_s")
    if dur_s > 86400:
        raise ValidationError("dur_s cannot exceed one day")
    opt_in = raw.get("public_opt_in", False)
    if not isinstance(opt_in, bool):
        raise ValidationError("public_opt_in must be a boolean")
    display = raw.get("display_name")
    if display is not None and (not isinstance(display, str)
                                or len(display) > 64):
        raise ValidationError("display_name must be a string <= 64 chars")
    ended_at = raw.get("ended_at")
    if ended_at is not None and (not isinstance(ended_at, str)
                                 or len(ended_at) > 40):
        raise ValidationError("ended_at must be an ISO-8601 string")
    metrics = _clean_metrics(raw.get("metrics", {}))
    if not metrics:
        raise ValidationError("metrics must not be empty")

    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": event_id,
        "steam_id64": steam_id64,
        "display_name": display,
        "source_surface": source,
        "verification_level": verification,
        "public_opt_in": opt_in,
        "game": game,
        "mode": mode,
        "map": map_name,
        "dur_s": dur_s,
        "ended_at": ended_at,
        "metrics": metrics,
    }


def _adapt_legacy(raw):
    """cstl_gamemodes.jsonl flat line -> canonical v1 (private by default)."""
    metrics = {k: raw[k] for k in METRIC_FIELDS if k in raw}
    # Deterministic id: re-importing the same file dedupes instead of
    # double-counting. Caveat: two genuinely identical sessions (same stats,
    # same duration) collapse into one; producers should send event_id.
    digest = hashlib.sha256(
        json.dumps(raw, sort_keys=True).encode()).hexdigest()[:32]
    return {
        "schema_version": SCHEMA_VERSION,
        "event_id": f"legacy-{digest}",
        "steam_id64": steam_id_to_64(raw.get("steamid", "")),
        "display_name": raw.get("display_name"),
        "source_surface": "cs16",
        "verification_level": "server_reported_unverified",
        "public_opt_in": bool(raw.get("public_opt_in", False)),
        "game": "cs16",
        "mode": raw.get("mode", ""),
        "map": raw.get("map", ""),
        "dur_s": raw.get("dur_s", 0),
        "ended_at": raw.get("ended_at"),
        "metrics": metrics,
    }
