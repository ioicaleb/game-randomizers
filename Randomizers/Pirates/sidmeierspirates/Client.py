"""Sid Meier's Pirates! Archipelago client: reads and writes the running game's memory.

Works with the Windows game on Windows (ReadProcessMemory / WriteProcessMemory) and under Proton on Linux (through
/proc, which needs permission to read another process's memory; see the setup guide). The game's career data sits
at fixed addresses (../DESIGN.md, "Career memory map"):

    0x869A88  u16 x 4    rank per nation (Spain, England, France, Holland): 0 or 1 = none, 2 = Captain ... 9 = Duke
    0x869AB0  u32        crew
    0x869AB4  u32        gold
    0x869B1C  u16        relatives found          0x869B1E  u16  lost cities found
    0x869B20  u8 x 17    special items: 0 none, 1 basic, 2 improved
    0x869B34  u32        specialists bit field
    0x814324  u16        flagship upgrades bit field (low 8 bits)
    0x862014  9 x 28     famous pirates: +0 u32 is 0 once defeated, +4 bit 0 = treasure found
    0x85BF74  44 x 0x94  cities: +4 u16 is the romance level (hearts) with that governor's daughter
"""
import asyncio
import json
import os
import platform
import struct

import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

from .Items import (GAME, GOLD_AMOUNT, GOLD_ID, SPECIAL_BASE, SPECIAL_ITEMS, SPECIALIST_BASE, SPECIALISTS,
                    UPGRADE_BASE, UPGRADES)
from .Locations import (CITY_BASE, FAMOUS_PIRATES, LOST_CITIES, NATIONS, PIRATE_BASE, PROMOTION_BASE, RANKS,
                        RELATIVE_BASE, RELATIVES, ROMANCE_BASE, ROMANCE_HEARTS, TREASURE_BASE)

EXE = "pirates!.exe"
RANK_ADDR = 0x869A88
CREW_ADDR = 0x869AB0
GOLD_ADDR = 0x869AB4
RELATIVES_ADDR = 0x869B1C
CITIES_ADDR = 0x869B1E
SPECIAL_ADDR = 0x869B20
SPECIALIST_ADDR = 0x869B34
UPGRADE_ADDR = 0x814324
PIRATE_ADDR = 0x862014
PIRATE_SIZE = 28
CITY_TABLE = 0x85BF74
CITY_SIZE = 0x94
CITIES = 44
DUKE = max(RANKS)
GOAL_FAMILY, GOAL_PIRATES, GOAL_DUKE = 0, 1, 2


class GameMemory:
    pid: int

    def read(self, addr: int, size: int) -> bytes:
        raise NotImplementedError

    def write(self, addr: int, data: bytes) -> None:
        raise NotImplementedError

    def alive(self) -> bool:
        raise NotImplementedError

    def close(self) -> None:
        pass

    def u16(self, addr: int) -> int:
        return struct.unpack("<H", self.read(addr, 2))[0]

    def u32(self, addr: int) -> int:
        return struct.unpack("<I", self.read(addr, 4))[0]


class ProcMemory(GameMemory):
    """Linux: the Windows game running under Proton or Wine."""

    def __init__(self, pid: int) -> None:
        self.pid = pid
        self.fd = os.open(f"/proc/{pid}/mem", os.O_RDWR)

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
    """Windows, through the Win32 API (no extra packages needed)."""

    def __init__(self, pid: int) -> None:
        import ctypes
        from ctypes import wintypes

        self.ctypes, self.pid = ctypes, pid
        k32 = self.k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.restype = wintypes.HANDLE
        rw = [wintypes.HANDLE, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_size_t, ctypes.POINTER(ctypes.c_size_t)]
        k32.ReadProcessMemory.argtypes = rw
        k32.WriteProcessMemory.argtypes = rw
        access = 0x0010 | 0x0020 | 0x0008 | 0x0400 | 0x00100000  # VM read/write/operation, query, synchronize
        self.h = k32.OpenProcess(access, False, pid)
        if not self.h:
            raise PermissionError(f"OpenProcess failed (error {ctypes.get_last_error()})")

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
        return self.k32.WaitForSingleObject(self.h, 0) != 0

    def close(self) -> None:
        self.k32.CloseHandle(self.h)


