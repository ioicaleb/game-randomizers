// Shadows Over Loathing Archipelago plugin (BepInEx 5 + Harmony).
//
// Checks (read from the player's saved data, so nothing fires from menus or loading):
//   10000 + i  discovered map place i      (player flag "map_<id>", set by the game's mapunlock)
//   10200 + i  found important item i      (seen in the inventory, or added while connected)
//   10900 + d  reached day d                (the game's "day" flag, set when you sleep)
// Items: 20100 + i = game item i from slot_data "gifts" (MPlayer.AddItem); 20030/20031 = meat.
// Goal: victory_goal = 3 or 5 -> reach that day; 7 -> the credits ("creditstime" flag).
using System;
using System.Collections.Concurrent;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Net.WebSockets;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using BepInEx;
using HarmonyLib;
using UnityEngine;

namespace ShadowsOverLoathingArchipelago
{
    [BepInPlugin("com.ioicaleb.shadowsoverloathing.ap", "Shadows Over Loathing Archipelago", "2.0.0")]
    public class Plugin : BaseUnityPlugin
    {
        const long PlaceBase = 10000, ItemBase = 10200, DayBase = 10900, GiftBase = 20100;

        static readonly object Lock = new object();
        public static bool Connected;
        public static volatile bool Refused;
        static string _seed = "", _slot = "";
        static readonly List<long> Received = new List<long>();
        static readonly HashSet<long> ServerChecked = new HashSet<long>();
        static readonly HashSet<long> SeedLocations = new HashSet<long>();
        static List<string> _places = new List<string>(), _important = new List<string>(), _gifts = new List<string>();
        static int _goal = 7;

        static readonly HashSet<long> Sent = new HashSet<long>();
        static readonly HashSet<string> FoundItems = new HashSet<string>();   // important items seen this seed (persisted)
        static bool _goalSent, _granting;
        public static readonly ConcurrentQueue<string> Outgoing = new ConcurrentQueue<string>();
        public static string Status = "Disconnected (F1 to toggle)";
        static float _nextScan;

        void Awake()
        {
            var go = new GameObject("SolApOverlay");
            go.hideFlags = HideFlags.HideAndDontSave;
            DontDestroyOnLoad(go);
            go.AddComponent<ApOverlay>();
            new Harmony("com.ioicaleb.shadowsoverloathing.ap").Patch(
                AccessTools.Method(typeof(MPlayer), nameof(MPlayer.AddItem), new[] { typeof(MItem), typeof(int), typeof(TFN) }),
                postfix: new HarmonyMethod(typeof(Plugin), nameof(AddItemPostfix)));
            Logger.LogInfo("Shadows Over Loathing Archipelago loaded");
        }

        // Important items can be used up or taken away later, so also note them the moment they're added.
        static void AddItemPostfix(MItem item)
        {
            if (_granting || item == null || !Connected) return;
            lock (Lock) if (_important.Contains(item.id) && FoundItems.Add(item.id)) SaveFound();
        }

        static string FilePath(string kind) => Path.Combine(Paths.ConfigPath, $"ShadowsOverLoathingAP_{_seed}_{_slot}.{kind}.txt");

        static void SaveFound()
        {
            try { File.WriteAllLines(FilePath("found"), FoundItems); } catch { }
        }

        static void LoadFound()
        {
            FoundItems.Clear();
            try { if (File.Exists(FilePath("found"))) foreach (var l in File.ReadAllLines(FilePath("found"))) if (l.Length > 0) FoundItems.Add(l); } catch { }
        }

        public static void Tick()
        {
            if (Time.unscaledTime < _nextScan) return;
            _nextScan = Time.unscaledTime + 1f;
            if (!Connected) return;
            var player = MPlayer.instance;
            if (player == null || string.IsNullOrEmpty(player.location)) return;   // no game loaded yet
            try
            {
                GiveItems(player);
                ScanChecks(player);
            }
            catch (Exception e) { Debug.LogError("[SoL AP] " + e); }
        }

        // Items are given once. The count already given is stored ON THE CHARACTER, because starting a new game wipes the
        // character when it's created: anything delivered before that has to be delivered again.
        static string GivenFlag => $"ap_given_{_seed}_{_slot}";

        static int GivenCount(MPlayer player, List<string> places)
        {
            int stored = player.GetInt(GivenFlag, -1, false);
            if (stored >= 0) return stored;
            // A save from before the count moved here: trust the old file, but only for a character who has really played.
            if (!places.Any(p => player.GetBool("map_" + p, defval: false, warnIfNotFound: false))) return 0;
            int legacy = 0;
            try { if (File.Exists(FilePath("given"))) int.TryParse(File.ReadAllText(FilePath("given")).Trim(), out legacy); } catch { }
            return legacy;
        }

        static void GiveItems(MPlayer player)
        {
            List<long> items; List<string> gifts, places;
            lock (Lock) { items = new List<long>(Received); gifts = new List<string>(_gifts); places = new List<string>(_places); }
            int done = GivenCount(player, places);
            if (done >= items.Count)
            {
                if (player.GetInt(GivenFlag, -1, false) < 0) player.SetInt(GivenFlag, done);
                return;
            }
            _granting = true;
            try
            {
                for (int i = done; i < items.Count; i++)
                {
                    long id = items[i];
                    if (id == 20030) player.AddMeat(250);
                    else if (id == 20031) player.AddMeat(1000);
                    else if (id >= GiftBase && id - GiftBase < gifts.Count) player.AddItem(gifts[(int)(id - GiftBase)], 1, TFN.Nil);
                }
            }
            finally { _granting = false; }
            player.SetInt(GivenFlag, items.Count);
            Status = $"Received {items.Count - done} item(s) from the multiworld.";
        }

