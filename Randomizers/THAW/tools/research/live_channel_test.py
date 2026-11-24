"""Research: rebuild qb.pab.wpc so the time-of-day setup script starts a loop that reloads mod/Qb/claude_ap.qb.wpc
and writes values to rethawed.ini. Set THAW_GAME_DIR, and THAW_ORIG to a folder holding untouched qb.pak.wpc/qb.pab.wpc."""
import struct, sys, os
sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from qbasm import *
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from thaw_qb import lzss as lz
G=os.path.join(os.environ['THAW_GAME_DIR'], 'data', 'mod')
BK=os.environ.get('THAW_ORIG', 'orig')
pak=bytearray(open(BK+'/qb.pak.wpc','rb').read()); pab=bytearray(open(BK+'/qb.pab.wpc','rb').read())
def entry(target):
    i=0
    while pak[i+0x20:i+0xC0].split(b'\0')[0].decode('latin1')!=target: i+=0xC0
    return i
def literal_lzss(body):
    out=bytearray()
    for k in range(0,len(body),8):
        chunk=body[k:k+8]; out.append(0xFF); out+=chunk
    return bytes(out)
def hook(target, key, prefix, extra_items):
    i=entry(target); t,off,size=struct.unpack_from('<III',pak,i); s=i+off-len(pak)
    F=bytearray(pab[s:s+size]); fid=struct.unpack_from('<I',F,36)[0]
    h=F.find(struct.pack('<III',0x00070400,key,fid)); assert h>=0 and h%4==0
    p=struct.unpack_from('<I',F,h+12)[0]; assert F[p:p+4]==b'\xce\xfa\xbe\xba'
    u,c=struct.unpack_from('<II',F,p+4); d=F[p+12:p+12+c]; orig=d if u==c else lz(d,u)
    prefix=prefix+EOL*((-len(prefix))%4); newbody=prefix+orig
    F+=b'\0'*((-len(F))%4)
    for k,body in [(key,newbody)]+extra_items:
        F+=script_item(k,fid,body,len(F))
    struct.pack_into('<I',F,4,len(F))
    pos=(len(pab)+15)&~15; pab.extend(b'\0'*(pos-len(pab))+F)
    struct.pack_into('<II',pak,i+4,pos-i+len(pak),len(F))
L=b'\x2d'; loopk=qk('claude_ap_loop')
body=(EOL+name('n')+EQ+integer(0)
 +EOL+b'\x20'
 +EOL+name('UnloadQB')+string('mod/Qb/claude_ap.qb.wpc')
 +EOL+name('LoadQB')+string('mod/Qb/claude_ap.qb.wpc')+name('HEAP')+EQ+name('ScriptHeap')
 +EOL+name('RT_SetINIValue')+name('Section')+EQ+string('Claude')+name('key')+EQ+string('Tick')+name('Value')+EQ+L+name('n')
 +EOL+name('RT_SetINIValue')+name('Section')+EQ+string('Claude')+name('key')+EQ+string('Echo')+name('Value')+EQ+LP+name('claude_ap_ping')+RP
 +EOL+L+name('n')+EQ+LP+L+name('n')+PLUS+integer(1)+RP
 +EOL+name('wait')+integer(2)+name('seconds')
 +EOL+b'\x21'+EOL+END)
prefix=(EOL+name('KillSpawnedScript')+name('name')+EQ+name(loopk)+EOL+name('SpawnScriptLater')+name(loopk))
hook('scripts\\engine\\tod_manager.qb.wpc',0xd99ee043,prefix,[(loopk,body)])
open(G+'/qb.pab.wpc','wb').write(pab); open(G+'/qb.pak.wpc','wb').write(pak)
print('ok')
