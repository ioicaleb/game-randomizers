"""Little Inferno Archipelago client: reads and writes the running game's memory.

Works with the native Linux build, the Windows build under Proton (both through /proc), and the Windows build
on Windows (ReadProcessMemory / WriteProcessMemory). The two builds keep the same data at different addresses
(see BUILDS below); the profile and catalog layouts themselves are identical.

Linux build (LittleInferno.bin.x86_64, not stripped and not position independent, so addresses never move):
  ProfileNS::s   0xF1D760   +0 pointer to the profile buffer, +8 mounted slot index, +0xC "needs saving" flag
Windows build (Little Inferno.exe, 32-bit; addresses relative to where the exe is loaded), found in its profile
load code (the function that reads "profiles.bin") and catalog lookups:
  profile        base+0x761FD4 pointer, +0x761FD8 mounted slot, +0x761FDC "needs saving" flag
  catalog DB     base+0x35F280 pointer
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

SLOT_SIZE = 0x428C

# Where each build keeps its globals. "relative" ones are added to the address the exe was loaded at.
BUILDS = {
    "linux": {
        "ptr_size": 8,
        "relative": False,
        "profile": 0xF1D760,
        "slot": 0xF1D768,
        "dirty": 0xF1D76C,
        "catalog_db": 0xB03020,
    },
    "windows": {
        "ptr_size": 4,
        "relative": True,
        "profile": 0x761FD4,
        "slot": 0x761FD8,
        "dirty": 0x761FDC,
        "catalog_db": 0x35F280,
    },
}
WINDOWS_EXE = "little inferno.exe"
NUM_CATALOGS = 7
LOCS_PER_CATALOG = 20
BURN_BASE, COMBO_BASE, NUM_COMBO_LOCS = 10000, 11000, 68
CATALOG_UNLOCK_BASE = 20000  # "Catalog N Unlock" = 20000 + N (N = 2..7)
ITEM_STAMPS_10, ITEM_COINS_50, ITEM_COINS_150, ITEM_STAMPS_5 = 20010, 20030, 20031, 20032
GOAL_CATALOGS, GOAL_COMBOS, GOAL_BURN_ALL, GOAL_END = 0, 1, 2, 3


class GameMemory:
    """The running game: which build it is, where its globals are, and raw memory access."""

    pid: int
    build: dict
    base: int = 0

    def read(self, addr: int, size: int) -> bytes:
        raise NotImplementedError

    def write(self, addr: int, data: bytes) -> None:
        raise NotImplementedError

    def alive(self) -> bool:
        raise NotImplementedError

    def close(self) -> None:
        pass

    def g(self, name: str) -> int:
        """Address of one of the build's globals."""
        return self.build[name] + (self.base if self.build["relative"] else 0)

    def ptr(self, addr: int) -> int:
        return struct.unpack("<Q" if self.build["ptr_size"] == 8 else "<I", self.read(addr, self.build["ptr_size"]))[0]

    def u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read(addr, 4))[0]

    def i32(self, addr: int) -> int:
        return struct.unpack("<i", self.read(addr, 4))[0]

    def write_u32(self, addr: int, value: int) -> None:
        self.write(addr, struct.pack("<I", value))


class ProcMemory(GameMemory):
    """Linux: the native build, or the Windows build running under Proton/Wine."""

    def __init__(self, pid: int, build: str):
        self.pid, self.build = pid, BUILDS[build]
        if self.build["relative"]:
            self.base = self._exe_base()
        self.fd = os.open(f"/proc/{pid}/mem", os.O_RDWR)

    def _exe_base(self) -> int:
        with open(f"/proc/{self.pid}/maps") as f:
            for line in f:
                if line.lower().rstrip().endswith(WINDOWS_EXE):
                    return int(line.split("-")[0], 16)
        return 0x400000  # the exe's preferred address, which Wine normally uses

    def read(self, addr: int, size: int) -> bytes:
        return os.pread(self.fd, size, addr)

    def write(self, addr: int, data: bytes) -> None:
        os.pwrite(self.fd, data, addr)

    def alive(self) -> bool:
        return os.path.exists(f"/proc/{self.pid}")

    def close(self) -> None:
        try:
            os.close(self.fd)
        except OSError:
            pass


