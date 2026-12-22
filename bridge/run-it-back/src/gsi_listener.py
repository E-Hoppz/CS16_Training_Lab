"""Step 1: CS2 GSI listener. Localhost HTTP only, no injection, no memory reads.
CS2 POSTs JSON per gamestate_integration_cstl.cfg. Flags death rounds live.
Run: python3 gsi_listener.py [port]  (default 3000)

Hardening (Dec 21):
- Payloads are schema-validated (validation.validate_gsi). Invalid JSON,
  non-object JSON, or schema errors get HTTP 400 and flag nothing.
- Body size cap 64 KiB; GSI payloads are a few KB, anything bigger is not GSI.
- Optional shared token: set env CSTL_GSI_TOKEN and put the same value in
  the cfg "auth" block; payloads without auth.token matching are rejected.
  Unset (default solo use) keeps the Dec 20 behaviour.
- Binds 127.0.0.1 only, as before. Never expose this port.
"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from hooks import HookBus
from validation import validate_gsi

MAX_BODY = 64 * 1024
bus = HookBus(); state = {"alive": True, "round": None}


def handle_payload(p, bus=bus, state=state, token=None):
    """Returns flagged-round dict or None. Raises ValueError on invalid
    payload or bad token; the HTTP layer turns that into a 400."""
    report = validate_gsi(p)
    if not report["ok"]:
        raise ValueError("invalid GSI payload: " + "; ".join(report["errors"]))
    if token:
        sent = (p.get("auth") or {}).get("token")
        if sent != token:
            raise ValueError("GSI auth token mismatch")
    bus.emit("gsi.payload", p)
    hp = (p.get("player") or {}).get("state", {}).get("health")
    rnd = (p.get("round") or {}).get("phase"); mapn = (p.get("map") or {}).get("name")
    score = ((p.get("map") or {}).get("team_ct", {}).get("score"),
             (p.get("map") or {}).get("team_t", {}).get("score"))
    if hp == 0 and state["alive"]:
        state["alive"] = False
        return bus.emit("round.flagged", {"map": mapn, "phase": rnd, "score": score,
                                          "reason": "local player death",
                                          "needs_demo": True,
                                          "warnings": report["warnings"]})
    if hp and hp > 0:
        state["alive"] = True
    return None


class H(BaseHTTPRequestHandler):
    token = None  # set from env in __main__; tests may override

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if length < 0 or length > MAX_BODY:
            return self._reply(413, {"ok": False, "error": "body size rejected"})
        body = self.rfile.read(length)
        try:
            flagged = handle_payload(json.loads(body or b"{}"), token=self.token)
        except Exception as e:
            return self._reply(400, {"ok": False, "error": str(e)})
        self._reply(200, {"ok": True, "flagged": flagged})

    def _reply(self, code, obj):
        out = json.dumps(obj).encode()
        self.send_response(code); self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out))); self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    H.token = os.environ.get("CSTL_GSI_TOKEN") or None
    print(f"CSTL Run It Back GSI listener on 127.0.0.1:{port} (localhost only, "
          f"token {'on' if H.token else 'off'})")
    HTTPServer(("127.0.0.1", port), H).serve_forever()
