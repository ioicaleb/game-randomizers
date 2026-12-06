#!/usr/bin/env python3
"""File scanner for reverse-engineering a game's data files and saves. Python standard library only.

Every fact the Stick of Truth randomizer relies on was found with one of these moves:
  strings    list readable text (names, ids, script variables) with its offset
  find       search files/folders for a text, byte pattern or number
  diff       compare two files (e.g. a save before/after an action) and show what changed, as numbers
  snapshot   remember every file in a folder ...
  changed    ... and later list which files changed (which file did the game write when I saved?)
  hexdump    show raw bytes around an offset
  stride     given a few values you know are in one table (prices, ids), guess where the table is and its row size
  records    print a fixed-size table as rows of numbers once you know where it is

Examples
  python3 scan.py strings data.bin --grep "sword|shield"
  python3 scan.py find "~/Game/Data" --text "Iron Sword" --utf16
  python3 scan.py find save.sav --int32 1500 --float 1500
  python3 scan.py diff before.sav after.sav
  python3 scan.py snapshot "~/Game/Saves" -o saves.json   (do something in game)   python3 scan.py changed saves.json
  python3 scan.py stride items.bin --int32 100 250 75
  python3 scan.py records items.bin --offset 0x5768 --stride 88 --count 10 --format "I i i f"
"""
import argparse, hashlib, json, os, re, struct, sys

NUM_FORMATS = {"int8": "<b", "uint8": "<B", "int16": "<h", "uint16": "<H", "int32": "<i", "uint32": "<I",
               "int64": "<q", "float": "<f", "double": "<d"}


# ---------------------------------------------------------------------------------------------------- helpers
def iter_files(paths, exts=None):
    """Every file under the given files/folders (optionally only some extensions)."""
    for p in paths:
        p = os.path.expanduser(p)
        if os.path.isfile(p):
            yield p
        for root, _, names in os.walk(p):
            for n in sorted(names):
                if not exts or n.lower().endswith(tuple(exts)):
                    yield os.path.join(root, n)


def read(path):
    with open(path, "rb") as f:
        return f.read()


def hexline(data, off, width=16):
    chunk = data[off:off + width]
    text = "".join(chr(b) if 32 <= b < 127 else "." for b in chunk)
    return f"{off:08X}  {chunk.hex(' '):<{width * 3}}  {text}"


def as_numbers(data, off):
    """How 4 bytes at off read as the common types (helps you guess what a changed value means)."""
    out = []
    if off + 4 <= len(data):
        i, u, f = struct.unpack_from("<i", data, off)[0], struct.unpack_from("<I", data, off)[0], struct.unpack_from("<f", data, off)[0]
        out.append(f"i32={i}")
        if u != i:
            out.append(f"u32={u}")
        if f == f and 1e-6 < abs(f) < 1e9:
            out.append(f"f32={f:g}")
    return " ".join(out)


def parse_int(s):
    return int(s, 0)


# ---------------------------------------------------------------------------------------------------- commands
def cmd_strings(a):
    rx = re.compile(a.grep, re.I) if a.grep else None
    ascii_rx = re.compile(rb"[\x20-\x7e]{%d,}" % a.min)
    utf16_rx = re.compile(rb"(?:[\x20-\x7e]\x00){%d,}" % a.min)
    for path in iter_files(a.paths, a.ext):
        data = read(path)
        hits = [(m.start(), m.group().decode("ascii")) for m in ascii_rx.finditer(data)]
        if a.utf16:
            hits += [(m.start(), m.group().decode("utf-16-le") + "  [utf16]") for m in utf16_rx.finditer(data)]
        for off, s in sorted(hits):
            if rx is None or rx.search(s):
                print(f"{path}:{off:#x}  {s}")


