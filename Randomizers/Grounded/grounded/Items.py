from BaseClasses import Item

from .Data import ITEMS

ITEM_TABLE: dict[str, int] = ITEMS


class GroundedItem(Item):
    game: str = "Grounded"
