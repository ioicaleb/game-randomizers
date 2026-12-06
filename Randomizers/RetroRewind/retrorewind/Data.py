"""Everything the Retro Rewind world, client and mod agree on. Values come from the UE4SS dump and the probe mod
(see ../DESIGN.md). Catalogue levels are the game's own "unlock at level" numbers.

The mod and the client talk in plain words, not Archipelago ids:
  mod -> client (events):  level <n> | quest <QuestClass> | expansion <id> | buy <group key> | goal
  client -> mod (state):   genre <n> | game_genre <n> | product <Class> | countertop <system n> | upgrade <key> <tier>
                           grant <index> cash <pennies> | grant <index> xp <amount> | option <key> <value>
"""

from typing import NamedTuple

GAME = "Retro Rewind"
ITEM_BASE = 20000
LOC_BASE = 10000
MAX_LEVEL = 24  # displayed level; the game stores it as 0..23

# ---- movie and video-game genres (Movie_Genre_Tags / VideoGame_Genre_Tags values) ----
START_GENRE = 5  # Horror: always unlocked, so there is something to rent on day one
MOVIE_GENRES = {  # item name -> enum value
    "Action Movies": 1,
    "Comedy Movies": 3,
    "Drama Movies": 4,
    "Science Fiction Movies": 6,
    "Fantasy Movies": 7,
    "Romance Movies": 10,
    "Kid Movies": 12,
    "Police Movies": 14,
    "Adult Movies": 16,
    "Western Movies": 17,
    "Xmas Movies": 18,
}
GAME_GENRES = {"Super Tenko Games": 1, "Saga Origin Games": 2}


class Group(NamedTuple):
    classes: tuple  # catalogue product classes this item unlocks
    level: int  # vanilla unlock level (used to estimate when you can afford it)
    progression: bool


