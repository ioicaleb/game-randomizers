from dataclasses import dataclass
from Options import Choice, PerGameCommonOptions


class VictoryGoal(Choice):
    """Victory condition for Treasure Hunter Simulator.
    - Standard: Unlock all expedition locations, recover the legendary artifacts, and reach the top Prestige rank."""
    display_name = "Treasure Hunter Goal"
    option_standard = 0
    default = 0


@dataclass
class TreasureHunterOptions(PerGameCommonOptions):
    victory_goal: VictoryGoal