def needles(a):
    """The byte patterns to look for, from the --text/--hex/--<number> options."""
    out = []
    for t in a.text or []:
        out.append((f"text {t!r}", t.encode("utf-8")))
        if a.utf16:
            out.append((f"utf16 {t!r}", t.encode("utf-16-le")))
    for h in a.hex or []:
        out.append((f"hex {h}", bytes.fromhex(h.replace(" ", ""))))
    for name, fmt in NUM_FORMATS.items():
        for v in getattr(a, name) or []:
            val = float(v) if name in ("float", "double") else parse_int(v)
            out.append((f"{name} {v}", struct.pack(fmt, val)))
    if not out:
        sys.exit("find: give at least one of --text, --hex, --int32, --float, ...")
    return out


def cmd_find(a):
    pats = needles(a)
    total = 0
    for path in iter_files(a.paths, a.ext):
        try:
            data = read(path)
        except OSError:
            continue
        for label, pat in pats:
            start = 0
            while (pos := data.find(pat, start)) != -1:
                total += 1
                print(f"{path}:{pos:#x}  {label}")
                if a.context:
                    for o in range(max(0, pos - a.context) & ~15, min(len(data), pos + len(pat) + a.context), 16):
                        print("    " + hexline(data, o))
                start = pos + 1
    print(f"{total} hit(s)", file=sys.stderr)


def cmd_diff(a):
    x, y = read(a.a), read(a.b)
    if len(x) != len(y):
        print(f"sizes differ: {len(x)} vs {len(y)} bytes (data was inserted or removed; offsets after the first "
              f"change may be shifted, so compare strings near the change instead)")
    runs, i, n = [], 0, min(len(x), len(y))
    while i < n:
        if x[i] != y[i]:
            j = i
            while j < n and (x[j] != y[j] or (j + 1 < n and x[j + 1] != y[j + 1])):
                j += 1
            runs.append((i, j))
            i = j
        i += 1
    print(f"{len(runs)} changed region(s)")
    for s, e in runs[:a.max]:
        al = s & ~3
        label = nearest_name(x, s)
        print(f"\n{s:#x}..{e:#x} ({e - s} bytes){'  near ' + repr(label) if label else ''}")
        print(f"  before: {x[s:e][:32].hex(' ')}   {as_numbers(x, al)}")
        print(f"  after : {y[s:e][:32].hex(' ')}   {as_numbers(y, al)}")
    if len(runs) > a.max:
        print(f"\n... {len(runs) - a.max} more (use --max)")


def nearest_name(data, off, back=96):
    """The last readable word shortly before an offset: often the name of the value that changed."""
    words = re.findall(rb"[A-Za-z_][A-Za-z0-9_ .\-]{3,}", data[max(0, off - back):off])
    return words[-1].decode("ascii") if words else ""


def cmd_snapshot(a):
    snap = {}
    for path in iter_files([a.folder]):
        st = os.stat(path)
        snap[path] = {"size": st.st_size, "mtime": st.st_mtime, "sha1": hashlib.sha1(read(path)).hexdigest()}
    with open(a.out, "w") as f:
        json.dump({"folder": os.path.expanduser(a.folder), "files": snap}, f)
    print(f"{len(snap)} files remembered in {a.out}")


def cmd_changed(a):
    old = json.load(open(a.snapshot))
    files = old["files"]
    now = {p: hashlib.sha1(read(p)).hexdigest() for p in iter_files([old["folder"]])}
    for p in sorted(set(files) | set(now)):
        if p not in now:
            print(f"deleted  {p}")
        elif p not in files:
            print(f"new      {p}")
        elif files[p]["sha1"] != now[p]:
            print(f"changed  {p}")


def cmd_hexdump(a):
    data = read(a.path)
    off = parse_int(a.offset)
    for o in range(off & ~15, min(len(data), off + a.length), 16):
        print(hexline(data, o))


