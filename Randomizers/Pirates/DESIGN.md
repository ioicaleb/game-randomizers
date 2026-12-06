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
2. Answered below: see "Career memory map".
3. Can ship classes be blocked while the game runs, or only removed after the game grants them?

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

## Career memory map (confirmed 2026-11-24)

Found by reading the running game's code (the file on disk is compressed, so the code was read from memory; nothing
was changed on disk) and confirmed by writing each value and checking the Status pages in the test copy.

| Address | Type | Meaning |
|---|---|---|
| `0x869A88` | `u16` x 4 | Rank per nation: Spain, England, France, Holland. 1 = no rank, 2 = Captain ... 9 = Duke. Writing 3 for England showed "English: Major (2/8)" |
| `0x869AB0` | `u32` | Crew |
| `0x869AB4` | `u32` | Gold |
| `0x869B1C` | `u16` | Lost relatives found (0-4, each worth 4 quest points) |
| `0x869B1E` | `u16` | Lost cities found (0-4, each worth 4 quest points) |
| `0x869B20` | `u8` x 17 | Special items, in the order of `[PROP1]` in `text.ini`. 0 = none, 1 = basic, 2 = improved |
| `0x869B34` | `u32` | Specialists bit field, bit order as `[SPEC]`: Carpenter, Sailmaker, Cooper, Gunner, Surgeon, Navigator, Quartermaster, Cook |
| `0x814324` | `u16` | Flagship upgrades bit field, bit order as `[UPGRADE]`: Copper Plating, Cotton Sails, Triple Hammocks, Iron Scantlings, Chain Shot, Grape Shot, Fine-Grain Powder, Bronze Cannon |
| `0x862014` | 9 x 28 bytes | Famous pirates: Morgan, Blackbeard, Kidd, Lafitte, Bonnet, L'Olonnais, Brasiliano, Roberts, Rackham. `+0` (`u32`) = 0 when defeated; `+4` bit 0 = treasure found |

Special item order: Swords, Pistol, Vest (armor), Fencing Shirt, Spyglass, Rutter, Weather Glass, Fiddle, Disguise,
Medicine, Native Artifact, Religious Item, Jewelry, Dancing Shoes, Hat, Lockpicking Kit, Signaling Mirror. The
lockpick escape code reads `0x869B2F`, item 15, which pins the order.

Notes:

- Writing a specialist bit took effect at once: adding the Cooper raised food from 2 to 3 months.
- `0x814324` held `0x38` in the test save before any write and showed no upgrade icons, so it may be one of several
  fleet slots, or the upper bits mean something else. Writing `0x03` showed two upgrade icons on the flagship. Confirm
  what happens when the flagship changes.
- **Romance:** the city table at `0x85BF74` has 44 records of `0x94` bytes; `+4` (`u16`) is that city's romance level
  in hearts. The Status page shows the best one: 3 hearts with a beautiful daughter in Cumana counted 5 of 10 points.
  Record `+0x18` onward belongs to the same city (`+0` the upgrade offer seed seen in the shipwright code).
- **Villains (partly mapped):** the Status page reads `0x85A648` (`u32`), map-piece bits `0x100 << i` in `0x85A758`
  for four villains, and bit `0x80000` of `0x85A164`, which shows them all. Writing `0x85A648 = 1` with bit `0x200`
  gave 6/10 and three map pieces; `0x85A648 = 2` with no bits gave 8/10 and a whole map. These look like a quest stage
  plus map pieces rather than a simple count, so watch them change in real play before using them.

### Item finds as checks (not used)

Special items bought or given in game were considered as checks, but once the multiworld has sent the improved
version, the game stops offering that kind, so the check could never be reached. The world takes those finds back
instead (see Keep Game Finds).

## World and client (0.2.0, untested in game)

`sidmeierspirates/` holds the world: 50 items (34 progressive special item steps, 8 specialists, 8 upgrades) plus
Chests of Gold, and 61 checks (32 promotions, 9 pirates, 9 treasures, 4 relatives, 4 lost cities, 3 romance).
Goals: reunite the family (default), defeat a chosen number of famous pirates, or reach Duke. Logic counts dueling,
gunnery and sailing tools for the higher ranks, the stronger pirates and the last two relatives and cities, and the
third heart of romance needs Dancing Shoes. Tests pass.

The client follows Little Inferno: `/proc/<pid>/mem` on Linux and `ReadProcessMemory` on Windows. On Linux this needs
`ptrace_scope` 0 (the setup guide says so), because the client doesn't start the game. Its read, block, refund and
gold logic was checked against fake memory laid out like the test save.

### Next steps

1. Play test with the client: confirm checks fire, gifts are taken back and refunded, and gold arrives.
2. Confirm the flagship upgrade field when the flagship changes, and what the `0x38` seen in the test save meant.
3. Watch the villain fields change in real play, then add villain checks and a Montalban goal. Romance levels can
   be checks now (see the memory map).
4. Decide whether a save should be bound to its multiworld, as Game Dev Tycoon does.
