import asyncio
import os
import platform
import struct
import Utils
from CommonClient import ClientCommandProcessor, CommonContext, get_base_parser, gui_enabled, logger, server_loop

PROFILE_BASES = (0x00020, 0x08520, 0x10A20)


def find_profiles_bin() -> str:
    if platform.system() == "Windows":
        p = os.path.join(os.environ.get("APPDATA", ""), "Tomorrow Corporation", "Little Inferno", "profiles.bin")
        if os.path.exists(p):
            return p
    p = os.path.expanduser("~/.local/share/Tomorrow Corporation/Little Inferno/profiles.bin")
    return p if os.path.exists(p) else ""


def get_game_pid() -> int | None:
    if platform.system() != "Linux":
        return None
    best_pid, best_rss = None, 0
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                cmd = open(f"/proc/{pid}/cmdline", "rb").read().lower()
                if b"littleinferno" in cmd and b"python" not in cmd:
                    rss = int(open(f"/proc/{pid}/statm").read().split()[1])
                    if rss > best_rss:
                        best_rss, best_pid = rss, int(pid)
            except Exception:
                pass
    return best_pid


def read_all_slots(prof_path: str) -> dict:
    slots = {}
    if not prof_path or not os.path.exists(prof_path):
        return slots
    with open(prof_path, "rb") as f:
        data = f.read()
    for idx, b in enumerate(PROFILE_BASES, 1):
        if b + 0x4000 <= len(data):
            act, sid, coins, stamps = struct.unpack_from("<IIII", data, b)
            rec_cnt, = struct.unpack_from("<I", data, b + 0x160)
            burned = 0
            for i in range(min(200, rec_cnt)):
                t_hash, burn_c, _, _ = struct.unpack_from("<IIII", data, b + 0x164 + i * 16)
                if t_hash != 0 and burn_c >= 1:
                    burned += 1
            combos, = struct.unpack_from("<I", data, b + 0x3C00)
            slots[b] = {
                "slot_num": idx, "act": act, "sid": sid,
                "coins": coins, "stamps": stamps,
                "burned": min(140, burned), "combos": min(99, combos)
            }
    return slots

def find_live_profile_addr(pid: int | None, sid: int, expected_coins: int = 0) -> int | None:
    if not pid or sid == 0:
        return None
    needle = struct.pack("<I", sid)
    maps_file, mem_file = f"/proc/{pid}/maps", f"/proc/{pid}/mem"
    if not os.path.exists(maps_file):
        return None
    try:
        with open(mem_file, "rb", buffering=0) as mem:
            for line in open(maps_file):
                parts = line.split()
                if len(parts) < 2:
                    continue
                addr_s, perms = parts[0], parts[1]
                if not perms.startswith("rw"):
                    continue
                s, e = [int(x, 16) for x in addr_s.split("-")]
                if s >= 0x7F0000000000:
                    continue
                try:
                    mem.seek(s)
                    buf = mem.read(e - s)
                    pos = 0
                    while True:
                        idx = buf.find(needle, pos)
                        if idx == -1:
                            break
                        pos = idx + 4
                        if idx >= 4 and idx + 0x4000 <= len(buf):
                            act_v, = struct.unpack_from("<I", buf, idx - 4)
                            rec_v, = struct.unpack_from("<I", buf, idx - 4 + 0x160)
                            if act_v == 1 and 0 <= rec_v <= 200:
                                return s + idx - 4
                except Exception:
                    pass
    except PermissionError:
        pass
    return None


def read_live_progress(pid: int, p_addr: int) -> tuple[int, int] | None:
    try:
        with open(f"/proc/{pid}/mem", "rb", buffering=0) as mem:
            mem.seek(p_addr)
            buf = mem.read(0x3C20)
            rec_cnt, = struct.unpack_from("<I", buf, 0x160)
            burned_toys = 0
            for i in range(min(200, rec_cnt)):
                t_hash, burn_c, _, _ = struct.unpack_from("<IIII", buf, 0x164 + i * 16)
                if t_hash != 0 and burn_c >= 1:
                    burned_toys += 1
            combo_cnt, = struct.unpack_from("<I", buf, 0x3C00)
            return min(140, burned_toys), min(99, combo_cnt)
    except Exception:
        return None


