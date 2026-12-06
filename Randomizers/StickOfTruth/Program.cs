using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text;
using System.Threading;
using System.Threading.Tasks;
using Archipelago.MultiClient.Net;
using Archipelago.MultiClient.Net.Enums;
using Archipelago.MultiClient.Net.Helpers;
using Archipelago.MultiClient.Net.Models;
using Newtonsoft.Json.Linq;

namespace SoT
{
    class SlotTargetInfo
    {
        public long item_id { get; set; }
        public string item_name { get; set; } = "";
        public int player { get; set; }
    }

    class Program
    {
        // Folder that contains the extracted game files ("global/loot_system/...").
        // Override with the SOT_EXTRACTED_DIR environment variable; otherwise it is auto-detected.
        static readonly string ExtractedFolder = ResolveExtractedFolder();
        // Steam library that holds the game (override with STEAM_LIBRARY, e.g. /path/to/SteamLibrary/steamapps).
        static readonly string SteamLibrary = Environment.GetEnvironmentVariable("STEAM_LIBRARY") ?? FindSteamLibrary();

        /// <summary>The Steam library (".../steamapps") that has the game installed, read from Steam's libraryfolders.vdf.</summary>
        static string FindSteamLibrary()
        {
            string home = Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
            var libs = new List<string>();
            if (OperatingSystem.IsWindows())
            {
                // Steam's install folder is in the registry; its steamapps lists the other libraries
                string? steam = Microsoft.Win32.Registry.GetValue(@"HKEY_CURRENT_USER\Software\Valve\Steam", "SteamPath", null) as string;
                if (!string.IsNullOrEmpty(steam)) libs.Add(Path.Combine(steam, "steamapps"));
                libs.Add(@"C:\Program Files (x86)\Steam\steamapps");
            }
            else
            {
                libs.Add(Path.Combine(home, ".steam/steam/steamapps"));
                libs.Add(Path.Combine(home, ".local/share/Steam/steamapps"));
            }
            foreach (string vdf in libs.Select(l => Path.Combine(l, "libraryfolders.vdf")).ToList())
            {
                try
                {
                    foreach (System.Text.RegularExpressions.Match m in
                             System.Text.RegularExpressions.Regex.Matches(File.ReadAllText(vdf), "\"path\"\\s+\"([^\"]+)\""))
                        libs.Add(Path.Combine(m.Groups[1].Value.Replace("\\\\", "/"), "steamapps"));
                }
                catch (IOException) { }
                catch (UnauthorizedAccessException) { }
            }
            return libs.FirstOrDefault(l => Directory.Exists(Path.Combine(l, "common/South Park - The Stick of Truth"))) ?? libs[0];
        }
        static readonly string GameDir = Environment.GetEnvironmentVariable("SOT_GAME_DIR")
            ?? Path.Combine(SteamLibrary, "common/South Park - The Stick of Truth");

        const string BlueprintRelPath = "global/loot_system/generated_item_blueprints.ogd";

        static string ResolveExtractedFolder()
        {
            var candidates = new List<string>();
            string? env = Environment.GetEnvironmentVariable("SOT_EXTRACTED_DIR");
            if (!string.IsNullOrWhiteSpace(env)) candidates.Add(env);
            foreach (string start in new[] { Directory.GetCurrentDirectory(), AppContext.BaseDirectory })
                for (var dir = new DirectoryInfo(start); dir != null; dir = dir.Parent)
                {
                    candidates.Add(dir.FullName);
                    candidates.Add(Path.Combine(dir.FullName, "SoT"));
                    candidates.Add(Path.Combine(dir.FullName, "Unpacked Games", "SoT"));
                }

            foreach (string c in candidates)
                if (File.Exists(Path.Combine(c, BlueprintRelPath))) return c;

            return candidates[0];   // Main() prints a clear error if this is wrong
        }

        static readonly string[] FriendList = {
            "friend_tweek", "friend_token", "friend_craig", "friend_barbrady",
            "friend_bartender", "friend_beary", "friend_big_gay_al", "friend_bill",
            "friend_bishop_of_banff", "friend_chickadeey", "friend_crab_general",
            "friend_frog_king", "friend_mr_broflovski", "friend_red_goth",
            "friend_mr_hankey", "friend_jesus", "friend_jimbo", "friend_jimmy",
            "friend_kelly_g", "friend_kevin_stoley", "friend_kindergoth",
            "friend_mayor", "friend_mr_kim", "friend_mr_stotch", "friend_mrs_hankey",
            "friend_ned", "friend_polly", "friend_rabbity", "friend_randy",
            "friend_scott_malkinson", "friend_skeeter", "friend_squirrely",
            "friend_Timmy", "friend_wendy", "friend_yates", "friend_chris_donnely",
            "friend_deery", "friend_al_gore", "friend_dougie"
        };

        static bool HasPort(string address)
        {
            var parts = address.Split(':');
            return parts.Length == 2 && parts[0].Length > 0 && int.TryParse(parts[1], out int value) && value > 0 && value < 65536;
        }

