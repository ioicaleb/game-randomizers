from . import StickOfTruthTestBase


class TestDefaultOptions(StickOfTruthTestBase):
    """The default options generate and every location is reachable."""


class TestGoalSaveSouthPark(StickOfTruthTestBase):
    options = {"goal": "save_south_park"}


class TestGoalWinBackTheStick(StickOfTruthTestBase):
    options = {"goal": "win_back_the_stick"}


class TestGoalDestroyTheSchool(StickOfTruthTestBase):
    options = {"goal": "destroy_the_school"}


class TestGoalRecruitTheGirls(StickOfTruthTestBase):
    options = {"goal": "recruit_the_girls"}