        static void ScanChecks(MPlayer player)
        {
            var found = new List<long>();
            List<string> places, important;
            lock (Lock) { places = new List<string>(_places); important = new List<string>(_important); }

            for (int i = 0; i < places.Count; i++)
                if (player.GetBool("map_" + places[i], defval: false, warnIfNotFound: false)) found.Add(PlaceBase + i);

            var inventory = new HashSet<string>(player.items.Values.Select(it => it.id));
            lock (Lock)
            {
                bool added = false;
                foreach (string id in important) if (inventory.Contains(id) && FoundItems.Add(id)) added = true;
                if (added) SaveFound();
                for (int i = 0; i < important.Count; i++) if (FoundItems.Contains(important[i])) found.Add(ItemBase + i);
            }

            int day = MEvalContext.GetInt("day", 0, fWarnIfNotFound: false);
            for (int d = 1; d <= Math.Min(day, 6); d++) found.Add(DayBase + d);

            List<long> fresh;
            lock (Lock) fresh = found.Where(l => SeedLocations.Contains(l) && !ServerChecked.Contains(l) && !Sent.Contains(l)).ToList();
            if (fresh.Count > 0)
            {
                foreach (long l in fresh) Sent.Add(l);
                Outgoing.Enqueue("[{\"cmd\":\"LocationChecks\",\"locations\":[" + string.Join(",", fresh) + "]}]");
            }

            int goal;
            lock (Lock) goal = _goal;
            bool credits = MEvalContext.GetInt("creditstime", 0, fWarnIfNotFound: false) > 0;
            bool won = goal >= 7 ? credits : day >= goal;
            if (won && !_goalSent)
            {
                _goalSent = true;
                Outgoing.Enqueue("[{\"cmd\":\"StatusUpdate\",\"status\":30}]");
                Status = "Goal complete!";
            }
        }

        public static void HandlePacket(Dictionary<string, object> p)
        {
            string cmd = MiniJson.Text(MiniJson.Get(p, "cmd"));
            lock (Lock)
            {
                if (cmd == "RoomInfo") _seed = MiniJson.Text(MiniJson.Get(p, "seed_name")) ?? "";
                else if (cmd == "Connected")
                {
                    Connected = true;
                    _goalSent = false;
                    Sent.Clear(); ServerChecked.Clear(); SeedLocations.Clear(); Received.Clear();
                    foreach (var l in MiniJson.Arr(MiniJson.Get(p, "checked_locations"))) { ServerChecked.Add(MiniJson.Long(l)); SeedLocations.Add(MiniJson.Long(l)); }
                    foreach (var l in MiniJson.Arr(MiniJson.Get(p, "missing_locations"))) SeedLocations.Add(MiniJson.Long(l));
                    var sd = MiniJson.Obj(MiniJson.Get(p, "slot_data"));
                    _goal = (int)MiniJson.Long(MiniJson.Get(sd, "victory_goal"), 7);
                    _places = MiniJson.Arr(MiniJson.Get(sd, "places")).Select(x => MiniJson.Text(x)).ToList();
                    _important = MiniJson.Arr(MiniJson.Get(sd, "important")).Select(x => MiniJson.Text(x)).ToList();
                    _gifts = MiniJson.Arr(MiniJson.Get(sd, "gifts")).Select(x => MiniJson.Text(x)).ToList();
                    LoadFound();
                }
                else if (cmd == "ReceivedItems")
                {
                    int index = (int)MiniJson.Long(MiniJson.Get(p, "index"));
                    if (index == 0) Received.Clear();
                    if (index != Received.Count) { Outgoing.Enqueue("[{\"cmd\":\"Sync\"}]"); return; }
                    foreach (var it in MiniJson.Arr(MiniJson.Get(p, "items"))) Received.Add(MiniJson.Long(MiniJson.Get(MiniJson.Obj(it), "item")));
                }
            }
            if (cmd == "ConnectionRefused") Refused = true;
            if (cmd == "ConnectionRefused") Status = "Refused: " + string.Join(", ", MiniJson.Arr(MiniJson.Get(p, "errors")).Select(e => MiniJson.Text(e)));
        }

        public static void SetSlot(string slot) { lock (Lock) _slot = slot; }
    }

    public class ApOverlay : MonoBehaviour
    {
        bool _show = true;
        string _url = "archipelago.gg:", _slot = "", _pass = "";
        ClientWebSocket _ws;

        // The address and slot are remembered once a connection works. The password never is.
        static string ConnectionPath => Path.Combine(Paths.ConfigPath, "ShadowsOverLoathingAP_connection.txt");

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
            GUI.Box(new Rect(15, 15, 320, 200), "Shadows Over Loathing Archipelago (F1)");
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
                string connect = "[{\"cmd\":\"Connect\",\"password\":" + MiniJson.Quote(pass) + ",\"game\":\"Shadows Over Loathing\",\"name\":"
                    + MiniJson.Quote(slot) + ",\"uuid\":" + MiniJson.Quote("sol-ap-" + slot)
                    + ",\"items_handling\":7,\"tags\":[\"AP\"],\"version\":{\"major\":0,\"minor\":6,\"build\":0,\"class\":\"Version\"}}]";
                await Send(ws, connect);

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
                    foreach (var p in MiniJson.Arr(MiniJson.Parse(sb.ToString())).OfType<Dictionary<string, object>>()) Plugin.HandlePacket(p);
                    if (Plugin.Connected && !remembered) { remembered = true; SaveConnection(slot); }
                    if (Plugin.Connected && Plugin.Status.StartsWith("Connecting")) Plugin.Status = "Connected as " + slot + ". Load your game.";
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
