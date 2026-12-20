"""Extract PT_LOAD from the statically linked RV32 ELF to reset memory."""
import struct,sys
from pathlib import Path
b=Path(sys.argv[1]).read_bytes()
if b[:6]!=b'\x7fELF\x01\x01' or struct.unpack_from('<H',b,18)[0]!=243: raise ValueError('ELF')
ph=struct.unpack_from('<I',b,28)[0]
step,n=struct.unpack_from('<HH',b,42)
image=bytearray()
for i in range(n):
    typ,off,v,p,size,mem,*_=struct.unpack_from('<8I',b,ph+i*step)
    if typ!=1: continue
    if p!=v or p+mem>0x6800 or off+size>len(b) or size>mem: raise ValueError('segment')
    image.extend(bytes(max(0,p+mem-len(image))))
    image[p:p+size]=b[off:off+size]
if not image or image[:4]!=bytes.fromhex('37810000'): raise ValueError('entry')
Path(sys.argv[2]).write_bytes(image)