        static async Task Main(string[] args)
        {
            Console.WriteLine("=== South Park: The Stick of Truth Archipelago MultiClient ===");
            // The address and slot are remembered once a login works. The password never is.
            string connectionFile = Path.Combine(AppContext.BaseDirectory, "last_connection.txt");
            string savedAddress = "", savedSlot = "";
            try
            {
                var savedLines = File.ReadAllLines(connectionFile);
                if (savedLines.Length >= 2) { savedAddress = savedLines[0].Trim(); savedSlot = savedLines[1].Trim(); }
            }
            catch (IOException) { }

            string serverInput = "";
            while (!HasPort(serverInput))
            {
                Console.Write(savedAddress.Length > 0
                    ? $"Server Address (ENTER for {savedAddress}): "
                    : "Server Address (for example archipelago.gg:38281): ");
                string? typed = Console.ReadLine()?.Trim();
                if (typed == null) return;   // stdin closed
                serverInput = typed.Length > 0 ? typed : savedAddress;
                if (!HasPort(serverInput)) Console.WriteLine("  Include the room's port, like archipelago.gg:38281.");
            }

            string host = serverInput.Split(':')[0];
            int port = int.Parse(serverInput.Split(':')[1]);

            string slotName = "";
            while (slotName.Length == 0)
            {
                Console.Write(savedSlot.Length > 0 ? $"Slot Name (ENTER for {savedSlot}): " : "Slot Name: ");
                string? typed = Console.ReadLine()?.Trim();
                if (typed == null) return;   // stdin closed
                slotName = typed.Length > 0 ? typed : savedSlot;
            }

            Console.Write("Room Password (leave blank if none): ");
            string? password = Console.ReadLine();
            if (string.IsNullOrWhiteSpace(password)) password = null;

            ArchipelagoSession session;
            LoginResult loginResult;
            while (true)
            {
                Console.WriteLine($"Connecting to {host}:{port} as '{slotName}'...");
                session = ArchipelagoSessionFactory.CreateSession(host, port);
                try
                {
                    loginResult = session.TryConnectAndLogin(
                        "South Park: The Stick of Truth",
                        slotName,
                        ItemsHandlingFlags.AllItems,
                        password: password
                    );
                }
                catch (Exception ex)
                {
                    loginResult = new LoginFailure(ex.Message);
                }
                if (loginResult.Successful)
                {
                    try { File.WriteAllLines(connectionFile, new[] { $"{host}:{port}", slotName }); } catch (IOException) { }
                    break;
                }

                Console.WriteLine($"[LOGIN FAILED] {string.Join(", ", ((LoginFailure)loginResult).Errors)}");
                Console.WriteLine("  Nothing has been patched yet: the game still has the PREVIOUS seed's items in it.");
                Console.WriteLine("  If you host the server on this PC, connect with localhost and its port instead.");
                Console.Write("Press ENTER to retry, or type a new address (host:port): ");
                string? retry = Console.ReadLine()?.Trim();
                if (retry == null) return;   // stdin closed
                if (retry.Length > 0)
                {
                    if (HasPort(retry))
                    {
                        host = retry.Split(':')[0];
                        port = int.Parse(retry.Split(':')[1]);
                    }
                    else Console.WriteLine("  Include the room's port, like archipelago.gg:38281.");
                }
            }

            var success = (LoginSuccessful)loginResult;
            int myPlayerSlot = success.Slot;
            Console.WriteLine($"\n[CONNECTED] Logged into Multiworld as '{slotName}' (Slot #{myPlayerSlot})!");

            var slotMapping = new Dictionary<long, SlotTargetInfo>();
            if (success.SlotData.TryGetValue("slot_mapping", out object? rawMapObj) && rawMapObj != null)
            {
                JObject jObj = rawMapObj as JObject ?? JObject.Parse(rawMapObj.ToString()!);
                foreach (var prop in jObj.Properties())
                {
                    if (long.TryParse(prop.Name, out long locId) && prop.Value is JObject valObj)
                    {
                        slotMapping[locId] = new SlotTargetInfo
                        {
                            item_id = valObj["item_id"]?.Value<long>() ?? 0,
                            item_name = valObj["item_name"]?.Value<string>() ?? "",
                            player = valObj["player"]?.Value<int>() ?? 0
                        };
                    }
                }
            }
            Console.WriteLine($"Loaded {slotMapping.Count} randomized Multiworld location assignments.");

            // item id -> in-game unlock hash, for every item that can be delivered by flipping an unlock
            var unlockByItemId = new Dictionary<long, uint>();
            if (success.SlotData.TryGetValue("unlock_hashes", out object? rawUnlock) && rawUnlock != null)
            {
                JObject uj = rawUnlock as JObject ?? JObject.Parse(rawUnlock.ToString()!);
                foreach (var up in uj.Properties())
                    if (long.TryParse(up.Name, out long iid))
                        unlockByItemId[iid] = unchecked((uint)up.Value.Value<long>());
            }
            // a location "owns" the unlock of its own item (location id == item id for the same ItemIndex)
            var unlockHashToLoc = unlockByItemId.ToDictionary(kv => kv.Value, kv => kv.Key);
            Console.WriteLine($"Loaded {unlockByItemId.Count} deliverable unlocks.");

            // Seed diagnostics: lets you see at a glance whether you are connected to a NEW multiworld.
            // Goal: story variables in the save that must all reach a value (see STORY_GOALS in stickoftruth/__init__.py).
            string goalName = success.SlotData.TryGetValue("goal", out object? goalObj) ? goalObj?.ToString() ?? "save_south_park" : "save_south_park";
            var goalFlags = new Dictionary<string, float>();
            if (success.SlotData.TryGetValue("goal_flags", out object? rawGoal) && rawGoal is JObject goalJ)
                foreach (var kv in goalJ) goalFlags[kv.Key] = kv.Value!.Value<float>();
            if (goalFlags.Count == 0) goalFlags["0_b_awinnerisyou"] = 1;      // older seeds: the ending
            Console.WriteLine($"[GOAL] {goalName.Replace('_', ' ')}  (watching save variables: {string.Join(", ", goalFlags.Keys)})");

            string seedFromSlot = success.SlotData.TryGetValue("seed", out object? seedObj) ? seedObj?.ToString() ?? "?" : "?";
            string seedFromRoom = "?";
            try { seedFromRoom = session.RoomState.Seed ?? "?"; } catch { }
            Console.WriteLine($"[SEED] multiworld seed: {seedFromRoom}  (slot data seed: {seedFromSlot})");
            try
            {
                string seedFile = Path.Combine(AppContext.BaseDirectory, "last_seed.txt");
                string previous = File.Exists(seedFile) ? File.ReadAllText(seedFile).Trim() : "";
                if (previous == seedFromRoom)
                    Console.WriteLine("[SEED] NOTE: same seed as the previous run. If you expected a new multiworld, the server is still hosting the old one.");
                File.WriteAllText(seedFile, seedFromRoom);
            }
            catch { }

            if (!File.Exists(Path.Combine(ExtractedFolder, BlueprintRelPath)))
            {
                Console.WriteLine($"[ERROR] Extracted game files not found. Looked in: {ExtractedFolder}");
                Console.WriteLine($"        Expected: {Path.Combine(ExtractedFolder, BlueprintRelPath)}");
                Console.WriteLine("        Set SOT_EXTRACTED_DIR to the folder that contains 'global/loot_system/', e.g.:");
                Console.WriteLine("        SOT_EXTRACTED_DIR=/path/to/extracted dotnet run");
                return;
            }
            Console.WriteLine($"Using extracted game files from: {ExtractedFolder}");

            byte[] origGen = File.ReadAllBytes(Path.Combine(ExtractedFolder, "global", "loot_system", "generated_item_blueprints.ogd"));
            byte[] origSocial = File.ReadAllBytes(Path.Combine(ExtractedFolder, "global", "social_network", "social_network.ogd"));

            var indexToBlueprintHash = new Dictionary<int, uint>();
            var blueprintHashToLocations = new Dictionary<uint, List<long>>();
            for (int idx = 0; idx < 995; idx++)
            {
                uint h = BitConverter.ToUInt32(origGen, 0x05768 + (idx * 88));
                indexToBlueprintHash[idx] = h;
            }

            var friendIdToHash = new Dictionary<string, uint>(StringComparer.OrdinalIgnoreCase);
            var friendHashToId = new Dictionary<uint, string>();
            byte[] prefix = Encoding.ASCII.GetBytes("friend_");
            int searchPos = 0;
            while (searchPos < origSocial.Length)
            {
                int found = ((ReadOnlySpan<byte>)origSocial).Slice(searchPos).IndexOf(prefix);
                if (found == -1) break;
                int strStart = searchPos + found;
                int len = 0;
                while (strStart + len < origSocial.Length && origSocial[strStart + len] >= 32 && origSocial[strStart + len] <= 126) len++;
                if (len >= 8 && strStart >= 12 && BitConverter.ToInt32(origSocial, strStart - 8) == len)
                {
                    string fId = Encoding.ASCII.GetString(origSocial, strStart, len);
                    uint fHash = BitConverter.ToUInt32(origSocial, strStart - 12);
                    friendIdToHash.TryAdd(fId, fHash);
                    friendHashToId.TryAdd(fHash, fId);
                }
                searchPos = strStart + Math.Max(1, len);
            }

            // The game reads data_archive.oaf at startup: patching while it runs does nothing (or corrupts what it loaded).
            while (GameMemory.FindGamePid() != -1)
            {
                Console.WriteLine("[WAIT] The game is running. Close it completely so the archive can be patched for this seed.");
                Thread.Sleep(2000);
            }

            if (!ApplyMultiworldPatchToArchive(origGen, slotMapping, myPlayerSlot, indexToBlueprintHash, blueprintHashToLocations,
                    new HashSet<long>(unlockByItemId.Keys), seedFromRoom))
            {
                Console.WriteLine("[FATAL] The archive was NOT patched for this seed. Fix the error above and restart the client.");
                Console.WriteLine("Press ENTER to exit.");
                Console.ReadLine();
                return;
            }

            var pendingFriendUnlocks = new Queue<string>();
            var pendingUnlocks = new Queue<(string name, uint hash)>();
            int processedReceivedCount = 0;
            bool goalSent = false;

            var checkedLocationsRef = new HashSet<long>();
            int sessionItemIndex = 0;       // a reconnect replays the whole list: skip what was already delivered
            bool connectionLost = false;
            DateTime nextReconnect = DateTime.MinValue;

            void OnItemsReceived(ReceivedItemsHelper helper)
            {
                while (helper.Index > sessionItemIndex)
                {
                    ItemInfo item = helper.DequeueItem();
                    sessionItemIndex++;
                    if (sessionItemIndex <= processedReceivedCount) continue;
                    processedReceivedCount++;
                    string itemName = item.ItemName;
                    Console.WriteLine($"[AP ITEM RECEIVED] {itemName} (ID {item.ItemId}) from Player #{item.Player}");

                    if (unlockByItemId.TryGetValue(item.ItemId, out uint unlockHash))
                    {
                        lock (pendingUnlocks) pendingUnlocks.Enqueue((itemName, unlockHash));
                    }
                    else if (itemName.StartsWith("Friend: ", StringComparison.OrdinalIgnoreCase))
                    {
                        string fId = itemName.Substring("Friend: ".Length).Trim();
                        lock (pendingFriendUnlocks) pendingFriendUnlocks.Enqueue(fId);
                    }
                }
            }
            session.Items.ItemReceived += OnItemsReceived;
            session.Socket.SocketClosed += _ => connectionLost = true;

            void SendCheck(long locationId)
            {
                if (connectionLost) return;     // kept in checkedLocations and sent after reconnecting
                try { session.Locations.CompleteLocationChecks(locationId); }
                catch (Exception) { connectionLost = true; }
            }

            void TryReconnect()
            {
                Console.WriteLine($"[RECONNECT] Connection lost. Trying {host}:{port}...");
                var next = ArchipelagoSessionFactory.CreateSession(host, port);
                sessionItemIndex = 0;
                next.Items.ItemReceived += OnItemsReceived;
                LoginResult result;
                try
                {
                    result = next.TryConnectAndLogin("South Park: The Stick of Truth", slotName,
                        ItemsHandlingFlags.AllItems, password: password);
                }
                catch (Exception ex) { result = new LoginFailure(ex.Message); }
                if (!result.Successful)
                {
                    Console.WriteLine($"[RECONNECT] Failed: {string.Join(", ", ((LoginFailure)result).Errors)}");
                    nextReconnect = DateTime.UtcNow.AddSeconds(10);
                    return;
                }
                if (next.RoomState.Seed != seedFromRoom)
                {
                    Console.WriteLine("[RECONNECT] That server is hosting a different seed. Restart this client for it.");
                    _ = next.Socket.DisconnectAsync();
                    nextReconnect = DateTime.UtcNow.AddSeconds(30);
                    return;
                }
                session = next;
                session.Socket.SocketClosed += _ => connectionLost = true;
                connectionLost = false;
                var offline = checkedLocationsRef.Except(session.Locations.AllLocationsChecked).ToArray();
                if (offline.Length > 0) session.Locations.CompleteLocationChecks(offline);
                if (goalSent) session.SetGoalAchieved();
                Console.WriteLine($"[RECONNECT] Back online. Sent {offline.Length} check(s) made while offline.");
            }

            Console.WriteLine("\nPatch applied! Launch South Park: The Stick of Truth from Steam now.");
            Console.WriteLine("Waiting for game process to start...");

            int gamePid = -1;
            while (gamePid == -1)
            {
                gamePid = GameMemory.FindGamePid();
                if (gamePid == -1) Thread.Sleep(1500);
            }

            Console.WriteLine($"[LOCKED ON] Game Engine PID: {gamePid} — Multiworld Sync Active! (Press Ctrl+C to exit)\n");

            var checkedLocations = checkedLocationsRef;
            checkedLocations.UnionWith(session.Locations.AllLocationsChecked);
            var seenFriendHashes = new HashSet<uint>();
            var seenBagHashes = new HashSet<uint>();

            // Inventory is read from the game's save files (they list only items you actually own).
            // Windows: Documents\My Games\...; Linux: the same folder inside the game's Proton prefix
            string saveDir = Environment.GetEnvironmentVariable("SOT_SAVE_DIR")
                ?? (OperatingSystem.IsWindows()
                    ? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.MyDocuments), "My Games", "South Park - The Stick of Truth", "save")
                    : Path.Combine(SteamLibrary, "compatdata/213670/pfx/drive_c/users/steamuser/Documents/My Games/South Park - The Stick of Truth/save"));
            string lastSaveStamp = "";
            Console.WriteLine($"[SAVE WATCH] {saveDir}  (checks are sent each time the game writes a save)");

