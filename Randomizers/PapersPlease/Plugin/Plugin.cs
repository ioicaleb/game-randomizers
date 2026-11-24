// Papers, Please Archipelago plugin (BepInEx 6 IL2CPP, native Linux or Windows/Proton).
//
// The Archipelago connection lives in the Launcher client (apworld Client.py). This plugin only touches the game and
// talks to the client through two text files in BepInEx/config/PapersPleaseAP/:
//   state.txt   written by the client: received items and options (re-read every 2 seconds)
//   events.txt  appended here: things that happened ("day 5", "token antegria", "ending escape", "buy_upgrade X")
//
// What it changes (see Randomizers/PapersPlease/DESIGN.md):
//   tools     each story Day's featureFlags: randomized tool bits follow the items you've received
//   upgrades  StoryState.giveUpgrade is blocked unless the upgrade was received; buying one at night is a check
//   vouchers  Budget.addLine: rent / food / heat / medicine lines cost 0 while a ministry voucher covers them
//   credits   "Night/Savings" story fact
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using BepInEx;
using BepInEx.Logging;
using BepInEx.Unity.IL2CPP;
using HarmonyLib;
using UnityEngine;

namespace PapersPleaseArchipelago
{
    [BepInPlugin("com.ioicaleb.papersplease.ap", "Papers, Please Archipelago", "0.9.0")]
    public class Plugin : BasePlugin
    {
        internal static ManualLogSource L = null!;
        internal static string Dir = "";

        public override void Load()
        {
            L = Log;
            Dir = Path.Combine(Paths.ConfigPath, "PapersPleaseAP");
            Directory.CreateDirectory(Dir);
            var harmony = new Harmony("com.ioicaleb.papersplease.ap");
            // each patch on its own: one that fails to apply is logged and the others (and the ticker) still run
            Patch(harmony, AccessTools.Method(typeof(play.day.Day), "__hx_ctor_play_day_Day"), postfix: nameof(Patches.DayCreated));
            Patch(harmony, AccessTools.Method(typeof(play.StoryState), nameof(play.StoryState.giveUpgrade)), prefix: nameof(Patches.GiveUpgrade));
            Patch(harmony, AccessTools.Method(typeof(play.night.Budget), nameof(play.night.Budget.addLine)), prefix: nameof(Patches.BudgetLine));
            Patch(harmony, AccessTools.Method(typeof(play.screen.EndScreen), "__hx_ctor_play_screen_EndScreen"), postfix: nameof(Patches.EndReached));
            AddComponent<Ticker>();
            L.LogInfo("Papers, Please Archipelago loaded. Bridge folder: " + Dir);
        }

        static void Patch(Harmony harmony, System.Reflection.MethodBase? target, string? prefix = null, string? postfix = null)
        {
            string what = prefix ?? postfix ?? "?";
            try
            {
                if (target == null) { L.LogError("patch target missing for " + what); return; }
                harmony.Patch(target,
                    prefix: prefix == null ? null : new HarmonyMethod(typeof(Patches), prefix),
                    postfix: postfix == null ? null : new HarmonyMethod(typeof(Patches), postfix));
                L.LogInfo($"patched {target.DeclaringType?.Name}.{target.Name} ({what})");
            }
            catch (Exception e) { L.LogError($"could not patch {target?.DeclaringType?.Name}.{target?.Name}: {e.Message}"); }
        }
    }

    // ---------------------------------------------------------------------------------------------------------------
    // state from the client
    // ---------------------------------------------------------------------------------------------------------------
    internal static class State
    {
        public static bool Loaded;
        public static int ToolMask;                       // feature bits the randomizer controls
        public static int ReceivedTools;                  // feature bits received
        public static readonly HashSet<string> Upgrades = new();
        public static readonly Dictionary<string, int> Vouchers = new();   // food / heat / rent / medicine -> count
        public static readonly List<(string index, int credits)> Grants = new();
        public static string Slot = "noslot";

