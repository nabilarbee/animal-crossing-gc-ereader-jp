"""VPK0 codec in the patcher: round trips, and the encoder must be deterministic (the patcher
checks the rebuilt e-Reader program against a fixed SHA-1)."""
import random, unittest
from common import load_patcher

P = load_patcher()


class Vpk0(unittest.TestCase):
    def samples(self):
        rnd = random.Random(1)
        yield b"a"
        yield b"abcabcabcabcabcabcabcabc" * 20
        yield bytes(rnd.randrange(256) for _ in range(3000))
        words = [b"THUMB", b"\x00\x00\x00\x00", b"\x70\x47", b"\x10\xb5", b"\x00\x28", b"e-Reader "]
        yield b"".join(rnd.choice(words) for _ in range(2500))
        yield bytes(4096)

    def test_round_trip(self):
        for data in self.samples():
            with self.subTest(size=len(data)):
                comp = P.vpk0_encode(data, iters=2, maxchain=32)
                self.assertEqual(comp[:4], b"vpk0")
                self.assertEqual(P.vpk0_decode(comp), data)

    def test_deterministic(self):
        rnd = random.Random(2)
        data = b"".join(rnd.choice([b"abc", b"xyz!", bytes([rnd.randrange(256)])]) for _ in range(3000))
        self.assertEqual(P.vpk0_encode(data), P.vpk0_encode(data))

    def test_compresses(self):
        data = b"Animal Crossing e-Reader " * 200
        self.assertLess(len(P.vpk0_encode(data, iters=2, maxchain=32)), len(data) // 10)


if __name__ == "__main__":
    unittest.main()
