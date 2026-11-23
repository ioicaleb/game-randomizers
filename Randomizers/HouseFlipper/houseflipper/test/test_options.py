from . import HouseFlipperTestBase


class TestDefaultOptions(HouseFlipperTestBase):
    """The default options generate and every location is reachable."""


class TestGoalCash(HouseFlipperTestBase):
    options = {"goal": "cash"}


class TestGoalAllStoryMissions(HouseFlipperTestBase):
    options = {"goal": "all_story_missions"}


class TestGoalBuyAllHouses(HouseFlipperTestBase):
    options = {"goal": "buy_all_houses"}
