-- Retro Rewind probe: a temporary, read-only mod that records the facts the randomizer needs
-- and can only be read from the running game (genre/system names, level unlocks, quests, expansions).
--
-- Output: ue4ss/Mods/RetroRewindProbe/probe.txt
--   * a full snapshot once a save has finished loading, and again whenever you press F9
--   * one "LEVELUP" line each time the level-up screen shows an unlock (play a few levels to fill these in)

local OUT = "ue4ss/Mods/RetroRewindProbe/probe.txt"

local function log(line)
    local f = io.open(OUT, "a")
    if f then f:write(line .. "\n"); f:close() end
    print("[RRProbe] " .. line .. "\n")
end

local function try(label, fn)
    local ok, err = pcall(fn)
    if not ok then log("ERR " .. label .. ": " .. tostring(err)) end
end

local function str(v)
    if v == nil then return "nil" end
    local t = type(v)
    if t == "number" or t == "boolean" or t == "string" then return tostring(v) end
    local ok, s = pcall(function() return v:ToString() end)
    if ok and s then return s end
    ok, s = pcall(function() return v:get():ToString() end)
    if ok and s then return s end
    ok, s = pcall(function() return tostring(v:get()) end)
    if ok then return s end
    return tostring(v)
end

local function cdo(shortName)
    local cls = FindObject("BlueprintGeneratedClass", shortName)
    if cls and cls:IsValid() then return cls:GetCDO() end
    return nil
end

local function arr(a)
    local out = {}
    pcall(function() a:ForEach(function(_, e) table.insert(out, str(e:get())) end) end)
    return "[" .. table.concat(out, ",") .. "]"
end

local function map(m)
    local out = {}
    pcall(function() m:ForEach(function(k, v) table.insert(out, str(k:get()) .. "=" .. str(v:get())) end) end)
    return "{" .. table.concat(out, ",") .. "}"
end

local function dump_enum(path, count)
    try("enum " .. path, function()
        local e = StaticFindObject(path)
        if not e or not e:IsValid() then log("enum missing " .. path); return end
        local names = {}
        pcall(function() e:ForEachName(function(n, v) table.insert(names, tostring(v) .. ":" .. n:ToString()) end) end)
        log("ENUM " .. path .. " names " .. table.concat(names, ", "))
        try("displaynames " .. path, function() log("ENUM " .. path .. " display " .. map(e.DisplayNameMap)) end)
    end)
end

