using System;
using System.Collections;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.WebSockets;
using System.Reflection;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using BepInEx;
using Code.GameManagers;
using Empyrean.HouseFlipper;
using HarmonyLib;
using UnityEngine;

namespace HouseFlipperArchipelago
{
    [BepInPlugin("com.sotrando.houseflipper.ap", "House Flipper Archipelago", "0.9.0")]
    public class Plugin : BaseUnityPlugin
    {
        // ---- location ids (must match houseflipper/Locations.py) ----
        const long ContractBase = 10000, FullCompleteBase = 10100, PerkBase = 10200;
        const int ContractCount = 20, PerkCheckCount = 20;
        const long DeedBase = 20070; const int DeedCount = 20;

        public static bool Connected = false;
        public static bool GoalSent = false;
        public static int GoalMode = 0;
        public static long CashTarget = 700000;
        private static bool _legacyNetWorth = false;   // seeds generated before the Cash goal keep their Net Worth goal
        public static int ContractsToWin = 15;

        public static HashSet<long> CheckedLocations = new HashSet<long>();
        public static ConcurrentQueue<string> Outgoing = new ConcurrentQueue<string>();

        // Received items: the server sends the full list on connect (index 0) and then appends.
        private static readonly ConcurrentQueue<(int index, List<long> items)> ItemPackets = new ConcurrentQueue<(int, List<long>)>();
        private static readonly List<long> AllItems = new List<long>();

        // Unlock state, rebuilt from AllItems so a reconnect never stacks anything twice.
        public static Dictionary<string, int> GrantedPerks = new Dictionary<string, int>();
        public static HashSet<int> UnlockedToolEnums = new HashSet<int> { 0, 1, 3 };
        public static HashSet<int> UnlockedDeedIndices = new HashSet<int>();

        // Per-multiworld state kept in BepInEx/config so it survives game restarts.
        private static string _seed = "", _slotName = "";
        private static int _appliedItems = 0;     // how many received items already paid out their one-shot effect
        private static int _perkChecks = 0;       // how many skill/perk milestone checks were sent

        public static float LastPerkCheckTime = -10f;
        private static bool _baselineCleared = false;
        private static double _pendingCash = 0.0;

        private static GameManager _gm;
        private static List<HouseInfo> _deedHouses;   // deed index -> house
        private static bool _houseListWritten = false;

        private bool _showConnGui = true;
        private string _url = "archipelago.gg:";
        private string _slot = "";
        private string _pass = "";
        private string _status = "Disconnected (F1 to toggle)";
        private float _scanTimer = 0f, _locTimer = 0f;
        private static BepInEx.Logging.ManualLogSource Log;

        private void Awake()
        {
            Log = Logger;
            LoadConnection();
            var harmony = new Harmony("com.sotrando.houseflipper.ap");
            var asm = typeof(HouseInfo).Assembly;

            var utType = asm.GetType("UnlockedTools");
            if (utType != null)
            {
                foreach (var m in utType.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static | BindingFlags.DeclaredOnly))
                {
                    if (m.Name == "IsToolUnlocked")
                        harmony.Patch(m, postfix: new HarmonyMethod(typeof(Plugin), nameof(OnIsToolUnlocked)));
                    else if (m.Name == "UnlockTools" || m.Name == "UnlockAllTools")
                        harmony.Patch(m, prefix: new HarmonyMethod(typeof(Plugin), nameof(BlockVanillaUnlock)));
                }
            }

