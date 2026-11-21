#!/usr/bin/env python3
"""
Look inside an Unreal Engine save file ("GVAS", the format Grounded and many UE games use) WITHOUT needing to know its layout.

    python3 ue_save_peek.py first_save.csav
    python3 ue_save_peek.py tree_lab_save.csav
    python3 ue_save_peek.py first_save.csav 50
    python3 ue_save_peek.py tree_lab_save.csav 50              
    python3 ue_save_peek.py first_save.csav tree_lab_save.csav     
    python3 ue_save_peek.py --dump first_save.csav out.bin
    python3 ue_save_peek.py --dump tree_lab_save.csav out.bin   
    summary: header, scalar values, the names/strings stored in it
    ...showing 50 rows per section instead of 25
    what CHANGED between two saves (this finds progress flags)
    write the UNPACKED bytes to a file

How it works: a GVAS file stores everything as length-prefixed strings ("FStrings": int32 length, text, NUL) and
typed properties ("IntProperty", "BoolProperty", ...). Rather than fully parsing nested structures (which breaks on any
game-specific type), this tool scans for those patterns directly. It therefore works on any UE save, but it shows
property NAMES and VALUES, not the tree they sit in.

Also understands the '.csav' container ([u32 uncompressed][u32 compressed][data], repeated) and names its compression.
Status: written from the GVAS format description; checked on synthetic files only. If your save is compressed or
encrypted, the tool says so and shows what it saw, so we know what to do next.
"""
import collections, gzip, re, struct, sys, zlib

SCALARS = {
    "IntProperty": ("<i", 4), "UInt32Property": ("<I", 4), "Int64Property": ("<q", 8), "UInt64Property": ("<Q", 8),
    "FloatProperty": ("<f", 4), "DoubleProperty": ("<d", 8), "Int16Property": ("<h", 2), "UInt16Property": ("<H", 2),
}


COMPRESSION_NAMES = {5: "Selkie?", 6: "Kraken", 10: "Mermaid", 11: "Bitknit?", 12: "Leviathan"}


def sniff(b):
    """Guess the compression of a block from its first bytes."""
    if b[:2] in (b"\x78\x9c", b"\x78\x01", b"\x78\xda", b"\x78\x5e"):
        return "zlib"
    if b[:2] == b"\x1f\x8b":
        return "gzip"
    if b[:4] == b"\x04\x22\x4d\x18":
        return "lz4-frame"
    if b[:4] == b"\x28\xb5\x2f\xfd":
        return "zstd"
    if len(b) >= 2 and (b[0] & 0x0F) == 0x0C and (b[1] & 0x7F) in COMPRESSION_NAMES:
        return f"oodle-style block ({COMPRESSION_NAMES[b[1] & 0x7F]})"
    return "unknown"


def chunk_table(data):
    """The '.csav' container: repeated [u32 uncompressed size][u32 compressed size][compressed bytes]."""
    pos, out = 0, []
    while pos + 8 <= len(data):
        u, c = struct.unpack_from("<II", data, pos)
        if c == 0 or u == 0 or u > 256 * 1024 * 1024 or pos + 8 + c > len(data):
            break
        out.append((pos, u, c, sniff(data[pos + 8: pos + 8 + 16])))
        pos += 8 + c
    return out, pos == len(data)


def lz4_block_decompress(src, expected):
    """Decode one raw LZ4 block. Returns bytes of length `expected`, or None if the data is not a valid LZ4 block."""
    out = bytearray()
    i, n = 0, len(src)
    try:
        while i < n:
            token = src[i]; i += 1
            lit = token >> 4
            if lit == 15:
                while True:
                    b = src[i]; i += 1; lit += b
                    if b != 255: break
            out += src[i:i + lit]; i += lit
            if i >= n:                                   # the last sequence has literals only
                break
            offset = src[i] | (src[i + 1] << 8); i += 2
            if offset == 0 or offset > len(out):
                return None
            ml = token & 15
            if ml == 15:
                while True:
                    b = src[i]; i += 1; ml += b
                    if b != 255: break
            ml += 4
            start = len(out) - offset
            for k in range(ml):                          # byte by byte: matches may overlap their own output
                out.append(out[start + k])
            if len(out) > expected:
                return None
    except IndexError:
        return None
    return bytes(out) if len(out) == expected else None


