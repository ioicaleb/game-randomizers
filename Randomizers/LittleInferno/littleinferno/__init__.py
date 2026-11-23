from typing import Any, Dict, List
from BaseClasses import Region, ItemClassification, Tutorial
from worlds.AutoWorld import World, WebWorld
from .Options import LittleInfernoOptions, VictoryGoal
from .Items import LittleInfernoItem, ITEM_TABLE
from .Locations import COMBO_BASE, LOCATION_TABLE, LittleInfernoLocation, catalog_of

FILLERS = ["Tomorrow Bucks (+$50)", "Tomorrow Bucks (+$150)", "Order Form Stamps (+5)"]


class LittleInfernoWeb(WebWorld):
    theme = "dirt"
    tutorials = [
        Tutorial(
            "Setup Guide", "Setup Little Inferno for Archipelago.", "English", "setup_en.md", "setup/en", ["ioicaleb"]
        )
    ]


class LittleInfernoWorld(World):
    """Little Inferno: Burn toys, discover 99 combos, and unlock all 7 Tomorrow Corporation catalogs!"""

    game = "Little Inferno"
    web = LittleInfernoWeb()
    options_dataclass = LittleInfernoOptions
    options: LittleInfernoOptions
    item_name_to_id: Dict[str, int] = ITEM_TABLE
    location_name_to_id: Dict[str, int] = LOCATION_TABLE

    def generate_early(self) -> None:
        # the All Combos goal needs the combos to be checks
        if self.options.goal.value == VictoryGoal.option_all_combos:
            self.options.include_combos.value = 1

    def create_item(self, name: str) -> LittleInfernoItem:
        if "Catalog" in name:
            cls = ItemClassification.progression
        elif "Express Delivery" in name:
            cls = ItemClassification.useful
        else:
            cls = ItemClassification.filler
        return LittleInfernoItem(name, cls, self.item_name_to_id[name], self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        cat_regions = [Region(f"Catalog {i}", self.player, self.multiworld) for i in range(1, 8)]
        all_open = Region("All Catalogs Open", self.player, self.multiworld)
        self.multiworld.regions.extend([menu] + cat_regions + [all_open])

        for loc_name, loc_id in LOCATION_TABLE.items():
            cat = catalog_of(loc_id)
            if cat:
                reg = cat_regions[cat - 1]
            elif self.options.include_combos:
                # most combos mix items from several catalogs, so only the first few count as early checks
                reg = cat_regions[0] if loc_id - COMBO_BASE < 5 else all_open
            else:
                continue
            reg.locations.append(LittleInfernoLocation(self.player, loc_name, loc_id, reg))

        menu.connect(cat_regions[0])
        cat_regions[0].connect(
            all_open, rule=lambda state: all(state.has(f"Catalog {i} Unlock", self.player) for i in range(2, 8))
        )
        for i in range(2, 8):
            cat_regions[0].connect(
                cat_regions[i - 1], rule=lambda state, num=i: state.has(f"Catalog {num} Unlock", self.player)
            )

    def create_items(self) -> None:
        pool: List[LittleInfernoItem] = [self.create_item(f"Catalog {i} Unlock") for i in range(2, 8)]
        pool += [self.create_item("Express Delivery Stamps (+10)") for _ in range(6)]
        total_locs = len(self.multiworld.get_locations(self.player))
        while len(pool) < total_locs:
            pool.append(self.create_item(FILLERS[len(pool) % len(FILLERS)]))
        self.multiworld.itempool.extend(pool)

    def get_filler_item_name(self) -> str:
        return self.random.choice(FILLERS)

    def set_rules(self) -> None:
        # every goal needs the whole store: all catalogs, all their items, or the ending in catalog 7
        self.multiworld.completion_condition[self.player] = lambda state: all(
            state.has(f"Catalog {i} Unlock", self.player) for i in range(2, 8)
        )

    def fill_slot_data(self) -> Dict[str, Any]:
        # Client.py reads "goal" to decide when to send victory
        return {
            "goal": int(self.options.goal.value),
            "include_combos": bool(self.options.include_combos.value),
        }


def _launch_little_inferno_client(*args: str) -> None:
    from worlds.LauncherComponents import launch as launch_component
    from .Client import launch

    launch_component(launch, name="LittleInfernoClient", args=args)


try:
    from worlds.LauncherComponents import Component, components, Type

    components.append(
        Component(
            "Little Inferno Client",
            func=_launch_little_inferno_client,
            component_type=Type.CLIENT,
        )
    )
except Exception:
    pass
