from . import PiratesTestBase


class TestDefaultOptions(PiratesTestBase):
    """The default goal generates and every location can be reached."""

    def test_easy_checks_open_from_start(self) -> None:
        for name in ("Spanish Captain", "English Colonel", "Defeat Jack Rackham", "Henry Morgan's Treasure",
                     "Relative Rescued 1", "Lost City Found 2"):
            self.assertTrue(self.can_reach_location(name), name)

    def test_duke_needs_gear(self) -> None:
        self.assertFalse(self.can_reach_location("French Duke"))
        self.collect_by_name(["Gunner", "Bronze Cannon", "Chain Shot", "Grape Shot"])
        self.assertFalse(self.can_reach_location("French Duke"))
        self.collect_by_name(["Progressive Swords", "Progressive Swords", "Progressive Pistol"])
        self.assertTrue(self.can_reach_location("French Duke"))

    def test_strongest_pirate_needs_gear(self) -> None:
        self.assertFalse(self.can_reach_location("Defeat Henry Morgan"))
        self.collect_by_name(["Progressive Swords", "Progressive Swords", "Progressive Armor", "Progressive Armor",
                              "Gunner", "Bronze Cannon", "Navigator", "Copper Plating", "Cotton Sails"])
        self.assertTrue(self.can_reach_location("Defeat Henry Morgan"))

    def test_family_goal_needs_sailing(self) -> None:
        self.assertBeatable(False)
        self.collect_by_name(["Navigator", "Cotton Sails"])
        self.assertBeatable(True)


    def test_third_heart_needs_dancing_shoes(self) -> None:
        self.assertTrue(self.can_reach_location("Romance: 2 Hearts"))
        self.assertFalse(self.can_reach_location("Romance: 3 Hearts"))
        self.collect_by_name("Progressive Dancing Shoes")
        self.assertTrue(self.can_reach_location("Romance: 3 Hearts"))


class TestFamousPiratesGoal(PiratesTestBase):
    options = {"goal": "famous_pirates", "famous_pirates_required": 3}

    def test_three_easiest_are_free(self) -> None:
        self.assertBeatable(True)


class TestAllFamousPirates(PiratesTestBase):
    options = {"goal": "famous_pirates", "famous_pirates_required": 9}


class TestDukeGoal(PiratesTestBase):
    options = {"goal": "duke", "keep_game_finds": True}

    def test_duke_goal_needs_gear(self) -> None:
        self.assertBeatable(False)
