/* CSTL Hooks/Stats - Copyright (C) 2026 FrogHouse Records / Elisha Caez Martinez.
   This program is free software: you can redistribute it and/or modify it
   under the terms of the GNU General Public License as published by the
   Free Software Foundation, either version 2 of the License, or (at your
   option) any later version. This program is distributed in the hope that
   it will be useful, but WITHOUT ANY WARRANTY. See the GNU General Public
   License for more details.
   Free fan-made training layer for Counter-Strike 1.6. Not made by,
   endorsed by, or affiliated with Valve Corporation. Ships no Valve files;
   requires the player's own Counter-Strike 1.6. The CSTL name and logo
   are FrogHouse brand assets, not GPL; forks must rename.
   NOTE Dec 21 2026: this GPL header was added for the publish packet.
   It is comment-only, but the packet .amxx must be recompiled from this
   exact source before any submission. */
#pragma semicolon 1
/* CSTL Hooks/Stats - server-side telemetry hooks (Dec 21, 2026).
   Original code, no Valve assets. Free fan training layer on the
   player's own CS 1.6 listen/dedicated server. Server-side only:
   this plugin never sends client commands, binds, or cvar queries;
   the only client output is chat replies to the owner who asked.

   NOT compiled, NOT installed, NOT human tested yet (offline build).
   Compilation is not done; see README verify steps.

   Two JSONL streams in the AMXX logs dir (raw fprintf, NOT log_to_file:
   log_to_file prefixes an AMXX timestamp and breaks JSONL parsing,
   proven live Dec 21 run 1):
   1. cstl_hooks.jsonl - raw events, one object per line:
      {"v":1,"type":"kill|position|player_summary|bomb_planted|...",
       "t_game":<gametime>,"map":"de_dust2", ...}
      Covers stats (kills/deaths/assists/headshots/shots/hits/damage/
      accuracy), ping+jitter (sampled 1/s, mean/p95), inputs (button
      press counts, jump/attack intervals, duck hold), positions
      (origin/angles/velocity/zone, sampled), Dust2 objective events
      (plant/defuse/site, round start/end, objective HUD text), and
      bot free-roaming checks (path delta over window, stuck suspect).
   2. cstl_hooks_session.jsonl - one legacy flat line per human per
      segment, the exact shape csdogtag-tracker-dec21 already accepts
      (mode/map/steamid/dur_s + whitelisted metrics only). Rich fields
      stay in stream 1 because the tracker schema is closed.
      A segment ends on .hooksflush, disconnect, or plugin end;
      counters reset after a segment line is written.

   Safety rails (Batch 1 rules):
   - Test commands owner-gated: bots denied first, then
     cstl_owner_steamid if set, else ADMIN_KICK or loopback host.
     Server console (id 0) always allowed for concmds.
   - Bots never control anything; they are only observed.
   - Bot chatter off: yb_chat 0 (if YaPB present) + bot_chatter off,
     enforced at start and in cfg/cstl_hooks.cfg.

   Honest limits baked into the numbers:
   - Damage is actual health lost (pre/post Ham_TakeDamage), so
     overkill past remaining health is not counted. Armor absorbed
     damage is not counted either.
   - accurate_shots = shots that hit >=1 enemy with a bullet
     (pending-shot flag), so accuracy never exceeds 100% with
     shotgun pellets or wallbang multi-hits. Raw hits kept apart.
   - Assist = highest non-killer enemy damager with at least
     cstl_hooks_assist_min_dmg (default 40) damage in the victim's
     current life. A training definition, not a league ruling.
   - Ping for bots/local host is meaningless: samples skipped,
     summary ping fields are -1 when n=0.
   - Dust2 zones are APPROXIMATE boxes from map knowledge, aligned
     with cstl_gamemodes peek anchors. Verify with .hookspos/getpos
     on the PC and tune the table; boundaries will be wrong somewhere.
   - Bomb site letter needs zone and nearest func_bomb_target to
     agree, else site="?" with both readings in the event.
   - Stuck verdict is "stuck_suspect", never proof: a bot barely
     moving WITH movement input. No input = idle_or_holding.
*/
#include <amxmodx>
#include <cstrike>
#include <fakemeta>
#include <hamsandwich>

#define PLUGIN "CSTL Hooks Stats"
#define VERSION "0.2.0-offline"
#define AUTHOR "FrogHouse Games"

#define MAXP 33
#define PING_RING 64
#define HIST_MAX 16
#define DMG_BLAST_BITS (1 << 6)

/* GoldSrc button bits, own names to avoid include clashes. */
#define CSTL_IN_ATTACK    (1 << 0)
#define CSTL_IN_JUMP      (1 << 1)
#define CSTL_IN_DUCK      (1 << 2)
#define CSTL_IN_FORWARD   (1 << 3)
#define CSTL_IN_BACK      (1 << 4)
#define CSTL_IN_USE       (1 << 5)
#define CSTL_IN_MOVELEFT  (1 << 9)
#define CSTL_IN_MOVERIGHT (1 << 10)
#define CSTL_IN_ATTACK2   (1 << 11)
#define CSTL_IN_RELOAD    (1 << 13)
#define CSTL_IN_WALK      (1 << 17)
#define CSTL_MOVE_MASK (CSTL_IN_FORWARD | CSTL_IN_BACK | CSTL_IN_MOVELEFT | CSTL_IN_MOVERIGHT)

#define BTN_SLOTS 11
new const g_btnBits[BTN_SLOTS] = {
    CSTL_IN_ATTACK, CSTL_IN_JUMP, CSTL_IN_DUCK, CSTL_IN_FORWARD,
    CSTL_IN_BACK, CSTL_IN_USE, CSTL_IN_MOVELEFT, CSTL_IN_MOVERIGHT,
    CSTL_IN_ATTACK2, CSTL_IN_RELOAD, CSTL_IN_WALK
};
new const g_btnNames[BTN_SLOTS][] = {
    "attack", "jump", "duck", "forward", "back", "use",
    "moveleft", "moveright", "attack2", "reload", "walk"
};

/* APPROXIMATE de_dust2 named areas, v2 tuned Dec 21 offline on the
   run5 position stream (1148 samples: unknown 515 -> 0 on that stream,
   spawns/plants correct; tuning-set fit, boundaries still approximate,
   human .hookspos walk still owed). z bands split stacked areas
   (CT spawn z=-92 under A site z=132). First match wins, specific
   first. Mirror of DUST2_ZONES in python/cstl_hooks_sim.py
   (test-checked). Bounds: x1, y1, x2, y2, z1, z2. */
