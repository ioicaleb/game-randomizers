from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Range


class TargetStoreLevel(Range):
    """Victory: reach this store level (as shown in game). The store level stops at 24."""

    display_name = "Target Store Level"
    range_start = 5
    range_end = 24
    default = 15


class Punishment(Choice):
    """Who gets punished. Punishments always happen as the customer leaves the store.
    Ask Me: look at an offender and press P to mark them; only marked offenders are punished.
    Always: every offender is punished.
    Off: nobody is."""

    option_off = 0
    option_ask_me = 1
    option_always = 2
    default = 1


class TheGrudge(Punishment):
    """The Grudge: customers who return a tape without rewinding it leave sad, and pay a slightly higher
    rewind fee on their next visit."""

    display_name = "The Grudge"


class EternalSunshine(Punishment):
    """Eternal Sunshine for the Unpaid Fine: customers who refuse to pay a fine and throw their items are
    launched into the sky in a burst of fireworks as they leave."""

    display_name = "Eternal Sunshine for the Unpaid Fine"


@dataclass
class RetroRewindOptions(PerGameCommonOptions):
    target_store_level: TargetStoreLevel
    the_grudge: TheGrudge
    eternal_sunshine: EternalSunshine
