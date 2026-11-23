from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions


class Goal(Choice):
    """The ending you are working toward. Reaching it wins; you don't need to replay for the others.
    Glory to Arstotzka (ignore EZIC) is the default.
    All Tokens: collect all seven hidden country tokens instead."""

    display_name = "Goal"
    option_glory_to_arstotzka = 0  # end:ignore-ezic
    option_escape = 1  # end:escape
    option_help_ezic_hold_fire = 2
    option_help_few_ezic = 3
    option_help_ezic_kill_attackers_wall_safe = 4
    option_help_ezic_kill_attackers_wall_destroyed = 5
    option_wall_destroyed = 6
    option_in_debt = 7
    option_family_dead = 8
    option_turned_over_ezic_docs = 9
    option_caught_with_ezic_money = 10
    option_killed_innocent = 11
    option_tranqed_innocent = 12
    option_killed_guard = 13
    option_tranqed_guard = 14
    option_killed_target = 15
    option_tranqed_target = 16
    option_stuff_on_walls = 17
    option_arrested_boss_buddy = 18
    option_all_tokens = 19
    default = 0


# goal option key -> the game's ending id
GOAL_ENDINGS = {
    "glory_to_arstotzka": "ignore-ezic",
    "escape": "escape",
    "help_ezic_hold_fire": "help-ezic-hold-fire",
    "help_few_ezic": "help-few-ezic",
    "help_ezic_kill_attackers_wall_safe": "help-ezic-kill-attackers-wall-safe",
    "help_ezic_kill_attackers_wall_destroyed": "help-ezic-kill-attackers-wall-destroyed",
    "wall_destroyed": "wall-destroyed",
    "in_debt": "in-debt",
    "family_dead": "family-dead",
    "turned_over_ezic_docs": "turned-over-ezic-docs",
    "caught_with_ezic_money": "caught-with-ezic-money",
    "killed_innocent": "killed-innocent",
    "tranqed_innocent": "tranqed-innocent",
    "killed_guard": "killed-guard",
    "tranqed_guard": "tranqed-guard",
    "killed_target": "killed-target",
    "tranqed_target": "tranqed-target",
    "stuff_on_walls": "stuff-on-walls",
    "arrested_boss_buddy": "arrested-boss-buddy",
}


@dataclass
class PapersPleaseOptions(PerGameCommonOptions):
    goal: Goal