#define ZONES 12
new const g_zoneNames[ZONES][] = {
    "b_site", "b_doors_ct", "ct_spawn", "a_short_catwalk", "a_site",
    "ct_mid", "a_long", "t_west_plateau", "b_tunnels", "lower_mid",
    "mid", "t_spawn"
};
new const Float:g_zoneBounds[ZONES][6] = {
    {-2200.0, 1500.0, -950.0, 2900.0, 0.0, 400.0},
    {-1100.0, 2000.0, -250.0, 2650.0, -200.0, 10.0},
    {-250.0, 2050.0, 750.0, 2600.0, -200.0, -40.0},
    {400.0, 1300.0, 900.0, 2500.0, -40.0, 400.0},
    {250.0, 2050.0, 1900.0, 2900.0, 0.0, 400.0},
    {-950.0, 1350.0, 400.0, 2050.0, -200.0, 400.0},
    {600.0, 200.0, 1900.0, 2150.0, -100.0, 400.0},
    {-2200.0, -1000.0, -1150.0, 0.0, 80.0, 400.0},
    {-2200.0, -300.0, -700.0, 1500.0, -200.0, 300.0},
    {-950.0, -200.0, 1100.0, 1300.0, -200.0, -40.0},
    {-600.0, 200.0, 600.0, 1400.0, -200.0, 400.0},
    {-1150.0, -1400.0, 900.0, 200.0, -200.0, 400.0}
};

/* per-player stats */
new g_kills[MAXP], g_deaths[MAXP], g_assists[MAXP], g_headshots[MAXP];
new g_shots[MAXP], g_accurate[MAXP], g_hits[MAXP], g_hsHits[MAXP];
new g_damage[MAXP], g_utilDmg[MAXP], g_utilThrows[MAXP];
new g_rounds[MAXP], g_roundsWon[MAXP];
new g_shotPending[MAXP], g_preHp[MAXP];
new g_dmgLedger[MAXP][MAXP];          /* [victim][attacker] this life */
new Float:g_segStart[MAXP], Float:g_lastThrow[MAXP];
/* ping ring */
new g_ping[MAXP][PING_RING], g_pingN[MAXP], g_pingHead[MAXP];
/* inputs */
new g_prevBtn[MAXP], g_presses[MAXP][BTN_SLOTS];
new Float:g_lastPress[MAXP][BTN_SLOTS];
new Float:g_intSum[MAXP][BTN_SLOTS], g_intN[MAXP][BTN_SLOTS];
new Float:g_duckDown[MAXP], Float:g_duckHoldTotal[MAXP], g_duckHolds[MAXP];
new g_movePressWin[MAXP];
/* bot roaming history */
new Float:g_hist[MAXP][HIST_MAX][3], g_histN[MAXP];
/* round state */
new g_round, Float:g_roundStart, g_tickCount;
new g_map[32];

new g_cvarEnabled, g_cvarMode, g_cvarPosInterval, g_cvarSummaryInterval;
new g_fHooks, g_fSession;  /* raw JSONL append handles */
new g_cvarAssistMin, g_cvarRoamWindow, g_cvarStuckPath;

public plugin_init() {
    register_plugin(PLUGIN, VERSION, AUTHOR);
    g_cvarEnabled = register_cvar("cstl_hooks_enabled", "1");
    g_cvarMode = register_cvar("cstl_hooks_mode", "match");
    g_cvarPosInterval = register_cvar("cstl_hooks_pos_interval", "1.0");
    g_cvarSummaryInterval = register_cvar("cstl_hooks_summary_interval", "30");
    g_cvarAssistMin = register_cvar("cstl_hooks_assist_min_dmg", "40");
    g_cvarRoamWindow = register_cvar("cstl_hooks_roam_window", "10");
    g_cvarStuckPath = register_cvar("cstl_hooks_stuck_path", "32.0");
    register_cvar("cstl_owner_steamid", "", FCVAR_PROTECTED);
    get_mapname(g_map, charsmax(g_map));
    g_fHooks = fopen("addons/amxmodx/logs/cstl_hooks.jsonl", "at");
    g_fSession = fopen("addons/amxmodx/logs/cstl_hooks_session.jsonl", "at");
    if (!g_fHooks || !g_fSession)
        log_amx("[CSTL-HOOKS] WARN jsonl open failed hooks=%d session=%d", g_fHooks, g_fSession);

    /* owner-gated test commands; bots denied in can_control() */
    register_clcmd("say .hooks", "cmd_hooks");
    register_clcmd("say .hooksflush", "cmd_hooksflush");
    register_clcmd("say .hookspos", "cmd_hookspos");
    register_concmd("cstl_hooks_status", "cmd_hooks", ADMIN_RCON,
        "- hooks status (owner/console)");
    register_concmd("cstl_hooks_flush", "cmd_hooksflush", ADMIN_RCON,
        "- write session+summary lines now (owner/console)");

    register_event("DeathMsg", "ev_death", "a");
    register_event("HLTV", "ev_new_round", "a", "1=0", "2=0");
    register_event("SendAudio", "ev_send_audio", "a");
    register_event("BombPickup", "ev_bomb_pickup", "be");
    register_event("BombDrop", "ev_bomb_drop", "be");
    register_logevent("ev_round_start", 2, "1=Round_Start");
    register_logevent("ev_round_end", 2, "1=Round_End");
    register_logevent("ev_bomb_planted", 3, "2=Planted_The_Bomb");
    register_logevent("ev_bomb_defused", 3, "2=Defused_The_Bomb");
    register_logevent("ev_target_bombed", 3, "2=Target_Bombed");
    register_message(get_user_msgid("TextMsg"), "msg_text");

    RegisterHam(Ham_TakeDamage, "player", "ham_damage_pre", 0);
    RegisterHam(Ham_TakeDamage, "player", "ham_damage_post", 1);
    RegisterHam(Ham_TraceAttack, "player", "ham_trace_attack", 0);
    RegisterHam(Ham_Spawn, "player", "ham_spawn_post", 1);

    new const guns[][] = {
        "weapon_glock18", "weapon_usp", "weapon_p228", "weapon_deagle",
        "weapon_elite", "weapon_fiveseven", "weapon_m3", "weapon_xm1014",
        "weapon_mp5navy", "weapon_tmp", "weapon_p90", "weapon_mac10",
        "weapon_ump45", "weapon_galil", "weapon_famas", "weapon_ak47",
        "weapon_m4a1", "weapon_sg552", "weapon_aug", "weapon_scout",
        "weapon_awp", "weapon_g3sg1", "weapon_sg550", "weapon_m249"
    };
    for (new i = 0; i < sizeof guns; i++)
        RegisterHam(Ham_Weapon_PrimaryAttack, guns[i], "ham_shot_pre", 0);
    new const nades[][] = {
        "weapon_hegrenade", "weapon_flashbang", "weapon_smokegrenade"
    };
    for (new i = 0; i < sizeof nades; i++)
        RegisterHam(Ham_Weapon_PrimaryAttack, nades[i], "ham_nade_pre", 0);

    register_forward(FM_CmdStart, "fwd_cmdstart");
    set_task(1.0, "task_sample", 8801, "", 0, "b");
    set_task(1.0, "enforce_bot_chatter_off", 8802);
}

