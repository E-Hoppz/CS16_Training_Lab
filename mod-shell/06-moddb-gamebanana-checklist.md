# ModDB / GameBanana Release Checklist

This is the realistic first ship. Steam waits on Valve's written answer
(see 05-steam-support-ticket-draft.md). ModDB and GameBanana host free
mods that require the base game every day; CSTL fits that shape exactly,
as long as the package ships only our files and the page copy is honest.

## Before either page exists

- [ ] Gate 1 passed on Sam's PC: menu, listen server, plugins, gamedir
      behavior, all recorded with screenshots
- [ ] Gate 2 passed: audit complete, validator clean, MANIFEST.sha256
      generated from release zip
- [ ] Gate 5 passed: clean install + uninstall test, cstrike untouched
- [ ] Version number chosen (start 0.1.0 beta honesty, not 1.0 theater)
- [ ] Changelog written: what drills exist, what does not yet
- [ ] Elisha approves exact page copy, screenshots, and file description

## Page copy rules, both sites

- Title: CSTL. Subtitle may say "a free training mod for Counter-Strike
  1.6". Never the word "official", never "Counter-Strike: CSTL" as if it
  were a Valve product line.
- First paragraph states: fan-made, not affiliated with Valve, requires
  owning Counter-Strike 1.6 on Steam, ships no Valve files, free, GPL
  code with source included.
- Requirements box: CS 1.6 installed, Windows, disk space of our folder.
- Honest limits box: solo/listen/LAN training focus, gamedir behavior as
  tested, no VAC-secured claim, no modified client.
- Screenshots: real captures from Gate 1 test, menu + drills in game.
  No mockups passed off as gameplay. Homage menu art may appear in
  screenshots of the actual mod; the page banner/header art is original
  FrogHouse art from the brand packet, same rule as a Steam capsule.
- Download description repeats install path and uninstall steps.
- Credits section: FrogHouse Records, AMX Mod X team, Metamod team,
  any community plugin authors, Valve credit line.
- Support link: froghouserecords.com/cstl. No Discord requirement, no
  account wall between player and download beyond the host site's own.

## ModDB specifics

- [ ] Mod profile under FrogHouse account, genre/category as FPS mod for
      Half-Life engine with CS 1.6 requirement stated in summary
- [ ] File upload is the exact validated zip, hash posted in description
- [ ] News post for release, written plain, no hype claims Gate 1 did
      not prove
- [ ] Watch comments first week; install-failure reports get a pinned
      troubleshooting reply, and real bugs go to the checklist

## GameBanana specifics

- [ ] Submission under Counter-Strike 1.6 mods/tools category that fits
      a training mod; if category fit is unclear, ask via site rules
      rather than miscategorizing
- [ ] Same copy rules as above; GameBanana audiences know CS file
      structure, so state clearly that nothing goes inside cstrike
- [ ] File hash posted, version in filename: cstl-0.1.0.zip style

## After release

- [ ] Download counts and comments logged weekly in goal files
- [ ] Any Valve contact, takedown, or condition: comply first, discuss
      second, save the message verbatim
- [ ] Bug reports triaged into the implementation checklist; no silent
      re-uploads, every fix is a new version with changelog
- [ ] Steam conversation continues only through the ticket route; the
      ModDB/GameBanana pages never promise a Steam release
