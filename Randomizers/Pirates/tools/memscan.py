#!/usr/bin/env python3
"""Search a running game's memory, like Cheat Engine's "first scan / next scan". Linux only (works for Proton games).

How you use it: pick a number you can see in the game (money, a counter, 1/0 for "unlocked"), scan for it,
change it in game, then keep only the addresses whose value followed. After a few rounds one or two remain.

  python3 memscan.py pids "Game.exe"                    # find the process id
  python3 memscan.py new 12345 int32 1500               # first scan: every address holding 1500
  (spend some money in game)
  python3 memscan.py next int32 1350                    # keep the ones that now hold 1350
  python3 memscan.py next changed                        # or: keep the ones that changed / unchanged / increased / decreased
  python3 memscan.py show                                # list what is left, with current values
  python3 memscan.py write 0x7f12345678 int32 99999      # try writing (does the game show it?)
  python3 memscan.py find 12345 --text "friend_beary"    # search memory for bytes (ids, hashes, names)
  python3 memscan.py dump 12345 0x7f12345600 256         # raw bytes around an address

The candidate list lives in memscan_state.bin / .json in the current folder.
Reading another program's memory needs the same user as the game, and /proc/sys/kernel/yama/ptrace_scope = 0 or 1
(1 allows a parent process; if you get "Permission denied", run:  sudo sysctl kernel.yama.ptrace_scope=0  until reboot).
"""
import argparse, array, json, os, struct, sys

TYPES = {"int8": "b", "uint8": "B", "int16": "h", "uint16": "H", "int32": "i", "uint32": "I",
         "int64": "q", "float": "f", "double": "d"}
STATE_JSON, STATE_BIN = "memscan_state.json", "memscan_state.bin"
CHUNK = 1 << 20


def pids(name):
    """Processes whose command line contains name, biggest (in memory) first: the real game, not its launcher."""
    out = []
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            cmd = open(f"/proc/{pid}/cmdline", "rb").read().replace(b"\0", b" ").decode(errors="replace")
            if name.lower() in cmd.lower() and "memscan" not in cmd:
                rss = next((int(l.split()[1]) for l in open(f"/proc/{pid}/status") if l.startswith("VmRSS:")), 0)
                out.append((rss, int(pid), cmd.strip()))
        except OSError:
            pass
    return sorted(out, reverse=True)


def regions(pid, writable_only=True):
    """Memory areas of the process. Game data you can change lives in writable ones."""
    for line in open(f"/proc/{pid}/maps"):
        parts = line.split()
        start, end = (int(x, 16) for x in parts[0].split("-"))
        if writable_only and not parts[1].startswith("rw"):
            continue
        if start >= 0x7F0000000000 and len(parts) > 5 and parts[5].startswith("["):   # [vvar], [stack] etc.
            continue
        yield start, end


def read_mem(f, addr, size):
    try:
        return os.pread(f, size, addr)
    except OSError:
        return b""


def value_of(raw, t):
    return struct.unpack("<" + TYPES[t], raw)[0]


def pack(t, v):
    return struct.pack("<" + TYPES[t], float(v) if t in ("float", "double") else int(v, 0))


def save_state(pid, t, addrs, vals):
    json.dump({"pid": pid, "type": t}, open(STATE_JSON, "w"))
    with open(STATE_BIN, "wb") as f:
        array.array("Q", addrs).tofile(f)
        f.write(vals)


def load_state():
    if not os.path.exists(STATE_JSON):
        sys.exit("no scan yet: run 'new' first")
    meta = json.load(open(STATE_JSON))
    size = struct.calcsize(TYPES[meta["type"]])
    raw = open(STATE_BIN, "rb").read()
    n = len(raw) // (8 + size)
    addrs = array.array("Q"); addrs.frombytes(raw[:8 * n])
    return meta["pid"], meta["type"], addrs, raw[8 * n:]


def cmd_pids(a):
    for rss, pid, cmd in pids(a.name):
        print(f"{pid:>8}  {rss // 1024:>6} MB  {cmd[:120]}")


def cmd_new(a):
    pat = pack(a.type, a.value)
    size, align = len(pat), min(len(pat), 4)
    addrs = array.array("Q")
    fd = os.open(f"/proc/{a.pid}/mem", os.O_RDONLY)
    try:
        for start, end in regions(a.pid):
            for base in range(start, end, CHUNK):
                buf = read_mem(fd, base, min(CHUNK, end - base))
                pos = buf.find(pat)
                while pos != -1:
                    if pos % align == 0:
                        addrs.append(base + pos)
                    pos = buf.find(pat, pos + 1)
    finally:
        os.close(fd)
    save_state(a.pid, a.type, addrs, pat * len(addrs))
    print(f"{len(addrs)} address(es) hold {a.value}")