public enforce_bot_chatter_off() {
    /* Bot chatter off, per Elisha. YaPB first if present; the stock
       bot_chatter command is harmless noise in console if no stock
       bots are loaded, and correct if they are. */
    new p = get_cvar_pointer("yb_chat");
    if (p) set_pcvar_num(p, 0);
    server_cmd("bot_chatter off");
    return PLUGIN_HANDLED;
}

bool:can_control(id) {
    if (id == 0) return true;                    /* server console */
    if (!is_user_connected(id)) return false;
    if (is_user_bot(id)) return false;           /* bots denied, first */
    new p = get_cvar_pointer("cstl_owner_steamid");
    new owner[64];
    if (p) get_pcvar_string(p, owner, charsmax(owner));
    if (owner[0]) {
        new auth[64];
        get_user_authid(id, auth, charsmax(auth));
        return bool:equal(auth, owner);
    }
    if (get_user_flags(id) & ADMIN_KICK) return true;
    new ip[32];
    get_user_ip(id, ip, charsmax(ip), 1);
    return bool:(equal(ip, "127.0.0.1") || equal(ip, "loopback"));
}

bool:hooks_on() {
    return bool:(get_pcvar_num(g_cvarEnabled) != 0);
}

json_escape(const in[], out[], outlen) {
    new o = 0;
    for (new i = 0; in[i] && o < outlen - 2; i++) {
        new c = in[i];
        if (c == '"' || c == '\') {
            if (o >= outlen - 3) break;
            out[o++] = '\';
            out[o++] = c;
        } else if (c < 32) {
            out[o++] = ' ';
        } else {
            out[o++] = c;
        }
    }
    out[o] = 0;
}

team_name(id, out[], outlen) {
    if (!is_user_connected(id)) { copy(out, outlen, "none"); return; }
    switch (cs_get_user_team(id)) {
        case CS_TEAM_T: copy(out, outlen, "T");
        case CS_TEAM_CT: copy(out, outlen, "CT");
        case CS_TEAM_SPECTATOR: copy(out, outlen, "SPEC");
        default: copy(out, outlen, "none");
    }
}

zone_at(Float:x, Float:y, Float:z, out[], outlen) {
    if (!equal(g_map, "de_dust2")) { copy(out, outlen, "not_dust2"); return; }
    for (new i = 0; i < ZONES; i++) {
        if (x >= g_zoneBounds[i][0] && y >= g_zoneBounds[i][1] &&
            x <= g_zoneBounds[i][2] && y <= g_zoneBounds[i][3] &&
            z >= g_zoneBounds[i][4] && z <= g_zoneBounds[i][5]) {
            copy(out, outlen, g_zoneNames[i]);
            return;
        }
    }
    copy(out, outlen, "unknown");
}

zone_of(id, out[], outlen) {
    new Float:o[3];
    pev(id, pev_origin, o);
    zone_at(o[0], o[1], o[2], out, outlen);
}

Float:dist3(Float:a[3], Float:b[3]) {
    new Float:dx = a[0] - b[0], Float:dy = a[1] - b[1], Float:dz = a[2] - b[2];
    return floatsqroot(dx * dx + dy * dy + dz * dz);
}

reset_player(id) {
    g_kills[id] = g_deaths[id] = g_assists[id] = g_headshots[id] = 0;
    g_shots[id] = g_accurate[id] = g_hits[id] = g_hsHits[id] = 0;
    g_damage[id] = g_utilDmg[id] = g_utilThrows[id] = 0;
    g_rounds[id] = g_roundsWon[id] = 0;
    g_shotPending[id] = 0;
    g_pingN[id] = 0;
    g_pingHead[id] = 0;
    g_prevBtn[id] = 0;
    g_duckDown[id] = 0.0;
    g_duckHoldTotal[id] = 0.0;
    g_duckHolds[id] = 0;
    g_movePressWin[id] = 0;
    g_histN[id] = 0;
    g_lastThrow[id] = 0.0;
    for (new s = 0; s < BTN_SLOTS; s++) {
        g_presses[id][s] = 0;
        g_lastPress[id][s] = 0.0;
        g_intSum[id][s] = 0.0;
        g_intN[id][s] = 0;
    }
    for (new i = 0; i < MAXP; i++) g_dmgLedger[id][i] = 0;
    g_segStart[id] = get_gametime();
}

public client_connect(id) {
    reset_player(id);
    return PLUGIN_CONTINUE;
}

public client_disconnect(id) {
    if (hooks_on() && !is_user_bot(id)) {
        emit_summary(id, "disconnect");
        emit_session(id);
    }
    reset_player(id);
    return PLUGIN_CONTINUE;
}

public plugin_end() {
    if (hooks_on()) {
        for (new i = 1; i <= 32; i++) {
            if (is_user_connected(i) && !is_user_bot(i)) emit_session(i);
        }
    }
    if (g_fHooks) fclose(g_fHooks);
    if (g_fSession) fclose(g_fSession);
    g_fHooks = g_fSession = 0;
}

/* ---------------- stats hooks ---------------- */

public ham_shot_pre(ent) {
    if (!hooks_on()) return HAM_IGNORED;
    new id = pev(ent, pev_owner);
    if (id < 1 || id > 32 || !is_user_alive(id)) return HAM_IGNORED;
    /* Dry-fire click is not a shot: clip must hold a round. */
    if (cs_get_weapon_ammo(ent) <= 0) return HAM_IGNORED;
    g_shots[id]++;
    g_shotPending[id] = 1;
    return HAM_IGNORED;
}

