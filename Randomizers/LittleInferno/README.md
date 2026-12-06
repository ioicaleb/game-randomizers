# Little Inferno for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Little Inferno. Catalog unlocks, stamps and money
arrive from the multiworld. Burning items from each catalog and finding combos send checks to other players.

## What you need

- Little Inferno on Steam (Windows or Linux; the Windows build also works under Proton)
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `littleinferno.apworld`

## Install

Double-click `littleinferno.apworld`, or copy it into Archipelago's `custom_worlds` folder. Nothing goes into the game
folder: the client reads and writes the running game's memory.

On Linux, the client needs permission to read the game's memory. If it says it has none, run
`sudo sysctl kernel.yama.ptrace_scope=0` (this lasts until you restart).

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Open **Little Inferno Client** from the Archipelago Launcher and connect.
3. Start the game and load any fireplace save.

## How it plays

- **Items:** catalog unlocks, Express Delivery Stamps, order form stamps and Tomorrow Bucks. A catalog stays sealed
  until its unlock arrives; if you buy it anyway, the client locks it again and refunds the money.
- **Checks:** burning items from each catalog and finding combos.
- **Goal:** reach the end of the game (default), or finish the catalogs, the combos or every item.

## License

MIT. See [LICENSE](../../LICENSE). Little Inferno belongs to Tomorrow Corporation; this project includes none of their
files.
