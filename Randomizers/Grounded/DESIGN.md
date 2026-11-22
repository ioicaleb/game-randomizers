# Grounded randomizer: design notes

Status: rebuilding from the UE4SS dump (Nov 2026). The old mod hooked eight functions that don't exist in the game,
so it never did anything. The probe mod (`UE4SSMod/GroundedProbe`) reads what can only be read from the running game.

## Goals (one option; the normal ending is the default)
- **Story ending** (default): finish the main story. `UAchievementsComponent.OnGameWon()` fires at the ending, which is the cleanest signal; to confirm with the probe.
- **One goal per special boss.** The probe confirms each boss's name from its key item. Arenas in the world:

  | Boss manager | Where | Likely boss |
  |---|---|---|
  | `BP_BossManager_IBM` | Haze | Infected Broodmother |
  | `BP_BossManagerMantis` | Mantis arena | Mantis |
  | `BP_BossManager_WaspQueen` | Junkyard storage box | Wasp Queen |
  | `BP_BossManager_2` | Hedges | Hedge Broodmother? |
  | `BP_BossManager_HazeLab` | Hedges level | ? |
  | `BP_BossManager_Mant` | Undershed | The Mant |
  | `BP_BossManager_ArcrMKII` | Black Anthill lab | ? |
  | `BP_BossManager_Schmector` | Upper Pond | Director Schmector |

- **All special bosses.**
- **All three ant queens dealt with** (befriended or killed). The game tracks this itself as the achievement stat `AllAntQueensDealtWith_Party`, readable from `UAchievementsComponent.Achievements` (`AchievementName`, `LastKnownStatValue`).
- **Shorter goals:**
  - finish a chosen lab (one choice per lab)
  - seal the haze canister
  - other story steps, chosen from the quest table once the probe lists it

## How the game records these (from the dump)
- **Bosses:** each arena is a `BossManager` (`/Script/Maine.BossManager`).
  - It has `OnEncounterComplete` / `OnBossComplete`, a `PersistenceComponent` (cleared state is saved), and a `KeyItem` (the item the boss drops).
- **Story, labs, canister:** quests in `Table_Quests_CritPath`, `Table_Quests_Side` and `Table_Quests_Tutorial`.
  - `UQuestManagerComponent` has `MulticastCompleteQuest(QuestRowHandle)`, `MulticastCompleteObjective(QuestRowHandle, index)`, `IsQuestCompleted(...)` and `OnGlobalVariableChangedEvent(guid, value)`.
- **Achievement stats** (`EAchievementStat`) include `AllAntQueensDealtWith_Party`, `AllBURGLQuestsComplete_Party` and `Game100PercentComplete_Personal`.
- **Progress for checks and items:** `PartyComponent`:
  - `AddKnownRecipe`, `AddKnownCraftingRecipeByName` / `BuildingRecipeByName`, `AddScience`
  - `DiscoveredResource`, `DiscoverPointOfInterest`, `KnowsRecipe`, `GetScienceFound`

## Probe (run once)
`GroundedProbe` writes `ue4ss/Mods/GroundedProbe/probe.txt`:
- every quest row name in the three quest tables and the achievements table (via `DataTableFunctionLibrary.GetDataTableRowNames`)
- every boss arena with its key item and state
- live: quests and objectives completed and bosses beaten

## Probe run (2026-11-22, overnight test)
- **All six probe hooks register,** including the native `/Script/Maine` functions.
- **Boss arenas (key item):**
  - Hedge `BP_BossManager_2`: `BossKeyBroodmother`
  - Haze: `BossKeyIBM` (Infected Broodmother)
  - Mantis arena: `BossKeyMantis`
  - Junkyard: `BossKeyWaspQueen`
  - HazeLab, Undershed (Mant), Black Anthill (ARC-R MKII) and Upper Pond (Schmector): no key item
- **Goals come from achievements.** `UAchievementsComponent.Achievements` lists `AchievementName = LastKnownStatValue`; a goal is met when its value is ≥ 1.
  - Story ending: `WinGame`
  - Bosses: `KillBroodmother`, `KillInfectedBroodmother`, `KillMantis`, `KillWaspQueen`, `KillMant`, `KillDirector`
  - Ant queens: `DealWithAntQueens`
  - Labs: `HedgeLab`, `PondLab`, `BlackAntHillLab`
  - Canister: `PlugHazeCanister`
  - Story steps: `FindWendell`, `RescueBurgL`, `CompleteJavamatic`, `CompleteMIXRs`, `ActivateREMIXR`
  - Big goals: `CompleteAllBURGLQuests`, `100PercentGame`, `BeatNewGamePlus`
  - Others (possible checks): `AnalyzeResources`, `DiscoverSites`, `Brainpower10`, `PurchaseUpgrade`, `ObtainMutation`, `TameABug`, and more
- **Quest-table listing failed:** `GetDataTableRowNames`' out array isn't returned as a TArray in the out table. Not needed now that achievements cover the goals.
- **The darkness is UE4SS's `HookInitGameState` hook. Fix: set `HookInitGameState = 0` in `ue4ss/UE4SS-settings.ini`.**
  - Symptom: the world and HUD are black while running (the game still renders at 120 FPS and `stat fps` text shows). The world draws normally while paused.
  - Not the cause: auto-exposure, camera fades, cinematics or HUD widgets.
  - Bisected on 2026-11-22 with UE4SS v4.0.0-14 (experimental). Every hook off: fine. Every hook on except `HookInitGameState`: fine, with the bundled mods and GroundedProbe running. `HookInitGameState` (with `HookLoadMap`) on: black.
  - UE4SS v3.0.1 crashes Grounded about 30 s after the window opens, so stay on 4.x.
  - The mod must not use `RegisterInitGameStatePreHook`/`PostHook`; detect the world through `LoadMap`, `BeginPlay` or polling instead (GroundedProbe already does).
