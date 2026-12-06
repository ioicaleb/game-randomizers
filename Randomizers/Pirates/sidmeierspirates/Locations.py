"""Every check in Sid Meier's Pirates!, and how the client sees it happen (all from memory, see ../DESIGN.md).

    10000 + nation * 10 + rank   promotion: rank word at 0x869A88 + nation * 2 reaches rank (2 = Captain ... 9 = Duke)
    10100 + n                    famous pirate n defeated: u32 at 0x862014 + n * 28 becomes 0
    10200 + n                    famous pirate n's treasure found: bit 0 of 0x862018 + n * 28
    10300 + k                    k + 1 relatives found: u16 at 0x869B1C
    10400 + k                    k + 1 lost cities found: u16 at 0x869B1E
    10500 + k                    romance reaches k + 1 hearts with any daughter: u16 at 0x85BF78 + city * 0x94
"""
from typing import NamedTuple

from BaseClasses import Location

from .Items import GAME

PROMOTION_BASE = 10000
PIRATE_BASE = 10100
TREASURE_BASE = 10200
RELATIVE_BASE = 10300
CITY_BASE = 10400
ROMANCE_BASE = 10500

NATIONS = ["Spanish", "English", "French", "Dutch"]
# rank value in memory -> title. 1 means no rank.
RANKS = {2: "Captain", 3: "Major", 4: "Colonel", 5: "Admiral", 6: "Baron", 7: "Count", 8: "Marquis", 9: "Duke"}
# famous pirate records, in memory order (the game's own top-ten order: Morgan is the strongest)
FAMOUS_PIRATES = ["Henry Morgan", "Blackbeard", "Captain Kidd", "Jean Lafitte", "Stede Bonnet", "L'Olonnais",
                  "Roc Brasiliano", "Bart Roberts", "Jack Rackham"]
RELATIVES = 4
LOST_CITIES = 4
ROMANCE_HEARTS = 3


class PiratesLocation(Location):
    game = GAME


class LocationData(NamedTuple):
    id: int
    group: str


LOCATION_TABLE: dict[str, LocationData] = {}
for _n, _nation in enumerate(NATIONS):
    for _rank, _title in RANKS.items():
        LOCATION_TABLE[f"{_nation} {_title}"] = LocationData(PROMOTION_BASE + _n * 10 + _rank, "Promotions")
for _n, _pirate in enumerate(FAMOUS_PIRATES):
    LOCATION_TABLE[f"Defeat {_pirate}"] = LocationData(PIRATE_BASE + _n, "Famous Pirates")
for _n, _pirate in enumerate(FAMOUS_PIRATES):
    LOCATION_TABLE[f"{_pirate}'s Treasure"] = LocationData(TREASURE_BASE + _n, "Treasures")
for _k in range(RELATIVES):
    LOCATION_TABLE[f"Relative Rescued {_k + 1}"] = LocationData(RELATIVE_BASE + _k, "Family")
for _k in range(LOST_CITIES):
    LOCATION_TABLE[f"Lost City Found {_k + 1}"] = LocationData(CITY_BASE + _k, "Lost Cities")
for _k in range(ROMANCE_HEARTS):
    LOCATION_TABLE[f"Romance: {_k + 1} Heart{'s' if _k else ''}"] = LocationData(ROMANCE_BASE + _k, "Romance")

location_name_to_id: dict[str, int] = {name: data.id for name, data in LOCATION_TABLE.items()}

location_name_groups: dict[str, set[str]] = {}
for _name, _data in LOCATION_TABLE.items():
    location_name_groups.setdefault(_data.group, set()).add(_name)
