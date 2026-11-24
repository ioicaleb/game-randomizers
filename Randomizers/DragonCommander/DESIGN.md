# Divinity: Dragon Commander randomizer

Status: research. Nothing is built. Findings come from the installed files only; the game has not been run.

Target: Steam version, `Shipping/DCApp.exe`, 32-bit Windows, under Proton on Linux.

## What the install offers

- Game data is **loose files** under `Data/Mods/Main` and `Data/Public/Main`, not archives. There are about 1,000
  `.lsx` (XML) files and 1,600 `.lsb` (binary resource) files.
- `Gameplay/Configs` holds the balance data as XML: `Cards.lsx` (369 nodes), `units-<difficulty>.lsx` (one node per
  unit: Barracks, Airfield, Bomber, Cruiser, Battleship, the dragon forms), `riskunits.lsx`, `RiskGlobalParams.lsx`, and
  `globals-<difficulty>.lsx` with research times such as `CharmResearchTurns` and `DragonFearResearchTurns`.
- The campaign map has four chapters in `Levels/Risk/Chapter1` to `Chapter4`, each with a hex grid and country list
  (`Countries/RiskCountries.lsb`). `Campaign.lsx` names the hub level (`Raven`) and the first map.
- The story is compiled Osiris, `Gameplay/Story/story.div.osi`, header "Osiris save file ... Version 1.5".
- `osiris.dll` is a separate DLL next to the game.

## Why it could pass the design test

Research, dragon skills, unit types and cards change how battles and the map play. Within a chapter the map is open,
so a missing unit or skill leaves other countries, council decisions and research to pursue.

Weaknesses: the four chapters run in order, and the RTS battles are long, so checks should come from the strategy
map (countries taken, research finished, cards played, council decisions) more than from battle outcomes.

## How a client could talk to the game

This is the hard part, and why the game is last on the list.

1. **Data files only.** Shuffling what research unlocks can be done by editing the XML configs before a run, but that
   gives no checks or items during play.
2. **Story script changes.** Osiris could set flags when checks happen and react to items, but it can't talk to a
   network. The client would still need to read or write game memory, and recompiling this Osiris version needs a
   story compiler that may not support version 1.5.
3. **Memory client.** As with Little Inferno, a client reads and writes the running game's memory under Proton. This
   needs the heavy memory mapping noted when the game was chosen.
4. **Proxy DLL.** A small replacement for a DLL the game loads could hook Osiris calls directly. This is the most
   capable option and the most work.

## Next steps

1. Decode `RiskCountries.lsb` and the research tree to list possible checks and items.
2. Find out whether an Osiris 1.5 story can be decompiled and recompiled.
3. Run the game once in an isolated prefix and look for live structures holding research and map ownership.
