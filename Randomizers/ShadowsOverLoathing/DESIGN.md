# Shadows Over Loathing: quest-item rebuild

Status: **tabled on 2026-11-23.** The rebuild is not started, and the current world still gates nothing.

Why it is tabled: West of Loathing works because a few key items can open the final region, so a lucky run could finish
in three checks and the ending always feels close. Shadows Over Loathing's story is linear by day, so bus routes alone
may not create that feeling. Before resuming, find out whether a small set of items could reach the ending early.

## Goal

Items should change how a run plays. Bus routes open regions out of order, and field tools open shortcuts and side
content. The normal ending stays the default goal.

## What the game data shows

All of this comes from the `data` text asset in the `core` asset bundle, which holds the game's scripts and items.

- The game has six main regions: Ocean City, Crystaldream Lake, S.I.T., The Big Moist, Gray County and Government
  Valley. Pyramid Country is a separate DLC route.
- `world_busstop` is the only bus menu. It offers S.I.T. at `day>=3`, The Big Moist at `day>=4`, Gray County at
  `day>=5` and Government Valley at `day>=6`.
- The story is linear. `mainquest` runs from 0 to 660, and `hub_yourbed` advances the day at fixed `mainquest` values.
- Each region's main story checks `mainquest`, so reaching a region early should open its side content, not its story.
- Scripts are plain text loaded by `ModelManager`, so the plugin could replace the `day>=N` bus conditions with
  Archipelago flags without changing game files.

## Proposed items

| Group | Items | Effect |
|---|---|---|
| Bus routes | Crystaldream Lake, S.I.T., The Big Moist, Gray County, Government Valley | Adds the bus route |
| Field tools | Crowbar, Shovel, Letter Opener, Haunted Duck Call | Opens the scripts that test for them |
| Other | Gear, consumables, Meat | Useful items and filler |

Script tests per tool: Crowbar 8, Shovel 7, Letter Opener 6 (some are in comments), Haunted Duck Call 6. Each tool's
required uses must be read before it becomes a logic rule.

## Risks to handle

- `aaa_chapterbreak` picks the arrival scene with `day==N`. A first early arrival would fall through it, so early trips
  must skip the chapter break and go straight to the region. The story arrival must still play on the proper day.
- S.I.T. only sets its map once `sit_major` is set, so an early visit may have no map.
- Government Valley's arrival script adds all of its map places at once, including the Black House. Those places may
  need their own story check before they count as reachable.
- Only The Big Moist's places have a region value in the data. The other 70 places must be assigned from the scripts
  that unlock them.
- A player must never need a route to leave a region. Ocean City stays available from every bus stop.

## Next steps

1. Assign all 87 places and the important items to regions.
2. Read each tool's uses and keep only those that block real content.
3. Patch the bus menu and arrival scenes in the plugin, then test early trips on an isolated copy.
4. Write the world logic and tests.
