#!/usr/bin/env python3
"""ReTHAWed script archive tools (research). Standard library only; reads the player's own game files.

    python3 thaw_qb.py list GAME_DIR [FILTER]          list script files in data/mod/qb.pak.wpc
    python3 thaw_qb.py dis GAME_DIR PATH                disassemble one script file (path as listed)
    python3 thaw_qb.py grep GAME_DIR TEXT...            print script lines containing any TEXT

Formats (see ../DESIGN.md, "Own script code runs"):
  archive   qb.pak.wpc is a table of 0xC0-byte entries: u32 type key, u32 offset, u32 size, u32 key of the path
            without ".wpc", u32 0, u32 key of the full path, u32 0, u32 flags, path at +0x20. A file's data starts at
            entry position + offset - size of qb.pak.wpc, inside qb.pab.wpc.
  file      28-byte header (u32 0, u32 file size, 20 fixed bytes), then items: u32 type (0x00070400 script,
            0x000A0400 struct), u32 name key, u32 file key, u32 data offset, u32 next.
  script    0xBABEFACE, u32 uncompressed size, u32 stored size, body (LZSS when the sizes differ), padded to 4.
  keys      bitwise NOT of CRC-32 over the lower-case name.

Names are recovered by hashing every string found in the game's own executables and scripts, so no name list is
shipped.
"""
import os
import re
import struct
import sys
import zlib

SCRIPT, STRUCT = 0x07, 0x0A
MAGIC = b"\xce\xfa\xbe\xba"
HEADER_FIXED = bytes.fromhex("1c0802041004080c0c0802041402040c10100c00")


def qb_key(name: str) -> int:
    return (zlib.crc32(name.lower().encode("latin1")) ^ 0xFFFFFFFF) & 0xFFFFFFFF


def lzss(data: bytes, size: int) -> bytes:
    """4096-byte window, filled with spaces, writing from 4078 (the window fill matters: zeros corrupt bodies)."""
    window = bytearray(b" " * 4096)
    r, out, i, flags = 4078, bytearray(), 0, 0
    while i < len(data) and len(out) < size:
        flags >>= 1
        if not flags & 0x100:
            flags = data[i] | 0xFF00
            i += 1
        if i >= len(data):
            break
        if flags & 1:
            c = data[i]
            i += 1
            out.append(c)
            window[r] = c
            r = (r + 1) & 4095
        else:
            if i + 1 >= len(data):
                break
            pos, n = data[i] | ((data[i + 1] & 0xF0) << 4), (data[i + 1] & 15) + 3
            i += 2
            for k in range(n):
                c = window[(pos + k) & 4095]
                out.append(c)
                window[r] = c
                r = (r + 1) & 4095
    return bytes(out)


class Archive:
    def __init__(self, game_dir: str) -> None:
        mod = os.path.join(game_dir, "data", "mod")
        with open(os.path.join(mod, "qb.pak.wpc"), "rb") as f:
            self.pak = f.read()
        with open(os.path.join(mod, "qb.pab.wpc"), "rb") as f:
            self.pab = f.read()
        self.entries: dict[str, tuple[int, int]] = {}
        i = 0
        while i + 0xC0 <= len(self.pak) and self.pak[i + 0x20]:
            _, off, size = struct.unpack_from("<III", self.pak, i)
            path = self.pak[i + 0x20:i + 0xC0].split(b"\0")[0].decode("latin1")
            self.entries[path] = (i + off - len(self.pak), size)
            i += 0xC0

    def read(self, path: str) -> bytes:
        start, size = self.entries[path]
        return self.pab[start:start + size]


def items(data: bytes) -> list[tuple[int, int, bytes]]:
    """(kind, name key, script body or raw item bytes) for each item in a script file."""
    out: list[tuple[int, int, bytes]] = []
    file_key = struct.unpack_from("<I", data, 36)[0]
    p = 28
    while p + 20 <= len(data):
        typ, key, fkey, ptr, _ = struct.unpack_from("<5I", data, p)
        if fkey != file_key:
            break
        kind = (typ >> 16) & 0xFF
        if kind == SCRIPT and data[ptr:ptr + 4] == MAGIC:
            size, stored = struct.unpack_from("<II", data, ptr + 4)
            body = data[ptr + 12:ptr + 12 + stored]
            out.append((kind, key, body if size == stored else lzss(body, size)))
            p = (ptr + 12 + stored + 3) & ~3
        else:
            q = p + 20
            while q + 20 <= len(data) and struct.unpack_from("<I", data, q + 8)[0] != file_key:
                q += 4
            out.append((kind, key, data[p:q]))
            p = q
    return out


