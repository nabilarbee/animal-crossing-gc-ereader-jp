# Reference romanizer for Doubutsu no Mori e+ text -> plain ASCII (later mapped to the US charset).
# hook/romaji.c implements the same rules in C; tests/test_romaji.py checks that both agree.
# Rules: kana -> Hepburn-ish romaji; words split at spaces/newlines/punctuation, at katakana<->other boundaries,
# around を and mid-run には/では/とは; phrase-final particles split off; は/へ/を as particles -> wa/e/o.
# Quotes: ｢ opens (space before, capital inside), ｣ closes (attached, space after, no capital after);
# a run of 2+ ･ is an ellipsis "..." (no capital after); a leading って is split off as "tte".
import json, os
EP=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"charmaps.json"),encoding="utf-8"))["eplus"]

def k2h(c):
    o=ord(c)
    return chr(o-0x60) if 0x30A1<=o<=0x30F6 else c
BASE=dict(zip("あいうえおかきくけこさしすせそたちつてとなにぬねのはひふへほまみむめもやゆよらりるれろわをん"
              "がぎぐげござじずぜぞだぢづでどばびぶべぼぱぴぷぺぽ",
  ("a i u e o ka ki ku ke ko sa shi su se so ta chi tsu te to na ni nu ne no ha hi fu he ho "
   "ma mi mu me mo ya yu yo ra ri ru re ro wa o n "
   "ga gi gu ge go za ji zu ze zo da ji zu de do ba bi bu be bo pa pi pu pe po").split()))
BASE["ゔ"]="vu"
SMALLV={"ぁ":"a","ぃ":"i","ぅ":"u","ぇ":"e","ぉ":"o"}; SMALLY={"ゃ":"a","ゅ":"u","ょ":"o"}
PUNCT={"。":".","、":",","･":".","｢":'"',"｣":'"',"□":" ","�":"?","!":"!","?":"?",",":",",".":".","~":"~",
       "♥":"♥","♪":"♪","-":"-","(":"(",")":")","'":"'",'"':'"',":":":","%":"%","&":"&","+":"+","<":"<",">":">",
       "@":"@","_":"_","☺":"😃","💢":"💢","🌢":"🌢"}
def kind(c, prev=None):
    if c in ("\n"," "): return "sp"
    if (c=="ー" or c in "っッ") and prev in ("hira","kata"): return prev
    h=k2h(c)
    if h in BASE or h in SMALLV or h in SMALLY or h=="っ" or c=="ー" or c=="ヴ":
        return "kata" if (0x30A1<=ord(c)<=0x30FA or c=="ー") else "hira"
    if c.isascii() and c.isalnum(): return "alnum"
    return "punct"

def roma(seq):
    out=""; lastv=""; sok=False
    for i,c in enumerate(seq):
        h=k2h(c)
        if h=="っ": sok=True; continue
        if c=="ー": out+= lastv if lastv else "-"; continue
        if h in SMALLY:
            v=SMALLY[h]
            if out.endswith(("sh","ch","j")) : out+=v
            elif out.endswith(("shi","chi","ji")): out=out[:-1]+v
            elif len(out)>=2 and out[-1]=="i" and out[-2] not in "aeiou": out=out[:-1]+"y"+v
            else: out+="y"+v
            lastv=v; continue
        if h in SMALLV:
            v=SMALLV[h]
            if out.endswith(("shi","chi","ji")) and v=="e": out=out[:-1]+v
            elif out.endswith("u") and (len(out)==1 or out[-2] in "aeiou"): out=out[:-1]+"w"+v
            elif out.endswith(("fu","vu")): out=out[:-1]+v
            elif out.endswith(("te","de")) and v=="i": out=out[:-1]+v
            elif out.endswith(("to","do")) and v=="u": out=out[:-1]+v
            elif len(out)>=2 and out[-1] in "aeiou" and out[-2] not in "aeiou": out=out[:-1]+v
            else: out+=v
            lastv=v; continue
        r=BASE.get(h,"?")
        if h=="ん" and i+1<len(seq) and k2h(seq[i+1]) in "あいうえおやゆよ": r="n'"
        if sok:
            if r.startswith("ch"): r="t"+r
            elif r[0] not in "aeiou": r=r[0]+r
            sok=False
        out+=r; lastv=r[-1] if r[-1] in "aeiou" else ""
    return out

