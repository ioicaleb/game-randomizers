from dataclasses import dataclass
from Options import Choice, DefaultOnToggle, Range, PerGameCommonOptions


class RetirementYear(Range):
    """The goal is always to keep your studio alive until you retire in this year (the vanilla campaign ends at Year 35).
    Go bankrupt and the game is over, so you'll have to load a save and try again."""
    display_name = "Retirement Year"
    range_start = 20
    range_end = 50
    default = 35


class SuccessLevel(Choice):
    """How successful your studio must be when you retire.
    - Just Retire: Reaching the retirement year is enough.
    - Millionaire: Retire with at least $10,000,000 in Cash and 100,000 Fans.
    - Tycoon: Retire with at least $100,000,000 in Cash and 1,000,000 Fans.
    If you reach the retirement year short of the target, keep playing: you win as soon as you hit it."""
    display_name = "Retirement Success Level"
    option_just_retire = 0
    option_millionaire = 1
    option_tycoon = 2
    default = 0


class FriendlyStart(DefaultOnToggle):
    """Randomizes your 2 starting Topics and 2 starting Genres every seed.
    - On (Friendly Start): Guarantees at least one Great Combo (+++) pairing between your starting Topics and Genres.
    - Off (Challenge Mode): Purely random starting Topics and Genres with no guaranteed combo synergy."""
    display_name = "Friendly Start (Guaranteed Starting Combo)"


@dataclass
class GDTOptions(PerGameCommonOptions):
    retirement_year: RetirementYear
    success_level: SuccessLevel
    friendly_start: FriendlyStart
