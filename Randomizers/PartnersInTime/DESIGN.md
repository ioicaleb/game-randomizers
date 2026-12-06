# Mario & Luigi: Partners in Time randomizer

Status: research. Nothing is built yet.

Target: USA Rev 1 (`MARIO&LUIGI2`, game code `ARME`) on BizHawk 2.11 (melonDS core), using Archipelago's BizHawk client.

## Design goals

- Hammers and Bros. abilities arrive out of order, so each run opens different routes.
- The normal ending is the default goal, and a goal finishes in one playthrough.
- Most checks come from the game's treasure blocks.

## ROM layout

- ARM9: 354,104 bytes, loaded at `0x02004000`, entry `0x02004800`, with 37 overlays. Code addresses can move with the loaded overlay, so checks should read save data.
- Useful files: `Treasure/TreasureInfo.dat`, `FEvent/FEvData.dat` (event scripts), `FMap/FMapData.dat`, `BData/`, `Menu/`, `MenuAI/mfset_Mes_AreaName_out.dat` (area names).

## `Treasure/TreasureInfo.dat`

- Starts with 284 little-endian `u32` offsets, giving 283 rooms. Each room's data runs to the next offset.
- Each room holds 12-byte records of six `u16` values:

| Field | Meaning | Confidence |
|---|---|---|
| 0 | Block type and display data | Unknown detail |
| 1 | Contents: `0xFFFF` is coins, otherwise category in the top 4 bits and item in the low 12 | Strong |
| 2 | Treasure flag number, 6 to 807 | Likely, not confirmed in RAM |
| 3-5 | X, Y, Z position | Likely |

There are 767 records and 753 distinct flag numbers. Fourteen flags are shared by two records, and 13 of those pairs hold different contents. Find out why before using them as checks.

### Contents by distinct flag

| Category | Value | Checks |
|---|---|---|
| Coins | `0xFFFF` | 205 |
| Consumables | `2` (except item 13) | 177 |
| Beans | `2`, item 13 | 170 |
| Bros. Items | `1` | 162 |
| Gear | `3` | 23 |
| Badges | `4` | 16 |

### Item IDs, from the order of the ROM's name tables

- Category 1: Trampoline, Red Shell, TEMP, Green Shell, Bro Flower, Smash Egg, Mix Flower, Cannonballer, Ice Flower, Pocket Chomp, Copy Flower.
- Category 2: Mushroom, Super Mushroom, 1-Up Mushroom, Ultra Mushroom, Max Mushroom, 1-Up Super, Refreshing Herb, Red Pepper, Green Pepper, Blue Pepper, Mushroom Drop, Super Drop, Ultra Drop, Bean.

To verify: category 1 item 2 is named `TEMP` but appears in 17 records, so the table order may not match the IDs exactly. Gear and badge IDs are not mapped yet.

## Next steps

1. Open a block in BizHawk and diff Main RAM to find the treasure flag array. Confirm field 2 is its bit index.
2. Find the save flags for hammers, Bros. abilities and story progress.
3. Map rooms to area names for readable check names.
4. Find out whether the bean records' type values identify marked spots, for the Only Visible choice.
5. Draft the item and check lists for review.
6. Build the world and BizHawk client.

## Live memory research (2026-11-23)

- BizHawk runs headless under a virtual display, from a copy of the install, so testing doesn't touch the real setup.
- `TreasureInfo.dat`'s 0x470-byte room index is loaded at `0x020C9400`. Its address is stored at `0x020C204C`, in a table
  of loaded file pointers that starts around `0x020C2034`. The sizes just before it are `0x2FEC`, `0x470` and `0x54`.
- The block flag array is **not found yet**. These did not find it:
  - Static search of the Main RAM snapshot, in ARM and Thumb, for a 12-byte record loop that calls a bit-test function.
    The code may be in an overlay that wasn't loaded in that snapshot (taken in Peach's Castle).
  - A bus-read callback on all reads, or on all 284 index entries: both are too slow to finish under melonDS.
- **Next:** take a save state beside a real item block, hit it, and diff Main RAM. One known block identifies the array.

## Which blocks are checks

Decided 2026-11-22: blocks that give items are checks. Coin blocks are never checks and keep paying coins as normal.

| Group | Setting | Checks |
|---|---|---:|
| Bros. Items, consumables, gear, badges | Always on | 378 |
| Beans | Option: None, Only Visible, All (default Only Visible) | up to 170 |
| Coin blocks | Not checks | 0 (205 stay vanilla) |

The default is 378 block checks plus the visible bean spots, before story rewards, shops and abilities. When beans are
turned off or limited, those spots keep their normal beans. Only Visible is the default, so step 4 has to identify the
marked spots.
