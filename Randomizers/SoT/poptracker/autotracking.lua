-- Archipelago auto-tracking for the Stick of Truth pack.
-- ITEM_MAPPING / LOCATION_MAPPING come from scripts/mappings.lua (generated from the apworld's data).

CUR_INDEX = -1

local function clear_location(code)
    local obj = Tracker:FindObjectForCode(code)
    if obj then obj.AvailableChestCount = obj.AvailableChestCount - 1 end
end

local function reset_location(code)
    local obj = Tracker:FindObjectForCode(code)
    if obj then obj.AvailableChestCount = obj.ChestCount end
end

local function reset_item(code, kind)
    local obj = Tracker:FindObjectForCode(code)
    if not obj then return end
    if kind == "consumable" then obj.AcquiredCount = 0 else obj.Active = false end
end

local function add_item(code, kind)
    local obj = Tracker:FindObjectForCode(code)
    if not obj then return end
    if kind == "consumable" then obj.AcquiredCount = obj.AcquiredCount + obj.Increment else obj.Active = true end
end

-- called when connecting to a slot: start from scratch, then hide every check that isn't in this seed
-- (e.g. Chinpokomon or friend requests that were not shuffled)
function onClear(slot_data)
    Tracker.BulkUpdate = true
    CUR_INDEX = -1
    for _, code in pairs(LOCATION_MAPPING) do reset_location(code) end
    for _, entry in pairs(ITEM_MAPPING) do reset_item(entry[1], entry[2]) end

    local in_seed = {}
    for _, id in ipairs(Archipelago.MissingLocations or {}) do in_seed[id] = true end
    for _, id in ipairs(Archipelago.CheckedLocations or {}) do in_seed[id] = true end
    for id, code in pairs(LOCATION_MAPPING) do
        if not in_seed[id] then clear_location(code) end
    end
    for _, id in ipairs(Archipelago.CheckedLocations or {}) do
        if LOCATION_MAPPING[id] then clear_location(LOCATION_MAPPING[id]) end
    end
    Tracker.BulkUpdate = false
end

function onItem(index, item_id, item_name, player_number)
    if index <= CUR_INDEX then return end
    CUR_INDEX = index
    local entry = ITEM_MAPPING[item_id]
    if entry then add_item(entry[1], entry[2]) end
end

function onLocation(location_id, location_name)
    local code = LOCATION_MAPPING[location_id]
    if code then clear_location(code) end
end

Archipelago:AddClearHandler("clear handler", onClear)
Archipelago:AddItemHandler("item handler", onItem)
Archipelago:AddLocationHandler("location handler", onLocation)