def apply_ram_reward(pid: int, p_addr: int, add_c: int = 0, add_s: int = 0, set_cat: int = 0, add_sl: int = 0) -> bool:
    try:
        with open(f"/proc/{pid}/mem", "r+b", buffering=0) as mem:
            mem.seek(p_addr + 0x008)
            coins, stamps = struct.unpack("<II", mem.read(8))
            if add_c or add_s:
                mem.seek(p_addr + 0x008)
                mem.write(struct.pack("<II", min(999, coins + add_c), min(99, stamps + add_s)))
            if set_cat > 0:
                mem.seek(p_addr + 0x018)
                cur_cat, = struct.unpack("<I", mem.read(4))
                if cur_cat != set_cat:
                    mem.seek(p_addr + 0x018)
                    mem.write(struct.pack("<I", set_cat))
            if add_sl > 0:
                mem.seek(p_addr + 0x16C)
                cur_sl, = struct.unpack("<I", mem.read(4))
                mem.seek(p_addr + 0x16C)
                mem.write(struct.pack("<I", min(8, cur_sl + add_sl)))
            return True
    except Exception:
        return False


class LittleInfernoCommandProcessor(ClientCommandProcessor):
    def _cmd_slot(self, slot_num: str = "") -> bool:
        """Select fireplace save slot (1, 2, or 3) to sync with Archipelago."""
        if slot_num.strip() in ("1", "2", "3"):
            idx = int(slot_num.strip()) - 1
            self.ctx.forced_base = PROFILE_BASES[idx]
            self.ctx.active_base = PROFILE_BASES[idx]
            self.ctx.live_addr = None
            logger.info(f"Switched active fireplace sync to Slot {idx + 1}!")
            return True
        logger.info("Usage: /slot 1 | /slot 2 | /slot 3")
        return False

    def _cmd_status(self) -> bool:
        """Show current Little Inferno slot, RAM lock, and unlocked catalogs."""
        slots = read_all_slots(self.ctx.prof_path)
        for b, info in slots.items():
            mark = " <-- ACTIVE" if b == self.ctx.active_base else ""
            logger.info(f"Slot {info['slot_num']}: active={info['act']}, sid=0x{info['sid']:X}, burned={info['burned']}/140, combos={info['combos']}/99{mark}")
        logger.info(f"Live RAM lock: {hex(self.ctx.live_addr) if self.ctx.live_addr else 'None'} | Unlocked Catalogs: {sorted(self.ctx.unlocked_cats)}")
        return True


class LittleInfernoContext(CommonContext):
    command_processor = LittleInfernoCommandProcessor
    game = "Little Inferno"
    items_handling = 0b111

    def __init__(self, server_address: str | None, password: str | None) -> None:
        super().__init__(server_address, password)
        self.prof_path = find_profiles_bin()
        self.granted_indices: set[int] = set()
        self.pending_items: list[int] = []
        self.goal_sent = False
        self.goal_mode = 0
        self.forced_base: int | None = None
        self.active_base: int | None = None
        self.live_addr: int | None = None
        self.unlocked_cats: set[int] = set()

    async def server_auth(self, password_requested: bool = False) -> None:
        if password_requested and not self.password:
            await super().server_auth(password_requested)
        await self.get_username()
        await self.send_connect()

    def on_package(self, cmd: str, args: dict) -> None:
        if cmd == "Connected":
            sd = args.get("slot_data", {})
            self.goal_mode = int(sd.get("goal", 0))
            if self.prof_path:
                logger.info("Connected to Little Inferno! Load or start any fireplace slot in-game.")
            else:
                logger.warning("Little Inferno profiles.bin not found yet—launch the game once to initialize.")
        elif cmd == "ReceivedItems":
            s_idx = args.get("index", 0)
            for off, it in enumerate(args.get("items", [])):
                idx = s_idx + off
                if idx in self.granted_indices:
                    continue
                self.granted_indices.add(idx)
                code = it.item if hasattr(it, "item") else it["item"]
                self.pending_items.append(code)