SIMPLE = {1: "\n", 3: "{", 4: "}", 5: "[", 6: "]", 7: "=", 8: ".", 9: ",", 0xA: "-", 0xB: "+", 0xC: "/", 0xD: "*",
          0xE: "(", 0xF: ")", 0x11: "==", 0x12: "<", 0x13: "<=", 0x14: ">", 0x15: ">=", 0x20: "begin",
          0x21: "repeat", 0x22: "break", 0x24: "endscript", 0x25: "if", 0x26: "else", 0x27: "elseif", 0x28: "endif",
          0x29: "return", 0x2C: "<...>", 0x2D: "<", 0x31: "@", 0x32: "or", 0x33: "and", 0x34: "xor", 0x35: "<<",
          0x36: ">>", 0x39: "not", 0x3C: "switch", 0x3D: "endswitch", 0x3E: "case", 0x3F: "default", 0x42: ":",
          0x4D: "!="}


def disassemble(body: bytes, names: dict[int, str]) -> str:
    """Readable text for a script body. Unknown tokens show as <?xx>; inline structs are not decoded yet."""
    def nm(k: int) -> str:
        return names.get(k, f"#{k:08x}")

    out, i = [], 0
    while i < len(body):
        t = body[i]
        i += 1
        try:
            if t in SIMPLE:
                out.append(SIMPLE[t])
            elif t == 2:
                out.append("\n")
                i += 4
            elif t == 0x16:
                out.append(nm(struct.unpack_from("<I", body, i)[0]))
                i += 4
            elif t == 0x17:
                out.append(str(struct.unpack_from("<i", body, i)[0]))
                i += 4
            elif t == 0x1A:
                out.append(f"{struct.unpack_from('<f', body, i)[0]:g}")
                i += 4
            elif t in (0x1B, 0x1C):
                n = struct.unpack_from("<I", body, i)[0]
                out.append(repr(body[i + 4:i + 3 + n].decode("latin1")))
                i += 4 + n
            elif t == 0x1E:
                out.append("(%g, %g, %g)" % struct.unpack_from("<3f", body, i))
                i += 12
            elif t == 0x1F:
                out.append("(%g, %g)" % struct.unpack_from("<2f", body, i))
                i += 8
            elif t in (0x47, 0x48, 0x49):
                out.append({0x47: "if", 0x48: "else", 0x49: "jump"}[t] + f"[{struct.unpack_from('<H', body, i)[0]}]")
                i += 2
            elif t == 0x4A:
                n = struct.unpack_from("<H", body, i)[0]
                out.append(f"<struct {n} bytes>")
                i += 2 + n
            else:
                out.append(f"<?{t:02x}>")
        except struct.error:
            out.append("<truncated>")
            break
    return " ".join(out).replace(" \n ", "\n    ")


def name_table(game_dir: str, archive: Archive) -> dict[int, str]:
    words: set[str] = set(archive.entries)
    blobs = [archive.pab]
    for exe in ("reTHAWed.exe", "rthw.dll", "THAW.exe"):
        try:
            with open(os.path.join(game_dir, exe), "rb") as f:
                blobs.append(f.read())
        except OSError:
            pass
    for blob in blobs:
        for m in re.finditer(rb"[A-Za-z_][A-Za-z0-9_\\./ -]{2,80}", blob):
            s = m.group().decode("latin1")
            words.add(s)
            words.update(t for t in re.split(r"[^A-Za-z0-9_]", s) if len(t) >= 2)
    names: dict[int, str] = {}
    for w in words:
        names.setdefault(qb_key(w), w)
    return names


def main() -> None:
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    cmd, game = sys.argv[1], sys.argv[2]
    arc = Archive(game)
    if cmd == "list":
        for path in arc.entries:
            if len(sys.argv) < 4 or sys.argv[3].lower() in path.lower():
                print(path)
        return
    names = name_table(game, arc)
    if cmd == "dis":
        for kind, key, data in items(arc.read(sys.argv[3])):
            if kind == SCRIPT:
                print(f"script {names.get(key, f'#{key:08x}')}\n    {disassemble(data, names)}\n")
            else:
                print(f"item {kind:#x} {names.get(key, f'#{key:08x}')}")
    elif cmd == "grep":
        for path in arc.entries:
            try:
                found = items(arc.read(path))
            except struct.error:
                print(f"{path} | could not be read", file=sys.stderr)
                continue
            for kind, key, data in found:
                if kind != SCRIPT:
                    continue
                for line in disassemble(data, names).split("\n"):
                    if any(t in line for t in sys.argv[3:]):
                        print(f"{path} | {names.get(key, f'#{key:08x}')} | {line.strip()[:200]}")
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
