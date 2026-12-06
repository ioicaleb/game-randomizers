#!/usr/bin/env python3
"""Game Dev Tycoon helpers.

    python3 build.py              # sync archipelago.js's item/location tables from gamedevtycoon/
    python3 build.py --install    # ...and copy the mod into the game's mods folder
    python3 build.py --release    # ...and zip a release: apworld, mod folder, README and LICENSE in dist/

The .apworld itself is built by ../../build_apworlds.py (which also runs the sync).
The game is found through Steam's library list; set GDT_GAME_DIR to override.
"""
import json, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "gamedevtycoon")
MOD = os.path.join(HERE, "GDT_Archipelago")


def game_dir():
    if os.environ.get("GDT_GAME_DIR"):
        return os.environ["GDT_GAME_DIR"]
    home = os.path.expanduser("~")
    libs = []
    for root in (os.path.join(home, ".steam/steam/steamapps"), os.path.join(home, ".local/share/Steam/steamapps")):
        libs.append(root)
        try:
            libs += [os.path.join(m, "steamapps") for m in re.findall(r'"path"\s+"([^"]+)"', open(os.path.join(root, "libraryfolders.vdf")).read())]
        except OSError:
            pass
    for lib in libs:
        if os.path.isdir(os.path.join(lib, "common", "Game Dev Tycoon")):
            return os.path.join(lib, "common", "Game Dev Tycoon")
    sys.exit("Game Dev Tycoon not found in any Steam library; set GDT_GAME_DIR")


def table(filename, stub, name):
    src = open(os.path.join(WORLD, filename)).read().replace(stub, "")
    ns = {}
    exec(src, {"Item": object, "Location": object}, ns)
    return ns[name]


def sync_tables():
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


def install_mod():
    mods = os.path.join(game_dir(), "mods", "GDT_Archipelago")
    os.makedirs(mods, exist_ok=True)
    for f in ("archipelago.js", "package.json"):
        shutil.copy(os.path.join(MOD, f), os.path.join(mods, f))
    for stale in ("ap_data.js", "source.js"):
        p = os.path.join(mods, stale)
        if os.path.exists(p):
            os.remove(p)
    print(f"installed the mod to {mods}")


def release():
    import subprocess
    import zipfile

    repo = os.path.dirname(os.path.dirname(HERE))
    subprocess.run([sys.executable, os.path.join(repo, "build_apworlds.py"), "gamedevtycoon"], check=True)
    version = json.load(open(os.path.join(WORLD, "archipelago.json")))["world_version"]
    mod_version = json.load(open(os.path.join(MOD, "package.json")))["version"]
    if version != mod_version:
        sys.exit(f"version mismatch: world {version}, mod {mod_version}")
    dist = os.path.join(HERE, "dist")
    os.makedirs(dist, exist_ok=True)
    out = os.path.join(dist, f"GameDevTycoon-Archipelago-{version}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(HERE, "gamedevtycoon.apworld"), "gamedevtycoon.apworld")
        for f in ("archipelago.js", "package.json"):
            z.write(os.path.join(MOD, f), f"GDT_Archipelago/{f}")
        z.write(os.path.join(HERE, "README.md"), "README.md")
        z.write(os.path.join(repo, "LICENSE"), "LICENSE")
    print(f"release: {out}")


def main():
    sync_tables()
    if "--install" in sys.argv:
        install_mod()
    if "--release" in sys.argv:
        release()


if __name__ == "__main__":
    main()
