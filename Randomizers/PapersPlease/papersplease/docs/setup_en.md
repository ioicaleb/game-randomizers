# Papers, Please Setup Guide

## Required software

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- Papers, Please
- This world's `.apworld`, placed in Archipelago's `custom_worlds` folder

## Setup

1. Install BepInEx 6 (IL2CPP build) into the game folder.
2. On Linux, set the Steam launch option to `./run_bepinex.sh %command%`.
3. Copy `PapersPleaseArchipelago.dll` into `BepInEx/plugins`.
4. Open **Papers, Please Client** from the Archipelago Launcher, connect, then start the game.

## Connecting

Use the address and port your host gave you. If the connection drops, the client keeps retrying and catches up on
anything you did while offline.
