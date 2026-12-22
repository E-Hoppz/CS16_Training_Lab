"""GSI-to-drill bridge: the whole Run It Back loop in one call.

  GSI payloads (live, localhost)  -> round.flagged on death
  demo death events (offline)     -> scenarios, worst first
  demo tick samples per round     -> bad-input findings (inference.py)
  worst scenario + findings       -> drill cfg with focus lines

Data honesty: source labels travel with the data. Example fixtures stay
labelled EXAMPLE in the drill cfg header and in every returned record.
A real demo is source "cs2-demo"; nothing here upgrades a label.
"""
import json, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from validation import validate_gsi, validate_tick_sample, is_example_source
from inference import analyze_duel
from demo_extract import from_events_checked
from scenario import rank_worst
from drill_gen import drill_cfg
from hooks import HookBus


def run_bridge(gsi_payloads=(), demo_events=(), tick_duels=None,
               player="E-Hoppz", bus=None):
    """tick_duels: {round_key: [tick samples]} or {round_no: [...]}.
    Returns dict with flagged rounds, scenarios, findings per round,
    drill cfg text, and validation reports. Never raises on bad input."""
    bus = bus or HookBus()
    tick_duels = tick_duels or {}
    flagged, gsi_reports = [], []
    alive = True
    for p in gsi_payloads:
        report = validate_gsi(p)
        gsi_reports.append(report)
        if not report["ok"]:
            continue
        bus.emit("gsi.payload", p)
        hp = ((p.get("player") or {}).get("state") or {}).get("health")
        if hp == 0 and alive:
            alive = False
            flag = {"map": (p.get("map") or {}).get("name"),
                    "phase": (p.get("round") or {}).get("phase"),
                    "reason": "local player death", "needs_demo": True}
            flagged.append(bus.emit("round.flagged", flag))
        elif hp and hp > 0:
            alive = True

    scenarios, event_errors = from_events_checked(list(demo_events), player)
    for s in scenarios:
        bus.emit("demo.death", s)
        bus.emit("scenario.created", s)
    worst = rank_worst(scenarios)
    if worst:
        bus.emit("scenario.ranked", worst)

    findings_by_round = {}
    for key, samples in tick_duels.items():
        bad = [validate_tick_sample(s) for s in samples]
        bad = [r for r in bad if not r["ok"]]
        src = "example-fixture" if any(
            is_example_source((s or {}).get("source", ""))
            for s in samples if isinstance(s, dict)) else None
        result = analyze_duel(samples, source=src or _duel_source(key, scenarios))
        result["invalid_samples"] = bad
        findings_by_round[str(key)] = result
        for f in result["findings"]:
            bus.emit("inference.finding", {"round_key": str(key), **f})

    drill = None
    if worst:
        top = worst[0]
        result = _findings_for(top, findings_by_round)
        drill = drill_cfg(top, findings=(result or {}).get("findings"))
        bus.emit("drill.generated", {"scenario_id": top["id"],
                                     "source": top["source"],
                                     "is_example": is_example_source(top["source"])})
    return {"flagged": flagged, "gsi_reports": gsi_reports,
            "scenarios": scenarios, "event_errors": event_errors,
            "worst": worst, "findings_by_round": findings_by_round,
            "drill_cfg": drill,
            "hooks_fired": [e["hook"] for e in bus.log]}


def _duel_source(key, scenarios):
    for s in scenarios:
        if str(s["round"]) in str(key):
            return s["source"]
    return "cs2-demo"


def _findings_for(scenario, findings_by_round):
    for key, result in findings_by_round.items():
        if str(scenario["round"]) in key:
            return result
    return None


if __name__ == "__main__":
    # Offline demo over the labelled example fixtures.
    import pathlib
    root = pathlib.Path(__file__).resolve().parent.parent
    gsi = json.loads((root / "examples/gsi_payloads.example.json").read_text())
    events = json.loads((root / "examples/demo_events.example.json").read_text())
    ticks = json.loads((root / "examples/bad_input_ticks.example.json").read_text())
    out = run_bridge(gsi["payloads"][:2], events, ticks["duels"])
    print("EXAMPLE FIXTURE RUN (not real CS2 data)")
    print("flagged:", out["flagged"])
    for key, r in out["findings_by_round"].items():
        print(key, "source=", r["source"], "example=", r["is_example"],
              "findings=", [f["code"] for f in r["findings"]],
              "insufficient=", [m["check"] for m in r["insufficient_data"]])
    print(out["drill_cfg"])
