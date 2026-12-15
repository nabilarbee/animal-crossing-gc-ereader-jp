"""End-to-end tests of ac_ereader_jp_patch.py on small synthetic disc images.

The images are built here from scratch (fake main program, fake archive, fake e-Reader program),
so no game data is needed. They have the same structure as the real discs: a GameCube GCM
header and file table, a DOL with the reader-ID string (and, for the Deluxe case, the GBAInit
instruction pattern), and a RARC archive "forest_2nd.arc" holding "my_original.bin"."""
import contextlib, hashlib, io, os, random, shutil, struct, tempfile, unittest
from common import load_patcher

NOP = 0x60000000


def pack_rarc(files):
    """files: [(name, data, attr)] -> RARC archive with a single root node"""
    strtab = bytearray(b".\0..\0")
    def addstr(s):
        off = len(strtab); strtab.extend(s.encode() + b"\0"); return off
    root = addstr("root")
    data = bytearray(); ents = []
    for i, (name, content, attr) in enumerate(files):
        off = len(data); data += content; data += b"\0" * ((-len(data)) % 32)
        ents.append(struct.pack(">HHIIII", i, 0, (attr << 24) | addstr(name), off, len(content), 0))
    ents.append(struct.pack(">HHIIII", 0xFFFF, 0x2E, (0x02 << 24) | 0, 0, 0x10, 0))
    ents.append(struct.pack(">HHIIII", 0xFFFF, 0xB8, (0x02 << 24) | 2, 0xFFFFFFFF, 0x10, 0))
    node = b"ROOT" + struct.pack(">IHHI", root, 0, len(ents), 0)
    pad = lambda b: bytes(b) + b"\0" * ((-len(b)) % 32)
    nodes, entries, strings = pad(node), pad(b"".join(ents)), pad(strtab)
    node_off = 0x20; ent_off = node_off + len(nodes); str_off = ent_off + len(entries); data_off = str_off + len(strings)
    info = struct.pack(">IIIIIIHBB", 1, node_off, len(ents), ent_off, len(strings), str_off, len(files), 1, 0) + b"\0" * 4
    aram = sum(len(c) for _, c, a in files if a & 0x20)
    header = struct.pack(">4sIIIIIII", b"RARC", 0x20 + data_off + len(data), 0x20, data_off, len(data), 0, aram, 0)
    return header + info + nodes + entries + strings + bytes(data)


def pack_dol(text_words, text_addr, data, data_addr):
    text = b"".join(struct.pack(">I", w) for w in text_words)
    hdr = bytearray(0x100)
    struct.pack_into(">I", hdr, 0x00, 0x100); struct.pack_into(">I", hdr, 0x48, text_addr); struct.pack_into(">I", hdr, 0x90, len(text))
    struct.pack_into(">I", hdr, 0x1C, 0x100 + len(text)); struct.pack_into(">I", hdr, 0x64, data_addr); struct.pack_into(">I", hdr, 0xAC, len(data))
    return bytes(hdr) + text + bytes(data)


def pack_gcm(game_id, dol, files, tight):
    """files: [(name, data)]; with tight=True the file after forest_2nd.arc follows it directly"""
    names = b""; ents = [(1, 0, 0, len(files) + 1)]; off = 0x40000; layout = []
    for n, d in files:
        no = len(names); names += n.encode() + b"\0"; layout.append(off); ents.append((0, no, off, len(d)))
        off += len(d)
        off = (off + 3) // 4 * 4 if (n == "forest_2nd.arc" and tight) else (off + 0x7FFF) // 0x8000 * 0x8000
    fst = b"".join(struct.pack(">III", (t << 24) | no, a, b) for t, no, a, b in ents) + names
    iso = bytearray(off + 0x8000)
    iso[0:6] = game_id.encode(); struct.pack_into(">I", iso, 0x1C, 0xC2339F3D)
    struct.pack_into(">III", iso, 0x420, 0x10000, 0x20000, len(fst))
    iso[0x10000:0x10000 + len(dol)] = dol
    iso[0x20000:0x20000 + len(fst)] = fst
    for (n, d), o in zip(files, layout): iso[o:o + len(d)] = d
    return bytes(iso)


