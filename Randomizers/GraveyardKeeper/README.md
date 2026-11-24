# Graveyard Keeper for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Graveyard Keeper. The tech tree's branches arrive
from the multiworld, so each run opens up in a different order. Buying techs and clearing dungeon floors send checks
to other players.

## What you need

- Graveyard Keeper on Steam (Windows or Linux)
- [BepInEx 5](https://github.com/BepInEx/BepInEx/releases): the `win_x64` build on Windows, the `linux_x64` build on
  Linux
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `graveyardkeeper.apworld` and `GraveyardKeeperArchipelago.dll`

## Install

1. Double-click `graveyardkeeper.apworld`, or copy it into Archipelago's `custom_worlds` folder.
2. Install BepInEx 5 into the game folder (in Steam: right-click the game, Manage, Browse local files). Start the game
   once so BepInEx creates its folders, then close it.
3. Copy `GraveyardKeeperArchipelago.dll` into `BepInEx/plugins`.

On Linux, also set the game's launch options in Steam to `./run_bepinex.sh %command%` so BepInEx loads.

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Start the game. In the Archipelago box, enter the server address (it starts filled in with `archipelago.gg:`), your
   slot name and any password, then connect. F1 shows or hides the box.
3. Start a new game.

The game remembers the address and slot name, never the password.

## How it plays

- **Branches are items.** Each tab of the tech tree (Morgue & Alchemy, Faith & Graves, Science & Writing, Farming &
  Gathering, Cooking, Souls) stays locked until its "Tech Branch" item arrives. Smithing and Construction are open
  from the start so the early game can't stall.
- **Techs are checks.** Buying a tech sends its check. Red, green and blue tech points and money fill the rest of the
  pool.
- **Dungeon floors are checks.** Clearing each of the 15 floors sends one.
- **Goal.** Reach the story ending (default), own a set number of techs, or clear dungeon floor 15.

Techs from the Breaking Dead and Game of Crone DLCs can be added as checks with options.

## Known limits

- Techs the story gives you, and Cooking techs (revealed by discovering recipes), only hold filler, because their
  timing can't be planned.

## License

MIT. See [LICENSE](../../LICENSE). Graveyard Keeper belongs to Lazy Bear Games and tinyBuild; this project includes
none of their files.
