"""Checks: discovering each place on the map, finding each important item, and each day (chapter) reached.
All read from the save by the plugin (player "map_<id>" flags, the inventory, the "day" flag)."""

from typing import Dict

from BaseClasses import Location

from .Items import DATA


class ShadowsOverLoathingLocation(Location):
    game: str = "Shadows Over Loathing"


PLACE_BASE, ITEM_BASE, DAY_BASE = 10000, 10200, 10900
PLACES = DATA["places"]
IMPORTANT = DATA["important"]

LOCATION_TABLE: Dict[str, int] = {}
for _i, _p in enumerate(PLACES):
    LOCATION_TABLE[f"Discover {_p['name']}"] = PLACE_BASE + _i
for _i, _it in enumerate(IMPORTANT):
    LOCATION_TABLE[f"Find {_it['name']}"] = ITEM_BASE + _i
for _d in range(1, 7):
    LOCATION_TABLE[f"Reach Day {_d}"] = DAY_BASE + _d