async def little_inferno_sync_task(ctx: LittleInfernoContext) -> None:
    initial_slots = read_all_slots(ctx.prof_path) if ctx.prof_path else {}
    was_running = False

    while not ctx.exit_event.is_set():
        await asyncio.sleep(0.5)
        if not ctx.prof_path:
            ctx.prof_path = find_profiles_bin()
            if ctx.prof_path:
                initial_slots = read_all_slots(ctx.prof_path)
            continue

        pid = get_game_pid()
        if pid:
            was_running = True
        elif was_running:
            logger.info("Little Inferno exited. Closing client...")
            ctx.exit_event.set()
            break

        if not ctx.server or not ctx.slot:
            continue

        cur_slots = read_all_slots(ctx.prof_path)
        if ctx.forced_base is not None:
            ctx.active_base = ctx.forced_base
        elif ctx.active_base is None:
            for b, cur in cur_slots.items():
                old = initial_slots.get(b)
                if cur["act"] == 1 and cur["sid"] != 0 and old != cur:
                    ctx.active_base = b
                    logger.info(f"Auto-locked onto active save profile #{cur['slot_num']} (SID=0x{cur['sid']:X})! Use /status to verify.")
                    break

        if pid and ctx.active_base is not None:
            prof = cur_slots[ctx.active_base]
            if not ctx.live_addr:
                ctx.live_addr = find_live_profile_addr(pid, prof["sid"])
                if ctx.live_addr:
                    logger.info(f"Live RAM profile locked at 0x{ctx.live_addr:X}!")

            if ctx.live_addr:
                if ctx.pending_items:
                    for code in list(ctx.pending_items):
                        if 20002 <= code <= 20007:
                            ctx.unlocked_cats.add(code - 20000)
                        elif code == 20010:
                            apply_ram_reward(pid, ctx.live_addr, add_sl=1)
                        elif code == 20030:
                            apply_ram_reward(pid, ctx.live_addr, add_s=1)
                        elif code == 20031:
                            apply_ram_reward(pid, ctx.live_addr, add_s=2)
                    ctx.pending_items.clear()

                max_cat = min(7, 1 + len(ctx.unlocked_cats))
                apply_ram_reward(pid, ctx.live_addr, set_cat=max_cat)

                res = read_live_progress(pid, ctx.live_addr)
                if res:
                    burned_cnt, combo_cnt = res
                    if not ctx.goal_sent:
                        won = (
                            (ctx.goal_mode == 0 and len(ctx.unlocked_cats) >= 6)
                            or (ctx.goal_mode == 1 and combo_cnt >= 99)
                            or (ctx.goal_mode == 2 and burned_cnt >= 140)
                            or (ctx.goal_mode == 3 and len(ctx.unlocked_cats) >= 6 and burned_cnt >= 135)
                        )
                        if won:
                            ctx.goal_sent = True
                            logger.info("Victory condition met! Sending Victory to Archipelago!")
                            await ctx.send_msgs([{"cmd": "StatusUpdate", "status": 30}])

                    new_locs = []
                    for b_i in range(burned_cnt):
                        lid = 10000 + b_i
                        if lid not in ctx.checked_locations:
                            new_locs.append(lid)
                    for c_i in range(combo_cnt):
                        lid = 11000 + c_i
                        if lid not in ctx.checked_locations:
                            new_locs.append(lid)
                    if new_locs:
                        await ctx.send_msgs([{"cmd": "LocationChecks", "locations": new_locs}])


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
