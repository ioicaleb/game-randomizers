"""Every item the multiworld can give Sid Meier's Pirates!.

Ids are a base plus the item's position in the game's own tables, so the client can turn an id straight back into a
memory write:

    20000 + n   progressive special item n, in the order of [PROP1] in text.ini (byte 0x869B20 + n: 0, 1 or 2)
    20100 + n   specialist n, in the order of [SPEC] (bit n of 0x869B34)
    20200 + n   ship upgrade n, in the order of [UPGRADE] (bit n of the flagship's upgrade field)
    20900       filler gold
"""
from typing import NamedTuple

from BaseClasses import Item, ItemClassification

GAME = "Sid Meier's Pirates!"

SPECIAL_BASE = 20000
SPECIALIST_BASE = 20100
UPGRADE_BASE = 20200
GOLD_ID = 20900
GOLD_AMOUNT = 1000


class PiratesItem(Item):
    game = GAME


class ItemData(NamedTuple):
    id: int
    classification: ItemClassification
    count: int = 1


# (item name, basic name in game, improved name in game). Position = index in the game's table.
SPECIAL_ITEMS: list[tuple[str, str, str]] = [
    ("Progressive Swords", "Set of Balanced Swords", "Set of Perfectly Balanced Swords"),
    ("Progressive Pistol", "One-shot Pistol", "Brace of Pistols"),
    ("Progressive Armor", "Leather Vest", "Metal Cuirass"),
    ("Progressive Fencing Shirt", "Fencing Shirt (puffy)", "Silk Fencing Shirt"),
    ("Progressive Spyglass", "Quality Spyglass", "Fine Telescope"),
    ("Progressive Rutter", "Dutch Rutter", "Spanish Rutter"),
    ("Progressive Weather Glass", "Weather Glass", "Precision Barometer"),
    ("Progressive Instrument", "3-stringed Fiddle", "Concertina"),
    ("Progressive Disguise", "False Mustache", "Theatrical Disguise"),
    ("Progressive Medicine", "Medicinal Herbs", "Incan Mystic Salve"),
    ("Progressive Native Artifact", "Shrunken Head", "Carved Shaman Stick"),
    ("Progressive Religious Item", "Golden Cross", "Sacred Relic"),
    ("Progressive Jewelry", "Ruby Ring", "Diamond Necklace"),
    ("Progressive Dancing Shoes", "Calfskin Boots", "Dancing Slippers"),
    ("Progressive Hat", "French Chapeau", "Ostrich Feather Hat"),
    ("Progressive Lockpicks", "Lockpicking Kit", "Skeleton Key"),
    ("Progressive Signaling Device", "Signaling Mirror", "Signal Flare"),
]

SPECIALISTS: list[str] = ["Carpenter", "Sailmaker", "Cooper", "Gunner", "Surgeon", "Navigator", "Quartermaster", "Cook"]

UPGRADES: list[str] = [
    "Copper Plating", "Cotton Sails", "Triple Hammocks", "Iron Scantlings",
    "Chain Shot", "Grape Shot", "Fine-Grain Powder", "Bronze Cannon",
]

# What logic counts. Anything a rule uses must be progression.
DUELING = ["Progressive Swords", "Progressive Pistol", "Progressive Armor", "Progressive Fencing Shirt"]
GUNNERY = ["Gunner", "Fine-Grain Powder", "Bronze Cannon", "Chain Shot", "Grape Shot", "Carpenter", "Iron Scantlings"]
SAILING = ["Copper Plating", "Cotton Sails", "Navigator", "Sailmaker", "Progressive Spyglass", "Progressive Rutter",
           "Progressive Weather Glass"]
ROMANCE = ["Progressive Dancing Shoes"]
PROGRESSION = set(DUELING) | set(GUNNERY) | set(SAILING) | set(ROMANCE)

FILLER_NAME = "Chest of Gold"


def _classify(name: str) -> ItemClassification:
    return ItemClassification.progression if name in PROGRESSION else ItemClassification.useful


ITEM_TABLE: dict[str, ItemData] = {}
for _i, (_name, _, _) in enumerate(SPECIAL_ITEMS):
    ITEM_TABLE[_name] = ItemData(SPECIAL_BASE + _i, _classify(_name), 2)
for _i, _name in enumerate(SPECIALISTS):
    ITEM_TABLE[_name] = ItemData(SPECIALIST_BASE + _i, _classify(_name))
for _i, _name in enumerate(UPGRADES):
    ITEM_TABLE[_name] = ItemData(UPGRADE_BASE + _i, _classify(_name))
ITEM_TABLE[FILLER_NAME] = ItemData(GOLD_ID, ItemClassification.filler, 0)

item_name_to_id: dict[str, int] = {name: data.id for name, data in ITEM_TABLE.items()}

item_name_groups: dict[str, set[str]] = {
    "Special Items": {name for name, _, _ in SPECIAL_ITEMS},
    "Specialists": set(SPECIALISTS),
    "Ship Upgrades": set(UPGRADES),
}
