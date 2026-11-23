from . import GroundedTestBase


class TestDefaultOptions(GroundedTestBase):
    """The default options generate and every location is reachable."""


class TestVictoryGoalStandard(GroundedTestBase):
    options = {"victory_goal": "standard"}