CASE_HEAD=["には","では","とは","にも","でも","が","を","の","に","は","で","と","も","へ","や"]
SENT_FINAL=["のよね","のよ","のね","のさ","よね","だよ","だね","かな","よ","ね","さ","わ","ぞ","ぜ"]
CASE_FINAL=["には","では","とは","にも","から","は","へ","が","の","に","で","も"]
PART={"は":"wa","へ":"e","を":"o"}
OPEN_Q="\x01"; CLOSE_Q="\x02"   # quote markers until capitalisation is done
PROM={"には":"ni wa","では":"de wa","とは":"to wa","にも":"ni mo","でも":"demo","から":"kara",
      "のよね":"no yo ne","のよ":"no yo","のね":"no ne","のさ":"no sa","よね":"yo ne","だよ":"da yo","だね":"da ne","かな":"kana"}
def prom(p): return PROM.get(p) or PART.get(p) or roma(list(p))
def proman(seq):
    """romaji for a particle sequence (は->wa etc.)"""
    return " ".join(PART.get(c, roma([c])) for c in seq) if len(seq)<=1 else " ".join(PART.get(c, roma([c])) for c in seq)

def hseq(s): return list(s)
def startswith(seq,pat): return len(seq)>=len(pat) and "".join(hseq(seq[:len(pat)]))==pat
def endswith(seq,pat): return len(seq)>=len(pat) and "".join(hseq(seq[-len(pat):]))==pat
def stemlen(seq): return len([c for c in seq if k2h(c) not in "ゃゅょぁぃぅぇぉっ" and c!="ー"])

def split_run(run, kind_, after_kata, phrase_end, sentence_end):
    """run: list of chars of one script. returns list of words"""
    words=[]
    if kind_=="kata":
        return [roma(run)]
    seq=list(run)
    head=[]
    if len(seq)>2 and seq[0]=="っ" and seq[1]=="て" and stemlen(seq[2:])>=2:
        head=["tte"]; seq=seq[2:]          # quotative って at the start of a word
    elif after_kata:
        for p in CASE_HEAD:
            if startswith(seq,p) and len(seq)>=len(p):
                head=[prom(p)]; seq=seq[len(p):]; break
    # split around を and mid-run には/では/とは
    parts=[]; cur=[]
    i=0
    while i<len(seq):
        c=seq[i]
        if c=="を":
            if cur: parts.append(cur); cur=[]
            parts.append(["#o"]); i+=1; continue
        if i>0 and i+2<len(seq) and "".join(hseq(seq[i:i+2])) in ("には","では","とは"):
            if cur: parts.append(cur); cur=[]
            parts.append(["#"+roma([seq[i]])+" wa"]); i+=2; continue
        cur.append(c); i+=1
    if cur: parts.append(cur)
    tail=[]
    if phrase_end and parts and parts[-1][0][:1]!="#":
        last=parts[-1]
        for p in SENT_FINAL:
            if endswith(last,p) and stemlen(last[:-len(p)])>=2:
                tail=[prom(p)]; last=last[:-len(p)]; break
        for p in CASE_FINAL:
            if endswith(last,p) and stemlen(last[:-len(p)])>=2:
                tail=[prom(p)]+tail; last=last[:-len(p)]; break
        parts[-1]=last
    for p in parts:
        if not p: continue
        if p[0][:1]=="#": words.append(p[0][1:])
        else: words.append(roma(p))
    return head+words+tail

