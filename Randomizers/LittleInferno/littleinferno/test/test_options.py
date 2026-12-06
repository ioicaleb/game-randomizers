from . import LittleInfernoTestBase


class TestDefaultOptions(LittleInfernoTestBase):
    """The default options generate and every location is reachable."""


class TestGoalAll7Catalogs(LittleInfernoTestBase):
    options = {"goal": "all_7_catalogs"}


class TestGoalAllCombos(LittleInfernoTestBase):
    options = {"goal": "all_combos"}


class TestGoalBurnAllItems(LittleInfernoTestBase):
    options = {"goal": "burn_all_items"}


class TestGoalEndOfGame(LittleInfernoTestBase):
    options = {"goal": "end_of_game"}
