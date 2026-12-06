"""Tiny QB writer for THAW-era scripts (research)."""
import struct, zlib
def qk(s): return (zlib.crc32(s.lower().encode('latin1'))^0xffffffff)&0xffffffff
HEADER_MAGIC=bytes.fromhex('1c08020410040 80c0c08020414020 40c10100c00'.replace(' ',''))
EOL=b'\x01'
def name(s): return b'\x16'+struct.pack('<I', s if isinstance(s,int) else qk(s))
def integer(v): return b'\x17'+struct.pack('<i',v)
def string(s): b=s.encode('latin1')+b'\0'; return b'\x1b'+struct.pack('<I',len(b))+b
EQ=b'\x07'; LP=b'\x0e'; RP=b'\x0f'; PLUS=b'\x0b'; END=b'\x24'
def script_item(key, fid, body, at):
    data=b'\xce\xfa\xbe\xba'+struct.pack('<II',len(body),len(body))+body
    data+=b'\0'*((-len(data))%4)
    return struct.pack('<5I',0x00070400,key,fid,at+20,0)+data
def build(items, fid):
    """items: list of ('raw', header20+data, kind) or ('script', key, body)"""
    out=bytearray(28)
    for it in items:
        if it[0]=='script':
            out+=script_item(it[1],fid,it[2],len(out))
        elif it[0]=='rawscript':   # (key, original data block: magic + sizes + stored body + padding)
            out+=struct.pack('<5I',0x00070400,it[1],fid,len(out)+20,0)+it[2]
        else:
            raw=bytearray(it[1]); struct.pack_into('<I',raw,12,len(out)+20); out+=raw
    out[0:4]=b'\0\0\0\0'; struct.pack_into('<I',out,4,len(out)); out[8:28]=HEADER_MAGIC
    return bytes(out)