def _windows_pid() -> int | None:
    import ctypes
    from ctypes import wintypes

    class PROCESSENTRY32W(ctypes.Structure):
        _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD),
                    ("th32DefaultHeapID", ctypes.c_void_p), ("th32ModuleID", wintypes.DWORD),
                    ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                    ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD),
                    ("szExeFile", ctypes.c_wchar * 260)]

    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)
    if not snap or snap == ctypes.c_void_p(-1).value:
        return None
    try:
        e = PROCESSENTRY32W()
        e.dwSize = ctypes.sizeof(PROCESSENTRY32W)
        ok = k32.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(e))
        while ok:
            if e.szExeFile.lower() == EXE:
                return e.th32ProcessID
            ok = k32.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(e))
    finally:
        k32.CloseHandle(ctypes.c_void_p(snap))
    return None


def open_game() -> GameMemory | None:
    """Find the running game and open its memory, or None if it isn't running."""
    if platform.system() == "Windows":
        pid = _windows_pid()
        return WinMemory(pid) if pid else None
    best, best_rss = None, 0
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            with open(f"/proc/{pid}/cmdline", "rb") as f:
                cmd = f.read().lower()
            if EXE.encode() not in cmd or b"steam.exe" in cmd or b"proton" in cmd:
                continue
            with open(f"/proc/{pid}/statm") as f:
                rss = int(f.read().split()[1])
            if rss > best_rss:
                best_rss, best = rss, int(pid)
        except (OSError, ValueError, IndexError):
            pass
    return ProcMemory(best) if best else None


class Career:
    """One read of the career data."""

    def __init__(self, mem: GameMemory) -> None:
        self.ranks = list(struct.unpack("<4H", mem.read(RANK_ADDR, 8)))
        self.crew, self.gold = struct.unpack("<II", mem.read(CREW_ADDR, 8))
        self.relatives, self.cities = struct.unpack("<HH", mem.read(RELATIVES_ADDR, 4))
        self.special = list(mem.read(SPECIAL_ADDR, len(SPECIAL_ITEMS)))
        self.specialists = mem.u32(SPECIALIST_ADDR)
        self.upgrades = mem.u16(UPGRADE_ADDR)
        raw = mem.read(PIRATE_ADDR, PIRATE_SIZE * len(FAMOUS_PIRATES))
        recs = [raw[i * PIRATE_SIZE:(i + 1) * PIRATE_SIZE] for i in range(len(FAMOUS_PIRATES))]
        self.defeated = [struct.unpack_from("<I", r, 0)[0] == 0 for r in recs]
        self.treasure = [bool(r[4] & 1) for r in recs]
        cities = mem.read(CITY_TABLE, CITY_SIZE * CITIES)
        self.hearts = max(struct.unpack_from("<H", cities, c * CITY_SIZE + 4)[0] for c in range(CITIES))
        # each pirate record has a non-zero id word at +10 once a career is set up
        self.valid = (all(struct.unpack_from("<H", r, 10)[0] for r in recs) and 0 < self.crew < 100000
                      and all(v <= 2 for v in self.special) and self.relatives <= RELATIVES
                      and self.cities <= LOST_CITIES and all(r <= DUKE for r in self.ranks))

    def locations(self) -> set[int]:
        found: set[int] = set()
        for n in range(len(NATIONS)):
            found |= {PROMOTION_BASE + n * 10 + r for r in RANKS if self.ranks[n] >= r}
        found |= {PIRATE_BASE + i for i, d in enumerate(self.defeated) if d}
        found |= {TREASURE_BASE + i for i, t in enumerate(self.treasure) if t}
        found |= {RELATIVE_BASE + k for k in range(min(self.relatives, RELATIVES))}
        found |= {CITY_BASE + k for k in range(min(self.cities, LOST_CITIES))}
        found |= {ROMANCE_BASE + k for k in range(min(self.hearts, ROMANCE_HEARTS))}
        return found


