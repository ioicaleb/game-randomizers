from dataclasses import dataclass
from Options import Choice, PerGameCommonOptions


class VictoryGoal(Choice):
    """Victory condition for Shadows Over Loathing.
    - Chapter 4 Clear: Complete the main investigation through Chapter 4 (Big Moist / Gray County).
    - Government Valley Finale: Reach Government Valley and defeat the final Shadow threat to finish the campaign."""
    display_name = "Victory Goal"
    option_chapter_4_clear = 0
    option_government_valley_finale = 1
    default = 1


@dataclass
class ShadowsOverLoathingOptions(PerGameCommonOptions):
    victory_goal: VictoryGoal