class WinMemory(GameMemory):
    """Windows: the Windows build, through the Win32 API (no extra packages needed)."""

    def __init__(self, pid: int):
        import ctypes
        from ctypes import wintypes

        self.ctypes, self.pid, self.build = ctypes, pid, BUILDS["windows"]
        k32 = self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.ReadProcessMemory.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        k32.WriteProcessMemory.argtypes = [
            wintypes.HANDLE,
            ctypes.c_void_p,
            ctypes.c_void_p,
            ctypes.c_size_t,
            ctypes.POINTER(ctypes.c_size_t),
        ]
        access = (
            0x0010 | 0x0020 | 0x0008 | 0x0400 | 0x00100000
        )  # VM_READ, VM_WRITE, VM_OPERATION, QUERY_INFORMATION, SYNCHRONIZE
        self.h = k32.OpenProcess(access, False, pid)
        if not self.h:
            raise PermissionError(f"OpenProcess failed (error {ctypes.get_last_error()})")
        self.base = _win_module_base(pid, WINDOWS_EXE) or 0x400000

    def read(self, addr: int, size: int) -> bytes:
        buf = self.ctypes.create_string_buffer(size)
        got = self.ctypes.c_size_t(0)
        if not self.k32.ReadProcessMemory(self.h, addr, buf, size, self.ctypes.byref(got)):
            raise OSError("ReadProcessMemory failed")
        return buf.raw[: got.value]

    def write(self, addr: int, data: bytes) -> None:
        if not self.k32.WriteProcessMemory(self.h, addr, data, len(data), None):
            raise OSError("WriteProcessMemory failed")

    def alive(self) -> bool:
        return self.k32.WaitForSingleObject(self.h, 0) != 0  # 0 = the process has exited

    def close(self) -> None:
        self.k32.CloseHandle(self.h)


def _win_snapshot(flags: int, pid: int, entry_type, first: str, nxt: str):
    """Yield every entry of a Toolhelp32 snapshot (processes or modules)."""
    import ctypes

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k32.CreateToolhelp32Snapshot(flags, pid)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return
    try:
        e = entry_type()
        e.dwSize = ctypes.sizeof(entry_type)
        ok = getattr(k32, first)(ctypes.c_void_p(snap), ctypes.byref(e))
        while ok:
            yield e
            ok = getattr(k32, nxt)(ctypes.c_void_p(snap), ctypes.byref(e))
    finally:
        k32.CloseHandle(ctypes.c_void_p(snap))


def _win_types():
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("cntUsage", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("th32DefaultHeapID", ctypes.c_void_p),
            ("th32ModuleID", wintypes.DWORD),
            ("cntThreads", wintypes.DWORD),
            ("th32ParentProcessID", wintypes.DWORD),
            ("pcPriClassBase", ctypes.c_long),
            ("dwFlags", wintypes.DWORD),
            ("szExeFile", ctypes.c_wchar * 260),
        ]

    class MODULEENTRY32W(ctypes.Structure):
        _fields_ = [
            ("dwSize", wintypes.DWORD),
            ("th32ModuleID", wintypes.DWORD),
            ("th32ProcessID", wintypes.DWORD),
            ("GlblcntUsage", wintypes.DWORD),
            ("ProccntUsage", wintypes.DWORD),
            ("modBaseAddr", ctypes.c_void_p),
            ("modBaseSize", wintypes.DWORD),
            ("hModule", wintypes.HMODULE),
            ("szModule", ctypes.c_wchar * 256),
            ("szExePath", ctypes.c_wchar * 260),
        ]

    return PROCESSENTRY32W, MODULEENTRY32W


def _win_module_base(pid: int, name: str) -> int:
    _, MODULEENTRY32W = _win_types()
    for m in _win_snapshot(
        0x8 | 0x10, pid, MODULEENTRY32W, "Module32FirstW", "Module32NextW"
    ):  # 32- and 64-bit modules
        if m.szModule.lower() == name:
            return m.modBaseAddr or 0
    return 0


def open_game() -> GameMemory | None:
    """Find the running game (any build) and open its memory, or None if it isn't running."""
    if platform.system() == "Windows":
        PROCESSENTRY32W, _ = _win_types()
        for p in _win_snapshot(0x2, 0, PROCESSENTRY32W, "Process32FirstW", "Process32NextW"):
            if p.szExeFile.lower() == WINDOWS_EXE:
                return WinMemory(p.th32ProcessID)
        return None
    best, best_rss = None, 0
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().lower()
            build = "linux" if b"littleinferno.bin" in cmd else "windows" if WINDOWS_EXE.encode() in cmd else None
            if build is None or (build == "windows" and (b"steam.exe" in cmd or b"proton" in cmd)):
                continue
            rss = int(open(f"/proc/{pid}/statm").read().split()[1])
            if rss > best_rss:
                best_rss, best = rss, (int(pid), build)
        except Exception:
            pass
    return ProcMemory(*best) if best else None


