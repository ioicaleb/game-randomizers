-- Grounded probe: a temporary, read-only mod that records what the randomizer needs from the running game.
-- Output: ue4ss/Mods/GroundedProbe/probe.txt
--   * once a world is loaded (and again on F9): every quest row name (story, side, tutorial, achievements),
--     every boss arena with its key item, and whether each boss is cleared
--   * while you play: each quest / objective completed and each boss beaten, as it happens

local OUT = "ue4ss/Mods/GroundedProbe/probe.txt"

local function log(line)
    local f = io.open(OUT, "a")
    if f then f:write(line .. "\n"); f:close() end
end

local function try(label, fn, ...)
    local ok, err = pcall(fn, ...)
    if not ok then log("ERR " .. label .. ": " .. tostring(err)) end
end

local function get(v) local ok, r = pcall(function() return v:get() end); if ok then return r end; return v end
local function str(v)
    v = get(v)
    for _, f in ipairs({ function() return v:ToString() end, function() return v:GetFullName() end }) do
        local ok, s = pcall(f)
        if ok and s then return s end
    end
    return tostring(v)
end

local TABLES = {
    "/Game/Blueprints/Quests/Table_Quests_CritPath.Table_Quests_CritPath",
    "/Game/Blueprints/Quests/Table_Quests_Side.Table_Quests_Side",
    "/Game/Blueprints/Quests/Table_Quests_Tutorial.Table_Quests_Tutorial",
    "/Game/Blueprints/DataTables/Table_Achievements.Table_Achievements",
}

local function dump_tables()
    local lib = StaticFindObject("/Script/Engine.Default__DataTableFunctionLibrary")
    for _, path in ipairs(TABLES) do
        try("table " .. path, function()
            local dt = StaticFindObject(path)
            if not dt or not dt:IsValid() then log("TABLE missing " .. path); return end
            local out = {}
            lib:GetDataTableRowNames(dt, out)
            local names = {}
            for _, arr in pairs(out) do
                arr:ForEach(function(_, n) names[#names + 1] = get(n):ToString() end)
            end
            log("TABLE " .. path:match("([^%.]+)$") .. " (" .. #names .. "): " .. table.concat(names, ", "))
        end)
    end
end

local function dump_bosses()
    for _, b in ipairs(FindAllOf("BossManager") or {}) do
        try("boss", function()
            local key = "?"
            pcall(function() key = b.KeyItem.RowName:ToString() end)
            local text = "?"
            pcall(function() text = b.InteractText:ToString() end)
            log(string.format("BOSS %s class=%s keyitem=%s text=%s active=%s maxkills=%s",
                b:GetFullName(), b:GetClass():GetFName():ToString(), key, text, str(b.bBossActive), str(b.MaxKillCount)))
        end)
    end
end

-- every achievement with its current stat value (the ant queens one counts queens befriended or killed)
local function dump_achievements()
    for _, comp in ipairs(FindAllOf("AchievementsComponent") or {}) do
        try("achievements", function()
            local parts = {}
            comp.Achievements:ForEach(function(_, a)
                a = get(a)
                local name = "?"
                pcall(function() name = a.AchievementName.Name:ToString() end)
                if name == "?" then pcall(function() name = str(a.AchievementName) end) end
                parts[#parts + 1] = name .. "=" .. str(a.LastKnownStatValue)
            end)
            log("ACHIEVEMENTS " .. comp:GetFullName() .. ": " .. table.concat(parts, ", "))
        end)
    end
end

local function snapshot(reason)
    log("==== SNAPSHOT (" .. reason .. ") " .. os.date())
    dump_tables()
    dump_bosses()
    dump_achievements()
    log("==== END")
end

-- live events (native functions are hooked by their /Script path; retried until they register)
local HOOKS = {
    ["/Script/Maine.QuestManagerComponent:MulticastCompleteQuest"] = function(ctx, handle)
        log("QUEST complete " .. str(get(handle).RowName))
    end,
    ["/Script/Maine.QuestManagerComponent:MulticastCompleteObjective"] = function(ctx, handle, index)
        log("OBJECTIVE complete " .. str(get(handle).RowName) .. " #" .. str(index))
    end,
    ["/Script/Maine.QuestManagerComponent:MulticastStartQuest"] = function(ctx, handle)
        log("QUEST start " .. str(get(handle).RowName))
    end,
    ["/Script/Maine.AchievementsComponent:OnGameWon"] = function(ctx)
        log("GAME WON")
    end,
    ["/Script/Maine.AchievementsComponent:OnPlayerStatChanged"] = function(ctx, stat, value)
        log("STAT " .. str(stat) .. " = " .. str(value))
    end,
    ["/Script/Maine.BossManager:OnEncounterComplete"] = function(ctx)
        log("BOSS complete " .. get(ctx):GetFullName())
    end,
}
local hooked = {}
local function try_hooks()
    for path, fn in pairs(HOOKS) do
        if not hooked[path] then
            hooked[path] = pcall(RegisterHook, path, function(...)
                local args = {...}
                try("hook " .. path, function() fn(table.unpack(args)) end)
            end)
            if hooked[path] then log("hooked " .. path) end
        end
    end
end

local snapped = false
LoopAsync(3000, function()
    ExecuteInGameThread(function()
        try_hooks()
        if not snapped then
            local pc = FindFirstOf("PlayerController")
            if pc and pc:IsValid() and #(FindAllOf("BossManager") or {}) > 0 then
                snapped = true
                snapshot("world loaded")
            end
        end
    end)
    return false
end)

RegisterKeyBind(Key.F9, function() ExecuteInGameThread(function() snapshot("F9") end) end)
log("probe loaded " .. os.date())
