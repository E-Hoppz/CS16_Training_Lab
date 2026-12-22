"""Run It Back scenario core. Pure stdlib, no I/O, C-portable by design.
Same fixed fields map 1:1 to dreamcast/rib_scenario.h for ClockSrc."""
import hashlib, json
SCHEMA="cstl.run_it_back.scenario/1"
def make_scenario(source,map_name,round_no,victim,killer,weapon,headshot,
                  victim_pos,victim_ang,killer_pos,killer_ang,
                  victim_hp=100,killer_hp=100,clock_s=None,tick=None):
    s={"schema":SCHEMA,"source":source,"map":map_name,"round":round_no,
       "victim":victim,"killer":killer,"weapon":weapon,"headshot":bool(headshot),
       "victim_pos":list(victim_pos),"victim_ang":list(victim_ang),
       "killer_pos":list(killer_pos),"killer_ang":list(killer_ang),
       "victim_hp":victim_hp,"killer_hp":killer_hp,"clock_s":clock_s,"tick":tick,
       "win_target":5,"wins":0,"losses":0}
    s["id"]=hashlib.sha256(json.dumps(s,sort_keys=True).encode()).hexdigest()[:16]
    return s
def rank_worst(scenarios,n=3):
    # Worst first: headshot deaths, then lowest victim hp dealt back (killer hp high)
    return sorted(scenarios,key=lambda s:(not s["headshot"],-s["killer_hp"]))[:n]