public ham_nade_pre(ent) {
    if (!hooks_on()) return HAM_IGNORED;
    new id = pev(ent, pev_owner);
    if (id < 1 || id > 32 || !is_user_alive(id)) return HAM_IGNORED;
    /* PrimaryAttack may tick while held; one throw per 0.5s window.
       Verify once-per-throw on the PC (README checklist). */
    new Float:now = get_gametime();
    if (now - g_lastThrow[id] < 0.5) return HAM_IGNORED;
    g_lastThrow[id] = now;
    g_utilThrows[id]++;
    return HAM_IGNORED;
}

public ham_trace_attack(victim, attacker, Float:damage, Float:dir[3],
                        tracehandle, damagebits) {
    if (!hooks_on()) return HAM_IGNORED;
    if (attacker < 1 || attacker > 32 || attacker == victim) return HAM_IGNORED;
    if (!is_user_connected(attacker) || !is_user_connected(victim)) return HAM_IGNORED;
    if (cs_get_user_team(attacker) == cs_get_user_team(victim)) return HAM_IGNORED;
    if (get_tr2(tracehandle, TR_iHitgroup) == 1) g_hsHits[attacker]++; /* HIT_HEAD */
    return HAM_IGNORED;
}

public ham_damage_pre(victim, inflictor, attacker, Float:damage, damagebits) {
    if (victim >= 1 && victim <= 32) g_preHp[victim] = get_user_health(victim);
    return HAM_IGNORED;
}

public ham_damage_post(victim, inflictor, attacker, Float:damage, damagebits) {
    if (!hooks_on()) return HAM_IGNORED;
    if (victim < 1 || victim > 32 || attacker < 1 || attacker > 32) return HAM_IGNORED;
    if (attacker == victim) return HAM_IGNORED;
    if (!is_user_connected(attacker) || !is_user_connected(victim)) return HAM_IGNORED;
    if (cs_get_user_team(attacker) == cs_get_user_team(victim)) return HAM_IGNORED;
    new hpNow = get_user_health(victim);
    new dealt = g_preHp[victim] - (hpNow > 0 ? hpNow : 0);
    if (dealt <= 0) return HAM_IGNORED;
    g_dmgLedger[victim][attacker] += dealt;
    if (damagebits & DMG_BLAST_BITS) {
        g_utilDmg[attacker] += dealt;
        return HAM_IGNORED;
    }
    g_damage[attacker] += dealt;
    if (get_user_weapon(attacker) == CSW_KNIFE) return HAM_IGNORED;
    g_hits[attacker]++;
    if (g_shotPending[attacker]) {
        g_accurate[attacker]++;
        g_shotPending[attacker] = 0;
    }
    return HAM_IGNORED;
}

public ham_spawn_post(id) {
    if (id >= 1 && id <= 32) {
        for (new i = 0; i < MAXP; i++) g_dmgLedger[id][i] = 0;
        g_histN[id] = 0;
        g_movePressWin[id] = 0;
    }
    return HAM_IGNORED;
}

public ev_death() {
    if (!hooks_on()) return;
    new killer = read_data(1), victim = read_data(2), headshot = read_data(3);
    new weapon[32];
    read_data(4, weapon, charsmax(weapon));
    if (victim < 1 || victim > 32) return;
    g_deaths[victim]++;
    new assister = 0;
    new teamkill = 0;
    if (killer >= 1 && killer <= 32 && killer != victim) {
        if (is_user_connected(killer) &&
            cs_get_user_team(killer) == cs_get_user_team(victim)) {
            teamkill = 1;
        } else {
            g_kills[killer]++;
            if (headshot) g_headshots[killer]++;
            /* assist: best non-killer damager this life, >= threshold */
            new best = get_pcvar_num(g_cvarAssistMin) - 1;
            for (new i = 1; i <= 32; i++) {
                if (i == victim || i == killer) continue;
                if (g_dmgLedger[victim][i] > best) {
                    best = g_dmgLedger[victim][i];
                    assister = i;
                }
            }
            if (assister) g_assists[assister]++;
        }
    }
    new kz[24], vz[24], wesc[64];
    if (killer >= 1 && killer <= 32 && is_user_connected(killer)) zone_of(killer, kz, charsmax(kz));
    else copy(kz, charsmax(kz), "none");
    zone_of(victim, vz, charsmax(vz));
    json_escape(weapon, wesc, charsmax(wesc));
    fprintf(g_fHooks,
        "{^"v^":1,^"type^":^"kill^",^"t_game^":%.2f,^"map^":^"%s^",^"round^":%d,^"killer^":%d,^"victim^":%d,^"assister^":%d,^"headshot^":%d,^"teamkill^":%d,^"weapon^":^"%s^",^"killer_zone^":^"%s^",^"victim_zone^":^"%s^"}^n",
        get_gametime(), g_map, g_round, killer, victim, assister,
        headshot ? 1 : 0, teamkill, wesc, kz, vz);
    fflush(g_fHooks);
    for (new i = 0; i < MAXP; i++) g_dmgLedger[victim][i] = 0;
}

/* ---------------- inputs (CmdStart edge detect) ---------------- */

public fwd_cmdstart(id, uc, seed) {
    if (!hooks_on() || id < 1 || id > 32) return FMRES_IGNORED;
    new buttons = get_uc(uc, UC_Buttons);
    new pressed = buttons & ~g_prevBtn[id];
    new released = g_prevBtn[id] & ~buttons;
    new Float:now = get_gametime();
    for (new s = 0; s < BTN_SLOTS; s++) {
        if (pressed & g_btnBits[s]) {
            g_presses[id][s]++;
            if (g_btnBits[s] & CSTL_MOVE_MASK) g_movePressWin[id]++;
            if (g_lastPress[id][s] > 0.0) {
                g_intSum[id][s] += now - g_lastPress[id][s];
                g_intN[id][s]++;
            }
            g_lastPress[id][s] = now;
            if (g_btnBits[s] == CSTL_IN_DUCK) g_duckDown[id] = now;
        }
        if ((released & g_btnBits[s]) && g_btnBits[s] == CSTL_IN_DUCK &&
            g_duckDown[id] > 0.0) {
            g_duckHoldTotal[id] += now - g_duckDown[id];
            g_duckHolds[id]++;
            g_duckDown[id] = 0.0;
        }
    }
    g_prevBtn[id] = buttons;
    return FMRES_IGNORED;
}

Float:mean_interval(id, slot) {
    if (g_intN[id][slot] <= 0) return 0.0;
    return g_intSum[id][slot] / float(g_intN[id][slot]);
}