def fake_program(P, seed=5):
    """A stand-in my_original.bin: 0x800-byte block + e-Reader container with a VPK0 program image"""
    rnd = random.Random(seed)
    image = bytearray(b"".join(rnd.choice([b"\x70\x47", b"\x00\xb5", b"FAKE", bytes([rnd.randrange(256)])]) for _ in range(4000)))
    struct.pack_into("<I", image, 8, P.ORIG_ENTRY)
    comp = P.vpk0_encode(bytes(image), 1, 8)
    payload = struct.pack("<H", len(comp)) + comp
    hdr = bytearray(0x34); hdr[4:16] = b"TEST PROGRAM"; struct.pack_into("<I", hdr, 0x2C, len(payload))
    body = bytes(hdr) + payload; body += b"\0" * ((-len(body)) % 32)
    return bytes(rnd.randrange(256) for _ in range(0x800)) + body


def gba_init_words(addi_imm):
    """lis r3,0x8020 / addi r28,r3,imm ... stw r28,0xF8(r29) / cmpwi / addi r29,r29,0x100 / addi r28,r28,0x40"""
    return ([NOP] * 16 + [0x3C608020, 0x3B830000 | (addi_imm & 0xFFFF), NOP, NOP, NOP, NOP,
                          0x939D00F8, 0x2C1B0004, 0x3BBD0100, 0x3B9C0040, 0x4180FFDC] + [NOP] * 16)


class PatcherTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        P = cls.P = load_patcher()
        real_encode = P.vpk0_encode
        P.vpk0_encode = lambda d, iters=4, maxchain=128: real_encode(d, 1, 8)   # faster; same code path
        cls.prog = fake_program(P)
        P.ORIG_SHA1 = hashlib.sha1(cls.prog).hexdigest()
        cls.new_prog = P.build_program(cls.prog, P.hook_code(), check=False)
        P.NEW_SHA1 = hashlib.sha1(cls.new_prog).hexdigest()
        cls.tmp = tempfile.mkdtemp(prefix="acejp-iso-")

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    # --- helpers ---
    def make_iso(self, game_id="GAFE01", tight=False, psae_addrs=(0x800DAA5C,), text=None, prog=None):
        data = bytearray(b"\x11" * 0x2000)
        for a in psae_addrs: data[a - 0x800DA000:a - 0x800DA000 + 4] = b"PSAE"
        dol = pack_dol(text or [NOP] * 64, 0x80003100, data, 0x800DA000)
        arc = pack_rarc([("other.bin", b"\x33" * 5000, 0x21), ("my_original.bin", prog or self.prog, 0x21),
                         ("tail.bin", b"\x44" * 3000, 0x21)])
        files = [("opening.bnr", b"B" * 0x1960), ("forest_1st.arc", b"\x11" * 100000), ("forest_2nd.arc", arc),
                 ("zzz.bin", b"\x22" * 50000)]
        path = os.path.join(self.tmp, "%s.iso" % self.id().split(".")[-1])
        with open(path, "wb") as f: f.write(pack_gcm(game_id, dol, files, tight))
        for p in (path + ".acejp-backup",):
            if os.path.exists(p): os.remove(p)
        return path

    def run_patcher(self, *args):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.P.main(["ac_ereader_jp_patch.py"] + list(args))
        return out.getvalue()

    def expect_refusal(self, path, needle):
        before = open(path, "rb").read()
        out = io.StringIO()
        with contextlib.redirect_stdout(out), self.assertRaises(SystemExit):
            self.P.main(["ac_ereader_jp_patch.py", path])
        self.assertIn(needle, out.getvalue())
        self.assertEqual(open(path, "rb").read(), before, "a refused run must not change the ISO")

    def read_state(self, path):
        P = self.P
        with open(path, "rb") as f:
            hdr, gid, fst_off, entries, ai = P.locate(f)
            arc, info, prog = P.read_program_file(f, entries, ai)
            names = {e[1]: (e[2], e[3]) for e in entries if not e[0]}
            f.seek(names["zzz.bin"][0]); zzz = f.read(names["zzz.bin"][1])
            psaj = P.find_in_dol(f, hdr, b"PSAJ")
        # archive header sizes stay consistent
        self.assertEqual(P.u32(arc, 4), len(arc))
        self.assertEqual(0x20 + P.u32(arc, 0x0C) + P.u32(arc, 0x10), len(arc))
        self.assertEqual(zzz, b"\x22" * 50000)
        return prog, psaj, arc

    def full_cycle(self, path, want_mode, want_psaj):
        original = open(path, "rb").read()
        out = self.run_patcher(path)
        self.assertIn("Patched OK", out)
        self.assertIn(want_mode, out)
        prog, psaj, arc = self.read_state(path)
        self.assertEqual(prog, self.new_prog)
        self.assertEqual(bool(psaj), want_psaj)
        self.assertTrue(os.path.exists(path + ".acejp-backup"))
        patched = open(path, "rb").read()
        self.run_patcher(path)                                   # running again swaps the patch for itself
        self.assertEqual(open(path, "rb").read(), patched)
        self.assertIn("Restored", self.run_patcher(path, "--undo"))
        self.assertEqual(open(path, "rb").read(), original)       # undo is byte-exact
        self.assertFalse(os.path.exists(path + ".acejp-backup"))
        return out

    # --- tests ---
    def test_us_in_place(self):
        out = self.full_cycle(self.make_iso(), "inplace", True)
        self.assertIn("no cheat code needed", out)

    def test_us_append(self):
        self.full_cycle(self.make_iso(tight=True), "append", True)

    def test_us_unexpected_reader_string(self):
        out = self.full_cycle(self.make_iso(psae_addrs=(0x800DAA60,)), "inplace", False)
        self.assertIn("040DAA5C 5053414A", out)                 # falls back to the Gecko code

    def test_deluxe_island_fix(self):
        for imm, fixed in ((-0x2E70, -0x2E60), (-0x2E68, -0x2E60), (-0x2E60, None)):
            with self.subTest(addi=hex(imm & 0xFFFF)):
                path = self.make_iso("GADEXX", psae_addrs=(0x800DB8D1,), text=gba_init_words(imm))
                with open(path, "rb") as f:
                    hdr = self.P.read_fst(f)[0]
                    fix = self.P.gba_param_fix(f, hdr)
                if fixed is None:
                    self.assertEqual(fix, [])                    # already 32-byte aligned: nothing to do
                else:
                    self.assertEqual([(old, new) for _, old, new in fix],
                                     [(0x3B830000 | (imm & 0xFFFF), 0x3B830000 | (fixed & 0xFFFF)), (0x3B9C0040, 0x3B9C0020)])
                out = self.full_cycle(path, "inplace", True)
                self.assertEqual("Fixed the GBA link boot" in out, fixed is not None)

    def test_deluxe_without_reader_check_is_refused(self):
        self.expect_refusal(self.make_iso("GADEXX", psae_addrs=()), "couldn't find the e-Reader check")

    def test_already_patched_without_backup_is_refused(self):
        path = self.make_iso()
        self.run_patcher(path)
        os.remove(path + ".acejp-backup")
        self.expect_refusal(path, "already has this e-Reader program installed")

    def test_older_version_without_backup_is_refused(self):
        older = self.prog[:-1] + b"\x01"
        self.P.KNOWN[hashlib.sha1(older).hexdigest()] = "test-old"
        self.expect_refusal(self.make_iso(prog=older), "older version (test-old)")

    def test_modified_program_is_refused(self):
        self.expect_refusal(self.make_iso(prog=b"\x00" * 0x1000), "not the original US version")

    def test_wrong_game_is_refused(self):
        self.expect_refusal(self.make_iso("GALE01"), "expected GAFE01")

    def test_not_a_gamecube_image(self):
        path = os.path.join(self.tmp, "junk.iso")
        with open(path, "wb") as f: f.write(b"\0" * 0x1000)
        self.expect_refusal(path, "not a plain GameCube ISO")


if __name__ == "__main__":
    unittest.main()
