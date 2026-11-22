# Retro Rewind randomizer: design notes

Working notes for the rebuild (from the UE4SS dump, Nov 2026). The probe mod (`UE4SSMod/RetroRewindProbe`) fills in what can only be read from the running game.

## Checks
- Reaching each store level (`Core_Gamemode.Level`)
- Each named quest (`Quest_Manager."Quest Done"`)
- Each store expansion (`StoreExpansion_C.Unlocked`)

## Items
- Movie genres, video-game genres and gameplay systems (held back from `Unlockable_System` until received). They keep the game's own names.
- Upgrades, themed as movie puns. Decided names are below; the others are still open.

| Upgrade | Name | Game hook |
|---|---|---|
| Carry capacity (progressive) | **Armageddon More Tapes** | `Player_Character` `Inventory Max * Object Hold size` |
| Movement speed (progressive) | **Catch Me If You Can** | `Player_Character` `Walk Speed` / `Run Speed` |
| Automatic change | **Keep the Change, Ya Filthy Animal** | `CheckOut` `Money to Payback` + `Close Cash Drawer` |
| Auto rewinder | **Be Kind, Auto-Rewind** | `Rewinder_C:Remove Error on Cartridge` after the rewind time |
| Auto-reserve (walk-in and phone) | **Save the Last Tape** | `Telephone_C:Generating A Quest For Reservation Movie`, `Toggle Reserved Sticker`, `Shelve_Container:Store Object From Game Code And No Animation` |
| Fast rewind (progressive) | **Total Rewind** | `Rewinder_C."Rewinding Time"` |
| Customer traffic (progressive) | **They Rent** | post-hook `AI_Director:Return Weight Chance of Spawning AI by Store Popularity and Deco` |
| Higher fees (progressive) | **Fee Willy** (out of the pool until the fee hook is found) | post-hook `Fee_C:Return Fee Price` |
| Customers pay their fines | **Ferris Bueller's Pay Off** | to be found from probe FEESTATUS logs; fallback: careful customers, named **Tender Loving Tapes** (`AI_Director."Membership Care Behaviour"`) |
| Rarer alley tapes (4 tiers, one item each, equal boosts, any order) | **Lock, Stock and Two Rare Tapes** · **The Unrentables** · **Uncut Tapes** · **Rarefellas** | raise `Exclusive Percentage` in `Generate Rarity of Print` during `BlackMarket_C:Spawn Black Market Movies` |
| Alley discount (progressive) | **A Few Good Deals** | `BlackMarket_C."Black Market Movies Price"` |

Upgrades start from vanilla values and only improve on them.

### Filler: one item per pun, each a different amount
Cash (through `Core_Gamemode:Change Money`):
- **Mo' Money**: small
- **The Sixth Cents**: small-medium
- **The Italian Job Offer**: medium
- **The Thomas Crown Deposit**: medium-large
- **Show Me the Money!**: large
- **Pay Dirt Harry**: largest, rare

XP (through `Core_Gamemode:Change XP`): **Experience Point Break**

## Dropped
- Second rewinder: the save only stores one rewinder, so a spawned copy could lose a tape on save.

## Probe findings (session 1)
- **Money is in pennies.** `Core_Gamemode.Money` 182500 = $1,825. Expansion prices are pennies too.
- **Levels:** XP to finish level n: 350, 650, 1200, 1775, 2375, 3075, 3825, 4625, 5475, 6375, 7300, 8250, 9225, 10225, 11275, 12375, 13525, 14725, 15975, 17225, 18475, 19725, 20975. Level is capped at **23** (XP need stops rising), and the save starts at level 0.
- **Movie genres** (`Movie_Genre_Tags` value = name): 1 Action, 3 Comedy, 4 Drama, 5 Horror, 6 Science Fiction, 7 Fantasy, 10 Romance, 12 Kid, 14 Police, 16 Adult, 17 Western, 18 Xmas. 2, 8, 9, 11, 13 and 15 are unused.
  - A new save starts with Horror (5) and Fantasy (7). Science Fiction (6) unlocks at level 2. Adult is a separate flag (`Adult Genre Request Enable`).
- **Video-game genres:** 1 Super Tenko, 2 Saga Origin.
- **Gameplay systems** (`Unlock_GameplaySystem` value = name):
  - 1 General Shelves, 2 Machine A (Slush Machine), 3 Machine B, 4 Machine C, 5 Candy Shelf (Snack Shelf)
  - 6 Clearance bin, 7 Backstore Storage, 8 Fridge, 9 Candy Dispenser, 10 Staff Picks Shelf, 11 Arcade
  - 12 Staff A, 13 Staff B, 14 Staff C, 15 Repair Station, 16 Sidewalk Sign, 17 Custom Movie Station, 18 VHS Player
  - 19 Video game consoles to rent, 20 VHS to rent, 21 Merch Shelf, 22 Toys Shelf, 23 Concessions Shelf, 24 Player Guide Shelf
  - 25 Pinball Machine, 26 Toy Claw Machine, 27 Video Game Play Station, 28 Electronic Gear Shelf, 29 Membership VIP
- **Level-up unlocks seen:** level 0 General Shelves, 1 Slush Machine, 2 Science Fiction, 3 Snack Shelf. The full table comes from the catalogue (session 2).
- **The real gate is the catalogue:**
  - `Unlockable_System."Unlock Gameplay System"` stayed empty on a new save even after unlocks, so that map isn't the gate.
  - Catalogue widgets call `Unlock Toggle(Unlocked, Level to Unlock)`. That is where the mod holds items back.
