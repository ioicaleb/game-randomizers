# Retro Rewind for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Retro Rewind. Movie and game genres, stock,
equipment and movie-pun upgrades arrive from the multiworld. Store levels, quests, expansions and purchases send checks
to other players.

## What you need

- Retro Rewind on Steam (Windows, or Linux with Proton)
- [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS/releases) 4.x
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `retrorewind.apworld` and the `RetroRewindArchipelago` mod folder

## Install

1. Double-click `retrorewind.apworld`, or copy it into Archipelago's `custom_worlds` folder.
2. Install UE4SS into `RetroRewind/Binaries/Win64` in the game folder (in Steam: right-click the game, Manage, Browse
   local files).
3. Copy the `RetroRewindArchipelago` folder into `RetroRewind/Binaries/Win64/ue4ss/Mods`.

On Linux with Proton, also set the game's launch options in Steam to `WINEDLLOVERRIDES="dwmapi=n,b" %command%` so
UE4SS loads.

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Open **Retro Rewind Client** from the Archipelago Launcher and connect.
3. Start the game and load your store.

## How it plays

- **Items:** movie and game genres, shelves, equipment, decor, upgrades, cash and XP.
- **Checks:** store levels, quests, store expansions and purchases.
- **Goal:** reach the target store level.

## License

MIT. See [LICENSE](../../LICENSE). Retro Rewind belongs to its developers; this project includes none of their files.
