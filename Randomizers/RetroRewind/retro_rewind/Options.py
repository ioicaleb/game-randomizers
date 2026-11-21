from dataclasses import dataclass
from Options import Range, PerGameCommonOptions


class TargetStoreLevel(Range):
    """Victory Goal: Reach the specified Store Level in Retro Rewind by renting movies, selling concessions, and upgrading your video store."""
    display_name = "Target Store Level"
    range_start = 5
    range_end = 20
    default = 15


@dataclass
class RetroRewindOptions(PerGameCommonOptions):
    target_store_level: TargetStoreLevel
