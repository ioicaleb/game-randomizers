"""Enhancement installer for Sid Meier's Pirates! (2004, Steam app 3920).

Uses only the Python standard library. Every change can be undone with the "uninstall" command.

Features:
- no-numpad: letter keys for duels, dancing, land battles and sneaking, laid out like a numpad
  (QWE / ASD / ZXC), and on-screen key guides relabelled from the player's own game files.
- resolution: sets the game's window size. 4:3 sizes keep the 800x600 interface whole and the mouse aligned.
- wine-desktop (Linux/Proton): runs the game inside a Wine virtual desktop of the same size, which avoids the
  "Initialization Error" when a monitor does not offer that display mode.

The game's own art is never shipped. Key guides are rebuilt from the archives already on the player's machine.
"""

import argparse
import json
import os
import platform
import re
import shutil
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from glyphs import GLYPHS  # noqa: E402

APP_ID = "3920"
GAME_FOLDER = "Sid Meier's Pirates!"
STATE_DIR = "PiratesEnhance"
EXE_NAME = "Pirates!.exe"
PREFIX = None  # set by --prefix

# Numpad position -> letter, used for every mode that moves in eight directions.
GRID = {"7": "q", "8": "w", "9": "e", "4": "a", "5": "s", "6": "d", "1": "z", "2": "x", "3": "c"}

NO_NUMPAD_KEYS = {
    "Duel": {
        "Chop_Num7": "q", "Jump_NUm8": "w", "Thrust_Num4": "a", "Parry_Num5": "s", "Taunt_Num6": "d",
        "Slash_Num1": "z", "Duck_Num2": "x",
    },
    "Dance": {
        "Forward_Num8": "w", "Left_Num4": "a", "Right_Num6": "d", "Back_Num2": "x",
        "CircleRight_Num1": "z", "CircleLeft_Num3": "c",
    },
    "Fight": {
        "UpLeft_Num7": "q", "Forward_Num8": "w", "UpRight_Num9": "e", "Left_Num4": "a", "Right_Num6": "d",
        "DownLeft_Num1": "z", "Back_Num2": "x", "DownRight_Num3": "c",
    },
    "Sneak": {"Forward_Num8": "w", "Left_Num4": "a", "Right_Num6": "d", "Back_Num2": "x"},
}

# Label for each numpad digit on each panel. None erases the digit. Digits not listed are left alone,
# because their key has not been confirmed without a numpad.
PANELS = {
    "keypad_duel.tga": {"7": "Q", "8": "W", "9": None, "4": "A", "5": "S", "6": "D", "1": "Z", "2": "X", "3": None},
    "keypad_dance.tga": {"7": None, "8": "W", "9": None, "4": "A", "5": None, "6": "D", "1": "Z", "2": "X", "3": "C"},
    "keypad_landbattle_a.tga": {
        "7": "Q", "8": "W", "9": "E", "4": "A", "5": "F", "6": "D", "1": "Z", "2": "X", "3": "C",
    },
    "keypad_landbattle_b.tga": {
        "7": "Q", "8": "W", "9": "E", "4": "A", "5": None, "6": "D", "1": "Z", "2": "X", "3": "C",
    },
    "keypad_shipbattles.tga": {
        "7": "C", "8": "UP", "9": "V", "4": "LEFT", "5": "SPACE", "6": "RIGHT", "1": "G", "2": "DOWN", "3": "R",
    },
    "keypad_nav.tga": {"8": "UP", "9": "V", "4": "LEFT", "5": "A", "6": "RIGHT", "2": "DOWN"},
}

# Approximate digit centres in a 256x256 panel, top-down. The real centre is found near each one.
DIGIT_POS = {
    "7": (40, 53), "8": (111, 53), "9": (175, 53),
    "4": (40, 120), "5": (111, 120), "6": (175, 120),
    "1": (40, 186), "2": (111, 186), "3": (175, 186),
}
FILL = (246, 205, 84)
EDGE = (45, 25, 5)


# ---------------------------------------------------------------- locating the game


