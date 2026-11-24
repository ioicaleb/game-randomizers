# Sid Meier's Pirates! (2004): enhancement mod and randomizer

Status: research. Nothing is built. Tests ran on an isolated copy with its own Proton prefix and saves.

Target: Steam app 3920, game version 1.0.2.0, under Proton. The game is 32-bit.

## Plan

1. Enhancement mod: performance, quality of life and visuals. It should work without Archipelago.
2. Randomizer, built on what the mod learns.

The randomizer must keep several activities open at all times, and a few lucky finds should allow an early,
underprepared attempt at the ending.

## Constraints

- `Pirates!.exe` is encrypted on disk, probably by its copy protection. Do not remove or bypass that.
- Use loose data files, settings and runtime hooks. Never ship the game's own files.

## Confirmed in the test copy

- The game runs under Proton Hotfix (11.0) on a hidden display, using WineD3D.
- **Loose files override the archives.** A changed `Assets/credits_enu.txt` replaced the packed copy in game.
- `Config.ini` accepts 1280x720. The 3D menu fills the screen, but the menu's title and footer are cropped.
- At 16:9 the UI is scaled to the screen width and cropped vertically, while the mouse is scaled to the height. At
  1280x720 that gives `mouse y = 0.75 * drawn y + 90`. The sailing HUD, career form and town text are all cut off.
- **4:3 is the working baseline.** At 1280x960 and 1440x1080 the menu, career form, town and full sailing HUD are
  visible,
  and the mouse lines up. 960x720 exited during startup once, so do not recommend it.
- Not tested yet: dancing and real GPU performance.

## Archive format (`Assets/*.FPK`)

- Header: `u32` version (2), `u32` file count.
- Each entry: `u32` name length, name with every byte increased by 1, padding to 4 bytes, `u64` timestamp, `u32` size,
  `u32` offset.
- The ten archives hold 15,116 files, including `.nif` models, `.kf` animations, `.dds` textures and `.ini` settings.
- Text files such as the credits are UTF-16.

## Settings worth testing

- `Config.ini`: resolution, `AdvancedLighting`, `WaterDetail`, `WorldDetail`, `ObjectDetail`.
- `landscape.ini`: `ShadowMaps`, `ShadowResolution`, `FadingEnabled`, texture scaling and terrain streaming distances.
- `advancedlighting.ini`, `watersparkle.ini`, `wake.ini`, and the `Assets/Shaders` folder.

## Next steps

1. Make the duel keys easier to remember, make window placement automatic, test dancing, then look for a true
   widescreen UI fix.
2. Compare the settings above in real scenes, measuring frame time and memory.
3. Find where career state lives for randomizer checks and items.

## Display findings on a 1080p Linux desktop

- Pirates fails with "Initialization Error" if the requested size is not a display mode. 1440x1080 is not offered by
  1080p monitors.
- A Wine virtual desktop of exactly the game's size avoids the error. A 1920x1080 desktop with a 1440x1080 game does
  not.
- A 1440x1080 desktop is clipped by the title bar and panel. 1280x960 fits, shows the full UI and keeps the mouse
  aligned.
- Confirmed on the real display under Steam: a 1280x960 virtual desktop shows the full UI on a 1080p monitor.
- The window can open on any monitor, so placement is not automatic yet.
- Keyboards without a numpad need `KeyMap.ini` changes. Letter rebinds work in real duels, but the first layout
  (`W` chop, `S` parry, `X` slash) felt awkward and was hard to remember.
- The preferred one-hand duel layout is `Q` chop, `W` jump, `A` thrust, `S` parry, `D` taunt, `Z` slash, `X` duck.

## On-screen key guides

- The in-game panels load from `keypad_*.tga`. A loose `keypad_nav.dds` was ignored, and a loose `keypad_nav.tga`
  appeared.
- These TGAs are 256x256, 32-bit and stored bottom-up, with a footer that must be kept.
- Releases must generate lettered guides from the player's own files, because the game's art cannot be shipped.

## Enhancement installer (`mod/pirates_enhance.py`)

- Standard-library Python. `install --no-numpad`, `--resolution WxH`, `--wine-desktop WxH`; `uninstall`; `preview DIR`.
- No-numpad keys follow one rule: numpad 789/456/123 becomes QWE/ASD/ZXC for duels, dancing, land battles and
  sneaking. Sailing and ship battles keep their letter keys and use the arrows.