        public static void Read()
        {
            string path = Path.Combine(Plugin.Dir, "state.txt");
            if (!File.Exists(path)) return;
            string text;
            try { text = File.ReadAllText(path); } catch { return; }
            if (!text.Contains("\nend")) return;               // half-written; next time
            int mask = 0, tools = 0;
            var upgrades = new HashSet<string>();
            var vouchers = new Dictionary<string, int>();
            var grants = new List<(string, int)>();
            string slot = "noslot";
            foreach (string raw in text.Split('\n'))
            {
                string[] w = raw.Trim().Split(' ', StringSplitOptions.RemoveEmptyEntries);
                if (w.Length < 2) continue;
                switch (w[0])
                {
                    case "toolset": mask |= Features.Bit(w[1]); break;      // a tool the randomizer controls
                    case "tool": tools |= Features.Bit(w[1]); break;        // a tool received
                    case "upgrade": upgrades.Add(w[1]); break;
                    case "voucher": vouchers[w[1]] = vouchers.GetValueOrDefault(w[1]) + 1; break;
                    case "grant" when w.Length >= 4 && w[2] == "credits": grants.Add((w[1], int.Parse(w[3]))); break;
                    case "slot": slot = w[1]; break;
                }
            }
            ToolMask = mask; ReceivedTools = tools; Slot = slot;
            Upgrades.Clear(); Upgrades.UnionWith(upgrades);
            Vouchers.Clear(); foreach (var kv in vouchers) Vouchers[kv.Key] = kv.Value;
            Grants.Clear(); Grants.AddRange(grants);
            Loaded = true;
        }
    }

    // play.day.Feature values by name -> their bit in Day.featureFlags (the enum's own _hx_index, read from the game)
    internal static class Features
    {
        static readonly Dictionary<string, int> Index = new();

        public static int Bit(string name)
        {
            if (!Index.TryGetValue(name, out int i))
            {
                i = -1;
                try
                {
                    var prop = typeof(play.day.Feature).GetProperty(name, System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Static);
                    if (prop?.GetValue(null) is haxe.lang.Enum e) i = e._hx_index;
                }
                catch (Exception ex) { Plugin.L.LogError($"feature {name}: {ex.Message}"); }
                Index[name] = i;
                Plugin.L.LogInfo($"feature {name} = bit {i}");
            }
            return i < 0 ? 0 : 1 << i;
        }
    }

    internal static class Events
    {
        static readonly HashSet<string> Sent = new();
        // tagged with the client's slot key, so only that seed's client acts on it; nothing is reported without a client
        public static void Emit(string line)
        {
            if (!State.Loaded) return;
            string tagged = State.Slot + " " + line;
            if (!Sent.Add(tagged)) return;
            try { File.AppendAllText(Path.Combine(Plugin.Dir, "events.txt"), tagged + "\n"); } catch { }
            Plugin.L.LogInfo("event: " + tagged);
        }
    }

    // per save: which grants were paid and which voucher nights were used (BepInEx/config/PapersPleaseAP/save_*.txt)
    internal static class SaveMemory
    {
        static string _key = "";
        static readonly HashSet<string> Lines = new();

        static string PathFor(string key) => Path.Combine(Plugin.Dir, "save_" + string.Concat(key.Select(c => char.IsLetterOrDigit(c) || c == '-' ? c : '_')) + ".txt");

        public static void Use(string saveId)
        {
            string key = State.Slot + "_" + saveId;
            if (key == _key) return;
            _key = key;
            Lines.Clear();
            try { if (File.Exists(PathFor(key))) Lines.UnionWith(File.ReadAllLines(PathFor(key))); } catch { }
        }

        public static bool Has(string line) => Lines.Contains(line);
        public static int Count(string prefix) => Lines.Count(l => l.StartsWith(prefix));
        public static void Add(string line)
        {
            if (!Lines.Add(line)) return;
            try { File.AppendAllText(PathFor(_key), line + "\n"); } catch { }
        }
    }