- **Store expansions** (id: price): A $1,250, B $1,000, C $2,500, D $1,500, E $1,500, F $750, G Magic Scoop $2,000, Extra Storage $3,000. C, D, E, F and G each depend on another expansion.
- **Vanilla upgrade baselines:**
  - walk speed 250, run speed 550
  - carry: 9 movies, 4 misc, 0 electronics
  - personal inventory 30
  - rewind time 2.25 s
- **Membership care behaviour:** each member is 0, 1 or 2; most are 0.
- **UE4SS lesson:** for blueprint functions, `RegisterHook` calls only one callback, after the function runs. A second ("post") callback is never called.

## The Grudge (petty revenge on customers who don't rewind)
A YAML option, on by default. It's a bit of flavour, not a reward.
- **Who:** a member who gets charged the rewind fee (logged through `Statistic_C:Add fees history to a member`, where the fee type is rewind). The mod remembers their `Client Membership Number` in its own save file.
- **As they leave:** their mood drops to sad (`AI Emotion` plus `Prevent Timer to Change Emotion`), so they walk out visibly glum.
- **On their next visit:** the rewind fee charged to them is slightly higher. That's the karma.
- No walking slower: it would only keep them in your store longer, which punishes you.
- **Forgiven after one visit,** unless they do it again.
- **To confirm from the probe:** which `Emotion` value is grumpy or sad, and which `FeesType` value is rewind (enum names added to the probe).

## Eternal Sunshine for the Unpaid Fine (customers who refuse their fines)
A customer who refuses to pay a fine and throws their items is launched into the sky with fireworks:
- `LaunchCharacter` with gravity off for that character
- `BP_Fireworks_Multi` set off where they stood

Afterwards they're removed through the game's normal leave path. **To test:** the AI director's customer count stays correct, so new customers keep spawning.

## When punishments happen (an option for each: The Grudge and Eternal Sunshine)
Punishments **always happen as the offender leaves the store**. The option only decides who gets punished:
- **Ask me** (default):
  - Looking at an offender (`Player_Character."ref Object Look At"`) adds a **"P – Punish"** hint to the game's button hints (`Draw Context UI`, entries of `FStruct_UI_Input-Context` {key, text}).
  - Pressing P marks them, and only marked offenders are punished on their way out. Pressing it again unmarks them.
- **Always:** every offender is punished as they leave.
- **Off.**

If the custom hint can't be drawn in testing, "Ask me" falls back to "Always".

## Probe findings (session 2)
- **Catalogue unlock table:** 90 products and 6 countertop machines, each with its price and unlock level, in `retroRewind/catalog.json`. Levels run 0 to 24.
  - Machines: Slush 2, Popcorn 8, Cotton Candy 12, Sidewalk Sign 10, Repair Desk 12, System Rentals 21.
  - Big items: Snack Shelf 4, Television 5, Dense movie shelves 5, Game shelves 9, Clearance Bin 10, Fridge 14, Candy Dispensers 16, Arcades 18, VHS Player and consoles 21, Toy Shelf 22, Pinball 23, Concession Shelf 24.
- **Genre unlocks:** level 2 Science Fiction, level 4 Action.
  - The game calls `Unlockable_System:Force Unlock Genre` both on save load (it re-applies them) and at level-up. `UI_EndOfTheDay:Add Widgets For Level Unlock and Unlock it(level)` runs the level-up grants.
  - **Hold-back plan:** after those calls, remove any genre that hasn't been received from `Movie Genres Unlock`.
- **Quests** (class names): MovePlayer, AccessCatalogue, BuyShelves, PickUpShelves, PlaceShelves, AccessComputer, BuyMovies, PickUpMovies, StockMoviesInShelves, SaveGame, AccessNameStore, OpenSign, AccessFlyers, CheckOut-ServeCustomers, AccessCalendar, AccessReturn, ReturnBox-ScanReturnMovies, Stock-ReservedMovies, OpenSign-Day2, Access-Telephone, NewRelease_BuyMovie, ReturnBox-ScanReturnMovie_Late, EndTutorial-Basic, GoToBlackMarket.
  - Plus `Quest-Repeatable_Phone_PickUp-Reservation`, which repeats, so it's not a check.
  - Not yet seen: ScanReturnMovie_Broken, CheckOut-BanList, CheckOut-ClientProfil, Access-StaffBook, GoToEletronicMarket, ElectronicStore-RepairConsole.
- **Phone reservation:**
  - `Generating A Quest For Reservation Movie` returns (tape, shelf it's on, `AI_Player-Reserved` customer).
  - Then `Talk System - Reservation Answer(2)`, where 2 means accepted.
- **Rewind flow:**
  1. `Scanner_Dropbox:Swap Product for Rewind Actor`
  2. `Rewinder:Add to Storage`
  3. `Tape in ready in the Rewinder Event`
  4. `Rewinder:Remove Error on Cartridge(tape)`, when the player pulls the tape out. Auto-rewind calls this itself.
- **Reserved sticker:** `Toggle Reserved Sticker(true)` fires for reserved tapes. It's called with false hundreds of times as tapes spawn, so the mod must only act on true.
- **Fees:**
  - `Add fees history to a member` runs on each fee with status 4 (likely unpaid), and the status changes to 3 at checkout (paid or refused: the name comes in the next probe).
  - `Fee_C:Return Fee Price` was called once, with type 0 and price 0, so **fees aren't priced there**. Fee Willy needs another hook. Next probe: watch the checkout fee total.
- **Help-request chance:** varies per customer (0.06 or 0.02 seen), so something feeds it. Probably membership type.
