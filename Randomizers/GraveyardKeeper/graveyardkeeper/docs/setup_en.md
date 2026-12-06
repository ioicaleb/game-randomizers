# Graveyard Keeper Setup Guide

## Required software

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- Graveyard Keeper
- This world's `.apworld`, placed in Archipelago's `custom_worlds` folder

## Setup

1. Install [BepInEx 5](https://github.com/BepInEx/BepInEx/releases) into the game folder (`win_x64` on Windows,
   `linux_x64` on Linux). On Linux, set the game's Steam launch options to `./run_bepinex.sh %command%`.
2. Copy `GraveyardKeeperArchipelago.dll` into `BepInEx/plugins`.
3. Start the game and enter the server address, slot name and password in the overlay (F1 shows or hides it), then
   start a new game.

## Connecting

Use the address and port your host gave you. If the connection drops, the client keeps retrying and catches up on
anything you did while offline.
