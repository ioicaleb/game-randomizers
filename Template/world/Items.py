"""Every item the multiworld can give this game.

Ids must never change once people have generated seeds, and must not overlap with each other.
A common scheme is a base number plus the item's position in the GAME's own list (like Stick of Truth:
10000 + blueprint index), so the client can turn an id straight back into something in the game.
"""
from typing import Dict, NamedTuple

from BaseClasses import Item, ItemClassification

ITEM_BASE = 20000          # TODO pick a base; keep items and locations in different ranges for easy reading


class __CLASS__Item(Item):
    game = "__GAME__"


class ItemData(NamedTuple):
    id: int
    classification: ItemClassification
    count: int = 1          # how many copies go in the pool


# progression = logic needs it (keys, upgrades that open areas)
# useful      = nice to have, not required
# filler      = padding (money, small boosts); also what get_filler_item_name() hands out
# trap        = something bad (make sure the client actually does something when it arrives)
ITEM_TABLE: Dict[str, ItemData] = {
    # TODO replace these examples with the game's real unlocks
    "Area Key: Second Zone":  ItemData(ITEM_BASE + 0, ItemClassification.progression),
    "Area Key: Final Zone":   ItemData(ITEM_BASE + 1, ItemClassification.progression),
    "Progressive Tool":       ItemData(ITEM_BASE + 2, ItemClassification.progression, count=3),
    "Better Gear":            ItemData(ITEM_BASE + 10, ItemClassification.useful),
    "Coin Pouch":             ItemData(ITEM_BASE + 50, ItemClassification.filler),
    "Slow Down Trap":         ItemData(ITEM_BASE + 90, ItemClassification.trap),
}

FILLER_ITEMS = ["Coin Pouch"]

item_name_to_id: Dict[str, int] = {name: data.id for name, data in ITEM_TABLE.items()}
