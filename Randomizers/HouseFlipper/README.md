# House Flipper for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for House Flipper. Your tools, property deeds and skill
perks arrive from the multiworld, so each run starts with a different kit. Finishing contracts and skill milestones
send checks to other players.

## What you need

- House Flipper on Steam (Windows, or Linux with Proton)
- [BepInEx 5](https://github.com/BepInEx/BepInEx/releases), the `win_x64` build
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `houseflipper.apworld` and `HouseFlipperArchipelago.dll`

## Install

1. Double-click `houseflipper.apworld`, or copy it into Archipelago's `custom_worlds` folder.
2. Install BepInEx 5 into the game folder (in Steam: right-click the game, Manage, Browse local files). Start the game
   once so BepInEx creates its folders, then close it.
3. Copy `HouseFlipperArchipelago.dll` into `BepInEx/plugins`.

On Linux with Proton, also set the game's launch options in Steam to `WINEDLLOVERRIDES="winhttp=n,b" %command%` so
BepInEx loads.

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Start the game. In the Archipelago box, enter the server address (it starts filled in with `archipelago.gg:`), your
   slot name and any password, then connect. F1 shows or hides the box.
3. Start or load a game. Items apply once you are in a game, never on the profile shown at the main menu.

The game remembers the address and slot name, never the password.

## How it plays

- **Items:** tools, property deeds, skill perks and cash.
- **Checks:** finishing contracts, finishing them at 100%, and skill milestones.
- **Goal:** reach the cash target in the bank (default), finish a number of story contracts, or own every house.

## License

MIT. See [LICENSE](../../LICENSE). House Flipper belongs to Empyrean and Frozen District; this project includes none of
their files.
