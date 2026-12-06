# Papers, Please randomizer: design notes

Status: first build (v0.1), untested in game. The old branch (`origin/PP`) was a placeholder: it sent the next "shift" check on every save-file
change, and its items did nothing in the game. This is a rebuild.

## The idea
The fun item set is the **inspection tools and rulebook pages**, not days or money. In the base game each tool
arrives on a fixed story day. Randomized, you might have the X-ray search early but no fingerprint section until late,
and have to catch forgeries another way. That changes how you inspect, which is the whole game.

## Goals (one playthrough; no replaying for every ending)
- **Option: choose one ending as the goal.** Each ending is its own goal choice. The goal is met when that ending is reached.
- **Option: get all tokens** as an alternative goal.
- Endings are not checks to collect across replays.

## Items (to confirm against the game's data)
- Inspection tools and rulebook sections: fingerprints, X-ray / search, interview transcript, region map, rule highlights, and others.
- Filler: credits (**Ministry of Labor Bonus**), plus **boost vouchers** that make one night expense free (below).

### Boost vouchers (filler)
Every night expense is a budget line added through **`play.night.Budget.addLine(LineKind kind, string name, int cost, MustPay, Op)`**.
- Kinds: SAVINGS, RENT, FOOD, HEAT, and MEDICINE(member).
- A Harmony prefix sets `cost` to 0 while a voucher of that kind is active. You still tick the line, so the family counts as fed, warm or treated; it just costs nothing.

Names follow the game's cold, bureaucratic tone: plain official documents, no puns.

| Voucher | Effect |
|---|---|
| **Medical Allotment, Form M-4** | The next family member who needs medicine is treated free (one treatment per form). |
| **Labor Ration Coupon** | Food is free for the next 3 nights. |
| **Fuel Allocation Notice** | Heat is free for the next 3 nights. |
| **Housing Payment Deferral** (rare) | Rent is free for one night. |

Unused vouchers carry over. The plugin keeps how many of each you have, and how many you've used, per save.

## Checks (to confirm)
- Clean shifts, first catches of each kind of forgery or discrepancy, tokens.

## What the game is (from the install, Nov 2026)
- **Unity, compiled with IL2CPP:** `GameAssembly.so` plus `global-metadata.dat` (version 27, not encrypted). It isn't Haxe.
  - Modding route: dump the classes with an IL2CPP dumper, then a BepInEx 6 (IL2CPP) plugin.
  - The Windows build under Proton is the safer target for BepInEx.
- **All English text** is in `StreamingAssets/loc/en.zip` (`data/Loc.csv`, `data/Text.xml`, plus document images).
- **Endings:** 19 ending scripts in Loc.csv; the game counts 20.
  - Debt / family / suspicion: in-debt, family-dead, turned-over-ezic-docs, caught-with-ezic-money
  - Shooting the wrong person: killed-innocent, tranqed-innocent, killed-guard, tranqed-guard, killed-target, tranqed-target
  - Other arrests and the wall: stuff-on-walls, arrested-boss-buddy, wall-destroyed
  - EZIC outcomes: help-ezic-kill-attackers-wall-safe, help-ezic-kill-attackers-wall-destroyed, help-few-ezic, help-ezic-hold-fire, ignore-ezic
  - escape
- **Tokens: 7,** one per country: Antegria, Arstotzka, Impor, Kolechia, Obristan, Republia, United Federation. They're also achievements (`ACH_TOKEN_*`), so an "all tokens" goal is 7 tokens.
- **Booth upgrades (5):** toggle inspect (SPACE), toggle stamp bar (TAB), rulebook shortcuts, quick inspect (double-click), multitouch. Bought at night (`night:BUY_UPGRADE0..3`).
- **Apartment upgrades:** class 8 to class 5.

## Open questions (need the game installed)
- Can the game handle a tool arriving before (or after) its story day, or do some rules assume it?
- How endings and tokens show up in the save (counts are above).

## From the IL2CPP dump (Il2CppDumper v6.7.46, metadata v27.1)
The C# keeps Lucas Pope's Haxe structure (`HxObject`, `__hx_` helpers). Game namespaces: `play`, `play.day`, `play.day.booth`, `play.night`, `play.save`, `data`.

