# Game Dev Tycoon for Archipelago

An [Archipelago](https://archipelago.gg) multiworld randomizer for Game Dev Tycoon. Genres, topics, consoles, engine
research, business features, office moves and staff licences arrive from the multiworld, so every studio grows
differently. Making games, researching, hiring and hitting cash and fan milestones send checks to other players.

## What you need

- Game Dev Tycoon on Steam (Windows or Linux)
- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- From this release: `gamedevtycoon.apworld` and the `GDT_Archipelago` mod folder

## Install

1. Double-click `gamedevtycoon.apworld`, or copy it into Archipelago's `custom_worlds` folder.
2. Copy the `GDT_Archipelago` folder into the game's `mods` folder. In Steam, right-click the game, choose Manage, then
   Browse local files to find it.
3. Start the game, open Mods, enable "Archipelago Multiworld" and restart the game.

## Play

1. Create your YAML from Archipelago's Options Creator, or from the template the Launcher generates, and give it to
   your host.
2. Start a new game in Game Dev Tycoon.
3. In the Archipelago box, enter the server address (it starts filled in with `archipelago.gg:`), your slot name and
   any password, then connect. F1 shows or hides the box.

The game remembers the address and slot name. A save is tied to the multiworld it was started in, and the box warns
you if you load a save from a different one.

## How it plays

- **Items unlock, research checks.** A Topic, Genre or engine feature item lets you use it. Researching it yourself
  sends a check. The game tells you when you've researched something you can't use yet.
- **Consoles.** A Platform item includes its dev licence, and an early one hands you a dev kit before launch. Retire
  Platform items are traps. If a console you own retires before you've released a game on it, your studio saves
  enough of the dev kit for one game.
- **Staff.** Finishing Staff Management lets you hire, but each hire also needs a Progressive Staff License.
- **Goal.** Keep the studio alive until the retirement year (35 by default). The success level can also require a cash
  and fan target.

Other Game Dev Tycoon mods can join the multiworld: press "Export modded content" in the Archipelago box and paste the
result into your YAML's `modded_content` option.

## Known limits

- Going bankrupt ends the game as usual, so keep a save.
- Story events are checks when they happen, and some only happen in larger offices.

## License

MIT. See [LICENSE](../../LICENSE). Game Dev Tycoon belongs to Greenheart Games; this project includes none of its
files.
