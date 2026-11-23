from . import RetroRewindTestBase


class TestDefaultOptions(RetroRewindTestBase):
    """The default options generate and every location is reachable."""


class TestTargetStoreLevel5(RetroRewindTestBase):
    options = {"target_store_level": 5}


class TestTargetStoreLevel15(RetroRewindTestBase):
    options = {"target_store_level": 15}


class TestTargetStoreLevel24(RetroRewindTestBase):
    options = {"target_store_level": 24}