local function snapshot(reason)
    log("==== SNAPSHOT (" .. reason .. ") " .. os.date())
    local gm = FindFirstOf("Core_Gamemode_C")

    try("gamemode", function()
        log(string.format("GAMEMODE Level=%s Experience=%s Lifetime=%s XPmax=%s Money=%s StoreValue=%s",
            str(gm.Level), str(gm.Experience), str(gm["Lifetime Experience"]), str(gm["XP Need for max Level"]),
            str(gm.Money), str(gm["Store Value"])))
    end)

    dump_enum("/Game/VideoStore/core/blueprint/Movie_Genre_Tags.Movie_Genre_Tags")
    dump_enum("/Game/VideoStore/core/blueprint/VideoGame_Genre_Tags.VideoGame_Genre_Tags")
    dump_enum("/Game/VideoStore/core/blueprint/research/Unlock_GameplaySystem.Unlock_GameplaySystem")
    dump_enum("/Game/VideoStore/core/blueprint/research/UnlockableType.UnlockableType")
    dump_enum("/Game/VideoStore/core/blueprint/research/ResearchPoint_Type.ResearchPoint_Type")
    dump_enum("/Game/VideoStore/core/ai/pawn/Emotion.Emotion")
    dump_enum("/Game/VideoStore/core/blueprint/RentSystem/FeesType.FeesType")
    dump_enum("/Game/VideoStore/core/blueprint/FeesPaidType.FeesPaidType")
    dump_enum("/Game/VideoStore/core/blueprint/Rarity.Rarity")

    try("genre names", function()
        local lib = cdo("Movie-Data_C")
        for i = 0, 18 do
            local out = {}
            lib["Movie Genre to String"](lib, i, gm, out)
            local text = nil
            for _, v in pairs(out) do text = str(v) end
            log("MOVIEGENRE " .. i .. " = " .. tostring(text))
        end
        for i = 0, 2 do
            local out = {}
            lib["Video Game Genre to String"](lib, i, gm, out)
            local text = nil
            for _, v in pairs(out) do text = str(v) end
            log("GAMEGENRE " .. i .. " = " .. tostring(text))
        end
    end)

    try("xp table", function()
        local lib = cdo("Experience_C")
        local parts = {}
        for lvl = 1, 60 do
            local out = {}
            lib["Return XP for end Level"](lib, lvl, gm, out)
            for _, v in pairs(out) do table.insert(parts, lvl .. ":" .. str(v)) end
        end
        log("XPTABLE " .. table.concat(parts, " "))
    end)

    try("unlockable system", function()
        local u = FindFirstOf("Unlockable_System_C")
        log("UNLOCK movie genres " .. arr(u["Movie Genres Unlock"]))
        log("UNLOCK game genres " .. arr(u["Video Game Genres Unlock"]))
        log("UNLOCK systems " .. map(u["Unlock Gameplay System"]))
        log("UNLOCK new release=" .. str(u["New Released Unlock"]) .. " game new release=" .. str(u["Video Game New Released Unlock"]) ..
            " adult=" .. str(u["Adult Genre Request Enable"]) .. " inventory=" .. str(u["Player Personnal Inventory Size"]))
        log("UNLOCK research points " .. map(u["Research Point"]))
        log("UNLOCK dev extra movie " .. arr(u["DEV - Extra Movie Genres Unlock"]) .. " dev extra systems " .. map(u["DEV - Extra Unlock Gameplay System"]))
    end)

    try("care behaviour", function()
        log("CARE " .. map(FindFirstOf("AI_Director_C")["Membership Care Behaviour"]))
    end)

    try("player", function()
        local pc = FindFirstOf("Player_Character_C")
        log(string.format("PLAYER walk=%s run=%s holdMovies=%s holdMisc=%s holdElectronics=%s",
            str(pc["Walk Speed"]), str(pc["Run Speed"]), str(pc["Inventory Max Movies Object Hold size"]),
            str(pc["Inventory Max Misc Object Hold size"]), str(pc["Inventory Max Electronics Object Hold size"])))
    end)

    try("help chance", function()
        local v = {}
        for _, c in ipairs(FindAllOf("AI_Client_Character_C") or {}) do
            table.insert(v, str(c["Weight Chance of asking for player assistance"]))
        end
        log("HELPCHANCE customers=" .. #v .. " values=" .. table.concat(v, ","))
    end)

    try("rewinder", function()
        local r = FindFirstOf("Rewinder_C")
        log("REWINDER time=" .. str(r["Rewinding Time"]) .. " step=" .. str(r["Current Step"]))
    end)

    try("reserved shelf", function()
        for _, sh in ipairs(FindAllOf("Reserved_C") or {}) do
            local n = {}
            for i = 1, 5 do
                local c = sh["Shelve_Container" .. i]
                local out = {}
                pcall(function() c["Return is container empty"](c, out) end)
                local empty; for _, v in pairs(out) do empty = str(v) end
                n[i] = tostring(empty)
            end
            log("RESERVEDSHELF " .. sh:GetFullName() .. " empty=" .. table.concat(n, ","))
        end
    end)

    try("quests", function()
        local q = FindFirstOf("Quest_Manager_C")
        local done = {}
        q["Quest Done"]:ForEach(function(k, v)
            local name = "?"
            pcall(function() name = k:get():GetFName():ToString() end)
            table.insert(done, name .. "=" .. str(v:get()))
        end)
        log("QUESTS done " .. table.concat(done, ","))
    end)

    try("expansions", function()
        for _, e in ipairs(FindAllOf("StoreExpansion_C") or {}) do
            log(string.format("EXPANSION %s id=%s unlocked=%s price=%s deps=%d",
                e:GetFullName(), str(e.ID), str(e.Unlocked), str(e.Price), e.Dependancies:GetArrayNum()))
        end
    end)
    log("==== END")
end

-- every unlock the level-up screen announces, with the level it happened at.
-- Blueprint hooks fail until the widget class is loaded, so keep retrying from the loop below.
local LEVELUP_FN = "/Game/VideoStore/core/widget/dayUI/UI_Statistic_Levelup_Unlock.UI_Statistic_Levelup_Unlock_C:Construct"
-- fee research: what each fee type costs, and what status a fine ends up with (paid / refused ...)
local FEE_HOOKS = {
    ["/Game/VideoStore/core/blueprint/RentSystem/Fee.Fee_C:Return Fee Price"] = function(ctx, feeType, world, price)
        log("FEEPRICE type=" .. str(feeType:get()) .. " price=" .. str(price:get()))
    end,
    ["/Game/VideoStore/core/blueprint/statistic/Statistic.Statistic_C:Change Status of fees history of a member"] = function(ctx, member, hist)
        local h = hist:get()
        log("FEESTATUS member=" .. str(member:get()) .. " status=" .. str(h.PaidStatus_25_6BD289B444BB8B56E87D128D260C2549))
    end,
    ["/Game/VideoStore/core/blueprint/statistic/Statistic.Statistic_C:Add fees history to a member"] = function(ctx, member, hist)
        local h = hist:get()
        log("FEEADDED member=" .. str(member:get()) .. " status=" .. str(h.PaidStatus_25_6BD289B444BB8B56E87D128D260C2549))
    end,
}

-- reservation / rewind research: log every call with its arguments (post-hook, so out values are filled)
local TRACE = {
    "/Game/VideoStore/asset/prop/Telephone/Telephone.Telephone_C:Generating A Quest For Reservation Movie",
    "/Game/VideoStore/asset/prop/Telephone/Telephone.Telephone_C:Talk System - Reservation Answer",
    "/Game/VideoStore/asset/prop/vhs/Cartridge_Base.Cartridge_Base_C:Toggle Reserved Sticker",
    "/Game/VideoStore/asset/prop/videogame/videogame_cartridge.videogame_cartridge_C:Toggle Reserved Sticker",
    "/Game/VideoStore/asset/prop/DropBox/Scanner_Dropbox.Scanner_Dropbox_C:Swap Product for Rewind Actor",
    "/Game/VideoStore/asset/prop/DropBox/Scanner_Dropbox.Scanner_Dropbox_C:Tape in ready in the Rewinder Event",
    "/Game/VideoStore/asset/prop/Rewinder/Rewinder.Rewinder_C:Add to Storage",
    "/Game/VideoStore/asset/prop/Rewinder/Rewinder.Rewinder_C:Remove Error on Cartridge",
    "/Game/VideoStore/asset/prop/shelve/Shelve_Container.Shelve_Container_C:Store Object From Game Code And No Animation",
}
local function describe(v)
    local ok, inner = pcall(function() return v:get() end)
    if ok then v = inner end
    local ok2, full = pcall(function() return v:GetFullName() end)
    if ok2 and full then return full end
    return str(v)
end
for _, path in ipairs(TRACE) do
    FEE_HOOKS[path] = function(ctx, ...)
        local parts = {}
        for i, a in ipairs({...}) do parts[i] = describe(a) end
        log("TRACE " .. path:match(":(.*)$") .. " self=" .. describe(ctx) .. " args=[" .. table.concat(parts, " | ") .. "]")
    end
end

-- unlock research: the catalogue decides what is buyable, the end-of-day screen grants level unlocks
local seen = {}
local function once(key, line) if not seen[key] then seen[key] = true; log(line) end end
local function widget_text(tb)
    local ok, t = pcall(function() return tb:GetText():ToString() end)
    return ok and t or "?"
end
local CAT = "/Game/VideoStore/asset/prop/catalogue/"
FEE_HOOKS[CAT .. "UI_Catalogue_CounterTop.UI_Catalogue_CounterTop_C:Generate Text"] = function(ctx, name, price, level)
    local w = ctx:get()
    once("ct" .. str(name:get()), "CATALOG countertop system=" .. str(w.CounterTop) .. " name=" .. str(name:get()) ..
        " price=" .. str(price:get()) .. " level=" .. str(level:get()))
end
FEE_HOOKS[CAT .. "UI_Catalogue_CounterTop.UI_Catalogue_CounterTop_C:Unlock Toggle"] = function(ctx, unlocked, level)
    local w = ctx:get()
    once("ctu" .. str(w.CounterTop) .. str(unlocked:get()), "CATALOG countertop-toggle system=" .. str(w.CounterTop) ..
        " unlocked=" .. str(unlocked:get()) .. " level=" .. str(level:get()))
end
FEE_HOOKS[CAT .. "UI_Catalogue_Product.UI_Catalogue_Product_C:Unlock Toggle"] = function(ctx, unlocked, level)
    local w = ctx:get()
    local cls = "?"
    pcall(function() cls = w["Product Class"]:GetFName():ToString() end)
    once("p" .. cls .. str(unlocked:get()), "CATALOG product name=" .. widget_text(w.Text_Name) .. " class=" .. cls ..
        " price=" .. str(w["Value in Pennies"]) .. " unlocked=" .. str(unlocked:get()) .. " level=" .. str(level:get()))
end
FEE_HOOKS["/Game/VideoStore/core/widget/dayUI/UI_EndOfTheDay.UI_EndOfTheDay_C:Add Widgets For Level Unlock and Unlock it"] = function(ctx, level)
    log("ENDOFDAY level-unlock level=" .. str(level:get()))
end
local US = "/Game/VideoStore/core/blueprint/research/Unlockable_System.Unlockable_System_C:"
for _, fn in ipairs({"IsUnlocked", "TryUnlock", "CanBeUnlocked"}) do
    FEE_HOOKS[US .. fn] = function(ctx, id) once(fn .. str(id:get()), "UNLOCKCHECK " .. fn .. " id=" .. str(id:get())) end
end
FEE_HOOKS[US .. "Force Unlock Gameplay System"] = function(ctx, id) log("FORCEUNLOCK system=" .. str(id:get())) end
FEE_HOOKS[US .. "Force Unlock Genre"] = function(ctx, t, m, g)
    log("FORCEUNLOCK genre type=" .. str(t:get()) .. " movie=" .. str(m:get()) .. " game=" .. str(g:get()))
end
FEE_HOOKS[US .. "Add new movie genre Unlocked for the day"] = function(ctx, g) log("NEWGENRE movie=" .. str(g:get())) end
local fee_hooked = {}

local hooked = false
local function try_hook()
    for path, fn in pairs(FEE_HOOKS) do
        if not fee_hooked[path] then
            -- one callback only: for blueprint functions UE4SS runs it after the function, so out values are filled in
            fee_hooked[path] = pcall(RegisterHook, path, function(...)
                local args = {...}
                try("hook " .. path:match(":(.*)$"), function() fn(table.unpack(args)) end)
            end)
        end
    end
    if hooked then return end
    hooked = pcall(RegisterHook, LEVELUP_FN, function(ctx)
        try("levelup", function()
            local w = ctx:get()
            local gm = FindFirstOf("Core_Gamemode_C")
            log(string.format("LEVELUP level=%s title=%s system=%s movie=%s game=%s",
                str(gm.Level), str(w["Title text"]), str(w["Gameplay System"]), str(w["Movie Genre"]), str(w["Game Genre"])))
        end)
    end)
    if hooked then log("level-up hook ready") end
end

local snapped = false
LoopAsync(3000, function()
    try_hook()
    if not snapped then
        local gm = FindFirstOf("Core_Gamemode_C")
        if gm and gm:IsValid() and gm["SaveGame - Load Completed"] then
            snapped = true
            ExecuteInGameThread(function() snapshot("save loaded") end)
        end
    end
    return false
end)

RegisterKeyBind(Key.F9, function() ExecuteInGameThread(function() snapshot("F9") end) end)

log("probe loaded " .. os.date())
