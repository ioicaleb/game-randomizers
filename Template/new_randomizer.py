#!/usr/bin/env python3
"""Start a new randomizer from the template.

    python3 Template/new_randomizer.py "Game Name" gameNickname [--folder FolderName] [--author you]

Creates Randomizers/<Folder>/<gameNickname>/ (the world, with the names filled in) and copies the scanning tools
next to it. Afterwards `python3 build_apworlds.py gameNickname` builds it, like the others.
"""
import argparse, os, re, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("game", help='the game\'s exact name, e.g. "Hollow Knight"')
    p.add_argument("package", help="lowerCamelCase nickname, e.g. hollowKnight (also the .apworld name)")
    p.add_argument("--folder", help="folder under Randomizers/ (default: the game name without spaces)")
    p.add_argument("--author", default="you")
    p.add_argument("--dest", default=os.path.join(REPO, "Randomizers"), help=argparse.SUPPRESS)
    a = p.parse_args()

    if not re.fullmatch(r"[a-z][A-Za-z0-9]*", a.package):
        sys.exit("package must be lowerCamelCase letters/digits, e.g. hollowKnight")
    cls = a.package[0].upper() + a.package[1:]
    folder = a.folder or re.sub(r"[^A-Za-z0-9]", "", a.game)
    target = os.path.join(a.dest, folder)
    world = os.path.join(target, a.package)
    if os.path.exists(world):
        sys.exit(f"{world} already exists")

    os.makedirs(world)
    for name in sorted(os.listdir(os.path.join(HERE, "world"))):
        src = os.path.join(HERE, "world", name)
        if not os.path.isfile(src):
            continue
        text = open(src, encoding="utf-8").read()
        text = text.replace("__GAME__", a.game).replace("__CLASS__", cls).replace("__AUTHOR__", a.author)
        open(os.path.join(world, name), "w", encoding="utf-8").write(text)
    shutil.copytree(os.path.join(HERE, "tools"), os.path.join(target, "tools"), dirs_exist_ok=True,
                    ignore=shutil.ignore_patterns("__pycache__"))

    print(f"Created {world}")
    print(f"""
Next steps (Template/README.md explains each one):
  1. Find the signals:   python3 {folder}/tools/scan.py ...  and  memscan.py ...
  2. Fill in Items.py, Locations.py, Options.py and the regions in __init__.py
  3. Make Client.py read those signals and give items
  4. Build:              python3 build_apworlds.py {a.package}            (add --install to try it in Archipelago)
""")


if __name__ == "__main__":
    main()
