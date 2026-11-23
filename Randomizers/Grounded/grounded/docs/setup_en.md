# Grounded Setup Guide

## Required software

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- Grounded
- This world's `.apworld`, placed in Archipelago's `custom_worlds` folder

## Setup

1. Install UE4SS 4.x into `Maine/Binaries/Win64`.
2. Set `HookInitGameState = 0` in `UE4SS-settings.ini`. With that hook on, the game renders black.
3. The game-side mod is not finished yet.

## Connecting

Use the address and port your host gave you. If the connection drops, the client keeps retrying and catches up on
anything you did while offline.
