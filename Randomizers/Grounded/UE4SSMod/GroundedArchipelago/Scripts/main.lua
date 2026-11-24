-- Grounded Archipelago: the in-game half of the randomizer (UE4SS 4.x Lua).
--
-- Talks to the Archipelago client through two files in this mod's folder (see grounded/Data.py):
--   ap_state.txt   written by the client: recipes to gate or grant, and one-shot items. Re-read every 2 seconds.
--   ap_events.txt  appended here: "<slot> poi X", "<slot> chip X", "<slot> ach X".
-- Diagnostics go to ap_log.txt.
--
-- UE4SS must run with HookInitGameState = 0: that hook turns Grounded's screen black.
-- A gated recipe is hidden with FRecipeKnowledge.bReplaced, so the game keeps its normal record of what you've learned.

local DIR = "ue4ss/Mods/GroundedArchipelago/"
local MOD_VERSION = "0.9.0"

local function log(msg)
    local f = io.open(DIR .. "ap_log.txt", "a")
    if f then f:write(os.date("%H:%M:%S ") .. msg .. "\n"); f:close() end
end

local function name_of(v)
    for _, read in ipairs({
        function() return v:ToString() end,
        function() return v.Name:ToString() end,
        function() return v.RowName:ToString() end,
    }) do
        local ok, s = pcall(read)
        if ok and type(s) == "string" then return s end
    end
    return "?"
end

local function read_state()
    local f = io.open(DIR .. "ap_state.txt", "r")
    if not f then return nil end
    local s = { key = nil, gate = {}, own = {}, keep = {}, grants = {}, complete = false }
    for line in f:lines() do
        local w = {}
        for word in line:gmatch("%S+") do w[#w + 1] = word end
        if w[1] == "slot" then s.key = w[2]
        elseif w[1] == "gate" then s.gate[w[3]] = w[2]
        elseif w[1] == "own" then s.own[w[3]] = w[2]
        elseif w[1] == "keep" then s.keep[w[2]] = true
        elseif w[1] == "grant" then s.grants[#s.grants + 1] = { index = w[2], kind = w[3], amount = tonumber(w[4]) }
        elseif w[1] == "end" then s.complete = true end
    end
    f:close()
    if s.complete and s.key then return s end
    return nil
end

local active_key, sent, applied = nil, {}, {}

local function load_slot(key)
    active_key, sent, applied = key, {}, {}
    local prefix = key .. " "
    local f = io.open(DIR .. "ap_events.txt", "r")
    if f then
        for line in f:lines() do
            if line:sub(1, #prefix) == prefix then sent[line:sub(#prefix + 1)] = true end
        end
        f:close()
    end
    f = io.open(DIR .. "ap_applied_" .. key .. ".txt", "r")
    if f then
        for line in f:lines() do applied[line] = true end
        f:close()
    end
    log("slot " .. key)
end

local function event(text)
    if sent[text] then return end
    local f = io.open(DIR .. "ap_events.txt", "a")
    if not f then return end
    f:write(active_key .. " " .. text .. "\n"); f:close()
    sent[text] = true
    log("event " .. text)
end

local function gate_recipes(party, player, state)
    local known, changed = {}, false
    for _, list in ipairs({ party.KnownCraftingRecipes, party.KnownBuildingRecipes }) do
        list:ForEach(function(_, element)
            local recipe = element:get()
            local name = name_of(recipe.RecipeRowName)
            known[name] = true
            if state.own[name] then
                if recipe.bReplaced then recipe.bReplaced = false; changed = true end
            elseif state.gate[name] and not state.keep[name] and not recipe.bReplaced then
                recipe.bReplaced = true
                changed = true
            end
        end)
    end
    for name, kind in pairs(state.own) do
        if not known[name] then
            if kind == "build" then party:AddKnownBuildingRecipeByName(FName(name), player, true)
            else party:AddKnownCraftingRecipeByName(FName(name), player, true) end
            changed = true
            log("granted recipe " .. name)
        end
    end
    if changed then party:OnRep_KnownRecipesChanged() end
end

local function apply_grants(party, player, state)
    for _, grant in ipairs(state.grants) do
        if not applied[grant.index] then
            if grant.kind == "science" then party:AddScience(grant.amount)
            elseif grant.kind == "molar" then party:AddPersonalUpgradePoints(grant.amount, player) end
            applied[grant.index] = true
            local f = io.open(DIR .. "ap_applied_" .. active_key .. ".txt", "a")
            if f then f:write(grant.index .. "\n"); f:close() end
            log("applied " .. grant.kind .. " " .. grant.amount)
        end
    end
end

local COMPARE = {
    [0] = function(a, b) return a == b end,
    [1] = function(a, b) return a ~= b end,
    [2] = function(a, b) return a > b end,
    [3] = function(a, b) return a < b end,
    [4] = function(a, b) return a >= b end,
    [5] = function(a, b) return a <= b end,
}

local function scan_checks(party)
    party.DiscoveredPointsOfInterest:ForEach(function(_, element)
        event("poi " .. element:get():GetFName():ToString())
    end)
    party.OwnedKeyItems:ForEach(function(_, element)
        local row = name_of(element:get())
        if row:sub(1, 9) == "TechChip_" then event("chip " .. row) end
    end)
    -- The canister's achievement is a variable that equals 0, which can't be told from "not started": read the plug.
    for _, plug in ipairs(FindAllOf("BP_KeyedInteraction_GumPlug_HazeCanister_C") or {}) do
        if plug:IsValid() and plug.NumUsesRemaining == 0 then event("ach PlugHazeCanister") end
    end
    local achievements = FindFirstOf("AchievementsComponent")
    if achievements and achievements:IsValid() then
        achievements.Achievements:ForEach(function(_, element)
            local status = element:get()
            local value = status.LastKnownStatValue
            local compare = COMPARE[status.AchievementData.ComparisonOperator]
            -- every stat starts at 0, so a value of 0 never means an achievement was earned
            if value > 0 and compare and compare(value, status.AchievementData.ConditionalValue) then
                event("ach " .. name_of(status.AchievementName))
            end
        end)
    end
end

local function tick()
    local party = FindFirstOf("PartyComponent")
    if not party or not party:IsValid() or party.PartyMembers:GetArrayNum() == 0 then return end
    local player = FindFirstOf("SurvivalPlayerState")
    if not player or not player:IsValid() then return end
    local state = read_state()
    if not state then return end
    if state.key ~= active_key then load_slot(state.key) end
    gate_recipes(party, player, state)
    apply_grants(party, player, state)
    scan_checks(party)
end

LoopAsync(2000, function()
    ExecuteInGameThread(function()
        local ok, err = pcall(tick)
        if not ok then log("ERR " .. tostring(err)) end
    end)
    return false
end)
log("loaded")
