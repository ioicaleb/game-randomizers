"""Every place in the game that can hold an item ("check").

A location only works if the client can SEE it happen: a flag in the save, a value in memory, a hook in a mod.
Before adding one here, find the signal (Template/tools/scan.py diff, memscan.py) and write down how it's detected.
"""
from typing import Dict, NamedTuple

from BaseClasses import Location

LOCATION_BASE = 10000      # TODO pick a base (different range than items)


class __CLASS__Location(Location):
    game = "__GAME__"


class LocationData(NamedTuple):
    id: int
    region: str            # must match a region name in __init__.py
    detected_by: str = ""  # note for yourself: what the client watches to know this happened


LOCATION_TABLE: Dict[str, LocationData] = {
    # TODO replace these examples with the game's real checks
    "Start Zone: First Chest":   LocationData(LOCATION_BASE + 0, "Start Zone", "save flag chest_01_opened"),
    "Start Zone: Tutorial Done": LocationData(LOCATION_BASE + 1, "Start Zone", "save flag tutorial_done"),
    "Start Zone: Shop Purchase": LocationData(LOCATION_BASE + 2, "Start Zone", "save: shop item 3 owned"),
    "Second Zone: Boss":         LocationData(LOCATION_BASE + 10, "Second Zone", "save flag boss_1_defeated"),
    "Second Zone: Hidden Room":  LocationData(LOCATION_BASE + 11, "Second Zone", "save flag secret_room"),
    "Second Zone: Upgrade Shop": LocationData(LOCATION_BASE + 12, "Second Zone", "save: upgrade bought"),
    "Final Zone: Chest":         LocationData(LOCATION_BASE + 20, "Final Zone", "save flag chest_20_opened"),
    "Final Zone: Last Secret":   LocationData(LOCATION_BASE + 21, "Final Zone", "save flag secret_final"),
}

location_name_to_id: Dict[str, int] = {name: data.id for name, data in LOCATION_TABLE.items()}
