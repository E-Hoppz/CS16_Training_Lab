"""CSDOGTAG tracker frontend: server-rendered HTML, stdlib only.

Original markup/CSS, no Valve assets, no external requests (inline CSS,
no JS, no fonts, no images), so pages work on any small host and under a
strict CSP. Every value from the store is HTML-escaped here; display
names and map/mode strings are attacker-controlled until Steam OpenID
exists, so nothing reaches a page unescaped.

Privacy rules shown on the pages match the store: private by default,
only opted-in players appear anywhere public, and a private profile or
session renders the exact same 404 page as an unknown one.

Sample honesty: when CSDOGTAG_SITE_LABEL is set (local preview), every
page carries that banner. Sample players are also named SAMPLE_* in the
data itself. Real hooks data is shown only as anonymized aggregates on
/hooks-preview, labeled automated/not human tested/private by default.
"""
import html
from urllib.parse import quote

CSS = """
:root{color-scheme:dark}
*{box-sizing:border-box}
body{margin:0;background:#101410;color:#e8ead9;
 font:16px/1.55 system-ui,-apple-system,"Segoe UI",sans-serif}
a{color:#b7d977}
header,main,footer{max-width:960px;margin:0 auto;padding:0 20px}
header{padding-top:28px}
.brand{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:30px;
 letter-spacing:3px;color:#e8ead9;text-decoration:none}
.brand span{color:#b7d977}
.tag{color:#a9b39a;margin:4px 0 14px}
nav{display:flex;flex-wrap:wrap;gap:8px;margin:14px 0 22px}
nav a{border:1px solid #3a4636;border-radius:6px;padding:6px 14px;
 text-decoration:none;background:#171d16}
nav a:hover{border-color:#b7d977}
.banner{border:1px solid #c9a227;background:#2a2410;color:#f2dd9a;
 border-radius:8px;padding:10px 14px;margin:0 0 20px;font-weight:600}
.card{border:1px solid #3a4636;border-radius:10px;background:#171d16;
 padding:18px 20px;margin:0 0 18px}
h1{font-size:26px;margin:0 0 8px}
h2{font-size:19px;margin:0 0 10px}
.muted{color:#a9b39a}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));
 gap:12px;margin:14px 0}
.stat{border:1px solid #3a4636;border-radius:8px;padding:12px;background:#101410}
.stat b{display:block;font-size:24px;color:#b7d977}
.stat span{color:#a9b39a;font-size:13px;text-transform:uppercase;
 letter-spacing:1px}
table{width:100%;border-collapse:collapse;margin:10px 0}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid #2c362a}
th{color:#a9b39a;font-size:13px;text-transform:uppercase;letter-spacing:1px}
td.num,th.num{text-align:right}
.pill{display:inline-block;border:1px solid #3a4636;border-radius:999px;
 padding:1px 10px;font-size:13px;color:#cfe0b4;margin:0 4px 4px 0}
.pill.warn{border-color:#c9a227;color:#f2dd9a}
.empty{border:1px dashed #3a4636;border-radius:10px;padding:26px;
 text-align:center;color:#a9b39a;margin:0 0 18px}
form.filters{display:flex;flex-wrap:wrap;gap:10px;align-items:end;margin:12px 0}
label{font-size:13px;color:#a9b39a;text-transform:uppercase;letter-spacing:1px}
select,button,input[type=text]{background:#101410;color:#e8ead9;
 border:1px solid #3a4636;border-radius:6px;padding:8px 10px;font-size:15px}
button{cursor:pointer;background:#22301d}
button.danger{background:#3a1d1d;border-color:#7a3a3a}
form.stack{display:grid;gap:10px;justify-items:start;margin:12px 0}
label.check{text-transform:none;letter-spacing:0;font-size:15px;
 color:#e8ead9}
footer{color:#a9b39a;font-size:14px;padding-top:10px;padding-bottom:36px}
code{font-family:ui-monospace,Menlo,Consolas,monospace;color:#cfe0b4}
"""

