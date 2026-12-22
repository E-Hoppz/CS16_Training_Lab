"""Open hook bus. Every link in the loop is a named hook anyone can tap.
Hooks: gsi.payload, round.flagged, demo.death, scenario.created,
scenario.ranked, inference.finding, drill.generated, drill.result,
stats.writeback.
Website/Dreamcast hooks (Dec 20 2026, dreamcast/WEBSITE-HOOK-dec20.md):
website.play.clicked, website.session.started, dreamcast.session.started,
dreamcast.result.exported, stats.feed.received, stats.feed.claimed,
profile.updated. Same schema every surface; payloads carry source_surface,
consent_level, and verification_level (server_verified, demo_verified,
client_reported). Tracking is opt-in; guest play works with it off."""
HOOKS=["gsi.payload","round.flagged","demo.death","scenario.created",
       "scenario.ranked","inference.finding","drill.generated",
       "drill.result","stats.writeback",
       "website.play.clicked","website.session.started",
       "dreamcast.session.started","dreamcast.result.exported",
       "stats.feed.received","stats.feed.claimed","profile.updated"]
class HookBus:
    def __init__(self): self._subs={h:[] for h in HOOKS}; self.log=[]
    def on(self,hook,fn):
        assert hook in self._subs, f"unknown hook {hook}"
        self._subs[hook].append(fn); return fn
    def emit(self,hook,payload):
        assert hook in self._subs, f"unknown hook {hook}"
        self.log.append({"hook":hook,"payload":payload})
        for fn in self._subs[hook]: fn(payload)
        return payload