class Profile:
    """The profile the game currently has mounted (None while on the title screen)."""

    def __init__(self, mem: GameMemory):
        self.mem = mem
        buf = mem.ptr(mem.g("profile"))
        slot = mem.i32(mem.g("slot"))
        if buf == 0 or not 0 <= slot < 6:
            raise LookupError("no profile mounted")
        self.slot = slot
        self.base = buf + slot * SLOT_SIZE
        self.r = self.base + 4
        self.profile_id = mem.u32(self.r + 4)
        if self.profile_id == 0:
            raise LookupError("empty profile")

    def mark_dirty(self) -> None:
        self.mem.write_u32(self.mem.g("dirty"), 1)  # the game saves the profile on its next tick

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

    def coins(self) -> int:
        return self.mem.u32(self.r + 0x8)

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
            return False  # no entry = locked already
        entry = self.r + 0x176C + 8 * n  # add an unlocked entry the same way the game does
        self.mem.write_u32(entry, catalog_id)
        self.mem.write_u32(entry + 4, 0)
        self.mem.write_u32(self.r + 0x1768, n + 1)
        self.mark_dirty()
        return True


def read_catalogs(mem: GameMemory) -> list[tuple[int, list[int]]] | None:
    """[(catalog id, [item ids])] for the 7 store catalogs, in order."""
    blob = mem.ptr(mem.g("catalog_db"))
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

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Little Inferno Client"
        return ui

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.goal_mode = 0
        self.goal_sent = False
        self.all_items: list[int] = []
        self.catalogs: list[tuple[int, list[int]]] | None = None
        self.last_status = "Waiting for Little Inferno..."
        self.last_coins: int | None = None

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
        return {1} | {
            i - CATALOG_UNLOCK_BASE for i in self.all_items if CATALOG_UNLOCK_BASE + 2 <= i <= CATALOG_UNLOCK_BASE + 7
        }

    def status_text(self) -> str:
        return self.last_status


async def little_inferno_sync_task(ctx: LittleInfernoContext) -> None:
    mem: GameMemory | None = None
    while not ctx.exit_event.is_set():
        await asyncio.sleep(0.5)
        try:
            if mem is None:
                mem = open_game()
                if mem is None:
                    ctx.last_status = "Waiting for Little Inferno to start..."
                    continue
                ctx.catalogs = None
                build = "Windows" if mem.build["relative"] else "Linux"
                logger.info(f"Found Little Inferno ({build} build, pid {mem.pid}).")
            if not mem.alive():
                logger.info("Little Inferno closed.")
                ctx.last_coins = None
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
                logger.info(
                    "Catalog sizes: "
                    + ", ".join(f"#{k + 1}: {len(items)}" for k, (_, items) in enumerate(ctx.catalogs))
                )
            try:
                prof = Profile(mem)
            except LookupError:
                ctx.last_status = "Load a fireplace save in the game."
                ctx.last_coins = None
                continue

            # --- catalogs follow the multiworld: locked until its Catalog Unlock arrives ---
            # Buying a catalog in the game unlocks it, but only its Catalog Unlock item may open it: re-lock it and
            # refund the coins it cost (the drop in coins since the last check, half a second ago).
            open_cats = ctx.unlocked_catalogs()
            coins_now = prof.coins()
            for k, (cat_id, _) in enumerate(ctx.catalogs):
                if (
                    k + 1 > 1
                    and prof.set_catalog_locked(cat_id, (k + 1) not in open_cats)
                    and (k + 1) not in open_cats
                    and ctx.last_coins is not None
                ):
                    refund = max(0, ctx.last_coins - coins_now)
                    if refund:
                        prof.add_money(coins=refund)
                        coins_now += refund
                    logger.info(
                        f"Catalog {k + 1} is sealed until its Catalog Unlock arrives from the multiworld. "
                        f"Refunded {refund} coins."
                    )
            ctx.last_coins = coins_now

            # --- one-shot items ---
            key = f"{ctx.server_seed_name or ctx.seed_name}:{ctx.slot}:{prof.profile_id:08x}"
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
                won = (
                    (ctx.goal_mode == GOAL_CATALOGS and len(open_cats) >= NUM_CATALOGS)
                    or (ctx.goal_mode == GOAL_COMBOS and combos >= 99)
                    or (ctx.goal_mode == GOAL_BURN_ALL and burned_total >= all_total)
                    or (ctx.goal_mode == GOAL_END and prof.finished_game())
                )
                if won:
                    ctx.goal_sent = True
                    logger.info("Goal complete! Sending victory to Archipelago.")
                    await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])

            ctx.last_status = (
                f"Save slot {prof.slot + 1} | catalogs open: {sorted(open_cats)} | "
                f"burned {burned_total}/{all_total} | combos {combos}/99 | "
                f"finished game: {prof.finished_game()}"
            )
        except PermissionError:
            logger.error(
                "No permission to read the game's memory. Run the client as the same user as the game, "
                "and check /proc/sys/kernel/yama/ptrace_scope (0 allows it)."
            )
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