def steam_roots():
    home = os.path.expanduser("~")
    if os.name == "nt":
        roots = [os.path.join(os.environ.get(v, ""), "Steam") for v in ("ProgramFiles(x86)", "ProgramFiles")]
    else:
        roots = [
            os.path.join(home, ".local/share/Steam"),
            os.path.join(home, ".steam/steam"),
            os.path.join(home, ".var/app/com.valvesoftware.Steam/.local/share/Steam"),
            os.path.join(home, "Library/Application Support/Steam"),
        ]
    return [r for r in roots if os.path.isdir(r)]


def steam_libraries():
    libs = []
    for root in steam_roots():
        libs.append(root)
        vdf = os.path.join(root, "steamapps", "libraryfolders.vdf")
        if os.path.isfile(vdf):
            with open(vdf, encoding="utf-8", errors="replace") as f:
                for m in re.finditer(r'"path"\s+"([^"]+)"', f.read()):
                    libs.append(m.group(1).replace("\\\\", "\\"))
    seen, out = set(), []
    for lib in libs:
        key = os.path.realpath(lib)
        if key not in seen and os.path.isdir(lib):
            seen.add(key)
            out.append(lib)
    return out


def find_game(arg):
    if arg:
        return arg
    for lib in steam_libraries():
        path = os.path.join(lib, "steamapps", "common", GAME_FOLDER)
        if os.path.isfile(os.path.join(path, EXE_NAME)):
            return path
    raise SystemExit("Could not find the game. Pass --game with the folder that holds Pirates!.exe.")


def find_prefix(game, arg=None):
    """The Proton prefix that belongs to the game's Steam library, or None on Windows."""
    if arg:
        return arg
    if os.name == "nt":
        return None
    lib = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(game))))
    pfx = os.path.join(lib, "steamapps", "compatdata", APP_ID, "pfx")
    return pfx if os.path.isdir(pfx) else None


def find_config(arg, game):
    if arg:
        return arg
    if os.name == "nt":
        docs = os.path.join(os.environ.get("USERPROFILE", os.path.expanduser("~")), "Documents")
    else:
        pfx = find_prefix(game, PREFIX)
        if not pfx:
            raise SystemExit("Could not find the Proton prefix. Pass --config with the game's settings folder.")
        docs = os.path.join(pfx, "drive_c", "users", "steamuser", "Documents")
    path = os.path.join(docs, "My Games", GAME_FOLDER)
    if not os.path.isfile(os.path.join(path, "Config.ini")):
        raise SystemExit("Run the game once first so it creates its settings, or pass --config.")
    return path


def game_running():
    if os.name == "nt":
        out = os.popen("tasklist").read()
        return EXE_NAME.lower() in out.lower()
    for pid in os.listdir("/proc"):
        if pid.isdigit():
            try:
                with open(f"/proc/{pid}/comm", encoding="utf-8", errors="replace") as f:
                    if f.read().strip() == EXE_NAME[:15]:
                        return True
            except OSError:
                pass
    return False


# ---------------------------------------------------------------- game archives


def fpk_index(assets):
    index = {}
    for name in sorted(os.listdir(assets)):
        if not name.lower().endswith(".fpk"):
            continue
        path = os.path.join(assets, name)
        with open(path, "rb") as f:
            _version, count = struct.unpack("<II", f.read(8))
            for _ in range(count):
                length = struct.unpack("<I", f.read(4))[0]
                entry = bytes(c - 1 for c in f.read(length)).decode("latin-1")
                f.read((4 - length % 4) % 4)
                _stamp, size, offset = struct.unpack("<QII", f.read(16))
                index.setdefault(entry.lower(), (path, offset, size))
    return index


def read_packed(index, name):
    path, offset, size = index[name]
    with open(path, "rb") as f:
        f.seek(offset)
        return f.read(size)


# ---------------------------------------------------------------- panel images


