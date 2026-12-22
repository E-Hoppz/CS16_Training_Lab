"""SQLite store for CSDOGTAG sessions. Stdlib only, MIT, original code.

Privacy rules baked in:
- A player row carries public_opt_in; the latest explicit opt-in value from
  ingest wins, but a legacy/private event never downgrades an opt-in.
- Leaderboards and public profiles only ever expose opted-in players.
- delete_player() removes the player and all sessions (privacy delete).
"""
import json
import sqlite3
import time
import threading
from datetime import datetime, timezone

LEADERBOARD_METRICS = {
    "kills", "deaths", "clutch_wins", "util_score", "best_chain",
    "trades", "sessions", "kd", "accuracy_pct",
}

_DDL = """
CREATE TABLE IF NOT EXISTS players (
  steam_id64 TEXT PRIMARY KEY,
  display_name TEXT,
  public_opt_in INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sessions (
  event_id TEXT PRIMARY KEY,
  steam_id64 TEXT NOT NULL REFERENCES players(steam_id64),
  source_surface TEXT NOT NULL,
  verification_level TEXT NOT NULL,
  game TEXT NOT NULL,
  mode TEXT NOT NULL,
  map TEXT NOT NULL,
  dur_s REAL NOT NULL DEFAULT 0,
  ended_at TEXT,
  metrics_json TEXT NOT NULL,
  received_at TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_sessions_player ON sessions(steam_id64);
CREATE INDEX IF NOT EXISTS idx_sessions_mode ON sessions(mode);
-- Sign-in sessions (src/auth.py). Only the SHA-256 hash of the cookie
-- token is stored, never the token itself. method is 'mock' today;
-- 'steam_openid' once real verification ships (STEAM-OPENID.md).
CREATE TABLE IF NOT EXISTS auth_sessions (
  token_hash TEXT PRIMARY KEY,
  steam_id64 TEXT NOT NULL,
  method TEXT NOT NULL,
  created_at TEXT NOT NULL,
  expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_auth_sessions_player
  ON auth_sessions(steam_id64);
"""


