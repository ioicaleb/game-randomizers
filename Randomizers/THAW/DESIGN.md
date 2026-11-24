# Tony Hawk's American Wasteland (ReTHAWed) randomizer

Status: research. Nothing is built. ReTHAWed 5.0.1.0 runs in an isolated test copy.

This is an original build. Do not read, copy or adapt any other THAW Archipelago client or its data.

## Design test

When a player lacks the item for one thing, there must be something else worth doing while they look for it. Logic
should keep several activities open at every stage. A few lucky finds should be able to open the ending early, leaving
the player badly underprepared but able to try it.

## What the game files show

- ReTHAWed's scripts are in `data/mod/qb.pak.wpc` (table) and `qb.pab.wpc` (contents), with 501 script files.
- Each table entry is `0xC0` bytes: type, data offset relative to the entry, size, then checksums, with the path at
  `0x20`. Data starts at `entry position + offset - size of the .pak file`.
- Script bodies are compressed individually. Each starts with magic `0xBABEFACE`, then `u32` uncompressed size and
  `u32` compressed size. Bodies use LZSS with a 4096-byte window starting at 4078. All 8,059 bodies decode to their
  stated size.
- Career progress appears to run on "atoms". `career_scripts` and a debug menu can unlock one by hand, which may give
  the mod a built-in way to control progression.
- Level text describes Pro, Guest and Secret goal lists, zone graffiti styles, a Learn BMX step and some cash-gated
  access. ReTHAWed also adds Classic Mode tours, which could become an optional check group.
- ReTHAWed ships `modding_api`, `modding_api_utils` and `modding_callbacks` scripts, plus a `UserMods` folder.
- `zone_links` names the transitions between zones:

| Zone code | Links to |
|---|---|
| `HO` | `BH`, `DT` |
| `BH` | `HO`, `SM`, `SR` |
| `DT` | `HO`, `EL`, `SV` |
| `EL` | `DT`, `LV` |
| `SM` | `BH`, `OI` |

  The zones branch instead of running in one line, which suits the design test. Full zone names are not confirmed.
- The goal scripts have separate types, including gaps, races, combos, collection, graffiti, skate letters, secret
  tapes, bike goals and cash goals. These are candidates for checks that stay open while a story goal is blocked.

## Live test results (2026-11-23)

- `THAWPM.exe` reaches the main menu under Wine on a hidden display, in an isolated copy with its own prefix and saves.
- That launch is **base THAW with PARTYMOD, not ReTHAWed**. A file trace shows it loading `data/pak/qb_e`, and it never
  opens `data/mod/qb`. No ReTHAWed launcher or DLL was found by filename on this machine.
- The install has no `binkw32.dll`. The test copy borrows one from another installed game. Never ship that file.
- Editing a string in the test copy's `qb_e.pab.wpc` changed the main menu label, so edited script data does load.
- Pressing keys during the intro crashed the game once. Waiting for the menu did not.
- The Linux ReTHAWed updater needs glibc 2.43 and OpenSSL 3.2 or newer, so it exits at startup on Linux Mint 22.3. It
  works when started through a private copy of newer libraries, without changing the system.
- The updater installed ReTHAWed 5.0.1.0 and its own `binkw32.dll`. `reTHAWed.exe` reaches its first-run language screen
  under Wine.
- The same update was applied to the real install. It reaches the same screen, and the existing save was unchanged.

## Custom code: what is known (2026-11-24)

- `rthw.dll` scans `data/mod/UserMods/<type>` folders for maps, skaters, music packs, CAS items and graphics. The only
  script files it loads by pattern are music packs (`%s\*.qb.wpc`), which `startup.qb` loads from
  `mod/Qb/MusicPacks/%d.qb.wpc`.
