# e-Reader link program format (what AC's GameCube side sends): 0x34-byte header + payload
import struct
def crc_er(data):
    # CRC32 reflected poly 0xEDB88320, init 0xAA478422, no final xor (m_eappli.c and the e-Reader ROM)
    tbl=[]
    for i in range(256):
        c=i
        for _ in range(8): c=(c>>1)^0xEDB88320 if c&1 else c>>1
        tbl.append(c)
    crc=0xAA478422
    for b in data: crc=tbl[(crc^b)&0xff]^(crc>>8)
    return crc
def build(payload, title=b"TEST", flags=3, b29=0, b2a=0, size2=0):
    hdr=bytearray(0x34)
    t=title[:36]; hdr[4:4+len(t)]=t
    hdr[0x28]=flags; hdr[0x29]=b29; hdr[0x2a]=b2a
    struct.pack_into("<I",hdr,0x2c,len(payload)); struct.pack_into("<I",hdr,0x30,size2)
    body=bytes(hdr)+payload
    if len(body)%4: body+=b"\0"*(4-len(body)%4)
    crc=crc_er(body[4:0x34+len(payload)+size2])
    return struct.pack("<I",crc)+body[4:]
def gc_send_form(prog_part):
    # apply the fixups m_eappli.c does before sending my_original.bin's program part
    send=bytearray(prog_part)
    struct.pack_into("<I",send,0x2c,len(send)-0x34)
    struct.pack_into("<I",send,0,crc_er(bytes(send[4:])))
    return bytes(send)
def parse(b):
    crc=struct.unpack_from("<I",b,0)[0]; size=struct.unpack_from("<I",b,0x2c)[0]; s2=struct.unpack_from("<I",b,0x30)[0]
    return dict(crc=crc, crc_ok=(crc_er(b[4:0x34+size+s2])==crc), title=b[4:0x28].split(b"\0")[0], flags=b[0x28], b29=b[0x29], b2a=b[0x2a], size=size, size2=s2, total=len(b))
