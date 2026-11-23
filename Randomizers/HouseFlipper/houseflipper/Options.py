from dataclasses import dataclass
from Options import Choice, NamedRange, Range, PerGameCommonOptions


class Goal(Choice):
    """Victory condition for House Flipper.
    - Cash: Flip houses until your bank balance reaches the Cash Target.
    - All Story Missions: Complete the target number of email renovation contracts.
    - Buy All Houses: Purchase every house available on the browser property market."""

    display_name = "Goal"
    option_cash = 0
    alias_net_worth = 0
    option_all_story_missions = 1
    option_buy_all_houses = 2
    default = 0


class CashTarget(NamedRange):
    """Money in the bank needed when Goal is Cash. Houses you own don't count until you sell them.
    Measured in units of $100,000: 7 means $700,000.

    For scale: every house for sale together lists for about $4.9M, and the priciest about $760K.
    - casual (2 = $200K)
    - easy (3 = $300K)
    - normal (7 = $700K)
    - hard (14 = $1.4M)
    - expert (28 = $2.8M)
    - master (56 = $5.6M)"""

    display_name = "Cash Target (x $100K)"
    range_start = 1
    range_end = 70
    default = 7
    special_range_names = {
        "casual": 2,
        "easy": 3,
        "normal": 7,
        "hard": 14,
        "expert": 28,
        "master": 56,
    }


class ContractsToWin(Range):
    """Number of story contracts required when Goal is set to All Story Missions."""

    display_name = "Contracts To Win"
    range_start = 5
    range_end = 20
    default = 20


@dataclass
class HouseFlipperOptions(PerGameCommonOptions):
    goal: Goal
    cash_target: CashTarget
    contracts_to_win: ContractsToWin
