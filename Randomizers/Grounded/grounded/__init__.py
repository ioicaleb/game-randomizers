"""Grounded world: tools and gear recipes arrive from the multiworld (see ../DESIGN.md)."""

from collections.abc import Callable
from typing import Any

from BaseClasses import CollectionState, ItemClassification, LocationProgressType, Region, Tutorial
from worlds.AutoWorld import WebWorld, World
from worlds.LauncherComponents import Component, Type, components
from worlds.LauncherComponents import launch as launch_component

from .Data import (
    ACHIEVEMENTS,
    ANTHILL,
    AXE,
    DIVING,
    FINALE,
    FLIPPERS,
    GAME,
    GAS_MASK,
    GATED,
    GOALS,
    GRASSLANDS,
    GRINDY,
    HAMMER,
    HAZE,
    HEDGE,
    LADYBUG,
    LOCATION_REGION,
    MILK_MOLAR,
    MOLAR_COPIES,
    POND,
    SCIENCE,
    SMITHING,
    UPPER,
    ZIPLINE,
)
from .Items import ITEM_TABLE, GroundedItem
from .Locations import LOCATION_TABLE, GroundedLocation
from .Options import GroundedOptions


def _launch_client(*args: str) -> None:
    from .Client import launch

    launch_component(launch, name="GroundedClient", args=args)


components.append(Component("Grounded Client", func=_launch_client, component_type=Type.CLIENT))


class GroundedWeb(WebWorld):
    theme = "grass"
    tutorials = [Tutorial("Setup Guide", "Set up Grounded.", "English", "setup_en.md", "setup/en", ["ioicaleb"])]


class GroundedWorld(World):
    """Survive the backyard at insect size while your tools and gear recipes arrive from the multiworld."""

    game = GAME
    web = GroundedWeb()
    options_dataclass = GroundedOptions
    options: GroundedOptions
    item_name_to_id = ITEM_TABLE
    location_name_to_id = LOCATION_TABLE

    def create_item(self, name: str) -> GroundedItem:
        data = GATED.get(name)
        if data is not None:
            classification = ItemClassification.progression if data.progression else ItemClassification.useful
        elif name == MILK_MOLAR:
            classification = ItemClassification.useful
        else:
            classification = ItemClassification.filler
        return GroundedItem(name, classification, ITEM_TABLE[name], self.player)

    def get_filler_item_name(self) -> str:
        return self.random.choice(list(SCIENCE))

    def _has(self, *needs: tuple[str, int]) -> Callable[[CollectionState], bool]:
        return lambda state: all(state.has(name, self.player, count) for name, count in needs)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        regions = {
            name: Region(name, self.player, self.multiworld)
            for name in (GRASSLANDS, HEDGE, HAZE, POND, ANTHILL, UPPER, FINALE)
        }
        self.multiworld.regions += [menu, *regions.values()]
        for name, address in LOCATION_TABLE.items():
            region = regions[LOCATION_REGION[name]]
            location = GroundedLocation(self.player, name, address, region)
            if name in GRINDY:
                location.progress_type = LocationProgressType.EXCLUDED
            region.locations.append(location)

        start = regions[GRASSLANDS]
        menu.connect(start)
        start.connect(regions[HEDGE], rule=self._has((HAMMER, 1)))
        start.connect(regions[HAZE], rule=self._has((GAS_MASK, 1)))
        start.connect(regions[POND], rule=self._has((FLIPPERS, 1), (DIVING, 1)))
        start.connect(regions[ANTHILL], rule=self._has((AXE, 1), (HAMMER, 1)))
        start.connect(regions[UPPER], rule=self._has((AXE, 2), (HAMMER, 2), (ZIPLINE, 1)))
        start.connect(
            regions[FINALE],
            rule=self._has((AXE, 2), (HAMMER, 2), (ZIPLINE, 1), (GAS_MASK, 1), (FLIPPERS, 1), (DIVING, 1)),
        )

        goal_region = regions[GOALS[self.options.victory_goal.current_key][0]]
        goal = GroundedLocation(self.player, "Reach the Goal", None, goal_region)
        goal.place_locked_item(GroundedItem("Victory", ItemClassification.progression, None, self.player))
        goal_region.locations.append(goal)

    def create_items(self) -> None:
        pool = [self.create_item(name) for name, data in GATED.items() for _ in range(data.copies)]
        pool += [self.create_item(MILK_MOLAR) for _ in range(MOLAR_COPIES)]
        total = len(self.multiworld.get_unfilled_locations(self.player))
        pool += [self.create_item(self.get_filler_item_name()) for _ in range(total - len(pool))]
        self.multiworld.itempool += pool

    def set_rules(self) -> None:
        for achievement, item in (("UpgradeTool", SMITHING), ("EquipTier2Armor", LADYBUG)):
            location = self.multiworld.get_location(ACHIEVEMENTS[achievement][0], self.player)
            location.access_rule = self._has((item, 1))
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

    def fill_slot_data(self) -> dict[str, Any]:
        key = self.options.victory_goal.current_key
        return {"goal": key, "goal_achievements": list(GOALS[key][1])}
