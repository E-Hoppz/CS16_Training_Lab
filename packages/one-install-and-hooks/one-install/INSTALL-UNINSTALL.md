# CSTL one install - plain steps (draft, not human tested)

You need: Counter-Strike 1.6 from Steam, Windows. CSTL is free and
fan-made, not affiliated with Valve, and ships no Valve files. Your
cstrike folder is never modified.

## Install

1. Unzip the release. Run Install-CSTL.ps1 (or follow the manual steps
   in the mod README).
2. The installer finds your Half-Life folder, checks Counter-Strike 1.6
   is really there, and stops with a plain message if it is not.
3. Any existing cstl folder is backed up with a date stamp first.
4. The cstl mod folder is copied beside cstrike, plugins and source
   included. File hashes are verified against MANIFEST.sha256.
5. Optional companion: the Run It Back bridge and CSDOGTAG tracker live
   outside the game folder. The CS2 GSI cfg is copied only with your
   consent. The bridge listens on your own machine only (127.0.0.1).
6. Launch from the CSTL shortcut. First check: menu loads, a listen
   server starts on a stock map, plugins load, bot chatter is off.

Set cstl_owner_steamid to your SteamID before using CSTL anywhere
beyond solo practice. Dangerous and test commands are owner-only;
other players and bots are denied by default.

## Uninstall

1. Run Uninstall-CSTL.ps1. It refuses to delete anything that is not a
   CSTL folder with a CSTL liblist.gam.
2. The cstl folder and shortcut are removed. A dated backup can be
   restored if you ask for it.
3. Companion and GSI cfg removal is optional and asks first. Your
   stats files are yours: export them before deleting anything.
4. Counter-Strike itself was never touched, so nothing needs repair.

## Your stats

Hooks JSONL, session JSONL, scenario JSON and inference findings are
plain text files on your disk. Read them, back them up, feed them to
your own tools. Public tracker profiles are opt-in only; local use
needs no account.