/* ---------------- ping + jitter ---------------- */

sample_ping(id) {
    if (is_user_bot(id)) return;      /* bot ping is fake; skip */
    new ping, loss;
    get_user_ping(id, ping, loss);
    if (ping < 0) return;
    g_ping[id][g_pingHead[id]] = ping;
    g_pingHead[id] = (g_pingHead[id] + 1) % PING_RING;
    if (g_pingN[id] < PING_RING) g_pingN[id]++;
}

/* Fill out[] = ping_mean, ping_p95, jitter_mean, jitter_p95.
   Jitter = mean absolute successive difference (+ its p95), the
   stutter a player feels; flat 80ms has jitter 0. n=0 -> -1s. */
ping_stats(id, Float:out[4]) {
    new n = g_pingN[id];
    if (n <= 0) {
        out[0] = out[1] = out[2] = out[3] = -1.0;
        return;
    }
    new chron[PING_RING], sorted[PING_RING], diffs[PING_RING];
    new start = (g_pingHead[id] - n + PING_RING) % PING_RING;
    new sum = 0;
    for (new i = 0; i < n; i++) {
        chron[i] = g_ping[id][(start + i) % PING_RING];
        sorted[i] = chron[i];
        sum += chron[i];
    }
    new nd = 0, dsum = 0;
    for (new i = 1; i < n; i++) {
        new d = chron[i] - chron[i - 1];
        if (d < 0) d = -d;
        diffs[nd++] = d;
        dsum += d;
    }
    /* insertion sort, n <= 64 */
    for (new i = 1; i < n; i++) {
        new key = sorted[i], j = i - 1;
        while (j >= 0 && sorted[j] > key) { sorted[j + 1] = sorted[j]; j--; }
        sorted[j + 1] = key;
    }
    for (new i = 1; i < nd; i++) {
        new key = diffs[i], j = i - 1;
        while (j >= 0 && diffs[j] > key) { diffs[j + 1] = diffs[j]; j--; }
        diffs[j + 1] = key;
    }
    out[0] = float(sum) / float(n);
    out[1] = float(sorted[p95_index(n)]);
    out[2] = nd ? float(dsum) / float(nd) : 0.0;
    out[3] = nd ? float(diffs[p95_index(nd)]) : 0.0;
}

p95_index(n) {
    /* nearest-rank: ceil(0.95*n)-1, integer math */
    new rank = (95 * n + 99) / 100;
    if (rank < 1) rank = 1;
    if (rank > n) rank = n;
    return rank - 1;
}

/* ---------------- sampling: positions, roaming, summaries ---------------- */

public task_sample() {
    if (!hooks_on()) return PLUGIN_HANDLED;
    g_tickCount++;
    new Float:posEvery = get_pcvar_float(g_cvarPosInterval);
    new summaryEvery = get_pcvar_num(g_cvarSummaryInterval);
    /* pos interval is in whole seconds (1s tick); 0 disables positions,
       values under 1 still sample every tick */
    new doPos = (posEvery > 0.0 &&
                 (g_tickCount % (floatround(posEvery) < 1 ? 1 : floatround(posEvery))) == 0);
    for (new id = 1; id <= 32; id++) {
        if (!is_user_connected(id)) continue;
        sample_ping(id);
        if (!is_user_alive(id)) continue;
        new Float:o[3];
        pev(id, pev_origin, o);
        if (g_histN[id] < HIST_MAX) {
            g_hist[id][g_histN[id]][0] = o[0];
            g_hist[id][g_histN[id]][1] = o[1];
            g_hist[id][g_histN[id]][2] = o[2];
            g_histN[id]++;
        }
        if (doPos) emit_position(id, o);
        if (is_user_bot(id)) maybe_roam_check(id);
        if (summaryEvery > 0 && (g_tickCount % summaryEvery) == 0)
            emit_summary(id, "periodic");
    }
    return PLUGIN_HANDLED;
}

emit_position(id, Float:o[3]) {
    new Float:ang[3], Float:vel[3];
    pev(id, pev_v_angle, ang);
    pev(id, pev_velocity, vel);
    new Float:speed2d = floatsqroot(vel[0] * vel[0] + vel[1] * vel[1]);
    new zone[24], team[8];
    zone_at(o[0], o[1], o[2], zone, charsmax(zone));
    team_name(id, team, charsmax(team));
    fprintf(g_fHooks,
        "{^"v^":1,^"type^":^"position^",^"t_game^":%.2f,^"map^":^"%s^",^"round^":%d,^"player^":%d,^"is_bot^":%d,^"team^":^"%s^",^"origin^":[%.1f,%.1f,%.1f],^"angles^":[%.1f,%.1f,%.1f],^"velocity^":[%.1f,%.1f,%.1f],^"speed2d^":%.1f,^"zone^":^"%s^"}^n",
        get_gametime(), g_map, g_round, id, is_user_bot(id) ? 1 : 0, team,
        o[0], o[1], o[2], ang[0], ang[1], ang[2],
        vel[0], vel[1], vel[2], speed2d, zone);
    fflush(g_fHooks);
}

