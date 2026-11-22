"""__GAME__ client (the play side: runs next to the game the whole session).

Started from the Archipelago Launcher ("__GAME__ Client"). Archipelago's CommonClient handles the server
connection, the text window and the /commands; this file only has to answer three questions, every tick:

  1. What did the player do?   -> read_game_state() + find_new_checks()  -> send LocationChecks
  2. What did they receive?    -> on_package("ReceivedItems")            -> give_item()
  3. Did they win?             -> goal_reached()                         -> send StatusUpdate (goal)

The example below watches the game's save folder (the most reliable signal: a save only lists what you really
have). Swap the TODO parts for whatever your game offers: a mod's log file, memory (see Template/tools/memscan.py
and the Little Inferno client), a BepInEx/UE4SS plugin talking over a socket, ...
"""
import asyncio
import glob
import json
import os
import re
from typing import Dict, Optional, Set

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

GAME = "__GAME__"
STEAM_APP_ID = "0"            # TODO the game's Steam app id (store URL number), used to find its Proton prefix
SAVE_GLOB = "**/*.sav"        # TODO which files are saves, relative to the save folder


def steam_libraries():
    """Every Steam library's steamapps folder: $STEAM_LIBRARY first, then the ones in Steam's libraryfolders.vdf."""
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


def find_save_folder() -> Optional[str]:
    """TODO point this at the game's real save folder. Override with the environment variable SAVE_DIR."""
    if os.environ.get("SAVE_DIR"):
        return os.environ["SAVE_DIR"]
    for lib in steam_libraries():
        prefix = os.path.join(lib, "compatdata", STEAM_APP_ID, "pfx", "drive_c", "users", "steamuser")
        if os.path.isdir(prefix):
            return prefix                                   # narrow this down once you know where saves live
    return None


def read_game_state(save_folder: str) -> Optional[Dict[str, float]]:
    """Read the newest save and return what's in it as {name: value}.

    TODO replace with the real format. Stick of Truth example: every script variable is
    [marker 50 F7 B9 00][hash][len][cap][name\\0 ...] with a float 32 bytes after the name.
    Find your game's format with:  scan.py strings <save> --grep flag   and   scan.py diff before.sav after.sav
    """
    saves = sorted(glob.glob(os.path.join(save_folder, SAVE_GLOB), recursive=True), key=os.path.getmtime)
    if not saves:
        return None
    with open(saves[-1], "rb") as f:
        data = f.read()
    # Placeholder: treat every readable word in the save as a flag that is "on".
    return {m.group().decode(): 1.0 for m in re.finditer(rb"[a-z][a-z0-9_]{4,63}", data)}


# location id -> (state name, minimum value). TODO fill from Locations.py's "detected_by" notes.
LOCATION_SIGNALS: Dict[int, tuple] = {
    10000: ("chest_01_opened", 1),
    10001: ("tutorial_done", 1),
}


class __CLASS__CommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show what the client sees in the game right now."""
        logger.info(self.ctx.status)
        return True


class __CLASS__Context(CommonContext):
    command_processor = __CLASS__CommandProcessor
    game = GAME
    items_handling = 0b111          # receive items from other worlds, our own world, and starting inventory

    def __init__(self, server_address: Optional[str], password: Optional[str]) -> None:
        super().__init__(server_address, password)
        self.slot_data: dict = {}
        self.received: list = []        # every item id received, in server order
        self.goal_sent = False
        self.status = "Waiting for the game..."

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            self.slot_data = args.get("slot_data", {})
            self.goal_sent = False
            logger.info(f"Connected. Goal: {self.slot_data.get('goal')}")
        elif cmd == "ReceivedItems":
            # The server sends the whole list on connect (index 0), then only new items. If an index doesn't line
            # up, ask for a full resync instead of guessing.
            index = args.get("index", 0)
            if index == 0:
                self.received = []
            if index != len(self.received):
                asyncio.create_task(self.send_msgs([{"cmd": "Sync"}]))
                return
            for item in args.get("items", []):
                self.received.append(item.item)

    # Items like money are "one-shot": they must be paid once, not on every reconnect. Remember how many were
    # applied, per seed and per save, in a small file in Archipelago's user folder.
    def applied_path(self) -> str:
        return Utils.user_path(f"{GAME.lower().replace(' ', '_')}_client_state.json")

    def applied_count(self, key: str) -> int:
        try:
            with open(self.applied_path()) as f:
                return int(json.load(f).get(key, 0))
        except Exception:
            return 0

    def set_applied_count(self, key: str, value: int) -> None:
        try:
            with open(self.applied_path()) as f:
                data = json.load(f)
        except Exception:
            data = {}
        data[key] = value
        with open(self.applied_path(), "w") as f:
            json.dump(data, f)


def give_item(item_id: int) -> bool:
    """TODO actually give the item in the game (write memory, drop a file a mod reads, edit the save while the
    game is closed, ...). Return True once it has been applied."""
    logger.info(f"(template) would give item {item_id}")
    return True


def goal_reached(state: Dict[str, float], slot_data: dict) -> bool:
    check = slot_data.get("goal_check", {})
    flag = check.get("flag")
    return bool(flag) and state.get(flag, 0) >= 1


async def game_watcher(ctx: __CLASS__Context) -> None:
    last_save_time = 0.0
    while not ctx.exit_event.is_set():
        await asyncio.sleep(1)
        if not ctx.server or not ctx.slot:
            continue
        folder = find_save_folder()
        if not folder:
            ctx.status = "Save folder not found (set SAVE_DIR)."
            continue

        # 1. new checks: only re-read when the save changed
        saves = glob.glob(os.path.join(folder, SAVE_GLOB), recursive=True)
        newest = max((os.path.getmtime(s) for s in saves), default=0.0)
        if newest != last_save_time:
            last_save_time = newest
            state = read_game_state(folder) or {}
            new: Set[int] = {loc for loc, (name, need) in LOCATION_SIGNALS.items()
                             if state.get(name, 0) >= need and loc not in ctx.checked_locations}
            new &= set(ctx.missing_locations)
            if new:
                logger.info(f"Sending {len(new)} check(s)")
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": sorted(new)}])

            # 3. goal
            if not ctx.goal_sent and goal_reached(state, ctx.slot_data):
                ctx.goal_sent = True
                logger.info("Goal reached!")
                await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])   # 30 = CLIENT_GOAL
            ctx.status = f"Save read: {len(state)} values, {len(ctx.checked_locations)} checks sent"

        # 2. items: apply anything received that hasn't been applied in this seed yet
        key = f"{ctx.seed_name}:{ctx.slot}"
        done = ctx.applied_count(key)
        while done < len(ctx.received) and give_item(ctx.received[done]):
            done += 1
            ctx.set_applied_count(key, done)


def launch(*args: str) -> None:
    import traceback
    Utils.init_logging(f"{GAME}Client", exception_logger="Client")

    async def _main() -> None:
        parser = get_base_parser()
        parsed, _ = parser.parse_known_args(args)
        ctx = __CLASS__Context(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        watcher = asyncio.create_task(game_watcher(ctx), name="game watcher")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        await ctx.exit_event.wait()
        watcher.cancel()
        await ctx.shutdown()

    try:
        import colorama
        colorama.just_fix_windows_console()
        asyncio.get_event_loop().run_until_complete(_main())
        colorama.deinit()
    except Exception:
        logger.error(traceback.format_exc())
