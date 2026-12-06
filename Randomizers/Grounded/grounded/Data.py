"""Everything the Grounded world, client and mod agree on (see ../DESIGN.md).

mod -> client (ap_events.txt): <slot key> poi <asset> | chip <key item> | ach <achievement>
client -> mod (ap_state.txt):  slot <key> | gate <craft|build> <recipe> | own <craft|build> <recipe> | keep <recipe>
                               | grant <index> <science|molar> <amount> | end
"""

import re
from typing import NamedTuple

GAME = "Grounded"
ITEM_BASE = 20000
LOC_BASE = 10000

# Regions, in the order the logic opens them.
GRASSLANDS, HEDGE, HAZE, POND, ANTHILL, UPPER, FINALE = (
    "Grasslands",
    "Hedge",
    "Haze",
    "Pond",
    "Black Ant Hill",
    "Upper Yard",
    "Story Finale",
)


class ItemData(NamedTuple):
    kind: str  # craft or build
    recipes: tuple[str, ...]
    copies: int  # how many are in the pool
    tiered: bool  # each copy unlocks the next recipe
    progression: bool


AXE, HAMMER, SHOVEL, FLIPPERS, DIVING = (
    "Progressive Axe",
    "Progressive Hammer",
    "Progressive Shovel",
    "Progressive Flippers",
    "Progressive Diving Gear",
)
GAS_MASK, ZIPLINE, LADDER, SMITHING, LADYBUG = (
    "Gas Mask",
    "Zipline Kit",
    "Ladder Kit",
    "Smithing Station",
    "Armor: Ladybug",
)


def _armor(*recipes: str) -> ItemData:
    return ItemData("craft", recipes, 1, False, False)


def _set(name: str) -> ItemData:
    return _armor(f"Head{name}", f"Chest{name}", f"Legs{name}")


# Tier 1 tools stay vanilla, so a new game can always start.
GATED: dict[str, ItemData] = {
    AXE: ItemData("craft", ("AxeTier2", "AxeTier3"), 2, True, True),
    HAMMER: ItemData("craft", ("HammerTier2", "HammerTier3"), 2, True, True),
    FLIPPERS: ItemData("craft", ("Flippers", "Flippers+"), 2, True, True),
    DIVING: ItemData("craft", ("DivingMask", "Rebreather"), 2, True, True),
    GAS_MASK: ItemData("craft", ("GasMask",), 1, False, True),
    ZIPLINE: ItemData("build", ("ZiplineAnchorGround", "Zipline", "ZiplineAnchorWall"), 1, False, True),
    SMITHING: ItemData("build", ("WeaponUpgradeStation",), 1, False, True),
    LADYBUG: ItemData("craft", ("HeadLadybug", "ChestLadybug", "LegsLadybug"), 1, False, True),
    SHOVEL: ItemData("craft", ("Shovel+",), 1, True, False),
    LADDER: ItemData("build", ("Ladder",), 1, False, False),
    "Strider Skates": _armor("StriderSkates"),
    "Armor: Grub": _set("Grub"),
    "Armor: Bee": _set("Bee"),
    "Armor: Spider": _set("Spider"),
    "Armor: Koi": _armor("KoiFishScaleHelmet", "KoiFishScaleChestPlate", "KoiFishScaleLegPlates"),
    "Armor: Black Ant": _set("AntBlack"),
    "Armor: Antlion": _set("Antlion"),
    "Armor: Roly Poly": _set("RolyPoly"),
    "Armor: Fire Ant": _set("AntFire"),
    "Armor: Mantis": _armor("HeadMantis", "ChestMantis", "LegMantis"),
    "Armor: Black Ox": _set("BlackOx"),
    "Armor: Widow": _set("SpiderWidow"),
    "Armor: Moth": _set("Moth"),
    "Armor: Wasp": _set("Wasp"),
    "Arsenal: Mint": _armor("MintMallet", "StaffMint", "KatanaMint", "BattleAxeMint", "GreatswordMint", "GreatAxeMint"),
    "Arsenal: Spicy": _armor("SpicyMallet", "StaffSpicy", "KatanaSpicy", "GreatAxeSpicy", "WarhammerSpicy"),
    "Arsenal: Sour": _armor(
        "SourMallet", "StaffSour", "KatanaSour", "BattleAxeSour", "GreatswordSour", "WarhammerSour"
    ),
    "Arsenal: Ranged": _armor("BowTier2", "CrossbowCrow", "CrossBowBlackOx"),
    "Arsenal: Underwater": _armor("DivingKnife", "HarpoonGun", "TacticalHarpoonGun"),
}