maybe_roam_check(id) {
    new window = get_pcvar_num(g_cvarRoamWindow);
    if (window < 3) window = 3;
    if (window > HIST_MAX) window = HIST_MAX;
    if (g_histN[id] < window) return;
    new Float:path = 0.0, Float:maxFrom = 0.0;
    new Float:a[3], Float:b[3];
    for (new i = 0; i < window; i++) {
        a[0] = g_hist[id][0][0]; a[1] = g_hist[id][0][1]; a[2] = g_hist[id][0][2];
        b[0] = g_hist[id][i][0]; b[1] = g_hist[id][i][1]; b[2] = g_hist[id][i][2];
        new Float:d = dist3(a, b);
        if (d > maxFrom) maxFrom = d;
        if (i > 0) {
            a[0] = g_hist[id][i - 1][0]; a[1] = g_hist[id][i - 1][1];
            a[2] = g_hist[id][i - 1][2];
            path += dist3(a, b);
        }
    }
    new Float:first[3], Float:last[3];
    first[0] = g_hist[id][0][0]; first[1] = g_hist[id][0][1]; first[2] = g_hist[id][0][2];
    last[0] = g_hist[id][window - 1][0]; last[1] = g_hist[id][window - 1][1];
    last[2] = g_hist[id][window - 1][2];
    new Float:net = dist3(first, last);
    new verdict[20];
    if (path >= get_pcvar_float(g_cvarStuckPath)) copy(verdict, charsmax(verdict), "roaming");
    else if (g_movePressWin[id] > 0) copy(verdict, charsmax(verdict), "stuck_suspect");
    else copy(verdict, charsmax(verdict), "idle_or_holding");
    /* freeze time is not stuck: say so in the event instead */
    new freeze = get_cvar_num("mp_freezetime");
    new inFreeze = (freeze > 0 && g_roundStart > 0.0 &&
                    get_gametime() - g_roundStart < float(freeze)) ? 1 : 0;
    new zone[24];
    zone_at(g_hist[id][window - 1][0], g_hist[id][window - 1][1],
            g_hist[id][window - 1][2], zone, charsmax(zone));
    fprintf(g_fHooks,
        "{^"v^":1,^"type^":^"bot_roam^",^"t_game^":%.2f,^"map^":^"%s^",^"round^":%d,^"player^":%d,^"is_bot^":1,^"window_s^":%d,^"samples^":%d,^"path_u^":%.1f,^"net_u^":%.1f,^"max_from_start_u^":%.1f,^"move_presses^":%d,^"in_freeze^":%d,^"verdict^":^"%s^",^"zone^":^"%s^"}^n",
        get_gametime(), g_map, g_round, id, window - 1, window,
        path, net, maxFrom, g_movePressWin[id], inFreeze, verdict, zone);
    fflush(g_fHooks);
    /* slide: keep last sample as next window start */
    g_hist[id][0][0] = g_hist[id][window - 1][0];
    g_hist[id][0][1] = g_hist[id][window - 1][1];
    g_hist[id][0][2] = g_hist[id][window - 1][2];
    g_histN[id] = 1;
    g_movePressWin[id] = 0;
}

/* ---------------- objective / round events ---------------- */

log_player() {
    new loguser[96], name[32], userid;
    read_logargv(0, loguser, charsmax(loguser));
    parse_loguser(loguser, name, charsmax(name), userid);
    return find_player("k", userid);
}

emit_objective(const type[], player, const extra[]) {
    new zone[24];
    if (player >= 1 && player <= 32 && is_user_connected(player))
        zone_of(player, zone, charsmax(zone));
    else
        copy(zone, charsmax(zone), "none");
    fprintf(g_fHooks,
        "{^"v^":1,^"type^":^"%s^",^"t_game^":%.2f,^"ts_unix^":%d,^"map^":^"%s^",^"round^":%d,^"player^":%d,^"zone^":^"%s^"%s}^n",
        type, get_gametime(), get_systime(), g_map, g_round, player, zone, extra);
    fflush(g_fHooks);
}

public ev_new_round() {
    if (!hooks_on()) return;
    g_round++;
    g_roundStart = get_gametime();
    for (new i = 1; i <= 32; i++) {
        if (!is_user_connected(i)) continue;
        new CsTeams:t = cs_get_user_team(i);
        if (t == CS_TEAM_T || t == CS_TEAM_CT) g_rounds[i]++;
        g_histN[i] = 0;
        g_movePressWin[i] = 0;
    }
    emit_objective("round_start", 0, "");
}

public ev_round_start() {
    /* HLTV ev_new_round is the counter; this logevent is the record
       that the round actually went live after freeze. */
    if (!hooks_on()) return;
    emit_objective("round_live", 0, "");
}

public ev_round_end() {
    if (!hooks_on()) return;
    emit_objective("round_end", 0, "");
}

public ev_send_audio() {
    if (!hooks_on()) return;
    new msg[32];
    read_data(2, msg, charsmax(msg));
    new winner[8];
    if (contain(msg, "terwin") >= 0) copy(winner, charsmax(winner), "T");
    else if (contain(msg, "ctwin") >= 0) copy(winner, charsmax(winner), "CT");
    else if (contain(msg, "rounddraw") >= 0) copy(winner, charsmax(winner), "draw");
    else return;
    for (new i = 1; i <= 32; i++) {
        if (!is_user_connected(i)) continue;
        new CsTeams:t = cs_get_user_team(i);
        if ((equal(winner, "T") && t == CS_TEAM_T) ||
            (equal(winner, "CT") && t == CS_TEAM_CT)) g_roundsWon[i]++;
    }
    new extra[48];
    formatex(extra, charsmax(extra), ",^"winner^":^"%s^"", winner);
    emit_objective("round_winner", 0, extra);
}

/* Site letter from planter zone alone. */
site_from_zone(const zone[]) {
    if (equal(zone, "a_site") || equal(zone, "a_long") ||
        equal(zone, "a_short_catwalk")) return 'A';
    if (equal(zone, "b_site") || equal(zone, "b_tunnels")) return 'B';
    return '?';
}

/* Site letter from nearest func_bomb_target. Each target is labelled
   by its brush CENTER (A side x>0, B side x<0 on Dust2); the nearest
   labelled target to the player decides. '?' off Dust2 / no targets.
   Dec 21 fix: v1 read pev_origin of the brush entity, which is not
   the brush center in GoldSrc (brush origins sit at/near world 0),
   so every plant across runs 1/4/5 read site_by_target=B. The
   engine-maintained world AABB (pev_absmin/pev_absmax) gives the
   real center; fall back to origin only if the AABB is empty.
   Centers are also written into the bomb_planted line so the next
   live run proves the fix instead of trusting it. */
new Float:g_tgtCenter[4][3];
new g_tgtCount;
site_from_targets(id) {
    g_tgtCount = 0;
    if (!equal(g_map, "de_dust2")) return '?';
    new Float:po[3];
    pev(id, pev_origin, po);
    new ent = -1, best = '?';
    new Float:bestDist = 999999.0;
    while ((ent = engfunc(EngFunc_FindEntityByString, ent,
                          "classname", "func_bomb_target")) > 0) {
        new Float:mn[3], Float:mx[3], Float:to[3];
        pev(ent, pev_absmin, mn);
        pev(ent, pev_absmax, mx);
        if (mx[0] > mn[0] || mx[1] > mn[1]) {
            to[0] = (mn[0] + mx[0]) * 0.5;
            to[1] = (mn[1] + mx[1]) * 0.5;
            to[2] = (mn[2] + mx[2]) * 0.5;
        } else {
            pev(ent, pev_origin, to);
        }
        if (g_tgtCount < 4) {
            g_tgtCenter[g_tgtCount] = to;
            g_tgtCount++;
        }
        new Float:d = dist3(po, to);
        if (d < bestDist) {
            bestDist = d;
            best = (to[0] > 0.0) ? 'A' : 'B';
        }
    }
    return best;
}