    // ---------------------------------------------------------------------------------------------------------------
    // patches
    // ---------------------------------------------------------------------------------------------------------------
    internal static class Patches
    {
        internal static play.StoryState? Story;
        internal static bool GivingFromAp;

        static string SaveId() { try { return Story?.saveId ?? "nosave"; } catch { return "nosave"; } }

        // Every story day: randomized tools follow the multiworld; the rest of the day's features stay vanilla.
        // Haxe-generated constructors are tiny wrappers around a static __hx_ctor_* method, and the compiler inlines
        // the wrapper, so the real constructor never runs on its own. Patch the __hx_ctor methods instead.
        // Harmony reserves parameter names starting with "__", so the helper's (__hx_this, run_, id_, endless_)
        // are taken by position
        internal static void DayCreated(play.day.Day __0, play.day.DayRun __1, int __2, play.day.Endless __3)
        {
            play.day.Day __instance = __0;
            play.day.DayRun run_ = __1;
            int id_ = __2;
            play.day.Endless endless_ = __3;
            try
            {
                if (endless_ != null) return;                       // endless mode isn't part of the randomizer
                State.Read();                                       // pick up the client's slot before reporting
                Story = run_.storyState;
                SaveMemory.Use(SaveId());
                int vanilla = __instance.featureFlags;
                Plugin.L.LogInfo($"day {id_}: vanilla features 0x{vanilla:X}");
                for (int d = 1; d <= id_; d++) Events.Emit("day " + d);   // reaching a day means you worked every day before it
                if (!State.Loaded) return;
                __instance.featureFlags = (vanilla & ~State.ToolMask) | (State.ReceivedTools & State.ToolMask);
                Plugin.L.LogInfo($"day {id_}: features now 0x{__instance.featureFlags:X}");
            }
            catch (Exception e) { Plugin.L.LogError(e); }
        }

        // Booth upgrades come from the multiworld. Buying one at night is a check instead.
        internal static bool GiveUpgrade(play.Upgrade __0)
        {
            play.Upgrade upgrade = __0;
            if (GivingFromAp || !State.Loaded) return true;
            string name = UpgradeName(upgrade);
            Events.Emit("buy_upgrade " + name);
            return State.Upgrades.Contains(name);
        }

        internal static string UpgradeName(play.Upgrade u)
        {
            try { return u.GetIl2CppType().Name.Replace("Upgrade_", ""); } catch { return "?"; }
        }

        // Ministry vouchers: a covered budget line costs nothing.
        // (kind, name, cost, mustPay, yesNoOp), by position
        internal static void BudgetLine(play.night.LineKind __0, string __1, ref int __2)
        {
            play.night.LineKind kind = __0;
            string name = __1;
            try
            {
                if (!State.Loaded || __2 <= 0 || Story == null) return;
                string k = kind.GetIl2CppType().Name.Replace("LineKind_", "").ToLowerInvariant();
                int day = Story.get_dayId();
                bool free = k switch
                {
                    "food" => UseNights("food", day, 3),
                    "heat" => UseNights("heat", day, 3),
                    "rent" => UseNights("rent", day, 1),
                    "medicine" => UseOnce("medicine", day + ":" + name),
                    _ => false,
                };
                if (free)
                {
                    Plugin.L.LogInfo($"voucher: {k} ({name}) is free tonight");
                    __2 = 0;
                }
            }
            catch (Exception e) { Plugin.L.LogError(e); }
        }

        // each voucher covers `nightsEach` nights; a night already covered stays covered if the budget is rebuilt
        static bool UseNights(string kind, int day, int nightsEach)
        {
            string line = $"{kind} {day}";
            if (SaveMemory.Has(line)) return true;
            if (SaveMemory.Count(kind + " ") >= State.Vouchers.GetValueOrDefault(kind) * nightsEach) return false;
            SaveMemory.Add(line);
            return true;
        }

