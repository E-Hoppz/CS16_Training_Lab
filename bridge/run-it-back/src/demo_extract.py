"""Step 2: demo extraction. Offline only.
Real CS2 .dem: uses open-source demoparser2 if installed (pip install demoparser2),
never required. Fallback: scenario-event JSON (examples/demo_events.example.json)
so the loop is provable before Elisha drops a real demo in.
Usage: python3 demo_extract.py <demo.dem|events.json> <player_name>"""
import json,sys
sys.path.insert(0,__file__.rsplit("/",1)[0])
from scenario import make_scenario,rank_worst
from validation import validate_demo_event
def from_events_checked(events,player):
    """Returns (scenarios, errors). Invalid events are reported with their
    index, never crash the extraction and never silently become data."""
    out,errors=[],[]
    for i,e in enumerate(events):
        report=validate_demo_event(e)
        if report["warnings"] and not report["errors"]:
            continue  # not a player_death event; skipped by design
        if report["errors"]:
            errors.append({"index":i,"errors":report["errors"]}); continue
        if e.get("victim")!=player: continue
        out.append(make_scenario(e.get("source","cs2-demo"),e["map"],e["round"],
            e["victim"],e["killer"],e["weapon"],e.get("headshot",False),
            e["victim_pos"],e["victim_ang"],e["killer_pos"],e["killer_ang"],
            e.get("victim_hp",100),e.get("killer_hp",100),e.get("clock_s"),e.get("tick")))
    return out,errors
def from_events(events,player):
    return from_events_checked(events,player)[0]
def from_dem(path,player):
    from demoparser2 import DemoParser  # open source, optional dependency
    p=DemoParser(path)
    deaths=p.parse_event("player_death",player=["X","Y","Z","health"],other=["total_rounds_played"])
    raise SystemExit("demoparser2 present: map its DataFrame columns to from_events() "
                     "fields per adapters/cs2.md; column names vary by parser version, "
                     "verified mapping lands with first real demo, not guessed here.")
if __name__=="__main__":
    path,player=sys.argv[1],sys.argv[2]
    if path.endswith(".json"):
        events=json.load(open(path)); sc=from_events(events,player)
        print(json.dumps({"extracted":len(sc),"worst":rank_worst(sc)},indent=1))
    else: from_dem(path,player)
