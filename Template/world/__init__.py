"""__GAME__ world for Archipelago (the generator side: runs once when a multiworld is generated).

Archipelago calls these in order: generate_early -> create_regions -> create_items -> set_rules -> ... -> fill_slot_data.
The golden rule: the number of items you add to the pool must equal the number of (non-event) locations.
"""
from typing import Any, Dict, List

from BaseClasses import ItemClassification, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .Items import FILLER_ITEMS, ITEM_TABLE, __CLASS__Item, item_name_to_id
from .Locations import LOCATION_TABLE, __CLASS__Location, location_name_to_id
from .Options import __CLASS__Options

REGIONS = ["Start Zone", "Second Zone", "Final Zone"]       # TODO the game's areas, in the order you reach them

# goal option value -> (event name, region it happens in, what the client watches for; sent in slot data)
GOALS = {
    0: ("Defeat the Final Boss", "Final Zone", {"flag": "final_boss_defeated"}),
    1: ("Clear the Second Zone", "Second Zone", {"flag": "boss_1_defeated"}),
}


class __CLASS__Web(WebWorld):
    theme = "grass"
    tutorials = [Tutorial("Setup Guide", "How to set up __GAME__ for Archipelago.", "English",
                          "setup_en.md", "setup/en", ["__AUTHOR__"])]


class __CLASS__World(World):
    """__GAME__ (one or two sentences shown in the Launcher and on the website)."""
    game = "__GAME__"
    web = __CLASS__Web()
    options_dataclass = __CLASS__Options
    options: __CLASS__Options
    item_name_to_id = item_name_to_id
    location_name_to_id = location_name_to_id

    def generate_early(self) -> None:
        # Fix up option combinations here (e.g. a goal that needs some other option turned on), or force items to
        # stay local (self.options.local_items.value |= {...}) when the client can't deliver them from outside.
        pass

    def create_item(self, name: str) -> __CLASS__Item:
        data = ITEM_TABLE[name]
        return __CLASS__Item(name, data.classification, data.id, self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        regions = {name: Region(name, self.player, self.multiworld) for name in REGIONS}
        self.multiworld.regions += [menu, *regions.values()]

        for name, data in LOCATION_TABLE.items():
            if not self.options.include_shops and "Shop" in name:
                continue
            region = regions[data.region]
            region.locations.append(__CLASS__Location(self.player, name, data.id, region))

        # The goal is an EVENT: a location with no id holding a fixed "Victory" item. It tells Archipelago where the
        # goal is, so the fill makes everything needed for it reachable (and nothing more is required).
        event_name, event_region, _ = GOALS[self.options.goal.value]
        event = __CLASS__Location(self.player, event_name, None, regions[event_region])
        event.place_locked_item(__CLASS__Item("Victory", ItemClassification.progression, None, self.player))
        regions[event_region].locations.append(event)

        # Connections and what they need. TODO match the game's real requirements.
        menu.connect(regions["Start Zone"])
        regions["Start Zone"].connect(regions["Second Zone"],
                                      rule=lambda state: state.has("Area Key: Second Zone", self.player))
        regions["Second Zone"].connect(regions["Final Zone"],
                                       rule=lambda state: state.has("Area Key: Final Zone", self.player)
                                       and state.has("Progressive Tool", self.player, 2))

    def create_items(self) -> None:
        pool: List[__CLASS__Item] = []
        for name, data in ITEM_TABLE.items():
            if data.classification == ItemClassification.filler or data.classification == ItemClassification.trap:
                continue
            pool += [self.create_item(name) for _ in range(data.count)]

        # pad with filler (and some traps) until every location has an item
        slots = len([loc for loc in self.multiworld.get_locations(self.player) if loc.address is not None])
        traps = [n for n, d in ITEM_TABLE.items() if d.classification == ItemClassification.trap]
        while len(pool) < slots:
            if traps and self.random.randint(1, 100) <= self.options.trap_percentage.value:
                pool.append(self.create_item(self.random.choice(traps)))
            else:
                pool.append(self.create_item(self.get_filler_item_name()))
        if len(pool) > slots:
            raise Exception(f"__GAME__: {len(pool)} items for {slots} locations; add locations or remove items")
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        return self.random.choice(FILLER_ITEMS)

    def set_rules(self) -> None:
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)
        # Extra per-location rules go here, e.g.:
        # self.get_location("Second Zone: Hidden Room").access_rule = lambda state: state.has("Progressive Tool", self.player)

    def fill_slot_data(self) -> Dict[str, Any]:
        # Everything the client needs to know about this seed. Keep it small and plain (numbers, strings, lists).
        return {
            "goal": self.options.goal.value,
            "goal_check": GOALS[self.options.goal.value][2],
            "include_shops": bool(self.options.include_shops.value),
        }


# Adds "__GAME__ Client" to the Archipelago Launcher.
def _launch_client(*args: str) -> None:
    from worlds.LauncherComponents import launch as launch_component
    from .Client import launch
    launch_component(launch, name="__CLASS__Client", args=args)


try:
    from worlds.LauncherComponents import Component, Type, components
    components.append(Component("__GAME__ Client", func=_launch_client, component_type=Type.CLIENT))
except Exception:
    pass
