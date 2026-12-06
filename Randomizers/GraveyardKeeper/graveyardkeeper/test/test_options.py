from . import GraveyardKeeperTestBase


class TestDefaultOptions(GraveyardKeeperTestBase):
    """The default options generate and every location is reachable."""


class TestGoalScholar(GraveyardKeeperTestBase):
    options = {"goal": "scholar"}


class TestGoalDungeonDelver(GraveyardKeeperTestBase):
    options = {"goal": "dungeon_delver"}


class TestGoalStoryEnding(GraveyardKeeperTestBase):
    options = {"goal": "story_ending"}
