// Graveyard Keeper Archipelago plugin (BepInEx 5 + Harmony).
//
// Checks: a tech in GameSave.unlocked_techs (location 10000 + its index in slot_data "tech_ids"), and a cleared
//         dungeon floor (location 11000 + floor). Both are read from the live save, so a check can only come from
//         something you really have: loading a game never floods the server.
// Items:  "Tech Branch: X" (20001-20008) unlocks buying techs in that branch (GameSave.CanBuyTech is patched);
//         tech points (20021-20023) and money (20030-20032) are paid once per seed and slot.
// Goal:   Scholar = own tech_count_goal techs that are checks; Dungeon Delver = clear floor 15;
//         Story Ending = the ending credits roll (CreditsGUI.OpenScrolling, which only the ending script calls;
//         the main menu's Credits button uses Open). Remembered in a file, so a disconnect during the credits is fine.
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.WebSockets;
using System.Reflection;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using BepInEx;
using HarmonyLib;
using Newtonsoft.Json.Linq;
using DungeonGenerator;
using UnityEngine;

namespace GraveyardKeeperArchipelago
{
    [BepInPlugin("com.ioicaleb.graveyardkeeper.ap", "Graveyard Keeper Archipelago", "2.0.0")]
    public class Plugin : BaseUnityPlugin
    {
        const long TechBase = 10000, DungeonBase = 11000, BranchItemBase = 20000;
        const int DungeonFloors = 15;

        // ---- multiworld state (written by the socket thread, read on the main thread under Lock) ----
        static readonly object Lock = new object();
        public static bool Connected;
        public static volatile bool Refused;
        static string _seed = "", _slot = "";
        static readonly List<long> Received = new List<long>();
        static readonly HashSet<long> ServerChecked = new HashSet<long>();
        static readonly HashSet<long> SeedLocations = new HashSet<long>();
        static List<string> _techIds = new List<string>();
        static List<int> _techBranches = new List<int>();
        static readonly HashSet<int> StartBranches = new HashSet<int>();
        static int _goal, _techGoal = 60;

        // derived on the main thread
        public static readonly HashSet<int> OpenBranches = new HashSet<int>();
        static readonly Dictionary<string, int> BranchOfTech = new Dictionary<string, int>();
        static readonly HashSet<long> Sent = new HashSet<long>();
        static bool _goalSent;
        public static readonly ConcurrentQueue<string> Outgoing = new ConcurrentQueue<string>();
        public static string Status = "Disconnected (F1 to toggle)";

        static readonly FieldInfo SavedDungeonsField = AccessTools.Field(typeof(SavedDungeonsList), "_saved_dungeons");
        static float _nextScan;

        void Awake()
        {
            var go = new GameObject("GkApOverlay");
            go.hideFlags = HideFlags.HideAndDontSave;
            DontDestroyOnLoad(go);
            go.AddComponent<ApOverlay>();
            new Harmony("com.ioicaleb.graveyardkeeper.ap").Patch(
                AccessTools.Method(typeof(GameSave), nameof(GameSave.CanBuyTech)),
                postfix: new HarmonyMethod(typeof(Plugin), nameof(CanBuyTechPostfix)));
            new Harmony("com.ioicaleb.graveyardkeeper.ap.ending").Patch(
                AccessTools.Method(typeof(CreditsGUI), nameof(CreditsGUI.OpenScrolling)),
                prefix: new HarmonyMethod(typeof(Plugin), nameof(EndingCreditsPrefix)));
            Logger.LogInfo("Graveyard Keeper Archipelago loaded");
        }

        // Tech branches you haven't received can't be bought (only while connected, so an offline game plays normally).
        static void CanBuyTechPostfix(string tech_id, ref bool __result)
        {
            if (!__result || !Connected) return;
            if (BranchOfTech.TryGetValue(tech_id, out int branch) && !OpenBranches.Contains(branch)) __result = false;
        }

        // The story ending: the ending script stops the game and rolls the credits with OpenScrolling.
        static string EndingPath => Path.Combine(Paths.ConfigPath, $"GraveyardKeeperAP_{_seed}_{_slot}_ending.txt");
        static bool _endingReached;

