"""Step 3: rebuilt drill. Scenario JSON -> CSTL 1.6 drill cfg + scenario card.
Bot placement uses CSTL prefire-style origin/angle lines; win = kill bot
win_target times. Engine limits stated, not faked: exact CS2 utility/health
copy is best-effort in GoldSrc.

Hardening (Dec 21): every interpolated string is sanitized before it lands
in a .cfg. Map/weapon must be slugs or the drill refuses to generate;
free-text names are stripped of quotes, semicolons and newlines so a
crafted player name cannot inject console commands into the drill cfg.
Example-source scenarios keep an EXAMPLE label in the cfg header.
"""
import json, re, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from validation import MAP_RE, WEAPON_RE, is_example_source, validate_scenario


def _clean_text(v, limit=48):
    return re.sub(r'[^A-Za-z0-9 _\-\[\].]', "", str(v))[:limit].strip() or "unknown"


def drill_cfg(s, findings=None):
    report = validate_scenario(s)
    if not report["ok"]:
        raise ValueError("invalid scenario: " + "; ".join(report["errors"]))
    if not MAP_RE.match(str(s["map"])) or not WEAPON_RE.match(str(s["weapon"])):
        raise ValueError("map/weapon must be slugs; refusing cfg generation")
    vp, va, kp, ka = s["victim_pos"], s["victim_ang"], s["killer_pos"], s["killer_ang"]
    label = " EXAMPLE DATA - not a real demo" if is_example_source(s["source"]) else ""
    lines = [
        f"// CSTL Run It Back drill {s['id']}  source={s['source']} map={s['map']} round={s['round']}{label}",
        f"// Lost duel: {_clean_text(s['killer'])} killed you with {s['weapon']}"
        f"{' (headshot)' if s['headshot'] else ''}",
        f"// Win condition: win this angle {s['win_target']} times, then timing varies.",
    ]
    for f in (findings or []):
        lines.append(f"// Focus: {f['code']} - {_clean_text(f['plain'], 120)}")
    lines += [
        f"map {s['map']}",
        "sv_cheats 1",
        "bot_kick; bot_quota 1; bot_difficulty 2; bot_stop 0; bot_chatter off",
        f"cstl_rib_scenario {s['id']}",
        f"cstl_rib_player_origin {vp[0]} {vp[1]} {vp[2]}",
        f"cstl_rib_player_angle {va[0]} {va[1]} {va[2]}",
        f"cstl_rib_bot_origin {kp[0]} {kp[1]} {kp[2]}",
        f"cstl_rib_bot_angle {ka[0]} {ka[1]} {ka[2]}",
        f"cstl_rib_bot_weapon {s['weapon']}",
        f"cstl_rib_win_target {s['win_target']}",
    ]
    for f in (findings or []):
        if WEAPON_RE.match(str(f.get("drill", ""))):
            lines.append(f"cstl_rib_focus {f['drill']}")
    lines.append(f'echo "[CSTL] Run It Back: {s["map"]} round {s["round"]} angle. Win it {s["win_target"]}x."')
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    s = json.load(open(sys.argv[1])); print(drill_cfg(s))