MILK_MOLAR, MOLAR_COPIES = "Milk Molar", 6
SCIENCE: dict[str, int] = {"Raw Science Cache (+500 RS)": 500, "BURG.L Science Grant (+1,500 RS)": 1500}

ITEMS: dict[str, int] = {name: ITEM_BASE + 1 + i for i, name in enumerate(GATED)}
ITEMS[MILK_MOLAR] = ITEM_BASE + 100
for _i, _name in enumerate(SCIENCE):
    ITEMS[_name] = ITEM_BASE + 110 + _i

_POI_REGIONS = (
    (r"Grasslands|MarshBaseball|Shrinkpad|Juicebox_Tropicop|Oak|Can_Chop|4Leaf|RedAnthill", GRASSLANDS),
    (r"Haze|WeedArea", HAZE),
    (r"BottomPond|PondLab|PondPagoda|PondPlantPot", POND),
    (r"Hedge_|Defense_Point_Hedge|Field_Station_Hedge", HEDGE),
    (r"BAH_|Sandbox", ANTHILL),
)
POIS = """POI_4Leaf_Clover POI_Ant_Hill_Abandoned POI_AntHill_Jungle POI_AntHill_Lawnmower POI_Ashtray POI_BAH_Lab
POI_BAH_SandboxEntrance POI_BAH_TrashEntrance POI_Bat POI_Battletoad POI_Bike_Thor POI_BottomPondBackEntry
POI_BottomPondLabEntrance POI_BottomPondTrex POI_BrawnyBoxEntrance POI_Can_CalvoRootBeer POI_Can_Chop
POI_Can_CrushedLaBise POI_Can_FizzamBlueberry POI_Can_FizzamChuberry POI_Can_FizzamPamplemousse POI_Can_Jabby
POI_Can_Welp POI_Cap_Gun POI_Castle_Moldorc_Vista POI_CharcoalHotSpring POI_CootieCatcher POI_CrackedDirt_Glove
POI_Defense_Point_Haze POI_Defense_Point_Hedge POI_Defense_Point_RedAnthill POI_Defense_Point_Sandbox
POI_Defense_Point_Super_Jungle POI_Defense_Point_Super_Lawnmower POI_Defense_Point_Super_MiniHegde
POI_Defense_Point_WesternStep POI_ExposedPipe_Haze POI_ExposedPipe_WeedArea POI_Field_Station_BrickWall
POI_Field_Station_Cave POI_Field_Station_EastSteps POI_Field_Station_Grasslands_Chop_Can
POI_Field_Station_Grasslands_Intro POI_Field_Station_Grasslands_Porch_Branch POI_Field_Station_Grasslands_Rooty_Flood
POI_Field_Station_Haze POI_Field_Station_Hedge POI_Field_Station_JavaMatic POI_Field_Station_Jungle
POI_Field_Station_Junkyard POI_Field_Station_Oak POI_Field_Station_PicnicTable POI_Field_Station_Sandbox
POI_Field_Station_StorageBox POI_Field_Station_Stump POI_Field_Station_Termite_Wood_Pile POI_Field_Station_Trash
POI_Field_Station_Undershed POI_Field_Station_UpperPond POI_FlyingDisc POI_Frankenline POI_GardenGnome POI_Haze_Lab
POI_Hedge_Ascent POI_Hedge_Lab_Destroyed_Entrance POI_Hedge_Lab POI_JavamaticOutPost POI_JavaMatic POI_Juicebox_Apricop
POI_Juicebox_ArmedRaspberry POI_Juicebox_LemonCrime POI_Juicebox_PeachFuzz POI_Juicebox_Tropicop POI_Lawnmower
POI_MarshBaseball POI_MilkCarton POI_MilkMolarBottle POI_Mint_Container POI_MysteriousLab POI_Oak_Lab POI_Picnic_Dungeon
POI_PicnicTable_Cooler POI_PicnicTable_Shovel POI_PondLabDome POI_PondLabExit POI_PondPagoda POI_PondPlantPot
POI_RottedStump POI_Sandbox_LabOutpost POI_SCAB_ShedPorch POI_Shrinkpad POI_ShristyToyCar POI_StumpLab POI_TazTLarge
POI_Trash_CRT POI_Undershed_Entrance POI_Undershed_Lab POI_Undershed_Sinkhole POI_Upperyard_Ascent POI_WaspNest
POI_WeddingRing POI_Wheelbarrow POI_WoodPileEntrance POI_WormHoleContainer POI_YogiSwoleHead POI_YokedGirthHead
POI_YokedGirthPackaging""".split()