# ---- catalogue products, grouped into items. Each group is also a "Buy" check. ----
SHELVES = {
    "Standard Movie Shelves": Group(
        ("Shelf_Movie_4Row_02_C", "Shelf_Movie_5Row_02_C", "Shelf_Movie_6Row_02_C"), 1, True
    ),
    "New Releases Movie Shelves": Group(
        ("Shelf_NewMovie_4Row_02_C", "Shelf_NewMovie_5Row_02_C", "Shelf_NewMovie_6Row_02_C"), 1, True
    ),
    "Dense Movie Shelves": Group(
        ("Shelf_Movie_Hi-Density_4Row_02_C", "Shelf_Movie_Hi-Density_5Row_02_C", "Shelf_Movie_Hi-Density_6Row_02_C"),
        5,
        True,
    ),
    "Movie Display Cases": Group(
        (
            "Shelf_Movie-Display_4Row_01_C",
            "Shelf_Movie-Display_5Row_01_C",
            "Shelf_Movie-Display_6Row_01_C",
            "Shelf_Movie-Display_WallMounted_01_C",
        ),
        6,
        False,
    ),
    "Movie Display Furniture": Group(
        ("Shelf_Movie-Shelf_MovieDisplay_Cabinet_01_C", "Shelf_Movie-Shelf_MovieDisplay_Unit_01_C"), 10, False
    ),
    "Thin Game Shelves": Group(("Shelf_Game_5Row_01_C", "Shelf_Game_6Row_01_C", "Shelf_Game_7Row_01_C"), 9, True),
    "Standard Game Shelves": Group(("Shelf_Game_5Row_02_C", "Shelf_Game_6Row_02_C", "Shelf_Game_7Row_02_C"), 9, True),
    "New Releases Game Shelves": Group(
        ("Shelf_New-Game_5Row_02_C", "Shelf_New-Game_6Row_02_C", "Shelf_New-Game_7Row_02_C"), 9, False
    ),
    "Game Display Units": Group(("Shelf_Game-Shelf_Display_01_C", "Shelf_Game-Shelf_Display_02_C"), 9, False),
}
EQUIPMENT = {
    "Snack Shelf": Group(("SnackShelf_Shelf_A_01_C",), 4, True),
    "Television": Group(("BP_Television_Cart_C",), 5, False),
    "Clearance Bin": Group(("ClearanceBin_Base_C",), 10, True),
    "Refrigerator": Group(("Fridge_Base_C",), 14, True),
    "Candy Dispensers": Group(("CandyDispense_01_C",), 16, True),
    "Arcade: Maze Munch": Group(("Arcade_A_C",), 18, False),
    "Arcade: Orc Invaders": Group(("Arcade_B_C",), 18, False),
    "Arcade: Rampant Rage": Group(("Arcade_C_C",), 18, False),
    "VHS Player": Group(("VHSPlayer_C",), 21, False),
    "Video Console: Saga Origin": Group(("SagaOrigin_C",), 21, False),
    "Video Console: Super Tenko": Group(("SuperTenko_C",), 21, False),
    "Toy Shelf": Group(("ToysShelf_Base_C",), 22, True),
    "Pinball Machine": Group(("Pinball-Machine_A_C",), 23, False),
    "Packaged Concession Shelf": Group(("ConcessionsShelf_Base_C",), 24, True),
}
DECOR = {
    "Sci-Fi Decor": Group(("Deco_SCIFI_UFO_C", "Deco_Rocket_C"), 3, False),
    "Halloween Decor": Group(("Deco_Halloween_Jack_C", "Deco_Horror_Coffin_A_C"), 5, False),
    "Party Decor": Group(
        (
            "Deco_Balloon_Color_C",
            "Deco_Balloon_Heart_C",
            "Deco_Balloon_Smiley_C",
            "Deco_LightBall_Ball_A_01_C",
            "Deco_LightBall_Ball_A_02_C",
        ),
        6,
        False,
    ),
    "Neon Signs": Group(("SignNeon_Big_C", "SignNeon_Small_C", "SignNeon_VideoGame_C"), 6, False),
    "Store Signage": Group(("CeillingSign_C", "Deco_CeilingPromoBanner_BASE_C", "Deco_SignGame_BASE_C"), 7, False),
    "Lounge Furniture": Group(("Couch_C", "Deco_Rug_BASE_C", "Deco_Rug_Game_C"), 7, False),
    "Wall Art": Group(
        ("Deco_3DWallArt_A_01_C", "Deco_3DWallArt_B_01_C", "Deco_3DWallArt_C_01_C", "Deco_VHSCollection_C"), 8, False
    ),
    "Christmas Decor": Group(("Deco_xMas_Gifts_C", "Deco_xMas_NutCracker_C"), 9, False),
    "Video Game Decor": Group(
        ("Deco_ControlerFrame_Tenko_C", "Deco_ControlerFrame_Saga_C", "PosterFrame-VG_Base_C"), 9, False
    ),
    "Medieval Decor": Group(
        ("Deco_Medieval_Armor_A_01_C", "Deco_Medieval_Flag_A_01_C", "Deco_Medieval_SwordShield_C"), 11, False
    ),
    "Ceiling Fans": Group(
        ("Deco_CeilingFan_Colors_C", "Deco_CeilingFan_Neon_C", "Deco_CeilingFan_Wood_C", "Deco_CeilingFan_Rocket_C"),
        13,
        False,
    ),
    "Cinema Decor": Group(
        (
            "Deco_Camera_C",
            "Deco_FilmWheel_C",
            "Deco_TheatreMask_C",
            "Deco_Light-Cinema_C",
            "Deco_Ceilling-Light_Color_A_01_C",
        ),
        15,
        False,
    ),
    "Odds and Ends": Group(("Deco_Skateboard_Base_C", "Deco_Western_Cactus_A_C", "Deco_Robot_BASE_C"), 14, False),
}
# always unlocked: the starting shelf, posters, door mat and customizable sign
FREE_CLASSES = (
    "Shelf_Movie_4Row_01_C",
    "Shelf_Movie_5Row_01_C",
    "Shelf_Movie_6Row_01_C",
    "PosterFrame_C",
    "PosterFrame_Small_C",
    "PosterFrame_Standing_C",
    "Deco_DoorMat_BASE_C",
    "TextSign_C",
)