        static void EndingCreditsPrefix()
        {
            _endingReached = true;
            try { File.WriteAllText(EndingPath, "ending reached"); } catch { }
            Debug.Log("[GK AP] Story ending reached");
        }

        static void SendStoryGoalIfDone()
        {
            int goal;
            lock (Lock) goal = _goal;
            if (goal != 2 || _goalSent) return;
            if (!_endingReached) { try { _endingReached = File.Exists(EndingPath); } catch { } }
            if (!_endingReached) return;
            _goalSent = true;
            Outgoing.Enqueue("[{\"cmd\":\"StatusUpdate\",\"status\":30}]");
        }

        // called once a frame by the overlay (a DontDestroyOnLoad object, so it survives scene changes)
        public static void Tick()
        {
            if (Time.unscaledTime < _nextScan) return;
            _nextScan = Time.unscaledTime + 1f;
            if (!Connected) return;
            RebuildFromServer();
            SendStoryGoalIfDone();          // before the game-started check: the ending stops the game
            var game = MainGame.me;
            if (!MainGame.game_started || game == null || game.save == null || game.player == null) return;
            try
            {
                ApplyOneShotItems(game);
                ScanChecks(game.save);
            }
            catch (Exception e) { Debug.LogError("[GK AP] " + e); }
        }

        static void RebuildFromServer()
        {
            lock (Lock)
            {
                BranchOfTech.Clear();
                for (int i = 0; i < _techIds.Count && i < _techBranches.Count; i++) BranchOfTech[_techIds[i]] = _techBranches[i];
                OpenBranches.Clear();
                foreach (int b in StartBranches) OpenBranches.Add(b);
                foreach (long id in Received)
                    if (id > BranchItemBase && id <= BranchItemBase + 8) OpenBranches.Add((int)(id - BranchItemBase));
            }
        }

        // Points and money: paid once. The count already paid is kept per seed + slot in BepInEx/config.
        static string StatePath => Path.Combine(Paths.ConfigPath, $"GraveyardKeeperAP_{_seed}_{_slot}.txt");

        static void ApplyOneShotItems(MainGame game)
        {
            List<long> items;
            lock (Lock) items = new List<long>(Received);
            int done = 0;
            try { if (File.Exists(StatePath)) int.TryParse(File.ReadAllText(StatePath).Trim(), out done); } catch { }
            if (done >= items.Count) return;
            for (int i = done; i < items.Count; i++)
            {
                switch (items[i])
                {
                    case 20021: game.player.AddToParams("r", 10f); break;
                    case 20022: game.player.AddToParams("g", 10f); break;
                    case 20023: game.player.AddToParams("b", 10f); break;
                    case 20030: game.player.AddToParams("money", 1500f); break;   // 15 silver (money is in copper)
                    case 20031: game.player.AddToParams("money", 50f); break;
                    case 20032: game.player.AddToParams("money", 10000f); break;  // 1 gold
                }
            }
            try { File.WriteAllText(StatePath, items.Count.ToString()); } catch { }
        }

        static void ScanChecks(GameSave save)
        {
            var found = new List<long>();
            List<string> techIds;
            lock (Lock) techIds = new List<string>(_techIds);
            int owned = 0;
            for (int i = 0; i < techIds.Count; i++)
            {
                if (!save.unlocked_techs.Contains(techIds[i])) continue;
                long loc = TechBase + i;
                bool inSeed;
                lock (Lock) inSeed = SeedLocations.Contains(loc);
                if (!inSeed) continue;
                owned++;
                found.Add(loc);
            }
            // dungeon floors: read the saved list directly (GetSavedDungeon would create missing floors)
            var floors = SavedDungeonsField?.GetValue(save.dungeons) as System.Collections.IList;
            int cleared = 0;
            if (floors != null)
                for (int n = 1; n <= Math.Min(DungeonFloors, floors.Count); n++)
                    if (floors[n - 1] is SavedDungeon d && d.is_completed) { found.Add(DungeonBase + n); cleared = Math.Max(cleared, n); }

            var fresh = found.Where(l => !Sent.Contains(l)).ToList();
            lock (Lock) fresh = fresh.Where(l => !ServerChecked.Contains(l)).ToList();
            if (fresh.Count > 0)
            {
                foreach (long l in fresh) Sent.Add(l);
                Outgoing.Enqueue("[{\"cmd\":\"LocationChecks\",\"locations\":[" + string.Join(",", fresh) + "]}]");
            }

            int goal, techGoal;
            lock (Lock) { goal = _goal; techGoal = _techGoal; }
            bool won = goal == 1 ? cleared >= DungeonFloors : goal == 0 && owned >= techGoal;
            Status = (goal == 1 ? $"Goal: dungeon floor {cleared}/{DungeonFloors}"
                      : goal == 2 ? "Goal: reach the story ending"
                      : $"Goal: {owned}/{techGoal} techs")
                     + $" | branches open: {string.Join(", ", OpenBranches.OrderBy(b => b))}";
            if (won && !_goalSent)
            {
                _goalSent = true;
                Outgoing.Enqueue("[{\"cmd\":\"StatusUpdate\",\"status\":30}]");
            }
        }

