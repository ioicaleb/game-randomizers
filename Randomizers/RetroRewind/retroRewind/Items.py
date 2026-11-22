from BaseClasses import Item, ItemClassification as IC

from .Data import (CASH, COUNTERTOPS, GAME, GAME_GENRES, ITEMS, MOVIE_GENRES, PRODUCT_GROUPS, UPGRADES, XP_ITEM)


class RetroRewindItem(Item):
    game: str = GAME


def classification(name: str) -> IC:
    if name in MOVIE_GENRES or name in GAME_GENRES:
        return IC.progression
    # every product unlocks its own "Buy" check, so all of them count for logic; the ones the store doesn't
    # need to grow skip progression balancing
    if name in PRODUCT_GROUPS:
        return IC.progression if PRODUCT_GROUPS[name].progression else IC.progression_skip_balancing
    if name in COUNTERTOPS:
        return IC.progression if COUNTERTOPS[name][2] else IC.progression_skip_balancing
    if name in UPGRADES:
        return IC.useful
    return IC.filler


ITEM_TABLE = ITEMS
FILLER_NAMES = [*CASH, XP_ITEM]