class Tga:
    """Uncompressed 32-bit TGA, kept in top-down RGBA order while editing."""

    def __init__(self, data):
        if data[2] != 2 or data[16] != 32:
            raise ValueError("unsupported TGA")
        self.head = data[:18 + data[0]]
        self.w, self.h = struct.unpack("<HH", data[12:16])
        size = self.w * self.h * 4
        raw = data[len(self.head):len(self.head) + size]
        self.tail = data[len(self.head) + size:]
        self.bottom_up = not data[17] & 0x20
        rows = [raw[y * self.w * 4:(y + 1) * self.w * 4] for y in range(self.h)]
        if self.bottom_up:
            rows.reverse()
        self.px = bytearray()
        for row in rows:
            for i in range(0, len(row), 4):
                b, g, r, a = row[i:i + 4]
                self.px += bytes((r, g, b, a))

    def get(self, x, y):
        i = (y * self.w + x) * 4
        return tuple(self.px[i:i + 4])

    def put(self, x, y, c):
        i = (y * self.w + x) * 4
        self.px[i:i + 4] = bytes(c)

    def to_bytes(self):
        rows = []
        for y in range(self.h):
            row = bytearray()
            for i in range(y * self.w * 4, (y + 1) * self.w * 4, 4):
                r, g, b, a = self.px[i:i + 4]
                row += bytes((b, g, r, a))
            rows.append(bytes(row))
        if self.bottom_up:
            rows.reverse()
        return bytes(self.head) + b"".join(rows) + bytes(self.tail)


def is_digit_gold(c):
    r, g, b, a = c
    return a > 40 and r > 105 and g > 75 and r >= g and r - b > 45 and g - b > 18


def find_digit(img, cx, cy):
    pts = [(x, y) for x in range(cx - 14, cx + 14) for y in range(cy - 15, cy + 15)
           if 0 <= x < img.w and 0 <= y < img.h and is_digit_gold(img.get(x, y))]
    if not pts:
        return None
    return pts


