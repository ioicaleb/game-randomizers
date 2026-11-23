from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions


class VictoryGoal(Choice):
    """What you need to do to finish.

    - Story Ending: finish the main story. The default.
    - Hedge Broodmother, Infected Broodmother, Mantis, Wasp Queen, The Mant, Director Schmector: defeat that boss.
    - All Bosses: defeat all six.
    - Ant Queens: befriend or defeat all three ant queens.
    - Hedge Lab, Pond Lab, Black Ant Hill Lab: finish that lab.
    - Haze Canister: seal the haze canister.
    """

    display_name = "Goal"
    option_story_ending = 0
    option_hedge_broodmother = 1
    option_infected_broodmother = 2
    option_mantis = 3
    option_wasp_queen = 4
    option_the_mant = 5
    option_director_schmector = 6
    option_all_bosses = 7
    option_ant_queens = 8
    option_hedge_lab = 9
    option_pond_lab = 10
    option_black_ant_hill_lab = 11
    option_haze_canister = 12
    alias_standard = 0
    default = 0


@dataclass
class GroundedOptions(PerGameCommonOptions):
    victory_goal: VictoryGoal
