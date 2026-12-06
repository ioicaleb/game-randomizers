;(function () {
    "use strict";
    // ---------------------------------------------------------------------------------------------
    // Game Dev Tycoon <-> Archipelago client.
    // Everything this mod needs lives in this one file: the mod loader only loads package.json "main".
    // ITEM_NAMES and LOCATION_IDS are rewritten from gamedevtycoon/Items.py and gamedevtycoon/Locations.py by ../build.py,
    // so the two sides can't drift apart. Don't edit those two lines by hand.
    // ---------------------------------------------------------------------------------------------
    var ITEM_NAMES = {"20000": "Genre: Action", "20001": "Genre: RPG", "20002": "Genre: Simulation", "20003": "Genre: Strategy", "20004": "Genre: Casual", "20005": "Genre: Adventure", "20010": "Topic: Sports", "20011": "Topic: Military", "20012": "Topic: Medieval", "20013": "Topic: Space", "20014": "Topic: Racing", "20015": "Topic: Fantasy", "20016": "Topic: Pirate", "20017": "Topic: Sci-Fi", "20018": "Topic: Airplane", "20019": "Topic: Dungeon", "20020": "Topic: Martial Arts", "20021": "Topic: History", "20022": "Topic: Horror", "20023": "Topic: Business", "20024": "Topic: Transport", "20025": "Topic: Comedy", "20026": "Topic: Ninja", "20027": "Topic: Romance", "20028": "Topic: Movies", "20029": "Topic: Spy", "20030": "Topic: Detective", "20031": "Topic: Cyberpunk", "20032": "Topic: UFO", "20033": "Topic: Hospital", "20034": "Topic: Evolution", "20035": "Topic: Time Travel", "20036": "Topic: Life", "20037": "Topic: Virtual Pet", "20038": "Topic: Vocabulary", "20039": "Topic: Hunting", "20040": "Topic: Law", "20041": "Topic: Game Dev", "20042": "Topic: City", "20043": "Topic: School", "20044": "Topic: Fashion", "20045": "Topic: Zombies", "20046": "Topic: Hacking", "20047": "Topic: Government", "20048": "Topic: Prison", "20049": "Topic: Surgery", "20050": "Topic: Rhythm", "20051": "Topic: Superheroes", "20052": "Topic: Post Apocalyptic", "20053": "Topic: Alternate History", "20054": "Topic: Vampire", "20055": "Topic: Werewolf", "20056": "Topic: Aliens", "20057": "Topic: Wild West", "20058": "Topic: Cooking", "20059": "Topic: Farming", "20060": "Topic: Crime", "20061": "Topic: Disasters", "20062": "Topic: Assassin", "20063": "Topic: Thief", "20064": "Topic: Colonization", "20065": "Topic: Construction", "20066": "Topic: Mythology", "20067": "Topic: Abstract", "20068": "Topic: Mad Science", "20069": "Topic: Extreme Sports", "20070": "Topic: Dystopian", "20071": "Topic: Expedition", "20072": "Topic: Technology", "20073": "Topic: Mystery", "20074": "Topic: Music", "20075": "Topic: Dance", "20100": "Platform: TES", "20101": "Platform: Master V", "20102": "Platform: Gameling", "20103": "Platform: Vena Gear", "20104": "Platform: Vena Oasis", "20105": "Platform: Super TES", "20106": "Platform: PlaySystem", "20107": "Platform: TES 64", "20108": "Platform: Dreamvast", "20109": "Platform: PlaySystem 2", "20110": "Platform: mBox", "20111": "Platform: Game Sphere", "20112": "Platform: GS", "20113": "Platform: PPS", "20114": "Platform: mBox 360", "20115": "Platform: PlaySystem 3", "20116": "Platform: Nuu", "20117": "Platform: grPhone", "20118": "Platform: grPad", "20119": "Platform: mPad", "20120": "Platform: Wuu", "20121": "Platform: OYA", "20122": "Platform: mBox One", "20123": "Platform: PlaySystem 4", "20124": "Platform: Swap", "20125": "Platform: mBox Next", "20126": "Platform: PlaySystem 5", "20130": "Business: Target Audience", "20131": "Business: Marketing", "20132": "Business: Sequels", "20133": "Business: Multi-Genre", "20134": "Business: Multi-Platform", "20135": "Business: Expansion Packs", "20140": "Progressive Game Size", "20150": "Progressive Office Upgrade", "20151": "Progressive Staff License", "20160": "Investor Cash Grant (+$250K)", "20161": "Research Bundle (+25 RP)", "20162": "Hype Campaign (+50 Hype)", "20163": "Staff Design Training (+100 Design)", "20164": "Staff Tech Workshop (+100 Tech)", "20165": "Staff Speed Bootcamp (+100 Speed)", "20166": "Staff Research Seminar (+100 Research)", "20200": "2D Graphics V2", "20201": "2D Graphics V3", "20202": "3D Graphics V1", "20203": "3D Graphics V2", "20204": "3D Graphics V3", "20205": "3D Graphics V4", "20206": "3D Graphics V5", "20207": "Mono Sound", "20208": "Stereo Sound", "20209": "Surround Sound", "20210": "Soundtrack", "20211": "Savegame", "20212": "Simple Cutscenes", "20213": "Advanced Cutscenes", "20214": "Full Motion Video", "20215": "Simple A.I.", "20216": "A.I. Companions", "20217": "Self-learning A.I.", "20218": "Linear Story", "20219": "Branching Story", "20220": "Open World", "20221": "Basic Physics", "20222": "Advanced Physics", "20223": "Multiplayer", "20224": "Online Play", "20225": "Cooperative Play", "20226": "Day/Night Cycle", "20227": "Realistic Weather", "20228": "Mod Support", "20229": "Visorius VR Support", "20400": "Retire Platform: TES", "20401": "Retire Platform: Master V", "20402": "Retire Platform: Gameling", "20403": "Retire Platform: Vena Gear", "20404": "Retire Platform: Vena Oasis", "20405": "Retire Platform: Super TES", "20406": "Retire Platform: PlaySystem", "20407": "Retire Platform: TES 64", "20408": "Retire Platform: Dreamvast", "20409": "Retire Platform: PlaySystem 2", "20410": "Retire Platform: mBox", "20411": "Retire Platform: Game Sphere", "20412": "Retire Platform: GS", "20413": "Retire Platform: PPS", "20414": "Retire Platform: mBox 360", "20415": "Retire Platform: PlaySystem 3", "20416": "Retire Platform: Nuu", "20417": "Retire Platform: grPhone", "20418": "Retire Platform: grPad", "20419": "Retire Platform: mPad", "20420": "Retire Platform: Wuu", "20421": "Retire Platform: OYA", "20422": "Retire Platform: mBox One", "20423": "Retire Platform: PlaySystem 4", "20424": "Retire Platform: Swap", "20425": "Retire Platform: mBox Next", "20426": "Retire Platform: PlaySystem 5", "20500": "Modded Topic 1", "20501": "Modded Topic 2", "20502": "Modded Topic 3", "20503": "Modded Topic 4", "20504": "Modded Topic 5", "20505": "Modded Topic 6", "20506": "Modded Topic 7", "20507": "Modded Topic 8", "20508": "Modded Topic 9", "20509": "Modded Topic 10", "20510": "Modded Topic 11", "20511": "Modded Topic 12", "20512": "Modded Topic 13", "20513": "Modded Topic 14", "20514": "Modded Topic 15", "20515": "Modded Topic 16", "20516": "Modded Topic 17", "20517": "Modded Topic 18", "20518": "Modded Topic 19", "20519": "Modded Topic 20", "20520": "Modded Topic 21", "20521": "Modded Topic 22", "20522": "Modded Topic 23", "20523": "Modded Topic 24", "20524": "Modded Topic 25", "20525": "Modded Topic 26", "20526": "Modded Topic 27", "20527": "Modded Topic 28", "20528": "Modded Topic 29", "20529": "Modded Topic 30", "20530": "Modded Platform 1", "20531": "Modded Platform 2", "20532": "Modded Platform 3", "20533": "Modded Platform 4", "20534": "Modded Platform 5", "20535": "Modded Platform 6", "20536": "Modded Platform 7", "20537": "Modded Platform 8", "20538": "Modded Platform 9", "20539": "Modded Platform 10", "20540": "Modded Platform 11", "20541": "Modded Platform 12", "20542": "Modded Platform 13", "20543": "Modded Platform 14", "20544": "Modded Platform 15", "20545": "Modded Genre 1", "20546": "Modded Genre 2", "20547": "Modded Genre 3", "20548": "Modded Genre 4", "20549": "Modded Genre 5", "20550": "Modded Genre 6", "20551": "Modded Genre 7", "20552": "Modded Genre 8", "20553": "Modded Genre 9", "20554": "Modded Genre 10", "20555": "Modded Feature 1", "20556": "Modded Feature 2", "20557": "Modded Feature 3", "20558": "Modded Feature 4", "20559": "Modded Feature 5", "20560": "Modded Feature 6", "20561": "Modded Feature 7", "20562": "Modded Feature 8", "20563": "Modded Feature 9", "20564": "Modded Feature 10", "20565": "Modded Feature 11", "20566": "Modded Feature 12", "20567": "Modded Feature 13", "20568": "Modded Feature 14", "20569": "Modded Feature 15", "20570": "Modded Feature 16", "20571": "Modded Feature 17", "20572": "Modded Feature 18", "20573": "Modded Feature 19", "20574": "Modded Feature 20", "20575": "Modded Feature 21", "20576": "Modded Feature 22", "20577": "Modded Feature 23", "20578": "Modded Feature 24", "20579": "Modded Feature 25", "20580": "Modded Feature 26", "20581": "Modded Feature 27", "20582": "Modded Feature 28", "20583": "Modded Feature 29", "20584": "Modded Feature 30", "20585": "Modded Event 1", "20586": "Modded Event 2", "20587": "Modded Event 3", "20588": "Modded Event 4", "20589": "Modded Event 5", "20590": "Modded Event 6", "20591": "Modded Event 7", "20592": "Modded Event 8", "20593": "Modded Event 9", "20594": "Modded Event 10", "20595": "Modded Event 11", "20596": "Modded Event 12", "20597": "Modded Event 13", "20598": "Modded Event 14", "20599": "Modded Event 15", "20600": "Modded Event 16", "20601": "Modded Event 17", "20602": "Modded Event 18", "20603": "Modded Event 19", "20604": "Modded Event 20", "20605": "Modded Event 21", "20606": "Modded Event 22", "20607": "Modded Event 23", "20608": "Modded Event 24", "20609": "Modded Event 25", "20610": "Modded Event 26", "20611": "Modded Event 27", "20612": "Modded Event 28", "20613": "Modded Event 29", "20614": "Modded Event 30", "20620": "Event: Red Barrels", "20621": "Event: Nigerian Prince Scam", "20622": "Event: Magazine Interview", "20623": "Event: Fan Game Infringement", "20624": "Event: Patent Troll Lawsuit", "20625": "Event: Industrial Sabotage", "20626": "Event: Hobby Computer Club", "20627": "Event: Coding Contest", "20628": "Event: Women in Tech", "20629": "Event: Security Upgrade", "20630": "Event: Solar Power Initiative", "20631": "Event: Air Conditioning"};
    var LOCATION_IDS = [10001, 10002, 10003, 10004, 10005, 10006, 10007, 10008, 10009, 10010, 10011, 10012, 10013, 10101, 10102, 10103, 10104, 10105, 10106, 10107, 10108, 10109, 10110, 10201, 10202, 10203, 10204, 10205, 10206, 10207, 10400, 10401, 10402, 10403, 10404, 10405, 10406, 10407, 10408, 10409, 10410, 10411, 10412, 10413, 10414, 10415, 10416, 10417, 10418, 10419, 10420, 10421, 10422, 10423, 10424, 10425, 10426, 10427, 10428, 10429, 10500, 10501, 10502, 10503, 10504, 10505, 10506, 10507, 10508, 10509, 10510, 10511, 10512, 10513, 10514, 10515, 10516, 10517, 10518, 10519, 10520, 10521, 10522, 10523, 10524, 10525, 10526, 10527, 10528, 10529, 10530, 10531, 10532, 10533, 10534, 10535, 10536, 10537, 10538, 10539, 10540, 10541, 10542, 10543, 10544, 10545, 10546, 10547, 10548, 10549, 10550, 10551, 10552, 10553, 10554, 10555, 10556, 10557, 10558, 10559, 10560, 10561, 10562, 10563, 10564, 10565, 10600, 10601, 10602, 10603, 10604, 10605, 10606, 10607, 10608, 10609, 10610, 10611, 10612, 10613, 10614, 10615, 10616, 10617, 10618, 10619, 10620, 10621, 10622, 10623, 10624, 10625, 10700, 10701, 10702, 10703, 10704, 10705, 10706, 10707, 10708, 10709, 10710, 10711, 10800, 10801, 10802, 10803, 10804, 10805, 10810, 10811, 10812, 10813, 10820, 10821, 10822, 10823, 10824, 10825, 10830, 10831, 10832, 10833, 10834, 10835, 10836, 10837, 10838, 10839, 10900, 10901, 10902, 10903, 10904, 10905, 10906, 10907, 10908, 10909, 10910, 10911, 10912, 10913, 10914, 10915, 10916, 10917, 10918, 10920, 10921, 10922, 10923, 10924, 10925, 10926, 11000, 11001, 11002, 11003, 11004, 11005, 11006, 11007, 11008, 11009, 11010, 11011, 11012, 11013, 11014, 11015, 11016, 11017, 11018, 11019, 11020, 11021, 11022, 11023, 11024, 11025, 11026, 11027, 11028, 11029, 11030, 11031, 11032, 11033, 11034, 11035, 11036, 11037, 11038, 11039, 11040, 11041, 11042, 11043, 11044, 11045, 11046, 11047, 11048, 11049, 11050, 11051, 11052, 11053, 11054, 11055, 11056, 11057, 11058, 11059, 11060, 11061, 11062, 11063, 11064, 11065, 11066, 11067, 11068, 11069, 11070, 11071, 11072, 11073, 11074, 11075, 11076, 11077, 11078, 11079, 11080, 11081, 11082, 11083, 11084, 11085, 11086, 11087, 11088, 11089, 11090, 11091, 11092, 11093, 11094, 11095, 11096, 11097, 11098, 11099, 11100, 11101, 11102, 11103, 11104, 11105, 11106, 11107, 11108, 11109, 11110, 11111, 11112, 11113, 11114];

    var CASH = [[10001, 1e5], [10002, 2.5e5], [10003, 5e5], [10004, 1e6], [10005, 2.5e6], [10006, 5e6], [10007, 1e7],
                [10008, 2.5e7], [10009, 5e7], [10010, 1e8], [10011, 2.5e8], [10012, 5e8], [10013, 1e9]];
    var FANS = [[10101, 1e3], [10102, 5e3], [10103, 1e4], [10104, 2.5e4], [10105, 5e4], [10106, 1e5], [10107, 2.5e5],
                [10108, 5e5], [10109, 1e6], [10110, 5e6]];
    var RELEASES = [[10201, 1], [10202, 3], [10203, 5], [10204, 10], [10205, 15], [10206, 20], [10207, 30]];
    var ENGINE_FEATURE_BASE = 10400, ENGINE_FEATURE_COUNT = 30;
    var TOPIC_BASE = 10500;
    var HIRE_BASE = 10800, HIRE_COUNT = 6;
    var GAME_SIZE_LOCS = { "MediumSizeGames": 10810, "LargeGames": 10811, "AAA": 10812, "CasualGames": 10813,
        "TargetAudience": 10820, "Marketing": 10821, "Sequels": 10822, "MultiGenre": 10823, "MultiPlatform": 10824,
        "expansionPack": 10825 };
    // R&D lab projects: each finished project is a check. How the game records each one finishing:
    // a research id in researchCompleted, a company flag, or a flag on the game it was done for.
    var RND_RESEARCH = { "opportunityInternet": 10830, "Grid": 10831, "sublicenseEngines": 10833, "MMO": 10835 };
    var RND_FLAGS = { "customConference": 10832, "customHardwareResearched": 10834, "graphicsV6": 10836,
        "graphicsV7": 10837 };
    var RND_GAME_FLAGS = { "AAAMarketingCompleted": 10838, "AAACustomHardwareCompleted": 10839 };
    // Business research: the item unlocks the feature, and doing the research is a check.
    var FEATURE_ITEMS = {
        "TargetAudience": "Business: Target Audience", "Marketing": "Business: Marketing", "Sequels": "Business: Sequels",
        "MultiGenre": "Business: Multi-Genre", "MultiPlatform": "Business: Multi-Platform",
        "expansionPack": "Business: Expansion Packs"
    };
    var SIZE_ORDER = ["MediumSizeGames", "LargeGames", "AAA"];

    // game topic id/name (lower case) -> location; the game spells Rhythm's id "Rythm"
    var TOPIC_NAMES = ["sports", "military", "medieval", "space", "racing", "fantasy", "pirate", "sci-fi", "airplane", "dungeon",
        "martial arts", "history", "horror", "business", "transport", "comedy", "ninja", "romance", "movies", "spy", "detective",
        "cyberpunk", "ufo", "hospital", "evolution", "time travel", "life", "virtual pet", "vocabulary", "hunting", "law", "game dev",
        "city", "school", "fashion", "zombies", "hacking", "government", "prison", "surgery", "rhythm", "superheroes",
        "post apocalyptic", "alternate history", "vampire", "werewolf", "aliens", "wild west", "cooking", "farming", "crime",
        "disasters", "assassin", "thief", "colonization", "construction", "mythology", "abstract", "mad science", "extreme sports",
        "dystopian", "expedition", "technology", "mystery", "music", "dance"];
    var TOPIC_NAME_TO_LOC = { "rythm": TOPIC_BASE + 40 };
    TOPIC_NAMES.forEach(function (n, i) { TOPIC_NAME_TO_LOC[n] = TOPIC_BASE + i; });
    // Added after the first seeds: a seed made before then has no item or check for these, so they stay vanilla there.
    var LATE_TOPICS = ["mystery", "music", "dance"];

    // Achievement ids from the game's Achievements table -> location.
    var ACHIEVEMENT_LOCS = { "goodCombo": 10600, "cult": 10601, "engine100K": 10602, "engine500K": 10603, "engine1M": 10604,
        "gold": 10605, "platinum": 10606, "diamond": 10607, "professional": 10608, "legend": 10609, "diversity": 10610,
        "hireSomeoneFamous": 10611, "finishedGame": 10612, "perfectGame": 10613, "perfectGame11": 10614, "easterEggs": 10615,
        "lvl1EasterEgg": 10616, "lvl2Poster1": 10617, "lvl2Poster2": 10618, "lvl3Poster1": 10619, "lvl3Poster2": 10620,
        "lvl4Poster1": 10621, "lvl4Poster2": 10622, "lvl4Poster3": 10623, "versatile": 10624, "cake": 10625 };

    // DecisionNotifications ids -> story event location.
    var EVENT_LOCS = { "productPlacement1": 10700, "scam1": 10701, "gameinterview": 10702, "infringment": 10703,
        "patentTroll": 10704, "industrialSabotage": 10705, "hobbyComputerClub": 10706, "codingContest": 10707,
        "womenInTech": 10708, "securityUpgrade1": 10709, "solarPower": 10710, "airCon1": 10711 };
    // "Event: X" items (ids 20620+, same order as STORY_EVENTS in Items.py) -> the game's event id
    var STORY_EVENT_ITEMS = { 20620: "productPlacement1", 20621: "scam1", 20622: "gameinterview", 20623: "infringment",
        20624: "patentTroll", 20625: "industrialSabotage", 20626: "hobbyComputerClub", 20627: "codingContest",
        20628: "womenInTech", 20629: "securityUpgrade1", 20630: "solarPower", 20631: "airCon1" };
    // Events whose own trigger has a window you can pass for good; when found as an item they use these instead.
    var RELAXED_TRIGGERS = {
        hobbyComputerClub: function (c) { return !c.flags.hobbyComputerClub && c.gameLog.length > 1; },       // was: garage, year <= 2
        airCon1: function (c) { return !c.flags.airCon1 && c.currentLevel >= 2 && c.staff.length > 3 && c.cash >= 2E5; }, // was: offices 2-3 only
        gameinterview: function (c) { return c.fans > 1E4; }                                                    // was: 20-90% through the game
    };
    // company.flags entries the game sets when an event has fired (fallback for saves made while offline)
    var EVENT_FLAGS = { "productPlacement1": "productPlacement1", "scam1": "scam1", "gameinterview": "lastInterviewEvent",
        "infringment": "infringment", "patentTroll": "lastPatentTroll", "industrialSabotage": "industrialSabotage",
        "hobbyComputerClub": "hobbyComputerClub", "codingContest": "codingContest", "womenInTech": "womenInTech",
        "securityUpgrade1": "securityUpgrades", "solarPower": "solarPowerInstalled", "airCon1": "airCon1" };

    // Engine feature items (20200-20229) -> research id in the game's Research table.
    var ENGINE_ITEM_RESEARCH = {
        20200: "2D Graphics V2", 20201: "2D Graphics V3", 20202: "3D Graphics V1", 20203: "3D Graphics V2",
        20204: "3D Graphics V3", 20205: "3D Graphics V4", 20206: "3D Graphics V5", 20207: "Mono sound",
        20208: "Stereo sound", 20209: "Surround sound", 20210: "Soundtrack", 20211: "Savegame",
        20212: "Simple cutscenes", 20213: "Advanced cutscenes", 20214: "fmv", 20215: "simpleAI",
        20216: "AI Companions", 20217: "Self learning AI", 20218: "Linear story", 20219: "Branching story",
        20220: "Open world", 20221: "Basic physics", 20222: "Advanced Physics", 20223: "Multiplayer",
        20224: "Online play", 20225: "CoOp", 20226: "Day/Night Cycle", 20227: "Realistic Weather",
        20228: "Mod support", 20229: "vrHeadset"
    };

    // "Release a Game on X" checks: location id = CONSOLE_LOC_BASE + (Platform item id - PLATFORM_ITEM_BASE)
    var CONSOLE_LOC_BASE = 10900, PLATFORM_ITEM_BASE = 20100;

    // Fan builds of cancelled / retired consoles go by a "legally distinct" name.
    var FAN_NAMES = {
        "tes": "TEZ", "master v": "Mister V", "gameling": "Gamelink", "vena gear": "Vena Gearz",
        "vena oasis": "Vena Mirage", "super tes": "Super TEZ", "playsystem": "PlaySistem", "tes 64": "TEZ 64",
        "dreamvast": "DreamVasty", "playsystem 2": "PlaySistem 2", "mbox": "nBox", "game sphere": "Game Spheroid",
        "gs": "G.S. Homebrew", "pps": "PPZ", "mbox 360": "nBox 361", "playsystem 3": "PlaySistem 3", "nuu": "Noo",
        "grphone": "grFone", "grpad": "grPadd", "wuu": "Woo", "oya": "OYAH", "mbox one": "nBox Won",
        "playsystem 4": "PlaySistem 4"
    };

    // success_level option -> what you need when you retire (just retire / millionaire / tycoon)
    var SUCCESS_TARGETS = [{ cash: 0, fans: 0 }, { cash: 1e7, fans: 1e5 }, { cash: 1e8, fans: 1e6 }];

    var AP = {
        ws: null, connected: false, connecting: false,
        mySlot: 0, players: {}, slotData: {},
        itemNamesByGame: {}, scoutedLocations: {},
        checked: {},              // confirmed by the server
        receivedIds: [],          // every item id received this session, in server order
        unlockedGenres: {}, unlockedTopics: {}, researchedTopics: {},
        unlockedPlats: { "pc": true, "g64": true }, retiredPlats: {},
        apPlatforms: {},          // platforms the multiworld controls (others are left vanilla)
        officeUpgrades: 0, staffLicenses: 0,
        origNames: {},            // console id -> real name (captured before any fan build renames it)
        consoleLocs: {},          // console name (lower case) -> "Release a Game on X" location id
        controlledTopics: {}, controlledGenres: {},   // topics/genres the multiworld gates (others stay vanilla)
        seedLocations: null,      // every location in this seed (from Connected)
        seedName: "",             // from RoomInfo; a save only receives items for the seed it belongs to
        inResearchModal: false, goalSent: false
    };
    for (var iid in ITEM_NAMES) {
        if (ITEM_NAMES[iid].indexOf("Platform: ") === 0) {
            var pname = ITEM_NAMES[iid].substring(10).toLowerCase();
            AP.apPlatforms[pname] = true;
            AP.consoleLocs[pname] = CONSOLE_LOC_BASE + (Number(iid) - PLATFORM_ITEM_BASE);   // same rule as Locations.py
        }
    }

    // The game's scheduled news stories about consoles the multiworld controls. They announce releases you may
    // not have (and spoil when a console arrives), so they are marked as already shown before the game looks.
    // Stories about PC, G64 and Visorius stay.
    var AP_PLATFORM_STORIES = [
        "TESRumour", "TESRumour2", "TESSuccess", "SuperTES", "TES64Announcement", "VonnyNinventoAnnouncement1",
        "VonnyNinventoAnnouncement2", "MasterVRumour", "MasterVPreAnnouncement", "MasterVSuccess", "Gameling",
        "VenaGear", "Oasis", "PlaySystemAnnouncement", "PlaySystem2Announcement", "Playsystem2Launch", "DreamVast",
        "DreamVastSlowing", "DreamVastDiscontinued", "mBoxAnnouncement", "mBoxDelayed", "gameSphere", "NinventoGS",
        "GSRumour", "PPSAnnouncement", "Gen7Rumours", "mBox360", "PS3", "PS3Hype", "Nuu", "grPhone", "grPad", "mPad",
        "mPadReport", "wuu", "oya", "mboxOne", "ps4", "mboxOnePs4", "swap", "swapBitter", "mboxNext", "ps5"
    ];

    function company() { return (typeof GameManager !== "undefined" && GameManager.company) ? GameManager.company : null; }
    // (a fan build renames its console, so consoles are always matched by their original name)
    function key(o) {
        var n = (o && o.id && AP.origNames[o.id]) || (o && o.name);
        return [String(n || "").toLowerCase().trim(), String(o && o.id || "").toLowerCase().trim()];
    }
    function inSet(set, o) { var k = key(o); return Boolean(set[k[0]] || set[k[1]]); }

    // Topics researched in this save (stored in the save), plus any whose research check the server already has.
    function isResearched(t) {
        var comp = company(), k = key(t);
        var saved = (comp && comp.flags && comp.flags.apResearched) || [];
        if (saved.indexOf(k[1]) !== -1 || inSet(AP.researchedTopics, t)) return true;
        var loc = TOPIC_NAME_TO_LOC[k[0]] || TOPIC_NAME_TO_LOC[k[1]];
        return Boolean(loc && AP.checked[loc]);
    }
    // The "Proposition" event sells a topic. It was paid for, so it counts as researched AND unlocked.
    function isBought(t) {
        var comp = company(), bought = comp && comp.flags && comp.flags.apBought;
        return Boolean(t && bought && bought.indexOf(t.id) !== -1);
    }

    function recordBoughtTopic(comp, id) {
        if (comp.flags.apSeed === undefined) return;     // not a multiworld save
        var t = Topics.topics.first(function (x) { return x && x.id === id; });
        if (!t) return;
        if (!comp.flags.apBought) comp.flags.apBought = [];
        if (comp.flags.apBought.indexOf(id) === -1) comp.flags.apBought.push(id);
        if (!comp.flags.apResearched) comp.flags.apResearched = [];
        if (comp.flags.apResearched.indexOf(key(t)[1]) === -1) comp.flags.apResearched.push(key(t)[1]);
        var seen = [];
        comp.topics = comp.topics.filter(function (x) { if (seen.indexOf(x) !== -1) return false; seen.push(x); return true; });
    }

    function itemName(id) {
        var m = AP.itemNamesByGame["Game Dev Tycoon"];
        return (m && m[id]) || ITEM_NAMES[id] || ("Item #" + id);
    }

    function toast(title, msg) {
        var comp = company();
        if (comp && comp.notifications) {
            try { comp.notifications.push(new Notification(title, msg, "OK", 1)); } catch (e) {}
        }
    }

    function sendPacket(pkt) {
        if (AP.ws && AP.ws.readyState === 1) AP.ws.send(JSON.stringify([pkt]));
    }

    // ---- Which save belongs to this seed -----------------------------------------------------------
    // Without this, connecting and then loading any other save would pay it every item and send its old progress.
    // A brand-new company joins the connected seed by itself; anything else waits for "Use this save".
    function seedKey() { return AP.seedName + ":" + AP.mySlot; }

    function isNewCompany(comp) {
        return comp.currentWeek <= 1 && !(comp.gameLog && comp.gameLog.length);
    }

    function saveBelongs() {
        var comp = company();
        if (!comp || !comp.flags || !AP.seedName) return false;
        if (comp.flags.apSeed === seedKey()) return true;
        if (comp.flags.apSeed === undefined && isNewCompany(comp)) {
            comp.flags.apSeed = seedKey();
            return true;
        }
        return false;
    }

    function useThisSave() {
        var comp = company();
        if (!comp || !comp.flags) return;
        if (comp.flags.apSeed !== undefined && comp.flags.apSeed !== seedKey()) {   // it was on another seed
            comp.flags.apItemIndex = 0;
            comp.flags.apFound = [];
            comp.flags.apMaxHired = 0;
        }
        comp.flags.apSeed = seedKey();
    }

    function updateSaveWarning(belongs) {
        var el = document.getElementById("gdt-ap-save");
        if (!el) return;
        var warn = Boolean(company() && !belongs);
        if (warn && el.style.display !== "block" && AP.showBox) AP.showBox();   // this one needs the player's attention
        el.style.display = warn ? "block" : "none";
    }

    // ---- Locations -------------------------------------------------------------------------------
    // Found locations are stored in the save (company.flags.apFound) so nothing is lost while offline.
    function foundList() {
        var comp = company();
        if (!comp) return null;
        if (!comp.flags.apFound) comp.flags.apFound = [];
        return comp.flags.apFound;
    }

    function markFound(ids) {
        if (!saveBelongs()) return;
        var list = foundList();
        if (!list) return;
        for (var i = 0; i < ids.length; i++) {
            if (ids[i] && list.indexOf(ids[i]) === -1) list.push(ids[i]);
        }
        flushFound();
    }

    function flushFound() {
        if (!AP.connected || !saveBelongs()) return;
        var list = foundList();
        if (!list) return;
        var out = list.filter(function (id) { return !AP.checked[id] && (!AP.seedLocations || AP.seedLocations[id]); });
        if (out.length === 0) return;
        out.forEach(function (id) { AP.checked[id] = true; });
        sendPacket({ cmd: "LocationChecks", locations: out });
    }

    function scanLocations() {
        var comp = company();
        if (!comp) return;
        var found = [], i;

        for (i = 0; i < CASH.length; i++) if (comp.cash >= CASH[i][1]) found.push(CASH[i][0]);
        for (i = 0; i < FANS.length; i++) if (comp.fans >= FANS[i][1]) found.push(FANS[i][0]);
        var released = (comp.gameLog && comp.gameLog.length) || 0;
        for (i = 0; i < RELEASES.length; i++) if (released >= RELEASES[i][1]) found.push(RELEASES[i][0]);
        // a game released on a console (real or fan build)
        (comp.gameLog || []).forEach(function (g) {
            (g && g.platforms || []).forEach(function (p) {
                var loc = p && AP.consoleLocs[key(p)[0]];
                if (loc) found.push(loc);
            });
        });

        // topics bought from the "Proposition" event (kept in the save, so it still counts if bought offline)
        (comp.flags.apBought || []).forEach(function (id) {
            var t = Topics.topics.first(function (x) { return x && x.id === id; }), k = t ? key(t) : null;
            var loc = k && (TOPIC_NAME_TO_LOC[k[0]] || TOPIC_NAME_TO_LOC[k[1]]);
            if (loc) found.push(loc);
        });

        // hires: highest staff count ever reached (firing someone doesn't undo a check)
        var hired = Math.max(0, ((comp.staff && comp.staff.length) || 1) - 1);
        comp.flags.apMaxHired = Math.max(comp.flags.apMaxHired || 0, hired);
        for (i = 0; i < Math.min(HIRE_COUNT, comp.flags.apMaxHired); i++) found.push(HIRE_BASE + i);

        // research: game sizes, and engine features you researched yourself (not ones the multiworld gave you)
        var granted = comp.flags.apGranted || {};
        var engineDone = 0;
        (comp.researchCompleted || []).forEach(function (r) {
            if (!r) return;
            if (GAME_SIZE_LOCS[r.id]) found.push(GAME_SIZE_LOCS[r.id]);
            if (RND_RESEARCH[r.id]) found.push(RND_RESEARCH[r.id]);
            if (r.v !== undefined && !granted[r.id]) engineDone++;
        });
        for (i = 0; i < Math.min(ENGINE_FEATURE_COUNT, engineDone); i++) found.push(ENGINE_FEATURE_BASE + i);

        // R&D lab projects recorded as flags
        var fl;
        for (fl in RND_FLAGS) { if (comp.flags[fl]) found.push(RND_FLAGS[fl]); }
        (comp.gameLog || []).concat(comp.currentGame ? [comp.currentGame] : []).forEach(function (g) {
            for (var gf in RND_GAME_FLAGS) { if (g && g.flags && g.flags[gf]) found.push(RND_GAME_FLAGS[gf]); }
        });

        // story events: whichever record the game keeps of it having fired
        var shown = comp.triggerNotificationsShown || [];
        var counts = comp.eventTriggerCounts || {};
        for (var ev in EVENT_LOCS) {
            if (shown.indexOf(ev) !== -1 || counts[ev] > 0 || comp.flags[EVENT_FLAGS[ev]]) found.push(EVENT_LOCS[ev]);
        }

        // achievements: evaluate the conditions ourselves. The game skips achievements this PC already
        // unlocked in ANY earlier save, so relying on its own popups would miss most of them.
        if (typeof Achievements !== "undefined" && Achievements.getAllItems) {
            Achievements.getAllItems().forEach(function (a) {
                var loc = a && ACHIEVEMENT_LOCS[a.id];
                if (!loc || typeof a.isAchieved !== "function") return;
                try { if (a.isAchieved(comp)) found.push(loc); } catch (e) {}
            });
        }

        scanModdedLocations(comp, found);
        markFound(found);
        checkGoal(comp);
    }

    function shortNumber(n) {
        return n >= 1e9 ? (n / 1e9).toFixed(1) + "B" : n >= 1e6 ? (n / 1e6).toFixed(1) + "M" : n >= 1e3 ? Math.floor(n / 1e3) + "K" : String(Math.floor(n));
    }

    // Goal: always retire in the retirement year; the success level adds cash/fan targets on top.
    function checkGoal(comp) {
        if (!AP.connected || AP.slotData.retirement_year === undefined) return;
        var retireYear = AP.slotData.retirement_year;
        var target = SUCCESS_TARGETS[AP.slotData.success_level || 0] || SUCCESS_TARGETS[0];
        var year = (typeof Company !== "undefined" && Company.getDate)
            ? Company.getDate(comp.currentWeek).year : Math.floor(comp.currentWeek / 48) + 1;
        var cash = comp.cash || 0, fans = comp.fans || 0;

        var text = "Goal: retire in Year " + retireYear + " (now Year " + year + ")";
        if (target.cash > 0) text += " with $" + shortNumber(target.cash) + " (have $" + shortNumber(Math.max(0, cash)) + ") and " +
            shortNumber(target.fans) + " fans (have " + shortNumber(fans) + ")";
        var goalEl = document.getElementById("gdt-ap-goal");
        if (goalEl) goalEl.textContent = AP.goalSent ? "Goal complete!" : text;

        if (AP.goalSent) return;
        if (year >= retireYear && cash >= target.cash && fans >= target.fans) {
            AP.goalSent = true;
            sendPacket({ cmd: "StatusUpdate", status: 30 });
            toast("Archipelago", "Goal complete! Your studio has won the multiworld.");
        }
    }

    // ---- Business features -------------------------------------------------------------------------
    // Seeds made before these were shuffled have no check for them, so they stay vanilla there.
    function featureGated(id) {
        if (!AP.connected || !AP.seedLocations) return false;
        if (FEATURE_ITEMS[id]) return Boolean(AP.seedLocations[GAME_SIZE_LOCS[id]]);
        return SIZE_ORDER.indexOf(id) !== -1 && Boolean(AP.slotData.shuffle_game_sizes);
    }

    function featureOwned(id) {
        if (FEATURE_ITEMS[id]) return AP.receivedIds.some(function (item) { return itemName(item) === FEATURE_ITEMS[id]; });
        var sizes = AP.receivedIds.filter(function (item) { return itemName(item) === "Progressive Game Size"; }).length;
        return sizes > SIZE_ORDER.indexOf(id);
    }

    // The game checks these with researchCompleted.indexOf(...). Answering for the feature here leaves the real list
    // alone, so a finished research stays finished and one you haven't done is still there to be done as a check.
    // AAA is the exception: its own project reads that list, so its feature check is patched separately.
    function gateFeatures(comp) {
        var done = comp.researchCompleted;
        if (done && !done._apGated) {
            Object.defineProperty(done, "_apGated", { value: true, enumerable: false });
            Object.defineProperty(done, "indexOf", {
                enumerable: false, configurable: true, writable: true,
                value: function (x, from) {
                    if (x && x.id && x.id !== "AAA" && featureGated(x.id) && saveBelongs()) return featureOwned(x.id) ? 0 : -1;
                    return Array.prototype.indexOf.call(this, x, from);
                }
            });
        }
        var proto = Object.getPrototypeOf(comp);
        if (proto && proto.canDevelopAAAGames && !proto._apAAAGated) {
            proto._apAAAGated = true;
            var origAAA = proto.canDevelopAAAGames;
            proto.canDevelopAAAGames = function () {
                return featureGated("AAA") && saveBelongs() ? featureOwned("AAA") : origAAA.apply(this, arguments);
            };
        }
    }

    function noteResearchCheck(r) {
        if (!AP.connected || !saveBelongs()) return;
        var needs = null;
        if (r.id === "CasualGames" && inSet(AP.controlledGenres, { name: "Casual" }) && !AP.unlockedGenres["casual"]) needs = "Genre: Casual";
        else if (featureGated(r.id) && !featureOwned(r.id)) needs = FEATURE_ITEMS[r.id] || "Progressive Game Size";
        if (needs) toast("Check Sent", r.name + " is researched and sent a check, but you can't use it until you receive " + needs + ".");
    }

    // ---- Items -----------------------------------------------------------------------------------
    // Unlocks are rebuilt from the full received list every time (the server resends it on connect).
    function rebuildUnlocks() {
        AP.unlockedGenres = {}; AP.unlockedTopics = {}; AP.retiredPlats = {};
        AP.unlockedPlats = { "pc": true, "g64": true };
        AP.officeUpgrades = 0; AP.staffLicenses = 0;
        String(AP.slotData.starting_genres || "").split(",").forEach(function (g) { if (g) AP.unlockedGenres[g.trim().toLowerCase()] = true; });
        String(AP.slotData.starting_topics || "").split(",").forEach(function (t) { if (t) AP.unlockedTopics[t.trim().toLowerCase()] = true; });
        if (AP.unlockedTopics["rhythm"]) AP.unlockedTopics["rythm"] = true;
        AP.receivedIds.forEach(function (id) {
            var n = itemName(id);
            if (n.indexOf("Genre: ") === 0) AP.unlockedGenres[n.substring(7).toLowerCase()] = true;
            else if (n.indexOf("Topic: ") === 0) {
                var t = n.substring(7).toLowerCase();
                AP.unlockedTopics[t] = true;
                if (t === "rhythm") AP.unlockedTopics["rythm"] = true;
            }
            else if (n.indexOf("Platform: ") === 0) AP.unlockedPlats[n.substring(10).toLowerCase()] = true;
            else if (n.indexOf("Retire Platform: ") === 0) AP.retiredPlats[n.substring(17).toLowerCase()] = true;
            else if (n === "Progressive Office Upgrade") AP.officeUpgrades++;
            else if (n === "Progressive Staff License") AP.staffLicenses++;
            else if (n.indexOf("Modded ") === 0) unlockModded(id);
        });
    }

    // Every custom engine already includes these. Marked as researched too, the game lists them twice.
    function baseEngineParts() { return [Research.TwoDGraphicsV2, Research.linearStory, Research.saveGame]; }

    // Also repairs saves and engines made before this was fixed.
    function cleanEngineParts(comp) {
        baseEngineParts().forEach(function (part) {
            var at = Array.prototype.indexOf.call(comp.researchCompleted, part);
            while (at !== -1) {
                comp.researchCompleted.splice(at, 1);
                at = Array.prototype.indexOf.call(comp.researchCompleted, part);
            }
        });
        (comp.engines || []).forEach(function (engine) {
            var seen = {};
            if (!engine.parts) return;
            engine.parts = engine.parts.filter(function (part) {
                if (!part || seen[part.id]) return false;
                seen[part.id] = true;
                return true;
            });
        });
    }

    function grantResearch(comp, researchId) {
        if (typeof Research === "undefined" || !Research.getAllItems) return;
        var r = Research.getAllItems().first(function (x) { return x && x.id === researchId; });
        if (!r) { console.warn("[GDT AP] unknown research", researchId); return; }
        if (baseEngineParts().indexOf(r) !== -1) return;
        if (!comp.flags.apGranted) comp.flags.apGranted = {};
        if (comp.researchCompleted.indexOf(r) !== -1) return;
        comp.flags.apGranted[r.id] = true;
        comp.researchCompleted.push(r);
        if (comp.availableResearch) comp.availableResearch.remove(r);
    }

    // One-shot effects (cash, points, training, engine research). Applied once per save, tracked by the
    // server's item index stored in the save, so reconnecting never pays out twice.
    function applyNewItems() {
        var comp = company();
        if (!comp || !comp.flags) return;
        var done = comp.flags.apItemIndex || 0;
        if (done >= AP.receivedIds.length) return;
        var batch = AP.receivedIds.length - done;
        if (batch > 5) toast("Archipelago", "Received " + batch + " items from the multiworld.");
        for (var i = done; i < AP.receivedIds.length; i++) {
            var id = AP.receivedIds[i], n = itemName(id);
            try {
                if (applyModded(comp, id)) {
                    // modded feature granted / modded event queued
                } else if (ENGINE_ITEM_RESEARCH[id]) {
                    grantResearch(comp, ENGINE_ITEM_RESEARCH[id]);
                } else if (n.indexOf("Cash Grant") !== -1) {
                    if (typeof comp.adjustCash === "function") comp.adjustCash(250000, "Archipelago Grant");
                    else comp.cash += 250000;
                } else if (n.indexOf("Research Bundle") !== -1) {
                    comp.researchPoints = (comp.researchPoints || 0) + 25;
                    if (typeof VisualsManager !== "undefined" && VisualsManager.updatePoints) VisualsManager.updatePoints();
                } else if (n.indexOf("Hype Campaign") !== -1) {
                    if (comp.currentGame) {
                        comp.currentGame.hypePoints = (comp.currentGame.hypePoints || 0) + 50;
                        // The counter shows hype x development progress, so the bonus appears gradually and is
                        // complete at release. Refresh it now and say so, or it looks like nothing happened.
                        try {
                            if (typeof GameManager !== "undefined" && GameManager.updateCurrentHypePoints) {
                                GameManager.updateCurrentHypePoints();
                            }
                        } catch (e) {}
                        toast("Hype Campaign", "+50 Hype for " + comp.currentGame.title + ". The hype counter fills in as "
                            + "development goes on, and the full bonus counts at release.");
                    } else {
                        comp.flags.nextGameHypeBonus = (comp.flags.nextGameHypeBonus || 0) + 50;
                        toast("Hype Campaign", "+50 Hype for your next game.");
                    }
                } else {
                    var field = n.indexOf("Design Training") !== -1 ? "designFactor" : n.indexOf("Tech Workshop") !== -1 ? "technologyFactor"
                        : n.indexOf("Speed Bootcamp") !== -1 ? "speedFactor" : n.indexOf("Research Seminar") !== -1 ? "researchFactor" : null;
                    if (field) (comp.staff || []).forEach(function (s) {
                        if (typeof s[field] === "number") s[field] += 100 / 500;   // the UI shows factor * 500 as points
                    });
                }
            } catch (e) { console.error("[GDT AP] applying item", n, e); }
            if (batch <= 5) toast("Archipelago", "Received " + displayName(id) + "!");
        }
        comp.flags.apItemIndex = AP.receivedIds.length;
        if (typeof UI !== "undefined" && UI.updateStatusBar) { try { UI.updateStatusBar(comp); } catch (e) {} }
    }

    // ---- Hiring -------------------------------------------------------------------------------------
    // Staff Management is a training, not research. Finishing it allows hiring, but each hire also needs a license.
    function noteStaffLicenses() {
        var n = AP.staffLicenses;
        if (n >= 4) return;
        toast("Staff Licenses Needed", "Each new hire also needs a Staff License from the multiworld. You have " + n
            + " of 4, so you can hire " + n + " more " + (n === 1 ? "person" : "people") + " for now.");
    }

    function hookStaffTraining() {
        var course = typeof Training !== "undefined" && Training.managementL1;
        if (!course || course._apHooked) return;
        course._apHooked = true;
        var origUse = course.canUse, origDone = course.complete;
        course.canUse = function (character, comp) {
            if (AP.connected && saveBelongs() && comp && comp.flags.apStaffTrained) return false;   // only taken once
            return origUse.apply(this, arguments);
        };
        course.complete = function () {
            var comp = company();
            if (!AP.connected || !saveBelongs()) return origDone.apply(this, arguments);
            comp.flags.apStaffTrained = true;
            if (AP.staffLicenses < 1) {     // the game's own message would promise a hire you can't make yet
                toast("Training Complete", "You've completed your management course, but you need a Staff License "
                    + "from the multiworld before you can hire anyone.");
                return undefined;
            }
            var result = origDone.apply(this, arguments);
            noteStaffLicenses();
            return result;
        };
        // The hiring button's hint says to take the training, which is wrong once it's done.
        var hint = "You have to complete the Staff Management training before you can hire someone. "
            + "Simply {0} on your player character to access the training menu.";
        var origLocalize = String.prototype.localize;
        String.prototype.localize = function () {
            var comp = company();
            if (String(this) === hint && AP.connected && comp && comp.flags && comp.flags.apStaffTrained && saveBelongs()) {
                return "Staff Management is complete, but you need a Staff License from the multiworld to hire anyone.";
            }
            return origLocalize.apply(this, arguments);
        };
    }

    // Hiring cap: the game's own cap (1, 5 after Staff Management, 7 in the studio) limited by licenses.
    function enforceStaffCap() {
        var comp = company();
        if (!comp || !comp.flags) return;
        // above 1 before the flag is set means the training was finished while disconnected
        if (comp.maxStaff > 1 || (comp.staff && comp.staff.length > 1)) comp.flags.apStaffTrained = true;
        var vanilla = comp.currentLevel >= 4 ? 7 : (comp.flags.apStaffTrained ? 5 : 1);
        var cap = Math.min(vanilla, 1 + AP.staffLicenses);
        if (comp.maxStaff !== cap) {
            comp.maxStaff = cap;
            if (typeof VisualsManager !== "undefined" && VisualsManager.refreshHiringButtons) {
                try { VisualsManager.refreshHiringButtons(); } catch (e) {}
            }
        }
    }

    function syncCompanyTopics() {
        var comp = company();
        if (!comp || !comp.topics || typeof Topics === "undefined" || !Topics.topics) return;
        Topics.topics.forEach(function (t) {
            if (t && inSet(AP.unlockedTopics, t) && comp.topics.indexOf(t) === -1) comp.topics.push(t);
        });
    }

    // Vanilla content ids (from the game's code): anything else that shows up was added by a mod.
    var VANILLA_TOPICS = ["Mystery", "Music", "Dance", "Sports", "Military", "Medieval", "Space", "Racing", "Fantasy", "Pirate", "Sci-Fi", "Airplane", "Dungeon", "Martial Arts", "History", "Horror", "Business", "Transport", "Comedy", "Ninja", "Romance", "Movies", "Spy", "Detective", "Cyberpunk", "UFO", "Hospital", "Evolution", "Time Travel", "Life", "Virtual Pet", "Vocabulary", "Hunting", "Law", "Game Dev", "City", "School", "Fashion", "Zombies", "Hacking", "Government", "Prison", "Surgery", "Rythm", "Superheroes", "Post Apocalyptic", "Alternate History", "Vampire", "Werewolf", "Aliens", "Wild West", "Cooking", "Farming", "Crime", "Disasters", "Assassin", "Thief", "Colonization", "Construction", "Mythology", "Abstract", "Mad Science", "Extreme Sports", "Dystopian", "Expedition", "Technology"];
    var VANILLA_PLATFORMS = ["PC", "G64", "TES", "Master V", "Gameling", "Vena Gear", "Vena Oasis", "Super TES", "Playsystem", "TES 64", "DreamVast", "Playsystem 2", "mBox", "gameSphere", "GS", "PPS", "mBox 360", "Nuu", "Playsystem 3", "grPhone", "grPad", "Wuu", "OYA", "mBox One", "Playsystem 4", "Swap", "mBox Next", "Playsystem 5"];
    var VANILLA_RESEARCH = ["2D Graphics V1", "2D Graphics V2", "2D Graphics V3", "2D Graphics V4", "2D Graphics V5", "3D Graphics V1", "3D Graphics V2", "3D Graphics V3", "3D Graphics V4", "3D Graphics V5", "3D Graphics V6", "3D Graphics V6 Project", "3D Graphics V7", "3D Graphics V7 Project", "AAA", "AAACustomHardware", "AAAMarketingCampaign", "AI Companions", "Achievements", "Advanced Physics", "Advanced body language", "Advanced cutscenes", "Basic Sound", "Basic physics", "Better dialogues", "BetterUI", "BoostL1", "BoostL2", "Branching story", "CasualGames", "Celebrity voice acting", "Character progression", "CoOp", "Custom Engine", "DRMV1", "DRMV2", "DRMV3", "DRMV4", "DRMV5", "DRMV6", "Day/Night Cycle", "Dialogue tree", "Dynamic Environment", "Dynamic World", "Easter Eggs", "Game Tutorials", "Grid", "Immersive story telling", "Interactive story", "LargeGames", "Level editor", "Linear story", "MMO", "Management1", "Marketing", "MediumSizeGames", "Mini Games", "Mod support", "Mono sound", "Moral choices", "MultiGenre", "MultiPlatform", "MultiPlatformOptimized", "Multiplayer", "New Topic", "No loading screens", "Online play", "Open world", "PatchGame", "ProductPlacement1", "Reactive quests", "Realistic Weather", "Realistic body language", "Rich Backstory", "Save to cloud", "Savegame", "Self learning AI", "Sequels", "Simple body language", "Simple cutscenes", "Soundtrack", "Stereo sound", "Stereoscopic 3D", "Surround sound", "TargetAudience", "Text Based", "Video playback", "Virtual economy", "Voice over", "WelcomeTraining", "codingContest", "designSpecialist", "designTraining2", "designTraining3", "expansionPack", "fmv", "hardware", "holisticTraining", "holisticTraining2", "mmoSupport", "opportunityInternet", "ownConvention", "postMortem", "researchTraining", "researchTraining2", "researchTraining3", "simpleAI", "speedTraining", "speedTraining2", "speedTraining3", "sublicenseEngines", "techSpecialist", "techTraining", "techTraining2", "vrHeadset"];
    var VANILLA_GENRES = ["Action", "Adventure", "RPG", "Simulation", "Strategy", "Casual"];

    // ---- Modded content ----------------------------------------------------------------------------
    // The seed's modded_content (from the "Export modded content" button) lists names per kind; slot N of a kind is
    // the Nth name. Items "Modded Topic N" etc. unlock that content, and each slot has a check (ids below).
    var MODDED_KINDS = ["topics", "platforms", "genres", "research", "events"];
    var MODDED_ITEM_BASE = { topics: 20500, platforms: 20530, genres: 20545, research: 20555, events: 20585 };
    var MODDED_LOC_BASE = { topics: 11000, platforms: 11030, genres: 11045, research: 11055, events: 11085 };

    function sameThing(o, name) {
        if (!o || !name) return false;
        var n = String(name).toLowerCase().trim();
        return String(o.id || "").toLowerCase() === n || String(AP.origNames[o.id] || o.name || "").toLowerCase() === n;
    }
    function allOf(kind) {
        try {
            if (kind === "topics") return Topics.topics.slice();
            if (kind === "platforms") return Platforms.allPlatforms.slice();
            if (kind === "genres") return GameGenre.getAll().slice();
            if (kind === "research") return Research.getAllItems().slice();
            if (kind === "events") return DecisionNotifications.modNotifications.slice();
        } catch (e) {}
        return [];
    }
    // the in-game object for slot i of a kind (null if that mod isn't loaded)
    function moddedObject(kind, i) {
        var names = (AP.slotData.modded_content || {})[kind] || [];
        return names[i] ? allOf(kind).first(function (o) { return sameThing(o, names[i]); }) : null;
    }
    // content that exists now but isn't vanilla, for the export
    function findModdedContent() {
        var vanilla = { topics: VANILLA_TOPICS, platforms: VANILLA_PLATFORMS, genres: VANILLA_GENRES, research: VANILLA_RESEARCH };
        var out = {};
        MODDED_KINDS.forEach(function (kind) {
            out[kind] = allOf(kind).filter(function (o) {
                if (!o || !o.id || o.isCustom) return false;                      // isCustom: your own consoles
                return kind === "events" || vanilla[kind].indexOf(o.id) === -1;
            }).map(function (o) { return String(o.id); });
        });
        return out;
    }
    function exportModdedContent() {
        var c = findModdedContent();
        var q = function (list) { return "[" + list.map(function (x) { return JSON.stringify(x); }).join(", ") + "]"; };
        return "  modded_content:\n" + MODDED_KINDS.map(function (k) { return "    " + k + ": " + q(c[k]); }).join("\n");
    }
    // A modded slot's real name, for messages ("Received Mecha!" instead of "Modded Topic 3")
    function displayName(id) {
        for (var k = 0; k < MODDED_KINDS.length; k++) {
            var kind = MODDED_KINDS[k], i = Number(id) - MODDED_ITEM_BASE[kind];
            var names = (AP.slotData.modded_content || {})[kind] || [];
            if (i >= 0 && i < names.length && i < 30) {
                var o = moddedObject(kind, i);
                return (o && (o.name || o.id)) || names[i];
            }
        }
        return itemName(id);
    }

    // Register the seed's modded slots with the systems the vanilla content already uses (topic research checks,
    // platform early access / fan builds / checks). Called on connect.
    function registerModded() {
        var mc = AP.slotData.modded_content || {};
        AP.controlledTopics = {}; AP.controlledGenres = {};
        VANILLA_TOPICS.forEach(function (t) { AP.controlledTopics[t.toLowerCase()] = true; });
        LATE_TOPICS.forEach(function (t) {
            if (AP.seedLocations && AP.seedLocations[TOPIC_NAME_TO_LOC[t]]) AP.controlledTopics[t] = true;
            else delete AP.controlledTopics[t];
        });
        VANILLA_GENRES.forEach(function (g) { AP.controlledGenres[g.toLowerCase()] = true; });
        // only consoles this seed has a check for are controlled; any other console (one added to the world after
        // the seed was made) stays vanilla
        for (var pk in AP.consoleLocs) {
            if (AP.consoleLocs.hasOwnProperty(pk)) AP.apPlatforms[pk] = !AP.seedLocations || Boolean(AP.seedLocations[AP.consoleLocs[pk]]);
        }
        (mc.topics || []).forEach(function (n, i) {
            var o = moddedObject("topics", i);
            key(o || { name: n }).forEach(function (k) { if (k) { TOPIC_NAME_TO_LOC[k] = MODDED_LOC_BASE.topics + i; AP.controlledTopics[k] = true; } });
        });
        (mc.genres || []).forEach(function (n, i) {
            var o = moddedObject("genres", i);
            key(o || { name: n }).forEach(function (k) { if (k) AP.controlledGenres[k] = true; });
        });
        (mc.platforms || []).forEach(function (n, i) {
            var o = moddedObject("platforms", i);
            var k = key(o || { name: n })[0];
            AP.apPlatforms[k] = true;
            AP.consoleLocs[k] = MODDED_LOC_BASE.platforms + i;
        });
    }

    // Modded slots received: add their unlocks (called from rebuildUnlocks with the full received list)
    function unlockModded(id) {
        var mc = AP.slotData.modded_content || {};
        ["topics", "platforms", "genres"].forEach(function (kind) {
            var i = Number(id) - MODDED_ITEM_BASE[kind];
            if (i < 0 || i >= ((mc[kind] || []).length)) return;
            var o = moddedObject(kind, i);
            var keys = key(o || { name: mc[kind][i] });
            var set = kind === "topics" ? AP.unlockedTopics : kind === "genres" ? AP.unlockedGenres : AP.unlockedPlats;
            keys.forEach(function (k) { if (k) set[k] = true; });
        });
    }

    // One-shot modded items (research is granted, events are queued); called from applyNewItems
    function applyModded(comp, id) {
        var mc = AP.slotData.modded_content || {};
        var r = Number(id) - MODDED_ITEM_BASE.research;
        if (r >= 0 && r < (mc.research || []).length) {
            var o = moddedObject("research", r);
            if (o) grantResearch(comp, o.id);
            return true;
        }
        if (STORY_EVENT_ITEMS[id]) {
            if (!comp.flags.apEventQueue) comp.flags.apEventQueue = [];
            comp.flags.apEventQueue.push(STORY_EVENT_ITEMS[id]);
            return true;
        }
        var e = Number(id) - MODDED_ITEM_BASE.events;
        if (e >= 0 && e < (mc.events || []).length) {
            if (!comp.flags.apEventQueue) comp.flags.apEventQueue = [];
            comp.flags.apEventQueue.push(mc.events[e]);
            return true;
        }
        return false;
    }

    // Received events wait until the event's own conditions (date, office, staff, ...) hold, then happen.
    function fireQueuedEvents() {
        var comp = company();
        if (!comp || !comp.flags || !comp.flags.apEventQueue || !comp.flags.apEventQueue.length) return;
        if (!comp.eventTriggerCounts) comp.eventTriggerCounts = {};
        var week = Math.floor(comp.currentWeek);
        comp.flags.apEventQueue = comp.flags.apEventQueue.filter(function (eid) {
            var ev = (typeof DecisionNotifications !== "undefined" && DecisionNotifications.getAllNotificationsObjects
                ? DecisionNotifications.getAllNotificationsObjects() : allOf("events")).first(function (x) { return sameThing(x, eid); });
            if (!ev) return true;                                         // its mod isn't loaded: keep waiting
            if (comp.eventTriggerCounts[ev.id] || (EVENT_FLAGS[ev.id] && comp.flags[EVENT_FLAGS[ev.id]])) return false;   // already happened
            try {
                if (ev.date && week < General.getWeekFromDateString(ev.date, ev.ignoreGameLengthModifier)) return true;
                var trig = RELAXED_TRIGGERS[ev.id] || ev.trigger;
                if (typeof trig === "function" && !trig(comp)) return true;
                var n = typeof ev.getNotification === "function" ? ev.getNotification(comp) : ev.notification;
                comp.eventTriggerCounts[ev.id] = (comp.eventTriggerCounts[ev.id] || 0) + 1;
                if (n) comp.notifications.push(n);
                return false;
            } catch (err) { console.error("[GDT AP] modded event", eid, err); return true; }
        });
    }

    // Checks for modded genres, research and events (topics and platforms use the vanilla paths)
    function scanModdedLocations(comp, found) {
        var mc = AP.slotData.modded_content || {};
        var granted = comp.flags.apGranted || {};
        (mc.genres || []).forEach(function (n, i) {
            var made = (comp.gameLog || []).some(function (g) {
                return g && [g.genre, g.secondGenre].some(function (x) { return x && sameThing(x, n); });
            });
            if (made) found.push(MODDED_LOC_BASE.genres + i);
        });
        (mc.research || []).forEach(function (n, i) {
            var done = (comp.researchCompleted || []).some(function (r) { return r && sameThing(r, n) && !granted[r.id]; });
            if (done) found.push(MODDED_LOC_BASE.research + i);
        });
        (mc.events || []).forEach(function (n, i) {
            if (comp.eventTriggerCounts && comp.eventTriggerCounts[n]) found.push(MODDED_LOC_BASE.events + i);
        });
    }

    // ---- Consoles: early access, cancellations, fan builds and lawsuits ------------------------------
    // Per-save state in company.flags.apConsoles[console id] =
    //   { state: "early" | "fan" | "sued", start, share, gameId, gameRelease, retireNews, fanNews,
    //     held, extended, gone, holdNews, trapNews, endNews }
    //  * Receiving "Platform: X" includes X's dev licence (free).
    //  * Received before X launches -> "early": usable right away under its real name.
    //  * Held: while you have "Platform: X" and haven't released a game on it, X can't retire, either on its real
    //    date or from "Retire Platform: X". Once the game is out, any retirement that was waiting happens.
    //    Past its real date a held console is "extended" and keeps a market share of its own.
    //  * "Retire Platform: X" (once X's check is done) before X launches -> "cancelled before launch" news;
    //    after -> "discontinued".
    //  * X left the market before you had its item ("gone"), and the item arrives later -> "fan": a fan build
    //    under a legally distinct name. Releasing a game on it sends the check; after one week of sales the
    //    publisher sues: the build is gone for good and the game is pulled from the market.
    //  * Early, extended and fan consoles have no real sales history, so each gets a random market share (15-50%).
    var SHARE_MIN = 0.15, SHARE_MAX = 0.50;

    function consoleState(p, create) {
        var comp = company();
        if (!comp || !comp.flags || !p || !p.id) return null;
        if (!comp.flags.apConsoles) comp.flags.apConsoles = {};
        if (!comp.flags.apConsoles[p.id] && create) comp.flags.apConsoles[p.id] = {};
        return comp.flags.apConsoles[p.id] || null;
    }

    function ownShare(st) { return Boolean(st && (st.state === "early" || st.state === "fan" || st.extended)); }
    function overridden(p) { return ownShare(consoleState(p)); }

    function news(header, text, platform) {
        var comp = company();
        if (!comp || !comp.notifications || typeof Notification === "undefined") return;
        try {
            var n = new Notification({ header: header, text: text,
                type: (typeof NotificationType !== "undefined" && NotificationType.PlatformNews) || undefined });
            if (platform && typeof Platforms !== "undefined" && Platforms.getPlatformImage) {
                try { n.image = Platforms.getPlatformImage(platform, comp.currentWeek); } catch (e) {}
            }
            comp.notifications.push(n);
        } catch (e) { toast(header, text); }
    }

    function hookConsoles() {
        if (typeof Platforms === "undefined" || !Platforms.allPlatforms || Platforms._apConsolesHooked) return;
        Platforms._apConsolesHooked = true;
        Platforms.allPlatforms.forEach(function (p) { if (p && p.id && !AP.origNames[p.id]) AP.origNames[p.id] = p.name; });
        var origPub = Platforms.getPublishDate, origRet = Platforms.getRetireDate, origSize = Platforms.getMarketSizeForWeek;
        AP.realPublish = function (p) { return origPub.call(Platforms, p); };
        AP.realRetire = function (p) { return origRet.call(Platforms, p); };
        // early consoles and fan builds "launch" the week they appear; a fan build never retires (until the lawsuit)
        Platforms.getPublishDate = function (p) {
            var st = consoleState(p);
            return (st && (st.state === "early" || st.state === "fan")) ? st.start : origPub.apply(this, arguments);
        };
        Platforms.getRetireDate = function (p) {
            var st = consoleState(p), comp = company();
            var hold = st && (st.state === "fan" || st.held);   // fan builds and held consoles don't retire
            return (hold && comp) ? Math.floor(comp.currentWeek) + 1000 : origRet.apply(this, arguments);
        };
        // market size so that the console holds its share of the market: size = share / (1 - share) * everyone else
        Platforms.getMarketSizeForWeek = function (p, week, comp, flag) {
            var st = consoleState(p);
            if (!ownShare(st) || !comp) return origSize.apply(this, arguments);
            var others = 0;
            Platforms.getPlatformsOnMarket(comp).forEach(function (q) {
                if (q && q !== p && !overridden(q)) others += origSize.call(Platforms, q, week, comp, flag) || 0;
            });
            if (others <= 0) return 5E6 * (p.startAmount || 0.3);
            return others * st.share / (1 - st.share);
        };
    }

    // The game announces every console launch from its weekly loop ("Today the new game platform X by Y has been
    // released."). Hide it for multiworld consoles you don't have, were cancelled, got early, or were sued.
    function guardReleaseNews(comp) {
        var arr = comp.notifications;
        if (!arr || arr._apGuarded || typeof Platforms === "undefined" || !Platforms.allPlatforms) return;
        var push = arr.push;
        arr.push = function () {
            var keep = Array.prototype.filter.call(arguments, function (n) {
                var text = n && typeof n.text === "string" ? n.text : "";
                if (text.indexOf("has been released") === -1) return true;
                return !Platforms.allPlatforms.some(function (p) {
                    if (!p || !inSet(AP.apPlatforms, p)) return false;
                    if (text.indexOf(" " + (AP.origNames[p.id] || p.name) + " by ") === -1) return false;
                    var st = consoleState(p);           // early / fan / sued consoles had their own news already
                    if (st && st.held) return Boolean(st.state);
                    return !inSet(AP.unlockedPlats, p) || inSet(AP.retiredPlats, p) || Boolean(st && st.state);
                });
            });
            return keep.length ? push.apply(arr, keep) : arr.length;
        };
        arr._apGuarded = true;
    }

    function giveLicence(comp, p) {
        if (comp.licencedPlatforms && comp.licencedPlatforms.indexOf(p) === -1) comp.licencedPlatforms.push(p);
        if (comp.availablePlatforms) comp.availablePlatforms.remove(p);
    }

    function dropConsole(comp, p) {
        if (comp.licencedPlatforms) comp.licencedPlatforms.remove(p);
        if (comp.availablePlatforms) comp.availablePlatforms.remove(p);
    }

    // Take a game off the market for good. On load the game rebuilds a sales card for every game whose
    // currentSalesCash is below totalSalesCash, whatever soldOut says, so the totals must match as they do when
    // sales end normally. Also repairs games pulled by older versions, whose cards came back after loading.
    function pullGame(game) {
        if (!game) return;
        var hadCard = !game.soldOut || (game.currentSalesCash || 0) < (game.totalSalesCash || 0);
        game.soldOut = true;
        game.currentSalesRank = -1;
        game.nextSalesCash = undefined;
        if ((game.currentSalesCash || 0) < (game.totalSalesCash || 0)) game.totalSalesCash = game.currentSalesCash || 0;
        if (hadCard) {
            try { if (typeof UI !== "undefined" && UI.removeSalesCard) UI.removeSalesCard(game.id, true); } catch (e) {}
        }
    }

    function updateConsoles() {
        var comp = company();
        if (!comp || !comp.flags || !AP.realPublish) return;
        guardReleaseNews(comp);
        var now = Math.floor(comp.currentWeek);
        var found = foundList() || [];
        Platforms.allPlatforms.forEach(function (p) {
            if (!p || p.isCustom || !inSet(AP.apPlatforms, p)) return;
            var realName = AP.origNames[p.id] || p.name;
            var st = consoleState(p, true);
            var retired = inSet(AP.retiredPlats, p), have = inSet(AP.unlockedPlats, p);
            var pub = AP.realPublish(p), ret = AP.realRetire(p);
            var loc = AP.consoleLocs[key(p)[0]];
            var done = Boolean(loc && (AP.checked[loc] || found.indexOf(loc) !== -1));
            var fanName = FAN_NAMES[realName.toLowerCase()] || (realName + " Homebrew");
            if (!st.share) st.share = SHARE_MIN + Math.random() * (SHARE_MAX - SHARE_MIN);

            if (st.state === "sued") {
                if (p.name !== realName) p.name = realName;
                dropConsole(comp, p);
                if (st.gameId) pullGame((comp.gameLog || []).first(function (x) { return x && x.id === st.gameId; }));
                return;
            }

            // left the market before you had its item: a later item brings it back as a fan build
            if (!have && !done && now >= ret) st.gone = true;

            // held: no retirement, natural or trap, until you've released a game on it
            var wasHeld = Boolean(st.held);
            st.held = Boolean(have && !done && !st.gone && st.state !== "fan");
            st.extended = Boolean(st.held && now >= ret);
            if (st.held && now >= ret - 8 && !st.holdNews) {
                st.holdNews = true;
                news("Platform News", "{0} is taking the {1} off the market, but your studio managed to save enough of the dev kit for a single game.".format(p.company, realName), p);
            }
            if (st.held && retired && !st.trapNews && now < ret) {
                st.trapNews = true;
                news("Platform News", "{0} has pulled the plug on the {1}, but your studio managed to save enough of the dev kit for a single game.".format(p.company, realName), p);
            }
            if (wasHeld && !st.held && done && (retired || now >= ret) && !st.endNews) {
                st.endNews = true;
                st.retireNews = true;
                news("Platform News", "Your game for the {1} is out, and the last of the saved dev kit with it. The {1} is gone for good.".format(p.company, realName), p);
            }

            // a trap for a console that has already left the market does nothing, and says nothing
            if (retired && !st.held && now >= ret) st.retireNews = true;

            if (retired && done && !st.retireNews) {
                st.retireNews = true;
                // the trap only lands once you've released a game on it, so the console is always out by now
                news("Platform News", "Despite its release, {0} has unexpectedly pulled the {1} from the market. No new games will be published for it.".format(p.company, realName), p);
            }

            if (st.state !== "fan" && have && !done && st.gone) {
                st.state = "fan"; st.start = now;
                if (!st.fanNews) {
                    st.fanNews = true;
                    news("Platform News", "Fans have reverse-engineered {0} hardware and released the '{1}', a fan-made build anyone can develop for, no licence needed. {2} is not amused, and its lawyers are surely watching.".format(realName, fanName, p.company), p);
                }
            }

            if (st.state === "fan") {
                if (p.name !== fanName) p.name = fanName;
                giveLicence(comp, p);
                if (!st.gameId) {
                    var g = (comp.gameLog || []).first(function (x) {
                        return x && x.releaseWeek >= st.start && (x.platforms || []).some(function (q) { return q && q.id === p.id; });
                    });
                    if (g) { st.gameId = g.id; st.gameRelease = Math.floor(g.releaseWeek); }
                }
                // one week of sales (sales start the week after release), then the lawsuit
                if (st.gameId && now >= st.gameRelease + 2) {
                    var game = (comp.gameLog || []).first(function (x) { return x && x.id === st.gameId; });
                    st.state = "sued";
                    p.name = realName;
                    dropConsole(comp, p);
                    pullGame(game);
                    news("Lawsuit!", "{0} has sued the '{1}' fan build into oblivion. The build is gone for good, and '{2}' was pulled from the market after only one week of sales.".format(p.company, fanName, game ? game.title : "your game"), p);
                }
                return;
            }

            if ((retired && !st.held) || !have) { if (st.state === "early") delete st.state; dropConsole(comp, p); return; }

            // you have it: the item includes the dev licence
            if (now < pub) {
                if (st.state !== "early") {
                    st.state = "early"; st.start = now;
                    news("Platform News", "{0} has handed your studio an early {1} dev kit, licence included. Nobody else can publish for it yet.".format(p.company, realName), p);
                }
            } else if (st.state === "early" && now >= pub) {
                delete st.state;                  // the console is out for real now: normal market from here on
            }
            if (now < ret || st.held) giveLicence(comp, p);
            else dropConsole(comp, p);         // past its date: the game only retires a console on the exact week
        });
    }

    // ---- Game hooks ------------------------------------------------------------------------------
    function hookGame() {
        hookStaffTraining();
        if (typeof UI !== "undefined" && typeof UI.pickTopicClick === "function" && !UI._apPickHooked) {
            UI._apPickHooked = true;
            var origPick = UI.pickTopicClick;
            UI.pickTopicClick = function (a) {
                if (a === "research") AP.inResearchModal = true;
                else if (arguments.length === 0 || a === undefined || a === null) AP.inResearchModal = false;
                var comp = company();
                if (a !== "research" || !AP.connected || !comp || !comp.topics) return origPick.apply(this, arguments);
                // The picker disables every topic the company owns, but here an owned topic can still be an
                // unresearched check. While it draws, the company only "owns" what it has really researched.
                var owned = comp.topics;
                comp.topics = owned.filter(isResearched);
                try { return origPick.apply(this, arguments); } finally { comp.topics = owned; }
            };
        }
        if (typeof UI !== "undefined" && typeof UI.showModMismatchDialog === "function" && !UI._apMismatchHooked) {
            UI._apMismatchHooked = true;
            UI.showModMismatchDialog = function (cb) { if (typeof cb === "function") cb(); };
        }
        if (typeof General !== "undefined") {
            // topics: research shows what you haven't researched; making a game only offers AP-unlocked topics
            if (typeof General.getTopicOrder === "function" && !General._apTopicHooked) {
                General._apTopicHooked = true;
                var origOrder = General.getTopicOrder;
                General._apOrigTopicOrder = origOrder;
                General.getTopicOrder = function () {
                    var list = origOrder.apply(this, arguments) || [];
                    return list.filter(function (t) {
                        if (!t) return false;
                        if (AP.inResearchModal) return !isResearched(t);
                        if (inSet(AP.controlledTopics, t)) return inSet(AP.unlockedTopics, t) || isBought(t);
                        var comp = company();   // not in this seed: list it only if owned, or it draws as an empty "?"
                        return !AP.connected || !comp || !comp.topics || comp.topics.indexOf(t) !== -1;
                    });
                };
            }
            // Research is the check, the Topic item is the unlock: a topic you received or started with must stay
            // researchable. The game's own list skips every topic the company already has, so it is rebuilt here.
            if (typeof General.getTopicsAvailableForResearch === "function" && !General._apResAvailHooked) {
                General._apResAvailHooked = true;
                General.getTopicsAvailableForResearch = function (comp) {
                    var order = (General._apOrigTopicOrder || General.getTopicOrder).call(General, comp) || [];
                    var busy = (typeof GameManager !== "undefined" && GameManager.currentResearches) || [];
                    var visible = (typeof Research !== "undefined" && Research.TOPICS_VISIBLE) || 4;
                    var out = [];
                    for (var i = 0; i < order.length && out.length < visible; i++) {
                        var t = order[i];
                        if (!t || isResearched(t)) continue;
                        if (busy.filter(function (r) { return r.topicId === t.id; }).length > 0) continue;
                        out.push(t);
                    }
                    return out;
                };
            }
            if (typeof General.getAvailableGenres === "function" && !General._apGenreHooked) {
                General._apGenreHooked = true;
                var origGenres = General.getAvailableGenres;
                General.getAvailableGenres = function () {
                    var list = origGenres.apply(this, arguments) || [];
                    if (!AP.connected) return list;
                    // The Genre item is the unlock, and the "Casual games" research is only a check, so start from every
                    // genre: the game's own list would hide Casual until it's researched, even with the item.
                    var filtered = GameGenre.getAll().filter(function (g) {
                        return inSet(AP.controlledGenres, g) ? inSet(AP.unlockedGenres, g) : list.indexOf(g) !== -1;
                    });
                    return filtered.length > 0 ? filtered : list;
                };
            }
        }
        if (typeof Platforms !== "undefined" && typeof Platforms.getPlatforms === "function" && !Platforms._apPlatHooked) {
            Platforms._apPlatHooked = true;
            var origPlats = Platforms.getPlatforms;
            Platforms.getPlatforms = function () {
                var list = origPlats.apply(this, arguments) || [];
                var filtered = list.filter(function (p) {
                    if (!inSet(AP.apPlatforms, p)) return true;        // not part of the multiworld: vanilla
                    var st = consoleState(p);
                    if (st && st.state === "sued") return false;       // sued into oblivion
                    if (st && st.state === "fan") return true;         // the fan build
                    if (st && st.held) return true;                     // waiting on your game: can't retire
                    if (inSet(AP.retiredPlats, p)) return false;
                    return inSet(AP.unlockedPlats, p);
                });
                return filtered.length > 0 ? filtered : list;
            };
        }
        // console news: hide the stories about consoles the multiworld controls (see AP_PLATFORM_STORIES)
        if (typeof Media !== "undefined" && typeof Media.getScheduledNotifications === "function" && !Media._apNewsHooked) {
            Media._apNewsHooked = true;
            var origNews = Media.getScheduledNotifications;
            Media.getScheduledNotifications = function (comp) {
                if (comp && comp.scheduledStoriesShown) {
                    AP_PLATFORM_STORIES.forEach(function (id) {
                        if (comp.scheduledStoriesShown.indexOf(id) === -1) comp.scheduledStoriesShown.push(id);
                    });
                }
                return origNews.apply(this, arguments);
            };
        }
        // offices: each "move office" offer needs one more Progressive Office Upgrade
        if (typeof DecisionNotifications !== "undefined" && !DecisionNotifications._apOfficeHooked) {
            DecisionNotifications._apOfficeHooked = true;
            // story events: the moment the game builds the event's notification, it has happened
            Object.keys(DecisionNotifications).forEach(function (k) {
                var dn = DecisionNotifications[k];
                if (!dn || !EVENT_LOCS[dn.id] || typeof dn.getNotification !== "function") return;
                var origGet = dn.getNotification, loc = EVENT_LOCS[dn.id];
                dn.getNotification = function () {
                    try { markFound([loc]); } catch (e) {}
                    return origGet.apply(this, arguments);
                };
            });
            var spy = DecisionNotifications.industrialSpyTopic;
            if (spy && typeof spy.complete === "function") {
                var origSpy = spy.complete;
                spy.complete = function (choice) {
                    var comp = company(), id = comp && comp.flags && comp.flags.industrialSpyTopicRef;
                    var result = origSpy.apply(this, arguments);
                    if (choice === 0 && id) recordBoughtTopic(comp, id);
                    return result;
                };
            }
            [["moveToLevel2", 1], ["moveToLevel3", 2], ["moveToLevel4", 3]].forEach(function (pair) {
                var dn = DecisionNotifications[pair[0]];
                if (!dn || typeof dn.trigger !== "function") return;
                var orig = dn.trigger;
                dn.trigger = function () { return AP.officeUpgrades >= pair[1] && orig.apply(this, arguments); };
            });
        }
        // achievements fired directly by the game (posters, easter eggs, end of game, famous hire)
        if (typeof Achievements !== "undefined" && typeof Achievements.activate === "function" && !Achievements._apHooked) {
            Achievements._apHooked = true;
            var origActivate = Achievements.activate;
            Achievements.activate = function (a) {
                try { if (a && ACHIEVEMENT_LOCS[a.id]) markFound([ACHIEVEMENT_LOCS[a.id]]); } catch (e) {}
                return origActivate.apply(this, arguments);
            };
        }
        // topic research -> check
        if (typeof GDT !== "undefined" && GDT.on && GDT.eventKeys && !GDT._apResearchHooked) {
            GDT._apResearchHooked = true;
            GDT.on(GDT.eventKeys.gameplay.researchCompleted, function (e) {
                try {
                    var r = e && e.researchItem;
                    if (r) noteResearchCheck(r);
                    if (!r || r.id !== "New Topic" || !r.topicId || typeof Topics === "undefined") return;
                    var t = Topics.topics.first(function (x) { return x && x.id === r.topicId; });
                    if (!t) return;
                    key(t).forEach(function (k) { AP.researchedTopics[k] = true; });
                    var comp = company();
                    if (comp && comp.flags) {
                        if (!comp.flags.apResearched) comp.flags.apResearched = [];
                        if (comp.flags.apResearched.indexOf(key(t)[1]) === -1) comp.flags.apResearched.push(key(t)[1]);
                        // the game adds the topic again even if the multiworld already gave it: keep one copy
                        if (comp.topics) {
                            var seen = [];
                            comp.topics = comp.topics.filter(function (x) { if (seen.indexOf(x) !== -1) return false; seen.push(x); return true; });
                        }
                    }
                    var k = key(t), loc = TOPIC_NAME_TO_LOC[k[0]] || TOPIC_NAME_TO_LOC[k[1]];
                    if (loc) markFound([loc]);
                } catch (err) { console.error("[GDT AP] researchCompleted", err); }
            });
        }
    }

    // ---- Research badges ([AP: player] over each researchable topic) ------------------------------
    function updateResearchBadges() {
        if (typeof Topics === "undefined" || !Topics.topics || typeof $ === "undefined") return;
        $(".topicButtonText:visible").each(function () {
            var txtEl = $(this), card = txtEl.parent();
            var orig = txtEl.attr("data-ap-orig");
            if (!orig) { orig = txtEl.text().trim(); txtEl.attr("data-ap-orig", orig); }
            var badge = card.find(".ap-scout-tag");
            var t = (AP.inResearchModal && orig && orig !== "?")
                ? Topics.topics.first(function (x) { return x && (x.name === orig || x.id === orig); }) : null;
            var k = t ? key(t) : null;
            var info = k ? AP.scoutedLocations[TOPIC_NAME_TO_LOC[k[0]] || TOPIC_NAME_TO_LOC[k[1]]] : null;
            if (!info) { if (badge.length) badge.remove(); return; }
            // Deliberately vague: only WHO gets it, never what it is, so traps and console retirements can't be dodged.
            var pName = (AP.players[info.player] && AP.players[info.player].name) || ("Player " + info.player);
            var desired = info.player === AP.mySlot ? "[AP: Something for you]" : ("[AP: Something for " + pName + "]");
            if (badge.length === 0) {
                if (card.css("position") === "static") card.css("position", "relative");
                badge = $('<div class="ap-scout-tag" style="position:absolute;top:2px;left:2px;right:2px;background:rgba(15,23,42,0.92);color:#38bdf8;font-size:9.5px;line-height:1.1;padding:2px 3px;border-radius:3px;pointer-events:none;z-index:5;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;"></div>');
                card.append(badge);
            }
            if (badge.text() !== desired) badge.text(desired);
        });
    }

    setInterval(function () {
        try {
            hookGame();
            hookConsoles();
            if (!AP.connected) { updateSaveWarning(true); return; }
            var belongs = saveBelongs();
            updateSaveWarning(belongs);
            if (!belongs) return;
            gateFeatures(company());
            cleanEngineParts(company());
            updateConsoles();
            fireQueuedEvents();
            applyNewItems();
            enforceStaffCap();
            syncCompanyTopics();
            scanLocations();
            updateResearchBadges();
        } catch (e) { console.error("[GDT AP] tick", e); }
    }, 250);

    // ---- Connection --------------------------------------------------------------------------------
    function handlePacket(p, ui) {
        if (p.cmd === "RoomInfo") {
            AP.seedName = p.seed_name || "";
        } else if (p.cmd === "Connected") {
            AP.connecting = false; AP.connected = true;
            AP.mySlot = p.slot; AP.players = p.slot_info || {}; AP.slotData = p.slot_data || {};
            AP.checked = {}; AP.goalSent = false;
            (p.checked_locations || []).forEach(function (id) { AP.checked[id] = true; });
            AP.seedLocations = {};
            (p.checked_locations || []).concat(p.missing_locations || []).forEach(function (id) { AP.seedLocations[id] = true; });
            ui.connected();
            registerModded();
            rebuildUnlocks();
            sendPacket({ cmd: "LocationScouts", locations: Object.keys(AP.seedLocations).map(Number), create_as_hint: 0 });
            var games = [];
            for (var pid in AP.players) {
                if (AP.players.hasOwnProperty(pid) && AP.players[pid].game && games.indexOf(AP.players[pid].game) === -1) games.push(AP.players[pid].game);
            }
            sendPacket({ cmd: "GetDataPackage", games: games });
            toast("Archipelago", "Connected to the multiworld!");
        } else if (p.cmd === "ConnectionRefused") {
            ui.refused("Refused: " + (p.errors || []).join(", "));
        } else if (p.cmd === "LocationInfo" && p.locations) {
            p.locations.forEach(function (loc) { AP.scoutedLocations[loc.location] = loc; });
        } else if (p.cmd === "DataPackage" && p.data && p.data.games) {
            for (var g in p.data.games) {
                if (!p.data.games.hasOwnProperty(g)) continue;
                var idMap = {}, n2i = p.data.games[g].item_name_to_id || {};
                for (var n in n2i) if (n2i.hasOwnProperty(n)) idMap[n2i[n]] = n;
                AP.itemNamesByGame[g] = idMap;
            }
        } else if (p.cmd === "ReceivedItems" && p.items) {
            if (p.index === 0) AP.receivedIds = [];
            if (p.index !== AP.receivedIds.length) {          // out of sync: ask for everything again
                sendPacket({ cmd: "Sync" });
                return;
            }
            p.items.forEach(function (it) { AP.receivedIds.push(it.item); });
            rebuildUnlocks();
        } else if (p.cmd === "RoomUpdate" && p.checked_locations) {
            p.checked_locations.forEach(function (id) { AP.checked[id] = true; });
        }
    }

    function buildOverlay() {
        if (!document.body || document.getElementById("gdt-ap-box")) return;
        var box = document.createElement("div");
        box.id = "gdt-ap-box";
        box.style.cssText = "position:fixed;top:10px;left:10px;z-index:99999;background:rgba(20,24,32,0.92);color:#fff;padding:10px;border-radius:6px;font-family:sans-serif;font-size:12px;width:250px;border:1px solid #4a90e2;";
        var title = document.createElement("div");
        title.style.cssText = "font-weight:bold;margin-bottom:6px;cursor:pointer;";
        title.textContent = "GDT Archipelago (Click or F1 to hide)";
        var st = document.createElement("div");
        st.style.cssText = "margin-bottom:6px;color:#aad;";
        st.textContent = "Disconnected";
        var goalLine = document.createElement("div");
        goalLine.id = "gdt-ap-goal";
        goalLine.style.cssText = "margin-bottom:6px;color:#fd6;font-size:11px;";
        function input(value, placeholder, type) {
            var el = document.createElement("input");
            el.value = value; el.placeholder = placeholder; if (type) el.type = type;
            el.style.cssText = "width:100%;margin-bottom:4px;box-sizing:border-box;";
            return el;
        }
        var saved = {};
        try { saved = JSON.parse(localStorage.getItem("gdt-ap-connection") || "{}"); } catch (e) {}
        var inUrl = input(saved.url || "archipelago.gg:", "archipelago.gg:port");
        var inSlot = input(saved.slot || "", "Slot name");
        var inPass = input("", "Password", "password");
        var btn = document.createElement("button");
        btn.textContent = "Connect";
        btn.style.cssText = "width:100%;padding:4px;cursor:pointer;";
        // "Export modded content": the YAML block for the modded_content option (works without connecting)
        var exportBtn = document.createElement("button");
        exportBtn.textContent = "Export modded content";
        exportBtn.style.cssText = "width:100%;padding:4px;margin-top:4px;cursor:pointer;";
        var exportBox = document.createElement("textarea");
        exportBox.readOnly = true;
        exportBox.style.cssText = "display:none;width:100%;height:110px;margin-top:4px;box-sizing:border-box;font-family:monospace;font-size:10px;";
        exportBtn.onclick = function () {
            var text = exportModdedContent();
            exportBox.value = text;
            exportBox.style.display = "block";
            exportBox.select();
            var copied = false;
            try { require("nw.gui").Clipboard.get().set(text, "text"); copied = true; } catch (e) {}
            if (!copied) { try { copied = document.execCommand("copy"); } catch (e) {} }
            exportBtn.textContent = copied ? "Copied! Paste under \"Game Dev Tycoon:\" in your YAML" : "Copy the text below into your YAML";
        };
        var saveBox = document.createElement("div");
        saveBox.id = "gdt-ap-save";
        saveBox.style.cssText = "display:none;margin-bottom:6px;padding:5px;background:#7f1d1d;font-size:12px;";
        saveBox.textContent = "This save isn't part of this multiworld, so nothing is being sent or received. "
            + "Start a new game, or:";
        var useSave = document.createElement("button");
        useSave.id = "gdt-ap-use-save";
        useSave.textContent = "Use this save";
        useSave.style.cssText = "display:block;width:100%;margin-top:4px;padding:3px;cursor:pointer;";
        useSave.onclick = useThisSave;
        saveBox.appendChild(useSave);
        [title, st, goalLine, saveBox, inUrl, inSlot, inPass, btn, exportBtn, exportBox].forEach(function (el) { box.appendChild(el); });
        document.body.appendChild(box);

        var miniBtn = document.createElement("button");
        miniBtn.textContent = "AP";
        miniBtn.style.cssText = "display:none;position:fixed;top:10px;left:10px;z-index:99999;background:#1e293b;color:#fff;border:1px solid #4a90e2;border-radius:4px;padding:4px 8px;cursor:pointer;font-size:11px;";
        document.body.appendChild(miniBtn);
        function toggleBox() {
            var hide = box.style.display !== "none";
            box.style.display = hide ? "none" : "block";
            miniBtn.style.display = hide ? "block" : "none";
        }
        function showBox() { if (box.style.display === "none") toggleBox(); }
        function hideBox() { if (box.style.display !== "none") toggleBox(); }
        AP.showBox = showBox;
        title.onclick = toggleBox;
        miniBtn.onclick = toggleBox;
        document.addEventListener("keydown", function (e) {
            if (e.key === "F1" || e.keyCode === 112) { e.preventDefault(); toggleBox(); }
        }, true);

        var retry = { wanted: false, refused: false, timer: null, delay: 2000 };
        var ui = {
            refused: function (msg) { retry.refused = true; retry.wanted = false; ui.error(msg); showBox(); },
            connected: function () {
                btn.textContent = "Disconnect"; st.textContent = "Connected as " + inSlot.value.trim(); st.style.color = "#6f6";
                try {   // remembered only once it works; the password never is
                    localStorage.setItem("gdt-ap-connection", JSON.stringify({ url: inUrl.value.trim(), slot: inSlot.value.trim() }));
                } catch (e) {}
                miniBtn.style.borderColor = "#6f6";
                hideBox();
            },
            error: function (msg) { AP.connecting = false; btn.textContent = "Connect"; st.textContent = msg; st.style.color = "#f66"; },
            closed: function () { AP.connecting = false; AP.connected = false; btn.textContent = "Connect"; if (st.style.color !== "#f66") { st.textContent = "Disconnected"; st.style.color = "#aad"; } }
        };

        // Keeps the connection alive: tries wss then ws when no scheme is given, and retries until refused or stopped.
        function openSocket(urls, attempt, slot) {
            var loggedIn = false;
            AP.connecting = true;
            btn.textContent = "Connecting..."; st.textContent = "Connecting..."; st.style.color = "#aad";
            var ws;
            try {
                ws = new WebSocket(urls[attempt % urls.length]);
            } catch (err) {
                retry.wanted = false;
                ui.error("Error: " + err.message);
                return;
            }
            AP.ws = ws;
            ws.onopen = function () {
                sendPacket({
                    cmd: "Connect", password: inPass.value, game: "Game Dev Tycoon", name: slot,
                    uuid: "gdt-ap-" + slot, version: { major: 0, minor: 6, build: 0, class: "Version" },
                    items_handling: 7, tags: ["AP"], slot_data: true
                });
            };
            ws.onmessage = function (ev) {
                var pkts = JSON.parse(ev.data);
                for (var i = 0; i < pkts.length; i++) {
                    try { handlePacket(pkts[i], ui); } catch (e) { console.error("[GDT AP] packet", pkts[i].cmd, e); }
                }
                if (AP.connected) { loggedIn = true; retry.delay = 2000; }
            };
            ws.onclose = function () {
                if (AP.ws !== ws) return;
                ui.closed();
                if (!retry.wanted || retry.refused) return;
                var wait = retry.delay;
                retry.delay = Math.min(retry.delay * 2, 30000);
                btn.textContent = "Stop retrying";
                st.textContent = "Connection lost. Retrying in " + (wait / 1000) + "s...";
                st.style.color = "#fbbf24";
                retry.timer = setTimeout(function () {
                    if (retry.wanted) openSocket(urls, loggedIn ? attempt : attempt + 1, slot);
                }, wait);
            };
        }

        btn.onclick = function () {
            if (AP.connected || AP.connecting || retry.wanted) {
                retry.wanted = false;
                clearTimeout(retry.timer);
                if (AP.ws) { try { AP.ws.close(); } catch (e) {} }
                AP.connected = false; AP.connecting = false;
                btn.textContent = "Connect"; st.textContent = "Disconnected"; st.style.color = "#aad";
                return;
            }
            var url = inUrl.value.trim(), slot = inSlot.value.trim();
            if (!slot) { ui.error("Enter your slot name first."); return; }
            if (/:$/.test(url)) { ui.error("Add the room's port after the colon."); return; }
            retry.wanted = true; retry.refused = false; retry.delay = 2000;
            openSocket(url.indexOf("://") === -1 ? ["wss://" + url, "ws://" + url] : [url], 0, slot);
        };
        if (saved.url && saved.slot && !/:$/.test(saved.url)) btn.click();   // reconnect to the last room
    }

    var uiTimer = setInterval(function () {
        if (document.body) { clearInterval(uiTimer); buildOverlay(); }
    }, 250);
})();
