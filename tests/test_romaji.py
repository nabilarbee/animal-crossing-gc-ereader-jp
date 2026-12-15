"""Romaji conversion: readable examples, plus a differential test that the C code in hook/romaji.c
(what runs on the e-Reader+) gives exactly the same output as the Python reference
tools/romaji_ref.py on tens of thousands of generated inputs. All test text is made up."""
import json, os, random, unittest
from common import TOOLS, have_cc, build_host, run_host
import romaji_ref as R

CM = json.load(open(os.path.join(TOOLS, "charmaps.json"), encoding="utf-8"))
EP, US = CM["eplus"], CM["us"]


def to_us(s):
    return bytes(US.index(ch) for ch in s)


class Examples(unittest.TestCase):
    CASES = [
        ("きょうは いい てんきだね。", "Kyou wa ii tenki da ne."),
        ("あした、ぼくの いえに あそびに きてよ!", "Ashita, boku no ie ni asobi ni kite yo!"),
        ("｢おはよう｣って いったら、｢おはよっ｣って かえってきたよ･･･", '"Ohayou" tte ittara, "Ohayo" tte kaettekita yo...'),
        ("リンゴを 3こ もらったの", "Ringo o 3-ko moratta no"),
        ("ぼくは サッカーが すきなんだ", "Boku wa sakkaa ga sukinanda"),
        ("ねえ、きいて! きのう うみで おおきな さかなを つったんだ", "Nee, kiite! Kinou umi de ookina sakana o tsuttanda"),
    ]

    def test_examples(self):
        for src, want in self.CASES:
            with self.subTest(src=src):
                self.assertEqual(R.romanize(R.encode(src)), want)


@unittest.skipUnless(have_cc(), "needs a C compiler (gcc)")
class CMatchesReference(unittest.TestCase):
    def check(self, cases):
        exe = build_host("rj_host_test")
        lines = run_host(exe, "".join("%d %s %s\n" % (c, b.hex(), nm.hex() if nm else "-") for c, b, nm in cases))
        self.assertEqual(len(lines), len(cases))
        bad = []
        for (c, b, nm), line in zip(cases, lines):
            name = R.romanize(nm) if nm else None
            py = to_us(R.romanize(b, bool(c), names=[name] if name else ()))
            if py != bytes.fromhex(line):
                bad.append("".join(EP[x] for x in b))
        self.assertEqual(bad[:5], [], "%d of %d cases differ" % (len(bad), len(cases)))

    def test_random_text(self):
        rnd = random.Random(4242)
        kana = [i for i in range(256) if EP[i] not in (" ", "\n") and 0x3040 <= ord(EP[i][0]) <= 0x30FF]
        hira = [i for i in kana if 0x3040 <= ord(EP[i]) <= 0x309F]
        parts = [EP.index(c) for c in "はへをがのにでともやよねさわぞぜだかなら"]
        other = [i for i in range(256) if i not in kana]
        marks = [0x20, 0xCD, 0x81, 0x84, 0x21, 0x3F, 0x85, 0x85, 0x2E, 0x82, 0x83, 0x82, 0x83, 0x22, 0x90, 0xCC,
                 0xCC, 0x12, 0x8F, 0x1C]
        cases = []
        for _ in range(20000):
            s = []
            for _ in range(rnd.randint(1, 40)):
                r = rnd.random()
                if r < 0.35: s.append(rnd.choice(hira))
                elif r < 0.55: s.append(rnd.choice(parts))
                elif r < 0.75: s.append(rnd.choice(kana))
                elif r < 0.85: s.append(rnd.choice(marks))
                else: s.append(rnd.choice(other))
            nm = bytes(rnd.choice(hira) for _ in range(rnd.randint(0, 3))) or None
            cases.append((rnd.randint(0, 1), bytes(s), nm))
        self.check(cases)

    def test_quotes_and_ellipses(self):
        rnd = random.Random(31337)
        hira = [c for c in EP if len(c) == 1 and 0x3041 <= ord(c) <= 0x3093 and c not in "ぁぃぅぇぉゃゅょっ"]
        kata = [c for c in EP if len(c) == 1 and 0x30A1 <= ord(c) <= 0x30F3 and c not in "ァィゥェォャュョッ"]

        def word():
            r = rnd.random()
            if r < 0.6: return "".join(rnd.choice(hira) for _ in range(rnd.randint(1, 6)))
            if r < 0.85: return "".join(rnd.choice(kata) for _ in range(rnd.randint(1, 4))) + ("ー" if rnd.random() < 0.3 else "")
            return str(rnd.randint(0, 99))

        def quote():
            inner = word() + ("、" + word() if rnd.random() < 0.3 else "")
            inner += rnd.choice(["", "!", "?", "･･", "･･･", "..", "!?", "。", "っ"])
            return rnd.choice(["｢", "｢", '"']) + inner + rnd.choice(["｣", "｣", '"'])

        after = ["って", "っていった", "っていわれたんだけど", "とおもった", "と", "を", "が", "ってね", "ってば", "", "、",
                 " ", "。", " って"]
        cases = []
        for _ in range(15000):
            parts = []
            for _ in range(rnd.randint(1, 4)):
                r = rnd.random()
                if r < 0.45: parts.append(quote() + rnd.choice(after))
                elif r < 0.7: parts.append(word())
                elif r < 0.85: parts.append(rnd.choice(["･", "･･", "･･･", ".", "..", "･ ･"]))
                else: parts.append(rnd.choice([" ", "⏎", "、", "。", "!", "?"]))
            cases.append((rnd.randint(0, 1), R.encode("".join(parts))[:96], None))
        self.check(cases)


if __name__ == "__main__":
    unittest.main()
