"""Retro Rewind Archipelago client.

The game side is a UE4SS Lua mod (RetroRewindArchipelago). The two talk through plain text files in the mod's folder:
  ap_state.txt   written here: everything you've received, plus options (the mod re-reads it every couple of seconds)
  ap_events.txt  appended by the mod: things that happened in the game ("level 5", "buy Arcade_A_C", ...)
The words used in both files are listed in Data.py.

Works on Linux (Proton) and Windows: the mod runs inside the game either way; this client only needs the game folder.
Set RETRO_REWIND_DIR to the game folder (the one containing RetroRewind/Binaries) if it isn't found automatically.
"""

import asyncio
import os
import platform
import re

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

from .Data import (
    CASH,
    COUNTERTOPS,
    EVENT_TO_LOCATION,
    FREE_CLASSES,
    GAME,
    GAME_GENRES,
    ITEMS,
    LOCATIONS,
    MOVIE_GENRES,
    PRODUCT_GROUPS,
    START_GENRE,
    UPGRADES,
    XP_AMOUNT,
    XP_ITEM,
)

MOD_SUBDIR = os.path.join("RetroRewind", "Binaries", "Win64", "ue4ss", "Mods", "RetroRewindArchipelago")
ID_TO_ITEM = {v: k for k, v in ITEMS.items()}


def steam_libraries() -> list[str]:
    """Every Steam library's steamapps folder."""
    libs: list[str] = []
    roots: list[str] = []
    if platform.system() == "Windows":
        try:
            import winreg

            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
                roots.append(os.path.join(winreg.QueryValueEx(key, "SteamPath")[0], "steamapps"))
        except OSError:
            pass
        roots.append(r"C:\Program Files (x86)\Steam\steamapps")
    else:
        home = os.path.expanduser("~")
        roots += [os.path.join(home, ".steam/steam/steamapps"), os.path.join(home, ".local/share/Steam/steamapps")]
    for root in roots:
        libs.append(root)
        try:
            with open(os.path.join(root, "libraryfolders.vdf"), encoding="utf-8") as f:
                libs += [
                    os.path.join(m.replace("\\\\", "\\"), "steamapps")
                    for m in re.findall(r'"path"\s+"([^"]+)"', f.read())
                ]
        except OSError:
            pass
    return list(dict.fromkeys(libs))


def find_mod_dir() -> str | None:
    candidates = []
    if os.environ.get("RETRO_REWIND_DIR"):
        candidates.append(os.environ["RETRO_REWIND_DIR"])
    candidates += [os.path.join(lib, "common", "RetroRewind") for lib in steam_libraries()]
    for game in candidates:
        mod = os.path.join(game, MOD_SUBDIR)
        if os.path.isdir(mod):
            return mod
    return None


class RetroRewindCommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show the game folder and what the mod has reported."""
        ctx: RetroRewindContext = self.ctx
        logger.info(ctx.status_text())
        return True


class RetroRewindContext(CommonContext):
    command_processor = RetroRewindCommandProcessor
    game = GAME
    items_handling = 0b111

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Retro Rewind Client"
        return ui

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.slot_data: dict = {}
        self.all_items: list[int] = []
        self.mod_dir: str | None = None
        self.events_read = 0
        self.level = 0
        self.goal_sent = False

    def event_invalid_slot(self) -> None:
        Utils.persistent_store("client", f"{self.game} slot", "")  # don't retry a name this room doesn't have
        self.auth = None
        super().event_invalid_slot()

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        if not self.auth and not self.username:
            self.auth = Utils.persistent_load().get("client", {}).get(f"{self.game} slot")  # the last one that worked
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            Utils.persistent_store("client", f"{self.game} slot", self.auth)
            self.slot_data = args.get("slot_data", {}) or {}
            self.goal_sent = False
            self.events_read = 0  # re-read the whole event log, in case checks happened while offline
            logger.info("Connected. Start Retro Rewind (with UE4SS) and load your save.")
        elif cmd == "ReceivedItems":
            index = args.get("index", 0)
            if index == 0:
                self.all_items = []
            if index != len(self.all_items):
                asyncio.create_task(self.send_msgs([{"cmd": "Sync"}]))
                return
            self.all_items += [it.item if hasattr(it, "item") else it["item"] for it in args.get("items", [])]

    # ---- state for the mod ----
    def state_lines(self) -> list[str]:
        names = [ID_TO_ITEM.get(i, "") for i in self.all_items]
        lines = [
            f"option slot {self.server_seed_name or self.seed_name}-{self.slot}",
            f"option the_grudge {self.slot_data.get('the_grudge', 1)}",
            f"option eternal_sunshine {self.slot_data.get('eternal_sunshine', 1)}",
            f"genre {START_GENRE}",
        ]
        lines += [f"product {cls}" for cls in FREE_CLASSES]
        tiers: dict[str, int] = {}
        for index, name in enumerate(names):
            if name in MOVIE_GENRES:
                lines.append(f"genre {MOVIE_GENRES[name]}")
            elif name in GAME_GENRES:
                lines.append(f"game_genre {GAME_GENRES[name]}")
            elif name in PRODUCT_GROUPS:
                lines += [f"product {cls}" for cls in PRODUCT_GROUPS[name].classes]
            elif name in COUNTERTOPS:
                lines.append(f"countertop {COUNTERTOPS[name][0]}")
            elif name in UPGRADES:
                key = UPGRADES[name][0]
                tiers[key] = tiers.get(key, 0) + 1
            elif name in CASH:
                lines.append(f"grant {index} cash {CASH[name]}")
            elif name == XP_ITEM:
                lines.append(f"grant {index} xp {XP_AMOUNT}")
        lines += [f"upgrade {key} {tier}" for key, tier in sorted(tiers.items())]
        return lines

    def write_state(self) -> None:
        path = os.path.join(self.mod_dir, "ap_state.txt")
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.state_lines()) + "\nend\n")
        os.replace(tmp, path)  # the mod never sees a half-written file

    def read_events(self) -> list[str]:
        path = os.path.join(self.mod_dir, "ap_events.txt")
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            return []
        if len(lines) < self.events_read:  # the log was cleared
            self.events_read = 0
        new = lines[self.events_read :]
        self.events_read = len(lines)
        key = f"{self.server_seed_name or self.seed_name}-{self.slot} "
        return [line[len(key) :].strip() for line in new if line.startswith(key)]

    def status_text(self) -> str:
        where = self.mod_dir or "not found (set RETRO_REWIND_DIR to the game folder)"
        return (
            f"Mod folder: {where} | highest store level reported: {self.level} | items received: {len(self.all_items)}"
        )


async def retro_rewind_sync_task(ctx: RetroRewindContext) -> None:
    warned = False
    while not ctx.exit_event.is_set():
        await asyncio.sleep(1.0)
        if ctx.mod_dir is None:
            ctx.mod_dir = find_mod_dir()
            if ctx.mod_dir is None:
                if not warned:
                    logger.warning(
                        "Can't find the RetroRewindArchipelago mod folder. Install the mod, or set "
                        "RETRO_REWIND_DIR to the game folder."
                    )
                    warned = True
                continue
            logger.info(f"Using mod folder {ctx.mod_dir}")
        if not ctx.server or not ctx.slot:
            continue
        try:
            ctx.write_state()
            checks = []
            for event in ctx.read_events():
                if event.startswith("level "):
                    ctx.level = max(ctx.level, int(event.split()[1]))
                name = EVENT_TO_LOCATION.get(event)
                if name and LOCATIONS[name] in ctx.missing_locations:
                    checks.append(LOCATIONS[name])
            if checks:
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": sorted(set(checks))}])
            target = int(ctx.slot_data.get("target_store_level", 15))
            if not ctx.goal_sent and ctx.level >= target:
                ctx.goal_sent = True
                logger.info(f"Store level {ctx.level} reached. Goal complete!")
                await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])
        except OSError as e:
            logger.warning(f"Couldn't use the mod folder ({e}); will retry.")
            await asyncio.sleep(5)


def launch(*args: str) -> None:
    import traceback

    Utils.init_logging("RetroRewindClient", exception_logger="Client")

    async def _main() -> None:
        parser = get_base_parser()
        parsed, _ = parser.parse_known_args(args)
        ctx = RetroRewindContext(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        sync_task = asyncio.create_task(retro_rewind_sync_task(ctx), name="retro_rewind_sync")
        if gui_enabled:
            ctx.run_gui()
        ctx.run_cli()
        await ctx.exit_event.wait()
        sync_task.cancel()
        await ctx.shutdown()

    try:
        import colorama

        colorama.just_fix_windows_console()
        asyncio.get_event_loop().run_until_complete(_main())
        colorama.deinit()
    except Exception:
        logger.error(traceback.format_exc())