class PiratesCommandProcessor(ClientCommandProcessor):
    def _cmd_status(self) -> bool:
        """Show what the client sees in the running game."""
        logger.info(self.ctx.last_status)
        return True


class PiratesContext(CommonContext):
    command_processor = PiratesCommandProcessor
    game = GAME
    items_handling = 0b111

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.slot_data: dict = {}
        self.all_items: list[int] = []
        self.goal_sent = False
        self.last_gold: int | None = None
        self.last_status = "Waiting for Sid Meier's Pirates!..."

    def make_gui(self):
        ui = super().make_gui()
        ui.base_title = "Archipelago Sid Meier's Pirates! Client"
        return ui

    def event_invalid_slot(self) -> None:
        Utils.persistent_store("client", f"{self.game} slot", "")
        self.auth = None
        super().event_invalid_slot()

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        if not self.auth and not self.username:
            self.auth = Utils.persistent_load().get("client", {}).get(f"{self.game} slot")
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            Utils.persistent_store("client", f"{self.game} slot", self.auth)
            self.slot_data = args.get("slot_data", {})
            self.goal_sent = False
            logger.info("Connected. Start a new career in Sid Meier's Pirates! for this multiworld.")
        elif cmd == "ReceivedItems":
            index = args.get("index", 0)
            if index == 0:
                self.all_items = []
            if index != len(self.all_items):
                asyncio.create_task(self.send_msgs([{"cmd": "Sync"}]))
                return
            self.all_items += [it.item if hasattr(it, "item") else it["item"] for it in args.get("items", [])]

    # Gold is paid once per item, remembered per multiworld and slot.
    def _state_path(self) -> str:
        return Utils.user_path("sid_meiers_pirates_client_state.json")

    def applied_count(self, key: str) -> int:
        try:
            with open(self._state_path()) as f:
                return int(json.load(f).get(key, 0))
        except (OSError, ValueError, TypeError):
            return 0

    def set_applied_count(self, key: str, value: int) -> None:
        try:
            with open(self._state_path()) as f:
                data = json.load(f)
        except (OSError, ValueError):
            data = {}
        data[key] = value
        with open(self._state_path(), "w") as f:
            json.dump(data, f)

    def received_levels(self) -> tuple[list[int], int, int]:
        """What the multiworld has sent: special item levels, specialist bits and upgrade bits."""
        special = [0] * len(SPECIAL_ITEMS)
        specialists = upgrades = 0
        for item in self.all_items:
            if SPECIAL_BASE <= item < SPECIAL_BASE + len(SPECIAL_ITEMS):
                special[item - SPECIAL_BASE] = min(2, special[item - SPECIAL_BASE] + 1)
            elif SPECIALIST_BASE <= item < SPECIALIST_BASE + len(SPECIALISTS):
                specialists |= 1 << (item - SPECIALIST_BASE)
            elif UPGRADE_BASE <= item < UPGRADE_BASE + len(UPGRADES):
                upgrades |= 1 << (item - UPGRADE_BASE)
        return special, specialists, upgrades

    def goal_reached(self, career: Career) -> bool:
        goal = int(self.slot_data.get("goal", GOAL_FAMILY))
        if goal == GOAL_PIRATES:
            return sum(career.defeated) >= int(self.slot_data.get("famous_pirates_required", 9))
        if goal == GOAL_DUKE:
            return max(career.ranks) >= DUKE
        return career.relatives >= RELATIVES