            using GameMemory mem = GameMemory.Open(gamePid);
            byte[] pageBuf = new byte[4096];

            // ---- ARMING: wait until the save is loaded, then snapshot what already exists ----
            Console.WriteLine("Load your save and wait until you can walk around in-game.");
            Console.WriteLine("Then press ENTER here to arm the tracker (anything already owned is ignored).");
            Console.ReadLine();
            if (!mem.IsAlive) return;

            var bagHits = new Dictionary<uint, (long addr, int qty)>();
            var friendHits = new HashSet<uint>();

            // every unlockable the game knows (used to recognise the real flag table) + the ones we track for checks
            var allUnlockHashes = LoadUnlockableHashes();
            foreach (uint fh in friendHashToId.Keys) allUnlockHashes.Add(fh);
            var trackHashes = new HashSet<uint>(unlockHashToLoc.Keys);
            var trackHits = new HashSet<uint>();

            ScanMemory(mem, gamePid, pageBuf, blueprintHashToLocations, friendHashToId, bagHits, friendHits,
                       trackHashes, allUnlockHashes, trackHits);
            var unlockIgnore = new HashSet<uint>(trackHits);        // already unlocked when armed, or injected by us
            var unlockStreak = new Dictionary<uint, int>();
            var seenUnlockHashes = new HashSet<uint>();