CHIPS: dict[str, str] = {
    "TechChip_OakTree": GRASSLANDS,
    "TechChip_AntHill": GRASSLANDS,
    "TechChip_Hedge": HEDGE,
    "TechChip_Super_Hedge": HEDGE,
    "TechChip_Weed": HAZE,
    "TechChip_Super_Weed": HAZE,
    "TechChip_Pond": POND,
    "TechChip_PondOutpost": POND,
    "TechChip_Super_Pond": POND,
    "TechChip_AntHill_Black": ANTHILL,
    "TechChip_Super_AntHill_Black": ANTHILL,
    "TechChip_Flower": UPPER,
    "TechChip_Mint": UPPER,
    "TechChip_PicnicTable": UPPER,
    "TechChip_Woodpile": UPPER,
    "TechChip_UpperAnthill": UPPER,
    "TechChip_Underdeck": UPPER,
    "TechChip_Stump": UPPER,
    "TechChip_Schmector": UPPER,
    "TechChip_StorageBox": UPPER,
}

# achievement -> (check name, region, grindy: only ever holds filler)
ACHIEVEMENTS: dict[str, tuple[str, str, bool]] = {
    "RescueBurgL": ("Rescue BURG.L", GRASSLANDS, False),
    "PurchaseUpgrade": ("Purchase an Upgrade", GRASSLANDS, False),
    "ObtainMutation": ("Obtain a Mutation", GRASSLANDS, False),
    "AnalyzeResources": ("Analyze 15 Resources", GRASSLANDS, False),
    "CookBug": ("Cook a Bug", GRASSLANDS, False),
    "SitInChair": ("Sit in a Chair", GRASSLANDS, False),
    "TakeAPhoto": ("Take a Photo", GRASSLANDS, False),
    "TameABug": ("Tame a Bug", GRASSLANDS, False),
    "MushroomBuilding": ("Build with Mushroom", GRASSLANDS, False),
    "UpgradeTool": ("Upgrade a Tool", GRASSLANDS, False),
    "EquipTier2Armor": ("Equip Tier 2 Armor", GRASSLANDS, False),
    "CraftSplinterArrow": ("Craft a Splinter Arrow", HEDGE, False),
    "DiscoverSites": ("Discover 20 Sites", HEDGE, False),
    "KillWolfSpider": ("Defeat a Wolf Spider", HEDGE, False),
    "HedgeLab": ("Finish the Hedge Lab", HEDGE, False),
    "KillBroodmother": ("Defeat the Hedge Broodmother", HEDGE, False),
    "PlugHazeCanister": ("Seal the Haze Canister", HAZE, False),
    "KillInfectedBroodmother": ("Defeat the Infected Broodmother", HAZE, False),
    "PondLab": ("Finish the Pond Lab", POND, False),
    "BlackAntHillLab": ("Finish the Black Ant Hill Lab", ANTHILL, False),
    "CraftTier3": ("Craft a Tier 3 Item", UPPER, False),
    "Brainpower10": ("Reach Brainpower 10", UPPER, False),
    "DealWithAntQueens": ("Deal with All Three Ant Queens", UPPER, False),
    "KillMantis": ("Defeat the Mantis", UPPER, False),
    "KillWaspQueen": ("Defeat the Wasp Queen", UPPER, False),
    "KillMant": ("Defeat the Mant", UPPER, False),
    "KillDirector": ("Defeat Director Schmector", UPPER, False),
    "FindWendell": ("Find Wendell", FINALE, False),
    "CompleteJavamatic": ("Repair the Javamatic", FINALE, False),
    "CompleteMIXRs": ("Complete the MIX.Rs", FINALE, False),
    "ActivateREMIXR": ("Activate the REMIX.R", FINALE, False),
    "WinGame": ("Finish the Story", FINALE, False),
    "LongBasketballShot": ("Make a Long Basketball Shot", UPPER, True),
    "LongZipline": ("Ride a Long Zipline", UPPER, True),
    "LongArrowKill": ("Land a Long Arrow Kill", UPPER, True),
    "PerfectBlocks": ("Land 10 Perfect Blocks", GRASSLANDS, True),
    "SpendMolars": ("Spend 20 Milk Molars", UPPER, True),
    "ObtainSCABs": ("Obtain 10 SCA.B Schemes", UPPER, True),
    "BeefySmoothies": ("Drink 5 Beefy Smoothies", UPPER, True),
}

