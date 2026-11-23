# Grounded Setup Guide

## Required software

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- Grounded
- This world's `.apworld`, placed in Archipelago's `custom_worlds` folder

## Setup

1. Install [UE4SS](https://github.com/UE4SS-RE/RE-UE4SS/releases) 4.x into `Maine/Binaries/Win64`. Version 3.0.1 crashes
   the game.
2. In `UE4SS-settings.ini`, set `HookInitGameState = 0`. With that hook on, the game renders black.
3. Copy the `GroundedArchipelago` mod into UE4SS's `Mods` folder and make sure it contains an empty `enabled.txt`.
4. On Linux, set the Steam launch option to `WINEDLLOVERRIDES="dwmapi=n,b" %command%`.
5. Open **Grounded Client** from the Archipelago Launcher and connect.
6. Start Grounded and load or create a world.

## Connecting

Use the address and port your host gave you. If the connection drops, the client keeps retrying and catches up on
anything you did while offline.