- Key guides are rebuilt from the player's archives. Labels come from `glyphs.py`, made by `tools/make_glyphs.py`.
- Labels not yet confirmed are left as digits: sailing 7, 1 and 3, land battle panel C and the land party panel.
- Tested on the test copy: an install then uninstall restored every file byte for byte, and the relabelled sailing
  guide showed in game. The duel, dance and land battle guides have not been seen in game yet.

## Randomizer proposal (draft for review)

Pirates is open from the start: any port, any nation, any ship. The randomizer should take away tools that change how
you play, not places.

| Group | Examples | Effect |
|---|---|---|
| Specialists | Navigator, Gunner, Sailmaker, Carpenter, Surgeon, Cook, Quartermaster | Ship and crew bonuses |
| Personal gear | Balanced sword, fine clothes, dancing shoes, telescope and other shop items | Duels, dancing, sailing |
| Ship classes | Sloop, brigantine, frigate and larger | Which ships you may command |
| Clues | Map pieces for treasure, lost cities and family members | Lead to further checks |

Possible checks: promotions with each nation, each famous pirate defeated, each family member rescued, treasures and
lost cities found, each governor's daughter's affection level, and each ship class captured.

Goal ideas: defeat the Marquis de Montalban, rescue the whole family, or retire with a chosen score. The Montalban hunt
suits the "short lucky path": the right clue items could lead to him early, with a weak ship.

### Save file findings

- A save starts with a `u32` length and a text header: name, rank, place and date. Fields after it shift with the
  header's length, so offsets below are measured from the header's end.
- Relative `2887`: crew (`u32`). `2891`: gold (`u32`). `2895` onward: other ship stores, changing between saves.
- Port names are stored as text near the start, so the town table can be located from them.

### Open questions

1. Is the save layout the same as the in-memory layout? If so, a memory client can find career state from it.
2. Which addresses hold specialists, gear and promotions? Compare saves taken before and after each one changes.
3. Can ship classes and specialists be blocked while the game runs, or only removed after the game grants them?

## Live memory (2026-11-24)

`tools/wine_memory.py` runs with a Windows Python inside the game's Wine prefix and finds, reads or writes memory.

- **Reading memory works from inside the game's Wine prefix.** A Windows program in the same prefix can use
  `ReadProcessMemory` and `WriteProcessMemory`. A Linux process can't, because the game's parent is `init` and
  `ptrace_scope` is 1. On Linux the client must therefore run inside the prefix (as players already do for other
  memory-reading Archipelago clients), or ship a small Windows helper.
- **Career data is at fixed addresses.** Crew (`u32`) is at `0x869AB0` and gold (`u32`) at `0x869AB4`, followed by food,
  luxuries, goods, spice, sugar and cannon. They stayed put
  across a restart and a different save.
- The save is mostly a copy of the memory block starting at `0x868F69`, but variable-length fields shift later
  offsets. Decode fields from memory, and use saves only as hints.

## Item pool from the game's encyclopedia

| Group | Entries | As items |
|---|---|---|
| Special items | 17 categories, basic and improved: swords, pistols, armor, fencing shirts, spyglasses, rutters, weather instruments, musical instruments, disguises, medicines, native artifacts, religious items, jewelry, dancing shoes, headgear, lockpicks, signaling devices | 17 progressive items, two levels each |
| Specialists | Carpenter, Cook, Cooper, Gunner, Navigator, Sailmaker, Surgeon, Quartermaster | 8 items |
| Ship upgrades | Bronze Cannon, Copper Plating, Cotton Sails, Fine-Grain Powder, Iron Scantlings, Triple Hammocks | 6 items |
| Ammunition | Chain Shot, Grape Shot | 2 items |
| Ranks | Captain to Duke, per nation | Checks, not items |

### Next steps

1. Find the special item, specialist and upgrade fields. Setting the 16 values after cannon to 1 changed nothing
   on the Status screen, so they are elsewhere. Gold written to `0x869AB4` showed in the sailing HUD at once.
2. Find promotion, family, famous pirate and treasure state the same way.
3. Decide how to block an item the game grants on its own: take it back and send the check instead.

