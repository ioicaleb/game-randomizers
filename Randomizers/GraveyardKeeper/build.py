#!/usr/bin/env python3
"""Graveyard Keeper helpers.

    python3 build.py              # build the BepInEx plugin (dotnet) and the .apworld
    python3 build.py --install    # ...and copy the plugin into the game's BepInEx/plugins folder
    python3 build.py --release    # ...and zip a release: apworld, plugin, README and LICENSE in dist/

The game is found through Steam's library list; set GAME_DIR (or Plugin/local.props) to override.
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
WORLD = os.path.join(HERE, "graveyardkeeper")
PLUGIN = os.path.join(HERE, "Plugin")
DLL = os.path.join(PLUGIN, "bin", "Release", "net472", "GraveyardKeeperArchipelago.dll")


def game_dir() -> str:
    if os.environ.get("GAME_DIR"):
        return os.environ["GAME_DIR"]
    try:
        with open(os.path.join(PLUGIN, "local.props")) as f:
            m = re.search(r"<GameDir>([^<]+)</GameDir>", f.read())
        if m:
            return m.group(1)
    except OSError:
        pass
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
        path = os.path.join(lib, "common", "Graveyard Keeper")
        if os.path.isdir(path):
            return path
    sys.exit("Graveyard Keeper not found in any Steam library; set GAME_DIR")


def versions() -> tuple[str, str]:
    with open(os.path.join(WORLD, "archipelago.json")) as f:
        world = json.load(f)["world_version"]
    with open(os.path.join(PLUGIN, "Plugin.cs")) as f:
        plugin = re.search(r'BepInPlugin\([^)]*"(\d+\.\d+\.\d+)"\)', f.read()).group(1)
    return world, plugin


def build() -> None:
    env = dict(os.environ, GAME_DIR=game_dir())
    subprocess.run(["dotnet", "build", "-c", "Release", "-nologo", "-v", "q"], cwd=PLUGIN, env=env, check=True)
    subprocess.run([sys.executable, os.path.join(REPO, "build_apworlds.py"), "graveyardkeeper"], check=True)


def install() -> None:
    plugins = os.path.join(game_dir(), "BepInEx", "plugins")
    if not os.path.isdir(plugins):
        sys.exit(f"{plugins} does not exist; install BepInEx 5 first")
    shutil.copy(DLL, plugins)
    print(f"installed the plugin to {plugins}")


def release() -> None:
    world, plugin = versions()
    if world != plugin:
        sys.exit(f"version mismatch: world {world}, plugin {plugin}")
    dist = os.path.join(HERE, "dist")
    os.makedirs(dist, exist_ok=True)
    out = os.path.join(dist, f"GraveyardKeeper-Archipelago-{world}.zip")
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(os.path.join(HERE, "graveyardkeeper.apworld"), "graveyardkeeper.apworld")
        z.write(DLL, "GraveyardKeeperArchipelago.dll")
        z.write(os.path.join(HERE, "README.md"), "README.md")
        z.write(os.path.join(REPO, "LICENSE"), "LICENSE")
    print(f"release: {out}")


def main() -> None:
    build()
    if "--install" in sys.argv:
        install()
    if "--release" in sys.argv:
        release()


if __name__ == "__main__":
    main()