        // ---- packets from the server (socket thread) ----
        public static void HandlePacket(JObject p)
        {
            string cmd = (string)p["cmd"];
            lock (Lock)
            {
                if (cmd == "RoomInfo") _seed = (string)p["seed_name"] ?? "";
                else if (cmd == "Connected")
                {
                    Connected = true;
                    _goalSent = false;
                    _endingReached = false;
                    Sent.Clear();
                    ServerChecked.Clear(); SeedLocations.Clear(); Received.Clear();
                    foreach (var l in p["checked_locations"] ?? new JArray()) { ServerChecked.Add((long)l); SeedLocations.Add((long)l); }
                    foreach (var l in p["missing_locations"] ?? new JArray()) SeedLocations.Add((long)l);
                    var sd = p["slot_data"] as JObject ?? new JObject();
                    _goal = (int?)sd["goal"] ?? 0;
                    _techGoal = (int?)sd["tech_count_goal"] ?? 60;
                    _techIds = sd["tech_ids"]?.Select(x => (string)x).ToList() ?? new List<string>();
                    _techBranches = sd["tech_branches"]?.Select(x => (int)x).ToList() ?? new List<int>();
                    StartBranches.Clear();
                    foreach (var b in sd["start_branches"] ?? new JArray()) StartBranches.Add((int)b);
                }
                else if (cmd == "ReceivedItems")
                {
                    int index = (int?)p["index"] ?? 0;
                    if (index == 0) Received.Clear();
                    if (index != Received.Count) { Outgoing.Enqueue("[{\"cmd\":\"Sync\"}]"); return; }
                    foreach (var it in p["items"] ?? new JArray()) Received.Add((long)it["item"]);
                }
            }
            if (cmd == "ConnectionRefused") Refused = true;
            if (cmd == "ConnectionRefused") Status = "Refused: " + string.Join(", ", (p["errors"] ?? new JArray()).Select(e => (string)e));
        }

        public static void SetSlot(string slot) { lock (Lock) _slot = slot; }
    }

    public class ApOverlay : MonoBehaviour
    {
        bool _show = true;
        string _url = "archipelago.gg:", _slot = "", _pass = "";
        ClientWebSocket _ws;

        // The address and slot are remembered once a connection works. The password never is.
        static string ConnectionPath => Path.Combine(Paths.ConfigPath, "GraveyardKeeperAP_connection.txt");

        void LoadConnection()
        {
            try
            {
                var lines = File.ReadAllLines(ConnectionPath);
                if (lines.Length >= 2 && lines[0].Trim().Length > 0) { _url = lines[0].Trim(); _slot = lines[1].Trim(); }
            }
            catch { }
        }

        void SaveConnection(string slot)
        {
            try { File.WriteAllLines(ConnectionPath, new[] { _url.Trim(), slot }); } catch { }
        }

        void Awake() => LoadConnection();

        void Update()
        {
            if (Input.GetKeyDown(KeyCode.F1)) _show = !_show;
            Plugin.Tick();
        }

