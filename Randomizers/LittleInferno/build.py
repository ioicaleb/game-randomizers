#!/usr/bin/env python3
"""Little Inferno helpers.

    python3 build.py              # build nothing extra (the client is in the apworld) and the .apworld
    python3 build.py --install    # ...and copy nothing (the client is in the apworld)
    python3 build.py --release    # ...and zip a release: apworld, README and LICENSE in dist/
"""
import json
import os
import subprocess
import sys
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
PACKAGE = "littleinferno"
WORLD = os.path.join(HERE, PACKAGE)
RELEASE_NAME = "LittleInferno"


def world_version() -> str:
    with open(os.path.join(WORLD, "archipelago.json")) as f:
        return json.load(f)["world_version"]


def component_version() -> str:
    return world_version()


def build_component() -> None:
    pass


def install_component() -> None:
    pass


def add_component(z: zipfile.ZipFile) -> None:
    pass


def build() -> None:
    build_component()
    subprocess.run([sys.executable, os.path.join(REPO, "build_apworlds.py"), PACKAGE], check=True)


def release() -> None:
    world, component = world_version(), component_version()
    if world != component:
        sys.exit(f"version mismatch: world {world}, {world} {component}")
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
