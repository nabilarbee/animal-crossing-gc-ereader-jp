# e-Reader card (dotcode data) builder/parser: 48-byte header + data, checksums per headerfix.c
import struct
# header template from a North American Animal Crossing card (Hunter R's Header_Blank.vpk)
NA_HEADER = bytes.fromhex(
    "003001020001081000001012e0410100"
    "000410a29519000000084e494e54454e"
    "444f00220009223c0b0200000000ee20")
def data_checksum(data):
    s=0
    for i in range(0,len(data),2):
        s=(s+((data[i]<<8)+(data[i+1] if i+1<len(data) else 0)))&0xFFFF
    return (~s)&0xFFFF
def header_checksum(h):
    x=h[0xC]^h[0xD]^h[0x10]^h[0x11]
    for i in range(0x26,0x2D): x^=h[i]
    return x&0xFF
def global_checksum(h,data):
    s=sum(h[:0x2F])
    for i in range(len(data)//0x30):
        x=0
        for b in data[i*0x30:(i+1)*0x30]: x^=b
        s+=x
    return (~s)&0xFF
def fix(card):
    card=bytearray(card)
    h=card[:0x30]; size=(h[6]<<8)|h[7]; data=card[0x30:0x30+size]
    dc=data_checksum(data); h[0x13]=dc>>8; h[0x14]=dc&0xFF
    h[0x2E]=header_checksum(h)
    h[0x2F]=global_checksum(h,data)
    card[:0x30]=h
    return bytes(card)
def to_reduced(card):
    # 0x81C-byte form returned by the e-Reader scan API (12 header bytes + 0x810 data)
    h=card[:0x30]
    red=bytes([h[0x0D],h[0x0C],h[0x11],h[0x10]])+bytes(h[0x26:0x2E])
    return red+card[0x30:0x840]
def from_reduced(red, template_header=NA_HEADER):
    h=bytearray(template_header[:0x30])
    h[0x0D],h[0x0C],h[0x11],h[0x10]=red[0],red[1],red[2],red[3]
    h[0x26:0x2E]=red[4:12]
    return fix(bytes(h)+red[12:12+0x810])
