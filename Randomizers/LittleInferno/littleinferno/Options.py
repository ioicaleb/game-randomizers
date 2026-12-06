from dataclasses import dataclass
from Options import Choice, Toggle, PerGameCommonOptions


class VictoryGoal(Choice):
    """Victory condition for Little Inferno.
    - All 7 Catalogs: Unlock all 7 Tomorrow Corporation Catalogs (Catalog 2 Unlock through Catalog 7 Unlock).
    - All Combos: Discover all 99 Combos across the catalogs (automatically enables Include Combos).
    - Burn All Items: Purchase and burn all 140 items across all 7 Catalogs.
    - End of Game: Unlock all 7 Catalogs and burn the final Catalog 7 items to trigger the ending sequence."""

    display_name = "Victory Goal"
    option_all_7_catalogs = 0
    option_all_combos = 1
    option_burn_all_items = 2
    option_end_of_game = 3
    default = 3


class IncludeCombos(Toggle):
    """Include all 99 Combo completions as Multiworld checks (forced on if Victory Goal is All Combos)."""

    display_name = "Include Combos"
    default = 1


@dataclass
class LittleInfernoOptions(PerGameCommonOptions):
    goal: VictoryGoal
    include_combos: IncludeCombos