- **Tools are `play.day.Feature` values (14):** INSPECT, GATE_DENIAL, DETAIN, FINGERPRINT, SEARCH, FILER, SNIPING, FORGERY, CRIMINALS, DENIAL_REASON, BORDER_TARGET, KEEP_ESCAPE_PASSPORTS, SUICIDE_BOMBER, HARDER.
  - Each `play.day.Day` has an `int featureFlags` bitmask.
  - The game checks tools through `Day.hasFeature(Feature)`, but that's a one-line bit test (`featureFlags >> f.index & 1`), and nothing in the binary calls it directly.
  - `featureFlags` is read only inside `Day` itself (its constructor and dynamic `__hx_invokeField`), so other code probably reaches it through Haxe's dynamic field lookup.
  - **Plan:** set the bits of **`Day.featureFlags`** in a postfix on the `Day` constructor. Every route ends at that field, so nothing bypasses it.
  - Not every feature is a tool. SUICIDE_BOMBER, HARDER, SNIPING and BORDER_TARGET look like story or difficulty switches. Candidate items: INSPECT, FINGERPRINT, SEARCH, FILER, DETAIN, DENIAL_REASON, CRIMINALS, KEEP_ESCAPE_PASSPORTS. To confirm by reading the day table.
- **Booth upgrades:** `play.Upgrade` (INSPECT_HOTKEY, STAMPBAR_HOTKEY, RULEBOOK_TABS, INSPECT_DOUBLECLICK, BOOTH_MULTITOUCH).
  - Given with `StoryState.giveUpgrade(Upgrade)`, checked with `hasUpgrade`.
- **Story progress:** `StoryState.facts` (a FactSet), `get_dayId()`, saved by `play.save.SaveManager`. Endings and tokens are probably facts.
- **Day:** `rules` (StringMap, with `hasRule(string)`), `tokenIds`, `criminals`, `citations`, `bribeMoney`, `makeTravelerSpec()`. Day definitions are in `data.DayLib`, endings in `data.EndLib`.
- **Modding route:** BepInEx 6 IL2CPP with Harmony postfixes on the `Day` constructor (to set `featureFlags`) and `Budget.addLine` (vouchers). The native Linux build may work with BepInEx 6's Linux IL2CPP build; otherwise the Windows build under Proton.

### Next questions
- Does traveler generation respect a missing tool (no fingerprint forgeries on a day without fingerprints)? The disassembly can't show the dynamic calls. **Test in game:** turn off FINGERPRINT on a day that normally has it and watch the travellers.
- Read `DayLib` for the default feature set of each day.
- How facts record each ending and token.

## Build v0.1 (Nov 2026)
- **BepInEx 6** be.793, IL2CPP, native Linux. Steam launch option: `./run_bepinex.sh %command%`. Loads cleanly (Unity 2020.3.34).
- **Plugin** (`Plugin/`, .NET 6), Harmony patches:
  - `Day` constructor: rewrites the tool bits of `featureFlags`, and logs the vanilla flags of every day.
  - `StoryState.giveUpgrade`: blocks upgrades that haven't been received; a night purchase is a check.
  - `Budget.addLine`: vouchers set the cost to 0.
  - `EndScreen` constructor: reports the ending.
  - A ticker gives received upgrades and credits (`Night/Savings`) and reports tokens (`Night/TokenIds`).
- **Bridge:** `<game>/BepInEx/config/PapersPleaseAP/state.txt` and `events.txt`. The client is the Launcher's "Papers, Please Client".
- **Checks (41):**
  - Report for Duty: Day 2–31
  - 7 tokens
  - 4 booth upgrade purchases (desktop set)
- **Items:**
  - 7 tools: INSPECT, DETAIN, FINGERPRINT, SEARCH, FILER, CRIMINALS, DENIAL_REASON
  - 4 booth upgrades
  - filler: vouchers and Ministry of Labor Bonus (+20 credits)
- **Goal option:** each of the 19 endings, plus All Tokens. The default is Glory to Arstotzka, mapped to `end:ignore-ezic` (to confirm).

### To confirm in the first test
- **Feature indices:** assumed in `Feature` declaration order. Check the "vanilla features" log line on day 1 and later days.
- **Tool choice:** whether every one of the 7 tools is a real tool, and whether the game copes with each arriving early or late.
- **Token ids:** the format of `Night/TokenIds`.
- **Day ids:** whether they're 1-based.
- **Default goal:** whether Glory to Arstotzka really is `ignore-ezic`.
