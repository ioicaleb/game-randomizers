from typing import Any, Dict

from BaseClasses import ItemClassification, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .Data import CREDITS_ITEM, GAME, TOOLS, UPGRADES, VOUCHER_WEIGHTS
from .Items import ITEM_TABLE, PapersPleaseItem, classification
from .Locations import LOCATION_TABLE, PapersPleaseLocation
from .Options import GOAL_ENDINGS, PapersPleaseOptions


class PapersPleaseWeb(WebWorld):
    theme = "stone"
    tutorials = [Tutorial("Setup Guide", "Set up Papers, Please for Archipelago.", "English", "setup_en.md",
                          "setup/en", ["ioicaleb"])]


class PapersPleaseWorld(World):
    """Papers, Please: inspect documents at the Grestin border checkpoint. Your inspection tools arrive from the
    multiworld in any order; reporting for duty, hidden tokens and booth upgrade purchases are the checks.
    Glory to Arstotzka."""
    game = GAME
    web = PapersPleaseWeb()
    options_dataclass = PapersPleaseOptions
    options: PapersPleaseOptions
    item_name_to_id: Dict[str, int] = ITEM_TABLE
    location_name_to_id: Dict[str, int] = LOCATION_TABLE

    def create_item(self, name: str) -> PapersPleaseItem:
        return PapersPleaseItem(name, classification(name), ITEM_TABLE[name], self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        border = Region("Grestin Border Checkpoint", self.player, self.multiworld)
        self.multiworld.regions += [menu, border]
        menu.connect(border)
        for name, code in LOCATION_TABLE.items():
            border.locations.append(PapersPleaseLocation(self.player, name, code, border))
        goal = PapersPleaseLocation(self.player, "Final Report", None, border)
        goal.place_locked_item(PapersPleaseItem("Victory", ItemClassification.progression, None, self.player))
        border.locations.append(goal)

    def create_items(self) -> None:
        pool = [self.create_item(n) for n in (*TOOLS, *UPGRADES)]
        pool += [self.create_item(self.get_filler_item_name())
                 for _ in range(len(LOCATION_TABLE) - len(pool))]
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        if self.random.random() < 0.3:
            return CREDITS_ITEM
        names = list(VOUCHER_WEIGHTS)
        return self.random.choices(names, weights=[VOUCHER_WEIGHTS[n] for n in names])[0]

    def set_rules(self) -> None:
        self.multiworld.completion_condition[self.player] = lambda s: s.has("Victory", self.player)

    def fill_slot_data(self) -> Dict[str, Any]:
        key = self.options.goal.current_key
        return {"goal": key, "goal_ending": GOAL_ENDINGS.get(key, "")}


def _launch_client(*args: str) -> None:
    from worlds.LauncherComponents import launch as launch_component
    from .Client import launch
    launch_component(launch, name="PapersPleaseClient", args=args)


try:
    from worlds.LauncherComponents import Component, Type, components
    components.append(Component("Papers, Please Client", func=_launch_client, component_type=Type.CLIENT))
except Exception:
    pass
