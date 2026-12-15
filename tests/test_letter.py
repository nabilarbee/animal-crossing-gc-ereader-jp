"""Letter and design conversion: hook/letter.c (C, runs on the e-Reader+) must match the Python
reference tools/letter_ref.py byte for byte. Inputs are generated, not real card data."""
import json, os, random, unittest
from common import TOOLS, have_cc, build_host, run_host
import letter_ref as LR
import romaji_ref as R

EP = json.load(open(os.path.join(TOOLS, "charmaps.json"), encoding="utf-8"))["eplus"]
L = 0x4E   # letter block offset in the 0x81C-byte scan buffer


def make_letter(name, paper, name_pos, header, body, footer, gift, card_no):
    buf = bytearray(0x81C)
    pad = lambda b, n: (b + bytes([0x20]) * n)[:n]
    buf[L:L + 6] = pad(R.encode(name), 6)
    buf[L + 6] = paper; buf[L + 7] = name_pos
    buf[L + 8:L + 18] = pad(R.encode(header), 10)
    buf[L + 18:L + 114] = pad(R.encode(body), 96)
    buf[L + 114:L + 130] = pad(R.encode(footer), 16)
    buf[L + 130] = gift >> 8; buf[L + 131] = gift & 0xFF; buf[L + 132] = card_no
    return bytes(buf)


class LetterLayout(unittest.TestCase):
    def test_example_letter(self):
        # header "<player>へ" with the player's name inserted at position 0
        buf = make_letter("ハナコ", 5, 0, "へ", "きょうは いい てんきだね。 また あそぼうね!", "ハナコ より", 0x1000, 7)
        out = LR.build_letter(buf)
        self.assertEqual(len(out), 256)
        self.assertEqual(out[253], 0)                      # name inserted at the start of the header
        self.assertEqual(LR.show(out[0:24]).rstrip(), ",")  # trailing へ ("to ...") becomes a comma
        # word-wrapped to the US letter's 192-pixel lines (⏎ marks a line break)
        self.assertEqual(LR.show(out[24:216]).rstrip(), "Kyou wa ii tenki da ne. Mata⏎asobou ne!")
        self.assertEqual(LR.show(out[216:248]).rstrip(), "Hanako yori")
        self.assertEqual(out[248], 5)                       # paper
        self.assertEqual((out[249] << 8) | out[250], 0x1000)  # gift kept (valid US item ID)
        self.assertEqual((out[251] << 8) | out[252], 0xD003)  # sender: Pelly
        self.assertEqual(out[255], 7)                       # card number

    def test_invalid_gift_dropped(self):
        buf = make_letter("ハナコ", 1, 0, "へ", "てすと", "ハナコ", 0x5000, 1)
        out = LR.build_letter(buf)
        self.assertEqual((out[249] << 8) | out[250], 0)


@unittest.skipUnless(have_cc(), "needs a C compiler (gcc)")
class CMatchesReference(unittest.TestCase):
    def test_random_letters_and_designs(self):
        rnd = random.Random(777)
        kana = [i for i in range(256) if 0x3040 <= ord(EP[i][0]) <= 0x30FF]
        hira = [i for i in kana if 0x3040 <= ord(EP[i]) <= 0x309F]
        parts = [EP.index(c) for c in "はへをがのにでともやよねさわぞぜだかなら"]
        marks = [0x20, 0xCD, 0x81, 0x84, 0x21, 0x3F, 0x85, 0x2E, 0x82, 0x83, 0x22, 0xCC, 0x12, 0x1C, 0x1C, 0x80]

        def rtext(n, sp=0.12):
            s = []
            for _ in range(n):
                r = rnd.random()
                if r < 0.45: s.append(rnd.choice(hira))
                elif r < 0.6: s.append(rnd.choice(parts))
                elif r < 0.75: s.append(rnd.choice(kana))
                elif r < 0.75 + sp: s.append(rnd.choice(marks))
                else: s.append(rnd.randrange(256))
            return s

        cases = []
        for _ in range(3000):
            buf = bytearray(rnd.randrange(256) for _ in range(0x81C))
            buf[L:L + 6] = bytes(rtext(6, 0.3))
            buf[L + 6] = rnd.randrange(256); buf[L + 7] = rnd.randrange(14)
            buf[L + 8:L + 18] = bytes(rtext(10))
            nb = rnd.randint(0, 96)
            buf[L + 18:L + 114] = bytes(rtext(nb) + [0x20] * (96 - nb))
            buf[L + 114:L + 130] = bytes(rtext(16))
            g = rnd.choice([0, 0x3318, 0x1000, 0x1FFC, 0x1FFD, 0x2103, 0x2104, 0x33C0, 0x33C4, 0x5000, rnd.randrange(65536)])
            buf[L + 130] = g >> 8; buf[L + 131] = g & 255; buf[L + 132] = rnd.randrange(256)
            cases.append(("L", bytes(buf)))
        for _ in range(300):
            jp = bytearray(rnd.randrange(256) for _ in range(0x220))
            jp[0:10] = bytes(rtext(10))
            cases.append(("D", bytes(jp)))
        lines = run_host(build_host("letter_host_test"), "".join("%s %s\n" % (k, b.hex()) for k, b in cases))
        self.assertEqual(len(lines), len(cases))
        bad = 0
        for (k, b), line in zip(cases, lines):
            py = LR.build_letter(b) if k == "L" else LR.convert_design(b)
            if py != bytes.fromhex(line):
                bad += 1
        self.assertEqual(bad, 0, "%d of %d conversions differ between C and Python" % (bad, len(cases)))


if __name__ == "__main__":
    unittest.main()
