from . import GraveyardKeeperTestBase


class TestBranchLogic(GraveyardKeeperTestBase):
    def test_start_branches_are_open(self) -> None:
        self.assertTrue(self.can_reach_location("Tech: Iron"))
        self.assertTrue(self.can_reach_location("Tech: Primitive forging"))

    def test_branch_item_opens_its_techs(self) -> None:
        self.assertFalse(self.can_reach_location("Tech: Faith"))
        self.collect_by_name("Tech Branch: Faith & Graves")
        self.assertTrue(self.can_reach_location("Tech: Faith"))

    def test_dungeon_needs_alchemy(self) -> None:
        self.assertFalse(self.can_reach_location("Dungeon Floor 1 Cleared"))
        self.collect_by_name("Tech Branch: Morgue & Alchemy")
        self.assertTrue(self.can_reach_location("Dungeon Floor 1 Cleared"))

    def test_story_ending_needs_every_branch(self) -> None:
        self.collect_by_name([f"Tech Branch: {b}" for b in ("Morgue & Alchemy", "Faith & Graves", "Science & Writing",
                                                            "Farming & Gathering", "Cooking")])
        self.assertBeatable(False)
        self.collect_by_name("Tech Branch: Souls")
        self.assertBeatable(True)


class TestDlcTechs(GraveyardKeeperTestBase):
    options = {"breaking_dead_techs": True, "game_of_crone_techs": True}
