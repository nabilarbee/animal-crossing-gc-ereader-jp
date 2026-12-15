#!/usr/bin/env python3
"""Write the e-Reader program exactly as the game sends it over the link cable, for the test
harness (harness/scripts/send.txt).

    python tools/make_send.py game.iso send.bin            program on the disc (patched or not)
    python tools/make_send.py my_original.bin send.bin     from an extracted my_original.bin
    python tools/make_send.py game.iso send.bin --patched  build the patched program from an
                                                           unpatched disc without changing it
"""
import importlib.util, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from eprog import gc_send_form, parse


def load_patcher():
    spec = importlib.util.spec_from_file_location("ac_ereader_jp_patch", os.path.join(ROOT, "ac_ereader_jp_patch.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main():
    if len(sys.argv) < 3:
        print(__doc__); return 1
    P = load_patcher()
    src, out = sys.argv[1], sys.argv[2]
    with open(src, "rb") as f:
        head = f.read(0x20)
        if head[0x1C:0x20] == b"\xC2\x33\x9F\x3D":
            hdr, gid, fst_off, entries, ai = P.locate(f)
            prog = P.read_program_file(f, entries, ai)[2]
        else:
            f.seek(0); prog = f.read()
    if "--patched" in sys.argv:
        prog = P.build_program(prog, P.hook_code())
    send = gc_send_form(prog[P.DESIGN_SIZE:])          # the game sends the part after the 0x800-byte block
    with open(out, "wb") as f:
        f.write(send)
    info = parse(send)
    print("%s: %d bytes, title %r, CRC %s" % (out, len(send), info["title"].decode("ascii", "replace"),
                                             "ok" if info["crc_ok"] else "BAD"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
