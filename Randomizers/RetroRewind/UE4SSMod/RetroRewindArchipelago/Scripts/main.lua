-- Retro Rewind Archipelago: the in-game half of the randomizer (UE4SS 4.x Lua).
--
-- Talks to the Archipelago client through two files in this mod's folder (words are listed in the apworld's Data.py):
--   ap_state.txt   written by the client: what you've received, plus options. Re-read every 2 seconds.
--   ap_events.txt  appended here: things that happened ("level 5", "quest Quest_BuyShelves_C", "buy Arcade_A_C" ...)
-- Diagnostics go to ap_log.txt.
--
-- UE4SS note: for blueprint functions RegisterHook calls its callback once, AFTER the function ran (out values are
-- filled in). A second "post" callback is never called, so every hook here uses a single callback.

local DIR = "ue4ss/Mods/RetroRewindArchipelago/"
local MOD_VERSION = "0.9.0"

---------------------------------------------------------------------------------------------------------------------
-- small helpers
---------------------------------------------------------------------------------------------------------------------
local function log(msg)
    local f = io.open(DIR .. "ap_log.txt", "a")
    if f then f:write(os.date("%H:%M:%S ") .. msg .. "\n"); f:close() end
end

local function try(label, fn, ...)
    local ok, err = pcall(fn, ...)
    if not ok then log("ERR " .. label .. ": " .. tostring(err)) end
    return ok
end

local function valid(o) return o ~= nil and o:IsValid() end
local function get(v) local ok, r = pcall(function() return v:get() end); if ok then return r end; return v end
local function text(v) local ok, s = pcall(function() return v:ToString() end); return ok and s or tostring(v) end
local function first(cls) local o = FindFirstOf(cls); if valid(o) then return o end; return nil end
local function short_class(o) local ok, n = pcall(function() return o:GetFName():ToString() end); return ok and n or "?" end

local hooked = {}
local function hook(path, fn)            -- blueprint classes load late, so hooks are retried from the main loop
    if hooked[path] then return end
    hooked[path] = pcall(RegisterHook, path, function(...)
        local args = {...}
        try("hook " .. path:match(":(.*)$"), function() fn(table.unpack(args)) end)
    end)
end

-- enum value whose display name matches a pattern (enum names in this game are NewEnumeratorN, so go by display name)
local function enum_value(path, pattern)
    local found = nil
    try("enum " .. path, function()
        local e = StaticFindObject(path)
        local display = {}
        e.DisplayNameMap:ForEach(function(k, v) display[get(k):ToString()] = get(v):ToString() end)
        e:ForEachName(function(name, value)
            local short = name:ToString():match("::(.*)$") or name:ToString()
            if found == nil and display[short] and display[short]:lower():find(pattern) then found = value end
        end)
    end)
    return found
end

---------------------------------------------------------------------------------------------------------------------
-- events to the client
---------------------------------------------------------------------------------------------------------------------
-- every event is tagged with the multiworld slot it happened under, so a client only ever acts on its own seed's
-- events (a save played with another seed's client, or with none connected, can't send checks to the wrong world)
local sent = {}
local S                                   -- client state, defined below
local function event(line)
    local key = (S and S.options.slot) or nil
    if not key then return end
    local tagged = key .. " " .. line
    if sent[tagged] then return end
    sent[tagged] = true
    local f = io.open(DIR .. "ap_events.txt", "a")
    if f then f:write(tagged .. "\n"); f:close() end
end

---------------------------------------------------------------------------------------------------------------------
-- state from the client
---------------------------------------------------------------------------------------------------------------------
S = { genres = {}, game_genres = {}, products = {}, countertops = {}, upgrades = {}, grants = {}, options = {},
      loaded = false }