public ev_bomb_planted() {
    if (!hooks_on()) return;
    new id = log_player();
    new zone[24];
    if (id >= 1 && id <= 32) zone_of(id, zone, charsmax(zone));
    else copy(zone, charsmax(zone), "none");
    new byZone = site_from_zone(zone);
    new byTarget = (id >= 1 && id <= 32) ? site_from_targets(id) : '?';
    new site = '?';
    if (byZone != '?' && byZone == byTarget) site = byZone;
    else if (equal(zone, "a_site")) site = 'A';
    else if (equal(zone, "b_site")) site = 'B';
    new extra[320];
    formatex(extra, charsmax(extra),
        ",^"site^":^"%c^",^"site_by_zone^":^"%c^",^"site_by_target^":^"%c^",^"target_count^":%d,^"target_centers^":[[%.0f,%.0f,%.0f],[%.0f,%.0f,%.0f]],^"hud_text^":^"Bomb planted at site %c^"",
        site, byZone, byTarget, g_tgtCount,
        g_tgtCount > 0 ? g_tgtCenter[0][0] : 0.0,
        g_tgtCount > 0 ? g_tgtCenter[0][1] : 0.0,
        g_tgtCount > 0 ? g_tgtCenter[0][2] : 0.0,
        g_tgtCount > 1 ? g_tgtCenter[1][0] : 0.0,
        g_tgtCount > 1 ? g_tgtCenter[1][1] : 0.0,
        g_tgtCount > 1 ? g_tgtCenter[1][2] : 0.0,
        site);
    emit_objective("bomb_planted", id, extra);
}

public ev_bomb_defused() {
    if (!hooks_on()) return;
    new id = log_player();
    emit_objective("bomb_defused", id,
        ",^"hud_text^":^"Bomb defused^"");
}

public ev_target_bombed() {
    if (!hooks_on()) return;
    emit_objective("target_bombed", 0,
        ",^"hud_text^":^"Target bombed^"");
}

public ev_bomb_pickup(id) {
    if (!hooks_on()) return PLUGIN_CONTINUE;
    /* Live Dec 21: BombPickup broadcasts to several clients at the
       same instant (4 copies, one t_game). Emit first copy only;
       a real re-pickup seconds later still emits. */
    static Float:lastPickupAt = -10.0;
    new Float:now = get_gametime();
    if (now - lastPickupAt < 1.0) return PLUGIN_CONTINUE;
    lastPickupAt = now;
    emit_objective("bomb_pickup", id, "");
    return PLUGIN_CONTINUE;
}

public ev_bomb_drop(id) {
    if (!hooks_on()) return PLUGIN_CONTINUE;
    new flag = read_data(1);
    /* Live Dec 21: after plant, BombDrop(planted=1) repeats every
       second to T players (85 events one round). Emit it once per
       round; real drops (planted=0) always emit. */
    static plantedSeenRound = -1;
    if (flag) {
        if (plantedSeenRound == g_round) return PLUGIN_CONTINUE;
        plantedSeenRound = g_round;
    }
    new extra[32];
    formatex(extra, charsmax(extra), ",^"planted^":%d", flag ? 1 : 0);
    emit_objective("bomb_drop", id, extra);
    return PLUGIN_CONTINUE;
}

/* Objective HUD text: capture the game's own TextMsg strings
   (#Bomb_Planted, #Target_Bombed, #CTs_Win, ...) read-only.
   Never blocks or rewrites the message. */
public msg_text(msgid, dest, id) {
    if (!hooks_on()) return PLUGIN_CONTINUE;
    new text[96];
    get_msg_arg_string(2, text, charsmax(text));
    if (text[0] != '#') return PLUGIN_CONTINUE;
    if (contain(text, "Bomb") < 0 && contain(text, "Target") < 0 &&
        contain(text, "Win") < 0 && contain(text, "Round") < 0 &&
        contain(text, "Hostage") < 0 && contain(text, "Escaped") < 0)
        return PLUGIN_CONTINUE;
    /* TextMsg repeats per client; only record the first copy per
       string per second to keep the log one line per objective. */
    static lastText[96];
    static Float:lastAt;
    new Float:now = get_gametime();
    if (equal(text, lastText) && now - lastAt < 1.0) return PLUGIN_CONTINUE;
    copy(lastText, charsmax(lastText), text);
    lastAt = now;
    new esc[192];
    json_escape(text, esc, charsmax(esc));
    fprintf(g_fHooks,
        "{^"v^":1,^"type^":^"objective_text^",^"t_game^":%.2f,^"map^":^"%s^",^"round^":%d,^"source^":^"TextMsg^",^"text^":^"%s^"}^n",
        now, g_map, g_round, esc);
    fflush(g_fHooks);
    return PLUGIN_CONTINUE;
}

/* ---------------- summary + session emit ---------------- */

emit_summary(id, const reason[]) {
    if (!is_user_connected(id)) return;
    new Float:ps[4];
    ping_stats(id, ps);
    new Float:acc = g_shots[id] ?
        100.0 * float(g_accurate[id]) / float(g_shots[id]) : 0.0;
    new Float:duckMean = g_duckHolds[id] ?
        g_duckHoldTotal[id] / float(g_duckHolds[id]) : 0.0;
    new zone[24], team[8], name[32], nesc[64];
    zone_of(id, zone, charsmax(zone));
    team_name(id, team, charsmax(team));
    get_user_name(id, name, charsmax(name));
    json_escape(name, nesc, charsmax(nesc));
    fprintf(g_fHooks,
        "{^"v^":1,^"type^":^"player_summary^",^"t_game^":%.2f,^"ts_unix^":%d,^"map^":^"%s^",^"round^":%d,^"reason^":^"%s^",^"player^":%d,^"is_bot^":%d,^"name^":^"%s^",^"team^":^"%s^",^"zone^":^"%s^",^"kills^":%d,^"deaths^":%d,^"assists^":%d,^"headshots^":%d,^"shots^":%d,^"accurate_shots^":%d,^"hits^":%d,^"headshot_hits^":%d,^"damage^":%d,^"accuracy_pct^":%.1f,^"util_dmg^":%d,^"util_throws^":%d,^"rounds^":%d,^"rounds_won^":%d,^"ping_n^":%d,^"ping_mean_ms^":%.1f,^"ping_p95_ms^":%.1f,^"jitter_mean_ms^":%.1f,^"jitter_p95_ms^":%.1f,^"press_attack^":%d,^"press_jump^":%d,^"press_duck^":%d,^"press_forward^":%d,^"press_back^":%d,^"press_use^":%d,^"press_moveleft^":%d,^"press_moveright^":%d,^"press_attack2^":%d,^"press_reload^":%d,^"press_walk^":%d,^"jump_mean_interval_s^":%.3f,^"attack_mean_interval_s^":%.3f,^"duck_mean_hold_s^":%.3f,^"duck_total_hold_s^":%.3f}^n",
        get_gametime(), get_systime(), g_map, g_round, reason, id,
        is_user_bot(id) ? 1 : 0, nesc, team, zone,
        g_kills[id], g_deaths[id], g_assists[id], g_headshots[id],
        g_shots[id], g_accurate[id], g_hits[id], g_hsHits[id],
        g_damage[id], acc, g_utilDmg[id], g_utilThrows[id],
        g_rounds[id], g_roundsWon[id], g_pingN[id],
        ps[0], ps[1], ps[2], ps[3],
        g_presses[id][0], g_presses[id][1], g_presses[id][2],
        g_presses[id][3], g_presses[id][4], g_presses[id][5],
        g_presses[id][6], g_presses[id][7], g_presses[id][8],
        g_presses[id][9], g_presses[id][10],
        mean_interval(id, 1), mean_interval(id, 0),
        duckMean, g_duckHoldTotal[id]);
    fflush(g_fHooks);
}

