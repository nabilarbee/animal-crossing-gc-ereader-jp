#!/usr/bin/env python3
"""Generate hook/romaji_tables.h from tools/charmaps.json and the reference romanizer's rules.

    python tools/gen_romaji_tables.py            writes hook/romaji_tables.h
    python tools/gen_romaji_tables.py --check    exits 1 if the file in hook/ is out of date

EP_CLS[c]  class of e+ character code c (space, punctuation, alphanumeric, hiragana, katakana)
           plus flags for small vowels, small ya/yu/yo, small tsu (sokuon) and the long-vowel mark
EP_RJ[c]   romaji for kana; the character itself for A-Z/a-z/0-9; the US Animal Crossing
           charset code for punctuation
"""
import json, os, sys

TOOLS = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, TOOLS)
import romaji_ref as R

OUT = os.path.join(os.path.dirname(TOOLS), "hook", "romaji_tables.h")
CM = json.load(open(os.path.join(TOOLS, "charmaps.json"), encoding="utf-8"))
EP, US = CM["eplus"], CM["us"]

SP, PUNCT, ALNUM, HIRA, KATA = 0, 1, 2, 3, 4
SMALLV, SMALLY, SOKUON, CHOON = 8, 16, 32, 64
PARTICLES = [("HA", "は"), ("HE", "へ"), ("WO", "を"), ("GA", "が"), ("NO", "の"), ("NI", "に"), ("DE", "で"),
             ("TO", "と"), ("MO", "も"), ("YA", "や"), ("YO", "よ"), ("NE", "ね"), ("SA", "さ"), ("WA", "わ"),
             ("ZO", "ぞ"), ("ZE", "ぜ"), ("DA", "だ"), ("KA", "か"), ("NA", "な"), ("RA", "ら"), ("N", "ん")]


def classify(ch):
    """-> (class | flags, romaji or US code)"""
    if ch in ("\n", " ") or R.PUNCT.get(ch) == " ":
        return SP, ""
    h = R.k2h(ch)
    if ch == "ー":
        return KATA | CHOON, ""
    if h == "っ":
        return (KATA if ch == "ッ" else HIRA) | SOKUON, ""
    kana = KATA if 0x30A1 <= ord(ch) <= 0x30FA else HIRA
    if h in R.SMALLV:
        return kana | SMALLV, R.SMALLV[h]
    if h in R.SMALLY:
        return kana | SMALLY, R.SMALLY[h]
    if h in R.BASE:
        return kana, R.BASE[h]
    if ch.isascii() and ch.isalnum():
        return ALNUM, ch
    p = R.PUNCT.get(ch, "")
    return PUNCT, chr(US.index(p)) if p and p in US else ""


def c_str(s):
    return '"' + "".join(c if c.isalnum() else "\\x%02x" % ord(c) for c in s) + '"'


def table(name, ctype, vals, per_line):
    rows = []
    for i in range(0, 256, per_line):
        rows.append("    " + ", ".join(vals[i:i + per_line]) + ",")
    return "static const %s %s = {\n%s\n};\n" % (ctype, name, "\n".join(rows))


def generate():
    cls, rj = zip(*(classify(ch) for ch in EP))
    out = ["/* generated: e+ (Doubutsu no Mori e+) charset tables for the romaji converter */"]
    out += ["#define RJ_SP 0", "#define RJ_PUNCT 1", "#define RJ_ALNUM 2", "#define RJ_HIRA 3", "#define RJ_KATA 4",
            "#define RJ_OTHER 5", "#define RJ_SMALLV 8", "#define RJ_SMALLY 16", "#define RJ_SOKUON 32", "#define RJ_CHOON 64"]
    text = "\n".join(out) + "\n"
    text += table("EP_CLS[256]", "u8", [str(c) for c in cls], 16)
    text += table("EP_RJ[256][4]", "char", [c_str(s) for s in rj], 8)
    text += "/* hiragana codes */\n"
    for nm, ch in PARTICLES:
        text += "#define K_%s 0x%02X%s\n" % (nm, EP.index(ch), " /* ん */" if nm == "N" else "")
    vy = [i for i, ch in enumerate(EP) if R.k2h(ch) in "あいうえおやゆよ" and len(ch) == 1]
    text += "static int rj_vowel_or_y(u8 c) { return %s; }\n" % " || ".join("c == 0x%02X" % i for i in vy)
    return text


if __name__ == "__main__":
    text = generate()
    if "--check" in sys.argv:
        same = open(OUT, encoding="utf-8").read() == text
        print("hook/romaji_tables.h is %s" % ("up to date" if same else "OUT OF DATE"))
        sys.exit(0 if same else 1)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    print("wrote", OUT)