def apply_items(ctx: PiratesContext, mem: GameMemory, career: Career) -> None:
    """Make the game's gear, specialists and upgrades match what the multiworld has sent."""
    keep = bool(ctx.slot_data.get("keep_game_finds", False))
    special, specialists, upgrades = ctx.received_levels()
    taken: list[str] = []

    new_special = [max(have, got) if keep else got for have, got in zip(career.special, special)]
    for n, (have, want) in enumerate(zip(career.special, new_special)):
        if have > want:
            taken.append(SPECIAL_ITEMS[n][have])
    if new_special != career.special:
        mem.write(SPECIAL_ADDR, bytes(new_special))

    want_specialists = (career.specialists | specialists) if keep else specialists
    if want_specialists != career.specialists:
        taken += [SPECIALISTS[i] for i in range(len(SPECIALISTS)) if (career.specialists & ~want_specialists) >> i & 1]
        mem.write(SPECIALIST_ADDR, struct.pack("<I", want_specialists))

    low = career.upgrades & 0xFF
    want_upgrades = (low | upgrades) if keep else upgrades
    if want_upgrades != low:
        taken += [UPGRADES[i] for i in range(len(UPGRADES)) if (low & ~want_upgrades) >> i & 1]
        mem.write(UPGRADE_ADDR, struct.pack("<H", (career.upgrades & 0xFF00) | want_upgrades))

    gold = career.gold
    if taken:
        refund = max(0, (ctx.last_gold or gold) - gold)
        if refund:
            gold += refund
            mem.write(GOLD_ADDR, struct.pack("<I", gold))
        logger.info(f"{', '.join(taken)} must come from the multiworld, so the game's gift was taken back"
                    + (f" and {refund} gold refunded." if refund else "."))

    key = f"{ctx.server_seed_name or ctx.seed_name}:{ctx.slot}"
    golds = sum(1 for item in ctx.all_items if item == GOLD_ID)
    done = ctx.applied_count(key)
    if golds > done:
        gold += (golds - done) * GOLD_AMOUNT
        mem.write(GOLD_ADDR, struct.pack("<I", gold))
        ctx.set_applied_count(key, golds)
    ctx.last_gold = gold


async def pirates_sync_task(ctx: PiratesContext) -> None:
    mem: GameMemory | None = None
    while not ctx.exit_event.is_set():
        await asyncio.sleep(0.5)
        try:
            if mem is None:
                mem = open_game()
                if mem is None:
                    ctx.last_status = "Waiting for Sid Meier's Pirates! to start..."
                    continue
                logger.info(f"Found Sid Meier's Pirates! (pid {mem.pid}).")
            if not mem.alive():
                logger.info("Sid Meier's Pirates! closed.")
                mem.close()
                mem = None
                ctx.last_gold = None
                continue
            if not ctx.server or not ctx.slot:
                continue
            career = Career(mem)
            if not career.valid:
                ctx.last_status = "Start or load a career in the game."
                ctx.last_gold = None
                continue

            apply_items(ctx, mem, career)

            new_locs = sorted(career.locations() & set(ctx.missing_locations))
            if new_locs:
                await ctx.send_msgs([{"cmd": "LocationChecks", "locations": new_locs}])

            if not ctx.goal_sent and ctx.goal_reached(career):
                ctx.goal_sent = True
                logger.info("Goal complete! Sending victory to Archipelago.")
                await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])

            ranks = ", ".join(f"{n} {RANKS.get(r, 'none')}" for n, r in zip(NATIONS, career.ranks))
            ctx.last_status = (f"Ranks: {ranks} | pirates defeated {sum(career.defeated)}/9 | "
                               f"treasures {sum(career.treasure)}/9 | relatives {career.relatives}/4 | "
                               f"lost cities {career.cities}/4")
        except PermissionError:
            logger.error("No permission to read the game's memory. On Linux, see the setup guide: run "
                         "'sudo sysctl kernel.yama.ptrace_scope=0' or give Archipelago the ptrace capability.")
            await asyncio.sleep(10)
        except OSError:
            if mem:
                mem.close()
            mem = None


def launch(*args: str) -> None:
    import traceback

    Utils.init_logging("PiratesClient", exception_logger="Client")

    async def _main() -> None:
        parser = get_base_parser()
        parsed, _ = parser.parse_known_args(args)
        ctx = PiratesContext(parsed.connect, parsed.password)
        ctx.server_task = asyncio.create_task(server_loop(ctx), name="server loop")
        sync_task = asyncio.create_task(pirates_sync_task(ctx), name="pirates_sync")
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