        static bool UseOnce(string kind, string what)
        {
            string line = $"{kind} {what}";
            if (SaveMemory.Has(line)) return true;
            if (SaveMemory.Count(kind + " ") >= State.Vouchers.GetValueOrDefault(kind)) return false;
            SaveMemory.Add(line);
            return true;
        }

        // Endings
        internal static void EndReached(string __4)
        {
            Events.Emit("ending " + __4);      // (__hx_this, parent, alltimeStats, storyFacts, endId_)
        }
    }

    // ---------------------------------------------------------------------------------------------------------------
    // once a frame: read the client's state, give upgrades and credits, report tokens
    // ---------------------------------------------------------------------------------------------------------------
    public class Ticker : MonoBehaviour
    {
        public Ticker(IntPtr ptr) : base(ptr) { }
        float _next;
        bool _loggedFeatures;

        public void Update()
        {
            if (Time.unscaledTime < _next) return;
            _next = Time.unscaledTime + 2f;
            try
            {
                if (!_loggedFeatures)          // once: every feature's real bit, for the logs
                {
                    _loggedFeatures = true;
                    foreach (string f in new[] { "INSPECT", "GATE_DENIAL", "DETAIN", "FINGERPRINT", "SEARCH", "FILER", "SNIPING",
                                                 "FORGERY", "CRIMINALS", "DENIAL_REASON", "BORDER_TARGET",
                                                 "KEEP_ESCAPE_PASSPORTS", "SUICIDE_BOMBER", "HARDER" })
                        Features.Bit(f);
                }
                State.Read();
                var story = Patches.Story;
                if (!State.Loaded || story == null) return;
                int today = story.get_dayId();                  // days reached (also covers a client that connects mid-day)
                for (int d = 1; d <= today; d++) Events.Emit("day " + d);
                GiveUpgrades(story);
                GiveCredits(story);
                ReportTokens(story);
            }
            catch (Exception e) { Plugin.L.LogError(e); }
        }

        static readonly (string name, Func<play.Upgrade> get)[] AllUpgrades =
        {
            ("INSPECT_HOTKEY", () => play.Upgrade.INSPECT_HOTKEY),
            ("INSPECT_DOUBLECLICK", () => play.Upgrade.INSPECT_DOUBLECLICK),
            ("RULEBOOK_TABS", () => play.Upgrade.RULEBOOK_TABS),
            ("STAMPBAR_HOTKEY", () => play.Upgrade.STAMPBAR_HOTKEY),
            ("BOOTH_MULTITOUCH", () => play.Upgrade.BOOTH_MULTITOUCH),
        };

        static void GiveUpgrades(play.StoryState story)
        {
            foreach (var (name, get) in AllUpgrades)
            {
                if (!State.Upgrades.Contains(name)) continue;
                var u = get();
                if (story.hasUpgrade(u)) continue;
                Patches.GivingFromAp = true;
                try { story.giveUpgrade(u); Plugin.L.LogInfo("gave booth upgrade " + name); }
                finally { Patches.GivingFromAp = false; }
            }
        }

        static void GiveCredits(play.StoryState story)
        {
            foreach (var (index, credits) in State.Grants)
            {
                string line = "grant " + index;
                if (SaveMemory.Has(line)) continue;
                int savings = story.facts.getValueInt("Night/Savings", null);
                story.facts.setValueInt("Night/Savings", savings + credits);
                SaveMemory.Add(line);
                Plugin.L.LogInfo($"Ministry of Labor bonus: +{credits} credits");
            }
        }

        static void ReportTokens(play.StoryState story)
        {
            string ids = story.facts.getValueText("Night/TokenIds", "") ?? "";
            foreach (string id in ids.Split(new[] { ',', ' ', ';', '|' }, StringSplitOptions.RemoveEmptyEntries))
                Events.Emit("token " + id.ToLowerInvariant());
        }
    }
}
