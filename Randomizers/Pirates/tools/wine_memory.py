"""Research helper, run with a Windows Python inside the game's Wine prefix (or on Windows).

    python wine_memory.py find HEXBYTES | read ADDR_HEX COUNT | write ADDR_HEX HEXBYTES
"""
import ctypes, ctypes.wintypes as W, sys, json
k=ctypes.WinDLL('kernel32',use_last_error=True)
class PE(ctypes.Structure):
    _fields_=[('dwSize',W.DWORD),('cntUsage',W.DWORD),('th32ProcessID',W.DWORD),('th32DefaultHeapID',ctypes.c_void_p),('th32ModuleID',W.DWORD),('cntThreads',W.DWORD),('th32ParentProcessID',W.DWORD),('pcPriClassBase',ctypes.c_long),('dwFlags',W.DWORD),('szExeFile',ctypes.c_char*260)]
class MBI(ctypes.Structure):
    _fields_=[('BaseAddress',ctypes.c_void_p),('AllocationBase',ctypes.c_void_p),('AllocationProtect',W.DWORD),('RegionSize',ctypes.c_size_t),('State',W.DWORD),('Protect',W.DWORD),('Type',W.DWORD)]
k.VirtualQueryEx.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.POINTER(MBI),ctypes.c_size_t]
k.ReadProcessMemory.argtypes=[W.HANDLE,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_size_t)]
k.WriteProcessMemory.argtypes=k.ReadProcessMemory.argtypes
def pid():
    s=k.CreateToolhelp32Snapshot(2,0); e=PE(); e.dwSize=ctypes.sizeof(PE)
    ok=k.Process32First(s,ctypes.byref(e))
    while ok:
        if e.szExeFile.lower()==b'pirates!.exe': return e.th32ProcessID
        ok=k.Process32Next(s,ctypes.byref(e))
h=k.OpenProcess(0x1F0FFF,False,pid())
def regions(writable=True):
    a=0; m=MBI()
    while k.VirtualQueryEx(h,a,ctypes.byref(m),ctypes.sizeof(m)):
        base=m.BaseAddress or 0
        if m.State==0x1000 and (m.Protect&0xCC if writable else m.Protect&0xEE) and not m.Protect&0x100: yield base,m.RegionSize
        a=base+m.RegionSize
        if a>=0x7fff0000: break
def read(a,n):
    b=ctypes.create_string_buffer(n); g=ctypes.c_size_t()
    if not k.ReadProcessMemory(h,a,b,n,ctypes.byref(g)): return None
    return b.raw[:g.value]
cmd=sys.argv[1]; out={}
if cmd=='find':
    needle=bytes.fromhex(sys.argv[2]); hits=[]
    for base,size in regions(sys.argv[3:]!=['all']):
        b=read(base,size)
        if not b: continue
        i=b.find(needle)
        while i>=0 and len(hits)<100: hits.append(base+i); i=b.find(needle,i+1)
    out=[hex(x) for x in hits]
elif cmd=='read': out=read(int(sys.argv[2],16),int(sys.argv[3])).hex()
elif cmd=='write':
    d=bytes.fromhex(sys.argv[3]); g=ctypes.c_size_t(); out=bool(k.WriteProcessMemory(h,int(sys.argv[2],16),d,len(d),ctypes.byref(g)))
elif cmd=='modules':
    out={}
print(json.dumps(out))