BOSSES = ("KillBroodmother", "KillInfectedBroodmother", "KillMantis", "KillWaspQueen", "KillMant", "KillDirector")

# goal option -> (region, achievements that must all be earned)
GOALS: dict[str, tuple[str, tuple[str, ...]]] = {
    "story_ending": (FINALE, ("WinGame",)),
    "hedge_broodmother": (HEDGE, ("KillBroodmother",)),
    "infected_broodmother": (HAZE, ("KillInfectedBroodmother",)),
    "mantis": (UPPER, ("KillMantis",)),
    "wasp_queen": (UPPER, ("KillWaspQueen",)),
    "the_mant": (UPPER, ("KillMant",)),
    "director_schmector": (UPPER, ("KillDirector",)),
    "all_bosses": (FINALE, BOSSES),
    "ant_queens": (UPPER, ("DealWithAntQueens",)),
    "hedge_lab": (HEDGE, ("HedgeLab",)),
    "pond_lab": (POND, ("PondLab",)),
    "black_ant_hill_lab": (ANTHILL, ("BlackAntHillLab",)),
    "haze_canister": (HAZE, ("PlugHazeCanister",)),
}


def _words(raw: str) -> str:
    text = raw.replace("_", " ").replace("MiniHegde", "Mini Hedge")
    return re.sub(r"\s+", " ", re.sub(r"(?<=[a-z])(?=[A-Z])", " ", text)).strip()


def poi_name(asset: str) -> str:
    return f"Discover {_words(asset[len('POI_') :])}"


def poi_region(asset: str) -> str:
    for pattern, region in _POI_REGIONS:
        if re.search(pattern, asset):
            return region
    return UPPER  # anywhere not known to be early is treated as late, which can never make a seed unwinnable


def chip_name(row: str) -> str:
    return f"Tech Chip: {_words(row[len('TechChip_') :])}"


LOCATIONS: dict[str, int] = {}
LOCATION_REGION: dict[str, str] = {}
EVENT_LOCATION: dict[str, str] = {}
for _i, _asset in enumerate(POIS):
    _loc = poi_name(_asset)
    LOCATIONS[_loc] = LOC_BASE + _i
    LOCATION_REGION[_loc] = poi_region(_asset)
    EVENT_LOCATION[f"poi {_asset}"] = _loc
for _i, (_row, _region) in enumerate(CHIPS.items()):
    _loc = chip_name(_row)
    LOCATIONS[_loc] = LOC_BASE + 200 + _i
    LOCATION_REGION[_loc] = _region
    EVENT_LOCATION[f"chip {_row}"] = _loc
for _i, (_ach, (_loc, _region, _)) in enumerate(ACHIEVEMENTS.items()):
    LOCATIONS[_loc] = LOC_BASE + 300 + _i
    LOCATION_REGION[_loc] = _region
    EVENT_LOCATION[f"ach {_ach}"] = _loc
GRINDY = {name for name, _region, grindy in ACHIEVEMENTS.values() if grindy}