def load(path):
    data = open(path, "rb").read()
    note = ""
    if data[:4] == b"GVAS":
        return data, note
    chunks, whole = chunk_table(data)
    if chunks and whole:                                         # a clean container: try to unpack it
        kinds = {c[3] for c in chunks}
        if kinds <= {"zlib"}:
            out = b"".join(zlib.decompress(data[p + 8: p + 8 + c]) for p, u, c, _ in chunks)
            return out, f"(container with {len(chunks)} zlib chunk(s), unpacked)"
        if "zlib" not in kinds:                                  # try LZ4 blocks (needs the exact promised size)
            parts = [lz4_block_decompress(data[p + 8: p + 8 + c], u) for p, u, c, _ in chunks]
            if all(x is not None for x in parts):
                return b"".join(parts), f"(container with {len(chunks)} LZ4 block chunk(s), unpacked)"
        total_u = sum(c[1] for c in chunks)
        note = (f"CONTAINER: {len(chunks)} chunk(s), {total_u:,} bytes once unpacked, compression: {', '.join(sorted(kinds))}. "
                f"This tool cannot unpack that; showing readable text found in the raw file instead.")
        return data, note
    for name, fn in (("zlib", zlib.decompress), ("gzip", gzip.decompress)):
        for off in (0, 4, 8, 12, 16, 24):
            try:
                out = fn(data[off:])
                if out[:4] == b"GVAS":
                    return out, f"(was {name}-compressed, offset {off})"
            except Exception:
                pass
    return data, f"NOT a plain GVAS file. First bytes: {data[:16].hex(' ')}. Scanning for strings anyway."


def raw_strings(data, minimum=8):
    """Readable ASCII / UTF-16 text anywhere in the bytes (works even when the structure is unknown)."""
    found = collections.Counter()
    for m in re.finditer(rb"[ -~]{%d,}" % minimum, data):
        found[m.group().decode("ascii")] += 1
    for m in re.finditer(rb"(?:[ -~]\x00){%d,}" % minimum, data):
        found[m.group().decode("utf-16-le")] += 1
    return found


def fstring_at(data, pos):
    """Read an FString at pos -> (text, next position) or None."""
    if pos + 4 > len(data):
        return None
    n = struct.unpack_from("<i", data, pos)[0]
    if 2 <= n <= 300:                                           # UTF-8 / Latin-1, includes the NUL
        raw = data[pos + 4: pos + 4 + n]
        if len(raw) == n and raw[-1] == 0 and all(32 <= b < 127 for b in raw[:-1]):
            return raw[:-1].decode("ascii"), pos + 4 + n
    elif -300 <= n <= -2:                                       # UTF-16
        m = -n
        raw = data[pos + 4: pos + 4 + 2 * m]
        if len(raw) == 2 * m and raw[-2:] == b"\0\0":
            try:
                text = raw[:-2].decode("utf-16-le")
                if text.isprintable():
                    return text, pos + 4 + 2 * m
            except UnicodeDecodeError:
                pass
    return None


def scan(data):
    """Returns (typed scalar properties, all strings). Walks the file once looking for 'Name' + 'XProperty'."""
    props, strings = [], collections.Counter()
    pos = 0
    while pos < len(data) - 8:
        hit = fstring_at(data, pos)
        if hit is None:
            pos += 1
            continue
        text, nxt = hit
        strings[text] += 1
        if text.endswith("Property"):                            # 'text' is a TYPE; the name is the string before it
            pass
        # Is the string AFTER this one a property type? Then this one is a property name.
        typ = fstring_at(data, nxt)
        if typ and typ[0].endswith("Property"):
            t, after = typ
            strings[t] += 0
            size = struct.unpack_from("<q", data, after)[0] if after + 8 <= len(data) else -1
            body = after + 8
            try:
                if t == "BoolProperty":
                    props.append((text, t, bool(data[body])))
                elif t in SCALARS and size == SCALARS[t][1]:
                    fmt, width = SCALARS[t]
                    props.append((text, t, struct.unpack_from(fmt, data, body + 1)[0]))
                elif t in ("StrProperty", "NameProperty") and size > 0:
                    v = fstring_at(data, body + 1)
                    if v:
                        props.append((text, t, v[0]))
                elif t == "EnumProperty":
                    e = fstring_at(data, body)
                    v = fstring_at(data, e[1] + 1) if e else None
                    if v:
                        props.append((text, t, v[0]))
            except (struct.error, IndexError):
                pass
            pos = nxt
            continue
        pos = nxt
    return props, strings


