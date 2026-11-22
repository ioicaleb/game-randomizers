"""Little Inferno Archipelago client (Linux; reads and writes the running game's memory through /proc).

Everything here comes from the game binary's own symbols (LittleInferno.bin.x86_64 is not stripped and not
position independent, so these addresses never move):

  ProfileNS::s   0xF1D760   +0 pointer to the profile buffer, +8 mounted slot index, +0xC "needs saving" flag
  profile slot   buffer + slot * 0x428C; R = slot + 4
                   R+0x008 coins (max 999)      R+0x00C stamps (max 99)        R+0x004 profile id
                   R+0x160 item record count;  R+0x164 + 16*i  [item id][bought][burned][?]
                   R+0x1768 catalog count;     R+0x176C + 8*i  [catalog id][locked]   (missing = locked)
                   R+0x3C00 combo count;       R+0x3C04 + 8*i  [combo id][collected]
                   slot+0x58 new-game-plus state (non-zero once the game has been finished)
  CatalogDBNS::s 0xB03020   pointer to the catalog blob: +0 catalog count, +4 offset of 84-byte catalog
                   records (+0 id, +0x3C first item, +0x40 item count), +0xC offset of the item id array
"""
import asyncio
import json
import os
import platform
import struct

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

PROFILE_NS = 0xF1D760
CATALOG_DB_NS = 0xB03020
SLOT_SIZE = 0x428C
NUM_CATALOGS = 7
LOCS_PER_CATALOG = 20
BURN_BASE, COMBO_BASE, NUM_COMBO_LOCS = 10000, 11000, 68
CATALOG_UNLOCK_BASE = 20000            # "Catalog N Unlock" = 20000 + N (N = 2..7)
ITEM_STAMPS_10, ITEM_COINS_50, ITEM_COINS_150, ITEM_STAMPS_5 = 20010, 20030, 20031, 20032
GOAL_CATALOGS, GOAL_COMBOS, GOAL_BURN_ALL, GOAL_END = 0, 1, 2, 3


def get_game_pid() -> int | None:
    best_pid, best_rss = None, 0
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().lower()
            if b"littleinferno.bin" in cmd:
                rss = int(open(f"/proc/{pid}/statm").read().split()[1])
                if rss > best_rss:
                    best_rss, best_pid = rss, int(pid)
        except Exception:
            pass
    return best_pid


class GameMemory:
    def __init__(self, pid: int):
        self.pid = pid
        self.fd = os.open(f"/proc/{pid}/mem", os.O_RDWR)

    def close(self) -> None:
        try:
            os.close(self.fd)
        except OSError:
            pass

    def read(self, addr: int, size: int) -> bytes:
        return os.pread(self.fd, size, addr)

    def u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read(addr, 4))[0]

    def i32(self, addr: int) -> int:
        return struct.unpack("<i", self.read(addr, 4))[0]

    def u64(self, addr: int) -> int:
        return struct.unpack("<Q", self.read(addr, 8))[0]

    def write_u32(self, addr: int, value: int) -> None:
        os.pwrite(self.fd, struct.pack("<I", value), addr)


