#!/usr/bin/env python3
"""Zip the little_inferno world (including its Launcher client) and install it into Archipelago's custom_worlds."""
import os, shutil, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
WORLD = os.path.join(HERE, "little_inferno")
OUT = os.path.join(HERE, "little_inferno.apworld")
INSTALL = "/mnt/E8A2D79FA2D77114/Games/Archipelago/custom_worlds/little_inferno.apworld"

for fn in os.listdir(WORLD):
    if fn.endswith(".py") and os.path.getsize(os.path.join(WORLD, fn)) == 0:
        raise SystemExit(f"[ERROR] {fn} is empty - refusing to build a broken apworld")
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as zf:
    for fn in sorted(os.listdir(WORLD)):
        if fn.endswith(".py"):
            zf.write(os.path.join(WORLD, fn), arcname=f"little_inferno/{fn}")
shutil.copy(OUT, INSTALL)
print("[SUCCESS] Built", OUT, "and installed", INSTALL)
