local BridgeDir = "C:\\users\\steamuser\\AppData\\Local\\RetroRewind\\Saved\\SaveGames\\AP_Bridge\\"
os.execute('mkdir "' .. BridgeDir .. '" 2>NUL')

local UnlockedIndices = {}
local CheckCounter = 0

local function SendCheck(locId)
    local f = io.open(BridgeDir .. "outbox.txt", "a")
    if f then
        f:write(tostring(locId) .. "\n")
        f:close()
    end
end

local function EnforceCatalogGates()
    local items = FindAllOf("BP_UnlockableItem_Base_C")
    if not items then return end
    for idx, item in ipairs(items) do
        if item:IsValid() then
            local allowed = UnlockedIndices == true
            pcall(function() item.bIsUnlocked = allowed end)
            pcall(function() item.IsUnlocked = allowed end)
        end
    end
end

local function PollInbox()
    local f = io.open(BridgeDir .. "inbox.txt", "r")
    if not f then return end
    local content = f:read("*a")
    f:close()
    if content and #content > 0 then
        local clear = io.open(BridgeDir .. "inbox.txt", "w")
        if clear then clear:close() end
        for line in content:gmatch("[^\r\n]+") do
            local itemId = tonumber(line)
            if itemId then
                -- Map Furniture (20040..20055), Upgrades (20001..20008), Genres (20010..20019), Employees (20060..20065), Decor (20070..20084)
                local slotIdx = (itemId % 100) + 1
                UnlockedIndices = true
                if itemId == 20020 then
                    local pc = FindFirstOf("PlayerController")
                    if pc and pc:IsValid() then pcall(function() pc:AddXP(250) end) end
                end
            end
        end
        EnforceCatalogGates()
    end
end

LoopAsync(1500, function()
    PollInbox()
    EnforceCatalogGates()
    return false
end)

RegisterHook("/Script/Engine.PlayerController:ClientRestart", function(Context)
    EnforceCatalogGates()
end)

print("[RetroRewindArchipelago] UE4SS Lua bridge initialized!")