            var bagBaseline = new HashSet<uint>(bagHits.Keys);
            // Friends unlocked before arming, plus any friend we inject from AP, are never reported as checks.
            var friendIgnore = new HashSet<uint>(friendHits);
            var bagStreak = new Dictionary<uint, int>();
            var friendStreak = new Dictionary<uint, int>();
            const int ConfirmScans = 3;

            Console.WriteLine($"[ARMED] {friendIgnore.Count} friends and {unlockIgnore.Count} tracked unlocks already owned (ignored). Loot checks come from save files; unlock checks from memory.");
            Console.WriteLine("Tip: press D at any time to write a memory dump (dump_*.txt) for debugging.\n");

            while (mem.IsAlive)
            {
                try
                {
                    if (Console.KeyAvailable && Console.ReadKey(true).Key == ConsoleKey.D)
                    {
                        string dumpFile = $"dump_{DateTime.Now:HHmmss}.txt";
                        DumpHits(mem, gamePid, pageBuf, blueprintHashToLocations, friendHashToId, dumpFile);
                        Console.WriteLine($"[DUMP] Wrote {dumpFile}");
                    }
                }
                catch (InvalidOperationException) { /* console input is redirected; no hotkey */ }

                ScanMemory(mem, gamePid, pageBuf, blueprintHashToLocations, friendHashToId, bagHits, friendHits,
                           trackHashes, allUnlockHashes, trackHits);

                // --- Loot: read the newest save whenever it changes; every owned mapped hash is a check ---
                try
                {
                    var newest = Directory.Exists(saveDir)
                        ? new DirectoryInfo(saveDir).GetFiles("*.sav", SearchOption.AllDirectories)
                              .OrderByDescending(f => f.LastWriteTimeUtc).FirstOrDefault()
                        : null;
                    if (newest != null)
                    {
                        string stamp = $"{newest.FullName}|{newest.LastWriteTimeUtc.Ticks}|{newest.Length}";
                        if (stamp != lastSaveStamp)
                        {
                            var owned = ReadSaveInventory(newest.FullName, blueprintHashToLocations);
                            if (owned != null)
                            {
                                lastSaveStamp = stamp;
                                Console.WriteLine($"[SAVE] {newest.Name}: {owned.Count} known items in inventory");
                                if (!goalSent)
                                {
                                    var vars = ReadSaveVariables(newest.FullName);
                                    if (vars != null && goalFlags.All(g => vars.TryGetValue(g.Key, out float v) && v >= g.Value))
                                    {
                                        goalSent = true;
                                        Console.WriteLine($"[GOAL] {goalName.Replace('_', ' ')} reached - reporting completion!");
                                        if (!connectionLost) session.SetGoalAchieved();
                                    }
                                }
                                foreach (var (h, qty) in owned)
                                {
                                    if (!seenBagHashes.Add(h)) continue;
                                    foreach (long locId in blueprintHashToLocations[h])
                                    {
                                        if (checkedLocations.Add(locId))
                                        {
                                            Console.WriteLine($"[SEND CHECK] Loot 0x{h:X8} qty {qty} -> Location ID {locId}");
                                            SendCheck(locId);
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
                catch (IOException) { /* save is being written; try again next tick */ }

                // --- Friends: unlocked after arming, not injected by us, confirmed on 3 scans ---
                foreach (uint h in friendStreak.Keys.Where(k => !friendHits.Contains(k)).ToList()) friendStreak.Remove(h);
                foreach (uint h in friendHits)
                {
                    if (friendIgnore.Contains(h) || seenFriendHashes.Contains(h)) continue;
                    friendStreak[h] = friendStreak.GetValueOrDefault(h) + 1;
                    if (friendStreak[h] < ConfirmScans) continue;

                    seenFriendHashes.Add(h);
                    string fId = friendHashToId[h];
                    int fIdx = Array.FindIndex(FriendList, x => x.Equals(fId, StringComparison.OrdinalIgnoreCase));
                    if (fIdx < 0) continue;
                    long locId = 20000 + fIdx;
                    if (checkedLocations.Add(locId))
                    {
                        Console.WriteLine($"[SEND CHECK] Friend Request Unlocked: {fId} -> Location ID {locId}");
                        SendCheck(locId);
                    }
                }

                // --- Vanilla unlocks of tracked items (script gifts, quest rewards): new + stable on 3 scans -> check ---
                foreach (uint th in unlockStreak.Keys.Where(k => !trackHits.Contains(k)).ToList()) unlockStreak.Remove(th);
                foreach (uint th in trackHits)
                {
                    if (unlockIgnore.Contains(th) || seenUnlockHashes.Contains(th)) continue;
                    unlockStreak[th] = unlockStreak.GetValueOrDefault(th) + 1;
                    if (unlockStreak[th] < ConfirmScans) continue;

                    seenUnlockHashes.Add(th);
                    long uLoc = unlockHashToLoc[th];
                    if (checkedLocations.Add(uLoc))
                    {
                        Console.WriteLine($"[SEND CHECK] Unlock 0x{th:X8} obtained in-game -> Location ID {uLoc}");
                        SendCheck(uLoc);
                    }
                }

                // --- Deliver non-friend unlocks received from the multiworld (keys, dyes, quest items, Chinpokomon) ---
                lock (pendingUnlocks)
                {
                    while (pendingUnlocks.Count > 0)
                    {
                        var (unlockName, unlockHashValue) = pendingUnlocks.Dequeue();
                        unlockIgnore.Add(unlockHashValue);   // our own injection must not come back as a check
                        InjectFriendUnlockLive(mem, gamePid, unlockName, unlockHashValue, allUnlockHashes, updateFriendList: false);
                    }
                }

                // --- Deliver friends received from the multiworld ---
                lock (pendingFriendUnlocks)
                {
                    while (pendingFriendUnlocks.Count > 0)
                    {
                        string targetFriend = pendingFriendUnlocks.Dequeue();
                        if (friendIdToHash.TryGetValue(targetFriend, out uint targetHash))
                        {
                            friendIgnore.Add(targetHash);   // our own injection must not come back as a check
                            InjectFriendUnlockLive(mem, gamePid, targetFriend, targetHash, allUnlockHashes);
                        }
                    }
                }
                if (connectionLost && DateTime.UtcNow >= nextReconnect) TryReconnect();
                Thread.Sleep(500);
            }
            Console.WriteLine("\nGame closed. Disconnecting from Archipelago...");
            if (!connectionLost) await session.Socket.DisconnectAsync();
        }

        /// <summary>
        /// Parses the item-instance table of a Stick of Truth save. Each record starts with an
        /// "item20..." id string; at +32 are [blueprint hash][qty][qty] (qty fields match).
        /// Returns hash -> qty for hashes present in <paramref name="known"/>, or null if unreadable.
        /// </summary>
        static Dictionary<uint, int> ReadSaveInventory(string path, Dictionary<uint, List<long>> known)
        {
            byte[] data;
            using (var fs = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.ReadWrite))
            {
                data = new byte[fs.Length];
                int n = 0;
                while (n < data.Length) { int r = fs.Read(data, n, data.Length - n); if (r <= 0) break; n += r; }
                if (n < data.Length) return null;
            }
            if (data.Length < 4 || data[0] != (byte)'S' || data[1] != (byte)'A' || data[2] != (byte)'V' || data[3] != (byte)'E')
                return null;

            var owned = new Dictionary<uint, int>();
            for (int o = 0; o <= data.Length - 0x2C; o++)
            {
                if (data[o] != (byte)'i' || data[o + 1] != (byte)'t' || data[o + 2] != (byte)'e' ||
                    data[o + 3] != (byte)'m' || data[o + 4] != (byte)'2' || data[o + 5] != (byte)'0') continue;
                uint hash = BitConverter.ToUInt32(data, o + 32);
                int q1 = BitConverter.ToInt32(data, o + 36), q2 = BitConverter.ToInt32(data, o + 40);
                if (q1 == q2 && q1 >= 1 && known.ContainsKey(hash))
                    owned[hash] = Math.Max(owned.GetValueOrDefault(hash), q1);
            }
            return owned;
        }

        /// <summary>
        /// Script variables of a save ("0_b_awinnerisyou", "107_b_school_destroyed", ...) as name -> value.
        /// Each record starts with the marker 50 F7 B9 00, then [hash][length][capacity] and the name;
        /// the value is a float 32 bytes after the start of the name (booleans are 0.0 / 1.0).
        /// </summary>
        static Dictionary<string, float>? ReadSaveVariables(string path)
        {
            byte[] data;
            try { data = File.ReadAllBytes(path); } catch (IOException) { return null; }
            if (data.Length < 4 || data[0] != (byte)'S' || data[1] != (byte)'A' || data[2] != (byte)'V' || data[3] != (byte)'E')
                return null;
            var vars = new Dictionary<string, float>();
            for (int o = 16; o + 36 <= data.Length; o++)
            {
                if (data[o - 16] != 0x50 || data[o - 15] != 0xF7 || data[o - 14] != 0xB9 || data[o - 13] != 0x00) continue;
                int len = 0;
                while (o + len < data.Length && len < 80 && data[o + len] != 0) len++;
                if (len < 4 || o + len >= data.Length) continue;
                string name = Encoding.ASCII.GetString(data, o, len);
                if (name.IndexOf("_b_", StringComparison.Ordinal) < 0 && name.IndexOf("_n_", StringComparison.Ordinal) < 0) continue;
                vars[name] = BitConverter.ToSingle(data, o + 32);
            }
            return vars;
        }

        /// <summary>All unlockable hashes in unlockables.ogd (52-byte records, each stores its own file offset at +48).</summary>
        static HashSet<uint> LoadUnlockableHashes()
        {
            var set = new HashSet<uint>();
            string path = Path.Combine(ExtractedFolder, "global", "mission_system", "unlockables.ogd");
            if (!File.Exists(path))
            {
                Console.WriteLine($"[WARN] {path} not found; unlock detection will only recognise friends.");
                return set;
            }
            byte[] u = File.ReadAllBytes(path);
            for (int o = 0x600; o <= u.Length - 52; o += 4)
                if (BitConverter.ToUInt32(u, o + 48) == (uint)o && BitConverter.ToUInt32(u, o + 36) == 0xDEADBF19)
                    set.Add(BitConverter.ToUInt32(u, o));
            Console.WriteLine($"[UNLOCKABLES] {set.Count} unlockable records read from unlockables.ogd");
            return set;
        }

        /// <summary>
        /// Stops Jimbo from handing out the six Big Game Hunter baits. His dialogue calls UnlockableGive with plain
        /// name strings in fixed, zero-padded buffers; each bait name is replaced by the Hunter's Guide (which he
        /// gives anyway, so re-giving it is a no-op). The baits then only arrive through the multiworld.
        /// </summary>
        static void PatchJimboDialogue(FileStream fs, byte[] oafBytes)
        {
            if (Environment.GetEnvironmentVariable("SOT_PATCH_JIMBO") == "0")
            {
                Console.WriteLine("[JIMBO] dialogue patch disabled (SOT_PATCH_JIMBO=0); Jimbo still gives his baits.");
                return;
            }
            string path = Path.Combine(ExtractedFolder, "global", "dialogue", "102_cv_jimbo.dlg");
            if (!File.Exists(path))
            {
                Console.WriteLine($"[JIMBO] {path} not found; Jimbo will still give his baits.");
                return;
            }
            byte[] orig = File.ReadAllBytes(path);
            byte[] patched = (byte[])orig.Clone();
            string[] names = { "102_p_bait_tubesteak", "102_p_bait_orange", "102_p_bait_fro_cheese",
                               "102_p_bait_poutine", "102_p_bait_alcohol", "102_p_bait_bell" };
            byte[] replacement = Encoding.ASCII.GetBytes("10256_p_hunters_guide");
            int count = 0;
            foreach (string n in names)
            {
                byte[] nb = Encoding.ASCII.GetBytes(n);
                int pos = ((ReadOnlySpan<byte>)patched).IndexOf(nb);
                if (pos < 0) continue;
                int clear = Math.Max(nb.Length, replacement.Length);   // buffers have 55+ spare zero bytes
                for (int i = 0; i < clear; i++) patched[pos + i] = 0;
                Array.Copy(replacement, 0, patched, pos, replacement.Length);
                count++;
            }
            int at = ((ReadOnlySpan<byte>)oafBytes).IndexOf(orig);
            if (at < 0)
            {
                Console.WriteLine("[JIMBO] dialogue file not found inside the archive (compressed?); Jimbo unchanged.");
                return;
            }
            fs.Seek(at, SeekOrigin.Begin);
            fs.Write(patched, 0, patched.Length);
            Console.WriteLine($"[JIMBO] patched {count}/6 bait gives at 0x{at:X8}; the baits now come from the multiworld.");
        }

        /// <summary>
        /// One pass over the game's writable memory. Fills bagHits with candidate inventory entries
        /// (blueprint hash followed by qty 1..99) and friendHits with friend hashes whose flag is 1.
        /// </summary>
        static void ScanMemory(
            GameMemory mem, int pid, byte[] pageBuf,
            Dictionary<uint, List<long>> blueprintMap,
            Dictionary<uint, string> friendMap,
            Dictionary<uint, (long addr, int qty)> bagHits,
            HashSet<uint> friendHits,
            HashSet<uint> trackHashes,
            HashSet<uint> allUnlockHashes,
            HashSet<uint> trackHits)
        {
            bagHits.Clear();
            friendHits.Clear();
            trackHits.Clear();
            foreach (var (start, end) in mem.WritableRegions())
            {
                for (long addr = start; addr < end; addr += 4096)
                {
                    try
                    {
                        int read = mem.Read(addr, pageBuf, 4096);
                        for (int off = 0; off <= read - 16; off += 4)
                        {
                            uint val = BitConverter.ToUInt32(pageBuf, off);

                            // Friend table entry: 0x10 stride, (hash, flag, flag, 0)
                            if (friendMap.ContainsKey(val))
                            {
                                int f1 = BitConverter.ToInt32(pageBuf, off + 4);
                                int f2 = BitConverter.ToInt32(pageBuf, off + 8);
                                int p3 = BitConverter.ToInt32(pageBuf, off + 12);
                                if ((f1 == 0 || f1 == 1) && (f2 == 0 || f2 == 1) && p3 == 0 && f1 == 1)
                                    friendHits.Add(val);
                            }

                            // Tracked unlock (key / dye / quest item / Chinpokomon): flag-table record [hash][1][0|1][0]
                            if (trackHashes.Contains(val))
                            {
                                int u1 = BitConverter.ToInt32(pageBuf, off + 4);
                                int u2 = BitConverter.ToInt32(pageBuf, off + 8);
                                int u3 = BitConverter.ToInt32(pageBuf, off + 12);
                                if (u1 == 1 && (u2 == 0 || u2 == 1) && u3 == 0 &&
                                    HasFriendNeighbour(pageBuf, read, off, allUnlockHashes))
                                    trackHits.Add(val);
                            }

                            // Inventory entry: (slotHash, qty 1..99), excluding vtable 0x00BE177C template objects
                            if (blueprintMap.ContainsKey(val))
                            {
                                int qty = BitConverter.ToInt32(pageBuf, off + 4);
                                uint maybeVtable = (off >= 24) ? BitConverter.ToUInt32(pageBuf, off - 24) : 0;
                                if (maybeVtable != 0x00BE177C && qty >= 1 && qty <= 99)
                                    bagHits.TryAdd(val, (addr + off, qty));
                            }
                        }
                    }
                    catch { }
                }
            }
        }

        /// <summary>Writes every candidate hit with 16 bytes before / 32 bytes after, for offline analysis.</summary>
        static void DumpHits(
            GameMemory mem, int pid, byte[] pageBuf,
            Dictionary<uint, List<long>> blueprintMap,
            Dictionary<uint, string> friendMap,
            string file)
        {
            using var w = new StreamWriter(file);
            foreach (var (start, end) in mem.WritableRegions())
            {
                for (long addr = start; addr < end; addr += 4096)
                {
                    try
                    {
                        int read = mem.Read(addr, pageBuf, 4096);
                        for (int off = 0; off <= read - 16; off += 4)
                        {
                            uint val = BitConverter.ToUInt32(pageBuf, off);
                            bool isItem = blueprintMap.ContainsKey(val);
                            bool isFriend = friendMap.ContainsKey(val);
                            if (!isItem && !isFriend) continue;
                            int from = Math.Max(0, off - 16);
                            int len = Math.Min(48, read - from);
                            w.WriteLine($"{addr + off:X8} {(isFriend ? "F" : "I")} {val:X8} {BitConverter.ToString(pageBuf, from, len)}");
                        }
                    }
                    catch { }
                }
            }
        }

        
        static bool ApplyMultiworldPatchToArchive(
            byte[] origGen,
            Dictionary<long, SlotTargetInfo> slotMapping,
            int myPlayerSlot,
            Dictionary<int, uint> indexToBlueprintHash,
            Dictionary<uint, List<long>> blueprintHashToLocations,
            HashSet<long> deliverableItemIds,
            string seed)
        {
            string oafPath = Path.Combine(GameDir, "data_archive.oaf");
            string cleanOafPath = oafPath + ".clean";
            string seedMarker = oafPath + ".seed";
            if (!File.Exists(cleanOafPath))
            {
                Console.WriteLine($"[ERROR] Clean archive backup not found at {cleanOafPath}");
                return false;
            }
            byte[] patchedGen = (byte[])origGen.Clone();
            int tableStart = 0x05768;
            int localPatched = 0, remoteTokenPatched = 0, deliverableTokens = 0;
            // Diverse pool of 30 fun collectible/junk visuals so remote/friend checks never look like identical Baseball Cards!
            // 1. Inside ApplyMultiworldPatchToArchive:
            //    Never overwrite Cash (#000-#027) or Nose Jobs (#053-#057)!
            int[] mysteryVisualIndices = {
                601, 602, 603, 604, 605, 606, 607, 608, 609, 610,
                611, 612, 613, 614, 615, 616, 617, 618, 619, 620
            };

            foreach (var kv in slotMapping)
            {
                long locId = kv.Key;
                if (locId < 10000 || locId >= 20000) continue;

                int slotIdx = (int)(locId - 10000);
                // Protect Cash (#000-#027) and Nose Jobs (#053-#057) from ever being overwritten
                if (slotIdx <= 27 || (slotIdx >= 53 && slotIdx <= 57) || slotIdx >= 995) continue;

                int dstOffset = tableStart + (slotIdx * 88) + 4;
                uint slotHash = indexToBlueprintHash[slotIdx];
                blueprintHashToLocations[slotHash] = new List<long> { locId };

                SlotTargetInfo target = kv.Value;
                // Deliverable items are granted by flipping an unlock when received, so the chest only holds a token.
                bool isDeliverable = deliverableItemIds.Contains(target.item_id);
                if (isDeliverable && target.player == myPlayerSlot) deliverableTokens++;
                if (target.player == myPlayerSlot && target.item_id >= 10000 && target.item_id < 20000 && !isDeliverable)
                {
                    int targetItemIdx = (int)(target.item_id - 10000);
                    int srcOffset = tableStart + (targetItemIdx * 88) + 4;
                    Array.Copy(origGen, srcOffset, patchedGen, dstOffset, 0x54);
                    localPatched++;
                }
                else
                {
                    int visualIdx = mysteryVisualIndices[slotIdx % mysteryVisualIndices.Length];
                    int srcOffset = tableStart + (visualIdx * 88) + 4;
                    Array.Copy(origGen, srcOffset, patchedGen, dstOffset, 0x54);
                    remoteTokenPatched++;
                }
            }

            // Runs AFTER the clones: a clone copies its whole record (level requirement included) from the original
            // table, so removing the caps first would let every cloned weapon/armor keep its real requirement.
            // Remove level caps (+0x44 = 1) & make Clyde's 4 tutorial rack weapons (#978-#981) $0.00
            for (int idx = 0; idx < 995; idx++)
            {
                int structStart = tableStart + (idx * 88);
                int reqLv = BitConverter.ToInt32(patchedGen, structStart + 0x44);
                if (idx >= 978 && idx <= 981)
                {
                    BitConverter.GetBytes(0).CopyTo(patchedGen, structStart + 0x0C);
                    BitConverter.GetBytes(1).CopyTo(patchedGen, structStart + 0x44);
                }
                else if (reqLv > 1 && reqLv <= 20)
                {
                    BitConverter.GetBytes(1).CopyTo(patchedGen, structStart + 0x44);
                }
            }

            try
            {
                if (File.Exists(seedMarker)) File.Delete(seedMarker);
                File.Copy(cleanOafPath, oafPath, overwrite: true);
                byte[] oafBytes = File.ReadAllBytes(oafPath);
                int genOff = ((ReadOnlySpan<byte>)oafBytes).IndexOf(origGen);
                if (genOff == -1)
                {
                    Console.WriteLine("[ERROR] Could not locate generated_item_blueprints.ogd inside data_archive.oaf!");
                    return false;
                }
                using (FileStream fs = new FileStream(oafPath, FileMode.Open, FileAccess.Write))
                {
                    fs.Seek(genOff, SeekOrigin.Begin);
                    fs.Write(patchedGen, 0, patchedGen.Length);
                    PatchJimboDialogue(fs, oafBytes);
                }

                // Read the table back so a silent write failure can't leave an old seed in place.
                byte[] check = new byte[patchedGen.Length];
                using (FileStream vs = new FileStream(oafPath, FileMode.Open, FileAccess.Read))
                {
                    vs.Seek(genOff, SeekOrigin.Begin);
                    int n = 0;
                    while (n < check.Length) { int r = vs.Read(check, n, check.Length - n); if (r <= 0) break; n += r; }
                }
                if (!check.AsSpan().SequenceEqual(patchedGen))
                {
                    Console.WriteLine("[ERROR] Verification failed: the item table in data_archive.oaf does not match the patch.");
                    return false;
                }
                File.WriteAllText(seedMarker, seed);
                Console.WriteLine($"[ARCHIVE PATCHED at 0x{genOff:X8}, seed {seed}] {localPatched} local items placed, {remoteTokenPatched} AP remote/friend checks armed ({deliverableTokens} of them deliverable)!");
                return true;
            }
            catch (Exception ex)
            {
                Console.WriteLine($"[ERROR] Patching data_archive.oaf failed: {ex.Message}");
                return false;
            }
        }

        /// <summary>
        /// Unlocks a friend the way a natural unlock changes memory:
        ///  (a) every flag-table record [hash][f1][f2][0] that has other friend records next to it gets f1=f2=1;
        ///  (b) the hash is appended to the 24-slot unlock list (header [.. .. 0x18 0x3EA], empty slots 0xDEADBF19).
        /// Logs every address it touched so a failed unlock can be diagnosed.
        /// </summary>
        static void InjectFriendUnlockLive(GameMemory mem, int pid, string friendId, uint friendHash,
                                           HashSet<uint> allFriendHashes, bool updateFriendList = true)
        {
            const int Chunk = 256 * 1024, Overlap = 1024;
            byte[] buf = new byte[Chunk];
            var tableWrites = new HashSet<long>();
            var listWrites = new HashSet<long>();
            var listAlready = 0;

            foreach (var (start, end) in mem.WritableRegions())
            {
                for (long addr = start; addr < end; addr += Chunk - Overlap)
                {
                    int read;
                    try
                    {
                        read = mem.Read(addr, buf, (int)Math.Min(Chunk, end - addr));
                    }
                    catch { continue; }
                    if (read < 32) continue;

                    for (int off = 0; off <= read - 16; off += 4)
                    {
                        // (a) flag-table record with a friend record close by
                        if (BitConverter.ToUInt32(buf, off) == friendHash)
                        {
                            int f1 = BitConverter.ToInt32(buf, off + 4);
                            int f2 = BitConverter.ToInt32(buf, off + 8);
                            int p3 = BitConverter.ToInt32(buf, off + 12);
                            if ((f1 == 0 || f1 == 1) && (f2 == 0 || f2 == 1) && p3 == 0 &&
                                HasFriendNeighbour(buf, read, off, allFriendHashes) &&
                                tableWrites.Add(addr + off))
                            {
                                try
                                {
                                    mem.Write(addr + off + 4, BitConverter.GetBytes(1).Concat(BitConverter.GetBytes(1)).ToArray());
                                }
                                catch { tableWrites.Remove(addr + off); }
                            }
                        }

                        // (b) 24-slot unlock list: header [?][?][0x18][0x3EA] then (hash, qty) slots
                        if (updateFriendList && off + 16 + 24 * 8 <= read &&
                            BitConverter.ToUInt32(buf, off + 8) == 0x18 &&
                            BitConverter.ToUInt32(buf, off + 12) == 0x3EA)
                        {
                            int slots = off + 16;
                            for (int i = 0; i < 24; i++)
                            {
                                uint h = BitConverter.ToUInt32(buf, slots + i * 8);
                                if (h == friendHash) { listAlready++; break; }
                                if (h == 0xDEADBF19)
                                {
                                    long target = addr + slots + i * 8;
                                    if (listWrites.Add(target))
                                    {
                                        try
                                        {
                                            mem.Write(target, BitConverter.GetBytes(friendHash).Concat(BitConverter.GetBytes(1)).ToArray());
                                        }
                                        catch { listWrites.Remove(target); }
                                    }
                                    break;
                                }
                            }
                        }
                    }
                }
            }

            Console.WriteLine($"[INJECT] {friendId} (0x{friendHash:X8}): flag records set: {tableWrites.Count}" +
                              (tableWrites.Count > 0 ? " @ " + string.Join(", ", tableWrites.Select(a => "0x" + a.ToString("X"))) : "") +
                              $"; unlock-list slots written: {listWrites.Count} (already present: {listAlready})");
            if (tableWrites.Count == 0)
                Console.WriteLine($"[INJECT] WARNING: no live friend table found for {friendId}; nothing was unlocked.");
        }

        static bool HasFriendNeighbour(byte[] buf, int read, int off, HashSet<uint> friendHashes)
        {
            for (int k = -8; k <= 8; k++)
            {
                if (k == 0) continue;
                int o = off + k * 16;
                if (o < 0 || o + 4 > read) continue;
                if (friendHashes.Contains(BitConverter.ToUInt32(buf, o))) return true;
            }
            return false;
        }

    }
}