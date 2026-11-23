from dataclasses import dataclass
from Options import Choice, PerGameCommonOptions


class VictoryGoal(Choice):
    """Victory condition for Grounded.
    - Standard: Complete all Super Chip labs, brew the Embiggening Cocktail at the Javamatic,
      and return to human size."""

    display_name = "Grounded Goal"
    option_standard = 0
    default = 0


@dataclass
class GroundedOptions(PerGameCommonOptions):
    victory_goal: VictoryGoal
