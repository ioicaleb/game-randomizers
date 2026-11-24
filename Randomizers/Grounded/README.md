# Grounded for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Grounded. Your tool, gear and armor recipes arrive
from the multiworld, so you may face the backyard without the axe or flippers you'd normally have. Discovering places,
collecting tech chips and earning achievements send checks to other players.

## What you need

- Grounded on Steam (Windows, or Linux with Proton)
- [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS/releases) 4.x (3.0.1 crashes the game)
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `grounded.apworld` and the `GroundedArchipelago` mod folder

## Install

1. Double-click `grounded.apworld`, or copy it into Archipelago's `custom_worlds` folder.
2. Install UE4SS into `Maine/Binaries/Win64` in the game folder (in Steam: right-click the game, Manage, Browse local
   files). In `UE4SS-settings.ini`, set `HookInitGameState = 0`, or the game renders black.
3. Copy the `GroundedArchipelago` folder into `Maine/Binaries/Win64/ue4ss/Mods`.

On Linux with Proton, also set the game's launch options in Steam to `WINEDLLOVERRIDES="dwmapi=n,b" %command%` so
UE4SS loads.

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Open **Grounded Client** from the Archipelago Launcher and connect.
3. Start Grounded and load or create a world.

## How it plays

- **Items:** tier 2 and 3 axes and hammers, flippers, diving gear, the gas mask, ziplines, ladders, the smithing
  station, armor sets, weapon groups, Milk Molars and science. A locked recipe stays out of the Craft menu until its
  item arrives. Tier 1 tools are never locked, so a new game can always start.
- **Checks:** discovering places on the map, collecting tech chips and earning achievements.
- **Goal:** finish the story (default), defeat a chosen boss or all six, deal with all three ant queens, finish a lab,
  or seal the haze canister.

## License

MIT. See [LICENSE](../../LICENSE). Grounded belongs to Obsidian Entertainment and Xbox Game Studios; this project
includes none of their files.