METRIC_LABELS = {
    "kills": "Kills", "deaths": "Deaths", "kd": "K/D",
    "accuracy_pct": "Accuracy %", "clutch_wins": "Clutch wins",
    "util_score": "Utility score", "best_chain": "Best chain",
    "trades": "Trades", "sessions": "Sessions",
}

VERIFICATION_LABELS = {
    "server_verified": "Server verified",
    "demo_verified": "Demo verified",
    "client_reported": "Client reported",
    "server_reported_unverified": "Server reported, unverified",
}


def esc(value):
    return html.escape("" if value is None else str(value), quote=True)


def _fmt(value):
    if value is None:
        return "-"
    if isinstance(value, float):
        return f"{value:g}"
    return str(value)


def _dur(seconds):
    try:
        s = int(round(float(seconds)))
    except (TypeError, ValueError):
        return "-"
    return f"{s // 60}m {s % 60:02d}s" if s >= 60 else f"{s}s"


def page(title, body, site_label=None, auth_id=None, mock_auth=False):
    banner = (f'<p class="banner">{esc(site_label)}</p>'
              if site_label else "")
    if auth_id:
        auth_link = '<a href="/account">Your account</a>'
    elif mock_auth:
        auth_link = '<a href="/login">Sign in (MOCK, local only)</a>'
    else:
        auth_link = '<a href="/login">Sign in</a>'
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="robots" content="noindex">
<title>{esc(title)} - CSDOGTAG</title>
<style>{CSS}</style>
</head>
<body>
<header>
<a class="brand" href="/">CS<span>DOGTAG</span></a>
<p class="tag">One tag across CS 1.6, Source, and CS2. Training and match
stats, private by default, public only if you opt in.</p>
<nav>
<a href="/">Home</a>
<a href="/leaderboard">Leaderboard</a>
<a href="/hooks-preview">Hooks preview</a>
<a href="/privacy">Privacy and opt-in</a>
<a href="/api">API</a>
{auth_link}
</nav>
{banner}
</header>
<main>
{body}
</main>
<footer>
<p>CSDOGTAG is a FrogHouse Records / CSTL training project. Not affiliated
with Valve. Counter-Strike is a trademark of Valve Corporation.
Public pages show opted-in players only.</p>
</footer>
</body>
</html>
"""


def _session_rows(sessions, show_player=False):
    rows = []
    for s in sessions:
        m = s.get("metrics") or {}
        player = ""
        if show_player:
            name = s.get("display_name") or s["steam_id64"]
            player = (f'<td><a href="/profile/{quote(s["steam_id64"])}">'
                      f'{esc(name)}</a></td>')
        rows.append(
            "<tr>"
            f'{player}<td><a href="/session/{quote(s["event_id"])}">'
            f'{esc(s["mode"])}</a></td>'
            f'<td>{esc(s["map"])}</td><td>{esc(s["game"])}</td>'
            f'<td class="num">{esc(_dur(s["dur_s"]))}</td>'
            f'<td class="num">{esc(_fmt(m.get("kills")))}'
            f' / {esc(_fmt(m.get("deaths")))}</td>'
            f'<td>{esc(VERIFICATION_LABELS.get(s["verification_level"], s["verification_level"]))}</td>'
            "</tr>")
    head_player = "<th>Player</th>" if show_player else ""
    return (f"<table><thead><tr>{head_player}<th>Mode / drill</th>"
            "<th>Map</th><th>Game</th><th class=\"num\">Length</th>"
            "<th class=\"num\">K / D</th><th>Source</th></tr></thead>"
            f"<tbody>{''.join(rows)}</tbody></table>")


def home(public_stats, recent, site_label=None, auth_id=None,
         mock_auth=False):
    if recent:
        recent_html = ('<div class="card"><h2>Recent public sessions</h2>'
                       + _session_rows(recent, show_player=True) + "</div>")
    else:
        recent_html = ('<div class="empty"><h2>No public sessions yet</h2>'
                       "<p>Sessions stay private until a player opts in, "
                       "so an empty list here is the privacy default "
                       "working, not missing data.</p></div>")
    signin_note = (
        "On this local preview, a clearly labelled MOCK sign-in lets you "
        "test the opt-in, opt-out, and delete buttons. It proves nothing "
        "and real Steam sign-in is not live yet."
        if mock_auth else
        "Real Steam sign-in is not live yet, so opt-in changes stay "
        "gated until it ships.")
    body = f"""
