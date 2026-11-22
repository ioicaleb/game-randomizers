import asyncio, glob, json, os, re, websockets

APPIDS = ['748300']   # Treasure Hunter Simulator's Steam app id (saves: AppData/Local/TH/Saved/SaveGames)


def steam_libraries():
    """Every Steam library's steamapps folder: $STEAM_LIBRARY first, then the ones listed in Steam's libraryfolders.vdf."""
    home = os.path.expanduser("~")
    libs = [os.environ["STEAM_LIBRARY"]] if os.environ.get("STEAM_LIBRARY") else []
    for root in (os.path.join(home, ".steam/steam/steamapps"), os.path.join(home, ".local/share/Steam/steamapps")):
        libs.append(root)
        try:
            with open(os.path.join(root, "libraryfolders.vdf"), encoding="utf-8") as f:
                libs += [os.path.join(m, "steamapps") for m in re.findall(r'"path"\s+"([^"]+)"', f.read())]
        except OSError:
            pass
    return list(dict.fromkeys(libs))


def find_save_files():
    roots = [os.path.join(lib, "compatdata") for lib in steam_libraries()]
    found = []
    for r in roots:
        for aid in APPIDS:
            base = os.path.join(r, aid, "pfx/drive_c/users/steamuser")
            if os.path.isdir(base):
                found.extend(glob.glob(os.path.join(base, "**", "*.sav"), recursive=True))
    return found

async def main():
    url = input("Server (default ws://localhost:38281): ").strip() or "ws://localhost:38281"
    slot = ""
    while not slot:
        slot = input("Slot Name (your player name from the YAML): ").strip()
    pw = input("Password (blank if none): ").strip()

    checked = set()
    mtimes = {f: os.path.getmtime(f) for f in find_save_files()}
    base_size = None

    async with websockets.connect(url) as ws:
        await ws.recv()
        await ws.send(json.dumps([{
            "cmd": "Connect", "password": pw, "game": 'Treasure Hunter Simulator',
            "name": slot, "uuid": "treasurehunter-ap-auto",
            "version": {"major": 0, "minor": 5, "build": 0, "class": "Version"},
            "items_handling": 7, "tags": ["AP"]
        }]))
        print(f"[CONNECTED] Auto-watching Treasure Hunter Simulator save files for '{slot}'...")

        while True:
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=0.5)
                for pkt in json.loads(raw):
                    if pkt.get("cmd") == "Connected":
                        checked.update(pkt.get("checked_locations", []))
                    elif pkt.get("cmd") == "ReceivedItems":
                        for it in pkt.get("items", []):
                            print(f"[AP ITEM RECEIVED] Item ID {it['item']}")
            except asyncio.TimeoutError:
                pass

            for f in find_save_files():
                mt = os.path.getmtime(f)
                if f not in mtimes or mt > mtimes[f]:
                    mtimes[f] = mt
                    sz = os.path.getsize(f)
                    if base_size is None:
                        base_size = sz
                        print(f"[AUTO-DETECTED] Locked onto {os.path.basename(f)}!")
                    # The old version guessed checks from the save file's size, which sent wrong checks. Real checks
                    # (finished quests, unlocked maps, found items) need the in-game mod; until then, only report the save.
                    print(f"[SAVE] {os.path.basename(f)} changed ({sz} bytes). Checks are not sent yet.")


asyncio.run(main())
