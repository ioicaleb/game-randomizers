#!/usr/bin/env python3
"""Build Game Dev Tycoon: sync the mod's item/location tables from the apworld, zip gdt.apworld, and
optionally install both.

    python3 build.py             # sync archipelago.js + build gdt.apworld
    python3 build.py --install   # ...and copy them into Archipelago and the game's mods folder
"""
import json, os, re, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "gdt")
MOD = os.path.join(HERE, "GDT_Archipelago")
ARCHIPELAGO = "/mnt/E8A2D79FA2D77114/Games/Archipelago/custom_worlds"
GAME_MODS = "/mnt/E8A2D79FA2D77114/SteamLibrary/steamapps/common/Game Dev Tycoon/mods/GDT_Archipelago"


def table(filename, stub, name):
    src = open(os.path.join(WORLD, filename)).read().replace(stub, "")
    ns = {}
    exec(src, {"Item": object, "Location": object}, ns)
    return ns[name]


def main():
    items = table("Items.py", "from BaseClasses import Item", "ITEM_TABLE")
    locs = table("Locations.py", "from BaseClasses import Location", "LOCATION_TABLE")

    js_path = os.path.join(MOD, "archipelago.js")
    js = open(js_path).read()
    item_names = json.dumps({str(v): k for k, v in sorted(items.items(), key=lambda kv: kv[1])})
    js, n1 = re.subn(r"var ITEM_NAMES = .*?;\n", lambda _: f"var ITEM_NAMES = {item_names};\n", js, count=1)
    js, n2 = re.subn(r"var LOCATION_IDS = .*?;\n", lambda _: f"var LOCATION_IDS = {json.dumps(sorted(locs.values()))};\n", js, count=1)
    if n1 != 1 or n2 != 1:
        sys.exit("archipelago.js: could not find the ITEM_NAMES / LOCATION_IDS lines")
    open(js_path, "w").write(js)
    print(f"archipelago.js: {len(items)} items, {len(locs)} locations")

    out = os.path.join(HERE, "gdt.apworld")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for f in sorted(os.listdir(WORLD)):
            if f.endswith(".py"):
                z.write(os.path.join(WORLD, f), f"gdt/{f}")
    print(f"built {out}")

    if "--install" in sys.argv:
        shutil.copy(out, os.path.join(ARCHIPELAGO, "gdt.apworld"))
        os.makedirs(GAME_MODS, exist_ok=True)
        for f in ("archipelago.js", "package.json"):
            shutil.copy(os.path.join(MOD, f), os.path.join(GAME_MODS, f))
        for stale in ("ap_data.js", "source.js"):
            p = os.path.join(GAME_MODS, stale)
            if os.path.exists(p):
                os.remove(p)
        print(f"installed to {ARCHIPELAGO} and {GAME_MODS}")


if __name__ == "__main__":
    main()
