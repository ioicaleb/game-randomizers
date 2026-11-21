#!/usr/bin/env python3
"""Zip the retro_rewind world as it is in ./retro_rewind and install it into Archipelago's custom_worlds."""
import os, shutil, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "retro_rewind")
OUT = os.path.join(HERE, "retro_rewind.apworld")
INSTALL = "/mnt/E8A2D79FA2D77114/Games/Archipelago/custom_worlds/retro_rewind.apworld"

with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for fn in sorted(os.listdir(WORLD)):
        if fn.endswith(".py"):
            zf.write(os.path.join(WORLD, fn), arcname=f"retro_rewind/{fn}")
shutil.copy(OUT, INSTALL)
print("[SUCCESS] Built", OUT, "and installed", INSTALL)
