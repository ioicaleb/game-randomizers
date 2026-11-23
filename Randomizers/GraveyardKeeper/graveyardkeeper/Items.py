from typing import Dict

from BaseClasses import Item


class GraveyardKeeperItem(Item):
    game: str = "Graveyard Keeper"


# Tech tree branches (the tabs of the tech tree), by the game's branch number.
BRANCHES = {
    1: "Morgue & Alchemy",
    2: "Faith & Graves",
    3: "Science & Writing",
    4: "Farming & Gathering",
    5: "Smithing",
    6: "Construction",
    7: "Cooking",
    8: "Souls",
}
# Open from the start: the early game (tools, workbench, building) needs them.
START_BRANCHES = [5, 6]

ITEM_TABLE: Dict[str, int] = {f"Tech Branch: {name}": 20000 + num for num, name in BRANCHES.items()}
ITEM_TABLE.update(
    {
        "Red Tech Points (+10)": 20021,
        "Green Tech Points (+10)": 20022,
        "Blue Tech Points (+10)": 20023,
        "Silver Coins (+15 Silver)": 20030,
        "Copper Pouch (+50 Copper)": 20031,
        "Gold Coin (+1 Gold)": 20032,
    }
)

POINT_ITEMS = ["Red Tech Points (+10)", "Green Tech Points (+10)", "Blue Tech Points (+10)"]
FILLER_ITEMS = ["Silver Coins (+15 Silver)", "Copper Pouch (+50 Copper)", "Gold Coin (+1 Gold)"]
