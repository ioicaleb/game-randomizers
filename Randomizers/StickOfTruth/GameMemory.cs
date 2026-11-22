// Reading and writing the running game's memory, on Linux (Proton) and Windows.
//
// Linux:   the game is a normal process; /proc/<pid>/maps lists its memory and /proc/<pid>/mem reads/writes it.
// Windows: OpenProcess + VirtualQueryEx (list memory) + ReadProcessMemory / WriteProcessMemory.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Runtime.InteropServices;

namespace SoT
{
    public abstract class GameMemory : IDisposable
    {
        public const string ExeName = "South Park - The Stick of Truth";

        public int Pid { get; }
        protected GameMemory(int pid) { Pid = pid; }

        /// <summary>Reads up to count bytes at addr into buf; returns how many were read (0 if unreadable).</summary>
        public abstract int Read(long addr, byte[] buf, int count);
        public abstract void Write(long addr, byte[] data);
        /// <summary>Every committed, writable memory range (where the game keeps its live data).</summary>
        public abstract IEnumerable<(long start, long end)> WritableRegions();
        public abstract bool IsAlive { get; }
        public abstract void Dispose();

        public static GameMemory Open(int pid) =>
            OperatingSystem.IsWindows() ? new WindowsMemory(pid) : new LinuxMemory(pid);

        /// <summary>The game's process id, or -1. If several match, the one using the most memory is the real game.</summary>
        public static int FindGamePid()
        {
            if (OperatingSystem.IsWindows())
            {
                var best = Process.GetProcessesByName(ExeName).OrderByDescending(p => { try { return p.WorkingSet64; } catch { return 0L; } }).FirstOrDefault();
                return best?.Id ?? -1;
            }
            int bestPid = -1;
            long maxRss = 0;
            foreach (string procDir in Directory.GetDirectories("/proc"))
            {
                if (!int.TryParse(Path.GetFileName(procDir), out int pid)) continue;
                try
                {
                    string cmd = File.ReadAllText(Path.Combine(procDir, "cmdline")).Replace('\0', ' ');
                    if (!cmd.Contains(ExeName + ".exe", StringComparison.OrdinalIgnoreCase) ||
                        cmd.Contains("steam.exe", StringComparison.OrdinalIgnoreCase) ||
                        cmd.Contains("proton", StringComparison.OrdinalIgnoreCase) ||
                        cmd.Contains("steam-runtime", StringComparison.OrdinalIgnoreCase)) continue;
                    string rssLine = File.ReadLines(Path.Combine(procDir, "status")).FirstOrDefault(l => l.StartsWith("VmRSS:")) ?? "";
                    if (long.TryParse(new string(rssLine.Where(char.IsDigit).ToArray()), out long rss) && rss > maxRss)
                    {
                        maxRss = rss;
                        bestPid = pid;
                    }
                }
                catch (IOException) { }               // the process exited while we looked
                catch (UnauthorizedAccessException) { }
            }
            return bestPid;
        }
    }

    sealed class LinuxMemory : GameMemory
    {
        readonly FileStream _mem;

        public LinuxMemory(int pid) : base(pid)
        {
            _mem = new FileStream($"/proc/{pid}/mem", FileMode.Open, FileAccess.ReadWrite);
        }

        public override int Read(long addr, byte[] buf, int count)
        {
            try
            {
                _mem.Seek(addr, SeekOrigin.Begin);
                return _mem.Read(buf, 0, count);
            }
            catch (IOException) { return 0; }
        }

        public override void Write(long addr, byte[] data)
        {
            _mem.Seek(addr, SeekOrigin.Begin);
            _mem.Write(data, 0, data.Length);
        }

