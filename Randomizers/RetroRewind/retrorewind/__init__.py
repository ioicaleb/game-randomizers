from typing import Any, Dict

from BaseClasses import ItemClassification, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .Data import (
    CASH,
    CASH_WEIGHTS,
    COUNTERTOPS,
    EXPANSIONS,
    GAME,
    GAME_GENRES,
    MAX_LEVEL,
    MOVIE_GENRES,
    PRODUCT_GROUPS,
    QUESTS,
    UPGRADES,
    XP_ITEM,
    genres_needed,
)
from .Items import ITEM_TABLE, RetroRewindItem, classification
from .Locations import LOCATION_TABLE, RetroRewindLocation
from .Options import RetroRewindOptions

MOVIE_SHELVES = ("Standard Movie Shelves", "New Releases Movie Shelves", "Dense Movie Shelves")
CONCESSIONS = ("Snack Shelf", "Slush Machine", "Popcorn Machine", "Refrigerator")


class RetroRewindWeb(WebWorld):
    theme = "partyTime"
    tutorials = [
        Tutorial(
            "Setup Guide", "Set up Retro Rewind for Archipelago.", "English", "setup_en.md", "setup/en", ["ioicaleb"]
        )
    ]


class RetroRewindWorld(World):
    """Retro Rewind - Video Store Simulator: run a 90s video store. Genres, shelves, machines and store upgrades
    are scattered across the multiworld; levels, tutorial quests, expansions and first purchases are the checks."""

    game = GAME
    web = RetroRewindWeb()
    options_dataclass = RetroRewindOptions
    options: RetroRewindOptions
    item_name_to_id: Dict[str, int] = ITEM_TABLE
    location_name_to_id: Dict[str, int] = LOCATION_TABLE

    def create_item(self, name: str) -> RetroRewindItem:
        return RetroRewindItem(name, classification(name), ITEM_TABLE[name], self.player)

    # --- logic helpers ---
    def can_reach_level(self, state, level: int) -> bool:
        """Store levels come from renting, so they need genres to rent and (later) better shelves and snacks."""
        p = self.player
        genres = 1 + state.count_from_list_unique(list(MOVIE_GENRES), p)  # +1: Horror is always unlocked
        if genres < genres_needed(level):
            return False
        if level >= 6 and not state.has_any(MOVIE_SHELVES, p):
            return False
        if level >= 12 and (
            state.count_from_list_unique(list(MOVIE_SHELVES), p) < 2 or not state.has_any(CONCESSIONS, p)
        ):
            return False
        return True

    def create_regions(self) -> None:
        p = self.player
        menu = Region("Menu", p, self.multiworld)
        store = Region("Video Store", p, self.multiworld)
        self.multiworld.regions += [menu, store]
        menu.connect(store)

        def add(name: str, rule=None) -> None:
            loc = RetroRewindLocation(p, name, LOCATION_TABLE[name], store)
            if rule:
                loc.access_rule = rule
            store.locations.append(loc)

        for n in range(1, MAX_LEVEL + 1):
            add(f"Reach Store Level {n}", lambda s, n=n: self.can_reach_level(s, n))
        for _, name in QUESTS:
            add(name)
        for e, (_, level) in EXPANSIONS.items():
            add(f"Store Expansion {e}", lambda s, level=level: self.can_reach_level(s, level))
        # buying a group needs the item and, roughly, the income you'd have when the game normally unlocks it
        for name, group in PRODUCT_GROUPS.items():
            add(
                f"Buy: {name}", lambda s, name=name, lv=group.level // 2: s.has(name, p) and self.can_reach_level(s, lv)
            )
        for name, (_, level, _) in COUNTERTOPS.items():
            add(f"Buy: {name}", lambda s, name=name, lv=level // 2: s.has(name, p) and self.can_reach_level(s, lv))

        target = int(self.options.target_store_level.value)
        goal = RetroRewindLocation(p, "Victory", None, store)
        goal.access_rule = lambda s: self.can_reach_level(s, target)
        goal.place_locked_item(RetroRewindItem("Victory", ItemClassification.progression, None, p))
        store.locations.append(goal)

    def create_items(self) -> None:
        pool = [self.create_item(n) for n in (*MOVIE_GENRES, *GAME_GENRES, *PRODUCT_GROUPS, *COUNTERTOPS)]
        for name, (_, copies) in UPGRADES.items():
            pool += [self.create_item(name) for _ in range(copies)]
        slots = len(self.multiworld.get_unfilled_locations(self.player)) - len(pool)
        pool += [self.create_item(self.get_filler_item_name()) for _ in range(slots)]
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        if self.random.random() < 0.3:
            return XP_ITEM
        names = list(CASH_WEIGHTS)
        return self.random.choices(names, weights=[CASH_WEIGHTS[n] for n in names])[0]

    def set_rules(self) -> None:
        self.multiworld.completion_condition[self.player] = lambda s: s.has("Victory", self.player)

    def fill_slot_data(self) -> Dict[str, Any]:
        return {
            "target_store_level": int(self.options.target_store_level.value),
            "the_grudge": int(self.options.the_grudge.value),
            "eternal_sunshine": int(self.options.eternal_sunshine.value),
        }


def _launch_client(*args: str) -> None:
    from worlds.LauncherComponents import launch as launch_component
    from .Client import launch

    launch_component(launch, name="RetroRewindClient", args=args)


try:
    from worlds.LauncherComponents import Component, Type, components

    components.append(Component("Retro Rewind Client", func=_launch_client, component_type=Type.CLIENT))
except Exception:
    pass
