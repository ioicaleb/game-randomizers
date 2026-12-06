# Papers, Please for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Papers, Please. Your inspection tools arrive out of
order from the multiworld, so you might be searching travelers early but checking fingerprints late. Reporting for
duty each day, collecting tokens and buying booth upgrades send checks to other players.

## What you need

- Papers, Please on Steam (Linux; the native build)
- [BepInEx 6](https://builds.bepinex.dev/projects/bepinex_be) bleeding edge, the IL2CPP build for your system
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `papersplease.apworld` and `PapersPleaseArchipelago.dll`

## Install

1. Double-click `papersplease.apworld`, or copy it into Archipelago's `custom_worlds` folder.
2. Install BepInEx 6 into the game folder (in Steam: right-click the game, Manage, Browse local files). Set the game's
   launch options in Steam to `./run_bepinex.sh %command%`, start it once so BepInEx sets itself up, then close it.
3. Copy `PapersPleaseArchipelago.dll` into `BepInEx/plugins`.

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Open **Papers, Please Client** from the Archipelago Launcher and connect.
3. Start the game.

## How it plays

- **Items:** inspection tools, booth upgrades, ministry vouchers and bonus credits.
- **Checks:** reporting for each day, collecting the seven tokens and buying booth upgrades.
- **Goal:** reach the chosen ending, or collect all seven tokens.

## License

MIT. See [LICENSE](../../LICENSE). Papers, Please belongs to 3909 LLC; this project includes none of its files.
