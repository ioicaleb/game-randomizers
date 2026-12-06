import struct, sys
sys.path.insert(0,'.')
from qbasm import qk, HEADER_MAGIC
def data_file(values: dict) -> bytes:
    fid=qk('mod\\qb\\claude_ap.qb')
    out=bytearray(28)
    for k,v in values.items():
        out+=struct.pack('<5I',0x00010400,qk(k),fid,v & 0xffffffff,0)
    struct.pack_into('<I',out,4,len(out)); out[8:28]=HEADER_MAGIC
    return bytes(out)
if __name__=='__main__':
    open(sys.argv[1],'wb').write(data_file({'claude_ap_ping':int(sys.argv[2])}))