<div class="card">
<h1>Your tag. Your stats. Your call.</h1>
<p>CSDOGTAG carries one identity across Counter-Strike 1.6, Source, and
CS2 training: drills, utility work, clutch reps, and matches. Nothing
about you is public unless you opt in. Read
<a href="/privacy">privacy and opt-in</a> before anything goes live.</p>
<div class="grid">
<div class="stat"><b>{esc(public_stats["public_players"])}</b>
<span>Public players</span></div>
<div class="stat"><b>{esc(public_stats["public_sessions"])}</b>
<span>Public sessions</span></div>
<div class="stat"><b>Private</b><span>Default for everyone</span></div>
</div>
<p class="muted">Counts above cover opted-in players only. Private
players are not counted, listed, or searchable here.</p>
</div>
{recent_html}
<div class="card">
<h2>How a session gets here</h2>
<p>A CSTL server or drill reports a finished session to the tracker.
It lands <strong>private</strong>. Only after the player proves the
Steam account is theirs and opts in do profile, leaderboard, and
session pages show it. {signin_note} See
<a href="/privacy">privacy and opt-in</a>.</p>
</div>
"""
    return page("Home", body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def leaderboard(board, modes, metric, mode, site_label=None,
                auth_id=None, mock_auth=False):
    metric_opts = "".join(
        f'<option value="{esc(k)}"{" selected" if k == metric else ""}>'
        f'{esc(v)}</option>' for k, v in METRIC_LABELS.items())
    mode_opts = '<option value="">All modes</option>' + "".join(
        f'<option value="{esc(m)}"{" selected" if m == mode else ""}>'
        f'{esc(m)}</option>' for m in modes)
    entries = board["entries"]
    if entries:
        rows = []
        for e in entries:
            name = e.get("display_name") or e["steam_id64"]
            rows.append(
                f'<tr><td class="num">{esc(e["rank"])}</td>'
                f'<td><a href="/profile/{quote(e["steam_id64"])}">'
                f'{esc(name)}</a></td>'
                f'<td class="num"><strong>{esc(_fmt(e["value"]))}</strong></td>'
                f'<td class="num">{esc(e["sessions"])}</td>'
                f'<td class="num">{esc(_fmt(e["kd"]))}</td>'
                f'<td class="num">{esc(_fmt(e["accuracy_pct"]))}</td></tr>')
        table = ("<table><thead><tr><th class=\"num\">Rank</th>"
                 "<th>Player</th>"
                 f'<th class="num">{esc(METRIC_LABELS.get(metric, metric))}</th>'
                 "<th class=\"num\">Sessions</th><th class=\"num\">K/D</th>"
                 "<th class=\"num\">Accuracy %</th></tr></thead>"
                 f"<tbody>{''.join(rows)}</tbody></table>")
    else:
        table = ('<div class="empty"><h2>No public entries for this view</h2>'
                 "<p>Either nobody has opted in yet, or no opted-in player "
                 "has a session in this mode. Private players never appear "
                 "here, even with higher numbers.</p></div>")
    scope = f" in {esc(mode)}" if mode else ""
    body = f"""