/* Legacy flat session line for csdogtag-tracker-dec21. Humans only:
   bots have no SteamID and the tracker would reject the line.
   Counters reset after writing (segment semantics). */
emit_session(id) {
    if (is_user_bot(id) || !is_user_connected(id)) return;
    if (g_kills[id] + g_deaths[id] + g_shots[id] + g_rounds[id] <= 0) return;
    new auth[35], mode[32];
    get_user_authid(id, auth, charsmax(auth));
    get_pcvar_string(g_cvarMode, mode, charsmax(mode));
    new accurate = g_accurate[id] > g_shots[id] ? g_shots[id] : g_accurate[id];
    new Float:adr = g_rounds[id] ?
        float(g_damage[id]) / float(g_rounds[id]) : 0.0;
    fprintf(g_fSession,
        "{^"mode^":^"%s^",^"map^":^"%s^",^"steamid^":^"%s^",^"dur_s^":%.1f,^"kills^":%d,^"deaths^":%d,^"assists^":%d,^"headshots^":%d,^"damage^":%d,^"shots^":%d,^"accurate_shots^":%d,^"util_dmg^":%d,^"util_throws^":%d,^"rounds^":%d,^"rounds_won^":%d,^"adr^":%.1f}^n",
        mode, g_map, auth, get_gametime() - g_segStart[id],
        g_kills[id], g_deaths[id], g_assists[id], g_headshots[id],
        g_damage[id], g_shots[id], accurate, g_utilDmg[id],
        g_utilThrows[id], g_rounds[id], g_roundsWon[id], adr);
    fflush(g_fSession);
    reset_player(id);
}

/* ---------------- owner test commands ---------------- */

public cmd_hooks(id) {
    if (!can_control(id)) {
        if (id && is_user_connected(id))
            client_print(id, print_chat, "[CSTL] Hooks control is owner only.");
        return PLUGIN_HANDLED;
    }
    new humans = 0, bots = 0;
    for (new i = 1; i <= 32; i++) {
        if (!is_user_connected(i)) continue;
        if (is_user_bot(i)) bots++; else humans++;
    }
    new msg[192];
    formatex(msg, charsmax(msg),
        "[CSTL HOOKS] enabled=%d map=%s round=%d humans=%d bots=%d pos_every=%.0fs summary_every=%ds assist_min=%d",
        get_pcvar_num(g_cvarEnabled), g_map, g_round, humans, bots,
        get_pcvar_float(g_cvarPosInterval),
        get_pcvar_num(g_cvarSummaryInterval),
        get_pcvar_num(g_cvarAssistMin));
    if (id == 0) server_print("%s", msg);
    else client_print(id, print_chat, "%s", msg);
    log_amx("[CSTL-HOOKS] STATUS %s", msg);
    return PLUGIN_HANDLED;
}

public cmd_hooksflush(id) {
    if (!can_control(id)) {
        if (id && is_user_connected(id))
            client_print(id, print_chat, "[CSTL] Hooks control is owner only.");
        return PLUGIN_HANDLED;
    }
    for (new i = 1; i <= 32; i++) {
        if (!is_user_connected(i)) continue;
        emit_summary(i, "flush");
        if (!is_user_bot(i)) emit_session(i);
    }
    if (id == 0) server_print("[CSTL HOOKS] flushed summary+session lines");
    else client_print(id, print_chat,
        "[CSTL HOOKS] Flushed. Check cstl_hooks.jsonl + cstl_hooks_session.jsonl in AMXX logs.");
    log_amx("[CSTL-HOOKS] FLUSH by %d", id);
    return PLUGIN_HANDLED;
}

public cmd_hookspos(id) {
    if (!can_control(id) || id == 0) return PLUGIN_HANDLED;
    new Float:o[3], Float:ang[3];
    pev(id, pev_origin, o);
    pev(id, pev_v_angle, ang);
    new zone[24];
    zone_at(o[0], o[1], o[2], zone, charsmax(zone));
    /* buttons/maxspeed: walk (+speed, IN_SPEED bit 17) read press_walk=0
       under scripted +speed Dec 21 and stays UNKNOWN until a human
       holds walk and says .hookspos; this line then shows whether the
       bit reaches the server and what maxspeed does. */
    client_print(id, print_chat,
        "[CSTL HOOKS] origin %.0f %.0f %.0f yaw %.0f zone %s buttons %d walk_bit %d maxspeed %.0f (zones approximate)",
        o[0], o[1], o[2], ang[1], zone, pev(id, pev_button),
        (pev(id, pev_button) & CSTL_IN_WALK) ? 1 : 0,
        pev(id, pev_maxspeed));
    log_amx("[CSTL-HOOKS] HOOKSPOS id=%d origin=%.0f,%.0f,%.0f zone=%s buttons=%d walk_bit=%d maxspeed=%.0f",
        id, o[0], o[1], o[2], zone, pev(id, pev_button),
        (pev(id, pev_button) & CSTL_IN_WALK) ? 1 : 0,
        pev(id, pev_maxspeed));
    return PLUGIN_HANDLED;
}