def cmd_next(a):
    pid, t, addrs, old_vals = load_state()
    size = struct.calcsize(TYPES[t])
    want = None if a.rule in ("changed", "unchanged", "increased", "decreased") else pack(t, a.rule)
    keep, keep_vals = array.array("Q"), bytearray()
    fd = os.open(f"/proc/{pid}/mem", os.O_RDONLY)
    try:
        for i, addr in enumerate(addrs):
            now = read_mem(fd, addr, size)
            if len(now) != size:
                continue
            before = old_vals[i * size:(i + 1) * size]
            if want is not None:
                ok = now == want
            elif a.rule == "changed":
                ok = now != before
            elif a.rule == "unchanged":
                ok = now == before
            else:
                ok = (value_of(now, t) > value_of(before, t)) == (a.rule == "increased") and now != before
            if ok:
                keep.append(addr); keep_vals += now
    finally:
        os.close(fd)
    save_state(pid, t, keep, bytes(keep_vals))
    print(f"{len(keep)} address(es) left")
    if len(keep) <= 20:
        cmd_show(a)


def cmd_show(a):
    pid, t, addrs, _ = load_state()
    size = struct.calcsize(TYPES[t])
    fd = os.open(f"/proc/{pid}/mem", os.O_RDONLY)
    try:
        for addr in addrs[:getattr(a, "limit", 50) or 50]:
            raw = read_mem(fd, addr, size)
            print(f"{addr:#014x}  {value_of(raw, t) if len(raw) == size else '?'}")
    finally:
        os.close(fd)
    if len(addrs) > 50:
        print(f"... {len(addrs) - 50} more")


def cmd_write(a):
    pid = a.pid or load_state()[0]
    fd = os.open(f"/proc/{pid}/mem", os.O_RDWR)
    try:
        os.pwrite(fd, pack(a.type, a.value), int(a.addr, 0))
    finally:
        os.close(fd)
    print(f"wrote {a.value} ({a.type}) to {a.addr} in process {pid}")


def cmd_find(a):
    pat = a.text.encode() if a.text else bytes.fromhex(a.hex.replace(" ", ""))
    fd = os.open(f"/proc/{a.pid}/mem", os.O_RDONLY)
    hits = 0
    try:
        for start, end in regions(a.pid, writable_only=not a.all):
            for base in range(start, end, CHUNK - len(pat)):
                buf = read_mem(fd, base, min(CHUNK, end - base))
                pos = buf.find(pat)
                while pos != -1 and hits < a.limit:
                    print(f"{base + pos:#014x}")
                    hits += 1
                    pos = buf.find(pat, pos + 1)
    finally:
        os.close(fd)
    print(f"{hits} hit(s)")


def cmd_dump(a):
    fd = os.open(f"/proc/{a.pid}/mem", os.O_RDONLY)
    try:
        addr = int(a.addr, 0)
        data = read_mem(fd, addr, a.length)
    finally:
        os.close(fd)
    for o in range(0, len(data), 16):
        chunk = data[o:o + 16]
        print(f"{addr + o:#014x}  {chunk.hex(' '):<48}  {''.join(chr(b) if 32 <= b < 127 else '.' for b in chunk)}")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("pids"); s.add_argument("name"); s.set_defaults(fn=cmd_pids)
    s = sub.add_parser("new"); s.add_argument("pid", type=int); s.add_argument("type", choices=TYPES)
    s.add_argument("value"); s.set_defaults(fn=cmd_new)
    s = sub.add_parser("next"); s.add_argument("rule", help="a value, or changed / unchanged / increased / decreased")
    s.set_defaults(fn=cmd_next)
    s = sub.add_parser("show"); s.add_argument("--limit", type=int, default=50); s.set_defaults(fn=cmd_show)
    s = sub.add_parser("write"); s.add_argument("addr"); s.add_argument("type", choices=TYPES); s.add_argument("value")
    s.add_argument("--pid", type=int); s.set_defaults(fn=cmd_write)
    s = sub.add_parser("find"); s.add_argument("pid", type=int); s.add_argument("--text"); s.add_argument("--hex")
    s.add_argument("--all", action="store_true", help="also read-only memory"); s.add_argument("--limit", type=int, default=200)
    s.set_defaults(fn=cmd_find)
    s = sub.add_parser("dump"); s.add_argument("pid", type=int); s.add_argument("addr")
    s.add_argument("length", type=int, nargs="?", default=256); s.set_defaults(fn=cmd_dump)
    a = p.parse_args()
    if sys.platform != "linux":
        sys.exit("memscan reads /proc and only works on Linux")
    a.fn(a)


if __name__ == "__main__":
    main()