<div class="card">
<h1>Leaderboard{scope}</h1>
<p class="muted">Opted-in players only, ranked by
{esc(METRIC_LABELS.get(metric, metric))}. Children do not get public
rankings. Sample players, when shown in a local preview, are labeled
SAMPLE in their names and are not real people.</p>
<form class="filters" method="get" action="/leaderboard">
<label>Metric<br><select name="metric">{metric_opts}</select></label>
<label>Mode<br><select name="mode">{mode_opts}</select></label>
<button type="submit">Show</button>
</form>
{table}
</div>
"""
    return page("Leaderboard", body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def profile(prof, site_label=None, auth_id=None, mock_auth=False):
    name = prof.get("display_name") or prof["steam_id64"]
    totals = prof.get("totals") or {}
    stat_cards = [
        (prof["sessions"], "Sessions"),
        (_dur(prof["total_dur_s"]), "Time tracked"),
        (_fmt(totals.get("kills")), "Kills"),
        (_fmt(totals.get("deaths")), "Deaths"),
        (_fmt(prof["kd"]), "K/D"),
        (_fmt(prof["accuracy_pct"]), "Accuracy %"),
    ]
    cards = "".join(
        f'<div class="stat"><b>{esc(v)}</b><span>{esc(k)}</span></div>'
        for v, k in stat_cards)

    def bucket_table(title, bucket):
        if not bucket:
            return ""
        rows = "".join(
            f'<tr><td>{esc(k)}</td><td class="num">{esc(v["sessions"])}</td>'
            f'<td class="num">{esc(v["kills"])}</td>'
            f'<td class="num">{esc(v["deaths"])}</td></tr>'
            for k, v in sorted(bucket.items()))
        return (f'<div class="card"><h2>{esc(title)}</h2><table><thead><tr>'
                "<th>Name</th><th class=\"num\">Sessions</th>"
                "<th class=\"num\">Kills</th><th class=\"num\">Deaths</th>"
                f"</tr></thead><tbody>{rows}</tbody></table></div>")

    recent = prof.get("recent") or []
    recent_html = ('<div class="card"><h2>Recent sessions and drills</h2>'
                   + _session_rows(recent) + "</div>") if recent else (
        '<div class="empty"><h2>No sessions yet</h2><p>This player opted '
        "in but has no tracked sessions so far.</p></div>")
    body = f"""
<div class="card">
<h1>{esc(name)}</h1>
<p><span class="pill">Public profile, opted in</span>
<span class="pill">SteamID64 {esc(prof["steam_id64"])}</span></p>
<div class="grid">{cards}</div>
<p class="muted">Totals combine every game and mode this player tracked.
Open a session below for the drill or match detail behind a number.</p>
</div>
{recent_html}
{bucket_table("By mode", prof.get("by_mode"))}
{bucket_table("By map", prof.get("by_map"))}
{bucket_table("By game", prof.get("by_game"))}
"""
    return page(name, body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def session_detail(sess, site_label=None, auth_id=None, mock_auth=False):
    name = sess.get("display_name") or sess["steam_id64"]
    metrics = sess.get("metrics") or {}
    rows = "".join(
        f'<tr><td>{esc(k)}</td><td class="num">{esc(_fmt(v))}</td></tr>'
        for k, v in sorted(metrics.items()))
    ended = (f'<span class="pill">Ended {esc(sess["ended_at"])}</span>'
             if sess.get("ended_at") else "")
    body = f"""
<div class="card">
<h1>{esc(sess["mode"])} on {esc(sess["map"])}</h1>
<p><a href="/profile/{quote(sess["steam_id64"])}">{esc(name)}</a></p>
<p><span class="pill">{esc(sess["game"])}</span>
<span class="pill">Length {esc(_dur(sess["dur_s"]))}</span>
<span class="pill">{esc(VERIFICATION_LABELS.get(sess["verification_level"], sess["verification_level"]))}</span>
{ended}</p>
<p class="muted">Verification says how this session was reported.
Server or demo verified outranks client reported. Unverified server
reports stay labeled until a verified source replaces them.</p>
<table><thead><tr><th>Metric</th><th class="num">Value</th></tr></thead>
<tbody>{rows}</tbody></table>
<p class="muted">Session id <code>{esc(sess["event_id"])}</code>.
Only sessions from opted-in players have a public page.</p>
</div>
"""
    return page(f'{sess["mode"]} on {sess["map"]}', body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def privacy(site_label=None, auth_id=None, mock_auth=False):
    if mock_auth:
        auth_note = """<p><span class="pill warn">MOCK sign-in, local only</span> On this local preview the opt-in, opt-out, and
delete-my-data buttons work behind a mock sign-in where you type a
SteamID64. That proves nothing about who you are, which is exactly why
it is local only and labelled MOCK on every screen it touches.
<span class="pill warn">Real Steam sign in: Not live yet</span>
When this goes public, those same buttons unlock only after Steam
sign-in proves the account is yours. Try them from
<a href="/login">the sign-in page</a>.</p>"""
    else:
        auth_note = """<p><span class="pill warn">Real Steam sign in:
Not live yet</span> Changing opt-in, and deleting your data, unlock
only after Steam sign-in proves the account is yours. Until then those
actions stay disabled on purpose, rather than letting anyone flip
someone else's privacy.</p>"""
    body = f"""
<div class="card">
<h1>Privacy and opt-in</h1>
<p><strong>Private is the default.</strong> A session reported to
CSDOGTAG is stored privately. It does not appear on a profile,
leaderboard, or session page, and the player is not counted in public
totals, until that player opts in. Asking for a private profile gives
the same answer as asking for a player who does not exist, so nobody
can probe who is tracked.</p>
<h2>What is stored</h2>
<ul>
<li>SteamID64, and a display name if one is provided.</li>
<li>Finished-session metrics: game, mode or drill, map, length, and
numbers like kills, deaths, shots, accuracy inputs, utility score,
rounds, and clutch wins.</li>
<li>How the session was reported: server verified, demo verified,
client reported, or server reported and unverified.</li>
<li>If you sign in: a hashed sign-in session record (never the cookie
itself, never a Steam password; Steam sign-in happens on Steam's own
site and only tells us your SteamID64).</li>
</ul>
<p>No chat content is stored. No passwords are stored. Position and
input telemetry from CSTL hooks stays in server-side logs for training
review; it is not published per player here.</p>
<h2>Opting in and out</h2>
<p>Opt-in means: profile page, leaderboard entries, and session pages
become public under your display name. Opting out hides all of it
again. Ingest can never silently revoke an opt-in, and a private
session import never downgrades a public player.</p>
{auth_note}
<p>Children do not get public rankings. Steam sign-in does not tell us
anyone's age, so opting in asks you to confirm you are not a child, we
never ask for a date of birth, and a profile reported as a child's
comes off public ranking.</p>
<h2>Deleting your data</h2>
<p>Delete-my-data removes your player record, every session you own,
and every sign-in session, in one step. It cannot be undone, and after
it your profile answers exactly like a player who never existed. If a
server reports a new session for you later, it lands private again,
the same as everyone.</p>
<h2>Retention</h2>
<p><span class="pill warn">Decision pending</span> A retention period
for private sessions must be chosen and written here before public
launch. Until that decision exists, treat this page as a local preview
of the policy, not the final policy.</p>
</div>
"""
    return page("Privacy and opt-in", body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def hooks_preview(summary, site_label=None, auth_id=None,
                  mock_auth=False):
    if not summary:
        body = """
<div class="empty"><h1>Hooks preview unavailable</h1>
<p>No anonymized hooks summary is bundled with this deployment yet.
Generate one with <code>python3 -m src.hooks_summary</code> from a real
CSTL hooks log. Raw logs, names, and SteamIDs are never published.</p>
</div>
"""
        return page("Hooks preview", body, site_label, auth_id=auth_id, mock_auth=mock_auth)
    by_type = summary.get("by_type") or {}
    type_rows = "".join(
        f'<tr><td>{esc(k)}</td><td class="num">{esc(v)}</td></tr>'
        for k, v in sorted(by_type.items(), key=lambda kv: -kv[1]))
    human = summary.get("human_flush_summary") or {}
    sess = summary.get("session_line") or {}
    zones = summary.get("position_zones") or {}
    zone_pills = "".join(
        f'<span class="pill">{esc(k)} {esc(v)}</span>'
        for k, v in sorted(zones.items(), key=lambda kv: -kv[1]))
    roam = summary.get("bot_roam_verdicts") or {}
    roam_text = ", ".join(f"{esc(k)} {esc(v)}" for k, v in
                          sorted(roam.items(), key=lambda kv: -kv[1]))
    body = f"""
<div class="card">
<h1>CSTL hooks preview</h1>
<p><span class="pill warn">Real local automated test</span>
<span class="pill warn">Not human tested</span>
<span class="pill">Private by default</span></p>
<p>{esc(summary.get("provenance", ""))} These are anonymized counts
from that run: no names, no SteamIDs, no positions published. This is
proof the hooks emit real telemetry, not public player stats, and the
human session from the run imported into the tracker as private, so it
does not appear on any profile or leaderboard.</p>
<div class="grid">
<div class="stat"><b>{esc(summary.get("total_lines"))}</b>
<span>JSONL lines</span></div>
<div class="stat"><b>{esc(summary.get("bad_lines"))}</b>
<span>Bad lines</span></div>
<div class="stat"><b>{esc(summary.get("map", "-"))}</b>
<span>Map</span></div>
<div class="stat"><b>{esc(_fmt(human.get("shots")))}</b>
<span>Human shots in flush summary</span></div>
<div class="stat"><b>{esc(_fmt(sess.get("rounds_won")))} /
{esc(_fmt(sess.get("rounds")))}</b>
<span>Human rounds won / played</span></div>
<div class="stat"><b>{esc(_dur(sess.get("dur_s")))}</b>
<span>Session length</span></div>
</div>
</div>
<div class="card"><h2>Event types emitted</h2>
<table><thead><tr><th>Type</th><th class="num">Lines</th></tr></thead>
<tbody>{type_rows}</tbody></table>
<p class="muted">Bot roaming verdicts: {roam_text or "-"}.
Position samples by zone (bots and human together, zone tuning still
owed by a human walk):</p>
<p>{zone_pills}</p>
</div>
"""
    return page("Hooks preview", body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def login(site_label=None, auth_id=None, mock_auth=False, error=None):
    error_html = (f'<p class="banner">{esc(error)}</p>' if error else "")
    if auth_id:
        inner = f"""
<p>You are signed in as SteamID64 <code>{esc(auth_id)}</code>.
Go to <a href="/account">your account</a> for opt-in, opt-out, and
delete-my-data.</p>"""
    elif mock_auth:
        inner = """
<p><span class="pill warn">MOCK sign-in, local only</span></p>
<p>This local preview has no real Steam sign-in yet. Type a SteamID64
to test the account buttons as that player. Anyone can type any ID
here, so this proves nothing and must never be enabled on a public
site. Real Steam sign-in will send you to Steam's own site, where your
password never touches CSDOGTAG, and Steam will tell us only your
SteamID64.</p>
<form class="stack" method="post" action="/login/mock">
<label>SteamID64 (MOCK)<br>
<input type="text" name="steam_id64" inputmode="numeric"
 autocomplete="off" placeholder="7656119..."></label>
<button type="submit">MOCK sign in (local only)</button>
</form>"""
    else:
        inner = """
<p><span class="pill warn">Real Steam sign in: Not live yet</span></p>
<p>Sign-in through Steam is designed but not switched on. When it
ships, this page sends you to Steam's own site to sign in; your Steam
password never touches CSDOGTAG, and Steam tells us only your
SteamID64. Until then, opt-in, opt-out, and delete-my-data stay
disabled rather than trusting a typed ID. Your stats stay private by
default either way. See <a href="/privacy">privacy and opt-in</a>.</p>"""
    body = f"""
<div class="card">
<h1>Sign in</h1>
{error_html}
{inner}
</div>
"""
    return page("Sign in", body, site_label,
                auth_id=auth_id, mock_auth=mock_auth)


def account(steam_id64, player, session_count, csrf_token,
            site_label=None, mock_auth=False, method="mock",
            message=None):
    """Signed-in player's own controls. Only ever rendered for the
    session's own steam_id64; there is no target parameter to tamper
    with, which is the point."""
    if player is None:
        status = ("No tracked sessions yet. Signing in alone created no "
                  "player record. Opting in below creates a public, "
                  "empty profile; staying signed in and doing nothing "
                  "keeps you unlisted.")
        public = False
    elif player["public_opt_in"]:
        status = ("Your profile, leaderboard entries, and session pages "
                  "are public right now.")
        public = True
    else:
        status = ("Your stats are private right now. Your profile "
                  "answers exactly like a player who does not exist.")
        public = False
    mock_note = ('<p><span class="pill warn">MOCK sign-in, local only</span> This session came from the local mock sign-in '
                 'and proves nothing. Real Steam sign-in is not live '
                 'yet.</p>') if method == "mock" else ""
    message_html = (f'<p class="banner">{esc(message)}</p>'
                    if message else "")
    name = (player or {}).get("display_name")
    name_html = f" ({esc(name)})" if name else ""
    body = f"""
<div class="card">
<h1>Your account</h1>
{message_html}
{mock_note}
<p>Signed in as SteamID64 <code>{esc(steam_id64)}</code>{name_html}.
Tracked sessions: {esc(session_count)}.
<span class="pill">{'Public, opted in' if public else 'Private'}</span></p>
<p>{esc(status)}</p>
<p class="muted">These buttons only ever act on your own SteamID64,
the one this session signed in as. There is no way to point them at
another player.</p>
</div>
<div class="card">
<h2>Make my profile public</h2>
<p>Opt-in shows your profile page, leaderboard entries, and session
pages under your display name. Children do not get public rankings,
and Steam does not tell us your age, so confirm below. We never ask
for a date of birth.</p>
<form class="stack" method="post" action="/account/opt-in">
<input type="hidden" name="csrf_token" value="{esc(csrf_token)}">
<label class="check"><input type="checkbox" name="adult_confirmed"
 value="yes"> I confirm I am not a child and I want my stats public.
</label>
<button type="submit">Opt in, make me public</button>
</form>
</div>
<div class="card">
<h2>Make my profile private</h2>
<p>Opt-out hides your profile, leaderboard entries, and session pages
again. Your sessions stay stored privately for your own history.</p>
<form class="stack" method="post" action="/account/opt-out">
<input type="hidden" name="csrf_token" value="{esc(csrf_token)}">
<button type="submit">Opt out, make me private</button>
</form>
</div>
<div class="card">
<h2>Delete my data</h2>
<p>This removes your player record, every session you own, and every
sign-in session, immediately and permanently. It cannot be undone.
Afterward your profile answers exactly like a player who never
existed. If a server reports a new session for you later, it lands
private again.</p>
<form class="stack" method="post" action="/account/delete">
<input type="hidden" name="csrf_token" value="{esc(csrf_token)}">
<label class="check"><input type="checkbox" name="confirm"
 value="yes"> Yes, delete my player record and all my sessions.
</label>
<button class="danger" type="submit">Delete my data</button>
</form>
</div>
<div class="card">
<h2>Sign out</h2>
<form class="stack" method="post" action="/logout">
<input type="hidden" name="csrf_token" value="{esc(csrf_token)}">
<button type="submit">Sign out</button>
</form>
</div>
"""
    return page("Your account", body, site_label,
                auth_id=steam_id64, mock_auth=mock_auth)


def message_page(title, heading, text, site_label=None, auth_id=None,
                 mock_auth=False):
    body = f"""
<div class="card">
<h1>{esc(heading)}</h1>
<p>{esc(text)}</p>
<p><a href="/">Go home</a> or read
<a href="/privacy">privacy and opt-in</a>.</p>
</div>
"""
    return page(title, body, site_label,
                auth_id=auth_id, mock_auth=mock_auth)


def not_public(site_label=None, auth_id=None, mock_auth=False):
    body = """
<div class="empty">
<h1>Not public</h1>
<p>This profile or session is private, or it does not exist. Both look
the same on purpose: private players cannot be probed or enumerated.
If this is you, your stats stay hidden until you sign in and opt in
from your account page. See
<a href="/privacy">privacy and opt-in</a>.</p>
<p><a href="/leaderboard">Back to the leaderboard</a></p>
</div>
"""
    return page("Not public", body, site_label, auth_id=auth_id, mock_auth=mock_auth)


def not_found(site_label=None, auth_id=None, mock_auth=False):
    body = """
<div class="empty"><h1>Page not found</h1>
<p>That page does not exist here. <a href="/">Go home</a> or check the
<a href="/leaderboard">leaderboard</a>.</p></div>
"""
    return page("Not found", body, site_label, auth_id=auth_id, mock_auth=mock_auth)