class Profile:
    """The profile the game currently has mounted (None while on the title screen)."""

    def __init__(self, mem: GameMemory):
        self.mem = mem
        buf = mem.u64(PROFILE_NS)
        slot = mem.i32(PROFILE_NS + 8)
        if buf == 0 or not 0 <= slot < 6:
            raise LookupError("no profile mounted")
        self.slot = slot
        self.base = buf + slot * SLOT_SIZE
        self.r = self.base + 4
        self.profile_id = mem.u32(self.r + 4)
        if self.profile_id == 0:
            raise LookupError("empty profile")

    def mark_dirty(self) -> None:
        self.mem.write_u32(PROFILE_NS + 0xC, 1)     # the game saves the profile on its next tick

    def items(self) -> dict[int, tuple[int, int]]:
        n = self.mem.u32(self.r + 0x160)
        if not 0 <= n <= 1000:
            return {}
        raw = self.mem.read(self.r + 0x164, 16 * n)
        out = {}
        for i in range(n):
            item_id, bought, burned, _ = struct.unpack_from("<4I", raw, 16 * i)
            if item_id:
                out[item_id] = (bought, burned)
        return out

    def combos_collected(self) -> int:
        n = self.mem.u32(self.r + 0x3C00)
        if not 0 <= n <= 500:
            return 0
        raw = self.mem.read(self.r + 0x3C04, 8 * n)
        return sum(1 for i in range(n) if struct.unpack_from("<2I", raw, 8 * i)[1])

    def finished_game(self) -> bool:
        return self.mem.u32(self.base + 0x58) != 0

    def add_money(self, coins: int = 0, stamps: int = 0) -> None:
        if coins:
            self.mem.write_u32(self.r + 0x8, min(999, self.mem.u32(self.r + 0x8) + coins))
        if stamps:
            self.mem.write_u32(self.r + 0xC, min(99, self.mem.u32(self.r + 0xC) + stamps))
        self.mark_dirty()

    def set_catalog_locked(self, catalog_id: int, locked: bool) -> bool:
        """Returns True if anything changed."""
        n = self.mem.u32(self.r + 0x1768)
        if not 0 <= n <= 32:
            return False
        for i in range(n):
            entry = self.r + 0x176C + 8 * i
            if self.mem.u32(entry) == catalog_id:
                if bool(self.mem.u32(entry + 4)) != locked:
                    self.mem.write_u32(entry + 4, 1 if locked else 0)
                    self.mark_dirty()
                    return True
                return False
        if locked:
            return False                     # no entry = locked already
        entry = self.r + 0x176C + 8 * n      # add an unlocked entry the same way the game does
        self.mem.write_u32(entry, catalog_id)
        self.mem.write_u32(entry + 4, 0)
        self.mem.write_u32(self.r + 0x1768, n + 1)
        self.mark_dirty()
        return True


def read_catalogs(mem: GameMemory) -> list[tuple[int, list[int]]] | None:
    """[(catalog id, [item ids])] for the 7 store catalogs, in order."""
    blob = mem.u64(CATALOG_DB_NS)
    if blob == 0:
        return None
    rec_off, items_off = mem.i32(blob + 4), mem.i32(blob + 0xC)
    out = []
    for k in range(NUM_CATALOGS):
        rec = blob + rec_off + 0x54 * k
        cat_id, first, count = mem.u32(rec), mem.i32(rec + 0x3C), mem.i32(rec + 0x40)
        if not (0 <= first < 2000 and 0 < count < 200):
            return None
        raw = mem.read(blob + items_off + 4 * first, 4 * count)
        out.append((cat_id, list(struct.unpack(f"<{count}I", raw))))
    return out


class LittleInfernoCommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show what the client sees in the running game."""
        ctx: LittleInfernoContext = self.ctx
        logger.info(ctx.status_text())
        return True


class LittleInfernoContext(CommonContext):
    command_processor = LittleInfernoCommandProcessor
    game = "Little Inferno"
    items_handling = 0b111

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.goal_mode = 0
        self.goal_sent = False
        self.all_items: list[int] = []
        self.catalogs: list[tuple[int, list[int]]] | None = None
        self.last_status = "Waiting for Little Inferno..."

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            self.goal_mode = int(args.get("slot_data", {}).get("goal", 0))
            self.goal_sent = False
            logger.info("Connected. Start Little Inferno and load any fireplace save.")
        elif cmd == "ReceivedItems":
            index = args.get("index", 0)
            if index == 0:
                self.all_items = []
            if index != len(self.all_items):
                asyncio.create_task(self.send_msgs([{"cmd": "Sync"}]))
                return
            self.all_items += [it.item if hasattr(it, "item") else it["item"] for it in args.get("items", [])]

    # one-shot payouts are remembered per multiworld + save, so reconnecting never pays twice
    def _state_path(self) -> str:
        return Utils.user_path("little_inferno_client_state.json")

    def applied_count(self, key: str) -> int:
        try:
            with open(self._state_path()) as f:
                return int(json.load(f).get(key, 0))
        except Exception:
            return 0

    def set_applied_count(self, key: str, value: int) -> None:
        try:
            with open(self._state_path()) as f:
                data = json.load(f)
        except Exception:
            data = {}
        data[key] = value
        with open(self._state_path(), "w") as f:
            json.dump(data, f)

    def unlocked_catalogs(self) -> set[int]:
        """Catalog numbers (1-7) you may use; catalog 1 is always open."""
        return {1} | {i - CATALOG_UNLOCK_BASE for i in self.all_items
                      if CATALOG_UNLOCK_BASE + 2 <= i <= CATALOG_UNLOCK_BASE + 7}

    def status_text(self) -> str:
        return self.last_status


async def little_inferno_sync_task(ctx: LittleInfernoContext) -> None:
    if platform.system() != "Linux":
        logger.error("This client reads the game's memory through /proc and only works on Linux.")
        return
    mem: GameMemory | None = None
    while not ctx.exit_event.is_set():
        await asyncio.sleep(0.5)
        try:
            if mem is None:
                pid = get_game_pid()
                if not pid:
                    ctx.last_status = "Waiting for Little Inferno to start..."
                    continue
                mem = GameMemory(pid)
                ctx.catalogs = None
                logger.info(f"Found Little Inferno (pid {pid}).")
            if not os.path.exists(f"/proc/{mem.pid}"):
                logger.info("Little Inferno closed.")
                mem.close()
                mem = None
                continue
            if not ctx.server or not ctx.slot:
                continue
            if ctx.catalogs is None:
                ctx.catalogs = read_catalogs(mem)
                if ctx.catalogs is None:
                    ctx.last_status = "Game is still loading its catalogs..."
                    continue
                logger.info("Catalog sizes: " + ", ".join(f"#{k + 1}: {len(items)}" for k, (_, items) in enumerate(ctx.catalogs)))
            try:
                prof = Profile(mem)
            except LookupError:
                ctx.last_status = "Load a fireplace save in the game."
                continue

            # --- catalogs follow the multiworld: locked until its Catalog Unlock arrives ---
            open_cats = ctx.unlocked_catalogs()
            for k, (cat_id, _) in enumerate(ctx.catalogs):
                if k + 1 > 1:
                    prof.set_catalog_locked(cat_id, (k + 1) not in open_cats)

            # --- one-shot items ---
            key = f"{ctx.seed_name}:{ctx.slot}:{prof.profile_id:08x}"
            done = ctx.applied_count(key)
            if done < len(ctx.all_items):
                for item in ctx.all_items[done:]:
                    if item == ITEM_COINS_50:
                        prof.add_money(coins=50)
                    elif item == ITEM_COINS_150:
                        prof.add_money(coins=150)
                    elif item == ITEM_STAMPS_5:
                        prof.add_money(stamps=5)
                    elif item == ITEM_STAMPS_10:
                        prof.add_money(stamps=10)
                ctx.set_applied_count(key, len(ctx.all_items))

            # --- checks ---
            items = prof.items()
            new_locs = []
            burned_total = all_total = 0
            for k, (_, cat_items) in enumerate(ctx.catalogs):
                burned = sum(1 for i in cat_items if items.get(i, (0, 0))[1] > 0)
                burned_total += burned
                all_total += len(cat_items)
                # a catalog with fewer than 20 items finishes its remaining checks once all of them are burned
                reached = LOCS_PER_CATALOG if burned >= len(cat_items) else min(LOCS_PER_CATALOG, burned)
                new_locs += [BURN_BASE + k * LOCS_PER_CATALOG + i for i in range(reached)]
            combos = prof.combos_collected()
            new_locs += [COMBO_BASE + i for i in range(min(NUM_COMBO_LOCS, combos))]
            new_locs = [loc for loc in new_locs if loc in ctx.missing_locations]
            if new_locs:
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": new_locs}])

            # --- goal ---
            if not ctx.goal_sent:
                won = ((ctx.goal_mode == GOAL_CATALOGS and len(open_cats) >= NUM_CATALOGS)
                       or (ctx.goal_mode == GOAL_COMBOS and combos >= 99)
                       or (ctx.goal_mode == GOAL_BURN_ALL and burned_total >= all_total)
                       or (ctx.goal_mode == GOAL_END and prof.finished_game()))
                if won:
                    ctx.goal_sent = True
                    logger.info("Goal complete! Sending victory to Archipelago.")
                    await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])

            ctx.last_status = (f"Save slot {prof.slot + 1} | catalogs open: {sorted(open_cats)} | "
                               f"burned {burned_total}/{all_total} | combos {combos}/99 | "
                               f"finished game: {prof.finished_game()}")
        except PermissionError:
            logger.error("No permission to read the game's memory. Run the client as the same user as the game, "
                         "and check /proc/sys/kernel/yama/ptrace_scope (0 allows it).")
            await asyncio.sleep(10)
        except OSError:
            if mem:
                mem.close()
            mem = None


def launch(*args: str) -> None:
    import traceback
    Utils.init_logging("LittleInfernoClient", exception_logger="Client")

    async def _main() -> None:
        parser = get_base_parser()
        parsed, _ = parser.parse_known_args(args)
        ctx = LittleInfernoContext(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        sync_task = asyncio.create_task(little_inferno_sync_task(ctx), name="little_inferno_sync")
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
