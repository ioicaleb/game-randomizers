"""Read files from a Need for Speed Underground 2 (GameCube, GUGE69) disc image.

    python3 nfsu2_disc.py DISC.iso list                  # files in the disc's own file table
    python3 nfsu2_disc.py DISC.iso get NAME [NAME...]    # extract game files, e.g. "GLOBAL\\GLOBALB.BUN"

Game data lives in NFSUNDER/ZZDATA0-3.BIN, indexed by NFSUNDER/ZDIR.BIN: 24-byte entries of
(name hash, data file, sector in that file, sector overall, size, checksum). The hash is the game's
bStringHash (h = h * 33 + c, starting at 0xFFFFFFFF) of the upper-case path. Works with plain and NKit images.
"""

import struct
import sys

SECTOR = 2048


def disc_files(f):
    f.seek(0x424)
    fst_off, fst_size = struct.unpack(">II", f.read(8))
    f.seek(fst_off)
    fst = f.read(fst_size)
    count = struct.unpack(">I", fst[8:12])[0]
    strings = fst[count * 12:]
    out, dirs = {}, [(count, "")]
    for i in range(1, count):
        while dirs and i >= dirs[-1][0]:
            dirs.pop()
        flag = fst[i * 12]
        name_off = struct.unpack(">I", b"\0" + fst[i * 12 + 1:i * 12 + 4])[0]
        a, b = struct.unpack(">II", fst[i * 12 + 4:i * 12 + 12])
        name = strings[name_off:strings.index(b"\0", name_off)].decode("latin-1")
        path = (dirs[-1][1] if dirs else "") + "/" + name
        if flag:
            dirs.append((b, path))
        else:
            out[path] = (a, b)
    return out


def string_hash(text):
    h = 0xFFFFFFFF
    for c in text.upper().encode("latin-1"):
        h = (h * 33 + c) & 0xFFFFFFFF
    return h


class Disc:
    def __init__(self, path):
        self.f = open(path, "rb")
        self.files = disc_files(self.f)
        self.bins = [self.files[f"/NFSUNDER/ZZDATA{i}.BIN"][0] for i in range(4)]
        off, size = self.files["/NFSUNDER/ZDIR.BIN"]
        self.f.seek(off)
        z = self.f.read(size)
        self.index = {}
        for i in range(len(z) // 24):
            h, b, sector, _all, size, _crc = struct.unpack("<IIIIII", z[i * 24:i * 24 + 24])
            self.index[h] = (b, sector, size)

    def read(self, name):
        b, sector, size = self.index[string_hash(name)]
        self.f.seek(self.bins[b] + sector * SECTOR)
        return self.f.read(size)


def main():
    if len(sys.argv) < 3:
        sys.exit(__doc__)
    disc = Disc(sys.argv[1])
    if sys.argv[2] == "list":
        for path, (off, size) in sorted(disc.files.items()):
            print(f"{size:>10}  {path}")
        print(len(disc.index), "game files in ZDIR")
    elif sys.argv[2] == "get":
        for name in sys.argv[3:]:
            data = disc.read(name)
            out = name.replace("\\", "_").replace("/", "_")
            open(out, "wb").write(data)
            print(f"{name}: {len(data)} bytes -> {out}")


if __name__ == "__main__":
    main()
