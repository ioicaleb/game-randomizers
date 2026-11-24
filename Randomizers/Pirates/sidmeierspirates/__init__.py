"""Sid Meier's Pirates! world for Archipelago.

The Caribbean is open from the start, so nothing gates places. Items are the tools that change how you sail, fight
and duel: special items, specialists and ship upgrades. Harder checks (high ranks, the strongest famous pirates)
expect some of those tools in logic, but the game never stops you from trying early.
"""
from typing import Any, Callable

from BaseClasses import CollectionState, ItemClassification, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .Items import (DUELING, FILLER_NAME, GAME, GUNNERY, ITEM_TABLE, SAILING, PiratesItem, item_name_groups,
                    item_name_to_id)
from .Locations import (FAMOUS_PIRATES, LOCATION_TABLE, LOST_CITIES, NATIONS, RANKS, RELATIVES, ROMANCE_HEARTS,
                        PiratesLocation, location_name_groups, location_name_to_id)
from .Options import PiratesOptions

REGION = "Caribbean"


class PiratesWeb(WebWorld):
    theme = "ocean"
    tutorials = [Tutorial("Setup Guide", "How to set up Sid Meier's Pirates! for Archipelago.", "English",
                          "setup_en.md", "setup/en", ["ioicaleb"])]


def _power(state: CollectionState, player: int, names: list[str]) -> int:
    return sum(state.count(name, player) for name in names)


class PiratesWorld(World):
    """Sail the 17th-century Caribbean as a privateer: duel, dance, trade and plunder while the multiworld decides
    which gear, specialists and ship upgrades you have."""
    game = GAME
    web = PiratesWeb()
    options_dataclass = PiratesOptions
    options: PiratesOptions
    item_name_to_id = item_name_to_id
    location_name_to_id = location_name_to_id
    item_name_groups = item_name_groups
    location_name_groups = location_name_groups

    def create_item(self, name: str) -> PiratesItem:
        data = ITEM_TABLE[name]
        return PiratesItem(name, data.classification, data.id, self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        sea = Region(REGION, self.player, self.multiworld)
        self.multiworld.regions += [menu, sea]
        menu.connect(sea)
        for name, data in LOCATION_TABLE.items():
            sea.locations.append(PiratesLocation(self.player, name, data.id, sea))

        victory = PiratesLocation(self.player, "Victory", None, sea)
        victory.place_locked_item(PiratesItem("Victory", ItemClassification.progression, None, self.player))
        sea.locations.append(victory)

    def create_items(self) -> None:
        pool = [self.create_item(name) for name, data in ITEM_TABLE.items() for _ in range(data.count)]
        slots = len(LOCATION_TABLE)
        pool += [self.create_item(FILLER_NAME) for _ in range(slots - len(pool))]
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        return FILLER_NAME

    # --- logic ---
    def _needs(self, duel: int = 0, guns: int = 0, sail: int = 0) -> Callable[[CollectionState], bool]:
        player = self.player
        if not (duel or guns or sail):
            return lambda state: True
        return lambda state: (_power(state, player, DUELING) >= duel and _power(state, player, GUNNERY) >= guns
                              and _power(state, player, SAILING) >= sail)

    def _rank_rule(self, rank: int) -> Callable[[CollectionState], bool]:
        if rank <= 4:       # Captain to Colonel
            return self._needs()
        if rank <= 6:       # Admiral, Baron
            return self._needs(guns=2)
        if rank <= 8:       # Count, Marquis
            return self._needs(duel=2, guns=3)
        return self._needs(duel=3, guns=4)

    def _pirate_rule(self, index: int) -> Callable[[CollectionState], bool]:
        if index >= 6:      # Brasiliano, Roberts, Rackham
            return self._needs()
        if index >= 3:      # Lafitte, Bonnet, L'Olonnais
            return self._needs(duel=2, sail=2)
        return self._needs(duel=4, guns=2, sail=3)

    def _search_rule(self, k: int) -> Callable[[CollectionState], bool]:
        """The third and fourth relative or lost city are far-flung: expect a couple of sailing tools."""
        return self._needs() if k < 2 else self._needs(sail=2)

    def set_rules(self) -> None:
        for n, nation in enumerate(NATIONS):
            for rank, title in RANKS.items():
                self.get_location(f"{nation} {title}").access_rule = self._rank_rule(rank)
        for n, pirate in enumerate(FAMOUS_PIRATES):
            self.get_location(f"Defeat {pirate}").access_rule = self._pirate_rule(n)
        for k in range(RELATIVES):
            self.get_location(f"Relative Rescued {k + 1}").access_rule = self._search_rule(k)
        for k in range(LOST_CITIES):
            self.get_location(f"Lost City Found {k + 1}").access_rule = self._search_rule(k)
        player = self.player
        self.get_location(f"Romance: {ROMANCE_HEARTS} Hearts").access_rule = (
            lambda state: state.has("Progressive Dancing Shoes", player))

        goal = self.options.goal.value
        if goal == self.options.goal.option_reunite_family:
            rule = self._search_rule(RELATIVES - 1)
        elif goal == self.options.goal.option_famous_pirates:
            # the easiest pirates first: the last record is the weakest
            rule = self._pirate_rule(len(FAMOUS_PIRATES) - self.options.famous_pirates_required.value)
        else:
            rule = self._rank_rule(max(RANKS))
        self.get_location("Victory").access_rule = rule
        self.multiworld.completion_condition[self.player] = lambda state: state.has("Victory", self.player)

    def fill_slot_data(self) -> dict[str, Any]:
        return {
            "goal": self.options.goal.value,
            "famous_pirates_required": self.options.famous_pirates_required.value,
            "keep_game_finds": bool(self.options.keep_game_finds.value),
        }


def _launch_client(*args: str) -> None:
    from worlds.LauncherComponents import launch as launch_component
    from .Client import launch
    launch_component(launch, name="PiratesClient", args=args)


try:
    from worlds.LauncherComponents import Component, Type, components
    components.append(Component("Sid Meier's Pirates! Client", func=_launch_client, component_type=Type.CLIENT))
except Exception:
    pass
