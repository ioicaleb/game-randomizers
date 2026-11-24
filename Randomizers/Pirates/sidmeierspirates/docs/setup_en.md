# Sid Meier's Pirates! Setup Guide

## Required software

- [Archipelago](https://github.com/ArchipelagoMW/Archipelago/releases) 0.6.3 or newer
- Sid Meier's Pirates! on Steam (Windows, or Linux with Proton)
- This world's `.apworld`, placed in Archipelago's `custom_worlds` folder

## Setup

1. Install this world and open **Sid Meier's Pirates! Client** from the Archipelago Launcher.
2. Connect to the server, then start the game and begin a **new career** for this multiworld.

## Linux

The client reads the game's memory. Most Linux systems only let a program read another program's memory when it
started that program, so the client may report that it has no permission. To allow it until the next reboot, run:

```
sudo sysctl kernel.yama.ptrace_scope=0
```

## Connecting

Use the address and port your host gave you. If the connection drops, the client keeps retrying and catches up on
anything you did while offline.
