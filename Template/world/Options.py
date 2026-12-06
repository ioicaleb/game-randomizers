"""Player options (what shows up in the YAML and the Options Creator).

Tips learned the hard way:
  * The Options Creator slider always moves in steps of 1. For big numbers, use units (e.g. "x $100K") and a
    NamedRange with named tiers, so players get round values and sensible presets.
  * Give every option a docstring: it becomes the help text players see.
"""
from dataclasses import dataclass

from Options import Choice, NamedRange, PerGameCommonOptions, Toggle


class Goal(Choice):
    """What you have to do to finish.
    Beat Final Boss: defeat the last boss. The default.
    Clear Second Zone: defeat the second zone's boss."""
    display_name = "Goal"
    option_beat_final_boss = 0
    option_clear_second_zone = 1
    default = 0


class IncludeShops(Toggle):
    """Shop purchases are checks."""
    display_name = "Include Shops"
    default = 1


class TrapPercentage(NamedRange):
    """Percent of filler items that become traps."""
    display_name = "Trap Percentage"
    range_start = 0
    range_end = 50
    default = 10
    special_range_names = {"none": 0, "some": 10, "lots": 30}


@dataclass
class __CLASS__Options(PerGameCommonOptions):
    goal: Goal
    include_shops: IncludeShops
    trap_percentage: TrapPercentage
