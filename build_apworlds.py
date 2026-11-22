#!/usr/bin/env python3
"""Build every randomizer's .apworld (or the ones named) and optionally install them.

    python3 build_apworlds.py                       # build all into each randomizer's folder
    python3 build_apworlds.py houseFlipper          # build just one (or several)
    python3 build_apworlds.py --install             # ...and copy them into Archipelago's custom_worlds

--install needs to know where Archipelago lives: set ARCHIPELAGO_DIR, or put {"archipelago": "/path/to/Archipelago"}
in local_paths.json next to this script (that file is git-ignored, so your paths stay on your machine).
Installing also removes the old snake_case copies (gdt.apworld, spsot.apworld, ...), since Archipelago refuses
to load two worlds for the same game.
"""
import json, os, runpy, shutil, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
R = os.path.join(HERE, "Randomizers")

# Old snake_case names, removed from custom_worlds on install so Archipelago doesn't see the game twice.
OLD_NAMES = {
    "gameDevTycoon": "gdt", "graveyardKeeper": "graveyard_keeper", "houseFlipper": "house_flipper",
    "littleInferno": "little_inferno", "retroRewind": "retro_rewind", "shadowsOverLoathing": "shadows_over_loathing",
    "stickOfTruth": "spsot", "treasureHunterSim": "treasure_hunter",
}


def discover():
    """Every world in the repo: any Randomizers/<Folder>/<package>/ that has an archipelago.json manifest."""
    worlds = {}
    for folder in sorted(os.listdir(R)):
        base = os.path.join(R, folder)
        if not os.path.isdir(base):
            continue
        for package in sorted(os.listdir(base)):
            if os.path.isfile(os.path.join(base, package, "archipelago.json")):
                worlds[package] = (folder, OLD_NAMES.get(package))
    return worlds


WORLDS = discover()


def archipelago_dir():
    path = os.environ.get("ARCHIPELAGO_DIR")
    cfg = os.path.join(HERE, "local_paths.json")
    if not path and os.path.exists(cfg):
        path = json.load(open(cfg)).get("archipelago")
    if not path or not os.path.isdir(os.path.join(path, "custom_worlds")):
        sys.exit("--install: set ARCHIPELAGO_DIR or local_paths.json to your Archipelago folder (the one with custom_worlds)")
    return os.path.join(path, "custom_worlds")


def build(name):
    folder, _ = WORLDS[name]
    world = os.path.join(R, folder, name)
    files = sorted(f for f in os.listdir(world) if f.endswith((".py", ".json")))
    empty = [f for f in files if f.endswith(".py") and os.path.getsize(os.path.join(world, f)) == 0]
    if empty:
        sys.exit(f"{name}: refusing to build, these files are empty: {empty}")
    if name == "gameDevTycoon":                     # keep the mod's item/location tables in step with the world
        runpy.run_path(os.path.join(R, folder, "build.py"), run_name="sync")["sync_tables"]()
    out = os.path.join(R, folder, f"{name}.apworld")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in files:
            zf.write(os.path.join(world, f), arcname=f"{name}/{f}")
        docs = os.path.join(world, "docs")
        if os.path.isdir(docs):
            for f in sorted(os.listdir(docs)):
                zf.write(os.path.join(docs, f), arcname=f"{name}/docs/{f}")
    print(f"built {out}")
    return out


def main():
    install = "--install" in sys.argv
    names = [a for a in sys.argv[1:] if not a.startswith("--")] or list(WORLDS)
    unknown = [n for n in names if n not in WORLDS]
    if unknown:
        sys.exit(f"unknown world(s) {unknown}; choose from {list(WORLDS)}")
    target = archipelago_dir() if install else None
    for name in names:
        out = build(name)
        if target:
            old = WORLDS[name][1]
            if old and os.path.exists(os.path.join(target, f"{old}.apworld")):
                os.remove(os.path.join(target, f"{old}.apworld"))
                print(f"  removed old {old}.apworld")
            shutil.copy(out, os.path.join(target, f"{name}.apworld"))
            print(f"  installed to {target}")


if __name__ == "__main__":
    main()