        void OnGUI()
        {
            if (!_show) return;
            GUI.depth = -1000;
            GUI.Box(new Rect(15, 15, 320, 200), "Graveyard Keeper Archipelago (F1)");
            GUI.Label(new Rect(25, 38, 300, 40), Plugin.Status);
            _url = GUI.TextField(new Rect(25, 82, 300, 24), _url);
            _slot = GUI.TextField(new Rect(25, 110, 300, 24), _slot);
            _pass = GUI.PasswordField(new Rect(25, 138, 300, 24), _pass, '*');
            if (GUI.Button(new Rect(25, 170, 300, 30), Plugin.Connected ? "Reconnect" : "Connect"))
                _ = Connect(_url, _slot, _pass);
        }

        // Keeps the connection alive: tries wss then ws when no scheme is given, and retries until refused or replaced.
        int _generation;

        async Task Connect(string url, string slot, string pass)
        {
            if (string.IsNullOrWhiteSpace(slot)) { Plugin.Status = "Enter your slot name first."; return; }
            url = url.Trim();
            slot = slot.Trim();
            if (url.EndsWith(":")) { Plugin.Status = "Add the room's port after the colon."; return; }
            int generation = ++_generation;
            Plugin.Refused = false;
            string[] urls = url.Contains("://") ? new[] { url } : new[] { "wss://" + url, "ws://" + url };
            int attempt = 0, wait = 2;
            while (generation == _generation && !Plugin.Refused)
            {
                await RunSession(urls[attempt % urls.Length], slot, pass);
                if (generation != _generation) return;
                bool hadLogin = Plugin.Connected;
                Plugin.Connected = false;
                if (Plugin.Refused) return;
                if (hadLogin) wait = 2; else attempt++;
                Plugin.Status = $"Connection lost. Retrying in {wait}s...";
                await Task.Delay(wait * 1000);
                wait = Math.Min(wait * 2, 30);
            }
        }

        async Task RunSession(string url, string slot, string pass)
        {
            ClientWebSocket ws = null;
            try
            {
                Plugin.Status = "Connecting...";
                Plugin.Connected = false;
                try { _ws?.Abort(); } catch { }
                ws = _ws = new ClientWebSocket();
                await ws.ConnectAsync(new Uri(url), CancellationToken.None);
                Plugin.SetSlot(slot);
                var connect = new JObject
                {
                    ["cmd"] = "Connect", ["password"] = pass, ["game"] = "Graveyard Keeper", ["name"] = slot,
                    ["uuid"] = "gk-ap-" + slot, ["items_handling"] = 7, ["tags"] = new JArray("AP"),
                    ["version"] = new JObject { ["major"] = 0, ["minor"] = 6, ["build"] = 0, ["class"] = "Version" },
                };
                await Send(ws, new JArray(connect).ToString(Newtonsoft.Json.Formatting.None));

                _ = Task.Run(async () =>
                {
                    while (ws.State == WebSocketState.Open)
                    {
                        while (Plugin.Outgoing.TryDequeue(out var msg)) await Send(ws, msg);
                        await Task.Delay(100);
                    }
                });

                bool remembered = false;
                var buf = new byte[1 << 16];
                while (ws.State == WebSocketState.Open && !Plugin.Refused)
                {
                    var sb = new StringBuilder();
                    WebSocketReceiveResult res;
                    do
                    {
                        res = await ws.ReceiveAsync(new ArraySegment<byte>(buf), CancellationToken.None);
                        sb.Append(Encoding.UTF8.GetString(buf, 0, res.Count));
                    } while (!res.EndOfMessage);
                    if (res.MessageType == WebSocketMessageType.Close) break;
                    foreach (var p in JArray.Parse(sb.ToString()).OfType<JObject>()) Plugin.HandlePacket(p);
                    if (Plugin.Connected && !remembered) { remembered = true; SaveConnection(slot); }
                    if (Plugin.Connected && Plugin.Status.StartsWith("Connecting")) Plugin.Status = "Connected as " + slot + ". Load your save.";
                }
                try { ws.Abort(); } catch { }
                if (!Plugin.Refused) Plugin.Status = "Disconnected";
            }
            catch (Exception ex) { Plugin.Status = "Error: " + ex.Message; }
        }

        static Task Send(ClientWebSocket ws, string msg) =>
            ws.SendAsync(new ArraySegment<byte>(Encoding.UTF8.GetBytes(msg)), WebSocketMessageType.Text, true, CancellationToken.None);
    }
}
