from . import PapersPleaseTestBase


class TestDefaultOptions(PapersPleaseTestBase):
    """The default options generate and every location is reachable."""


class TestGoalGloryToArstotzka(PapersPleaseTestBase):
    options = {"goal": "glory_to_arstotzka"}


class TestGoalEscape(PapersPleaseTestBase):
    options = {"goal": "escape"}


class TestGoalAllTokens(PapersPleaseTestBase):
    options = {"goal": "all_tokens"}
