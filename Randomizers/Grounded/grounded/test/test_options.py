from ..Data import AXE, DIVING, FLIPPERS, GAS_MASK, HAMMER, ZIPLINE
from . import GroundedTestBase


class TestDefaultOptions(GroundedTestBase):
    """The story ending needs the tools for every area."""

    def test_finale_needs_tools(self) -> None:
        location = "Finish the Story"
        needed = [AXE, HAMMER, ZIPLINE, GAS_MASK, FLIPPERS, DIVING]
        self.assertFalse(self.can_reach_location(location))
        for name in needed[:-1]:
            self.collect_by_name(name)
            self.assertFalse(self.can_reach_location(location))
        self.collect_by_name(needed[-1])
        self.assertTrue(self.can_reach_location(location))


class TestHedgeBroodmother(GroundedTestBase):
    options = {"victory_goal": "hedge_broodmother"}


class TestInfectedBroodmother(GroundedTestBase):
    options = {"victory_goal": "infected_broodmother"}


class TestMantis(GroundedTestBase):
    options = {"victory_goal": "mantis"}


class TestWaspQueen(GroundedTestBase):
    options = {"victory_goal": "wasp_queen"}


class TestMant(GroundedTestBase):
    options = {"victory_goal": "the_mant"}


class TestDirector(GroundedTestBase):
    options = {"victory_goal": "director_schmector"}


class TestAllBosses(GroundedTestBase):
    options = {"victory_goal": "all_bosses"}


class TestAntQueens(GroundedTestBase):
    options = {"victory_goal": "ant_queens"}


class TestHedgeLab(GroundedTestBase):
    options = {"victory_goal": "hedge_lab"}


class TestPondLab(GroundedTestBase):
    options = {"victory_goal": "pond_lab"}


class TestBlackAntHillLab(GroundedTestBase):
    options = {"victory_goal": "black_ant_hill_lab"}


class TestHazeCanister(GroundedTestBase):
    options = {"victory_goal": "haze_canister"}