def romanize(b, cap_first=True, names=()):
    chars=[EP[x] for x in b]
    # split into runs
    runs=[]
    for c in chars:
        k=kind(c, runs[-1][0] if runs else None)
        if runs and runs[-1][0]==k and k in ("hira","kata","alnum"): runs[-1][1].append(c)
        else: runs.append((k,[c]))
    out=[]  # tokens: ("w",text) ("p",text) ("s",) ("d",) dot ("e",) ellipsis ("qo",) ("qc",) quotes
    qopen=False; last_qc=False; dots=0
    for idx,(k,run) in enumerate(runs):
        after_q=last_qc; last_qc=False            # run directly after a closing quote
        if k!="punct": dots=0
        if k=="sp": out.append(("s","")); continue
        if k=="punct":
            for c in run:
                if c in "･.":                      # ･･ / ･･･ / .. -> one ellipsis
                    last_qc=False
                    if dots==1: out[-1]=("e",""); dots=2
                    elif dots==0: out.append(("d","")); dots=1
                    continue
                dots=0; last_qc=False
                if c=="｢" or (c=='"' and not qopen): out.append(("qo","")); qopen=True
                elif c=="｣" or c=='"': out.append(("qc","")); qopen=False; last_qc=True
                else: out.append(("p",PUNCT.get(c,"")))
            continue
        if k=="alnum": out.append(("w","".join(run))); continue
        prev=runs[idx-1][0] if idx>0 else None
        nxt=runs[idx+1][0] if idx+1<len(runs) else None
        phrase_end = nxt in (None,"sp","punct","kata","alnum")
        sentence_end = nxt in (None,"sp","punct")
        if k=="kata" and nxt=="hira":
            hr=runs[idx+1][1]
            if not any(startswith(hr,pp) for pp in CASE_HEAD):
                # short okurigana (e.g. ズッコケる) stays attached to the katakana word
                core=list(hr)
                for pp in SENT_FINAL+CASE_FINAL:
                    if endswith(core,pp) and len(core)>len(pp): core=core[:-len(pp)]; break
                if stemlen(core)<=2:
                    merged=list(run)+list(hr)
                    nn=runs[idx+2][0] if idx+2<len(runs) else None
                    runs[idx+1]=("merged",[])
                    for w in split_run(merged,"hira",False,nn in (None,"sp","punct","kata","alnum"),True):
                        if w: out.append(("w",w))
                    continue
        if k=="merged": continue
        for w in split_run(run,k,prev in ("kata","alnum") or after_q,phrase_end,sentence_end):
            if w: out.append(("w",w))
    # join
    s=""
    for t,txt in out:
        if t=="s":
            if s and not s.endswith(" "): s+=" "
        elif t=="e":
            s=s.rstrip(" ")+"... "
        elif t=="d":
            s=s.rstrip(" ")+". "
        elif t=="qo":
            if s and not s.endswith((" ","(",OPEN_Q)): s+=" "
            s+=OPEN_Q
        elif t=="qc":
            s=s.rstrip(" ")+CLOSE_Q+" "
        elif t=="p":
            if txt in (".",",","!","?","~","..."): s=s.rstrip(" ")
            s+=txt
            if txt in (".",",","!","?"): s+=" "
        else:
            if s and s[-1].isdigit() and txt[:1].isalpha(): s+="-"
            elif s and not s.endswith((" ",'"',"(",OPEN_Q)): s+=" "
            s+=txt
    s=" ".join(s.split())
    s=s.replace(". . .","...").replace(".. .","...")
    # capitalisation: sentence starts + known names
    res=[]; cap=cap_first
    for i,ch in enumerate(s):
        if ch==OPEN_Q: res.append('"'); cap=True; continue
        if ch==CLOSE_Q: res.append('"'); cap=False; continue
        if cap and ch.isalpha(): res.append(ch.upper()); cap=False; continue
        res.append(ch)
        if ch in "!?": cap=True
        elif ch==".":
            if not ((i+1<len(s) and s[i+1]==".") or (i>0 and s[i-1]==".")): cap=True   # not after an ellipsis
        elif ch.isalpha() or ch.isdigit(): cap=False
    s="".join(res)
    for nm in names:
        if nm:
            low=s.lower(); i=low.find(nm.lower())
            while i>=0:
                s=s[:i]+nm[0].upper()+nm[1:]+s[i+len(nm):]; low=s.lower(); i=low.find(nm.lower(),i+1)
    return s

def encode(text):
    """Unicode text -> e+ character codes ("\\n" or "⏎" for a line break)."""
    return bytes(EP.index("\n" if c == "⏎" else c) for c in text)

if __name__=="__main__":
    import sys
    if len(sys.argv) < 2:
        print('usage: python tools/romaji_ref.py "きょうは いい てんきだね"'); sys.exit(1)
    print(romanize(encode(" ".join(sys.argv[1:]))))
