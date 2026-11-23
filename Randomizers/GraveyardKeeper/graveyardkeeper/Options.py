from dataclasses import dataclass

from Options import Choice, PerGameCommonOptions, Range, Toggle


class Goal(Choice):
    """What you have to do to finish.
    - Scholar: own the Tech Count Goal number of techs (bought or given by the story).
    - Dungeon Delver: clear dungeon floor 15.
    - Story Ending: finish the main story and see the ending credits."""

    display_name = "Goal"
    option_scholar = 0
    option_dungeon_delver = 1
    option_story_ending = 2
    default = 2


class TechCountGoal(Range):
    """How many techs you need for the Scholar goal. Only techs that are checks in your seed count."""

    display_name = "Tech Count Goal"
    range_start = 20
    range_end = 120
    default = 60


class BreakingDeadTechs(Toggle):
    """Include the techs from the Breaking Dead DLC (zombie workers) as checks. Needs that DLC."""

    display_name = "Breaking Dead Techs"
    default = 0


class GameOfCroneTechs(Toggle):
    """Include the techs from the Game of Crone DLC (refugee camp) as checks. Needs that DLC."""

    display_name = "Game of Crone Techs"
    default = 0


@dataclass
class GraveyardKeeperOptions(PerGameCommonOptions):
    goal: Goal
    tech_count_goal: TechCountGoal
    breaking_dead_techs: BreakingDeadTechs
    game_of_crone_techs: GameOfCroneTechs
