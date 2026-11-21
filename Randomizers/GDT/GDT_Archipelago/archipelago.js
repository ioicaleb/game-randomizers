;(function () {
    "use strict";
    // ---------------------------------------------------------------------------------------------
    // Game Dev Tycoon <-> Archipelago client.
    // Everything this mod needs lives in this one file: the mod loader only loads package.json "main".
    // ITEM_NAMES and LOCATION_IDS are rewritten from gdt/Items.py and gdt/Locations.py by ../build.py,
    // so the two sides can't drift apart. Don't edit those two lines by hand.
    // ---------------------------------------------------------------------------------------------
    var ITEM_NAMES = {"20000": "Genre: Action", "20001": "Genre: RPG", "20002": "Genre: Simulation", "20003": "Genre: Strategy", "20004": "Genre: Casual", "20005": "Genre: Adventure", "20010": "Topic: Sports", "20011": "Topic: Military", "20012": "Topic: Medieval", "20013": "Topic: Space", "20014": "Topic: Racing", "20015": "Topic: Fantasy", "20016": "Topic: Pirate", "20017": "Topic: Sci-Fi", "20018": "Topic: Airplane", "20019": "Topic: Dungeon", "20020": "Topic: Martial Arts", "20021": "Topic: History", "20022": "Topic: Horror", "20023": "Topic: Business", "20024": "Topic: Transport", "20025": "Topic: Comedy", "20026": "Topic: Ninja", "20027": "Topic: Romance", "20028": "Topic: Movies", "20029": "Topic: Spy", "20030": "Topic: Detective", "20031": "Topic: Cyberpunk", "20032": "Topic: UFO", "20033": "Topic: Hospital", "20034": "Topic: Evolution", "20035": "Topic: Time Travel", "20036": "Topic: Life", "20037": "Topic: Virtual Pet", "20038": "Topic: Vocabulary", "20039": "Topic: Hunting", "20040": "Topic: Law", "20041": "Topic: Game Dev", "20042": "Topic: City", "20043": "Topic: School", "20044": "Topic: Fashion", "20045": "Topic: Zombies", "20046": "Topic: Hacking", "20047": "Topic: Government", "20048": "Topic: Prison", "20049": "Topic: Surgery", "20050": "Topic: Rhythm", "20051": "Topic: Superheroes", "20052": "Topic: Post Apocalyptic", "20053": "Topic: Alternate History", "20054": "Topic: Vampire", "20055": "Topic: Werewolf", "20056": "Topic: Aliens", "20057": "Topic: Wild West", "20058": "Topic: Cooking", "20059": "Topic: Farming", "20060": "Topic: Crime", "20061": "Topic: Disasters", "20062": "Topic: Assassin", "20063": "Topic: Thief", "20064": "Topic: Colonization", "20065": "Topic: Construction", "20066": "Topic: Mythology", "20067": "Topic: Abstract", "20068": "Topic: Mad Science", "20069": "Topic: Extreme Sports", "20070": "Topic: Dystopian", "20071": "Topic: Expedition", "20072": "Topic: Technology", "20100": "Platform: TES", "20101": "Platform: Master V", "20102": "Platform: Gameling", "20103": "Platform: Vena Gear", "20104": "Platform: Vena Oasis", "20105": "Platform: Super TES", "20106": "Platform: PlaySystem", "20107": "Platform: TES 64", "20108": "Platform: Dreamvast", "20109": "Platform: PlaySystem 2", "20110": "Platform: mBox", "20111": "Platform: Game Sphere", "20112": "Platform: GS", "20113": "Platform: PPS", "20114": "Platform: mBox 360", "20115": "Platform: PlaySystem 3", "20116": "Platform: Nuu", "20117": "Platform: grPhone", "20118": "Platform: grPad", "20119": "Platform: mPad", "20120": "Platform: Wuu", "20121": "Platform: OYA", "20122": "Platform: mBox One", "20123": "Platform: PlaySystem 4", "20150": "Progressive Office Upgrade", "20151": "Progressive Staff License", "20160": "Investor Cash Grant (+$250K)", "20161": "Research Bundle (+25 RP)", "20162": "Hype Campaign (+50 Hype)", "20163": "Staff Design Training (+100 Design)", "20164": "Staff Tech Workshop (+100 Tech)", "20165": "Staff Speed Bootcamp (+100 Speed)", "20166": "Staff Research Seminar (+100 Research)", "20200": "2D Graphics V2", "20201": "2D Graphics V3", "20202": "3D Graphics V1", "20203": "3D Graphics V2", "20204": "3D Graphics V3", "20205": "3D Graphics V4", "20206": "3D Graphics V5", "20207": "Mono Sound", "20208": "Stereo Sound", "20209": "Surround Sound", "20210": "Soundtrack", "20211": "Savegame", "20212": "Simple Cutscenes", "20213": "Advanced Cutscenes", "20214": "Full Motion Video", "20215": "Simple A.I.", "20216": "A.I. Companions", "20217": "Self-learning A.I.", "20218": "Linear Story", "20219": "Branching Story", "20220": "Open World", "20221": "Basic Physics", "20222": "Advanced Physics", "20223": "Multiplayer", "20224": "Online Play", "20225": "Cooperative Play", "20226": "Day/Night Cycle", "20227": "Realistic Weather", "20228": "Mod Support", "20229": "Visorius VR Support", "20400": "Retire Platform: TES", "20401": "Retire Platform: Master V", "20402": "Retire Platform: Gameling", "20403": "Retire Platform: Vena Gear", "20404": "Retire Platform: Vena Oasis", "20405": "Retire Platform: Super TES", "20406": "Retire Platform: PlaySystem", "20407": "Retire Platform: TES 64", "20408": "Retire Platform: Dreamvast", "20409": "Retire Platform: PlaySystem 2", "20410": "Retire Platform: mBox", "20411": "Retire Platform: Game Sphere", "20412": "Retire Platform: GS", "20413": "Retire Platform: PPS", "20414": "Retire Platform: mBox 360", "20415": "Retire Platform: PlaySystem 3", "20416": "Retire Platform: Nuu", "20417": "Retire Platform: grPhone", "20418": "Retire Platform: grPad", "20419": "Retire Platform: mPad", "20420": "Retire Platform: Wuu", "20421": "Retire Platform: OYA", "20422": "Retire Platform: mBox One", "20423": "Retire Platform: PlaySystem 4"};
    var LOCATION_IDS = [10001, 10002, 10003, 10004, 10005, 10006, 10007, 10008, 10009, 10010, 10011, 10012, 10013, 10101, 10102, 10103, 10104, 10105, 10106, 10107, 10108, 10109, 10110, 10201, 10202, 10203, 10204, 10205, 10206, 10207, 10400, 10401, 10402, 10403, 10404, 10405, 10406, 10407, 10408, 10409, 10410, 10411, 10412, 10413, 10414, 10415, 10416, 10417, 10418, 10419, 10420, 10421, 10422, 10423, 10424, 10425, 10426, 10427, 10428, 10429, 10500, 10501, 10502, 10503, 10504, 10505, 10506, 10507, 10508, 10509, 10510, 10511, 10512, 10513, 10514, 10515, 10516, 10517, 10518, 10519, 10520, 10521, 10522, 10523, 10524, 10525, 10526, 10527, 10528, 10529, 10530, 10531, 10532, 10533, 10534, 10535, 10536, 10537, 10538, 10539, 10540, 10541, 10542, 10543, 10544, 10545, 10546, 10547, 10548, 10549, 10550, 10551, 10552, 10553, 10554, 10555, 10556, 10557, 10558, 10559, 10560, 10561, 10562, 10600, 10601, 10602, 10603, 10604, 10605, 10606, 10607, 10608, 10609, 10610, 10611, 10612, 10613, 10614, 10615, 10616, 10617, 10618, 10619, 10620, 10621, 10622, 10623, 10624, 10625, 10700, 10701, 10702, 10703, 10704, 10705, 10706, 10707, 10708, 10709, 10710, 10711, 10800, 10801, 10802, 10803, 10804, 10805, 10810, 10811, 10812];

    var CASH = [[10001, 1e5], [10002, 2.5e5], [10003, 5e5], [10004, 1e6], [10005, 2.5e6], [10006, 5e6], [10007, 1e7],
                [10008, 2.5e7], [10009, 5e7], [10010, 1e8], [10011, 2.5e8], [10012, 5e8], [10013, 1e9]];
    var FANS = [[10101, 1e3], [10102, 5e3], [10103, 1e4], [10104, 2.5e4], [10105, 5e4], [10106, 1e5], [10107, 2.5e5],
                [10108, 5e5], [10109, 1e6], [10110, 5e6]];
    var RELEASES = [[10201, 1], [10202, 3], [10203, 5], [10204, 10], [10205, 15], [10206, 20], [10207, 30]];
    var ENGINE_FEATURE_BASE = 10400, ENGINE_FEATURE_COUNT = 30;
    var TOPIC_BASE = 10500;
    var HIRE_BASE = 10800, HIRE_COUNT = 6;
    var GAME_SIZE_LOCS = { "MediumSizeGames": 10810, "LargeGames": 10811, "AAA": 10812 };

    // game topic id/name (lower case) -> location; the game spells Rhythm's id "Rythm"
    var TOPIC_NAMES = ["sports", "military", "medieval", "space", "racing", "fantasy", "pirate", "sci-fi", "airplane", "dungeon",
        "martial arts", "history", "horror", "business", "transport", "comedy", "ninja", "romance", "movies", "spy", "detective",
        "cyberpunk", "ufo", "hospital", "evolution", "time travel", "life", "virtual pet", "vocabulary", "hunting", "law", "game dev",
        "city", "school", "fashion", "zombies", "hacking", "government", "prison", "surgery", "rhythm", "superheroes",
        "post apocalyptic", "alternate history", "vampire", "werewolf", "aliens", "wild west", "cooking", "farming", "crime",
        "disasters", "assassin", "thief", "colonization", "construction", "mythology", "abstract", "mad science", "extreme sports",
        "dystopian", "expedition", "technology"];
    var TOPIC_NAME_TO_LOC = { "rythm": TOPIC_BASE + 40 };
    TOPIC_NAMES.forEach(function (n, i) { TOPIC_NAME_TO_LOC[n] = TOPIC_BASE + i; });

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
        inResearchModal: false, goalSent: false
    };
    for (var iid in ITEM_NAMES) {
        if (ITEM_NAMES[iid].indexOf("Platform: ") === 0) AP.apPlatforms[ITEM_NAMES[iid].substring(10).toLowerCase()] = true;
    }

    function company() { return (typeof GameManager !== "undefined" && GameManager.company) ? GameManager.company : null; }
    function key(o) { return [String(o && o.name || "").toLowerCase().trim(), String(o && o.id || "").toLowerCase().trim()]; }
    function inSet(set, o) { var k = key(o); return Boolean(set[k[0]] || set[k[1]]); }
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

    // ---- Locations -------------------------------------------------------------------------------
    // Found locations are stored in the save (company.flags.apFound) so nothing is lost while offline.
    function foundList() {
        var comp = company();
        if (!comp) return null;
        if (!comp.flags.apFound) comp.flags.apFound = [];
        return comp.flags.apFound;
    }

    function markFound(ids) {
        var list = foundList();
        if (!list) return;
        for (var i = 0; i < ids.length; i++) {
            if (ids[i] && list.indexOf(ids[i]) === -1) list.push(ids[i]);
        }
        flushFound();
    }

    function flushFound() {
        var list = foundList();
        if (!AP.connected || !list) return;
        var out = list.filter(function (id) { return !AP.checked[id]; });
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
            if (r.v !== undefined && !granted[r.id]) engineDone++;
        });
        for (i = 0; i < Math.min(ENGINE_FEATURE_COUNT, engineDone); i++) found.push(ENGINE_FEATURE_BASE + i);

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
        });
    }

    function grantResearch(comp, researchId) {
        if (typeof Research === "undefined" || !Research.getAllItems) return;
        var r = Research.getAllItems().first(function (x) { return x && x.id === researchId; });
        if (!r) { console.warn("[GDT AP] unknown research", researchId); return; }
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
                if (ENGINE_ITEM_RESEARCH[id]) {
                    grantResearch(comp, ENGINE_ITEM_RESEARCH[id]);
                } else if (n.indexOf("Cash Grant") !== -1) {
                    if (typeof comp.adjustCash === "function") comp.adjustCash(250000, "Archipelago Grant");
                    else comp.cash += 250000;
                } else if (n.indexOf("Research Bundle") !== -1) {
                    comp.researchPoints = (comp.researchPoints || 0) + 25;
                    if (typeof VisualsManager !== "undefined" && VisualsManager.updatePoints) VisualsManager.updatePoints();
                } else if (n.indexOf("Hype Campaign") !== -1) {
                    if (comp.currentGame) comp.currentGame.hypePoints = (comp.currentGame.hypePoints || 0) + 50;
                    else comp.flags.nextGameHypeBonus = (comp.flags.nextGameHypeBonus || 0) + 50;
                } else {
                    var field = n.indexOf("Design Training") !== -1 ? "designFactor" : n.indexOf("Tech Workshop") !== -1 ? "technologyFactor"
                        : n.indexOf("Speed Bootcamp") !== -1 ? "speedFactor" : n.indexOf("Research Seminar") !== -1 ? "researchFactor" : null;
                    if (field) (comp.staff || []).forEach(function (s) {
                        if (typeof s[field] === "number") s[field] += 100 / 500;   // the UI shows factor * 500 as points
                    });
                }
            } catch (e) { console.error("[GDT AP] applying item", n, e); }
            if (batch <= 5) toast("Archipelago", "Received " + n + "!");
        }
        comp.flags.apItemIndex = AP.receivedIds.length;
        if (typeof UI !== "undefined" && UI.updateStatusBar) { try { UI.updateStatusBar(comp); } catch (e) {} }
    }

    // Hiring cap: the game's own cap (1, 5 after Staff Management, 7 in the studio) limited by licenses.
    function enforceStaffCap() {
        var comp = company();
        if (!comp || !comp.researchCompleted) return;
        var vanilla = comp.currentLevel >= 4 ? 7
            : (comp.researchCompleted.some(function (r) { return r && r.id === "Management1"; }) ? 5 : 1);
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

    // ---- Game hooks ------------------------------------------------------------------------------
    function hookGame() {
        if (typeof UI !== "undefined" && typeof UI.pickTopicClick === "function" && !UI._apPickHooked) {
            UI._apPickHooked = true;
            var origPick = UI.pickTopicClick;
            UI.pickTopicClick = function (a) {
                if (a === "research") AP.inResearchModal = true;
                else if (arguments.length === 0 || a === undefined || a === null) AP.inResearchModal = false;
                return origPick.apply(this, arguments);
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
                General.getTopicOrder = function () {
                    var list = origOrder.apply(this, arguments) || [];
                    return list.filter(function (t) {
                        return t && (AP.inResearchModal ? !inSet(AP.researchedTopics, t) : inSet(AP.unlockedTopics, t));
                    });
                };
            }
            if (typeof General.getTopicsAvailableForResearch === "function" && !General._apResAvailHooked) {
                General._apResAvailHooked = true;
                var origAvail = General.getTopicsAvailableForResearch;
                General.getTopicsAvailableForResearch = function () {
                    return (origAvail.apply(this, arguments) || []).filter(function (t) { return t && !inSet(AP.researchedTopics, t); });
                };
            }
            if (typeof General.getAvailableGenres === "function" && !General._apGenreHooked) {
                General._apGenreHooked = true;
                var origGenres = General.getAvailableGenres;
                General.getAvailableGenres = function () {
                    var list = origGenres.apply(this, arguments) || [];
                    var filtered = list.filter(function (g) { return inSet(AP.unlockedGenres, g); });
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
                    if (inSet(AP.retiredPlats, p)) return false;
                    if (!inSet(AP.apPlatforms, p)) return true;        // not part of the multiworld: vanilla
                    return inSet(AP.unlockedPlats, p);
                });
                return filtered.length > 0 ? filtered : list;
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
                    if (!r || r.id !== "New Topic" || !r.topicId || typeof Topics === "undefined") return;
                    var t = Topics.topics.first(function (x) { return x && x.id === r.topicId; });
                    if (!t) return;
                    key(t).forEach(function (k) { AP.researchedTopics[k] = true; });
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
            var pName = (AP.players[info.player] && AP.players[info.player].name) || ("Player " + info.player);
            var desired = info.player === AP.mySlot ? ("[AP: " + itemName(info.item) + "]") : ("[AP: Gift for " + pName + "]");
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
            if (!AP.connected) return;
            applyNewItems();
            enforceStaffCap();
            syncCompanyTopics();
            scanLocations();
            updateResearchBadges();
        } catch (e) { console.error("[GDT AP] tick", e); }
    }, 250);

    // ---- Connection --------------------------------------------------------------------------------
    function handlePacket(p, ui) {
        if (p.cmd === "Connected") {
            AP.connecting = false; AP.connected = true;
            AP.mySlot = p.slot; AP.players = p.slot_info || {}; AP.slotData = p.slot_data || {};
            AP.checked = {}; AP.goalSent = false;
            (p.checked_locations || []).forEach(function (id) { AP.checked[id] = true; });
            ui.connected();
            rebuildUnlocks();
            sendPacket({ cmd: "LocationScouts", locations: LOCATION_IDS, create_as_hint: 0 });
            var games = [];
            for (var pid in AP.players) {
                if (AP.players.hasOwnProperty(pid) && AP.players[pid].game && games.indexOf(AP.players[pid].game) === -1) games.push(AP.players[pid].game);
            }
            sendPacket({ cmd: "GetDataPackage", games: games });
            toast("Archipelago", "Connected to the multiworld!");
        } else if (p.cmd === "ConnectionRefused") {
            ui.error("Refused: " + (p.errors || []).join(", "));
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
        var inUrl = input(saved.url || "ws://localhost:38281", "ws://host:port");
        var inSlot = input(saved.slot || "", "Slot name");
        var inPass = input("", "Password", "password");
        var btn = document.createElement("button");
        btn.textContent = "Connect";
        btn.style.cssText = "width:100%;padding:4px;cursor:pointer;";
        [title, st, goalLine, inUrl, inSlot, inPass, btn].forEach(function (el) { box.appendChild(el); });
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
        title.onclick = toggleBox;
        miniBtn.onclick = toggleBox;
        document.addEventListener("keydown", function (e) {
            if (e.key === "F1" || e.keyCode === 112) { e.preventDefault(); toggleBox(); }
        }, true);

        var ui = {
            connected: function () { btn.textContent = "Disconnect"; st.textContent = "Connected as " + inSlot.value.trim(); st.style.color = "#6f6"; },
            error: function (msg) { AP.connecting = false; btn.textContent = "Connect"; st.textContent = msg; st.style.color = "#f66"; },
            closed: function () { AP.connecting = false; AP.connected = false; btn.textContent = "Connect"; if (st.style.color !== "#f66") { st.textContent = "Disconnected"; st.style.color = "#aad"; } }
        };

        btn.onclick = function () {
            if (AP.connected || AP.connecting) {
                if (AP.ws) { try { AP.ws.close(); } catch (e) {} }
                AP.connected = false; AP.connecting = false;
                btn.textContent = "Connect"; st.textContent = "Disconnected"; st.style.color = "#aad";
                return;
            }
            var url = inUrl.value.trim(), slot = inSlot.value.trim();
            if (url.indexOf("://") === -1) url = "ws://" + url;
            try { localStorage.setItem("gdt-ap-connection", JSON.stringify({ url: url, slot: slot })); } catch (e) {}
            AP.connecting = true;
            btn.textContent = "Connecting..."; st.textContent = "Connecting..."; st.style.color = "#aad";
            try {
                var ws = new WebSocket(url);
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
                };
                ws.onerror = function () { ui.error("Connection error"); };
                ws.onclose = function () { ui.closed(); };
            } catch (err) {
                ui.error("Error: " + err.message);
            }
        };
    }

    var uiTimer = setInterval(function () {
        if (document.body) { clearInterval(uiTimer); buildOverlay(); }
    }, 250);
})();