        public override IEnumerable<(long start, long end)> WritableRegions()
        {
            foreach (string line in File.ReadLines($"/proc/{Pid}/maps"))
            {
                string[] p = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
                if (p.Length < 2 || !p[1].StartsWith("rw")) continue;
                string[] r = p[0].Split('-');
                long s = Convert.ToInt64(r[0], 16), e = Convert.ToInt64(r[1], 16);
                if (s >= 0x7F0000000000L) continue;     // Linux-side libraries, not the game
                yield return (s, e);
            }
        }

        public override bool IsAlive => Directory.Exists($"/proc/{Pid}");
        public override void Dispose() => _mem.Dispose();
    }

    sealed class WindowsMemory : GameMemory
    {
        const uint PROCESS_VM_READ = 0x0010, PROCESS_VM_WRITE = 0x0020, PROCESS_VM_OPERATION = 0x0008,
                   PROCESS_QUERY_INFORMATION = 0x0400, SYNCHRONIZE = 0x00100000;
        const uint MEM_COMMIT = 0x1000, PAGE_GUARD = 0x100;
        const uint WRITABLE = 0x04 | 0x08 | 0x40 | 0x80;   // READWRITE, WRITECOPY, EXECUTE_READWRITE, EXECUTE_WRITECOPY

        [StructLayout(LayoutKind.Sequential)]
        struct MEMORY_BASIC_INFORMATION
        {
            public IntPtr BaseAddress, AllocationBase;
            public uint AllocationProtect;
            public IntPtr RegionSize;
            public uint State, Protect, Type;
        }

        [DllImport("kernel32.dll", SetLastError = true)] static extern IntPtr OpenProcess(uint access, bool inherit, int pid);
        [DllImport("kernel32.dll")] static extern bool CloseHandle(IntPtr h);
        [DllImport("kernel32.dll")] static extern bool ReadProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr read);
        [DllImport("kernel32.dll")] static extern bool WriteProcessMemory(IntPtr h, IntPtr addr, byte[] buf, IntPtr size, out IntPtr written);
        [DllImport("kernel32.dll")] static extern IntPtr VirtualQueryEx(IntPtr h, IntPtr addr, out MEMORY_BASIC_INFORMATION info, IntPtr length);
        [DllImport("kernel32.dll")] static extern uint WaitForSingleObject(IntPtr h, uint ms);

        readonly IntPtr _h;

        public WindowsMemory(int pid) : base(pid)
        {
            _h = OpenProcess(PROCESS_VM_READ | PROCESS_VM_WRITE | PROCESS_VM_OPERATION | PROCESS_QUERY_INFORMATION | SYNCHRONIZE, false, pid);
            if (_h == IntPtr.Zero)
                throw new UnauthorizedAccessException($"OpenProcess failed (error {Marshal.GetLastWin32Error()}). Try running the client as administrator.");
        }

        public override int Read(long addr, byte[] buf, int count)
        {
            return ReadProcessMemory(_h, new IntPtr(addr), buf, new IntPtr(count), out IntPtr read) ? (int)read : 0;
        }

        public override void Write(long addr, byte[] data)
        {
            if (!WriteProcessMemory(_h, new IntPtr(addr), data, new IntPtr(data.Length), out _))
                throw new IOException($"WriteProcessMemory failed at 0x{addr:X}");
        }

        public override IEnumerable<(long start, long end)> WritableRegions()
        {
            long addr = 0;
            int size = Marshal.SizeOf<MEMORY_BASIC_INFORMATION>();
            while (VirtualQueryEx(_h, new IntPtr(addr), out var info, new IntPtr(size)) != IntPtr.Zero)
            {
                long start = info.BaseAddress.ToInt64(), len = info.RegionSize.ToInt64();
                if (len <= 0) break;
                if (info.State == MEM_COMMIT && (info.Protect & WRITABLE) != 0 && (info.Protect & PAGE_GUARD) == 0)
                    yield return (start, start + len);
                addr = start + len;
            }
        }

        public override bool IsAlive => WaitForSingleObject(_h, 0) != 0;   // 0 = signalled = exited
        public override void Dispose() => CloseHandle(_h);
    }
}
