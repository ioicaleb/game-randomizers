import json
import pkgutil
from typing import Any, Dict, List

from BaseClasses import Region, ItemClassification, Tutorial
from worlds.AutoWorld import World, WebWorld

from .Data import (
    UNIQUE_ITEMS,
    ITEM_BY_LABEL,
    ItemData,
    FRIEND_LIST,
    FRIEND_ITEM_NAMES,
    FRIEND_LOCATION_NAMES,
    PROGRESSION_POOLS,
    USEFUL_POOLS,
    LOGIC_ITEMS,
    location_name,
    is_deliverable,
)
from .Items import SouthParkSoTItem, item_name_to_id
from .Locations import SouthParkSoTLocation, location_name_to_id
from .Options import SouthParkSoTOptions

# Each blueprint's level requirement (offset +0x44 of its record), extracted from generated_item_blueprints.ogd.
ITEM_LEVELS: List[int] = json.loads(pkgutil.get_data(__name__, "item_levels.json").decode("utf-8"))
GEAR_POOLS = {"Weapon", "Armor"}
# Level of each story section, for chests whose original item has no level requirement.
SPHERE_LEVEL = {0: 4, 1: 9, 2: 14}

# goal key -> (event name, sphere it happens in, save variables that must all be >= the value)
# Flags checked against real saves: each is set exactly in the saves that are past that point in the story.
STORY_GOALS = {
    "save_south_park": ("Save South Park", 2, {"0_b_awinnerisyou": 1}),
    "win_back_the_stick": ("Win Back the Stick of Truth", 0, {"10202_b_stick_victory": 1}),
    "destroy_the_school": ("Destroy the School", 1, {"107_b_school_destroyed": 1}),
    "recruit_the_girls": ("Recruit the Girls", 1, {"118_b_clinic_completed": 1, "118_n_girls_stage": 11}),
}


class SouthParkSoTWeb(WebWorld):
    theme = "grass"
    tutorials = [
        Tutorial(
            "Multiworld Setup Guide",
            "A guide to setting up South Park: The Stick of Truth for Archipelago Multiworld.",
            "English",
            "setup_en.md",
            "setup/en",
            ["ioicaleb"],
        )
    ]


class SouthParkSoTWorld(World):
    """
    South Park: The Stick of Truth is a turn-based RPG set in South Park, Colorado.
    Collect weapons, armor, straps, Chinpokomon, and Facebook friends across the town!
    """

    game = "South Park: The Stick of Truth"
    web = SouthParkSoTWeb()
    options_dataclass = SouthParkSoTOptions
    options: SouthParkSoTOptions

    item_name_to_id = item_name_to_id
    location_name_to_id = location_name_to_id

    def _active_items(self) -> List[ItemData]:
        return [d for d in UNIQUE_ITEMS if self.options.shuffle_chinpokomon or d.pool != "Chinpokomon"]

    def generate_early(self) -> None:
        # Only items that can be DELIVERED (friends, dyes, keys, quest items, Chinpokomon with a known unlock)
        # may travel to other worlds. Weapons, armor, cosmetics, patches and logic tokens only work as a local
        # clone placed in this world's own chests, so they are forced to stay here.
        self.options.local_items.value |= {d.label for d in self._active_items() if not is_deliverable(d)}

    def create_item(self, name: str) -> SouthParkSoTItem:
        data = ITEM_BY_LABEL.get(name)
        if data is None:  # friend request item
            cls = ItemClassification.useful
        elif data.name in LOGIC_ITEMS:
            cls = ItemClassification.progression
        elif data.pool in PROGRESSION_POOLS or data.pool in USEFUL_POOLS:
            cls = ItemClassification.useful
        else:
            cls = ItemClassification.filler
        return SouthParkSoTItem(name, cls, self.item_name_to_id[name], self.player)

    def create_regions(self) -> None:
        menu = Region("Menu", self.player, self.multiworld)
        spheres = [
            Region(n, self.player, self.multiworld)
            for n in (
                "South Park Town (Sphere 0)",
                "School & Dungeons (Sphere 1)",
                "Canada & Endgame (Sphere 2)",
            )
        ]
        self.multiworld.regions.extend([menu, *spheres])

        for d in self._active_items():
            region = spheres[min(d.sphere, 2)]
            name = location_name(d)
            region.locations.append(SouthParkSoTLocation(self.player, name, self.location_name_to_id[name], region))

        if self.options.shuffle_friends:
            for f in FRIEND_LIST:
                name = FRIEND_LOCATION_NAMES[f]
                spheres[0].locations.append(
                    SouthParkSoTLocation(self.player, name, self.location_name_to_id[name], spheres[0])
                )

        # the goal is an event: not a real check, just the point in the story where it is reached
        title, sphere, _ = STORY_GOALS[self.options.goal.current_key]
        self._goal_event = SouthParkSoTLocation(self.player, title, None, spheres[sphere])
        self._goal_event.place_locked_item(
            SouthParkSoTItem("Victory", ItemClassification.progression, None, self.player)
        )
        spheres[sphere].locations.append(self._goal_event)

        menu.connect(spheres[0])
        spheres[0].connect(
            spheres[1],
            rule=lambda s: s.has("Community Center Key", self.player) or s.has("4th Grade Classroom Key", self.player),
        )
        spheres[1].connect(
            spheres[2], rule=lambda s: s.has("Passport", self.player) and s.has("Clinic Records", self.player)
        )

    def create_items(self) -> None:
        pool = [self.create_item(d.label) for d in self._active_items()]
        if self.options.shuffle_friends:
            pool += [self.create_item(FRIEND_ITEM_NAMES[f]) for f in FRIEND_LIST]
        self.multiworld.itempool += pool  # item count == location count

    def set_rules(self) -> None:
        tolerance = {1: 3, 2: 1}.get(self.options.gear_level_matching.value)
        if tolerance is not None:

            def gear_level(item) -> int:
                d = ITEM_BY_LABEL.get(item.name)
                return ITEM_LEVELS[d.index] if item.player == self.player and d and d.pool in GEAR_POOLS else 0

            for d in self._active_items():
                cap = ITEM_LEVELS[d.index] or SPHERE_LEVEL[min(d.sphere, 2)]
                loc = self.multiworld.get_location(location_name(d), self.player)
                loc.item_rule = lambda item, c=cap + tolerance: gear_level(item) <= c
        if self.options.goal.current_key == "save_south_park":  # the ending also needs the Princess's Letter
            self._goal_event.access_rule = lambda s: s.has("Princess's Letter", self.player)
        self.multiworld.completion_condition[self.player] = lambda s: s.has("Victory", self.player)

    def fill_slot_data(self) -> Dict[str, Any]:
        slot_mapping = {}
        for loc in self.multiworld.get_locations(self.player):
            if loc.address is not None and loc.item is not None:
                slot_mapping[str(loc.address)] = {
                    "item_id": loc.item.code,
                    "item_name": loc.item.name,
                    "player": loc.item.player,
                }
        # item id -> unlock hash for every item the client can grant by flipping an in-game unlock
        unlock_hashes = {
            str(self.item_name_to_id[d.label]): d.unlock_hash for d in self._active_items() if is_deliverable(d)
        }
        return {
            "unlock_hashes": unlock_hashes,
            "seed": self.multiworld.seed_name,
            "goal": self.options.goal.current_key,
            "goal_flags": STORY_GOALS[self.options.goal.current_key][2],
            "shuffle_friends": bool(self.options.shuffle_friends),
            "shuffle_chinpokomon": bool(self.options.shuffle_chinpokomon),
            "slot_mapping": slot_mapping,
        }
