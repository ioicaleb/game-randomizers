print("[GroundedArchipelago] Initializing UE4SS Archipelago Client...\n")

local bridge_dir = "Mods/GroundedArchipelago/"
local out_file = bridge_dir .. "outbox.txt"
local in_file = bridge_dir .. "inbox.txt"
local cfg_file = bridge_dir .. "config.txt"

local checked = {}
local known_recipes = {}
local unlocked_recipe_tiers = 0
local analyzed_count = 0
local chip_count = 0
local molar_count = 0
local boss_count = 0
local hooked = {}

local function append_line(path, line)
    local f = io.open(path, "a")
    if f then
        f:write(line .. "\n")
        f:close()
    end
end

local function send_check(loc_id)
    if not checked[loc_id] then
        checked[loc_id] = true
        print(string.format("[GroundedAP] Sending Check ID %d\n", loc_id))
        append_line(out_file, tostring(loc_id))
    end
end

-- Write default config if missing (edit config.txt or press F1 in-game to reconnect)
local cf = io.open(cfg_file, "r")
if not cf then
    local wf = io.open(cfg_file, "w")
    if wf then
        wf:write("ws://localhost:38281\nYourSlotName\n\n")
        wf:close()
    end
else
    cf:close()
end

RegisterKeyBind(Key.F1, function()
    print("[GroundedAP] F1 pressed - requesting bridge reconnect & sync...\n")
    append_line(out_file, "RECONNECT")
end)

local function try_hook(func_path, pre_cb, post_cb)
    if hooked[func_path] then return true end
    local ok = pcall(function()
        RegisterHook(func_path, function(self, ...)
            if pre_cb then pre_cb(self, ...) end
        end, function(self, ...)
            if post_cb then post_cb(self, ...) end
        end)
    end)
    if ok then
        hooked[func_path] = true
        print("[GroundedAP] Hooked: " .. func_path .. "\n")
    end
    return ok
end

local function install_grounded_hooks()
    -- 1. Resource Analyzer scans -> send Analyzed Resource #01..#50 (10300..10349)
    try_hook("/Script/Maine.ResourceAnalyzerComponent:OnItemAnalyzed", nil, function()
        analyzed_count = analyzed_count + 1
        send_check(10300 + ((analyzed_count - 1) % 50))
    end)
    try_hook("/Script/Maine.SurvivalPlayerCharacter:ServerAnalyzeItem", nil, function()
        analyzed_count = analyzed_count + 1
        send_check(10300 + ((analyzed_count - 1) % 50))
    end)
    try_hook("/Script/Maine.SurvivalPlayerCharacter:ClientOnItemAnalyzed", nil, function()
        analyzed_count = analyzed_count + 1
        send_check(10300 + ((analyzed_count - 1) % 50))
    end)

    -- 2. BURG.L Chips, Milk Molars & Boss/MIX.R Milestones
    try_hook("/Script/Maine.BurgleQuestManagerComponent:OnTechChipUnlocked", nil, function()
        chip_count = chip_count + 1
        send_check(10000 + ((chip_count - 1) % 30))
    end)
    try_hook("/Script/Maine.SurvivalPlayerState:ServerSpendMilkMolar", nil, function()
        molar_count = molar_count + 1
        send_check(10100 + ((molar_count - 1) % 50))
    end)
    try_hook("/Script/Maine.DefensePointComponent:OnDefenseComplete", nil, function()
        boss_count = boss_count + 1
        send_check(10200 + ((boss_count - 1) % 20))
    end)
end

local function grant_next_ap_recipes(count)
    local pstates = FindAllOf("SurvivalPlayerState")
    if not pstates then return end
    local rtable = StaticFindObject("/Game/Design/Crafting/Table_Recipes.Table_Recipes")
    for _, ps in ipairs(pstates) do
        if ps:IsValid() then
            -- Grant Raw Science / Recipe unlock progression directly on SurvivalPlayerState
            pcall(function()
                if ps.AddScience then
                    ps:AddScience(250 * count)
                end
            end)
            if rtable and rtable:IsValid() and ps.ServerUnlockRecipe then
                pcall(function()
                    rtable:ForEachRow(function(row_name)
                        local rstr = row_name:ToString()
                        if not known_recipes[rstr] and unlocked_recipe_tiers > 0 then
                            known_recipes[rstr] = true
                            unlocked_recipe_tiers = unlocked_recipe_tiers - 1
                            ps:ServerUnlockRecipe(row_name)
                        end
                    end)
                end)
            end
        end
    end
end

local function poll_inbox()
    local f = io.open(in_file, "r")
    if not f then return end
    local content = f:read("*a")
    f:close()
    if content and #content > 0 then
        local wf = io.open(in_file, "w")
        if wf then wf:close() end
        for line in content:gmatch("[^\r\n]+") do
            local item_id = tonumber(line)
            if item_id then
                print(string.format("[GroundedAP] Received Item ID %d from Multiworld!\n", item_id))
                if item_id >= 20040 and item_id <= 20089 then
                    unlocked_recipe_tiers = unlocked_recipe_tiers + 4
                    grant_next_ap_recipes(1)
                elseif item_id == 20030 or item_id == 20031 then
                    grant_next_ap_recipes(item_id == 20031 and 6 or 2)
                end
            end
        end
    end
end

LoopAsync(1500, function()
    install_grounded_hooks()
    poll_inbox()
    return false
end)
