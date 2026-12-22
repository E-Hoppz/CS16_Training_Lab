import json,sys,threading,time,urllib.request
sys.path.insert(0,"src")
from http.server import HTTPServer
import gsi_listener, demo_extract, drill_gen
from scenario import rank_worst
# Step 1 GSI: alive payload, then death payload -> flagged once
srv=HTTPServer(("127.0.0.1",0),gsi_listener.H); port=srv.server_address[1]
threading.Thread(target=srv.serve_forever,daemon=True).start()
def post(p): return json.load(urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}",data=json.dumps(p).encode(),headers={"Content-Type":"application/json"})))
base={"map":{"name":"de_dust2","team_ct":{"score":5},"team_t":{"score":4}},"round":{"phase":"live"},"player":{"state":{"health":100}}}
print("GSI alive:",post(base))
base["player"]["state"]["health"]=0
print("GSI death:",post(base))
print("GSI death again (no double flag):",post(base))
srv.shutdown()
# Step 2 demo extraction from example events (labelled example, not a real demo)
events=json.load(open("examples/demo_events.example.json"))
sc=demo_extract.from_events(events,"E-Hoppz"); worst=rank_worst(sc)
print(f"DEMO extracted={len(sc)} worst_rounds={[s['round'] for s in worst]}")
json.dump(worst,open("examples/scenarios.worst.json","w"),indent=1)
# Step 3 rebuilt drill from worst scenario
cfg=drill_gen.drill_cfg(worst[0]); open("drills/run_it_back_worst.cfg","w").write(cfg)
print("DRILL:\n"+cfg)
assert len(sc)==3 and worst[0]["headshot"] and "bot_chatter off" in cfg
print("PROOF OK: GSI flag + extraction + drill, hooks:",[e["hook"] for e in gsi_listener.bus.log])
