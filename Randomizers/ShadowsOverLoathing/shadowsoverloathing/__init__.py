"""Shadows Over Loathing world.

Checks are real: places discovered on the map, important items found, and days reached. Items are real game items
(gear and consumables) and meat. Nothing gates travel, so a run can't softlock; travel gating by map places can be
added later on top of this.
"""

from typing import Any, Dict, List

from BaseClasses import ItemClassification, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .Items import CONSUMABLES, GEAR, GIFTS, ITEM_TABLE, ShadowsOverLoathingItem
from .Locations import DAY_BASE, IMPORTANT, ITEM_BASE, LOCATION_TABLE, PLACE_BASE, PLACES, ShadowsOverLoathingLocation
from .Options import ShadowsOverLoathingOptions

MEAT = ["Meat Pouch (+250 Meat)", "Big Meat Stash (+1,000 Meat)"]


class ShadowsOverLoathingWeb(WebWorld):
    theme = "stone"
    tutorials = [
        Tutorial("Setup Guide", "Setup Shadows Over Loathing.", "English", "setup_en.md", "setup/en", ["ioicaleb"])
    ]


class ShadowsOverLoathingWorld(World):
    """Shadows Over Loathing: a stick-figure noir adventure.

    Places, finds and days send real items across the multiworld.
    """

    game = "Shadows Over Loathing"
    web = ShadowsOverLoathingWeb()
    options_dataclass = ShadowsOverLoathingOptions
    options: ShadowsOverLoathingOptions
    item_name_to_id: Dict[str, int] = ITEM_TABLE
    location_name_to_id: Dict[str, int] = LOCATION_TABLE

    def create_item(self, name: str) -> ShadowsOverLoathingItem:
        cls = ItemClassification.useful if name in GEAR else ItemClassification.filler
        return ShadowsOverLoathingItem(name, cls, ITEM_TABLE[name], self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        world = Region("Shadow Country", self.player, self.multiworld)
        self.multiworld.regions += [menu, world]
        menu.connect(world)
        names = [f"Discover {p['name']}" for p in PLACES] + [f"Reach Day {d}" for d in range(1, 7)]
        if self.options.important_item_checks:
            names += [f"Find {it['name']}" for it in IMPORTANT]
        for name in names:
            world.locations.append(ShadowsOverLoathingLocation(self.player, name, LOCATION_TABLE[name], world))
        goal = ShadowsOverLoathingLocation(self.player, "Finish the Goal", None, world)
        goal.place_locked_item(ShadowsOverLoathingItem("Victory", ItemClassification.progression, None, self.player))
        world.locations.append(goal)

    def create_items(self) -> None:
        total = len(self.multiworld.get_unfilled_locations(self.player))
        gear = list(GEAR)
        self.random.shuffle(gear)
        pool: List[ShadowsOverLoathingItem] = [self.create_item(n) for n in gear[: total // 3]]  # a third is gear
        while len(pool) < total:
            pool.append(self.create_item(self.get_filler_item_name()))
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        return self.random.choice(MEAT) if self.random.random() < 0.25 else self.random.choice(CONSUMABLES)

    def set_rules(self) -> None:
        # nothing gates progress, so the goal is always reachable in logic; the plugin reports it in game
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

    def fill_slot_data(self) -> Dict[str, Any]:
        return {
            "victory_goal": self.options.victory_goal.value,
            # the plugin maps ids back to the game's own ids: index = location/item id - base
            "places": [p["id"] for p in PLACES],
            "important": [it["id"] for it in IMPORTANT],
            "gifts": [g["id"] for g in GIFTS],
        }
