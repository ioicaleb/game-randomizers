# Need for Speed Underground 2 (GameCube) randomizer

Status: research. Nothing is built. All findings come from the disc image; nothing has run in Dolphin yet.

Target: USA disc `GUGE69` on Dolphin. The client would use `dolphin_memory_engine`, which Archipelago already ships
(the Luigi's Mansion world uses it).

## Why it passes the design test

Bayview is an open city. Events, shops, sponsors, DVD and magazine covers, outrun races and car lots are spread
across five stages, and the player drives between them. Out-of-order items can change how a run plays:

- **Shops** decide which parts and visuals you can buy. Holding a performance shop early changes the whole run.
- **Performance part tiers** (engine, ECU, turbo, transmission, suspension, nitrous, tires, brakes, weight) make the
  car faster in different ways.
- **Cars** from the car lots.
- **Stage gates** open more of the city's events.

When one event is out of reach, other event types, outruns, shops and other stages stay open. A run could also reach
the final stage early but underpowered.

## Disc layout

- `Speed.elf` is on the disc **unstripped**: about 22,000 symbols, matching `Speed.dol` byte for byte. Every function
  and global has its real name. The debug info covers only EA's shared libraries, not the game code.
- Game files are in `NFSUNDER/ZZDATA0-3.BIN`, indexed by `ZDIR.BIN`. `tools/nfsu2_disc.py` lists and extracts them.
- `GLOBAL\GLOBALB.BUN` holds the career tables in chunk `0x80034A10`:

| Chunk | Holds |
|---|---|
| `0x34A11` | 224 career events, 136 bytes each. Event ID at `+0x08`, stage at `+0x37`, prize near `+0x30` |
| `0x34A12` | Shops (`PARTSSHOP01`, `AUDIOSHOP01`, `THE_UNIQUES_SHOP`, body shops, car specialty) |
| `0x34A14` | Sponsors (Eurolite, Turbonetics, HP Racing and others) and their stage triggers |
| `0x34A16` | DVD and magazine cover unlocks by stage (`STAGE_2_DVD_1`, `STAGE_3_SHOW_1_PICTURE`) |
| `0x34A1D` | Scenes: car lots, cribs |

Events per stage: 5, 5, 35, 48, 62, 69 for stages 0 to 5.

## Live state (from the code)

- `ThePlayerCareer` is a global at `0x803B40A4` (33,100 bytes), so a Dolphin client can read it at a fixed address.
- `+0x71E4`: current stage. `+0x71E8`: number of state records. `+0x71EC`: records of 8 bytes, event or shop ID then
  flags. Byte 6 = 1 means the event is won (`HasCompletedEvent`), and byte 4 = 1 means a shop is discovered.
- Table pointers: `CareerEventDataTable` `0x8046DC40`, `ShopDescTable` `0x8046DC50`, `CareerStageList`
  `0x8046DC7C`, `CarUnlockList` `0x8046DCA0`, `UnlockablePartsDataList` `0x8046DCD4`, each followed by its count.
- Gate functions to patch: `IsShopEnterable` `0x801243B8` (shop's stage at `+0x9D`), `IsEventEnterable`
  `0x80124350`, `CareerUnlocker::IsPerfPartUnlocked`, `IsCarPartUnlocked` `0x8012F530`, `IsCarUnlocked`.
- `0x8046DCA8` `bUnlimitedCasholaz` is a debug flag, useful for testing.

## Proposed approach

1. **Checks** from `ThePlayerCareer`'s records: events won, shops discovered, stages cleared, sponsor chosen, and DVD
   and magazine covers.
2. **Items** by patching the gate functions to read an item table in free memory that the client writes. The patch
   would be a small code change applied when the game boots, as a Gecko code or a patched DOL in a generated disc
   image, like other GameCube worlds.
3. **Goal**: finish the final stage (the career's end), with a shorter option to clear a chosen stage.

## Open questions

1. Read the shop, sponsor and cover tables fully and map event IDs to the game's English names.
2. Confirm the record flags live in Dolphin with a test save.
3. Choose between Gecko codes and a patched disc for the gate patches.
4. Check whether cash or reputation also gate events, because that would affect logic.
