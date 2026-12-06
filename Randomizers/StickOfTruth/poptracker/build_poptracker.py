#!/usr/bin/env python3
"""Build the PopTracker pack for South Park: The Stick of Truth from the world's own data (stickoftruth/Data.py),
so item/location ids can never drift from the apworld.

    python3 build_poptracker.py             # writes ./pack and stickoftruth_poptracker.zip
    python3 build_poptracker.py --install   # ...and copies the zip into PopTracker's packs folder

--install reads the packs folder from POPTRACKER_PACKS or "poptracker_packs" in the repo's local_paths.json.
"""
import importlib
import json
import os
import shutil
import sys
import types
import zipfile

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SOT = os.path.dirname(HERE)
REPO = os.path.dirname(os.path.dirname(SOT))
PACK = os.path.join(HERE, "pack")
VERSION = "1.0.0"

# Load stickoftruth.Data without importing Archipelago (its __init__ needs BaseClasses)
_pkg = types.ModuleType("stickoftruth")
_pkg.__path__ = [os.path.join(SOT, "stickoftruth")]
sys.modules["stickoftruth"] = _pkg
D = importlib.import_module("stickoftruth.Data")

REGIONS = ["South Park Town", "School & Dungeons", "Canada & Endgame"]
POOL_NAMES = {
    "Weapon": "Weapons", "Armor": "Armor", "StrapOrPatch": "Straps & Patches", "Cosmetic": "Cosmetics",
    "Chinpokomon": "Chinpokomon", "QuestItem": "Quest Items", "QuestEntryKey": "Keys",
    "QuestTier1": "Quest Items", "QuestTier2": "Quest Items",
}
# region rules: PopTracker access rules (each string is AND, the list is OR)
REGION_RULES = {
    0: [],
    1: ["community_center_key", "classroom_key"],
    2: ["community_center_key,passport,clinic_records", "classroom_key,passport,clinic_records"],
}
KEY_ITEMS = [  # (code, AP item name, label on the icon, colour)
    ("community_center_key", "Community Center Key", "CC", "#c0392b"),
    ("classroom_key", "4th Grade Classroom Key", "4th", "#2980b9"),
    ("passport", "Passport", "PP", "#8e44ad"),
    ("clinic_records", "Clinic Records", "CR", "#16a085"),
    ("princess_letter", "Princess's Letter", "PL", "#d35400"),
]
COLORS = {"bg": "#1d2733", "panel": "#2c3e50", "text": "#ecf0f1"}


def font(size):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(f, size)
        except OSError:
            continue
    return ImageFont.load_default()


def icon(path, text, color, size=64, dim=False):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    fill = color if not dim else "#555555"
    d.rounded_rectangle((2, 2, size - 3, size - 3), radius=12, fill=fill, outline="#ffffff", width=3)
    f = font(22 if len(text) <= 2 else 18)
    w, h = d.textbbox((0, 0), text, font=f)[2:]
    d.text(((size - w) / 2, (size - h) / 2 - 2), text, font=f, fill="#ffffff")
    img.save(path)


def caption(draw, cx, y, text):
    """Pin caption, centered under the pin."""
    f = font(14)
    w = draw.textbbox((0, 0), text, font=f)[2]
    draw.text((cx - w / 2, y), text, font=f, fill=COLORS["text"])


def write_json(rel, data):
    path = os.path.join(PACK, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)


