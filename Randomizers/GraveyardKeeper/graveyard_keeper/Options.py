from dataclasses import dataclass
from Options import Choice, PerGameCommonOptions


class VictoryGoal(Choice):
    """Victory condition for Graveyard Keeper.
    - Standard: Assemble all six Sin Shards / Town Pass requirements and activate the Portal on Witch Hill."""
    display_name = "Graveyard Keeper Goal"
    option_standard = 0
    default = 0


@dataclass
class GraveyardKeeperOptions(PerGameCommonOptions):
    victory_goal: VictoryGoal
