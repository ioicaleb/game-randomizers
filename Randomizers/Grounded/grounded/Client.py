"""Grounded Archipelago client.

The game side is a UE4SS Lua mod (GroundedArchipelago). The two talk through text files in the mod's folder:
  ap_state.txt   written here: recipes to gate or grant, and one-shot items (the mod re-reads it every 2 seconds)
  ap_events.txt  appended by the mod: discoveries, tech chips and achievements
Set GROUNDED_DIR to the game folder (the one containing Maine/Binaries) if it isn't found automatically.
"""

import asyncio
import os
import platform
import re

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

from .Data import EVENT_LOCATION, GAME, GATED, ITEMS, LOCATIONS, MILK_MOLAR, SCIENCE

MOD_SUBDIR = os.path.join("Maine", "Binaries", "Win64", "ue4ss", "Mods", "GroundedArchipelago")
ID_TO_ITEM = {address: name for name, address in ITEMS.items()}


def steam_libraries() -> list[str]:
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
    libraries: list[str] = []
    for root in roots:
        libraries.append(root)
        try:
            with open(os.path.join(root, "libraryfolders.vdf"), encoding="utf-8") as file:
                libraries += [
                    os.path.join(path.replace("\\\\", "\\"), "steamapps")
                    for path in re.findall(r'"path"\s+"([^"]+)"', file.read())
                ]
        except OSError:
            pass
    return list(dict.fromkeys(libraries))


def find_mod_dir() -> str | None:
    games = [os.environ["GROUNDED_DIR"]] if os.environ.get("GROUNDED_DIR") else []
    games += [os.path.join(library, "common", "Grounded") for library in steam_libraries()]
    for game in games:
        mod = os.path.join(game, MOD_SUBDIR)
        if os.path.isdir(mod):
            return mod
    return None


class GroundedCommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show the mod folder and goal progress."""
        ctx: GroundedContext = self.ctx
        logger.info(ctx.status_text())
        return True


class GroundedContext(CommonContext):
    command_processor = GroundedCommandProcessor
    game = GAME
    items_handling = 0b111

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.slot_data: dict = {}
        self.all_items: list[int] = []
        self.mod_dir: str | None = None
        self.events_read = 0
        self.achievements: set[str] = set()
        self.goal_sent = False

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Grounded Client"
        return ui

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
            self.events_read = 0  # re-read the whole log, in case checks happened while offline
            self.achievements = set()
            logger.info("Connected. Start Grounded (with UE4SS) and load your world.")
        elif cmd == "ReceivedItems":
            index = args.get("index", 0)
            if index == 0:
                self.all_items = []
            if index != len(self.all_items):
                asyncio.create_task(self.send_msgs([{"cmd": "Sync"}]))
                return
            self.all_items += [it.item if hasattr(it, "item") else it["item"] for it in args.get("items", [])]

    def key(self) -> str:
        return f"{self.server_seed_name or self.seed_name}-{self.slot}"

    def state_lines(self) -> list[str]:
        names = [ID_TO_ITEM.get(item, "") for item in self.all_items]
        lines = [f"slot {self.key()}"]
        for name, data in GATED.items():
            lines += [f"gate {data.kind} {recipe}" for recipe in data.recipes]
            count = names.count(name)
            if not count:
                continue
            if data.tiered:
                top = min(count, len(data.recipes))
                lines += [f"keep {recipe}" for recipe in data.recipes[: top - 1]]
                lines.append(f"own {data.kind} {data.recipes[top - 1]}")
            else:
                lines += [f"own {data.kind} {recipe}" for recipe in data.recipes]
        for index, name in enumerate(names):
            if name in SCIENCE:
                lines.append(f"grant {index} science {SCIENCE[name]}")
            elif name == MILK_MOLAR:
                lines.append(f"grant {index} molar 1")
        return lines

    def write_state(self) -> None:
        path = os.path.join(self.mod_dir, "ap_state.txt")
        with open(f"{path}.tmp", "w", encoding="utf-8", newline="\n") as file:
            file.write("\n".join(self.state_lines()) + "\nend\n")
        os.replace(f"{path}.tmp", path)

    def read_events(self) -> list[str]:
        try:
            with open(os.path.join(self.mod_dir, "ap_events.txt"), encoding="utf-8", errors="replace") as file:
                lines = file.read().splitlines()
        except OSError:
            return []
        if len(lines) < self.events_read:
            self.events_read = 0
        new = lines[self.events_read :]
        self.events_read = len(lines)
        key = f"{self.key()} "
        return [line[len(key) :].strip() for line in new if line.startswith(key)]

    def goal_met(self) -> bool:
        needed = self.slot_data.get("goal_achievements") or []
        return bool(needed) and all(achievement in self.achievements for achievement in needed)

    def status_text(self) -> str:
        where = self.mod_dir or "not found (set GROUNDED_DIR to the game folder)"
        needed = self.slot_data.get("goal_achievements") or []
        done = sum(achievement in self.achievements for achievement in needed)
        return f"Mod folder: {where} | goal: {self.slot_data.get('goal', '?')} ({done}/{len(needed)})"


async def grounded_sync_task(ctx: GroundedContext) -> None:
    warned = False
    while not ctx.exit_event.is_set():
        await asyncio.sleep(1.0)
        if ctx.mod_dir is None:
            ctx.mod_dir = find_mod_dir()
            if ctx.mod_dir is None:
                if not warned:
                    logger.warning("Can't find the GroundedArchipelago mod. Install it or set GROUNDED_DIR.")
                    warned = True
                continue
            logger.info(f"Using mod folder {ctx.mod_dir}")
        if not ctx.server or not ctx.slot:
            continue
        try:
            ctx.write_state()
            checks: list[int] = []
            for event in ctx.read_events():
                if event.startswith("ach "):
                    ctx.achievements.add(event[4:])
                name = EVENT_LOCATION.get(event)
                if name and LOCATIONS[name] in ctx.missing_locations:
                    checks.append(LOCATIONS[name])
            if checks:
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": sorted(set(checks))}])
            if not ctx.goal_sent and ctx.goal_met():
                ctx.goal_sent = True
                logger.info("Goal complete!")
                await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])
        except OSError as error:
            logger.warning(f"Couldn't use the mod folder ({error}); will retry.")
            await asyncio.sleep(5)


def launch(*args: str) -> None:
    import traceback

    Utils.init_logging("GroundedClient", exception_logger="Client")

    async def _main() -> None:
        parser = get_base_parser()
        parsed, _ = parser.parse_known_args(args)
        ctx = GroundedContext(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        sync_task = asyncio.create_task(grounded_sync_task(ctx), name="grounded_sync")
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
