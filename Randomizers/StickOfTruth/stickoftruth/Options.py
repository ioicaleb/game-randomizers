from dataclasses import dataclass
from Options import Choice, Toggle, PerGameCommonOptions


class Goal(Choice):
    """What you have to do to finish.
    Save South Park: finish the story (the game's real ending). The default.
    Win Back the Stick: finish the first day by taking the Stick of Truth back.
    Destroy the School: finish the second day by destroying the school.
    Recruit the Girls: win the girls over by finishing their clinic quest."""

    display_name = "Goal"
    option_save_south_park = 0
    option_win_back_the_stick = 1
    option_destroy_the_school = 2
    option_recruit_the_girls = 3
    # the old names still work in existing YAML files
    alias_story_day_1 = 1
    alias_story_day_2 = 2
    alias_story_recruit_girls = 3
    default = 0


class GearLevelMatching(Choice):
    """Keeps shuffled weapons and armor close to where they belong, so you don't find endgame gear in the first
    chests and breeze through every fight. A piece of gear can only land in a chest whose original item was near its
    level (chests whose original item has no level use the level of that part of the story).
    - Off: anything can go anywhere.
    - Loose: up to 3 levels above the chest's level. The default.
    - Strict: at most 1 level above.
    Level requirements are removed either way, so everything you find is usable."""

    display_name = "Gear Level Matching"
    option_off = 0
    option_loose = 1
    option_strict = 2
    default = 1


class ShuffleFriends(Toggle):
    """Include Facebook Friend Requests in the Multiworld pool (cross-shuffled with items)."""

    display_name = "Shuffle Friend Requests"
    default = 1


class ShuffleChinpokomon(Toggle):
    """Include all 30 unique Chinpokomon in the Multiworld pool. If off they stay where the vanilla game puts them."""

    display_name = "Shuffle Chinpokomon"
    default = 1


@dataclass
class SouthParkSoTOptions(PerGameCommonOptions):
    goal: Goal
    gear_level_matching: GearLevelMatching
    shuffle_friends: ShuffleFriends
    shuffle_chinpokomon: ShuffleChinpokomon