def erase(img, pts, shadow):
    """Remove a digit, and its drop shadow when the cell will be empty, filling from the pixels around it."""
    hole = set()
    for x, y in pts:
        for dx in range(-1, 4):
            for dy in range(-1, 4):
                if 0 <= x + dx < img.w and 0 <= y + dy < img.h:
                    hole.add((x + dx, y + dy))
    # The drop shadow is dark and partly transparent, and spreads further than the digit. A new label covers it,
    # so it is only cleared from cells left empty; clearing it elsewhere would dull nearby icons.
    x0, x1 = min(p[0] for p in pts) - 2, max(p[0] for p in pts) + 7
    y0, y1 = min(p[1] for p in pts) - 2, max(p[1] for p in pts) + 7
    for x in range(max(x0, 0), min(x1, img.w) if shadow else 0):
        for y in range(max(y0, 0), min(y1, img.h)):
            r, g, b, a = img.get(x, y)
            if 0 < a < 235 and r + g + b < 240:
                hole.add((x, y))
    while hole:
        done = {}
        for x, y in hole:
            near = [img.get(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))
                    if (x + dx, y + dy) not in hole and 0 <= x + dx < img.w and 0 <= y + dy < img.h]
            if near:
                done[(x, y)] = tuple(sum(c[i] for c in near) // len(near) for i in range(4))
        if not done:
            break
        for p, c in done.items():
            img.put(*p, c)
        hole -= set(done)


def blend(img, x, y, rgb, alpha):
    if alpha <= 0 or not (0 <= x < img.w and 0 <= y < img.h):
        return
    r, g, b, a = img.get(x, y)
    t = alpha / 255
    out_a = t + a / 255 * (1 - t)
    if out_a <= 0:
        return
    mix = [int((rgb[i] * t + (r, g, b)[i] * a / 255 * (1 - t)) / out_a) for i in range(3)]
    img.put(x, y, (*mix, int(out_a * 255)))


def draw(img, key, cx, cy):
    g = GLYPHS[key]
    fill, edge = bytes.fromhex("".join(g["fill"])), bytes.fromhex("".join(g["edge"]))
    for layer, rgb in ((edge, EDGE), (fill, FILL)):
        for j in range(g["h"]):
            for i in range(g["w"]):
                blend(img, cx + g["dx"] + i, cy + g["dy"] + j, rgb, layer[j * g["w"] + i])


def relabel(data, labels):
    img = Tga(data)
    for digit, label in labels.items():
        cx, cy = DIGIT_POS[digit]
        pts = find_digit(img, cx, cy)
        if pts:
            cx = (min(p[0] for p in pts) + max(p[0] for p in pts)) // 2
            cy = (min(p[1] for p in pts) + max(p[1] for p in pts)) // 2
            erase(img, pts, shadow=label is None)
        if label:
            draw(img, label, cx - 2, cy)
    return img.to_bytes()


# ---------------------------------------------------------------- settings files


def set_ini_values(text, section, values):
    """Change 'Key = value' lines inside one [section], keeping comments and spacing."""
    out, current, seen = [], None, set()
    for line in text.splitlines(keepends=True):
        head = re.match(r"\s*\[([^\]]+)\]", line)
        if head:
            current = head.group(1)
        elif current == section:
            m = re.match(r"(\s*([^=;\s]+)\s*=\s*)([^\t;\r\n]*?)([ \t]*(?:;.*)?\r?\n?)$", line)
            if m and m.group(2) in values:
                line = m.group(1) + values[m.group(2)] + m.group(4)
                seen.add(m.group(2))
        out.append(line)
    missing = set(values) - seen
    if missing:
        raise SystemExit(f"[{section}] is missing {', '.join(sorted(missing))}")
    return "".join(out)


def read_keymap(path):
    raw = open(path, "rb").read()
    if raw[:2] == b"\xff\xfe":
        return raw[2:].decode("utf-16-le"), "utf-16"
    return raw.decode("latin-1"), "latin-1"


def write_keymap(path, text, enc):
    with open(path, "wb") as f:
        f.write(b"\xff\xfe" + text.encode("utf-16-le") if enc == "utf-16" else text.encode("latin-1"))


def set_reg_value(text, key, name, value):
    """Set or remove one string value in a Wine user.reg file."""
    esc = key.replace("\\", "\\\\")
    pattern = re.compile(r"^\[" + re.escape(esc) + r"\][^\n]*\n(?:(?!\[).*\n?)*", re.M)
    m = pattern.search(text)
    line = f'"{name}"="{value}"\n' if value is not None else ""
    if not m:
        return text if value is None else text.rstrip("\n") + f"\n\n[{esc}] 0\n{line}"
    block = m.group(0)
    entry = re.compile(r'^"' + re.escape(name) + r'"=.*\n?', re.M)
    if entry.search(block):
        new = entry.sub(line, block, count=1)
    else:
        new = block.rstrip("\n") + "\n" + line + ("\n" if block.endswith("\n\n") else "")
    return text[:m.start()] + new + text[m.end():]


def get_reg_value(text, key, name):
    esc = key.replace("\\", "\\\\")
    m = re.search(r"^\[" + re.escape(esc) + r"\][^\n]*\n((?:(?!\[).*\n?)*)", text, re.M)
    if m:
        v = re.search(r'^"' + re.escape(name) + r'"="([^"]*)"', m.group(1), re.M)
        if v:
            return v.group(1)
    return None


# ---------------------------------------------------------------- install and uninstall


class State:
    def __init__(self, config):
        self.dir = os.path.join(config, STATE_DIR)
        self.path = os.path.join(self.dir, "state.json")
        self.data = {"backups": {}, "assets": {}, "registry": {}}
        if os.path.isfile(self.path):
            with open(self.path, encoding="utf-8") as f:
                self.data = json.load(f)

    def backup(self, path, label):
        """Keep the first copy of a file before this tool ever changes it."""
        if label in self.data["backups"]:
            return
        os.makedirs(self.dir, exist_ok=True)
        dest = os.path.join(self.dir, label)
        shutil.copy2(path, dest)
        self.data["backups"][label] = path

    def save(self):
        os.makedirs(self.dir, exist_ok=True)
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(self.data, f, indent=2)


def install_asset(state, assets, name, data):
    dest = os.path.join(assets, name)
    if name not in state.data["assets"]:
        existing = os.path.isfile(dest)
        if existing:
            state.backup(dest, "asset_" + name)
        state.data["assets"][name] = {"replaced": existing}
    with open(dest, "wb") as f:
        f.write(data)


def do_install(args):
    game = find_game(args.game)
    config = find_config(args.config, game)
    if game_running():
        raise SystemExit("Close Pirates! first.")
    state = State(config)
    done = []

    if args.no_numpad:
        keymap = os.path.join(config, "KeyMap.ini")
        state.backup(keymap, "KeyMap.ini")
        text, enc = read_keymap(keymap)
        for section, values in NO_NUMPAD_KEYS.items():
            text = set_ini_values(text, section, values)
        write_keymap(keymap, text, enc)
        assets = os.path.join(game, "Assets")
        index = fpk_index(assets)
        for name, labels in PANELS.items():
            install_asset(state, assets, name, relabel(read_packed(index, name), labels))
        done.append("letter keys and relabelled key guides")

    if args.resolution:
        w, h = args.resolution
        cfg = os.path.join(config, "Config.ini")
        state.backup(cfg, "Config.ini")
        with open(cfg, "rb") as f:
            text = f.read().decode("latin-1")
        text = set_ini_values(text, "User Settings", {"WindowWidth": str(w), "WindowHeight": str(h)})
        with open(cfg, "wb") as f:
            f.write(text.encode("latin-1"))
        done.append(f"window size {w}x{h}")

    if args.wine_desktop:
        pfx = find_prefix(game, PREFIX)
        if not pfx:
            raise SystemExit("--wine-desktop needs a Proton prefix (Linux only).")
        size = "x".join(map(str, args.wine_desktop))
        reg = os.path.join(pfx, "user.reg")
        with open(reg, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
        saved = state.data["registry"]
        for key, name, value in (("Software\\Wine\\Explorer", "Desktop", "Default"),
                                 ("Software\\Wine\\Explorer\\Desktops", "Default", size)):
            saved.setdefault(f"{key}|{name}", get_reg_value(text, key, name))
            text = set_reg_value(text, key, name, value)
        with open(reg, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
        done.append(f"Wine virtual desktop {size}")

    state.save()
    print("Installed: " + ("; ".join(done) if done else "nothing (choose at least one option)"))


def do_uninstall(args):
    game = find_game(args.game)
    config = find_config(args.config, game)
    if game_running():
        raise SystemExit("Close Pirates! first.")
    state = State(config)
    assets = os.path.join(game, "Assets")
    for name, info in state.data["assets"].items():
        dest = os.path.join(assets, name)
        if info.get("replaced"):
            shutil.copy2(os.path.join(state.dir, "asset_" + name), dest)
        elif os.path.isfile(dest):
            os.remove(dest)
    for label, path in state.data["backups"].items():
        if not label.startswith("asset_"):
            shutil.copy2(os.path.join(state.dir, label), path)
    pfx = find_prefix(game, PREFIX)
    if state.data["registry"] and pfx:
        reg = os.path.join(pfx, "user.reg")
        with open(reg, encoding="utf-8", errors="surrogateescape") as f:
            text = f.read()
        for keyname, value in state.data["registry"].items():
            key, name = keyname.split("|")
            text = set_reg_value(text, key, name, value)
        with open(reg, "w", encoding="utf-8", errors="surrogateescape") as f:
            f.write(text)
    shutil.rmtree(state.dir, ignore_errors=True)
    print("Restored the original files and settings.")


def do_preview(args):
    """Write relabelled panels to a folder, without touching the game."""
    game = find_game(args.game)
    index = fpk_index(os.path.join(game, "Assets"))
    os.makedirs(args.out, exist_ok=True)
    for name, labels in PANELS.items():
        with open(os.path.join(args.out, name), "wb") as f:
            f.write(relabel(read_packed(index, name), labels))
    print("Wrote", len(PANELS), "panels to", args.out)


def size(text):
    m = re.fullmatch(r"(\d+)x(\d+)", text)
    if not m:
        raise argparse.ArgumentTypeError("use WIDTHxHEIGHT, for example 1280x960")
    return int(m.group(1)), int(m.group(2))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    p.add_argument("--game", help="folder that holds Pirates!.exe")
    p.add_argument("--config", help="the game's settings folder (My Games/Sid Meier's Pirates!)")
    p.add_argument("--prefix", help="Linux: the Proton prefix's pfx folder, if it is not in the Steam library")
    sub = p.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("install", help="apply the chosen improvements")
    i.add_argument("--no-numpad", action="store_true", help="letter keys and matching key guides")
    i.add_argument("--resolution", type=size, help="window size, for example 1280x960")
    i.add_argument("--wine-desktop", type=size, help="Linux: run inside a Wine virtual desktop of this size")
    sub.add_parser("uninstall", help="restore everything this tool changed")
    v = sub.add_parser("preview", help="write relabelled key guides to a folder")
    v.add_argument("out")
    args = p.parse_args()
    global PREFIX
    PREFIX = args.prefix
    if platform.system() == "Darwin":
        print("macOS is not tested.")
    {"install": do_install, "uninstall": do_uninstall, "preview": do_preview}[args.cmd](args)


if __name__ == "__main__":
    main()
