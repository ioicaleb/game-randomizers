from dataclasses import dataclass
from Options import Choice, NamedRange, Range, PerGameCommonOptions


class Goal(Choice):
    """Victory condition for House Flipper.
    - Net Worth: Reach the Net Worth Target (cash + owned property value).
    - All Story Missions: Complete the target number of email renovation contracts.
    - Buy All Houses: Purchase every house available on the browser property market."""
    display_name = "Goal"
    option_net_worth = 0
    option_all_story_missions = 1
    option_buy_all_houses = 2
    default = 0


class NetWorthTarget(NamedRange):
    """Net worth (cash + listed price of every house you own) needed when Goal is Net Worth.
    Measured in units of $100,000: 25 means $2,500,000.

    For scale: the cheapest house for sale costs about $100K, the priciest (the museum) about $2.7M,
    and every house for sale together lists for about $17.5M.
    - casual (5 = $500K): a few flips or contracts; nearly guaranteed.
    - easy (10 = $1M): a couple of mid-size houses held or sold.
    - normal (25 = $2.5M): a solid run with several deeds.
    - hard (50 = $5M): needs most of the big houses' deeds and good flips.
    - expert (100 = $10M): most deeds unlocked and consistently profitable flips.
    - master (200 = $20M): more than every house combined; a house flipping expert's empire."""
    display_name = "Net Worth Target (x $100K)"
    range_start = 1
    range_end = 250
    default = 25
    special_range_names = {
        "casual": 5,
        "easy": 10,
        "normal": 25,
        "hard": 50,
        "expert": 100,
        "master": 200,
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
    net_worth_target: NetWorthTarget
    contracts_to_win: ContractsToWin
