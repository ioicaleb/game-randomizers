"""Everything the Papers, Please world, client and plugin agree on (see ../DESIGN.md).

plugin -> client (events.txt):  day <n> | token <id> | ending <endId> | buy_upgrade <UPGRADE>
client -> plugin (state.txt):   slot <key> | toolset <FEATURE> | tool <FEATURE> | upgrade <UPGRADE>
                                | voucher <food|heat|rent|medicine> | grant <index> credits <n> | end
"""

GAME = "Papers, Please"
ITEM_BASE = 20000
LOC_BASE = 10000
FIRST_DAY, LAST_DAY = 1, 31

# play.day.Feature names. The plugin reads each one's real bit (its _hx_index) from the game, so order doesn't matter.
FEATURES = [
    "INSPECT",
    "GATE_DENIAL",
    "DETAIN",
    "FINGERPRINT",
    "SEARCH",
    "FILER",
    "SNIPING",
    "FORGERY",
    "CRIMINALS",
    "DENIAL_REASON",
    "BORDER_TARGET",
    "KEEP_ESCAPE_PASSPORTS",
    "SUICIDE_BOMBER",
    "HARDER",
]

# the inspection tools that arrive from the multiworld (the other features stay with the story)
TOOLS = {
    "Inspection Mode Authorization": "INSPECT",
    "Detainment Authority": "DETAIN",
    "Fingerprint Records Access": "FINGERPRINT",
    "Body Scanner Clearance": "SEARCH",
    "Document Filing Cabinet": "FILER",
    "Wanted Criminals Bulletin": "CRIMINALS",
    "Denial Reason Stamp": "DENIAL_REASON",
}
TOOL_MASK = sum(1 << FEATURES.index(f) for f in TOOLS.values())

# booth upgrades offered at night on desktop (multitouch is for touch screens)
UPGRADES = {
    "Booth Modification Order: Inspect Hotkey": "INSPECT_HOTKEY",
    "Booth Modification Order: Stamp Bar Hotkey": "STAMPBAR_HOTKEY",
    "Booth Modification Order: Rulebook Tabs": "RULEBOOK_TABS",
    "Booth Modification Order: Quick Inspect": "INSPECT_DOUBLECLICK",
}

# filler: ministry vouchers (one night expense free) and credits
VOUCHERS = {
    "Medical Allotment, Form M-4": "medicine",
    "Labor Ration Coupon": "food",
    "Fuel Allocation Notice": "heat",
    "Housing Payment Deferral": "rent",
}
VOUCHER_WEIGHTS = {
    "Medical Allotment, Form M-4": 4,
    "Labor Ration Coupon": 4,
    "Fuel Allocation Notice": 4,
    "Housing Payment Deferral": 1,
}
CREDITS_ITEM, CREDITS_AMOUNT = "Ministry of Labor Bonus", 20

TOKENS = {  # token check name -> text that identifies it in the game's token id
    "Antegria Token": "antegria",
    "Arstotzka Token": "arstotzka",
    "Impor Token": "impor",
    "Kolechia Token": "kolechia",
    "Obristan Token": "obristan",
    "Republia Token": "republia",
    "United Federation Token": "united",
}

# endings (EndScreen endId) -> goal option key
ENDINGS = [
    "in-debt",
    "family-dead",
    "turned-over-ezic-docs",
    "caught-with-ezic-money",
    "killed-innocent",
    "tranqed-innocent",
    "killed-guard",
    "tranqed-guard",
    "killed-target",
    "tranqed-target",
    "stuff-on-walls",
    "arrested-boss-buddy",
    "wall-destroyed",
    "help-ezic-kill-attackers-wall-safe",
    "help-ezic-kill-attackers-wall-destroyed",
    "help-few-ezic",
    "escape",
    "help-ezic-hold-fire",
    "ignore-ezic",
]

ITEMS: dict[str, int] = {}
for i, n in enumerate(TOOLS):
    ITEMS[n] = ITEM_BASE + 1 + i  # 20001..
for i, n in enumerate(UPGRADES):
    ITEMS[n] = ITEM_BASE + 50 + i  # 20050..
for i, n in enumerate(VOUCHERS):
    ITEMS[n] = ITEM_BASE + 100 + i  # 20100..
ITEMS[CREDITS_ITEM] = ITEM_BASE + 150

LOCATIONS: dict[str, int] = {}
for d in range(FIRST_DAY + 1, LAST_DAY + 1):
    LOCATIONS[f"Report for Duty: Day {d}"] = LOC_BASE + d  # 10002..10031
for i, n in enumerate(TOKENS):
    LOCATIONS[f"Collect the {n}"] = LOC_BASE + 100 + i  # 10100..
for i, n in enumerate(UPGRADES.values()):
    LOCATIONS[f"Purchase Booth Upgrade: {n.replace('_', ' ').title()}"] = LOC_BASE + 200 + i


def event_location(event: str) -> str | None:
    """The check an event from the plugin completes, if any."""
    words = event.split()
    if len(words) != 2:
        return None
    kind, value = words
    if kind == "day" and value.isdigit():
        return f"Report for Duty: Day {int(value)}" if FIRST_DAY < int(value) <= LAST_DAY else None
    if kind == "token":
        for name, key in TOKENS.items():
            if key in value:
                return f"Collect the {name}"
    if kind == "buy_upgrade" and value in UPGRADES.values():
        return f"Purchase Booth Upgrade: {value.replace('_', ' ').title()}"
    return None
