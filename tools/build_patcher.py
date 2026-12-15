#!/usr/bin/env python3
"""Compile the hook and embed it in ac_ereader_jp_patch.py.

    python tools/build_patcher.py                        compile hook/ and embed it
    python tools/build_patcher.py --original game.iso    also recompute NEW_SHA1 (the hash of the
                                                         patched my_original.bin) from your disc,
                                                         or from an extracted my_original.bin
    python tools/build_patcher.py --check                compile and check that the embedded code
                                                         matches the source (changes nothing)

Compiling needs arm-none-eabi-gcc (see hook/build.sh). If you change the hook, NEW_SHA1 must be
recomputed with --original, because the patcher refuses to write a program it can't verify.
"""
import base64, hashlib, importlib.util, os, re, subprocess, sys, zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PATCHER = os.path.join(ROOT, "ac_ereader_jp_patch.py")
BUILD = os.path.join(ROOT, "build")


def load_patcher():
    spec = importlib.util.spec_from_file_location("ac_ereader_jp_patch", PATCHER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def compile_hook():
    env = dict(os.environ, OUT=BUILD)
    subprocess.run(["sh", os.path.join(ROOT, "hook", "build.sh")], check=True, env=env)
    return open(os.path.join(BUILD, "hook.bin"), "rb").read()


def original_program(path, P):
    """my_original.bin from a GameCube ISO, or the file itself"""
    with open(path, "rb") as f:
        head = f.read(0x20)
        if len(head) == 0x20 and head[0x1C:0x20] == b"\xC2\x33\x9F\x3D":
            hdr, gid, fst_off, entries, ai = P.locate(f)
            return P.read_program_file(f, entries, ai)[2]
    return open(path, "rb").read()


def main():
    args = sys.argv[1:]
    P = load_patcher()
    hook = compile_hook()
    hook_sha = hashlib.sha1(hook).hexdigest()
    if "--check" in args:
        embedded = zlib.decompress(base64.b64decode("".join(P.HOOK.split())))
        if embedded != hook:
            print("MISMATCH: the hook embedded in ac_ereader_jp_patch.py differs from the compiled source "
                  "(%s vs %s). Different compiler version, or the patcher needs rebuilding." %
                  (hashlib.sha1(embedded).hexdigest(), hook_sha))
            return 1
        print("OK: embedded hook matches the source build (sha1 %s, %d bytes)" % (hook_sha, len(hook)))
        return 0
    new_sha = P.NEW_SHA1
    if "--original" in args:
        orig = original_program(args[args.index("--original") + 1], P)
        if hashlib.sha1(orig).hexdigest() != P.ORIG_SHA1:
            print("ERROR: that my_original.bin isn't the original US one (sha1 %s)" % hashlib.sha1(orig).hexdigest())
            return 1
        new_sha = hashlib.sha1(P.build_program(orig, hook, check=False)).hexdigest()
    elif hook_sha != P.HOOK_SHA1:
        print("WARNING: the hook changed but NEW_SHA1 wasn't recomputed; run again with --original <your iso>.")
    b64 = base64.b64encode(zlib.compress(hook, 9)).decode()
    lines = "\n".join(b64[i:i + 76] for i in range(0, len(b64), 76))
    block = ("# --- BEGIN GENERATED (tools/build_patcher.py) ---\n"
             'HOOK_SHA1 = "%s"\n'
             'NEW_SHA1 = "%s"\n'
             'HOOK = """\n%s\n"""\n'
             "# --- END GENERATED ---" % (hook_sha, new_sha, lines))
    src = open(PATCHER, encoding="utf-8").read()
    src, n = re.subn(r"# --- BEGIN GENERATED \(tools/build_patcher\.py\) ---\n.*?# --- END GENERATED ---",
                     lambda m: block, src, flags=re.S)
    if n != 1:
        print("ERROR: generated block not found in ac_ereader_jp_patch.py")
        return 1
    with open(PATCHER, "w", encoding="utf-8", newline="\n") as f:
        f.write(src)
    print("ac_ereader_jp_patch.py updated: hook %s (%d bytes), patched program %s" % (hook_sha, len(hook), new_sha))
    return 0


if __name__ == "__main__":
    sys.exit(main())
