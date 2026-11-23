"""Papers, Please Archipelago client.

The game side is a BepInEx 6 plugin (PapersPleaseArchipelago.dll). The two talk through text files in
<game>/BepInEx/config/PapersPleaseAP/:
  state.txt   written here: received items and options (the plugin re-reads it every 2 seconds)
  events.txt  appended by the plugin: "day 5", "token antegria", "ending escape", "buy_upgrade RULEBOOK_TABS"
Set PAPERS_PLEASE_DIR to the game folder if it isn't found automatically.
"""

import asyncio
import os
import platform
import re

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

from .Data import (
    CREDITS_AMOUNT,
    CREDITS_ITEM,
    GAME,
    ITEMS,
    LOCATIONS,
    TOKENS,
    TOOLS,
    UPGRADES,
    VOUCHERS,
    event_location,
)

BRIDGE_SUBDIR = os.path.join("BepInEx", "config", "PapersPleaseAP")
ID_TO_ITEM = {v: k for k, v in ITEMS.items()}


def steam_libraries() -> list[str]:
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


def find_bridge_dir() -> str | None:
    games = [os.environ["PAPERS_PLEASE_DIR"]] if os.environ.get("PAPERS_PLEASE_DIR") else []
    games += [os.path.join(lib, "common", "PapersPlease") for lib in steam_libraries()]
    for game in games:
        if os.path.isdir(os.path.join(game, "BepInEx")):
            bridge = os.path.join(game, BRIDGE_SUBDIR)
            os.makedirs(bridge, exist_ok=True)
            return bridge
    return None


class PapersPleaseCommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show the bridge folder and progress toward the goal."""
        ctx: PapersPleaseContext = self.ctx
        logger.info(ctx.status_text())
        return True


class PapersPleaseContext(CommonContext):
    command_processor = PapersPleaseCommandProcessor
    game = GAME
    items_handling = 0b111

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Papers, Please Client"
        return ui

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.slot_data: dict = {}
        self.all_items: list[int] = []
        self.bridge: str | None = None
        self.events_read = 0
        self.tokens: set[str] = set()
        self.endings: set[str] = set()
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
            self.events_read = 0
            logger.info("Connected. Start Papers, Please (with BepInEx) and continue or start a story.")
        elif cmd == "ReceivedItems":
            index = args.get("index", 0)
            if index == 0:
                self.all_items = []
            if index != len(self.all_items):
                asyncio.create_task(self.send_msgs([{"cmd": "Sync"}]))
                return
            self.all_items += [it.item if hasattr(it, "item") else it["item"] for it in args.get("items", [])]

    def state_lines(self) -> list[str]:
        lines = [f"slot {self.server_seed_name or self.seed_name}-{self.slot}"]
        lines += [f"toolset {feature}" for feature in TOOLS.values()]
        for index, item in enumerate(self.all_items):
            name = ID_TO_ITEM.get(item, "")
            if name in TOOLS:
                lines.append(f"tool {TOOLS[name]}")
            elif name in UPGRADES:
                lines.append(f"upgrade {UPGRADES[name]}")
            elif name in VOUCHERS:
                lines.append(f"voucher {VOUCHERS[name]}")
            elif name == CREDITS_ITEM:
                lines.append(f"grant {index} credits {CREDITS_AMOUNT}")
        return lines

    def write_state(self) -> None:
        path = os.path.join(self.bridge, "state.txt")
        with open(path + ".tmp", "w", encoding="utf-8", newline="\n") as f:
            f.write("\n".join(self.state_lines()) + "\nend\n")
        os.replace(path + ".tmp", path)

    def read_events(self) -> list[str]:
        try:
            with open(os.path.join(self.bridge, "events.txt"), encoding="utf-8", errors="replace") as f:
                lines = f.read().splitlines()
        except OSError:
            return []
        if len(lines) < self.events_read:
            self.events_read = 0
        new = lines[self.events_read :]
        self.events_read = len(lines)
        key = f"{self.server_seed_name or self.seed_name}-{self.slot} "
        return [line[len(key) :].strip() for line in new if line.startswith(key)]

    def goal_met(self) -> bool:
        if self.slot_data.get("goal") == "all_tokens":
            return len(self.tokens) >= len(TOKENS)
        return self.slot_data.get("goal_ending", "ignore-ezic") in self.endings

    def status_text(self) -> str:
        goal = self.slot_data.get("goal", "?").replace("_", " ")
        return (
            f"Bridge: {self.bridge or 'not found (set PAPERS_PLEASE_DIR)'} | goal: {goal} | "
            f"tokens {len(self.tokens)}/{len(TOKENS)} | endings seen: {', '.join(sorted(self.endings)) or 'none'}"
        )


async def papers_please_sync_task(ctx: PapersPleaseContext) -> None:
    warned = False
    while not ctx.exit_event.is_set():
        await asyncio.sleep(1.0)
        if ctx.bridge is None:
            ctx.bridge = find_bridge_dir()
            if ctx.bridge is None:
                if not warned:
                    logger.warning("Can't find Papers, Please with BepInEx installed. Set PAPERS_PLEASE_DIR.")
                    warned = True
                continue
            logger.info(f"Using {ctx.bridge}")
        if not ctx.server or not ctx.slot:
            continue
        try:
            ctx.write_state()
            checks = []
            for event in ctx.read_events():
                kind, _, value = event.partition(" ")
                if kind == "ending":
                    ctx.endings.add(value)
                    logger.info(f"Ending reached: {value}")
                elif kind == "token":
                    ctx.tokens.add(value)
                name = event_location(event)
                if name and LOCATIONS[name] in ctx.missing_locations:
                    checks.append(LOCATIONS[name])
            if checks:
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": sorted(set(checks))}])
            if not ctx.goal_sent and ctx.goal_met():
                ctx.goal_sent = True
                logger.info("Goal complete. Glory to Arstotzka.")
                await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])
        except OSError as e:
            logger.warning(f"Couldn't use the bridge folder ({e}); will retry.")
            await asyncio.sleep(5)


def launch(*args: str) -> None:
    import traceback

    Utils.init_logging("PapersPleaseClient", exception_logger="Client")

    async def _main() -> None:
        parser = get_base_parser()
        parsed, _ = parser.parse_known_args(args)
        ctx = PapersPleaseContext(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        sync_task = asyncio.create_task(papers_please_sync_task(ctx), name="papers_please_sync")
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
