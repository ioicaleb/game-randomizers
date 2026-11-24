#!/usr/bin/env python3
"""Retro Rewind helpers.

    python3 build.py              # build nothing extra (the mod is Lua) and the .apworld
    python3 build.py --install    # ...and copy the UE4SS mod into the game's ue4ss/Mods folder
    python3 build.py --release    # ...and zip a release: apworld, UE4SS mod, README and LICENSE in dist/

The game is found through Steam's library list; set GAME_DIR to override.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PACKAGE = "retrorewind"
WORLD = os.path.join(HERE, PACKAGE)
RELEASE_NAME = "RetroRewind"


def game_dir() -> str:
    if os.environ.get("GAME_DIR"):
        return os.environ["GAME_DIR"]
    props = os.path.join(HERE, "Plugin", "local.props")
    if os.path.exists(props):
        with open(props) as f:
            m = re.search(r"<GameDir>([^<]+)</GameDir>", f.read())
        if m:
            return m.group(1)
    home = os.path.expanduser("~")
    libs = []
    for root in (os.path.join(home, ".steam/steam/steamapps"), os.path.join(home, ".local/share/Steam/steamapps")):
        libs.append(root)
        try:
            with open(os.path.join(root, "libraryfolders.vdf")) as f:
                libs += [os.path.join(m, "steamapps") for m in re.findall(r'"path"\s+"([^"]+)"', f.read())]
        except OSError:
            pass
    for lib in libs:
        path = os.path.join(lib, "common", "RetroRewind")
        if os.path.isdir(path):
            return path
    sys.exit("Retro Rewind not found in any Steam library; set GAME_DIR")


def world_version() -> str:
    with open(os.path.join(WORLD, "archipelago.json")) as f:
        return json.load(f)["world_version"]

MOD = os.path.join(HERE, "UE4SSMod", "RetroRewindArchipelago")
MOD_FILES = ["enabled.txt", "Scripts/main.lua"]


def component_version() -> str:
    with open(os.path.join(MOD, "Scripts", "main.lua")) as f:
        return re.search(r'MOD_VERSION = "(\d+\.\d+\.\d+)"', f.read()).group(1)


def build_component() -> None:
    pass


def install_component() -> None:
    mods = os.path.join(game_dir(), "RetroRewind", "Binaries", "Win64", "ue4ss", "Mods")
    if not os.path.isdir(mods):
        sys.exit(f"{mods} does not exist; install UE4SS 4.x first")
    for rel in MOD_FILES:
        dest = os.path.join(mods, "RetroRewindArchipelago", rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        shutil.copy(os.path.join(MOD, rel), dest)
    print(f"installed the mod to {os.path.join(mods, 'RetroRewindArchipelago')}")


def add_component(z: zipfile.ZipFile) -> None:
    for rel in MOD_FILES:
        z.write(os.path.join(MOD, rel), f"RetroRewindArchipelago/{rel}")


def build() -> None:
    build_component()
    subprocess.run([sys.executable, os.path.join(REPO, "build_apworlds.py"), PACKAGE], check=True)


def release() -> None:
    world, component = world_version(), component_version()
    if world != component:
        sys.exit(f"version mismatch: world {world}, {mod} {component}")
    dist = os.path.join(HERE, "dist")
    os.makedirs(dist, exist_ok=True)
    out = os.path.join(dist, f"{RELEASE_NAME}-Archipelago-{world}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(HERE, f"{PACKAGE}.apworld"), f"{PACKAGE}.apworld")
        add_component(z)
        z.write(os.path.join(HERE, "README.md"), "README.md")
        z.write(os.path.join(REPO, "LICENSE"), "LICENSE")
    print(f"release: {out}")


def main() -> None:
    build()
    if "--install" in sys.argv:
        install_component()
    if "--release" in sys.argv:
        release()


if __name__ == "__main__":
    main()