local function read_state()
    local f = io.open(DIR .. "ap_state.txt", "r")
    if not f then return end
    local content = f:read("*a"); f:close()
    if not content:find("\nend") then return end           -- partial file; try again next time
    local n = { genres = {}, game_genres = {}, products = {}, countertops = {}, upgrades = {}, grants = {}, options = {},
                loaded = true }
    for line in content:gmatch("[^\r\n]+") do
        local w = {}
        for word in line:gmatch("%S+") do w[#w + 1] = word end
        local k = w[1]
        if k == "genre" then n.genres[tonumber(w[2])] = true
        elseif k == "game_genre" then n.game_genres[tonumber(w[2])] = true
        elseif k == "product" then n.products[w[2]] = true
        elseif k == "countertop" then n.countertops[tonumber(w[2])] = true
        elseif k == "upgrade" then n.upgrades[w[2]] = tonumber(w[3])
        elseif k == "grant" then n.grants[#n.grants + 1] = { index = w[2], kind = w[3], amount = tonumber(w[4]) }
        elseif k == "option" then n.options[w[2]] = w[3]
        end
    end
    S = n
end

local function tier(key) return S.upgrades[key] or 0 end

---------------------------------------------------------------------------------------------------------------------
-- game objects
---------------------------------------------------------------------------------------------------------------------
local function gamemode()
    local gm = first("Core_Gamemode_C")
    if gm and gm["SaveGame - Load Completed"] then return gm end
    return nil
end

---------------------------------------------------------------------------------------------------------------------
-- checks: levels, quests, expansions
---------------------------------------------------------------------------------------------------------------------
local function report_progress(gm)
    for n = 1, gm.Level + 1 do event("level " .. n) end           -- the game stores level 1 as 0
    try("quests", function()
        first("Quest_Manager_C")["Quest Done"]:ForEach(function(k, v)
            if get(v) then event("quest " .. get(k):GetFName():ToString()) end
        end)
    end)
    try("expansions", function()
        for _, e in ipairs(FindAllOf("StoreExpansion_C") or {}) do
            if e.Unlocked then event("expansion " .. text(e.ID)) end
        end
    end)
end

---------------------------------------------------------------------------------------------------------------------
-- checks: first purchases (the catalogue click, confirmed by the money actually going down)
---------------------------------------------------------------------------------------------------------------------
local pending_buys = {}
local hook_list = {}

hook_list["/Game/VideoStore/asset/prop/catalogue/UI_Catalogue_Widget.UI_Catalogue_Widget_C:Market - Click on Button Product Event"] =
    function(ctx, ref, cls, price)
        local gm = gamemode()
        if gm then
            pending_buys[#pending_buys + 1] = { what = "buy " .. short_class(get(cls)), before = gm.Money, t = os.clock() }
        end
    end
hook_list["/Game/VideoStore/asset/prop/catalogue/UI_Catalogue_Widget.UI_Catalogue_Widget_C:Countertop - Click on Button Countertop"] =
    function(ctx, ref, system, price)
        local gm = gamemode()
        if gm then
            pending_buys[#pending_buys + 1] = { what = "buy countertop " .. tostring(get(system)), before = gm.Money, t = os.clock() }
        end
    end

local function confirm_buys(gm)
    local keep = {}
    for _, p in ipairs(pending_buys) do
        if gm.Money < p.before then event(p.what)
        elseif os.clock() - p.t < 10 then keep[#keep + 1] = p end
    end
    pending_buys = keep
end

---------------------------------------------------------------------------------------------------------------------
-- items: catalogue gating (products and counter machines follow the multiworld, not the store level)
---------------------------------------------------------------------------------------------------------------------
local toggling = false
local function regate(w, allowed, level)
    toggling = true
    try("regate", function() w["Unlock Toggle"](w, allowed, level) end)
    toggling = false
end

hook_list["/Game/VideoStore/asset/prop/catalogue/UI_Catalogue_Product.UI_Catalogue_Product_C:Unlock Toggle"] =
    function(ctx, unlocked, level)
        if toggling or not S.loaded then return end
        local w = get(ctx)
        local allowed = S.products[short_class(w["Product Class"])] == true
        if get(unlocked) ~= allowed then regate(w, allowed, get(level)) end
    end
hook_list["/Game/VideoStore/asset/prop/catalogue/UI_Catalogue_CounterTop.UI_Catalogue_CounterTop_C:Unlock Toggle"] =
    function(ctx, unlocked, level)
        if toggling or not S.loaded then return end
        local w = get(ctx)
        local allowed = S.countertops[w.CounterTop] == true
        if get(unlocked) ~= allowed then regate(w, allowed, get(level)) end
    end

---------------------------------------------------------------------------------------------------------------------
-- items: genres (the game re-grants them on load and level-up; keep exactly the received ones)
---------------------------------------------------------------------------------------------------------------------
local function sync_genre_array(arr, wanted)
    local have, count = {}, 0
    arr:ForEach(function(_, e) have[get(e)] = true; count = count + 1 end)
    local wanted_count = 0
    for g in pairs(wanted) do wanted_count = wanted_count + 1 end
    local same = count == wanted_count
    if same then for g in pairs(wanted) do if not have[g] then same = false end end end
    if same then return false end
    arr:Empty()
    local i = 1
    for g in pairs(wanted) do arr[i] = g; i = i + 1 end
    return true
end

local function sync_genres()
    local u = first("Unlockable_System_C")
    if not u or not S.loaded then return end
    try("genres", function()
        if sync_genre_array(u["Movie Genres Unlock"], S.genres) then log("movie genres set") end
        if sync_genre_array(u["Video Game Genres Unlock"], S.game_genres) then log("game genres set") end
    end)
end

---------------------------------------------------------------------------------------------------------------------
-- items: cash and XP (each grant applied once per save; remembered in a file per multiworld slot + save)
---------------------------------------------------------------------------------------------------------------------
local applied, applied_key = {}, nil
local function applied_path(key) return DIR .. "applied_" .. key:gsub("[^%w%-]", "_") .. ".txt" end

local function load_applied(key)
    applied, applied_key = {}, key
    local f = io.open(applied_path(key), "r")
    if not f then return end
    for line in f:lines() do applied[line] = true end
    f:close()
end

local function apply_grants(gm)
    local key = (S.options.slot or "noslot") .. "_" .. tostring(gm.Seed)
    if key ~= applied_key then load_applied(key) end
    for _, g in ipairs(S.grants) do
        if not applied[g.index] then
            local ok = false
            if g.kind == "cash" then
                ok = try("cash", function() gm["Change Money"](gm, g.amount, false, true, {}, {}) end)
            elseif g.kind == "xp" then
                ok = try("xp", function() gm["Change XP"](gm, g.amount, {}) end)
            end
            if ok then
                applied[g.index] = true
                local f = io.open(applied_path(key), "a")
                if f then f:write(g.index .. "\n"); f:close() end
                log("granted " .. g.kind .. " " .. g.amount)
            end
        end
    end
end

---------------------------------------------------------------------------------------------------------------------
-- upgrades
---------------------------------------------------------------------------------------------------------------------
local base = {}   -- vanilla values, remembered the first time each object is seen (keyed by its address)

local function remember(o, field)
    local k = tostring(o:GetAddress()) .. field
    if base[k] == nil then base[k] = o[field] end
    return base[k]
end

local function apply_player_upgrades()
    local pc = first("Player_Character_C")
    if not pc then return end
    try("carry", function()      -- Armageddon More Tapes: +3 tapes and +1 misc item per copy
        local t = tier("carry")
        pc["Inventory Max Movies Object Hold size"] = remember(pc, "Inventory Max Movies Object Hold size") + 3 * t
        pc["Inventory Max Misc Object Hold size"] = remember(pc, "Inventory Max Misc Object Hold size") + t
    end)
    try("speed", function()      -- Catch Me If You Can: +12% walk and run speed per copy
        local m = 1 + 0.12 * tier("speed")
        pc["Walk Speed"] = remember(pc, "Walk Speed") * m
        pc["Run Speed"] = remember(pc, "Run Speed") * m
    end)
end

local function apply_rewinder_upgrades()
    local r = first("Rewinder_C")
    if not r then return end
    try("fast rewind", function()   -- Total Rewind: each copy takes 25% off the rewind time
        r["Rewinding Time"] = remember(r, "Rewinding Time") * math.max(0.1, 1 - 0.25 * tier("fast_rewind"))
    end)
end

-- Be Kind, Auto-Rewind: when a tape is ready in the rewinder, clear it and hand it back without the cup animation
hook_list["/Game/VideoStore/asset/prop/DropBox/Scanner_Dropbox.Scanner_Dropbox_C:Tape in ready in the Rewinder Event"] =
    function(ctx)
        if tier("auto_rewind") < 1 then return end
        local r = first("Rewinder_C")
        if not r then return end
        local tape = r["Product in storage"]
        if not valid(tape) then return end
        r["Remove Error on Cartridge"](r, tape, {})
        local pc = first("Player_Character_C")
        local added = {}
        r["Add Cartridge To The Inventory"](r, tape, pc, nil, added)
        r["Clear Storage"](r)
        log("auto-rewound a tape")
    end

-- Keep the Change, Ya Filthy Animal: settle the change and close the drawer
local function auto_change()
    if tier("auto_change") < 1 then return end
    for _, c in ipairs(FindAllOf("CheckOut_C") or {}) do
        try("auto change", function()
            local owed = c["Money to Payback"]
            if owed and owed > 0 and c["User can close the Cash Drawer"] ~= nil then
                c["Actual Payback"] = owed
                c["Close Cash Drawer"](c)
            end
        end)
    end
end

-- They Rent: customers are more likely to come in
hook_list["/Game/VideoStore/core/blueprint/AI_Director.AI_Director_C:Return Weight Chance of Spawning AI by Store Popularity and Deco"] =
    function(ctx, weight)
        local t = tier("traffic")
        if t > 0 then weight:set(get(weight) * (1 + 0.25 * t)) end
    end

-- the back alley: A Few Good Deals (cheaper) and the four rare-tape tiers (rarer prints)
hook_list["/Game/VideoStore/core/blueprint/BlackMarket/BlackMarket.BlackMarket_C:Spawn Black Market Movies"] =
    function(ctx)
        local bm = get(ctx)
        local discount = 1 - 0.15 * tier("alley_discount")
        if discount < 1 then
            bm["Black Market Movies Price"]:ForEach(function(k, v) v:set(math.floor(get(v) * discount)) end)
        end
        local rare = tier("alley_rare")
        if rare > 0 then
            bm["Black Market Movies Spawned"]:ForEach(function(tape, _)
                tape = get(tape)
                if valid(tape) and math.random() < 0.15 * rare then
                    local b = tape["Product Structure"].BaseStructure_2_FBB12C464AE570CAFD12ED8506160683
                    local r = b.Rarityoftheprint_21_2CE41A2E4CFBE62E26CA5AA1867213B8
                    if r < 3 then b.Rarityoftheprint_21_2CE41A2E4CFBE62E26CA5AA1867213B8 = r + 1 end
                end
            end)
        end
        log("back alley stocked (discount " .. discount .. ", rare tier " .. rare .. ")")
    end

---------------------------------------------------------------------------------------------------------------------
-- Save the Last Tape: reserved tapes (walk-in and phone) go straight to the reserve shelf
---------------------------------------------------------------------------------------------------------------------
local function on_reserve_shelf(tape)
    local owner = nil
    pcall(function() owner = tape:GetAttachParentActor() end)
    return valid(owner) and short_class(owner:GetClass()) == "Reserved_C"
end

local function move_to_reserve(tape)
    if tier("auto_reserve") < 1 or not valid(tape) or on_reserve_shelf(tape) then return end
    local shelf = first("Reserved_C")
    if not shelf then return end
    for i = 1, 5 do
        local c = shelf["Shelve_Container" .. i]
        local out = {}
        c["Return is container empty"](c, out)
        local empty = false
        for _, v in pairs(out) do empty = v end
        if empty then
            c["Store Object From Game Code And No Animation"](c, tape, true)
            log("moved a reserved tape to the reserve shelf")
            return
        end
    end
    log("reserve shelf is full")
end

local phone_tape = nil
hook_list["/Game/VideoStore/asset/prop/Telephone/Telephone.Telephone_C:Generating A Quest For Reservation Movie"] =
    function(ctx, tape) phone_tape = get(tape) end
hook_list["/Game/VideoStore/asset/prop/Telephone/Telephone.Telephone_C:Talk System - Reservation Answer"] =
    function(ctx, answer)
        if get(answer) == 2 and phone_tape then
            local t = phone_tape
            ExecuteWithDelay(500, function() ExecuteInGameThread(function() try("phone reserve", move_to_reserve, t) end) end)
        end
        phone_tape = nil
    end
local function sticker_hook(ctx, visible)
    if get(visible) then
        local t = get(ctx)
        ExecuteWithDelay(1500, function() ExecuteInGameThread(function() try("reserve", move_to_reserve, t) end) end)
    end
end
hook_list["/Game/VideoStore/asset/prop/vhs/Cartridge_Base.Cartridge_Base_C:Toggle Reserved Sticker"] = sticker_hook
hook_list["/Game/VideoStore/asset/prop/videogame/videogame_cartridge.videogame_cartridge_C:Toggle Reserved Sticker"] = sticker_hook

---------------------------------------------------------------------------------------------------------------------
-- punishments: The Grudge (didn't rewind) and Eternal Sunshine for the Unpaid Fine (refused a fine)
-- Both happen as the customer leaves. Option values: 0 off, 1 ask me (press P while looking at them), 2 always.
---------------------------------------------------------------------------------------------------------------------
local REWIND_FEE, REFUSED, SAD = nil, nil, nil
local offenders = {}    -- member number -> { kind = "grudge" | "sunshine", marked = bool, inside = bool }

local function lookup_enums()
    REWIND_FEE = enum_value("/Game/VideoStore/core/blueprint/RentSystem/FeesType.FeesType", "rewind")
    REFUSED = enum_value("/Game/VideoStore/core/blueprint/FeesPaidType.FeesPaidType", "refus")
        or enum_value("/Game/VideoStore/core/blueprint/FeesPaidType.FeesPaidType", "not paid")
    SAD = enum_value("/Game/VideoStore/core/ai/pawn/Emotion.Emotion", "sad")
        or enum_value("/Game/VideoStore/core/ai/pawn/Emotion.Emotion", "angry")
    log("enum values: rewind fee=" .. tostring(REWIND_FEE) .. " refused=" .. tostring(REFUSED) .. " sad=" .. tostring(SAD))
end

local function mode(kind) return tonumber(S.options[kind == "grudge" and "the_grudge" or "eternal_sunshine"] or 1) end

local function add_offender(member, kind)
    if mode(kind) == 0 then return end
    local o = offenders[member]
    if o and o.kind == "sunshine" then return end                  -- the bigger punishment wins
    offenders[member] = { kind = kind, marked = mode(kind) == 2, inside = false }
    log("offender " .. member .. " (" .. kind .. ")")
end

local FEE_FIELD, STATUS_FIELD = "Feeofproduct_35_B80C9AFF4A03C0C5B9222088CEEB2842", "PaidStatus_25_6BD289B444BB8B56E87D128D260C2549"
hook_list["/Game/VideoStore/core/blueprint/statistic/Statistic.Statistic_C:Add fees history to a member"] =
    function(ctx, member, hist)
        local h = get(hist)
        local fee = h[FEE_FIELD].Fee_5_AB74818C416808025C8269A7052ADF91
        log("fee added: member " .. get(member) .. " type " .. tostring(fee) .. " status " .. tostring(h[STATUS_FIELD]))
        if REWIND_FEE ~= nil and fee == REWIND_FEE then add_offender(get(member), "grudge") end
    end
hook_list["/Game/VideoStore/core/blueprint/statistic/Statistic.Statistic_C:Change Status of fees history of a member"] =
    function(ctx, member, hist)
        local status = get(hist)[STATUS_FIELD]
        log("fee status: member " .. get(member) .. " -> " .. tostring(status))
        if REFUSED ~= nil and status == REFUSED then add_offender(get(member), "sunshine") end
    end

local function member_of(ai) local ok, m = pcall(function() return ai["Client Membership Number"] end); return ok and m or nil end

local function spawn_fireworks(location)
    try("fireworks", function()
        local cls = StaticFindObject("/Game/FireworksSpecialEffect/Common/BP/BP_Fireworks_Multi.BP_Fireworks_Multi_C")
        local gs = StaticFindObject("/Script/Engine.Default__GameplayStatics")
        local xf = { Rotation = { X = 0, Y = 0, Z = 0, W = 1 }, Translation = location, Scale3D = { X = 1, Y = 1, Z = 1 } }
        local actor = gs:BeginDeferredActorSpawnFromClass(first("Core_Gamemode_C"), cls, xf, 1, nil, 0)
        gs:FinishSpawningActor(actor, xf, 0)
    end)
end

local function punish(ai, o)
    if o.kind == "grudge" then
        try("grudge", function()
            ai["Prevent Timer to Change Emotion"] = true
            if SAD ~= nil then ai["AI Emotion"](ai, SAD) end
        end)
        log("The Grudge: member " .. member_of(ai) .. " leaves sad")
    else
        local loc = ai:K2_GetActorLocation()
        spawn_fireworks({ X = loc.X, Y = loc.Y, Z = loc.Z })
        try("sunshine", function()
            ai.CharacterMovement.GravityScale = 0.0
            ai:LaunchCharacter({ X = 0, Y = 0, Z = 2500 }, true, true)
        end)
        -- after the flight, hide them and let the game finish their trip home as normal (keeps its customer count right)
        ExecuteWithDelay(4000, function() ExecuteInGameThread(function() try("sunshine land", function()
            if not valid(ai) then return end
            ai:SetActorHiddenInGame(true)
            ai.CharacterMovement.GravityScale = 1.0
            local home = first("AI_NAV_GoHome_C")
            if home then ai:K2_SetActorLocation(home:K2_GetActorLocation(), false, {}, true) end
        end) end) end)
        log("Eternal Sunshine: member " .. member_of(ai) .. " sent into the sun")
    end
end

local function distance(a, b) local dx, dy = a.X - b.X, a.Y - b.Y; return math.sqrt(dx * dx + dy * dy) end

local function watch_offenders()
    if next(offenders) == nil then return end
    local checkout = first("CheckOut_C")
    if not checkout then return end
    local anchor = checkout:K2_GetActorLocation()
    for _, ai in ipairs(FindAllOf("AI_Client_Character_C") or {}) do
        local m = member_of(ai)
        local o = m and offenders[m]
        if o then
            local d = distance(ai:K2_GetActorLocation(), anchor)
            if d < 1500 then o.inside = true
            elseif o.inside and d > 2500 then              -- they were in the store and have walked out
                if o.marked then punish(ai, o) end
                offenders[m] = nil
            end
        end
    end
end

-- "Ask me": looking at an offender shows a P - Punish hint; P marks (or unmarks) them
local function looked_at_offender()
    local pc = first("Player_Character_C")
    if not pc then return nil end
    local target = pc["ref Object Look At"]
    if not valid(target) then return nil end
    local m = member_of(target)
    return m and offenders[m] and m or nil, pc
end

local function show_punish_hint()
    local m, pc = looked_at_offender()
    if not m or offenders[m].marked or mode(offenders[m].kind) ~= 1 then return end
    try("punish hint", function()
        local entry = { Input_6_107865644DD2A750981225B20B06C56E = { KeyName = FName("P") },
                        ContextText_7_1A9F9E24494721064031E3898A927CBF = FText("Punish") }
        pc["Draw Context UI"](pc, true, { entry }, false)
    end)
end

RegisterKeyBind(Key.P, function()
    ExecuteInGameThread(function()
        local m = looked_at_offender()
        if m and mode(offenders[m].kind) == 1 then
            offenders[m].marked = not offenders[m].marked
            log((offenders[m].marked and "marked " or "unmarked ") .. m .. " for punishment")
        end
    end)
end)

---------------------------------------------------------------------------------------------------------------------
-- main loop
---------------------------------------------------------------------------------------------------------------------
local enums_done = false
LoopAsync(2000, function()
    ExecuteInGameThread(function()
        for path, fn in pairs(hook_list) do hook(path, fn) end
        read_state()
        local gm = gamemode()
        if not gm or not S.loaded then return end
        if not enums_done then lookup_enums(); enums_done = true end
        try("progress", report_progress, gm)
        try("buys", confirm_buys, gm)
        sync_genres()
        try("grants", apply_grants, gm)
        apply_player_upgrades()
        apply_rewinder_upgrades()
        auto_change()
        try("offenders", watch_offenders)
        show_punish_hint()
    end)
    return false
end)

log("Retro Rewind Archipelago mod loaded")
