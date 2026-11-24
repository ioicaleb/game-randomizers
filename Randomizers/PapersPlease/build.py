#!/usr/bin/env python3
"""Papers, Please helpers.

    python3 build.py              # build the BepInEx plugin (dotnet) and the .apworld
    python3 build.py --install    # ...and copy the plugin into the game's BepInEx/plugins folder
    python3 build.py --release    # ...and zip a release: apworld, plugin, README and LICENSE in dist/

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
PACKAGE = "papersplease"
WORLD = os.path.join(HERE, PACKAGE)
RELEASE_NAME = "PapersPlease"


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
        path = os.path.join(lib, "common", "PapersPlease")
        if os.path.isdir(path):
            return path
    sys.exit("Papers, Please not found in any Steam library; set GAME_DIR")


def world_version() -> str:
    with open(os.path.join(WORLD, "archipelago.json")) as f:
        return json.load(f)["world_version"]

PLUGIN = os.path.join(HERE, "Plugin")
DLL = os.path.join(PLUGIN, "bin", "Release", "net6.0", "PapersPleaseArchipelago.dll")


def component_version() -> str:
    with open(os.path.join(PLUGIN, "Plugin.cs")) as f:
        return re.search(r'BepInPlugin\([^)]*"(\d+\.\d+\.\d+)"\)', f.read()).group(1)


def build_component() -> None:
    env = dict(os.environ, GAME_DIR=game_dir())
    subprocess.run(["dotnet", "build", "-c", "Release", "-nologo", "-v", "q"], cwd=PLUGIN, env=env, check=True)


def install_component() -> None:
    plugins = os.path.join(game_dir(), "BepInEx", "plugins")
    if not os.path.isdir(plugins):
        sys.exit(f"{plugins} does not exist; install BepInEx first")
    shutil.copy(DLL, plugins)
    print(f"installed the plugin to {plugins}")


def add_component(z: zipfile.ZipFile) -> None:
    z.write(DLL, "PapersPleaseArchipelago.dll")


def build() -> None:
    build_component()
    subprocess.run([sys.executable, os.path.join(REPO, "build_apworlds.py"), PACKAGE], check=True)


def release() -> None:
    world, component = world_version(), component_version()
    if world != component:
        sys.exit(f"version mismatch: world {world}, {plugin} {component}")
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