- `modding_callbacks` registers named callback types and runs scripts registered for them ("Executing
  ScriptCallback"). A loaded script file that registers a callback is the likely entry point for our code.
- Script bodies use checksums for names, so a test needs our own QB compiler. Writing one is the next step for
  question 1.

## Own script code runs (2026-11-24)

- Script names are QB keys: the bitwise NOT of CRC-32 over the lower-case name (`printf` = `0x2DE8C60E`). Archive
  entries are keyed the same way by path.
- A script file is a 28-byte header (flags, file size, fixed 20 bytes) followed by items. Each item is `u32` type
  (`0x00070400` script, `0x000A0400` struct), name key, file key, data offset and next. A script's data is
  `0xBABEFACE`, uncompressed size, compressed size and the body; equal sizes mean it is stored uncompressed.
- Bodies are token streams: `0x01` new line, `0x16` name, `0x17` integer, `0x1B` string, `0x07` `=`, `0x0E`/`0x0F`
  brackets, `0x47`/`0x48` if/else with a 16-bit offset, `0x24` end of script, and so on.
- Test: our own assembler rebuilt `modding_callbacks.qb` with an added `Printf` that computes `2 + 3` and a brand-new
  script, appended to `qb.pab.wpc` with its table entry repointed. The game's `debug.txt` showed both lines
  ("Claude AP test: 2 + 3 = 5", "Claude AP test: a new script ran.").
- The first patched run stalled because my decompressor filled its window with zeros. The window starts filled with
  spaces; with zeros, a `begin` token (`0x20`) in the callback runner came out as `0x00` and the game hung there. With
  the fix, a fully rebuilt file runs and startup completes. Appending to `qb.pab.wpc` is safe.
- `tools/thaw_qb.py` lists, disassembles and searches the scripts, naming checksums from the game's own strings.

### Talking to the client through `rethawed.ini`

- Scripts can read and write ReTHAWed's settings file in the game folder with `RT_GetINIValue`, `RT_SetINIValue`
  and the string and checksum versions. The result comes back as `<value>`.
- Test: a startup script read `Ping=7` written from outside, and its `RT_SetINIValue` created `rethawed.ini` with
  `[Claude] Tick=0` at once. So the file can carry items in and checks out, with no memory access.
- Not yet shown: whether the game re-reads the file while running. A script started with `SpawnScriptLater` during
  startup never ran (probably cleared when the front end loads), so the next test needs a script that keeps running
  during play, started from a gameplay or level script.

- ReTHAWed's other mod types can't run code: music packs only supply arrays, and level mods load with their level.
  So custom code will come from patching ReTHAWed's own script archive before launch.

### Finding a script that keeps running (open)

- `[Debug] Autolaunch=freeskate`, `AutolaunchLevel=Z_HO` and `AutolaunchGame=singlesession` in `rethawed.ini` start
  the game straight into free skate, which makes in-level tests possible without driving the menus. In that mode
  startup turns script `Printf` off, so tests should write to the INI instead of the log.
- Hooking the time-of-day setup script (`0xD99EE043` in `tod_manager.qb`) stalls the level load at "Setting up TOD
  systems" at high CPU. The unmodified game gets past it. Tried: a stub that calls a copy of the original, a
  single-pass script with no loop, and appending a full replacement under the same name. All three stall.
- Not yet tested: whether merely appending an item to `tod_manager.qb` breaks it (that file has many filled-in
  structs), or whether a different hook works. Moving existing items needs their inner pointers fixed, so edits
  should leave existing bytes in place.
- `tools/research/qbasm.py` is the small assembler used for these tests.

## Questions to answer

1. Answered: patch the script archive (see above).
2. Can a zone transition be blocked and reopened safely while the game is running?
3. Can individual abilities be disabled and restored, and which ones change play the most?
4. Which goals can be done out of story order?
5. Which goal or event marks the normal ending?

## Next steps

1. Read the script bytecode for atoms, zone links and goals.
2. Test a harmless custom script on an isolated copy of the game.
3. Draft the zone, ability and check lists for review.
