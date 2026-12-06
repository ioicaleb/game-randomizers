from BaseClasses import Item, ItemClassification as IC

from .Data import GAME, ITEMS, TOOLS, UPGRADES


class PapersPleaseItem(Item):
    game: str = GAME


def classification(name: str) -> IC:
    # no check needs a tool (every day can be worked without it, just harder), so tools and upgrades are useful
    if name in TOOLS or name in UPGRADES:
        return IC.useful
    return IC.filler


ITEM_TABLE = ITEMS
