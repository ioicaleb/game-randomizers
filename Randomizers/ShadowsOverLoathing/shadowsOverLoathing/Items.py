"""Items: real Shadows Over Loathing gear and consumables (from sol_data.json, extracted from the game's data),
plus meat. The plugin gives them with the game's own MPlayer.AddItem."""
import json
import pkgutil
from typing import Dict

from BaseClasses import Item

DATA = json.loads(pkgutil.get_data(__name__, "sol_data.json").decode("utf-8"))


class ShadowsOverLoathingItem(Item):
    game: str = "Shadows Over Loathing"


GIFT_BASE = 20100
ITEM_TABLE: Dict[str, int] = {
    "Meat Pouch (+250 Meat)": 20030,
    "Big Meat Stash (+1,000 Meat)": 20031,
}
GIFTS = DATA["gifts"]
for _i, _g in enumerate(GIFTS):
    ITEM_TABLE[_g["name"]] = GIFT_BASE + _i
GEAR = [g["name"] for g in GIFTS if g["cat"] == "gear"]
CONSUMABLES = [g["name"] for g in GIFTS if g["cat"] == "consumable"]