def build():
    if os.path.isdir(PACK):
        shutil.rmtree(PACK)
    os.makedirs(os.path.join(PACK, "images", "items"))
    os.makedirs(os.path.join(PACK, "images", "maps"))

    # ---- items -------------------------------------------------------------------------------
    items = []
    for code, name, label, color in KEY_ITEMS:
        icon(os.path.join(PACK, "images/items", code + ".png"), label, color)
        items.append({"name": name, "type": "toggle", "img": f"images/items/{code}.png", "codes": code})
    icon(os.path.join(PACK, "images/items/chinpokomon.png"), "CH", "#f1c40f")
    icon(os.path.join(PACK, "images/items/friend.png"), "FB", "#3b5998")
    items.append({"name": "Chinpokomon", "type": "consumable", "img": "images/items/chinpokomon.png",
                  "codes": "chinpokomon", "max_quantity": 30})
    items.append({"name": "Friends", "type": "consumable", "img": "images/items/friend.png",
                  "codes": "friends", "max_quantity": len(D.FRIEND_LIST)})
    write_json("items/items.json", items)

    # ---- map ---------------------------------------------------------------------------------
    W, H = 1200, 820
    img = Image.new("RGB", (W, H), COLORS["bg"])
    d = ImageDraw.Draw(img)
    panels = {0: (20, 20, 590, 400), 1: (610, 20, 1180, 400), 2: (20, 420, 590, 800), "friends": (610, 420, 1180, 800)}
    titles = {0: REGIONS[0], 1: REGIONS[1], 2: REGIONS[2], "friends": "Friend Requests"}
    for k, (x0, y0, x1, y1) in panels.items():
        d.rounded_rectangle((x0, y0, x1, y1), radius=16, fill=COLORS["panel"])
        d.text((x0 + 18, y0 + 12), titles[k], font=font(28), fill=COLORS["text"])
    hints = {1: "needs Community Center Key or 4th Grade Classroom Key",
             2: "also needs Passport + Clinic Records"}
    for k, t in hints.items():
        x0, y0 = panels[k][:2]
        d.text((x0 + 18, y0 + 48), t, font=font(14), fill="#95a5a6")
    img.save(os.path.join(PACK, "images/maps/south_park.png"))
    write_json("maps/maps.json", [{"name": "South Park", "img": "images/maps/south_park.png",
                                   "location_size": 34, "location_border_thickness": 3}])

    # ---- locations ---------------------------------------------------------------------------
    groups = {}
    for d_ in D.UNIQUE_ITEMS:
        groups.setdefault((min(d_.sphere, 2), d_.pool), []).append(d_)
    location_mapping = {}
    children = []
    for region in range(3):
        x0, y0, x1, _ = panels[region]
        pools = [p for p in POOL_NAMES if (region, p) in groups]
        for n, pool in enumerate(pools):
            pin_name = POOL_NAMES[pool]
            col, row = n % 3, n // 3
            px, py = x0 + 100 + col * 185, y0 + 120 + row * 95
            sections = []
            for d_ in sorted(groups[(region, pool)], key=lambda x: x.index):
                sections.append({"name": d_.label})
                location_mapping[D.ITEM_BASE + d_.index] = f"@{REGIONS[region]}/{pin_name}/{d_.label}"
            loc = {"name": pin_name, "map_locations": [{"map": "South Park", "x": px, "y": py}], "sections": sections}
            if REGION_RULES[region]:
                loc["access_rules"] = REGION_RULES[region]
            children.append({"name": REGIONS[region], "children": [loc]})
            caption(d, px, py + 22, pin_name)
    # friends: one pin each, laid out in the friends panel
    fx0, fy0 = panels["friends"][:2]
    friend_sections = []
    for n, f in enumerate(D.FRIEND_LIST):
        friend_sections.append({"name": f.replace("friend_", "").replace("_", " ").title()})
        location_mapping[D.FRIEND_BASE + n] = f"@Friend Requests/Facebook/{friend_sections[-1]['name']}"
    children.append({"name": "Friend Requests", "children": [{
        "name": "Facebook", "map_locations": [{"map": "South Park", "x": fx0 + 285, "y": fy0 + 200}],
        "sections": friend_sections}]})
    caption(d, fx0 + 285, fy0 + 222, "Facebook")
    img.save(os.path.join(PACK, "images/maps/south_park.png"))      # again, now with pin labels
    # merge region entries so each region is one parent with all its pins
    merged = {}
    for c in children:
        merged.setdefault(c["name"], {"name": c["name"], "children": []})["children"] += c["children"]
    write_json("locations/locations.json", list(merged.values()))

    # ---- layouts -----------------------------------------------------------------------------
    write_json("layouts/items.json", {"shared_item_grid": {
        "type": "itemgrid", "item_margin": "4,4", "item_size": 48,
        "rows": [[c for c, *_ in KEY_ITEMS], ["chinpokomon", "friends"]]}})
    write_json("layouts/tracker.json", {"tracker_default": {
        "type": "container", "background": COLORS["bg"],
        "content": {"type": "dock", "dropshadow": True, "content": [
            {"type": "dock", "dock": "left", "v_alignment": "stretch",
             "content": [{"type": "group", "header": "Items", "dock": "top",
                          "content": {"type": "layout", "key": "shared_item_grid"}}]},
            {"type": "tabbed", "tabs": [{"title": "South Park", "content": {"type": "map", "maps": ["South Park"]}}]},
        ]}}})
    write_json("layouts/broadcast.json", {"tracker_broadcast": {
        "type": "array", "orientation": "vertical", "content": [{"type": "layout", "key": "shared_item_grid"}]}})

    # ---- scripts -----------------------------------------------------------------------------
    item_mapping = {D.ITEM_BASE + D.ITEM_BY_LABEL[name].index: code
                    for code, name, *_ in KEY_ITEMS if name in D.ITEM_BY_LABEL}
    chinpo = [D.ITEM_BASE + d_.index for d_ in D.UNIQUE_ITEMS if d_.pool == "Chinpokomon"]
    friends = [D.FRIEND_BASE + n for n in range(len(D.FRIEND_LIST))]
    lua = ["-- generated by build_poptracker.py from stickoftruth/Data.py: do not edit by hand", "ITEM_MAPPING = {"]
    lua += [f'  [{k}] = {{"{v}", "toggle"}},' for k, v in sorted(item_mapping.items())]
    lua += [f'  [{k}] = {{"chinpokomon", "consumable"}},' for k in chinpo]
    lua += [f'  [{k}] = {{"friends", "consumable"}},' for k in friends]
    lua += ["}", "LOCATION_MAPPING = {"]
    lua += [f'  [{k}] = {json.dumps(v, ensure_ascii=False)},' for k, v in sorted(location_mapping.items())]
    lua += ["}"]
    os.makedirs(os.path.join(PACK, "scripts"), exist_ok=True)
    with open(os.path.join(PACK, "scripts/mappings.lua"), "w", encoding="utf-8") as f:
        f.write("\n".join(lua) + "\n")
    shutil.copy(os.path.join(HERE, "autotracking.lua"), os.path.join(PACK, "scripts/autotracking.lua"))
    with open(os.path.join(PACK, "scripts/init.lua"), "w") as f:
        f.write('Tracker:AddItems("items/items.json")\n'
                'Tracker:AddMaps("maps/maps.json")\n'
                'Tracker:AddLocations("locations/locations.json")\n'
                'Tracker:AddLayouts("layouts/items.json")\n'
                'Tracker:AddLayouts("layouts/tracker.json")\n'
                'Tracker:AddLayouts("layouts/broadcast.json")\n'
                'ScriptHost:LoadScript("scripts/mappings.lua")\n'
                'if PopVersion and PopVersion >= "0.18.0" then\n'
                '  ScriptHost:LoadScript("scripts/autotracking.lua")\n'
                'end\n')
    write_json("manifest.json", {
        "name": "South Park: The Stick of Truth (Archipelago)", "game_name": "South Park: The Stick of Truth",
        "package_version": VERSION, "package_uid": "sot_archipelago", "author": "ioicaleb",
        "min_poptracker_version": "0.25.0",
        "variants": {"standard": {"display_name": "Map Tracker", "flags": ["ap"]}}})
    print(f"pack: {len(location_mapping)} checks, {len(item_mapping) + len(chinpo) + len(friends)} tracked item ids")

    out = os.path.join(SOT, "stickoftruth_poptracker.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, files in os.walk(PACK):
            for fn in files:
                full = os.path.join(root, fn)
                z.write(full, os.path.join("sot_archipelago", os.path.relpath(full, PACK)))
    print("built", out)
    return out


def packs_dir():
    path = os.environ.get("POPTRACKER_PACKS")
    cfg = os.path.join(REPO, "local_paths.json")
    if not path and os.path.exists(cfg):
        path = json.load(open(cfg)).get("poptracker_packs")
    if not path or not os.path.isdir(path):
        sys.exit("--install: set POPTRACKER_PACKS or \"poptracker_packs\" in local_paths.json")
    return path


if __name__ == "__main__":
    zip_path = build()
    if "--install" in sys.argv:
        dest = os.path.join(packs_dir(), os.path.basename(zip_path))
        shutil.copy(zip_path, dest)
        print("installed", dest)
