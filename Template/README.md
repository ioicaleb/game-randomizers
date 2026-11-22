# Randomizer starter kit

Everything needed to start an Archipelago randomizer for a new game: tools to figure out how the game stores
things, and a working world + client skeleton to fill in. For the reasoning behind it, read
`Unpacked Games/SoT/How it works.md` (especially section 15).

```
Template/
  new_randomizer.py     copies the template into Randomizers/<Game>/ with the names filled in
  tools/scan.py         file scanner: strings, find, diff, snapshot/changed, hexdump, stride, records
  tools/memscan.py      live memory search for a running game (Linux / Proton)
  world/                the apworld skeleton (Items, Locations, Options, regions + goal, client, manifest)
```

## 1. Create it

```
python3 Template/new_randomizer.py "Game Name" gameNickname --author yourname
```

This makes `Randomizers/GameName/gameNickname/` and copies the tools next to it. The nickname is lowerCamelCase and
becomes the `.apworld` name. `python3 build_apworlds.py gameNickname` builds it straight away. The template world
generates as-is, so you can check the setup before changing anything.

## 2. Find out how the client can touch the game

Ask these in order. The first "yes" decides the client's design:

| Question | If yes |
|---|---|
| Is there a mod loader? (BepInEx for Unity, UE4SS for Unreal, a built-in mod API) | Write a mod that hooks the game's own functions. Most reliable. |
| Does the game save what you've done in readable-ish files? | Read checks from saves (Stick of Truth, the template client) |
| Can you see the values in memory? | Read/write memory (Little Inferno, Stick of Truth deliveries) |
| Are item definitions in data files? | Patch them before launch (Stick of Truth chests) |

## 3. Find the signals (the detective work)

Every check needs a "this happened" signal, and every item needs a "give it" lever. Find them by **comparing
before and after**, never by guessing:

| You want to know | Do this |
|---|---|
| Which file the game writes when it saves | `scan.py snapshot <save folder> -o s.json`, save in game, `scan.py changed s.json` |
| What changed in a save after one action | Copy the save, do the action, save, `scan.py diff old.sav new.sav` |
| Which named flags a save holds | `scan.py strings game.sav --grep "boss\|chest\|quest"` |
| Where a known number lives in a file | `scan.py find data/ --int32 1500 --float 1500` |
| Where the item table is (from a few prices you know) | `scan.py stride items.bin 100 250 75`, then `scan.py records ...` |
| Where a live value is in memory | `memscan.py new <pid> int32 <value>`, change it in game, `memscan.py next <new value>`, repeat |
| Whether writing it works | `memscan.py write <addr> int32 <value>` and watch the game |

Write down how each check is detected in `Locations.py` (`detected_by`). That list becomes the client's code.
**Check your findings against several real saves.** In Stick of Truth, one guessed flag turned out to be 0 in
every save.

## 4. Fill in the world

| File | What to do |
|---|---|
| `Items.py` | Real items with stable ids. Mark what logic needs as progression. |
| `Locations.py` | Real checks with stable ids and their region. |
| `Options.py` | Goal choices, toggles. Use NamedRange with units for big numbers (the slider moves in steps of 1). |
| `__init__.py` | Regions in play order, the rules between them, the goal event, slot data. |
| `archipelago.json` | Bump `world_version` when you release changes. |

The golden rule: **items in the pool = locations** (not counting the goal event). The template pads with filler
and raises an error if there are too many items.

## 5. Write the client

`Client.py` already connects to the server, keeps the received-items list in sync, sends checks, reports the goal
and remembers one-shot items per seed. Replace the parts marked TODO:

- `find_save_folder` / `read_game_state`: read your game's real signal.
- `LOCATION_SIGNALS`: map each location id to the signal you found.
- `give_item`: make the item happen in the game.
- `goal_reached`: detect your goal.

It appears in the Archipelago Launcher as "Game Name Client".

## 6. Lessons that saved the most time

- **Things the game's scripts give, take or equip by themselves must stay vanilla.** Changing them causes crashes
  and softlocks.
- **Snapshot what the player already has when the client starts** ("arming"), or loading a save floods the
  server with checks.
- **Confirm memory changes over a few reads** before trusting them.
- **Keep a clean backup of any file you patch** and rebuild from it every time. Read back what you wrote.
- **Show checks vaguely** ("Something for you") if you want traps to stay a surprise.
- **Never hardcode your own paths or slot names.** Find Steam libraries from `libraryfolders.vdf` (the template
  does this) and keep personal settings in git-ignored files.
