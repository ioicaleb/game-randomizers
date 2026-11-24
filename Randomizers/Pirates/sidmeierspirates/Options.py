"""Player options for Sid Meier's Pirates!."""
from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Range, Toggle


class Goal(Choice):
    """What finishes your game.
    Reunite Family: rescue all four lost relatives.
    Famous Pirates: defeat the number of famous pirates set by Famous Pirates Required.
    Duke: reach the rank of Duke with any nation."""
    display_name = "Goal"
    option_reunite_family = 0
    option_famous_pirates = 1
    option_duke = 2
    default = 0


class FamousPiratesRequired(Range):
    """How many of the nine famous pirates you must defeat for the Famous Pirates goal."""
    display_name = "Famous Pirates Required"
    range_start = 1
    range_end = 9
    default = 5


class KeepGameFinds(Toggle):
    """Off: special items, specialists and ship upgrades come only from the multiworld. Anything the game hands you
    (a traveler's offer, a governor's gift, a shipwright's upgrade) is taken back.
    On: you keep what the game gives you as well."""
    display_name = "Keep Game Finds"
    default = 0


@dataclass
class PiratesOptions(PerGameCommonOptions):
    goal: Goal
    famous_pirates_required: FamousPiratesRequired
    keep_game_finds: KeepGameFinds
