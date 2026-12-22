# Install - CSTL Hooks/Stats

Requires: Counter-Strike 1.6 (player supplied), Metamod, AMX Mod X 1.10.
Inside the CSTL one-install bundle this lands in Half-Life/cstl/addons/;
standalone server operators use their normal addons path. Nothing goes
inside a stock cstrike folder in the bundle route.

1. Compile scripting/cstl_hooks.sma with amxxpc, or use the release
   .amxx built from this exact source (hash in MANIFEST.sha256 once built).
2. Copy cstl_hooks.amxx to addons/amxmodx/plugins/.
3. Copy configs/cstl_hooks.cfg to addons/amxmodx/configs/ and exec it
   after map load, or copy its cvars into amxx.cfg.
4. Add one line to addons/amxmodx/configs/plugins.ini: cstl_hooks.amxx
5. Set cstl_owner_steamid to your SteamID before any non-solo use.
6. Restart the server or change map. Say .hooks to see status.
   Output: cstl_hooks.jsonl and cstl_hooks_session.jsonl in the AMXX
   logs directory.

Uninstall: remove the plugins.ini line, delete the .amxx and cfg.
JSONL logs are yours; keep or delete them. No other files are touched.
