# Reference: Card-e+ villager card (scan buffer) -> 256-byte US Animal Crossing eTM letter; JP design -> US design.
# hook/letter.c implements the same conversion in C; tests/test_letter.py checks that both agree.
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import romaji_ref as R
D=os.path.dirname(os.path.abspath(__file__))
CM=json.load(open(D+"/charmaps.json",encoding="utf-8")); US=CM["us"]
OFS=json.load(open(D+"/us_font_offset.json"))
def usw(c): return 12-OFS[c]
def width(b): return sum(usw(c) for c in b)
def to_us(s): return bytes(US.index(ch) for ch in s)
def rj(b, cap=True, name=None):
    nm=R.romanize(name) if name else None
    return to_us(R.romanize(b, cap, names=[nm] if nm else ()))

SENDER=0xD003      # Pelly
LETTER_OFS=0x4E    # letter block in the e-Reader scan buffer
def item_ok(i):
    if i==0: return True
    if 0x1000<=i<=0x1FFC: return i%4==0
    if 0x3000<=i<=0x33C0: return i%4==0
    for a,b in ((0x2000,0x2103),(0x2200,0x225B),(0x2300,0x2327),(0x2400,0x2530),(0x2600,0x2646),(0x2700,0x2746),
                (0x2800,0x2807),(0x2900,0x290A),(0x2A00,0x2A36),(0x2B00,0x2B0F),(0x2C00,0x2C5F),(0x2D00,0x2D2C),
                (0x2E00,0x2E01),(0x2F00,0x2F03)):
        if a<=i<=b: return True
    return False

def wrap_body(t, max_lines=6, max_w=192, max_bytes=192):
    SPW=usw(0x20)
    words=[]
    for w in t.split(b" "):
        if not w: continue
        while width(w)>max_w:
            k=0; acc=0
            while k<len(w) and acc+usw(w[k])<=max_w: acc+=usw(w[k]); k+=1
            words.append(w[:k]); w=w[k:]
        if w: words.append(w)
    lines=[]; widths=[]
    for w in words:
        ww=width(w)
        if lines and widths[-1]+SPW+ww<=max_w: lines[-1].append(w); widths[-1]+=SPW+ww
        else: lines.append([w]); widths.append(ww)
    def render(ls): return b"\xcd".join(b" ".join(l) for l in ls)
    trunc=len(lines)>max_lines
    lines=lines[:max_lines]
    out=render(lines)
    if trunc or len(out)>max_bytes:
        while lines:
            cand=b" ".join(lines[-1])+b"..."
            full=render(lines[:-1])+(b"\xcd" if len(lines)>1 else b"")+cand
            if width(cand)<=max_w and len(full)<=max_bytes: out=full; break
            if lines[-1]: lines[-1].pop()
            if not lines[-1]: lines.pop()
        else:
            out=b"..."
    return out.ljust(192,b" ")[:192]

def fit_words(b, max_len, max_w, keep_last=False):
    """drop words from the end (optionally keeping the final word) until it fits"""
    if len(b)<=max_len and width(b)<=max_w: return b
    words=b.split(b" ")
    last=[words.pop()] if keep_last and len(words)>1 else []
    while words:
        cand=b" ".join(words+last)
        if len(cand)<=max_len and width(cand)<=max_w: return cand
        words.pop()
    cand=b" ".join(last) if last else b""
    while len(cand)>max_len or width(cand)>max_w: cand=cand[:-1]
    return cand

def build_letter(buf, card_no_offset=0):
    L=buf[LETTER_OFS:]
    name=L[0:6]; paper=L[6]; hbs=min(L[7],10); header=L[8:18]; body=L[18:114]; footer=L[114:130]
    gift=(L[130]<<8)|L[131]; cardno=L[132]
    before=rj(header[:hbs], True)
    acodes=bytes(header[hbs:]); k=len(acodes)
    while k and acodes[k-1] in (0x20,0x80,0xCD): k-=1
    comma=k>0 and acodes[k-1]==0x1C          # trailing へ ("to ...") -> "<name>-chan,"
    if comma: acodes=acodes[:k-1]
    after=rj(acodes, False)
    if comma: after+=b","
    if before: before+=b" "
    if after and (65<=after[0]<=90 or 97<=after[0]<=122): after=b"-"+after
    if len(before)+len(after)>24:
        before=fit_words(before.rstrip(b" "), max(0,23-len(after)), 10**6)
        if before: before+=b" "
        if len(before)+len(after)>24: after=after[:24-len(before)]
    hdr=(before+after).ljust(24,b" ")
    btxt=rj(body, True, name)
    bod=wrap_body(btxt)
    ftxt=rj(footer, True, name)
    nm=rj(name, True)
    ftxt=fit_words(ftxt, 32, 192, keep_last=(ftxt.split(b" ")[-1:]==[nm]))
    out=bytearray(b" "*256)
    out[0:24]=hdr; out[24:216]=bod; out[216:248]=ftxt.ljust(32,b" ")
    out[248]=paper & 63
    g=gift if item_ok(gift) else 0
    out[249]=g>>8; out[250]=g&0xFF
    out[251]=SENDER>>8; out[252]=SENDER&0xFF
    out[253]=len(before)
    cn=cardno+card_no_offset
    out[254]=cn>>8; out[255]=cn&0xFF
    return bytes(out)

def convert_design(jp):
    name=rj(jp[0:10], True)
    name=fit_words(name,16,10**6)
    us=bytearray(0x220)
    us[0:16]=name.ljust(16,b" ")
    us[0x10]=jp[0x0A] & 15
    us[0x20:0x220]=jp[0x20:0x220]
    return bytes(us)

def show(letter):
    s="".join(US[c] if c!=0xCD else "⏎" for c in letter)
    return s
if __name__=="__main__":
    # Preview the letter the patch builds from a Card-e+ villager card scan
    # (a 0x81C-byte scan buffer, e.g. dumpNN_reduced.raw from tools/extract_dumps.py).
    if len(sys.argv) < 2:
        print("usage: python tools/letter_ref.py <scan buffer file>"); sys.exit(1)
    d=open(sys.argv[1],"rb").read()
    let=build_letter(d)
    hbs=let[253]
    print("card %d, paper %d, gift 0x%02X%02X, sender 0x%02X%02X"%(d[0x4e+132],let[248],let[249],let[250],let[251],let[252]))
    print("HEADER:", show(let[0:hbs])+"<player name>"+show(let[hbs:24]).rstrip())
    for i,l in enumerate(show(let[24:216]).rstrip().split("⏎")): print("  %d |%s|  %dpx"%(i,l,width(to_us(l))))
    print("FOOTER:", show(let[216:248]).rstrip())
