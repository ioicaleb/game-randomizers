"""Research: like live_channel_test.py, but the loop writes every goal in the level, whether it is won, and its
menu name to rethawed.ini ([Goals] and [GoalNames]). Set THAW_GAME_DIR and THAW_ORIG."""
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
DOT=b'\x08'; LB=b'\x05'; RB=b'\x06'
def setv(sec,key_tokens,val_tokens,fn='RT_SetINIValue'): return EOL+name(fn)+name('Section')+EQ+string(sec)+name('key')+EQ+key_tokens+name('Value')+EQ+val_tokens
_cond=name('GoalManager_HasWonGoal')+name('name')+EQ+L+name('g')
_then=EOL+name('won')+EQ+integer(1)+EOL
_inner=_cond+_then
_t2=(EOL+L+name('goal_description')+EQ+LP+name(0x1b0b563a)+b'\x08'+L+name('g')+RP
     +EOL+name('RT_SetINIString')+name('Section')+EQ+string('GoalNames')+name('key')+EQ+L+name('k')+name('Value')+EQ+LP+L+name('goal_description')+b'\x08'+name('view_goals_text')+RP+EOL)
_c2=name('StructureContains')+name('structure')+EQ+name(0x1b0b563a)+L+name('g')
NAMEBLOCK=EOL+b'\x47'+struct.pack('<H',3+len(_c2+_t2))+_c2+_t2+b'\x28'
IFBLOCK=EOL+b'\x47'+struct.pack('<H',3+len(_inner))+_inner+b'\x28'
body=(EOL+name('n')+EQ+integer(0)
 +EOL+b'\x20'
 +setv('Claude',string('Tick'),L+name('n'))
 +EOL+name('GoalManager_GetGoalList')
 +EOL+name('GetArraySize')+L+name('goalList')
 +setv('Claude',string('GoalCount'),L+name('array_size'))
 +EOL+name('i')+EQ+integer(0)
 +EOL+b'\x20'
 +EOL+name('g')+EQ+LP+L+name('goalList')+LB+L+name('i')+RB+DOT+name('GoalId')+RP
 +EOL+name('FormatText')+name('TextName')+EQ+name('k')+string('g%d')+name('d')+EQ+L+name('i')
 +setv('Goals',L+name('k'),L+name('g'),'RT_SetINIChecksum')
 +EOL+name('FormatText')+name('TextName')+EQ+name('w')+string('won%d')+name('d')+EQ+L+name('i')
 +EOL+name('won')+EQ+integer(0)
 +IFBLOCK
 +NAMEBLOCK
 +setv('Goals',L+name('w'),L+name('won'))
 +EOL+L+name('i')+EQ+LP+L+name('i')+PLUS+integer(1)+RP
 +EOL+b'\x21'+L+name('array_size')
 +EOL+L+name('n')+EQ+LP+L+name('n')+PLUS+integer(1)+RP
 +EOL+name('wait')+integer(5)+name('seconds')
 +EOL+b'\x21'+EOL+END)
prefix=(EOL+name('KillSpawnedScript')+name('name')+EQ+name(loopk)+EOL+name('SpawnScriptLater')+name(loopk))
hook('scripts\\engine\\tod_manager.qb.wpc',0xd99ee043,prefix,[(loopk,body)])
open(G+'/qb.pab.wpc','wb').write(pab); open(G+'/qb.pak.wpc','wb').write(pak)
print('ok')