            var tcType = asm.GetType("Assets.Code.Player.Tools.ToolsChooser");
            if (tcType != null)
            {
                foreach (var m in tcType.GetMethods(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                {
                    if (m.Name == "AddTemporaryAvailableTool" || m.Name == "UnlockAndGetTool" || m.Name == "UnlockTool" || m.Name == "SelectTool")
                        harmony.Patch(m, prefix: new HarmonyMethod(typeof(Plugin), nameof(OnToolsChooserGate)));
                }
            }

            // Houses for sale: the house browser asks GameManager.houseToBuyUnlocker whether each house is unlocked.
            // Its method names are obfuscated, so patch every bool(HouseInfo) method on that class (the extras are
            // unused decoys). With this, only houses whose deed was received can ever be bought.
            var unlockerField = typeof(GameManager).GetField("houseToBuyUnlocker", BindingFlags.Public | BindingFlags.Static);
            int gates = 0;
            if (unlockerField != null)
            {
                foreach (var m in unlockerField.FieldType.GetMethods(BindingFlags.Public | BindingFlags.Instance | BindingFlags.DeclaredOnly))
                {
                    var ps = m.GetParameters();
                    if (m.ReturnType == typeof(bool) && ps.Length == 1 && ps[0].ParameterType == typeof(HouseInfo))
                    {
                        harmony.Patch(m, postfix: new HarmonyMethod(typeof(Plugin), nameof(OnIsHouseUnlocked)));
                        gates++;
                    }
                }
            }
            Logger.LogInfo($"House Flipper Archipelago 2.4.0 loaded ({gates} house-for-sale gates patched).");
            if (gates == 0) Logger.LogWarning("Could not find the house-for-sale check; deeds will not gate the house browser.");
        }

        // ------------------------------------------------------------------ game access
        private static GameManager Gm
        {
            get
            {
                if (_gm == null) _gm = FindObjectOfType<GameManager>();
                return _gm;
            }
        }

        private static PlayerProgress Progress => Gm?.player?.progress;

        private static object GetLivePlayerProgress() => Progress;

        private static object GetLiveSkillsObject()
        {
            var progObj = GetLivePlayerProgress();
            var skillsField = progObj?.GetType().GetField("skills", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            return skillsField?.GetValue(progObj);
        }

        /// <summary>Buyable houses in the game's own order; deed N is the Nth of these (the starting office is left out).</summary>
        private static List<HouseInfo> DeedHouses()
        {
            if (_deedHouses != null) return _deedHouses;
            var dm = Gm?.dataManager;
            if (dm == null) return null;

            var office = dm.GetType().GetProperties(BindingFlags.Public | BindingFlags.Instance)
                .Where(p => p.PropertyType == typeof(HouseInfo) && p.GetIndexParameters().Length == 0)
                .Select(p => { try { return p.GetValue(dm, null) as HouseInfo; } catch { return null; } })
                .FirstOrDefault(h => h != null);
            string officeScene = office != null ? office.GetUniqSceneName() : "";

            var houses = dm.PurchasableHouses()
                .Where(h => h != null && h.useInGame && !h.IsNullHouse && h.GetUniqSceneName() != "" && h.GetUniqSceneName() != officeScene)
                .OrderBy(h => h.order).ThenBy(h => h.GetUniqSceneName())
                .ToList();
            if (houses.Count == 0) return null;
            _deedHouses = houses;
            WriteHouseList(houses, officeScene);
            return _deedHouses;
        }

        /// <summary>Writes the deed -> house mapping so the item names in the apworld can be matched to real houses.</summary>
        private static void WriteHouseList(List<HouseInfo> houses, string officeScene)
        {
            if (_houseListWritten) return;
            _houseListWritten = true;
            var sb = new StringBuilder();
            sb.AppendLine($"Starting office (not a deed): {officeScene}");
            for (int i = 0; i < houses.Count; i++)
            {
                var h = houses[i];
                string deed = i < DeedCount ? $"Deed #{i + 1:00} (item {DeedBase + i})" : "no deed (never for sale)";
                sb.AppendLine($"{deed}: scene={h.GetUniqSceneName()} name={h.displayName} order={h.order} cost={h.cost}");
            }
            try { File.WriteAllText(Path.Combine(Paths.ConfigPath, "HouseFlipperAP_houses.txt"), sb.ToString()); } catch { }
            Log.LogInfo("Deed -> house mapping:\n" + sb);
        }

        private static HashSet<string> DeededScenes()
        {
            var set = new HashSet<string>();
            var houses = DeedHouses();
            if (houses == null) return set;
            foreach (int d in UnlockedDeedIndices)
                if (d >= 0 && d < houses.Count) set.Add(houses[d].GetUniqSceneName());
            return set;
        }

        // ------------------------------------------------------------------ patches
        private static bool IsGatedTool(int toolVal)
        {
            return toolVal == 2 || toolVal == 4 || toolVal == 5 || toolVal == 6 || toolVal == 7 || toolVal == 8 || toolVal == 9 || toolVal == 10;
        }

        public static bool BlockVanillaUnlock() => !Connected;

        public static bool OnToolsChooserGate(object[] __args)
        {
            if (!Connected || __args == null || __args.Length == 0) return true;
            try
            {
                int toolVal = Convert.ToInt32(__args[0]);
                if (IsGatedTool(toolVal) && !UnlockedToolEnums.Contains(toolVal))
                    return false;
            }
            catch { }
            return true;
        }

        public static void OnIsToolUnlocked(object[] __args, ref bool __result)
        {
            if (!Connected || __args == null || __args.Length == 0) return;
            int toolVal = Convert.ToInt32(__args[0]);
            if (toolVal == 1) __result = true;
            else if (IsGatedTool(toolVal)) __result = UnlockedToolEnums.Contains(toolVal);
        }

        public static void OnIsHouseUnlocked(object[] __args, ref bool __result)
        {
            if (!Connected || __args == null || __args.Length == 0 || !(__args[0] is HouseInfo house)) return;
            if (DeedHouses() == null) return;
            __result = DeededScenes().Contains(house.GetUniqSceneName());
        }

        // ------------------------------------------------------------------ checks
        public static void SendCheck(long id)
        {
            if (!Connected) return;
            if (CheckedLocations.Add(id))
                Outgoing.Enqueue("[{\"cmd\":\"LocationChecks\",\"locations\":[" + id + "]}]");
        }

        /// <summary>Contract checks come from the save's order progress, so they survive restarts and reconnects.</summary>
        private static void ScanContracts()
        {
            var orders = Progress?.ordersProgress;
            if (orders == null) return;
            int[] done = orders.GetDoneOrderIds();
            for (int i = 0; i < Math.Min(ContractCount, done.Length); i++) SendCheck(ContractBase + i);
            int full = done.Count(id => { try { return orders.GetCompletion(id) >= 100; } catch { return false; } });
            for (int i = 0; i < Math.Min(ContractCount, full); i++) SendCheck(FullCompleteBase + i);
        }

        // ------------------------------------------------------------------ main loop
        private void Update()
        {
            if (Input.GetKeyDown(KeyCode.F1)) _showConnGui = !_showConnGui;
            if (Input.GetKeyDown(KeyCode.Tab)) GUI.FocusControl(null);

            while (ItemPackets.TryDequeue(out var pkt)) HandleItems(pkt.index, pkt.items);

            _scanTimer += Time.unscaledDeltaTime;
            _locTimer += Time.unscaledDeltaTime;
            if (_scanTimer >= 0.4f)
            {
                _scanTimer = 0f;
                bool inGame = Connected && InGame();
                if (inGame)
                {
                    PayOneShotItems();
                    if (_toolsDirty || !_wasInGame) { _toolsDirty = false; SyncUnlockedToolsToWheel(); }
                    SyncSkillsAndPerks();
                    GrantDeededHouses();
                    CheckGoalCompletion();
                    if (_pendingCash > 0.0 && Progress != null) { double amt = _pendingCash; _pendingCash = 0.0; GrantCash(amt); }
                }
                _wasInGame = inGame;
            }
            if (_locTimer >= 2f && Connected)
            {
                _locTimer = 0f;
                if (InGame()) ScanContracts();
            }
        }

        // The main menu has the last profile loaded, so nothing may touch a profile until you're actually playing it.
        private static bool _toolsDirty, _wasInGame;

        private static bool InGame()
        {
            if (UnityEngine.SceneManagement.SceneManager.GetActiveScene().name == "scn_Start") return false;
            var gm = Gm;
            return gm != null && gm.laptopControllerExist;
        }

        // The game stores money in zloty and shows it in dollars at this rate. Item and goal amounts are in dollars.
        private const double ZlotyPerDollar = 3.5651;

        private static void PayOneShotItems()
        {
            if (AllItems.Count <= _appliedItems) return;
            for (int i = _appliedItems; i < AllItems.Count; i++)
            {
                long id = AllItems[i];
                if (id == 20060) GrantCash(500.0);
                else if (id == 20061) GrantCash(1500.0);
                else if (id == 20062) GrantCash(5000.0);
            }
            _appliedItems = AllItems.Count;
            SaveState();
        }

        private void HandleItems(int index, List<long> items)
        {
            if (index == 0) AllItems.Clear();
            if (index != AllItems.Count)
            {
                Outgoing.Enqueue("[{\"cmd\":\"Sync\"}]");   // missed a packet: ask for the full list again
                return;
            }
            AllItems.AddRange(items);
            RebuildUnlocks();

            _toolsDirty = true;   // applied by Update once you are in a game
        }

        private static void RebuildUnlocks()
        {
            UnlockedToolEnums = new HashSet<int> { 0, 1, 3 };
            UnlockedDeedIndices = new HashSet<int>();
            GrantedPerks = new Dictionary<string, int>();
            foreach (long itemId in AllItems)
            {
                if (itemId == 20010) UnlockedToolEnums.Add(10);
                else if (itemId == 20011) UnlockedToolEnums.Add(2);
                else if (itemId == 20012) { UnlockedToolEnums.Add(7); UnlockedToolEnums.Add(8); UnlockedToolEnums.Add(9); }
                else if (itemId == 20013) UnlockedToolEnums.Add(6);
                else if (itemId == 20014) { UnlockedToolEnums.Add(4); UnlockedToolEnums.Add(5); }
                else if (itemId >= DeedBase && itemId < DeedBase + DeedCount) UnlockedDeedIndices.Add((int)(itemId - DeedBase));
                else
                {
                    int pIdx = (int)(itemId - 20020);
                    if (pIdx >= 0 && pIdx < PerkTargets.Length)
                    {
                        string key = PerkTargets[pIdx].catField + "." + PerkTargets[pIdx].perkField;
                        GrantedPerks[key] = Math.Min(3, (GrantedPerks.TryGetValue(key, out int lvl) ? lvl : 0) + 1);
                    }
                }
            }
        }

        /// <summary>A received deed puts the house in your owned list (once: selling it later is respected).</summary>
        private static void GrantDeededHouses()
        {
            if (!Connected) return;
            var hp = Progress?.housesProgress;
            if (hp == null) return;
            foreach (string scene in DeededScenes())
            {
                if (hp.boughtHouseScenes.Contains(scene) || hp.soldHouseScenes.Contains(scene)) continue;
                if (hp.rentedHouseScenes != null && hp.rentedHouseScenes.Keys.Any(k => k == scene || k.StartsWith(scene + "_"))) continue;
                hp.MarkAsBought(scene);
                Log.LogInfo($"Deed received: {scene} is now yours.");
            }
        }

        private static void SyncUnlockedToolsToWheel()
        {
            var progObj = GetLivePlayerProgress();
            if (progObj == null) return;
            var atField = progObj.GetType().GetField("avaialbleTools", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            var atObj = atField?.GetValue(progObj);
            var listField = atObj?.GetType().GetField("tools", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            var asm = typeof(HouseInfo).Assembly;
            if (listField?.GetValue(atObj) is IList toolList)
            {
                var enumType = asm.GetType("UnlockedTools")?.GetMethod("IsToolUnlocked")?.GetParameters()[0]?.ParameterType;
                if (enumType != null)
                {
                    foreach (int tv in UnlockedToolEnums)
                    {
                        object enumVal = Enum.ToObject(enumType, tv);
                        if (!toolList.Contains(enumVal)) toolList.Add(enumVal);
                    }
                }
            }
            var tcType = asm.GetType("Assets.Code.Player.Tools.ToolsChooser");
            var tcObj = tcType != null ? FindObjectOfType(tcType) : null;
            var mUpd = tcType?.GetMethod("UpdateAvailableTools", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            if (tcObj != null) mUpd?.Invoke(tcObj, null);
        }

        private static double GetCash()
        {
            var progObj = GetLivePlayerProgress();
            var mpObj = progObj?.GetType().GetField("moneyProgress", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(progObj);
            var mField = mpObj?.GetType().GetField("_money", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            return mField != null ? Convert.ToDouble(mField.GetValue(mpObj)) : 0.0;
        }

        /// <summary>Net worth = cash + the listed price of every house you own.</summary>
        private static long GetCurrentNetWorth()
        {
            double total = GetCash();
            var hp = Progress?.housesProgress;
            var dm = Gm?.dataManager;
            if (hp != null && dm != null)
            {
                foreach (string scene in hp.boughtHouseScenes)
                {
                    try { var h = dm.GetHouseBySceneName(scene); if (h != null) total += h.cost; } catch { }
                }
            }
            return Math.Max(0L, (long)total);
        }

        private static long GoalMoney() => _legacyNetWorth ? GetCurrentNetWorth() : Math.Max(0L, (long)(GetCash() / ZlotyPerDollar));

        private static void GrantCash(double amount)
        {
            var progObj = GetLivePlayerProgress();
            if (progObj == null) { _pendingCash += amount; return; }
            var mpObj = progObj.GetType().GetField("moneyProgress", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(progObj);
            var mField = mpObj?.GetType().GetField("_money", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
            if (mField != null) mField.SetValue(mpObj, Convert.ToDouble(mField.GetValue(mpObj)) + amount * ZlotyPerDollar);
            else _pendingCash += amount;
        }

        private static readonly (string catField, string perkField)[] PerkTargets = new[]
        {
            ("cleaning", "fastHands"), ("cleaning", "longDistance"), ("cleaning", "eyeOfTheMotherInLaw"),
            ("demolition", "tempo"), ("demolition", "muscle"), ("demolition", "biggerHammer"),
            ("painting", "paintingBase"), ("painting", "fastHands"), ("painting", "paintMore"),
            ("handyman", "fitter"), ("handyman", "plasterer"), ("handyman", "tiler"),
            ("building", "bricklayer"), ("building", "mason"), ("building", "fixer"),
            ("negotiation", "negotiatePrice"), ("negotiation", "fasterOrder"), ("negotiation", "higherPayment")
        };

        private void CheckGoalCompletion()
        {
            if (!Connected || GoalSent) return;
            int contractsDone = Progress?.ordersProgress?.DoneCount ?? 0;
            bool won = (GoalMode == 0 && GoalMoney() >= CashTarget) ||
                       (GoalMode == 1 && contractsDone >= ContractsToWin) ||
                       (GoalMode == 2 && UnlockedDeedIndices.Count >= DeedCount);
            if (won)
            {
                GoalSent = true;
                Outgoing.Enqueue("[{\"cmd\":\"StatusUpdate\",\"status\":30}]");
                _status = "GOAL COMPLETE! Victory Sent!";
            }
        }

        private void SyncSkillsAndPerks()
        {
            if (!Connected) return;     // never change the perks of a profile that isn't in this multiworld
            var skillsObj = GetLiveSkillsObject();
            if (skillsObj == null) return;

            var skillsType = skillsObj.GetType();
            foreach (var t in PerkTargets)
            {
                var catObj = skillsType.GetField(t.catField, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(skillsObj);
                if (catObj == null) continue;
                var perkF = catObj.GetType().GetField(t.perkField, BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                if (perkF != null && perkF.FieldType == typeof(int))
                {
                    int allowed = GrantedPerks.TryGetValue(t.catField + "." + t.perkField, out int lvl) ? lvl : 0;
                    if ((int)perkF.GetValue(catObj) != allowed) perkF.SetValue(catObj, allowed);
                }
            }

            if (skillsType.GetField("skillCategories", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(skillsObj) is IEnumerable cats)
            {
                foreach (var cat in cats)
                {
                    if (cat == null) continue;
                    var availField = cat.GetType().GetField("numberOfPerksAvailable", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance);
                    if (availField == null || (int)availField.GetValue(cat) <= 0) continue;
                    availField.SetValue(cat, 0);
                    if (_baselineCleared && Time.timeSinceLevelLoad >= 5f && Time.unscaledTime - LastPerkCheckTime >= 2.0f && _perkChecks < PerkCheckCount)
                    {
                        LastPerkCheckTime = Time.unscaledTime;
                        ScaleConfigFields(cat, 2.2f);
                        var cfgObj = cat.GetType().GetField("skillProgressConfiguration", BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance)?.GetValue(cat);
                        if (cfgObj != null) ScaleConfigFields(cfgObj, 2.2f);
                        SendCheck(PerkBase + _perkChecks++);
                        SaveState();
                    }
                }
                _baselineCleared = true;
            }
        }

        private static void ScaleConfigFields(object targetObj, float mult)
        {
            var skip = new HashSet<string> { "numberOfPerksAvailable", "fastHands", "longDistance", "eyeOfTheMotherInLaw", "tempo", "muscle",
                "biggerHammer", "paintingBase", "paintMore", "fitter", "plasterer", "tiler", "bricklayer", "mason", "fixer",
                "negotiatePrice", "fasterOrder", "higherPayment" };
            foreach (var cf in targetObj.GetType().GetFields(BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance))
            {
                if (skip.Contains(cf.Name)) continue;
                if (cf.FieldType == typeof(int))
                {
                    int val = (int)cf.GetValue(targetObj);
                    if (val > 0 && val < 500000) cf.SetValue(targetObj, (int)Math.Ceiling(val * mult));
                }
                else if (cf.FieldType == typeof(float))
                {
                    float val = (float)cf.GetValue(targetObj);
                    if (val > 0f && val < 500000f) cf.SetValue(targetObj, val * mult);
                }
            }
        }

        // ------------------------------------------------------------------ persisted state
        private static string StatePath()
        {
            string safe = Regex.Replace(_seed + "_" + _slotName, "[^A-Za-z0-9_-]", "_");
            return Path.Combine(Paths.ConfigPath, $"HouseFlipperAP_{safe}.txt");
        }

        private static void LoadState()
        {
            _appliedItems = 0; _perkChecks = 0;
            try
            {
                if (!File.Exists(StatePath())) return;
                foreach (var line in File.ReadAllLines(StatePath()))
                {
                    var kv = line.Split('=');
                    if (kv.Length != 2) continue;
                    if (kv[0] == "appliedItems") int.TryParse(kv[1], out _appliedItems);
                    else if (kv[0] == "perkChecks") int.TryParse(kv[1], out _perkChecks);
                }
            }
            catch { }
        }

        private static void SaveState()
        {
            try { File.WriteAllText(StatePath(), $"appliedItems={_appliedItems}\nperkChecks={_perkChecks}\n"); } catch { }
        }

        // ------------------------------------------------------------------ UI
        private string GetGoalProgressText()
        {
            if (GoalMode == 0)
            {
                long money = GoalMoney();
                int pct = (int)Math.Min(100, (money * 100) / Math.Max(1, CashTarget));
                return $"{(_legacyNetWorth ? "Net Worth" : "Cash")}: ${money:N0} / ${CashTarget:N0} ({pct}%)";
            }
            if (GoalMode == 1) return $"Contracts Completed: {Progress?.ordersProgress?.DoneCount ?? 0} / {ContractsToWin}";
            return $"Property Deeds: {UnlockedDeedIndices.Count} / {DeedCount}";
        }

        private void OnGUI()
        {
            GUI.depth = -1000;
            float rx = Screen.width - 315f;
            GUI.Box(new Rect(rx, 15, 300, 102), "Archipelago Goal Progress");
            GUI.Label(new Rect(rx + 12, 38, 276, 22), GetGoalProgressText());
            GUI.Label(new Rect(rx + 12, 60, 276, 22), $"Deeds: {UnlockedDeedIndices.Count}/{DeedCount}");
            GUI.Label(new Rect(rx + 12, 82, 276, 22), $"AP Items Received: {AllItems.Count}");

            if (!_showConnGui) return;
            GUI.Box(new Rect(15, 15, 300, 175), "House Flipper Connection (F1)");
            GUI.Label(new Rect(25, 38, 280, 22), _status);
            _url = GUI.TextField(new Rect(25, 62, 280, 24), _url);
            _slot = GUI.TextField(new Rect(25, 90, 280, 24), _slot);
            _pass = GUI.PasswordField(new Rect(25, 118, 280, 24), _pass, '*');
            if (GUI.Button(new Rect(25, 148, 280, 28), Connected ? "Connected (Reconnect)" : "Connect"))
            {
                _baselineCleared = false;
                GUI.FocusControl(null);
                _ = ConnectLoopAsync(_url, _slot, _pass);
            }
        }

        // ------------------------------------------------------------------ network
        private static string JsonEscape(string s) => (s ?? "").Replace("\\", "\\\\").Replace("\"", "\\\"");

        /// <summary>Splits a server message into its packets' text (top-level objects of the JSON array).</summary>
        private static IEnumerable<string> SplitPackets(string raw)
        {
            int depth = 0, start = -1; bool inStr = false, esc = false;
            for (int i = 0; i < raw.Length; i++)
            {
                char c = raw[i];
                if (inStr) { if (esc) esc = false; else if (c == '\\') esc = true; else if (c == '"') inStr = false; continue; }
                if (c == '"') inStr = true;
                else if (c == '{') { if (depth == 1) start = i; depth++; }
                else if (c == '}') { depth--; if (depth == 1 && start >= 0) { yield return raw.Substring(start, i - start + 1); start = -1; } }
                else if (c == '[') { if (depth == 0) depth = 1; else depth++; }
                else if (c == ']') depth--;
            }
        }

        private void HandlePacket(string pkt, string slot)
        {
            if (pkt.Contains("\"cmd\":\"RoomInfo\"") || pkt.Contains("\"cmd\": \"RoomInfo\""))
            {
                var ms = Regex.Match(pkt, "\"seed_name\"\\s*:\\s*\"([^\"]*)\"");
                if (ms.Success) _seed = ms.Groups[1].Value;
            }
            else if (Regex.IsMatch(pkt, "\"cmd\"\\s*:\\s*\"Connected\""))
            {
                _slotName = slot;
                LoadState();
                CheckedLocations.Clear();
                var mcl = Regex.Match(pkt, "\"checked_locations\"\\s*:\\s*\\[([^\\]]*)\\]");
                if (mcl.Success)
                    foreach (var part in mcl.Groups[1].Value.Split(','))
                        if (long.TryParse(part.Trim(), out long l)) CheckedLocations.Add(l);
                var mg = Regex.Match(pkt, "\"goal\"\\s*:\\s*(\\d+)");
                if (mg.Success) int.TryParse(mg.Groups[1].Value, out GoalMode);
                var mt = Regex.Match(pkt, "\"cash_target\"\\s*:\\s*(\\d+)");
                var mn = Regex.Match(pkt, "\"net_worth_target\"\\s*:\\s*(\\d+)");
                _legacyNetWorth = !mt.Success && mn.Success;
                if (mt.Success) long.TryParse(mt.Groups[1].Value, out CashTarget);
                else if (mn.Success) long.TryParse(mn.Groups[1].Value, out CashTarget);
                var mc = Regex.Match(pkt, "\"contracts_to_win\"\\s*:\\s*(\\d+)");
                if (mc.Success) int.TryParse(mc.Groups[1].Value, out ContractsToWin);
                GoalSent = false;
                Connected = true;
                SaveConnection(slot);
                _status = "Connected as " + slot + "!";
            }
            else if (Regex.IsMatch(pkt, "\"cmd\"\\s*:\\s*\"ReceivedItems\""))
            {
                var mi = Regex.Match(pkt, "\"index\"\\s*:\\s*(\\d+)");
                int index = mi.Success ? int.Parse(mi.Groups[1].Value) : 0;
                var items = new List<long>();
                foreach (Match m in Regex.Matches(pkt, "\"item\"\\s*:\\s*(\\d+)"))
                    if (long.TryParse(m.Groups[1].Value, out long itemId)) items.Add(itemId);
                ItemPackets.Enqueue((index, items));
            }
            else if (Regex.IsMatch(pkt, "\"cmd\"\\s*:\\s*\"ConnectionRefused\""))
            {
                _refused = true;
                _status = "Refused: " + Regex.Match(pkt, "\"errors\"\\s*:\\s*\\[([^\\]]*)\\]").Groups[1].Value;
            }
        }

        // Keeps the connection alive: tries wss then ws when no scheme is given, and retries until refused or replaced.
        private int _generation;
        private volatile bool _refused;
        private ClientWebSocket _ws;

        // The address and slot are remembered once a connection works. The password never is.
        private static string ConnectionPath => Path.Combine(Paths.ConfigPath, "HouseFlipperAP_connection.txt");

        private void LoadConnection()
        {
            try
            {
                var lines = File.ReadAllLines(ConnectionPath);
                if (lines.Length >= 2 && lines[0].Trim().Length > 0) { _url = lines[0].Trim(); _slot = lines[1].Trim(); }
            }
            catch { }
        }

        private void SaveConnection(string slot)
        {
            try { File.WriteAllLines(ConnectionPath, new[] { _url.Trim(), slot }); } catch { }
        }

        private async Task ConnectLoopAsync(string url, string slot, string pass)
        {
            url = url.Trim();
            slot = slot.Trim();
            if (string.IsNullOrWhiteSpace(slot)) { _status = "Enter your slot name first."; return; }
            if (url.EndsWith(":")) { _status = "Add the room's port after the colon."; return; }
            int generation = ++_generation;
            _refused = false;
            Connected = false;
            try { _ws?.Abort(); } catch { }
            string[] urls = url.Contains("://") ? new[] { url } : new[] { "wss://" + url, "ws://" + url };
            int attempt = 0, wait = 2;
            while (generation == _generation && !_refused)
            {
                await RunSessionAsync(urls[attempt % urls.Length], slot, pass);
                if (generation != _generation) return;
                bool hadLogin = Connected;
                Connected = false;
                if (_refused) return;
                if (hadLogin) wait = 2; else attempt++;
                _status = $"Connection lost. Retrying in {wait}s...";
                await Task.Delay(wait * 1000);
                wait = Math.Min(wait * 2, 30);
            }
        }

        private async Task RunSessionAsync(string url, string slot, string pass)
        {
            ClientWebSocket ws = null;
            try
            {
                _status = "Connecting...";
                ws = _ws = new ClientWebSocket();
                await ws.ConnectAsync(new Uri(url), CancellationToken.None);
                string pkt = "[{\"cmd\":\"Connect\",\"password\":\"" + JsonEscape(pass) + "\",\"game\":\"House Flipper\",\"name\":\"" + JsonEscape(slot) +
                             "\",\"uuid\":\"hf-ap-" + JsonEscape(slot) + "\",\"version\":{\"major\":0,\"minor\":6,\"build\":0,\"class\":\"Version\"},\"items_handling\":7,\"tags\":[\"AP\"],\"slot_data\":true}]";
                await ws.SendAsync(new ArraySegment<byte>(Encoding.UTF8.GetBytes(pkt)), WebSocketMessageType.Text, true, CancellationToken.None);

                _ = Task.Run(async () =>
                {
                    while (ws.State == WebSocketState.Open)
                    {
                        while (Outgoing.TryDequeue(out var msg))
                            await ws.SendAsync(new ArraySegment<byte>(Encoding.UTF8.GetBytes(msg)), WebSocketMessageType.Text, true, CancellationToken.None);
                        await Task.Delay(100);
                    }
                });

                var buf = new byte[65536];
                while (ws.State == WebSocketState.Open && !_refused)
                {
                    var bytes = new List<byte>();
                    WebSocketReceiveResult res;
                    do
                    {
                        res = await ws.ReceiveAsync(new ArraySegment<byte>(buf), CancellationToken.None);
                        bytes.AddRange(new ArraySegment<byte>(buf, 0, res.Count));
                    } while (!res.EndOfMessage);
                    string raw = Encoding.UTF8.GetString(bytes.ToArray());   // decode whole message (multi-byte chars can span frames)
                    foreach (var p in SplitPackets(raw)) HandlePacket(p, slot);
                }
                try { ws.Abort(); } catch { }
                if (!_refused) _status = "Disconnected";
            }
            catch (Exception ex) { _status = "Err: " + ex.Message; }
        }
    }
}
