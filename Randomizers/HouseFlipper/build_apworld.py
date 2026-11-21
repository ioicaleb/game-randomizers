#!/usr/bin/env python3
"""Zip the house_flipper world as it is in ./house_flipper and install it into Archipelago's custom_worlds."""
import os, shutil, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "house_flipper")
OUT = os.path.join(HERE, "house_flipper.apworld")
INSTALL = "/mnt/E8A2D79FA2D77114/Games/Archipelago/custom_worlds/house_flipper.apworld"

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for fn in sorted(os.listdir(WORLD)):
        if fn.endswith(".py"):
            zf.write(os.path.join(WORLD, fn), arcname=f"house_flipper/{fn}")
shutil.copy(OUT, INSTALL)
print("[SUCCESS] Built", OUT, "and installed", INSTALL)
