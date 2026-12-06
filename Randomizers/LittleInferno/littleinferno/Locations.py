"""Checks are counts, so the names say how many: burning N different items from a catalog, and finding N combos.
Ids never change: burns are 10000 + (catalog - 1) * 20 + (count - 1); combos are 11000 + (count - 1)."""

from BaseClasses import Location

BURN_BASE, BURNS_PER_CATALOG, NUM_CATALOGS = 10000, 20, 7
COMBO_BASE, NUM_COMBOS = 11000, 68


class LittleInfernoLocation(Location):
    game: str = "Little Inferno"


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" if n == 1 else f"{n} {word}s"


LOCATION_TABLE = {}
for _cat in range(1, NUM_CATALOGS + 1):
    for _n in range(1, BURNS_PER_CATALOG + 1):
        LOCATION_TABLE[f"Catalog {_cat}: {_plural(_n, 'Item')} Burned"] = (
            BURN_BASE + (_cat - 1) * BURNS_PER_CATALOG + _n - 1
        )
for _n in range(1, NUM_COMBOS + 1):
    LOCATION_TABLE[f"{_plural(_n, 'Combo')} Found"] = COMBO_BASE + _n - 1


def catalog_of(loc_id: int) -> int:
    """1-7 for a burn check, 0 for a combo."""
    return (loc_id - BURN_BASE) // BURNS_PER_CATALOG + 1 if loc_id < COMBO_BASE else 0