def cmd_stride(a):
    """Find where several known values sit, then look for a row size that lines them up in one table."""
    data = read(a.path)
    fmt = NUM_FORMATS[a.type]
    hits = {}
    for v in a.values:
        pat = struct.pack(fmt, float(v) if a.type in ("float", "double") else parse_int(v))
        hits[v] = [m.start() for m in re.finditer(re.escape(pat), data)]
        print(f"{v}: {len(hits[v])} hit(s) {[hex(h) for h in hits[v][:8]]}{' ...' if len(hits[v]) > 8 else ''}")
    # The values are the same field of different rows, so they sit a whole number of rows apart.
    # Small row sizes always "fit" by chance, so the largest row size that fits is usually the real one.
    first, rest = a.values[0], a.values[1:]
    found = 0
    for base in hits[first]:
        fits = [s for s in range(4, a.max_stride + 1, 4)
                if all(any(h != base and (h - base) % s == 0 and abs(h - base) // s < 5000 for h in hits[v]) for v in rest)]
        if fits:
            s = max(fits)
            rows = sorted({(h - base) // s for v in rest for h in hits[v] if h != base and (h - base) % s == 0})
            print(f"possible table: {first} at {base:#x}, row size {s} (also fits: {fits[-4:-1]}), other values in rows {rows[:10]}")
            found += 1
            if found >= a.limit:
                break
    if not found:
        print("no common row size found; try other values or --type")


def cmd_records(a):
    data = read(a.path)
    off, stride = parse_int(a.offset), parse_int(a.stride)
    fmt = "<" + a.format.replace(" ", "")
    size = struct.calcsize(fmt)
    for i in range(a.count):
        o = off + i * stride
        if o + size > len(data):
            break
        vals = struct.unpack_from(fmt, data, o)
        shown = [f"{v:.4g}" if isinstance(v, float) else (v.hex() if isinstance(v, bytes) else str(v)) for v in vals]
        print(f"#{a.start + i:<5} {o:#08x}  " + "  ".join(shown))


# ---------------------------------------------------------------------------------------------------- main
def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)

    s = sub.add_parser("strings", help="list readable text with offsets")
    s.add_argument("paths", nargs="+"); s.add_argument("--min", type=int, default=5)
    s.add_argument("--grep"); s.add_argument("--utf16", action="store_true"); s.add_argument("--ext", nargs="*")
    s.set_defaults(fn=cmd_strings)

    s = sub.add_parser("find", help="search for text, bytes or numbers")
    s.add_argument("paths", nargs="+"); s.add_argument("--text", nargs="*"); s.add_argument("--hex", nargs="*")
    for name in NUM_FORMATS:
        s.add_argument(f"--{name}", nargs="*")
    s.add_argument("--utf16", action="store_true"); s.add_argument("--context", type=int, default=0)
    s.add_argument("--ext", nargs="*")
    s.set_defaults(fn=cmd_find)

    s = sub.add_parser("diff", help="what changed between two files")
    s.add_argument("a"); s.add_argument("b"); s.add_argument("--max", type=int, default=50)
    s.set_defaults(fn=cmd_diff)

    s = sub.add_parser("snapshot", help="remember a folder's files")
    s.add_argument("folder"); s.add_argument("-o", "--out", default="snapshot.json")
    s.set_defaults(fn=cmd_snapshot)

    s = sub.add_parser("changed", help="files changed since a snapshot")
    s.add_argument("snapshot"); s.set_defaults(fn=cmd_changed)

    s = sub.add_parser("hexdump", help="raw bytes around an offset")
    s.add_argument("path"); s.add_argument("--offset", default="0"); s.add_argument("--length", type=int, default=256)
    s.set_defaults(fn=cmd_hexdump)

    s = sub.add_parser("stride", help="guess a table from values known to be in it")
    s.add_argument("path"); s.add_argument("values", nargs="+")
    s.add_argument("--type", default="int32", choices=NUM_FORMATS)
    s.add_argument("--max-stride", type=int, default=512); s.add_argument("--limit", type=int, default=20)
    s.set_defaults(fn=cmd_stride)

    s = sub.add_parser("records", help="print a fixed-size table")
    s.add_argument("path"); s.add_argument("--offset", required=True); s.add_argument("--stride", required=True)
    s.add_argument("--count", type=int, default=20); s.add_argument("--start", type=int, default=0)
    s.add_argument("--format", default="I I I I", help="struct codes per row: I=uint32 i=int32 f=float H=uint16 4s=4 raw bytes ...")
    s.set_defaults(fn=cmd_records)

    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