# counter machines (UI_Catalogue_CounterTop, keyed by Unlock_GameplaySystem value)
COUNTERTOPS = {
    "Slush Machine": (2, 2, True),
    "Popcorn Machine": (3, 8, True),
    "Cotton Candy Machine": (4, 12, True),
    "Sidewalk Sign": (16, 10, False),
    "Repair Desk": (15, 12, False),
    "System Rentals": (20, 21, True),
}  # name -> (system value, vanilla level, progression)

PRODUCT_GROUPS = {**SHELVES, **EQUIPMENT, **DECOR}

# ---- upgrades (name -> (mod key, copies)). Names are movie puns; see DESIGN.md. ----
UPGRADES = {
    "Armageddon More Tapes": ("carry", 3),
    "Catch Me If You Can": ("speed", 3),
    "Keep the Change, Ya Filthy Animal": ("auto_change", 1),
    "Be Kind, Auto-Rewind": ("auto_rewind", 1),
    "Total Rewind": ("fast_rewind", 3),
    "Save the Last Tape": ("auto_reserve", 1),
    "They Rent": ("traffic", 3),
    # "Fee Willy": ("fees", 3),   # left out until we find where fees are priced (see DESIGN.md)
    "A Few Good Deals": ("alley_discount", 2),
    "Lock, Stock and Two Rare Tapes": ("alley_rare", 1),
    "The Unrentables": ("alley_rare", 1),
    "Uncut Tapes": ("alley_rare", 1),
    "Rarefellas": ("alley_rare", 1),
}

# ---- filler: cash in pennies, XP ----
CASH = {
    "Mo' Money": 5000,
    "The Sixth Cents": 10000,
    "The Italian Job Offer": 25000,
    "The Thomas Crown Deposit": 50000,
    "Show Me the Money!": 100000,
    "Pay Dirt Harry": 250000,
}
CASH_WEIGHTS = {
    "Mo' Money": 6,
    "The Sixth Cents": 6,
    "The Italian Job Offer": 5,
    "The Thomas Crown Deposit": 3,
    "Show Me the Money!": 2,
    "Pay Dirt Harry": 1,
}
XP_ITEM, XP_AMOUNT = "Experience Point Break", 400

# ---- item ids ----
ITEMS: dict[str, int] = {}
for i, n in enumerate(MOVIE_GENRES):
    ITEMS[n] = ITEM_BASE + 1 + i  # 20001..
for i, n in enumerate(GAME_GENRES):
    ITEMS[n] = ITEM_BASE + 30 + i  # 20030..
for i, n in enumerate(PRODUCT_GROUPS):
    ITEMS[n] = ITEM_BASE + 100 + i  # 20100..
for i, n in enumerate(COUNTERTOPS):
    ITEMS[n] = ITEM_BASE + 200 + i  # 20200..
for i, n in enumerate(UPGRADES):
    ITEMS[n] = ITEM_BASE + 300 + i  # 20300..
for i, n in enumerate(CASH):
    ITEMS[n] = ITEM_BASE + 400 + i  # 20400..
ITEMS[XP_ITEM] = ITEM_BASE + 450