def _now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Store:
    def __init__(self, path=":memory:"):
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(_DDL)
            self._conn.commit()

    def close(self):
        with self._lock:
            self._conn.close()

    def ingest(self, event):
        """Insert one validated event. Returns 'inserted' or 'duplicate'."""
        with self._lock:
            cur = self._conn.cursor()
            cur.execute(
                "INSERT OR IGNORE INTO players VALUES (?,?,?,?,?)",
                (event["steam_id64"], event["display_name"],
                 int(event["public_opt_in"]), _now(), _now()))
            # Opt-in can be granted by ingest, never silently revoked by it;
            # revocation goes through set_opt_in / delete (account action).
            if event["public_opt_in"]:
                cur.execute(
                    "UPDATE players SET public_opt_in=1, updated_at=? "
                    "WHERE steam_id64=?", (_now(), event["steam_id64"]))
            if event["display_name"]:
                cur.execute(
                    "UPDATE players SET display_name=?, updated_at=? "
                    "WHERE steam_id64=?",
                    (event["display_name"], _now(), event["steam_id64"]))
            cur.execute(
                "INSERT OR IGNORE INTO sessions VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (event["event_id"], event["steam_id64"],
                 event["source_surface"], event["verification_level"],
                 event["game"], event["mode"], event["map"], event["dur_s"],
                 event["ended_at"], json.dumps(event["metrics"]), _now()))
            inserted = cur.rowcount == 1
            self._conn.commit()
            return "inserted" if inserted else "duplicate"

    def set_opt_in(self, steam_id64, opt_in):
        with self._lock:
            cur = self._conn.execute(
                "UPDATE players SET public_opt_in=?, updated_at=? "
                "WHERE steam_id64=?", (int(bool(opt_in)), _now(), steam_id64))
            self._conn.commit()
            return cur.rowcount == 1

    def ensure_player(self, steam_id64, opt_in):
        """Create the player row if a signed-in player opts in before any
        session was ever ingested for them. Explicit consent is the only
        caller; sign-in alone never creates a player row."""
        with self._lock:
            self._conn.execute(
                "INSERT OR IGNORE INTO players VALUES (?,?,?,?,?)",
                (steam_id64, None, int(bool(opt_in)), _now(), _now()))
            self._conn.commit()
        return self.set_opt_in(steam_id64, opt_in)

    def player(self, steam_id64):
        """Raw player row or None. Internal/account use only: public
        routes must go through profile(public_only=True) so private and
        unknown stay indistinguishable."""
        with self._lock:
            return self._player(steam_id64)

    def delete_player(self, steam_id64):
        """Delete-my-data: player row, every game session, and every
        sign-in session, in one transaction. Idempotent: deleting an
        already-gone player reports zeros, not an error."""
        with self._lock:
            cur = self._conn.cursor()
            cur.execute("DELETE FROM sessions WHERE steam_id64=?",
                        (steam_id64,))
            sessions = cur.rowcount
            cur.execute("DELETE FROM auth_sessions WHERE steam_id64=?",
                        (steam_id64,))
            auth_sessions = cur.rowcount
            cur.execute("DELETE FROM players WHERE steam_id64=?",
                        (steam_id64,))
            self._conn.commit()
            return {"player_deleted": cur.rowcount == 1,
                    "sessions_deleted": sessions,
                    "auth_sessions_deleted": auth_sessions}

    # -- sign-in sessions -------------------------------------------------
    def create_auth_session(self, token_hash, steam_id64, method,
                            expires_at):
        with self._lock:
            self._conn.execute(
                "INSERT INTO auth_sessions VALUES (?,?,?,?,?)",
                (token_hash, steam_id64, method, _now(), int(expires_at)))
            self._conn.commit()

    def auth_session(self, token_hash):
        """Live session for a token hash, or None. Expired rows are
        deleted on sight so the table cannot grow stale sessions."""
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM auth_sessions WHERE token_hash=?",
                (token_hash,)).fetchone()
            if row is None:
                return None
            if row["expires_at"] <= int(time.time()):
                self._conn.execute(
                    "DELETE FROM auth_sessions WHERE token_hash=?",
                    (token_hash,))
                self._conn.commit()
                return None
            return {"steam_id64": row["steam_id64"],
                    "method": row["method"],
                    "expires_at": row["expires_at"]}

    def delete_auth_session(self, token_hash):
        with self._lock:
            cur = self._conn.execute(
                "DELETE FROM auth_sessions WHERE token_hash=?",
                (token_hash,))
            self._conn.commit()
            return cur.rowcount == 1

    def _player(self, steam_id64):
        row = self._conn.execute(
            "SELECT * FROM players WHERE steam_id64=?",
            (steam_id64,)).fetchone()
        return dict(row) if row else None

    def profile(self, steam_id64, public_only=True):
        """Aggregated profile, or None if missing / not opted in (public)."""
        with self._lock:
            player = self._player(steam_id64)
            if player is None:
                return None
            if public_only and not player["public_opt_in"]:
                return None
            rows = self._conn.execute(
                "SELECT * FROM sessions WHERE steam_id64=? "
                "ORDER BY COALESCE(ended_at, received_at) DESC",
                (steam_id64,)).fetchall()
        totals, by_mode, by_map, by_game = {}, {}, {}, {}
        for r in rows:
            for k, v in json.loads(r["metrics_json"]).items():
                if isinstance(v, (int, float)):
                    totals[k] = totals.get(k, 0) + v
            for bucket, key in ((by_mode, r["mode"]), (by_map, r["map"]),
                                (by_game, r["game"])):
                b = bucket.setdefault(key, {"sessions": 0, "kills": 0,
                                            "deaths": 0})
                b["sessions"] += 1
                m = json.loads(r["metrics_json"])
                b["kills"] += m.get("kills", 0)
                b["deaths"] += m.get("deaths", 0)
        kills, deaths = totals.get("kills", 0), totals.get("deaths", 0)
        shots = totals.get("shots", 0)
        return {
            "steam_id64": steam_id64,
            "display_name": player["display_name"],
            "public_opt_in": bool(player["public_opt_in"]),
            "sessions": len(rows),
            "total_dur_s": round(sum(r["dur_s"] for r in rows), 1),
            "totals": totals,
            "kd": round(kills / deaths, 3) if deaths else float(kills),
            "accuracy_pct": (round(100 * totals.get("accurate_shots", 0)
                                   / shots, 2) if shots else None),
            "by_mode": by_mode, "by_map": by_map, "by_game": by_game,
            "recent": [{
                "event_id": r["event_id"], "game": r["game"],
                "mode": r["mode"], "map": r["map"], "dur_s": r["dur_s"],
                "ended_at": r["ended_at"],
                "verification_level": r["verification_level"],
                "metrics": json.loads(r["metrics_json"]),
            } for r in rows[:20]],
        }

    def leaderboard(self, metric="kills", mode=None, limit=25,
                    min_sessions=1):
        if metric not in LEADERBOARD_METRICS:
            raise ValueError(f"metric must be one of {sorted(LEADERBOARD_METRICS)}")
        limit = max(1, min(int(limit), 100))
        min_sessions = max(1, int(min_sessions))
        with self._lock:
            rows = self._conn.execute(
                "SELECT p.steam_id64, p.display_name, s.metrics_json "
                "FROM sessions s JOIN players p "
                "ON p.steam_id64 = s.steam_id64 "
                "WHERE p.public_opt_in = 1"
                + (" AND s.mode = ?" if mode else ""),
                (mode,) if mode else ()).fetchall()
        agg = {}
        for r in rows:
            a = agg.setdefault(r["steam_id64"], {
                "steam_id64": r["steam_id64"],
                "display_name": r["display_name"], "sessions": 0,
                "kills": 0, "deaths": 0, "shots": 0, "accurate_shots": 0,
                "clutch_wins": 0, "util_score": 0, "best_chain": 0,
                "trades": 0})
            m = json.loads(r["metrics_json"])
            a["sessions"] += 1
            for k in ("kills", "deaths", "shots", "accurate_shots",
                      "clutch_wins", "util_score", "trades"):
                a[k] += m.get(k, 0)
            a["best_chain"] = max(a["best_chain"], m.get("best_chain", 0))
        out = []
        for a in agg.values():
            if a["sessions"] < min_sessions:
                continue
            a["kd"] = round(a["kills"] / a["deaths"], 3) if a["deaths"] \
                else float(a["kills"])
            a["accuracy_pct"] = (round(100 * a["accurate_shots"] / a["shots"], 2)
                                 if a["shots"] else 0.0)
            a["value"] = a[metric]
            out.append(a)
        out.sort(key=lambda a: (-a["value"], -a["sessions"], a["steam_id64"]))
        for i, a in enumerate(out[:limit], 1):
            a["rank"] = i
        return {"metric": metric, "mode": mode, "entries": out[:limit]}

    def session(self, event_id, public_only=True):
        """One session by event_id, or None if missing / owner not opted in.

        Same None for private and unknown, so session URLs cannot be used
        to enumerate private players' activity.
        """
        with self._lock:
            row = self._conn.execute(
                "SELECT s.*, p.display_name, p.public_opt_in "
                "FROM sessions s JOIN players p "
                "ON p.steam_id64 = s.steam_id64 WHERE s.event_id = ?",
                (event_id,)).fetchone()
        if row is None:
            return None
        if public_only and not row["public_opt_in"]:
            return None
        return {
            "event_id": row["event_id"], "steam_id64": row["steam_id64"],
            "display_name": row["display_name"],
            "public_opt_in": bool(row["public_opt_in"]),
            "source_surface": row["source_surface"],
            "verification_level": row["verification_level"],
            "game": row["game"], "mode": row["mode"], "map": row["map"],
            "dur_s": row["dur_s"], "ended_at": row["ended_at"],
            "metrics": json.loads(row["metrics_json"]),
        }

    def recent_public_sessions(self, limit=10):
        """Newest sessions belonging to opted-in players only."""
        limit = max(1, min(int(limit), 50))
        with self._lock:
            rows = self._conn.execute(
                "SELECT s.event_id, s.steam_id64, s.game, s.mode, s.map, "
                "s.dur_s, s.ended_at, s.verification_level, s.metrics_json, "
                "p.display_name FROM sessions s JOIN players p "
                "ON p.steam_id64 = s.steam_id64 "
                "WHERE p.public_opt_in = 1 "
                "ORDER BY COALESCE(s.ended_at, s.received_at) DESC, "
                "s.event_id LIMIT ?", (limit,)).fetchall()
        return [{
            "event_id": r["event_id"], "steam_id64": r["steam_id64"],
            "display_name": r["display_name"], "game": r["game"],
            "mode": r["mode"], "map": r["map"], "dur_s": r["dur_s"],
            "ended_at": r["ended_at"],
            "verification_level": r["verification_level"],
            "metrics": json.loads(r["metrics_json"]),
        } for r in rows]

    def public_stats(self):
        """Counts safe for public pages: opted-in players/sessions only."""
        with self._lock:
            p = self._conn.execute(
                "SELECT COUNT(*) c FROM players WHERE public_opt_in=1"
            ).fetchone()
            s = self._conn.execute(
                "SELECT COUNT(*) c FROM sessions s JOIN players p "
                "ON p.steam_id64 = s.steam_id64 WHERE p.public_opt_in=1"
            ).fetchone()
        return {"public_players": p["c"], "public_sessions": s["c"]}

    def stats(self):
        with self._lock:
            p = self._conn.execute("SELECT COUNT(*) c FROM players").fetchone()
            s = self._conn.execute("SELECT COUNT(*) c FROM sessions").fetchone()
            o = self._conn.execute(
                "SELECT COUNT(*) c FROM players WHERE public_opt_in=1"
            ).fetchone()
        return {"players": p["c"], "sessions": s["c"],
                "public_players": o["c"]}
