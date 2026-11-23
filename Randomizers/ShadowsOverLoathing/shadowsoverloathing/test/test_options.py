from . import ShadowsOverLoathingTestBase


class TestDefaultOptions(ShadowsOverLoathingTestBase):
    """The default options generate and every location is reachable."""


class TestVictoryGoalReachDay3(ShadowsOverLoathingTestBase):
    options = {"victory_goal": "reach_day_3"}


class TestVictoryGoalReachDay5(ShadowsOverLoathingTestBase):
    options = {"victory_goal": "reach_day_5"}


class TestVictoryGoalCredits(ShadowsOverLoathingTestBase):
    options = {"victory_goal": "credits"}