# ---- locations ----
QUESTS = [  # (quest class, check name) in tutorial order
    ("Quest_MovePlayer_C", "Tutorial: Find Your Feet"),
    ("Quest_AccessCatalogue_C", "Tutorial: Open the Catalogue"),
    ("Quest_BuyShelves_C", "Tutorial: Buy Shelves"),
    ("Quest_PickUpShelves_C", "Tutorial: Pick Up the Shelves"),
    ("Quest_PlaceShelves_C", "Tutorial: Place the Shelves"),
    ("Quest_AccessComputer_C", "Tutorial: Use the Computer"),
    ("Quest_BuyMovies_C", "Tutorial: Order Movies"),
    ("Quest_PickUpMovies_C", "Tutorial: Pick Up the Movies"),
    ("Quest_StockMoviesInShelves_C", "Tutorial: Stock the Shelves"),
    ("Quest_SaveGame_C", "Tutorial: Save the Game"),
    ("Quest_AccessNameStore_C", "Tutorial: Name Your Store"),
    ("Quest_OpenSign_C", "Tutorial: Open for Business"),
    ("Quest_AccessFlyers_C", "Tutorial: Hand Out Flyers"),
    ("Quest_CheckOut-ServeCustomers_C", "Tutorial: Serve Customers"),
    ("Quest_AccessCalendar_C", "Tutorial: Check the Calendar"),
    ("Quest_AccessReturn_C", "Tutorial: Check the Returns"),
    ("Quest_ReturnBox-ScanReturnMovies_C", "Tutorial: Scan Returns"),
    ("Quest_Stock-ReservedMovies_C", "Tutorial: Stock Reserved Movies"),
    ("Quest_OpenSign-Day2_C", "Tutorial: Open on Day Two"),
    ("Quest_Access-Telephone_C", "Tutorial: Answer the Phone"),
    ("Quest_NewRelease_BuyMovie_C", "Tutorial: Order a New Release"),
    ("Quest_ReturnBox-ScanReturnMovie_Late_C", "Tutorial: Scan a Late Return"),
    ("Quest_EndTutorial-Basic_C", "Tutorial: Finish the Basics"),
    ("Quest_GoToBlackMarket_C", "Tutorial: Visit the Back Alley"),
]
EXPANSIONS = {  # expansion id -> (price in dollars, rough level when affordable)
    "A": (1250, 6),
    "B": (1000, 5),
    "C": (2500, 10),
    "D": (1500, 7),
    "E": (1500, 7),
    "F": (750, 4),
    "G": (2000, 9),
    "Extra Storage": (3000, 12),
}

LOCATIONS: dict[str, int] = {}
for n in range(1, MAX_LEVEL + 1):
    LOCATIONS[f"Reach Store Level {n}"] = LOC_BASE + n  # 10001..
for i, (_, name) in enumerate(QUESTS):
    LOCATIONS[name] = LOC_BASE + 100 + i  # 10100..
for i, e in enumerate(EXPANSIONS):
    LOCATIONS[f"Store Expansion {e}"] = LOC_BASE + 200 + i  # 10200..
for i, n in enumerate(PRODUCT_GROUPS):
    LOCATIONS[f"Buy: {n}"] = LOC_BASE + 300 + i  # 10300..
for i, n in enumerate(COUNTERTOPS):
    LOCATIONS[f"Buy: {n}"] = LOC_BASE + 400 + i  # 10400..

# event words the mod sends -> location name
EVENT_TO_LOCATION: dict[str, str] = {}
for n in range(1, MAX_LEVEL + 1):
    EVENT_TO_LOCATION[f"level {n}"] = f"Reach Store Level {n}"
for cls, name in QUESTS:
    EVENT_TO_LOCATION[f"quest {cls}"] = name
for e in EXPANSIONS:
    EVENT_TO_LOCATION[f"expansion {e}"] = f"Store Expansion {e}"
for n, g in PRODUCT_GROUPS.items():
    for cls in g.classes:
        EVENT_TO_LOCATION[f"buy {cls}"] = f"Buy: {n}"
for n, (system, _, _) in COUNTERTOPS.items():
    EVENT_TO_LOCATION[f"buy countertop {system}"] = f"Buy: {n}"


def genres_needed(level: int) -> int:
    """How many movie genres (counting Horror) logic expects before a store level: one more every 3 levels."""
    return 1 + level // 3
