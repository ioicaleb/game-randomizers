"""Checks: every tech (by its in-game id, from techs.json) and every dungeon floor.

techs.json was extracted from the game's game_data asset: id, branch, price (r/g/b points), parents, hidden, dlc.
Location id = 10000 + the tech's position in that file, so the plugin can map ids without a second table.
"""

import json
import pkgutil
from typing import Dict, List

from BaseClasses import Location


class GraveyardKeeperLocation(Location):
    game: str = "Graveyard Keeper"


TECHS: List[dict] = json.loads(pkgutil.get_data(__name__, "techs.json").decode("utf-8"))
TECH_BY_ID = {t["id"]: t for t in TECHS}

TECH_BASE, DUNGEON_BASE = 10000, 11000
DUNGEON_FLOORS = 15


def tech_location(tech_id: str) -> str:
    return f"Tech: {tech_id}"


LOCATION_TABLE: Dict[str, int] = {tech_location(t["id"]): TECH_BASE + i for i, t in enumerate(TECHS)}
LOCATION_TABLE.update({f"Dungeon Floor {n} Cleared": DUNGEON_BASE + n for n in range(1, DUNGEON_FLOORS + 1)})
