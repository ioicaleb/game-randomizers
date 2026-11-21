#!/usr/bin/env python3
"""
Read Steam's own achievement / stat files for a game. No game files and no decompression needed.

    python3 steam_stats_peek.py UserGameStatsSchema_962130.bin                     list every achievement + stat the game defines
    python3 steam_stats_peek.py UserGameStatsSchema_962130.bin UserGameStats_<id>_962130.bin    ...and which ones YOU have unlocked

Where the files live (Steam's own folder, not the game's):
    Linux:    ~/.local/share/Steam/appcache/stats/   or   ~/.steam/steam/appcache/stats/
    Windows:  C:\\Program Files (x86)\\Steam\\appcache\\stats\\
Find them with:   find ~ -name "UserGameStats*962130*" 2>/dev/null

Both are "binary KeyValues" files (Valve's format): a tree of named values.
    0x00 name 00 ... 0x08     a sub-tree           0x01 name 00 text 00   a string
    0x02 name 00 int32        0x03 name 00 float   0x07 name 00 uint64     0x0A name 00 int64
Status: written from the format description and tested on synthetic files only.
"""
import struct, sys


def parse(data):
    """Binary KeyValues -> nested dict."""
    pos = 0

    def cstr():
        nonlocal pos
        end = data.index(b"\0", pos)
        s = data[pos:end].decode("utf-8", "replace")
        pos = end + 1
        return s

    def node():
        nonlocal pos
        out = {}
        while pos < len(data):
            t = data[pos]; pos += 1
            if t == 0x08:
                return out
            key = cstr()
            if t == 0x00:
                out[key] = node()
            elif t == 0x01:
                out[key] = cstr()
            elif t == 0x02 or t == 0x04 or t == 0x06:
                out[key] = struct.unpack_from("<i", data, pos)[0]; pos += 4
            elif t == 0x03:
                out[key] = struct.unpack_from("<f", data, pos)[0]; pos += 4
            elif t == 0x07:
                out[key] = struct.unpack_from("<Q", data, pos)[0]; pos += 8
            elif t == 0x0A:
                out[key] = struct.unpack_from("<q", data, pos)[0]; pos += 8
            elif t == 0x05:                                   # wide string
                end = pos
                while data[end:end + 2] != b"\0\0":
                    end += 2
                out[key] = data[pos:end].decode("utf-16-le"); pos = end + 2
            else:
                raise ValueError(f"unknown KeyValues type 0x{t:02x} at {pos - 1}")
        return out

    return node()


def english(d):
    """Pick an English text out of a display dict ({'english': ..}) or return it as is."""
    if isinstance(d, dict):
        return d.get("english") or next(iter(d.values()), "")
    return d or ""


def achievements(schema):
    """Walk the schema: every stat entry has an 'id' and maybe 'bits' (achievements packed in a bit field)."""
    found, stats = [], []

    def walk(d, path=()):
        if not isinstance(d, dict):
            return
        bits = d.get("bits")
        if isinstance(bits, dict) and "id" in d or isinstance(bits, dict) and path:
            for bit, ach in bits.items():
                if isinstance(ach, dict) and "name" in ach:
                    disp = ach.get("display", {})
                    found.append({"stat": d.get("name") or (path[-1] if path else "?"), "stat_id": str(path[-1]) if path else "?",
                                  "bit": int(bit) if str(bit).isdigit() else bit, "name": ach["name"],
                                  "title": english(disp.get("name")) if isinstance(disp, dict) else "",
                                  "desc": english(disp.get("desc")) if isinstance(disp, dict) else "",
                                  "hidden": str(disp.get("hidden", "0")) if isinstance(disp, dict) else "0"})
        elif "name" in d and "type" in d and not isinstance(bits, dict):
            stats.append((path[-1] if path else "?", d.get("name"), d.get("type")))
        for k, v in d.items():
            walk(v, path + (k,))

    walk(schema)
    return found, stats


def unlocked(stats_file):
    """From the user's stats file: {stat id: (bitmask, {bit: unix time})}."""
    res = {}
    cache = stats_file.get("cache", stats_file)
    for sid, entry in cache.items():
        if isinstance(entry, dict) and "data" in entry:
            times = entry.get("AchievementTimes", {})
            res[str(sid)] = (int(entry["data"]) & 0xFFFFFFFF,
                             {int(b): t for b, t in times.items() if str(b).isdigit()} if isinstance(times, dict) else {})
    return res


def main(schema_path, stats_path=None):
    schema = parse(open(schema_path, "rb").read())
    achs, stats = achievements(schema)
    mine = unlocked(parse(open(stats_path, "rb").read())) if stats_path else {}
    print(f"{len(achs)} achievements and {len(stats)} plain stats defined")
    done = 0
    for a in sorted(achs, key=lambda a: (a["stat_id"], a["bit"] if isinstance(a["bit"], int) else 0)):
        mask, times = mine.get(a["stat_id"], (0, {}))
        got = isinstance(a["bit"], int) and (mask >> a["bit"]) & 1
        done += bool(got)
        mark = "[x]" if got else "[ ]"
        when = f"  @{times[a['bit']]}" if got and a["bit"] in times else ""
        print(f" {mark} {a['name']:34} {a['title'][:34]:34} {a['desc'][:70]}{when}")
    if stats_path:
        print(f"\n{done} of {len(achs)} unlocked")
    if stats:
        print("\nplain stats (counters):")
        for sid, name, typ in stats[:40]:
            print(f"   id {sid:>4}  {name}  (type {typ})")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__); sys.exit(1)
    main(*sys.argv[1:3])