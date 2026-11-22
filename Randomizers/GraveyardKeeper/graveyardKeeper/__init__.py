"""Graveyard Keeper world.

Checks are real techs (bought in the tech tree, or given by the story) and dungeon floors. The tech tree's
branches are items: until you receive "Tech Branch: X", the plugin refuses every tech in that branch.
Smithing and Construction are open from the start so the early game can't stall.

Techs that are free (given by the story or a recipe) or in the Cooking branch (revealed by discovering recipes)
can't be planned for, so their checks only hold filler. Every other hidden tech is assumed to be revealed by
normal play.
"""
from typing import Any, Dict, List, Set

from BaseClasses import ItemClassification, LocationProgressType, Region, Tutorial
from worlds.AutoWorld import WebWorld, World

from .Items import BRANCHES, FILLER_ITEMS, ITEM_TABLE, POINT_ITEMS, START_BRANCHES, GraveyardKeeperItem
from .Locations import (DUNGEON_BASE, DUNGEON_FLOORS, LOCATION_TABLE, TECH_BY_ID, TECHS, GraveyardKeeperLocation,
                        tech_location)
from .Options import GraveyardKeeperOptions

DLC_BREAKING_DEAD, DLC_GAME_OF_CRONE = 1, 3
COOKING = 7
# Dungeon floors need weapons (Smithing, open from the start) and healing potions (Morgue & Alchemy).
DUNGEON_BRANCHES = {1, 5}


def branches_needed(tech_id: str, seen: Set[str] = None) -> Set[int]:
    """The branches of a tech and of everything you must buy before it."""
    seen = seen if seen is not None else set()
    if tech_id in seen or tech_id not in TECH_BY_ID:
        return set()
    seen.add(tech_id)
    t = TECH_BY_ID[tech_id]
    out = {t["branch"]}
    for p in t["parents"]:
        out |= branches_needed(p, seen)
    return out


class GraveyardKeeperWeb(WebWorld):
    theme = "dirt"
    tutorials = [Tutorial("Setup Guide", "Setup Graveyard Keeper.", "English", "setup_en.md", "setup/en", ["ioicaleb"])]


class GraveyardKeeperWorld(World):
    """Graveyard Keeper: run a medieval cemetery. Tech tree branches are scattered across the multiworld."""
    game = "Graveyard Keeper"
    web = GraveyardKeeperWeb()
    options_dataclass = GraveyardKeeperOptions
    options: GraveyardKeeperOptions
    item_name_to_id: Dict[str, int] = ITEM_TABLE
    location_name_to_id: Dict[str, int] = LOCATION_TABLE

    def has_branches(self, state, branches: Set[int]) -> bool:
        return all(b in START_BRANCHES or state.has(f"Tech Branch: {BRANCHES[b]}", self.player) for b in branches)

    def tech_in_seed(self, t: dict) -> bool:
        if t["dlc"] == DLC_BREAKING_DEAD:
            return bool(self.options.breaking_dead_techs)
        if t["dlc"] == DLC_GAME_OF_CRONE:
            return bool(self.options.game_of_crone_techs)
        return t["dlc"] == 0

    def create_item(self, name: str) -> GraveyardKeeperItem:
        if name.startswith("Tech Branch: "):
            cls = ItemClassification.progression
        elif name in POINT_ITEMS:
            cls = ItemClassification.useful
        else:
            cls = ItemClassification.filler
        return GraveyardKeeperItem(name, cls, ITEM_TABLE[name], self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        world = Region("Graveyard", self.player, self.multiworld)
        dungeon = Region("Dungeon", self.player, self.multiworld)
        self.multiworld.regions += [menu, world, dungeon]
        menu.connect(world)
        world.connect(dungeon, rule=lambda s: self.has_branches(s, DUNGEON_BRANCHES))

        self.goal_techs: List[str] = []
        for t in TECHS:
            if not self.tech_in_seed(t):
                continue
            loc = GraveyardKeeperLocation(self.player, tech_location(t["id"]), LOCATION_TABLE[tech_location(t["id"])], world)
            needed = branches_needed(t["id"])
            loc.access_rule = lambda s, b=needed: self.has_branches(s, b)
            if not t["price"] or t["branch"] == COOKING:
                loc.progress_type = LocationProgressType.EXCLUDED
            else:
                self.goal_techs.append(t["id"])
            world.locations.append(loc)

        for n in range(1, DUNGEON_FLOORS + 1):
            name = f"Dungeon Floor {n} Cleared"
            dungeon.locations.append(GraveyardKeeperLocation(self.player, name, DUNGEON_BASE + n, dungeon))

    def create_items(self) -> None:
        pool: List[GraveyardKeeperItem] = [self.create_item(f"Tech Branch: {name}")
                                           for num, name in BRANCHES.items() if num not in START_BRANCHES]
        total = len(self.multiworld.get_locations(self.player))
        points = total // 4                                   # a quarter of the pool is tech points
        pool += [self.create_item(POINT_ITEMS[i % 3]) for i in range(points)]
        while len(pool) < total:
            pool.append(self.create_item(FILLER_ITEMS[len(pool) % len(FILLER_ITEMS)]))
        self.multiworld.itempool += pool

    def get_filler_item_name(self) -> str:
        return self.random.choice(FILLER_ITEMS)

    def set_rules(self) -> None:
        if self.options.goal.value == 1:                      # Dungeon Delver
            self.multiworld.completion_condition[self.player] = lambda s: self.has_branches(s, DUNGEON_BRANCHES)
            return
        if self.options.goal.value == 2:                      # Story Ending: the story runs through every branch
            self.multiworld.completion_condition[self.player] = lambda s: self.has_branches(s, set(BRANCHES))
            return
        # Scholar: enough plannable techs must be buyable with the branches you have
        need = min(self.options.tech_count_goal.value, len(self.goal_techs))
        self.tech_goal = need
        needs = [branches_needed(t) for t in self.goal_techs]
        self.multiworld.completion_condition[self.player] = (
            lambda s: sum(1 for b in needs if self.has_branches(s, b)) >= need)

    def fill_slot_data(self) -> Dict[str, Any]:
        return {
            "goal": self.options.goal.value,
            "tech_count_goal": getattr(self, "tech_goal", self.options.tech_count_goal.value),
            "start_branches": START_BRANCHES,
            # every tech id in location order (location id = 10000 + index) and its branch, for the plugin
            "tech_ids": [t["id"] for t in TECHS],
            "tech_branches": [t["branch"] for t in TECHS],
        }
