"""Items: real Shadows Over Loathing gear and consumables (from sol_data.json, extracted from the game's data),
plus meat. The plugin gives them with the game's own MPlayer.AddItem."""

import re
import json
import pkgutil
from typing import Dict

from BaseClasses import Item

DATA = json.loads(pkgutil.get_data(__name__, "sol_data.json").decode("utf-8"))

_SMALL = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "of", "on", "or", "the", "to", "with"}


def clean_name(name: str) -> str:
    """Clean up names that are game templates.

    Examples: "[name] the mosquito", "[name] the [bird] (familiar_shadowbird)", "<i>Flora</i>".
    """
    name = re.sub(r"</?i>", "", name)
    if name.startswith("[name] the "):
        kind = (
            "shadow bird"
            if "familiar_shadowbird" in name
            else "bird"
            if "[bird]" in name
            else name[len("[name] the ") :]
        )
        return f"your {kind} familiar"
    return name


def title_case(name: str) -> str:
    """The game writes item names in lowercase ("emerald necklace of the Frog God"); show them in title case.
    Small words stay lowercase (except first), and words the game already capitalizes are kept."""
    words = name.split(" ")
    out = []
    for i, w in enumerate(words):
        if w[:1].isupper() or (i > 0 and w in _SMALL):
            out.append(w)
        else:
            out.append(w[:1].upper() + w[1:])
    return " ".join(out)


# display names only: the plugin works from the game's own ids, so this changes nothing in game
for _group in ("important", "gifts"):
    for _entry in DATA[_group]:
        _entry["name"] = title_case(clean_name(_entry["name"]))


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
