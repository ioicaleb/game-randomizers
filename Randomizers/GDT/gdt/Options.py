from dataclasses import dataclass
from Options import Choice, DefaultOnToggle, Range, PerGameCommonOptions


class GoalTarget(Choice):
    """Victory condition for Game Dev Tycoon.
    - Millionaire: Accumulate at least $10,000,000 in Cash and 100,000 Fans.
    - Tycoon: Accumulate at least $100,000,000 in Cash and 1,000,000 Fans.
    - End of Game: Reach the end of the standard Game Dev Tycoon timeline (default Year 35, configurable below)."""
    display_name = "Victory Goal"
    option_millionaire = 0
    option_tycoon = 1
    option_end_of_game = 2
    default = 1


class EndOfGameYear(Range):
    """Target studio year required to win when Victory Goal is set to End of Game (vanilla campaign ends at Year 35)."""
    display_name = "End of Game Target Year"
    range_start = 20
    range_end = 50
    default = 35


class FriendlyStart(DefaultOnToggle):
    """Randomizes your 2 starting Topics and 2 starting Genres every seed.
    - On (Friendly Start): Guarantees at least one Great Combo (+++) pairing between your starting Topics and Genres.
    - Off (Challenge Mode): Purely random starting Topics and Genres with no guaranteed combo synergy."""
    display_name = "Friendly Start (Guaranteed Starting Combo)"


@dataclass
class GDTOptions(PerGameCommonOptions):
    goal: GoalTarget
    end_of_game_year: EndOfGameYear
    friendly_start: FriendlyStart