def header(data):
    if data[:4] != b"GVAS":
        return "no GVAS header"
    sg, pkg = struct.unpack_from("<ii", data, 4)
    return f"GVAS save-game version {sg}, package version {pkg}"


def section(title, rows, limit):
    print(f"\n--- {title} ({len(rows)}) ---")
    for r in rows[:limit]:
        print("  ", r)
    if len(rows) > limit:
        print(f"   ... {len(rows) - limit} more (add a bigger number to the command to see them)")


def summary(path, limit):
    data, note = load(path)
    props, strings = scan(data)
    print(f"{path}: {len(data):,} bytes. {header(data)} {note}")
    chunks, whole = chunk_table(open(path, "rb").read())
    if chunks:
        section("container chunks (offset, uncompressed, compressed, looks like)",
                [f"@{p:<9} {u:>10,} {c:>10,}   {k}" for p, u, c, k in chunks], limit)
        print(f"   chunks cover the whole file: {whole}")
    rs = raw_strings(data)
    if rs and not props:
        section("readable text found in the raw file", [f"{t[:90]}  x{c}" for t, c in rs.most_common()], limit)
    section("scalar properties (name, type, value)", [f"{n:46} {t:16} {v}" for n, t, v in props], limit)
    common = [s for s, c in strings.most_common() if c > 0 and not s.endswith("Property")]
    section("most frequent names / strings", [f"{s:60} x{strings[s]}" for s in common], limit)
    prefixes = collections.Counter(re.split(r"[_.]", s)[0] for s in common if len(s) > 3)
    section("string families (shared prefix)", [f"{p:30} {c}" for p, c in prefixes.most_common()], limit)


def diff(a, b, limit):
    da, na = load(a); db, nb = load(b)
    pa, sa = scan(da); pb, sb = scan(db)
    print(f"{a}: {len(da):,} bytes  ->  {b}: {len(db):,} bytes   ({len(db) - len(da):+,})")
    ca, cb = collections.Counter((n, t, str(v)) for n, t, v in pa), collections.Counter((n, t, str(v)) for n, t, v in pb)
    changed = []
    names_a = collections.defaultdict(list); names_b = collections.defaultdict(list)
    for (n, t, v) in ca.elements(): names_a[(n, t)].append(v)
    for (n, t, v) in cb.elements(): names_b[(n, t)].append(v)
    for key in sorted(set(names_a) | set(names_b)):
        va, vb = sorted(names_a.get(key, [])), sorted(names_b.get(key, []))
        if va != vb:
            changed.append(f"{key[0]:46} {key[1]:16} {va[:4]} -> {vb[:4]}")
    section("scalar properties that changed", changed, limit)
    if not pa and not pb:                                          # unknown container: compare the readable text instead
        sa, sb = raw_strings(da), raw_strings(db)
    added = [f"{s}  (x{sb[s] - sa.get(s, 0)})" for s in sorted(sb) if sb[s] > sa.get(s, 0) and not s.endswith("Property")]
    removed = [f"{s}  (x{sa[s] - sb.get(s, 0)})" for s in sorted(sa) if sa[s] > sb.get(s, 0) and not s.endswith("Property")]
    section("names / strings that APPEARED", added, limit)
    section("names / strings that DISAPPEARED", removed, limit)


if __name__ == "__main__":
    args = sys.argv[1:]
    if args and args[0] == "--dump" and len(args) == 3:             # --dump in.csav out.bin
        unpacked, why = load(args[1])
        open(args[2], "wb").write(unpacked)
        print(f"wrote {len(unpacked):,} bytes to {args[2]} {why}")
        sys.exit(0)
    limit = 25
    if args and args[-1].isdigit():
        limit = int(args.pop())
    if len(args) == 1:
        summary(args[0], limit)
    elif len(args) == 2:
        diff(args[0], args[1], limit)
    else:
        print(__doc__)