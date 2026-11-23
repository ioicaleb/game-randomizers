from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Toggle


class VictoryGoal(Choice):
    """What you have to do to finish.
    - Reach Day N: sleep in your bed until that day begins (the game's chapters).
    - Credits: finish the game."""

    display_name = "Victory Goal"
    option_reach_day_3 = 3
    option_reach_day_5 = 5
    option_credits = 7
    default = 7


class ImportantItemChecks(Toggle):
    """Finding each important item (quest items, unique gear) is a check. Off: only places and days are checks."""

    display_name = "Important Item Checks"
    default = 1


@dataclass
class ShadowsOverLoathingOptions(PerGameCommonOptions):
    victory_goal: VictoryGoal
    important_item_checks: ImportantItemChecks
